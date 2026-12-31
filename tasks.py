from datetime import date

import db


def tool(name, description, properties, required=()):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(required)},
    }}


TOOLS = [
    tool("create_task", "Add a task to the user's list.",
         {"title": {"type": "string"},
          "due_date": {"type": "string", "description": "YYYY-MM-DD, only if given"}},
         ["title"]),
    tool("list_tasks", "Get all of the user's tasks with their ids and status.", {}),
    tool("set_task_done", "Mark a task done or not done. Get the id from list_tasks.",
         {"task_id": {"type": "integer"}, "done": {"type": "boolean"}},
         ["task_id", "done"]),
]


def run_tool(user_id, name, args):
    # user_id comes from the login session, never from the model
    with db.connect() as conn:
        if name == "create_task":
            title = str(args.get("title", "")).strip()
            if not title:
                return {"error": "A title is required."}
            due = args.get("due_date")
            due = date.fromisoformat(due) if due else None
            task_id = conn.execute(
                "INSERT INTO tasks (user_id, title, due_date) VALUES (%s, %s, %s) RETURNING id",
                (user_id, title, due),
            ).fetchone()[0]
            return {"created": task_id, "title": title, "due_date": str(due) if due else None}
        if name == "list_tasks":
            rows = conn.execute(
                "SELECT id, title, due_date, done FROM tasks WHERE user_id = %s ORDER BY id",
                (user_id,),
            ).fetchall()
            return [{"id": i, "title": t, "due_date": str(d) if d else None, "done": x}
                    for i, t, d, x in rows]
        if name == "set_task_done":
            done = args.get("done")
            if not isinstance(done, bool):
                return {"error": "done must be true or false."}
            row = conn.execute(
                "UPDATE tasks SET done = %s WHERE id = %s AND user_id = %s RETURNING title",
                (done, int(args["task_id"]), user_id),
            ).fetchone()
            return {"updated": row[0], "done": done} if row else {"error": "Task not found."}
    return {"error": "Unknown tool."}
