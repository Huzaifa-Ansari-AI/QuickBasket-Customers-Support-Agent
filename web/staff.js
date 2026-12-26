/* QuickBasket Staff Web Portal (Phase 2, P2-B02) — talks solely to /api/staff/* */
(() => {
  "use strict";

  const SESSION_KEY = "qb_staff_session";

  const state = {
    token: "",
    filter: "all",
    selectedId: "",
  };

  const el = {
    loginView: document.getElementById("staff-login-view"),
    appView: document.getElementById("staff-app-view"),
    loginForm: document.getElementById("staff-login-form"),
    passwordInput: document.getElementById("staff-password"),
    loginError: document.getElementById("staff-login-error"),
    loginBtn: document.getElementById("staff-login-btn"),
    refreshBtn: document.getElementById("staff-refresh-btn"),
    logoutBtn: document.getElementById("staff-logout-btn"),
    filterBtns: Array.from(document.querySelectorAll(".filter-btn")),
    countAll: document.getElementById("count-all"),
    countPending: document.getElementById("count-pending"),
    countResolved: document.getElementById("count-resolved"),
    ticketList: document.getElementById("staff-ticket-list"),
    statusBanner: document.getElementById("staff-status-banner"),
    actionError: document.getElementById("staff-action-error"),
    detailEmpty: document.getElementById("detail-empty"),
    detailContent: document.getElementById("detail-content"),
    detailHeading: document.getElementById("detail-heading"),
    detailStatusBadge: document.getElementById("detail-status-badge"),
    detailMeta: document.getElementById("detail-meta"),
    detailSummary: document.getElementById("detail-summary"),
    detailNotes: document.getElementById("detail-notes"),
    replyForm: document.getElementById("staff-reply-form"),
    replyInput: document.getElementById("staff-reply-input"),
    statusForm: document.getElementById("staff-status-form"),
    statusSelect: document.getElementById("staff-status-select"),
    statusBtn: document.getElementById("staff-status-btn"),
    refundPanel: document.getElementById("refund-review-panel"),
    refundInfo: document.getElementById("refund-review-info"),
    approveBtn: document.getElementById("staff-approve-btn"),
    rejectForm: document.getElementById("staff-reject-form"),
    rejectReasonInput: document.getElementById("staff-reject-reason"),
  };

  function showMessage(target, text) {
    if (!text) {
      target.hidden = true;
      target.textContent = "";
      return;
    }
    target.textContent = text;
    target.hidden = false;
  }

  function clearSession() {
    state.token = "";
    state.selectedId = "";
    try {
      sessionStorage.removeItem(SESSION_KEY);
    } catch (_err) {
      /* ignore */
    }
  }

  function saveSession() {
    try {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify({ token: state.token }));
    } catch (_err) {
      /* ignore */
    }
  }

  function renderView() {
    const signedIn = Boolean(state.token);
    el.loginView.hidden = signedIn;
    el.appView.hidden = !signedIn;
  }

  async function staffFetch(url, options = {}) {
    const headers = {
      ...(options.headers || {}),
      Authorization: `Bearer ${state.token}`,
    };
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
      clearSession();
      renderView();
      showMessage(el.loginError, "Your staff session expired. Please sign in again.");
      return null;
    }
    return res;
  }

  function updateFilterButtons() {
    for (const btn of el.filterBtns) {
      const active = btn.dataset.filter === state.filter;
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function renderTicketList(tickets) {
    if (!Array.isArray(tickets) || tickets.length === 0) {
      const empty = document.createElement("p");
      empty.className = "empty-state";
      empty.textContent = "No tickets in this view.";
      el.ticketList.replaceChildren(empty);
      return;
    }
    const items = tickets.map((t) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ticket-item ticket-btn";
      if (t.ticket_id === state.selectedId) {
        btn.classList.add("is-selected");
      }
      btn.addEventListener("click", () => selectTicket(t.ticket_id));

      const meta = document.createElement("div");
      meta.className = "ticket-meta";
      const idEl = document.createElement("span");
      idEl.textContent = `${t.ticket_id} · ${t.customer_id || ""}`;
      const badge = document.createElement("span");
      badge.className = "ticket-status";
      badge.textContent = t.status || "open";
      meta.appendChild(idEl);
      meta.appendChild(badge);
      btn.appendChild(meta);

      const sum = document.createElement("div");
      sum.textContent = t.summary || "";
      btn.appendChild(sum);

      const sub = document.createElement("div");
      sub.className = "subtitle";
      sub.textContent = `Priority: ${t.priority || "normal"} · Reason: ${t.reason || "other"}`;
      btn.appendChild(sub);

      return btn;
    });
    el.ticketList.replaceChildren(...items);
  }

  function renderDetail(ticket) {
    el.detailEmpty.hidden = true;
    el.detailContent.hidden = false;
    el.detailHeading.textContent = `Ticket ${ticket.ticket_id}`;
    el.detailStatusBadge.textContent = ticket.status || "open";
    el.detailSummary.textContent = ticket.summary || "";

    const metaRows = [
      ["Customer", ticket.customer_id || "—"],
      ["Order", ticket.order_id || "—"],
      ["Category", ticket.category || "—"],
      ["Priority", ticket.priority || "—"],
      ["Reason", ticket.reason || "—"],
      ["Staff Reply", ticket.staff_reply || "No reply yet"],
    ];
    const dlNodes = [];
    for (const [label, value] of metaRows) {
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      dd.textContent = String(value);
      dlNodes.push(dt, dd);
    }
    el.detailMeta.replaceChildren(...dlNodes);

    const notes = Array.isArray(ticket.notes) ? ticket.notes : [];
    if (notes.length === 0 && !ticket.internal_note) {
      const empty = document.createElement("p");
      empty.className = "empty-state";
      empty.textContent = "No internal notes.";
      el.detailNotes.replaceChildren(empty);
    } else {
      const nodes = [];
      if (ticket.internal_note) {
        const p = document.createElement("p");
        p.className = "note-item";
        p.textContent = ticket.internal_note;
        nodes.push(p);
      }
      for (const n of notes) {
        const p = document.createElement("p");
        p.className = "note-item";
        p.textContent = `[${n.author_type || "staff"}] ${n.body || ""}`;
        nodes.push(p);
      }
      el.detailNotes.replaceChildren(...nodes);
    }

    const transitions = Array.isArray(ticket.allowed_transitions) ? ticket.allowed_transitions : [];
    if (transitions.length === 0) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "No further transitions (closed)";
      el.statusSelect.replaceChildren(opt);
      el.statusSelect.disabled = true;
      el.statusBtn.disabled = true;
    } else {
      const opts = transitions.map((st) => {
        const opt = document.createElement("option");
        opt.value = st;
        opt.textContent = st;
        return opt;
      });
      el.statusSelect.replaceChildren(...opts);
      el.statusSelect.disabled = false;
      el.statusBtn.disabled = false;
    }

    const canReviewRefund =
      ticket.reason === "refund_review" &&
      ticket.status !== "resolved" &&
      ticket.status !== "closed";
    el.refundPanel.hidden = !canReviewRefund;
    if (canReviewRefund) {
      const sku = ticket.refund_sku || ticket.sku || "item";
      const amt = ticket.refund_amount ?? ticket.amount ?? "?";
      el.refundInfo.textContent = `Order ${ticket.order_id || "—"}, SKU ${sku}, Rs ${amt}.`;
    }
  }

  async function loadTickets() {
    if (!state.token) return;
    showMessage(el.actionError, "");
    try {
      const res = await staffFetch(
        `/api/staff/tickets?status_filter=${encodeURIComponent(state.filter)}`
      );
      if (!res) return;
      if (!res.ok) {
        showMessage(el.actionError, "Could not load tickets.");
        return;
      }
      const data = await res.json();
      const counts = data.counts || {};
      el.countAll.textContent = String(counts.all ?? 0);
      el.countPending.textContent = String(counts.pending ?? 0);
      el.countResolved.textContent = String(counts.resolved ?? 0);
      renderTicketList(data.tickets || []);
    } catch (_err) {
      showMessage(el.actionError, "Network error loading tickets.");
    }
  }

  async function selectTicket(ticketId) {
    state.selectedId = ticketId;
    showMessage(el.actionError, "");
    showMessage(el.statusBanner, "");
    try {
      const res = await staffFetch(`/api/staff/tickets/${encodeURIComponent(ticketId)}`);
      if (!res) return;
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showMessage(el.actionError, data.detail || "Could not load ticket details.");
        return;
      }
      renderDetail(data);
      await loadTickets();
    } catch (_err) {
      showMessage(el.actionError, "Network error loading ticket details.");
    }
  }

  el.loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showMessage(el.loginError, "");
    const password = el.passwordInput.value;
    if (!password) {
      showMessage(el.loginError, "Enter the staff password.");
      return;
    }
    el.loginBtn.disabled = true;
    try {
      const res = await fetch("/api/staff/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showMessage(el.loginError, data.detail || "Staff sign in failed.");
        return;
      }
      state.token = data.token;
      el.passwordInput.value = "";
      saveSession();
      renderView();
      await loadTickets();
    } catch (_err) {
      showMessage(el.loginError, "Unable to reach the server.");
    } finally {
      el.loginBtn.disabled = false;
    }
  });

  el.logoutBtn.addEventListener("click", async () => {
    if (state.token) {
      try {
        await fetch("/api/staff/logout", {
          method: "POST",
          headers: { Authorization: `Bearer ${state.token}` },
        });
      } catch (_err) {
        /* ignore */
      }
    }
    clearSession();
    renderView();
  });

  el.refreshBtn.addEventListener("click", loadTickets);

  for (const btn of el.filterBtns) {
    btn.addEventListener("click", async () => {
      state.filter = btn.dataset.filter || "all";
      updateFilterButtons();
      await loadTickets();
    });
  }

  el.replyForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.selectedId) return;
    const reply = el.replyInput.value.trim();
    if (!reply) {
      showMessage(el.actionError, "Enter a reply message.");
      return;
    }
    const res = await staffFetch(`/api/staff/tickets/${encodeURIComponent(state.selectedId)}/reply`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reply }),
    });
    if (!res) return;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showMessage(el.actionError, data.detail || "Could not send reply.");
      return;
    }
    el.replyInput.value = "";
    showMessage(el.statusBanner, "Reply saved.");
    await selectTicket(state.selectedId);
  });

  el.statusForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.selectedId || !el.statusSelect.value) return;
    const res = await staffFetch(
      `/api/staff/tickets/${encodeURIComponent(state.selectedId)}/status`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: el.statusSelect.value }),
      }
    );
    if (!res) return;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showMessage(el.actionError, data.detail || "Status update rejected.");
      return;
    }
    showMessage(el.statusBanner, `Status updated to ${data.status}.`);
    await selectTicket(state.selectedId);
  });

  el.approveBtn.addEventListener("click", async () => {
    if (!state.selectedId) return;
    const res = await staffFetch(
      `/api/staff/tickets/${encodeURIComponent(state.selectedId)}/approve`,
      { method: "POST" }
    );
    if (!res) return;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showMessage(el.actionError, data.detail || "Refund approval failed.");
      return;
    }
    showMessage(el.statusBanner, `Refund ${data.refund_id} approved (Rs ${data.amount}).`);
    await selectTicket(state.selectedId);
  });

  el.rejectForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.selectedId) return;
    const reason = el.rejectReasonInput.value.trim();
    if (!reason) {
      showMessage(el.actionError, "Rejection reason is required.");
      return;
    }
    const res = await staffFetch(
      `/api/staff/tickets/${encodeURIComponent(state.selectedId)}/reject`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason }),
      }
    );
    if (!res) return;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showMessage(el.actionError, data.detail || "Refund rejection failed.");
      return;
    }
    el.rejectReasonInput.value = "";
    showMessage(el.statusBanner, "Refund rejected.");
    await selectTicket(state.selectedId);
  });

  // Restore session if present
  try {
    const saved = JSON.parse(sessionStorage.getItem(SESSION_KEY) || "null");
    if (saved && saved.token) {
      state.token = saved.token;
    }
  } catch (_err) {
    /* ignore */
  }
  renderView();
  updateFilterButtons();
  if (state.token) {
    loadTickets();
  }
})();
