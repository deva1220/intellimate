import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

import db
from auth import auth, csrf_protect, login_required
from llm import ask_llm
from rag import rag, search

from functools import partial

import tasks
load_dotenv()
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,  # 10 MB upload limit
)
app.register_blueprint(auth)
app.register_blueprint(rag)
app.before_request(csrf_protect)


@app.cli.command("init-db")
def init_db_command():
    db.init_db()
    print("Tables created.")


@app.get("/")
@login_required
def home():
    return render_template("index.html")


@app.get("/api/conversations/<int:conversation_id>")
@login_required
def history(conversation_id):
    if not db.owns_conversation(session["user_id"], conversation_id):
        return jsonify(error="Chat not found."), 404
    return jsonify(db.get_messages(conversation_id))


@app.get("/api/conversations")
@login_required
def conversations():
    return jsonify(db.list_conversations(session["user_id"]))

@app.post("/api/conversations/<int:conversation_id>/delete")
@login_required
def delete_conversation(conversation_id):
    with db.connect() as conn:
        conn.execute(
            "DELETE FROM conversations WHERE id = %s AND user_id = %s",
            (conversation_id, session["user_id"]),
        )
    return jsonify(ok=True)


@app.post("/api/chat")
@login_required
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    conversation_id = data.get("conversation_id")
    if not message or len(message) > 4000:
        return jsonify(error="Type a message of up to 4000 characters."), 400
    if conversation_id is not None and not isinstance(conversation_id, int):
        return jsonify(error="Invalid conversation."), 400
    if conversation_id is not None and not db.owns_conversation(session["user_id"], conversation_id):
        return jsonify(error="Chat not found. Click New chat."), 404

    previous = db.get_messages(conversation_id) if conversation_id else []
    try:
        found = search(session["user_id"], message)
        prompt = message
        if found:
            excerpts = "\n\n".join(f"[{name}, page {page}] {text}" for name, page, text in found)
            """prompt = (
                "Excerpts from my PDFs:\n" + excerpts + "\n\nIf my question is about these "
                "documents, answer only from the excerpts, and say you couldn't find it if "
                "they don't cover it.\n\nQuestion: " + message
            )"""
            prompt = (
                 "Excerpts from my PDFs:\n" + excerpts + "\n\nIf my question is about these "
                 "documents, use only facts written in the excerpts. When listing items such as "
                 "tools or skills, include only those named there. Never add related or typical "
                 "ones. If something isn't there, say you couldn't find it.\n\nQuestion: " + message
            )
        #answer = ask_llm(previous[-10:] + [{"role": "user", "content": prompt}])
        answer = ask_llm(
            previous[-10:] + [{"role": "user", "content": prompt}],
            tasks.TOOLS,
            partial(tasks.run_tool, session["user_id"]),
        )


        if found:
            pages = sorted({f"{name} p.{page}" for name, page, _ in found})
            answer += "\n\nPages searched: " + ", ".join(pages)
    except Exception:
        app.logger.exception("Answering failed")
        return jsonify(error="Couldn't get an answer. Try again shortly."), 502

    conversation_id = db.save_exchange(session["user_id"], conversation_id, message, answer)
    return jsonify(conversation_id=conversation_id, reply=answer)


if __name__ == "__main__":
    app.run(debug=True)  # local development only
