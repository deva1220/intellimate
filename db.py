import os
import psycopg


def connect():
    # Used as "with connect() as conn": commits on success, then closes
    return psycopg.connect(os.environ["DATABASE_URL"])


def init_db():
    with open("schema.sql") as f, connect() as conn:
        conn.execute(f.read())


def get_messages(conversation_id):
    with connect() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE conversation_id = %s ORDER BY id",
            (conversation_id,),
        ).fetchall()
    return [{"role": r, "content": c} for r, c in rows]


def save_exchange(conversation_id, question, answer):
    with connect() as conn:
        if conversation_id is None:
            conversation_id = conn.execute(
                "INSERT INTO conversations DEFAULT VALUES RETURNING id"
            ).fetchone()[0]
        for role, content in (("user", question), ("assistant", answer)):
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
                (conversation_id, role, content),
            )
    return conversation_id
