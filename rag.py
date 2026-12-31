from functools import lru_cache

from flask import Blueprint, jsonify, request, session
from pypdf import PdfReader

import db
from auth import login_required

rag = Blueprint("rag", __name__)


@lru_cache(maxsize=1)
def model():
    # Loaded on first use; the first run downloads the model
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("all-MiniLM-L6-v2")


def embed(texts):
    vectors = model().encode(texts, normalize_embeddings=True)
    return [str([float(x) for x in v]) for v in vectors]


def split_text(text, size=800, overlap=150):
    text = " ".join(text.split())
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]


def search(user_id, question, limit=6, max_distance=0.9):
    """Return (filename, page, content) for the closest chunks of this user's PDFs."""
    with db.connect() as conn:
        if not conn.execute("SELECT 1 FROM documents WHERE user_id = %s", (user_id,)).fetchone():
            return []
        vector = embed([question])[0]
        # <=> is pgvector's cosine distance: smaller means more similar
        rows = conn.execute(
            "SELECT d.filename, c.page, c.content, c.embedding <=> %s::vector AS distance "
            "FROM chunks c JOIN documents d ON d.id = c.document_id "
            "WHERE d.user_id = %s ORDER BY distance LIMIT %s",
            (vector, user_id, limit),
        ).fetchall()
    return [row[:3] for row in rows if row[3] <= max_distance]


@rag.get("/api/documents")
@login_required
def list_documents():
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT filename FROM documents WHERE user_id = %s ORDER BY id",
            (session["user_id"],),
        ).fetchall()
    return jsonify([r[0] for r in rows])


@rag.post("/api/documents")
@login_required
def upload():
    file = request.files.get("file")
    if not file or not file.filename.lower().endswith(".pdf"):
        return jsonify(error="Choose a PDF file."), 400
    try:
        pages = [page.extract_text() or "" for page in PdfReader(file.stream).pages]
    except Exception:
        return jsonify(error="Could not read that PDF."), 400

    pieces = [(number, piece) for number, text in enumerate(pages, 1) for piece in split_text(text)]
    if not pieces:
        return jsonify(error="No text found. Scanned PDFs aren't supported yet."), 400

    vectors = embed([piece for _, piece in pieces])
    with db.connect() as conn:  # one transaction: all saved or nothing
        document_id = conn.execute(
            "INSERT INTO documents (user_id, filename) VALUES (%s, %s) RETURNING id",
            (session["user_id"], file.filename),
        ).fetchone()[0]
        for (page, piece), vector in zip(pieces, vectors):
            conn.execute(
                "INSERT INTO chunks (document_id, page, content, embedding) "
                "VALUES (%s, %s, %s, %s::vector)",
                (document_id, page, piece.replace("\x00", ""), vector),
            )
    return jsonify(filename=file.filename, chunks=len(pieces))
