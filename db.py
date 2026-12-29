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


def save_exchange(user_id, conversation_id, question, answer):
    with connect() as conn:
        if conversation_id is None:
            conversation_id = conn.execute(
                "INSERT INTO conversations (user_id) VALUES (%s) RETURNING id",
                (user_id,),
            ).fetchone()[0]
        for role, content in (("user", question), ("assistant", answer)):
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (%s, %s, %s)",
                (conversation_id, role, content),
            )
    return conversation_id


def owns_conversation(user_id, conversation_id):
    with connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s",
            (conversation_id, user_id),
        ).fetchone()
    return row is not None


def create_user(username, password_hash):
    """Return the new user's id, or None if the username is taken."""
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s) "
            "ON CONFLICT (username) DO NOTHING RETURNING id",
            (username, password_hash),
        ).fetchone()
    return row[0] if row else None


def find_user(username):
    with connect() as conn:
        return conn.execute(
            "SELECT id, password_hash FROM users WHERE username = %s", (username,)
        ).fetchone()
def list_conversations(user_id):
    with connect() as conn:
        rows = conn.execute(
            "SELECT c.id, (SELECT left(content, 40) FROM messages m "
            "WHERE m.conversation_id = c.id ORDER BY m.id LIMIT 1) "
            "FROM conversations c WHERE c.user_id = %s ORDER BY c.id DESC",
            (user_id,),
        ).fetchall()
    return [{"id": i, "title": t} for i, t in rows]
