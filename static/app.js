const log = document.getElementById("log");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = form.querySelector("button");
const newChat = document.getElementById("new");
let conversationId = Number(localStorage.getItem("cid")) || null;

function add(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text; // textContent prevents script injection
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
  return div;
}

async function loadHistory() {
  if (!conversationId) return;
  const res = await fetch(`/api/conversations/${conversationId}`);
  if (res.ok) (await res.json()).forEach(m => add(m.role, m.content));
}

form.addEventListener("submit", async e => {
  e.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  add("user", message);
  input.value = "";
  send.disabled = newChat.disabled = true;
  const reply = add("assistant", "Thinking…");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, conversation_id: conversationId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    reply.textContent = data.reply;
    conversationId = data.conversation_id;
    localStorage.setItem("cid", conversationId);
  } catch (err) {
    reply.textContent = err.message || "Something went wrong. Try again.";
    reply.classList.add("error");
    input.value = message;
  }
  send.disabled = newChat.disabled = false;
  log.scrollTop = log.scrollHeight;
});

newChat.addEventListener("click", () => {
  localStorage.removeItem("cid");
  conversationId = null;
  log.textContent = "";
  input.focus();
});

loadHistory();
