const threadIdEl = document.getElementById("thread-id");
const chatMessagesEl = document.getElementById("chat-messages");
const chatStatusEl = document.getElementById("chat-status");
const chatFormEl = document.getElementById("chat-form");
const chatInputEl = document.getElementById("chat-input");
const sendBtnEl = document.getElementById("send-btn");
const newChatBtnEl = document.getElementById("new-chat-btn");
const refreshBtnEl = document.getElementById("refresh-btn");
const pendingListEl = document.getElementById("pending-list");
const ticketsBodyEl = document.getElementById("tickets-body");
const refundsBodyEl = document.getElementById("refunds-body");

let threadId = makeThreadId();

function makeThreadId() {
  return "web-" + Math.random().toString(36).slice(2, 10);
}

function appendMessage(role, text) {
  const div = document.createElement("div");
  div.className = `msg msg-${role}`;
  div.textContent = text;
  chatMessagesEl.appendChild(div);
  chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
}

function setStatus(text) {
  if (!text) {
    chatStatusEl.hidden = true;
    chatStatusEl.textContent = "";
  } else {
    chatStatusEl.hidden = false;
    chatStatusEl.textContent = text;
  }
}

function startNewChat() {
  threadId = makeThreadId();
  threadIdEl.textContent = threadId;
  chatMessagesEl.innerHTML = "";
  setStatus("");
  appendMessage("bot", "Assalam-o-Alaikum! How can QuickBasket Support help you today?");
}

async function fetchJson(url, options = {}) {
  const resp = await fetch(url, options);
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

    const title = document.createElement("div");
    const args = item.args || {};
    title.textContent = `Thread ${item.thread_id}: ${item.tool} (Order ${args.order_id || "-"}, SKU ${args.sku || "-"}, Reason: ${args.reason || "-"})`;

    const reasonInput = document.createElement("input");
    reasonInput.type = "text";
    reasonInput.placeholder = "Staff reason (optional for approve, recommended for reject)";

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

    const submitDecision = async (decision) => {
      approveBtn.disabled = true;
      rejectBtn.disabled = true;
      try {
        const res = await fetchJson("/approve", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            thread_id: item.thread_id,
            decision,
            reason: reasonInput.value.trim(),
          }),
        });
        if (item.thread_id === threadId && res.reply) {
          appendMessage("bot", res.reply);
          setStatus("");
        }
      } catch (err) {
        setStatus(`Approval error: ${err.message}`);
      } finally {
        await refreshDashboard();
      }
    };

    approveBtn.addEventListener("click", () => submitDecision("approve"));
    rejectBtn.addEventListener("click", () => submitDecision("reject"));

    actions.append(approveBtn, rejectBtn);
    card.append(title, reasonInput, actions);
    pendingListEl.appendChild(card);
  }
}

function renderTable(tbody, rows, cols, emptyText) {
  tbody.innerHTML = "";
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = cols.length;
    td.className = "empty-note";
    td.textContent = emptyText;
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }
  for (const row of rows) {
    const tr = document.createElement("tr");
    for (const col of cols) {
      const td = document.createElement("td");
      td.textContent = row[col] ?? "-";
      tr.appendChild(td);
    }
    tbody.appendChild(tr);
  }
}

async function refreshDashboard() {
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

    renderPending(pending.pending || []);
    renderTable(
      ticketsBodyEl,
      tickets.tickets || [],
      ["ticket_id", "priority", "category", "order_id", "summary"],
      "No tickets created yet."
    );
    renderTable(
      refundsBodyEl,
      refunds.refunds || [],
      ["refund_id", "order_id", "sku", "reason", "amount"],
      "No refunds issued yet."
    );
  } catch (err) {
    setStatus(`Dashboard refresh failed: ${err.message}`);
  }
}

chatFormEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInputEl.value;
  if (!message.trim()) {
    return;
  }

  appendMessage("user", message);
  chatInputEl.value = "";
  sendBtnEl.disabled = true;
  setStatus("Copilot is checking...");

  try {
    const data = await fetchJson("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ thread_id: threadId, message }),
    });

    if (data.status === "approval_required") {
      setStatus("Waiting for staff approval in the Staff Dashboard.");
      appendMessage("system", data.reply || "Refund request is awaiting staff approval.");
    } else {
      setStatus("");
      appendMessage("bot", data.reply || "(no reply)");
    }
  } catch (err) {
    setStatus(`Error: ${err.message}`);
    appendMessage("system", `Unable to process message: ${err.message}`);
  } finally {
    sendBtnEl.disabled = false;
    await refreshDashboard();
  }
});

newChatBtnEl.addEventListener("click", startNewChat);
refreshBtnEl.addEventListener("click", refreshDashboard);

startNewChat();
refreshDashboard();
