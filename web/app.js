/* QuickBasket Customer Web Chat (Phase 2, W1-W8) — talks solely to /api/* */
(() => {
  "use strict";

  const SESSION_KEY = "qb_customer_session";

  const state = {
    token: "",
    customerId: "",
    name: "",
    chatId: makeChatId(),
    busy: false,
  };

  const el = {
    loginView: document.getElementById("login-view"),
    appView: document.getElementById("app-view"),
    loginForm: document.getElementById("login-form"),
    customerIdInput: document.getElementById("customer-id"),
    phoneLast4Input: document.getElementById("phone-last4"),
    loginError: document.getElementById("login-error"),
    loginBtn: document.getElementById("login-btn"),
    customerLabel: document.getElementById("customer-label"),
    messages: document.getElementById("messages"),
    typing: document.getElementById("typing-indicator"),
    chatError: document.getElementById("chat-error"),
    ticketBanner: document.getElementById("ticket-banner"),
    chatForm: document.getElementById("chat-form"),
    messageInput: document.getElementById("message-input"),
    sendBtn: document.getElementById("send-btn"),
    humanBtn: document.getElementById("human-btn"),
    newChatBtn: document.getElementById("new-chat-btn"),
    logoutBtn: document.getElementById("logout-btn"),
    ticketsList: document.getElementById("tickets-list"),
    refreshTicketsBtn: document.getElementById("refresh-tickets-btn"),
  };

  function makeChatId() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID().slice(0, 12);
    }
    return "chat-" + Date.now().toString(36);
  }

  function showError(target, msg) {
    if (!msg) {
      target.hidden = true;
      target.textContent = "";
      return;
    }
    target.textContent = msg;
    target.hidden = false;
  }

  function setBusy(busy, statusText = "QuickBasket is typing...") {
    state.busy = busy;
    el.sendBtn.disabled = busy;
    el.humanBtn.disabled = busy;
    el.messageInput.disabled = busy;
    el.typing.textContent = statusText;
    el.typing.hidden = !busy;
  }

  function setStatus(statusText) {
    if (!state.busy) return;
    el.typing.textContent = statusText;
    el.typing.hidden = false;
  }

  function parseSseChunk(block) {
    let eventName = "message";
    const dataLines = [];
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (dataLines.length === 0) return null;
    try {
      return { eventName, payload: JSON.parse(dataLines.join("\n")) };
    } catch (_err) {
      return null;
    }
  }

  function saveSession() {
    try {
      sessionStorage.setItem(
        SESSION_KEY,
        JSON.stringify({ token: state.token, customerId: state.customerId, name: state.name })
      );
    } catch (_err) {
      /* sessionStorage unavailable */
    }
  }

  function clearSession() {
    state.token = "";
    state.customerId = "";
    state.name = "";
    state.chatId = makeChatId();
    try {
      sessionStorage.removeItem(SESSION_KEY);
    } catch (_err) {
      /* ignore */
    }
  }

  function renderView() {
    const loggedIn = Boolean(state.token);
    el.loginView.hidden = loggedIn;
    el.appView.hidden = !loggedIn;
    if (loggedIn) {
      el.customerLabel.textContent = state.name
        ? `${state.name} (${state.customerId})`
        : state.customerId;
    }
  }

  function extractParts(replyText) {
    let body = String(replyText || "");
    const sources = [];
    const ticketMatch = body.match(/\[Ticket\s+([^\]]+)\]/);
    let ticketNotice = "";
    if (ticketMatch) {
      ticketNotice = ticketMatch[1];
      body = body.replace(ticketMatch[0], "").trim();
    }
    const keptLines = [];
    for (const line of body.split("\n")) {
      if (line.trim().startsWith("From:")) {
        sources.push(line.trim());
      } else {
        keptLines.push(line);
      }
    }
    return { text: keptLines.join("\n").trim(), sources, ticketNotice };
  }

  function appendBubble(role, rawText) {
    const bubble = document.createElement("div");
    bubble.className = role === "user" ? "bubble bubble-user" : "bubble bubble-assistant";

    if (role === "assistant") {
      const parsed = extractParts(rawText);
      const bodyEl = document.createElement("div");
      bodyEl.textContent = parsed.text || rawText;
      bubble.appendChild(bodyEl);

      if (parsed.sources.length > 0) {
        const srcEl = document.createElement("div");
        srcEl.className = "sources";
        srcEl.textContent = parsed.sources.join(" | ");
        bubble.appendChild(srcEl);
      }

      if (parsed.ticketNotice) {
        el.ticketBanner.textContent = "Ticket created: " + parsed.ticketNotice;
        el.ticketBanner.hidden = false;
      }
    } else {
      bubble.textContent = rawText;
    }

    el.messages.appendChild(bubble);
    el.messages.scrollTop = el.messages.scrollHeight;
  }

  function resetChatMessages() {
    el.messages.replaceChildren();
    el.ticketBanner.hidden = true;
    showError(el.chatError, "");
    appendBubble(
      "assistant",
      "Hello! Ask me about your orders, delivery fees, help-center policies, or refunds."
    );
  }

  function renderTickets(tickets) {
    el.ticketsList.replaceChildren();
    if (!Array.isArray(tickets) || tickets.length === 0) {
      const empty = document.createElement("p");
      empty.className = "empty-state";
      empty.textContent = "No tickets yet.";
      el.ticketsList.appendChild(empty);
      return;
    }
    for (const item of tickets) {
      const card = document.createElement("article");
      card.className = "ticket-item";

      const meta = document.createElement("div");
      meta.className = "ticket-meta";
      const idEl = document.createElement("span");
      idEl.textContent = item.ticket_id || "Ticket";
      const statusEl = document.createElement("span");
      statusEl.className = "ticket-status";
      statusEl.textContent = item.status || "open";
      meta.appendChild(idEl);
      meta.appendChild(statusEl);
      card.appendChild(meta);

      const summary = document.createElement("div");
      summary.textContent = item.summary || "";
      card.appendChild(summary);

      if (item.staff_reply) {
        const reply = document.createElement("div");
        reply.className = "ticket-reply";
        reply.textContent = "Staff reply: " + item.staff_reply;
        card.appendChild(reply);
      }
      el.ticketsList.appendChild(card);
    }
  }

  async function fetchTickets() {
    if (!state.token) return;
    try {
      const res = await fetch("/api/tickets", {
        headers: { Authorization: `Bearer ${state.token}` },
      });
      if (res.status === 401) {
        clearSession();
        renderView();
        showError(el.loginError, "Your session expired. Please sign in again.");
        return;
      }
      if (!res.ok) return;
      const data = await res.json();
      renderTickets(data.tickets || []);
    } catch (_err) {
      /* ignore silent ticket refresh failure */
    }
  }

  async function sendMessageFallback(cleaned) {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${state.token}`,
      },
      body: JSON.stringify({ message: cleaned, chat_id: state.chatId }),
    });
    const data = await res.json().catch(() => ({}));
    if (res.status === 401) {
      clearSession();
      renderView();
      showError(el.loginError, "Your session expired. Please sign in again.");
      return;
    }
    if (!res.ok) {
      showError(el.chatError, data.detail || "Could not send message. Please try again.");
      el.messageInput.value = cleaned;
      return;
    }
    appendBubble("assistant", data.reply || "I did not get a response.");
    el.messageInput.value = "";
    await fetchTickets();
  }

  async function sendMessage(text) {
    const cleaned = String(text || "").trim();
    if (!cleaned || state.busy) return;

    showError(el.chatError, "");
    appendBubble("user", cleaned);
    setBusy(true, "QuickBasket is typing...");
    try {
      const res = await fetch("/api/chat/stream", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${state.token}`,
        },
        body: JSON.stringify({ message: cleaned, chat_id: state.chatId }),
      });
      if (res.status === 401) {
        clearSession();
        renderView();
        showError(el.loginError, "Your session expired. Please sign in again.");
        return;
      }
      if (res.status === 404 || res.status === 405 || !res.body) {
        await sendMessageFallback(cleaned);
        return;
      }
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        showError(el.chatError, data.detail || "Could not send message. Please try again.");
        el.messageInput.value = cleaned;
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let receivedFinal = false;

      const handleBlock = (block) => {
        const parsed = parseSseChunk(block);
        if (!parsed) return;
        if (parsed.eventName === "status" && parsed.payload.message) {
          setStatus(String(parsed.payload.message));
        } else if (parsed.eventName === "final") {
          receivedFinal = true;
          appendBubble("assistant", parsed.payload.reply || "I did not get a response.");
          el.messageInput.value = "";
        } else if (parsed.eventName === "error") {
          receivedFinal = true;
          showError(
            el.chatError,
            parsed.payload.detail || "Could not send message. Please try again."
          );
          el.messageInput.value = cleaned;
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true }).replaceAll("\r\n", "\n");
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";
        for (const block of parts) {
          handleBlock(block);
        }
      }
      buffer += decoder.decode().replaceAll("\r\n", "\n");
      if (buffer.trim()) {
        handleBlock(buffer);
      }

      if (!receivedFinal) {
        showError(el.chatError, "Connection ended before a reply arrived. Please try again.");
        el.messageInput.value = cleaned;
        return;
      }
      await fetchTickets();
    } catch (_err) {
      showError(el.chatError, "Network error. Please check your connection and try again.");
      el.messageInput.value = cleaned;
    } finally {
      setBusy(false);
    }
  }

  el.loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError(el.loginError, "");
    const customerId = el.customerIdInput.value.trim();
    const last4 = el.phoneLast4Input.value.trim();
    if (!customerId || last4.length !== 4) {
      showError(el.loginError, "Enter your customer ID and the last 4 digits of your phone.");
      return;
    }
    el.loginBtn.disabled = true;
    try {
      const res = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id: customerId, last4 }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showError(el.loginError, data.detail || "Sign in failed. Please check your details.");
        return;
      }
      state.token = data.token;
      state.customerId = data.customer_id;
      state.name = data.name || "";
      state.chatId = makeChatId();
      saveSession();
      renderView();
      resetChatMessages();
      await fetchTickets();
    } catch (_err) {
      showError(el.loginError, "Unable to reach the server. Please try again.");
    } finally {
      el.loginBtn.disabled = false;
    }
  });

  el.chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await sendMessage(el.messageInput.value);
  });

  el.humanBtn.addEventListener("click", async () => {
    await sendMessage("I would like to talk to a human agent.");
  });

  el.newChatBtn.addEventListener("click", () => {
    state.chatId = makeChatId();
    resetChatMessages();
  });

  el.refreshTicketsBtn.addEventListener("click", fetchTickets);

  el.logoutBtn.addEventListener("click", async () => {
    if (state.token) {
      try {
        await fetch("/api/logout", {
          method: "POST",
          headers: { Authorization: `Bearer ${state.token}` },
        });
      } catch (_err) {
        /* still clear local session */
      }
    }
    clearSession();
    el.phoneLast4Input.value = "";
    renderView();
  });

  // Restore active session if present
  try {
    const saved = JSON.parse(sessionStorage.getItem(SESSION_KEY) || "null");
    if (saved && saved.token && saved.customerId) {
      state.token = saved.token;
      state.customerId = saved.customerId;
      state.name = saved.name || "";
    }
  } catch (_err) {
    /* ignore */
  }
  renderView();
  if (state.token) {
    resetChatMessages();
    fetchTickets();
  }
})();
