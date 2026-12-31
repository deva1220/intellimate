const log = document.getElementById("log");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = form.querySelector("button");
const csrf = document.querySelector('meta[name="csrf-token"]').content;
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
  if (res.ok) {
    (await res.json()).forEach(m => add(m.role, m.content));
  } else if (res.status === 404) {
    // Saved chat belongs to another account or no longer exists
    localStorage.removeItem("cid");
    conversationId = null;
  }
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
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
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

const chats = document.getElementById("chats");

async function loadChats() {
  const res = await fetch("/api/conversations");
  if (!res.ok) return;
  chats.replaceChildren(new Option("Past chats", ""));
  (await res.json()).forEach(c => chats.add(new Option(c.title, c.id)));
  chats.value = conversationId || "";
}

chats.addEventListener("change", () => {
  if (!chats.value || send.disabled) return;
  conversationId = Number(chats.value);
  localStorage.setItem("cid", conversationId);
  log.textContent = "";
  loadHistory();
});

form.addEventListener("submit", () => (chats.disabled = true));
new MutationObserver(() => {
  chats.disabled = send.disabled;
  if (!send.disabled) loadChats();
}).observe(send, { attributes: true });
newChat.addEventListener("click", () => (chats.value = ""));

loadHistory().then(loadChats);

document.getElementById("delete").addEventListener("click", async () => {
  if (!conversationId || send.disabled) return;
  if (!confirm("Delete this chat permanently?")) return;
  const res = await fetch(`/api/conversations/${conversationId}/delete`, {
    method: "POST",
    headers: { "X-CSRFToken": csrf }
  });
  if (!res.ok) return alert("Couldn't delete the chat.");
  newChat.click();
  loadChats();
});
