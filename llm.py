import os
import requests

URL = "https://api.groq.com/openai/v1/chat/completions"
SYSTEM = "You are IntelliMate, a helpful assistant. Answer clearly and briefly. Use plain text."


def ask_llm(history):
    response = requests.post(
        URL,
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        json={
            "model": os.environ.get("LLM_MODEL", "openai/gpt-oss-120b"),
            "messages": [{"role": "system", "content": SYSTEM}] + history,
            "temperature": 0,
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
