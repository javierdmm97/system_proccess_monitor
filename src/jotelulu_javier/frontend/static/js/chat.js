/**
 * AI Chat page — manages conversations and message rendering.
 */

const API = "/api/chat";
let currentConvId = null;

// ── Bootstrap ──────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", async () => {
  await checkStatus();
  await loadConversations();
  setupForm();
  document.getElementById("new-chat-btn")?.addEventListener("click", () => {
    currentConvId = null;
    clearMessages();
    document.querySelectorAll(".conv-item").forEach(el => el.classList.remove("active"));
  });
});

// ── Status ─────────────────────────────────────────────────────────────────

async function checkStatus() {
  try {
    const res = await fetch(`${API}/status`);
    const data = await res.json();
    const badge = document.getElementById("ai-status-badge");
    if (data.available) {
      badge.textContent = `AI: ${data.provider}${data.rag_enabled ? " + RAG" : ""}`;
      badge.style.background = "#1a4d2e";
      badge.style.color = "#3fb950";
    } else {
      badge.textContent = "AI: not configured";
      badge.style.background = "#2d1a1a";
      badge.style.color = "#f85149";
      document.getElementById("no-provider-banner").style.display = "block";
    }
  } catch { /* ignore */ }
}

// ── Conversations ──────────────────────────────────────────────────────────

async function loadConversations() {
  try {
    const res = await fetch(`${API}/conversations`);
    const convs = await res.json();
    renderConversationList(convs);
  } catch { /* ignore */ }
}

function renderConversationList(convs) {
  const list = document.getElementById("conv-list");
  list.innerHTML = "";
  for (const c of convs) {
    const li = document.createElement("li");
    li.className = "conv-item" + (c.id === currentConvId ? " active" : "");
    li.dataset.id = c.id;

    const title = document.createElement("span");
    title.textContent = c.title || "New Chat";
    title.style.overflow = "hidden";
    title.style.textOverflow = "ellipsis";
    title.style.minWidth = 0;

    const del = document.createElement("button");
    del.className = "conv-delete";
    del.textContent = "×";
    del.title = "Delete conversation";
    del.addEventListener("click", async e => {
      e.stopPropagation();
      await deleteConversation(c.id);
    });

    li.appendChild(title);
    li.appendChild(del);
    li.addEventListener("click", () => loadConversationMessages(c.id, c.title));
    list.appendChild(li);
  }
}

async function deleteConversation(id) {
  try {
    await fetch(`${API}/conversations/${id}`, { method: "DELETE" });
    if (currentConvId === id) {
      currentConvId = null;
      clearMessages();
    }
    await loadConversations();
  } catch { /* ignore */ }
}

async function loadConversationMessages(convId, title) {
  currentConvId = convId;
  clearMessages();

  document.querySelectorAll(".conv-item").forEach(el => {
    el.classList.toggle("active", Number(el.dataset.id) === convId);
  });

  try {
    const res = await fetch(`${API}/conversations/${convId}/messages`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const messages = await res.json();
    for (const msg of messages) {
      appendMessage(msg.role, msg.content);
    }
    if (messages.length === 0) {
      appendSystemMessage(`"${title}" — no messages yet.`);
    }
  } catch (err) {
    appendSystemMessage(`Could not load messages: ${err.message}`);
  }
}

// ── Messages ───────────────────────────────────────────────────────────────

function clearMessages() {
  document.getElementById("messages").innerHTML = "";
}

function appendMessage(role, content, ragSources = []) {
  const container = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = `message ${role}`;
  div.textContent = content;

  if (ragSources.length > 0) {
    const sources = document.createElement("div");
    sources.className = "rag-sources";
    sources.textContent = "Sources: " + ragSources.join(", ");
    div.appendChild(sources);
  }

  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function appendSystemMessage(text) {
  const container = document.getElementById("messages");
  const div = document.createElement("div");
  div.style.cssText = "color:#6e7681;font-style:italic;font-size:12px;padding:4px 0;text-align:center";
  div.textContent = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function showThinking() {
  const container = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = "message-thinking";
  div.id = "thinking-indicator";
  div.textContent = "Thinking…";
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function removeThinking() {
  document.getElementById("thinking-indicator")?.remove();
}

// ── Send ───────────────────────────────────────────────────────────────────

function setupForm() {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const btn = document.getElementById("send-btn");

  input?.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form?.requestSubmit();
    }
  });

  form?.addEventListener("submit", async e => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    input.value = "";
    btn.disabled = true;
    appendMessage("user", message);
    showThinking();

    try {
      const body = { message, conversation_id: currentConvId };
      const res = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      removeThinking();

      if (currentConvId === null) {
        currentConvId = data.conversation_id;
        await loadConversations();
      }

      appendMessage("assistant", data.content, data.rag_sources || []);
    } catch (err) {
      removeThinking();
      appendMessage("assistant", `Error: ${err.message}`);
    } finally {
      btn.disabled = false;
      input.focus();
    }
  });
}
