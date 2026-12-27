from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

import db
from llm import ask_llm

load_dotenv()
app = Flask(__name__)


@app.cli.command("init-db")
def init_db_command():
    db.init_db()
    print("Tables created.")


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/conversations/<int:conversation_id>")
def history(conversation_id):
    # Stage 2 must check that this conversation belongs to the logged-in user
    return jsonify(db.get_messages(conversation_id))


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    conversation_id = data.get("conversation_id")
    if not message or len(message) > 4000:
        return jsonify(error="Type a message of up to 4000 characters."), 400
    if conversation_id is not None and not isinstance(conversation_id, int):
        return jsonify(error="Invalid conversation."), 400

    previous = db.get_messages(conversation_id) if conversation_id else []
    try:
        answer = ask_llm(previous[-10:] + [{"role": "user", "content": message}])
    except Exception:
        app.logger.exception("LLM request failed")
        return jsonify(error="The AI service didn't respond. Try again shortly."), 502

    conversation_id = db.save_exchange(conversation_id, message, answer)
    return jsonify(conversation_id=conversation_id, reply=answer)


if __name__ == "__main__":
    app.run(debug=True)  # local development only
