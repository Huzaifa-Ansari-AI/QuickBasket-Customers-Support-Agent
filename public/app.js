const threadIdEl = document.getElementById("thread-id");
const chatWelcomeEl = document.getElementById("chat-welcome");
const chatMessagesEl = document.getElementById("chat-messages");
const chatStatusEl = document.getElementById("chat-status");
const chatStatusTextEl = document.getElementById("chat-status-text");
const retryBtnEl = document.getElementById("retry-btn");
const chatFormEl = document.getElementById("chat-form");
const chatInputEl = document.getElementById("chat-input");
const charCountEl = document.getElementById("char-count");
const sendBtnEl = document.getElementById("send-btn");
const newChatBtnEl = document.getElementById("new-chat-btn");
const refreshBtnEl = document.getElementById("refresh-btn");
const staffFeedbackEl = document.getElementById("staff-feedback");
const pendingListEl = document.getElementById("pending-list");
const ticketsBodyEl = document.getElementById("tickets-body");
const refundsBodyEl = document.getElementById("refunds-body");
const ticketSearchEl = document.getElementById("ticket-search");
const ticketPriorityEl = document.getElementById("ticket-priority-filter");
const approveDialogEl = document.getElementById("approve-dialog");
const approveDialogSummaryEl = document.getElementById("approve-dialog-summary");
const srAnnouncerEl = document.getElementById("sr-announcer");
const tabButtons = document.querySelectorAll(".tab-btn");
const chatSectionEl = document.getElementById("chat-section");
const staffSectionEl = document.getElementById("staff-section");

let threadId = makeThreadId();
let isSending = false;
let lastFailedMessage = "";
let ticketsCache = [];
let pendingConfirmAction = null;

function makeThreadId() {
  return "web-" + Math.random().toString(36).slice(2, 10);
}

function announce(text) {
  srAnnouncerEl.textContent = "";
  setTimeout(() => {
    srAnnouncerEl.textContent = text;
  }, 60);
}

function appendMessage(role, text) {
  const div = document.createElement("div");
  div.className = `msg msg-${role}`;

  const roleLabel = document.createElement("span");
  roleLabel.className = "msg-role";
  roleLabel.textContent =
    role === "user" ? "You" : role === "bot" ? "QuickBasket Copilot" : "Notice";

  const body = document.createElement("div");
  body.textContent = text;

  div.append(roleLabel, body);
  chatMessagesEl.appendChild(div);
  chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
}

function setStatus(text, { isError = false, showRetry = false } = {}) {
  if (!text) {
    chatStatusEl.hidden = true;
    chatStatusEl.classList.remove("is-error");
    chatStatusTextEl.textContent = "";
    retryBtnEl.hidden = true;
  } else {
    chatStatusEl.hidden = false;
    chatStatusEl.classList.toggle("is-error", isError);
    chatStatusTextEl.textContent = text;
    retryBtnEl.hidden = !showRetry;
  }
}

function setStaffFeedback(text, kind = "success") {
  if (!text) {
    staffFeedbackEl.hidden = true;
    staffFeedbackEl.textContent = "";
    staffFeedbackEl.className = "staff-feedback";
    return;
  }
  staffFeedbackEl.hidden = false;
  staffFeedbackEl.textContent = text;
  staffFeedbackEl.className = `staff-feedback is-${kind}`;
}

function updateCharCount() {
  charCountEl.textContent = `${chatInputEl.value.length} / 1000`;
}

function startNewChat() {
  threadId = makeThreadId();
  threadIdEl.textContent = threadId;
  chatMessagesEl.innerHTML = "";
  chatWelcomeEl.hidden = false;
  lastFailedMessage = "";
  setStatus("");
  appendMessage("bot", "Assalam-o-Alaikum! How can QuickBasket Support help you today?");
  chatInputEl.focus();
}

async function fetchJson(url, options = {}) {
  let resp;
  try {
    resp = await fetch(url, options);
  } catch {
    throw new Error("Network connection failed. Please check your internet and retry.");
  }
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || `Request failed (${resp.status})`);
  }
  return data;
}

function renderPending(pendingItems) {
  pendingListEl.innerHTML = "";
  if (!pendingItems.length) {
    const p = document.createElement("p");
    p.className = "empty-note";
    p.textContent = "No refunds waiting for approval.";
    pendingListEl.appendChild(p);
    return;
  }

  for (const item of pendingItems) {
    const card = document.createElement("div");
    card.className = "approval-card";

    const args = item.args || {};
    const amountLabel = item.amount != null ? `Rs ${item.amount}` : "Calculated on approval";

    const title = document.createElement("div");
    title.style.fontWeight = "600";
    title.textContent = `Pending Refund · Thread ${item.thread_id}`;

    const meta = document.createElement("div");
    meta.className = "approval-meta";
    meta.textContent = `Order: ${args.order_id || "-"} · SKU: ${args.sku || "-"} · Reason: ${args.reason || "-"} · Amount: ${amountLabel}`;

    const reasonInput = document.createElement("input");
    reasonInput.type = "text";
    reasonInput.setAttribute("aria-label", `Staff decision reason for ${item.thread_id}`);
    reasonInput.setAttribute("aria-invalid", "false");
    reasonInput.placeholder = "Staff reason (required for Reject, min 3 characters)";

    const errorEl = document.createElement("p");
    errorEl.className = "field-error";
    errorEl.hidden = true;
    errorEl.textContent = "Please enter a rejection reason of at least 3 characters.";

    reasonInput.addEventListener("input", () => {
      if (reasonInput.value.trim().length >= 3) {
        reasonInput.setAttribute("aria-invalid", "false");
        errorEl.hidden = true;
      }
    });

    const actions = document.createElement("div");
    actions.className = "approval-actions";

    const approveBtn = document.createElement("button");
    approveBtn.type = "button";
    approveBtn.className = "btn btn-primary";
    approveBtn.textContent = "Approve";

    const rejectBtn = document.createElement("button");
    rejectBtn.type = "button";
    rejectBtn.className = "btn btn-danger";
    rejectBtn.textContent = "Reject";

    const submitDecision = async (decision, reasonText) => {
      approveBtn.disabled = true;
      rejectBtn.disabled = true;
      try {
        const res = await fetchJson("/approve", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            thread_id: item.thread_id,
            decision,
            reason: reasonText,
          }),
        });
        setStaffFeedback(
          decision === "approve"
            ? `Approved refund for order ${args.order_id || item.thread_id}.`
            : `Rejected refund for order ${args.order_id || item.thread_id}.`,
          "success"
        );
        if (item.thread_id === threadId && res.reply) {
          appendMessage("bot", res.reply);
          setStatus("");
        }
      } catch (err) {
        setStaffFeedback(`Approval error: ${err.message}`, "error");
      } finally {
        await refreshDashboard();
      }
    };

    approveBtn.addEventListener("click", () => {
      approveDialogSummaryEl.textContent = `Order ${args.order_id || "-"} · SKU ${args.sku || "-"} · Reason: ${args.reason || "-"} · Amount: ${amountLabel}`;
      pendingConfirmAction = () => submitDecision("approve", reasonInput.value.trim());
      approveDialogEl.showModal();
    });

    rejectBtn.addEventListener("click", () => {
      const reasonText = reasonInput.value.trim();
      if (reasonText.length < 3) {
        reasonInput.setAttribute("aria-invalid", "true");
        errorEl.hidden = false;
        announce("Please enter a rejection reason of at least 3 characters.");
        reasonInput.focus();
        return;
      }
      submitDecision("reject", reasonText);
    });

    actions.append(approveBtn, rejectBtn);
    card.append(title, meta, reasonInput, errorEl, actions);
    pendingListEl.appendChild(card);
  }
}

approveDialogEl.addEventListener("close", () => {
  const decision = approveDialogEl.returnValue;
  approveDialogEl.returnValue = "";
  const action = pendingConfirmAction;
  pendingConfirmAction = null;
  if (decision === "confirm" && action) {
    action();
  }
});

function createPriorityBadge(priority) {
  const span = document.createElement("span");
  const normalized = ["urgent", "high", "normal", "low"].includes(priority) ? priority : "normal";
  span.className = `badge badge-${normalized}`;
  span.textContent = normalized;
  return span;
}

function renderTickets() {
  const query = ticketSearchEl.value.trim().toLowerCase();
  const priorityFilter = ticketPriorityEl.value;
  const filtered = ticketsCache.filter((row) => {
    if (priorityFilter !== "all" && row.priority !== priorityFilter) {
      return false;
    }
    if (!query) {
      return true;
    }
    const haystack = `${row.ticket_id || ""} ${row.order_id || ""} ${row.category || ""} ${row.summary || ""}`.toLowerCase();
    return haystack.includes(query);
  });

  ticketsBodyEl.innerHTML = "";
  if (!filtered.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 5;
    td.className = "empty-note";
    td.textContent = ticketsCache.length ? "No tickets match the current filter." : "No tickets created yet.";
    tr.appendChild(td);
    ticketsBodyEl.appendChild(tr);
    return;
  }

  for (const row of filtered) {
    const tr = document.createElement("tr");
    const cols = ["ticket_id", "priority", "category", "order_id", "summary"];
    for (const col of cols) {
      const td = document.createElement("td");
      if (col === "priority") {
        td.appendChild(createPriorityBadge(row[col]));
      } else {
        td.textContent = row[col] ?? "-";
      }
      tr.appendChild(td);
    }
    ticketsBodyEl.appendChild(tr);
  }
}

function renderRefunds(rows) {
  refundsBodyEl.innerHTML = "";
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 5;
    td.className = "empty-note";
    td.textContent = "No refunds issued yet.";
    tr.appendChild(td);
    refundsBodyEl.appendChild(tr);
    return;
  }
  const cols = ["refund_id", "order_id", "sku", "reason", "amount"];
  for (const row of rows) {
    const tr = document.createElement("tr");
    for (const col of cols) {
      const td = document.createElement("td");
      td.textContent = row[col] ?? "-";
      tr.appendChild(td);
    }
    refundsBodyEl.appendChild(tr);
  }
}

async function refreshDashboard() {
  refreshBtnEl.disabled = true;
  try {
    const [summary, pending, tickets, refunds] = await Promise.all([
      fetchJson("/logs/summary"),
      fetchJson("/approvals/pending"),
      fetchJson("/tickets"),
      fetchJson("/refunds"),
    ]);

    document.getElementById("m-in").textContent = String(summary.messages_in ?? 0);
    document.getElementById("m-blocked").textContent = String(summary.blocked ?? 0);
    document.getElementById("m-approved").textContent = String(summary.refunds_approved ?? 0);
    document.getElementById("m-rejected").textContent = String(summary.refunds_rejected ?? 0);
    document.getElementById("m-errors").textContent = String(summary.errors ?? 0);

    ticketsCache = tickets.tickets || [];
    renderPending(pending.pending || []);
    renderTickets();
    renderRefunds(refunds.refunds || []);
  } catch (err) {
    setStaffFeedback(`Dashboard refresh failed: ${err.message}`, "error");
  } finally {
    refreshBtnEl.disabled = false;
  }
}

async function sendChatMessage(rawText) {
  const message = rawText;
  if (isSending || !message.trim()) {
    return;
  }

  isSending = true;
  chatWelcomeEl.hidden = true;
  appendMessage("user", message);
  chatInputEl.value = "";
  updateCharCount();
  sendBtnEl.disabled = true;
  setStatus("Checking your request with QuickBasket Copilot...");

  try {
    const data = await fetchJson("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ thread_id: threadId, message }),
    });

    lastFailedMessage = "";
    if (data.status === "approval_required") {
      setStatus("Waiting for staff approval in the Staff Dashboard.");
      appendMessage("system", data.reply || "Refund request is awaiting staff approval.");
    } else {
      setStatus("");
      appendMessage("bot", data.reply || "(no reply)");
    }
  } catch (err) {
    lastFailedMessage = message;
    chatInputEl.value = message;
    updateCharCount();
    setStatus(`Unable to reach support: ${err.message}`, { isError: true, showRetry: true });
    appendMessage("system", `Unable to process message: ${err.message}`);
  } finally {
    isSending = false;
    sendBtnEl.disabled = false;
    await refreshDashboard();
  }
}

chatFormEl.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!chatInputEl.value.trim()) {
    setStatus("Please enter a message before sending.", { isError: true });
    chatInputEl.focus();
    return;
  }
  sendChatMessage(chatInputEl.value);
});

retryBtnEl.addEventListener("click", () => {
  if (lastFailedMessage) {
    sendChatMessage(lastFailedMessage);
  }
});

for (const chip of document.querySelectorAll(".chip-btn")) {
  chip.addEventListener("click", () => {
    const prompt = chip.getAttribute("data-prompt") || "";
    if (prompt) {
      sendChatMessage(prompt);
    }
  });
}

for (const btn of tabButtons) {
  btn.addEventListener("click", () => {
    const target = btn.getAttribute("data-tab");
    for (const b of tabButtons) {
      const active = b === btn;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    }
    chatSectionEl.classList.toggle("is-hidden-mobile", target !== "chat");
    staffSectionEl.classList.toggle("is-hidden-mobile", target !== "staff");
  });
}

chatInputEl.addEventListener("input", updateCharCount);
ticketSearchEl.addEventListener("input", renderTickets);
ticketPriorityEl.addEventListener("change", renderTickets);
newChatBtnEl.addEventListener("click", startNewChat);
refreshBtnEl.addEventListener("click", refreshDashboard);

startNewChat();
updateCharCount();
refreshDashboard();
