import json
import os
from datetime import date

import requests

URL = "https://api.groq.com/openai/v1/chat/completions"
SYSTEM = (
    "You are IntelliMate, a helpful assistant. Answer clearly and briefly. Use plain text. "
    "For anything about the user's tasks, call the tools. Never say a task was added or "
    "changed unless a tool result confirms it."
)


def ask_llm(history, tools=None, run_tool=None):
    system = f"{SYSTEM} Today is {date.today():%A, %Y-%m-%d}."
    messages = [{"role": "system", "content": system}] + history
    for _ in range(5):  # limit the number of tool rounds
        body = {
            "model": os.environ.get("LLM_MODEL", "openai/gpt-oss-120b"),
            "messages": messages,
            "temperature": 0,
        }
        if tools:
            body["tools"] = tools
        response = requests.post(
            URL,
            headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
            json=body,
            timeout=60,
        )
        response.raise_for_status()
        reply = response.json()["choices"][0]["message"]
        calls = reply.get("tool_calls")
        if not calls:
            return reply["content"]
        messages.append({"role": "assistant", "content": reply.get("content") or "", "tool_calls": calls})
        for call in calls:
            try:
                args = json.loads(call["function"]["arguments"] or "{}")
                result = run_tool(call["function"]["name"], args)
            except (ValueError, KeyError, TypeError):
                result = {"error": "Invalid arguments."}
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
    return "I couldn't finish that. Please try rephrasing."
