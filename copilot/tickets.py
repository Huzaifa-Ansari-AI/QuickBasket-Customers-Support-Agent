"""Persistent support tickets, handover detection, and staff refund desk (T1-T13, X2-X4).

Accepts an injected TicketRepository (in-memory fake for unit tests, PostgreSQL
repository in production) and never creates a chat model internally.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from copilot.logs import log_event
from copilot.repositories import InMemoryTicketRepository
from copilot.store import Store
from copilot.triage import triage_message

SLA_HOURS: dict[str, int] = {
    "urgent": 1,
    "high": 4,
    "normal": 24,
    "low": 48,
}


def _to_utc(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return None
        parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    else:
        parsed = value
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _current_utc(clock: Any | None = None) -> datetime:
    if clock is not None and hasattr(clock, "now"):
        return _to_utc(clock.now()) or datetime.now(timezone.utc)
    return datetime.now(timezone.utc)


def calculate_due_at(priority: str, created_at: datetime | None = None) -> datetime:
    """Calculate UTC SLA response deadline from ticket priority (P2-B05)."""
    base = _to_utc(created_at) or datetime.now(timezone.utc)
    hours = SLA_HOURS.get(priority, 24)
    return base + timedelta(hours=hours)


def is_ticket_overdue(ticket: dict[str, Any] | None, *, now: datetime | None = None) -> bool:
    """Return True if an open ticket's UTC due_at deadline has passed (P2-B05)."""
    if not ticket or ticket.get("status") in ("resolved", "closed"):
        return False
    due = _to_utc(ticket.get("due_at"))
    if due is None:
        return False
    ref = _to_utc(now) or datetime.now(timezone.utc)
    return due < ref


def sort_tickets_by_sla(
    tickets: list[dict[str, Any]],
    *,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Sort tickets overdue-first, then earliest due_at, with undated tickets last."""
    ref = _to_utc(now) or datetime.now(timezone.utc)
    max_dt = datetime.max.replace(tzinfo=timezone.utc)

    def _sort_key(ticket: dict[str, Any]) -> tuple[int, int, datetime, str]:
        due = _to_utc(ticket.get("due_at"))
        if due is None:
            return (1, 1, max_dt, str(ticket.get("created_at") or ""))
        overdue = ticket.get("status") not in ("resolved", "closed") and due < ref
        return (0 if overdue else 1, 0, due, str(ticket.get("created_at") or ""))

    return sorted(tickets, key=_sort_key)

REASONS: tuple[str, ...] = (
    "safety",
    "legal",
    "asked_for_human",
    "refund_review",
    "cant_help",
    "not_found",
    "other",
)

STATUSES: tuple[str, ...] = (
    "open",
    "in_progress",
    "waiting_on_customer",
    "resolved",
    "closed",
)

MOVES: dict[str, frozenset[str]] = {
    "open": frozenset({"in_progress", "waiting_on_customer", "resolved", "closed"}),
    "in_progress": frozenset({"waiting_on_customer", "resolved", "closed"}),
    "waiting_on_customer": frozenset({"in_progress", "resolved", "closed"}),
    "resolved": frozenset({"in_progress", "closed"}),
    "closed": frozenset(),
}

_HANDOVER_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "safety",
        (
            "electric shock",
            "sparked",
            "spark",
            "caught fire",
            "fire",
            "smoke",
            "burn",
            "burned",
            "exploded",
            "explode",
            "poisoned",
            "allergic",
            "allergy",
            "current laga",
            "aag",
            "jala",
        ),
    ),
    (
        "legal",
        (
            "consumer court",
            "legal action",
            "lawyer",
            "attorney",
            "sue",
            "suing",
            "court",
            "police",
            "fia",
            "qanooni",
            "wakeel",
        ),
    ),
    (
        "asked_for_human",
        (
            "real person",
            "talk to a human",
            "speak to a human",
            "human agent",
            "talk to agent",
            "speak to staff",
            "talk to someone",
            "manager",
            "supervisor",
            "representative",
            "insan se baat",
            "kisi se baat",
            "human",
        ),
    ),
)

_CUSTOMER_HIDDEN_FIELDS = frozenset({"internal_note", "notes"})


def detect_handover(text: str) -> str | None:
    """Detect mandatory handover triggers in priority order: safety -> legal -> asked_for_human (T5)."""
    if not isinstance(text, str) or not text.strip():
        return None
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    for reason, phrases in _HANDOVER_PATTERNS:
        for phrase in phrases:
            if re.search(rf"\b{re.escape(phrase)}\b", normalized):
                return reason
    return None


def _strip_internal_fields(ticket: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in ticket.items() if k not in _CUSTOMER_HIDDEN_FIELDS}


class TicketDesk:
    """Service layer managing support tickets, deduplication, triage, and staff actions."""

    def __init__(
        self,
        repository: Any | None = None,
        model: Any | None = None,
        log_path: str | Path = "logs/copilot.jsonl",
        clock: Any | None = None,
    ) -> None:
        self.repository = repository if repository is not None else InMemoryTicketRepository(clock=clock)
        self.model = model
        self.log_path = Path(log_path)
        self.clock = clock

    def create(
        self,
        customer_id: str,
        summary: str,
        *,
        reason: str = "other",
        category: str = "other",
        priority: str = "normal",
        order_id: str | None = None,
        sku: str | None = None,
        amount: int | None = None,
        refund_reason: str | None = None,
        chat_summary: str = "",
        language: str | None = None,
        internal_note: str = "",
        model: Any | None = None,
    ) -> dict[str, Any]:
        """Create or deduplicate an open ticket, running triage with safe fallback (T4-T7)."""
        if reason not in REASONS:
            raise ValueError(f"Invalid ticket reason '{reason}'.")
        clean_summary = (summary or "").strip()[:200] or f"Support request ({reason})"

        # T7: Open-ticket deduplication per customer+order or customer+handover reason
        existing: dict[str, Any] | None = None
        if order_id and hasattr(self.repository, "find_open_by_order"):
            existing = self.repository.find_open_by_order(customer_id, order_id)
        elif reason in ("safety", "legal", "asked_for_human") and hasattr(
            self.repository, "find_open_by_reason"
        ):
            existing = self.repository.find_open_by_reason(customer_id, reason)

        if existing is not None:
            if hasattr(self.repository, "add_note"):
                self.repository.add_note(
                    existing["ticket_id"],
                    f"Follow-up: {clean_summary}",
                    author_type="customer",
                )
            dup = dict(existing)
            dup["deduplicated"] = True
            return dup

        final_category = category
        final_priority = priority
        needs_human = True

        triage_model = model if model is not None else self.model
        if triage_model is not None:
            try:
                triaged = triage_message(clean_summary, triage_model)
                final_category = triaged.category
                final_priority = triaged.priority
                needs_human = triaged.needs_human
            except Exception:
                # Safe fallback when triage fails (T6)
                final_category = category
                final_priority = priority
                needs_human = True

        if reason == "safety":
            final_priority = "urgent"
        elif reason in ("legal", "refund_review") and final_priority in ("low", "normal"):
            final_priority = "high"

        due_at = calculate_due_at(final_priority, _current_utc(self.clock))
        ticket = self.repository.create(
            customer_id=customer_id,
            summary=clean_summary,
            category=final_category,
            priority=final_priority,
            reason=reason,
            order_id=order_id,
            sku=sku,
            amount=amount,
            refund_reason=refund_reason,
            chat_summary=chat_summary[:500],
            language=language,
            internal_note=internal_note,
            needs_human=needs_human,
            due_at=due_at,
        )

        event_name = "escalated" if reason in ("safety", "legal", "asked_for_human") else "ticket_created"
        log_event(
            self.log_path,
            "ticket_created",
            level="INFO",
            customer_id=customer_id,
            ticket_id=ticket["ticket_id"],
            reason=reason,
            priority=final_priority,
        )
        if event_name == "escalated":
            log_event(
                self.log_path,
                "escalated",
                level="WARN",
                customer_id=customer_id,
                ticket_id=ticket["ticket_id"],
                reason=reason,
                priority=final_priority,
            )
        return ticket

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        return self.repository.get(ticket_id)

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        """Return customer-safe ticket views (never includes internal_note or staff notes, T10)."""
        return [_strip_internal_fields(t) for t in self.repository.for_customer(customer_id)]

    def open_tickets(self, *, now: datetime | None = None) -> list[dict[str, Any]]:
        ref = _to_utc(now) if now is not None else _current_utc(self.clock)
        return sort_tickets_by_sla(self.repository.open_tickets(), now=ref)

    def all_tickets(self) -> list[dict[str, Any]]:
        if hasattr(self.repository, "all_tickets"):
            return self.repository.all_tickets()
        return self.repository.open_tickets()

    def set_status(self, ticket_id: str, new_status: str) -> dict[str, Any]:
        if new_status not in STATUSES:
            raise ValueError(f"Invalid ticket status '{new_status}'.")
        current = self.get(ticket_id)
        if current is None:
            raise LookupError(f"Ticket '{ticket_id}' not found.")
        allowed = MOVES.get(current["status"], frozenset())
        if new_status not in allowed:
            raise ValueError(
                f"Invalid status transition from '{current['status']}' to '{new_status}'."
            )
        updated = self.repository.set_status(ticket_id, new_status)
        log_event(
            self.log_path,
            "ticket_updated",
            level="INFO",
            customer_id=updated.get("customer_id"),
            ticket_id=ticket_id,
            status=new_status,
        )
        return updated

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Reply text cannot be empty.")
        updated = self.repository.reply(ticket_id, cleaned)
        log_event(
            self.log_path,
            "ticket_updated",
            level="INFO",
            customer_id=updated.get("customer_id"),
            ticket_id=ticket_id,
            action="reply",
        )
        return updated

    def add_note(self, ticket_id: str, body: str, author_type: str = "staff") -> dict[str, Any]:
        return self.repository.add_note(ticket_id, body, author_type=author_type)


def approve_refund_ticket(
    desk: TicketDesk,
    store: Store,
    ticket_id: str,
    log_path: str | Path | None = None,
) -> dict[str, Any]:
    """Re-validate R7-R14 and approve a pending refund_review ticket (T12, ADR-09)."""
    ticket = desk.get(ticket_id)
    if ticket is None:
        return {"ok": False, "error": f"Ticket '{ticket_id}' not found."}
    if ticket.get("reason") != "refund_review":
        return {"ok": False, "error": f"Ticket '{ticket_id}' is not a refund review ticket."}
    if ticket.get("status") in ("resolved", "closed"):
        return {"ok": False, "error": f"Ticket '{ticket_id}' is already {ticket.get('status')}."}

    order_id = ticket.get("order_id") or ""
    sku = ticket.get("refund_sku") or ticket.get("sku") or ""
    refund_reason = ticket.get("refund_reason") or "damaged"

    res = store.issue_refund(order_id, sku, refund_reason)
    if not res.get("ok"):
        return {"ok": False, "error": res.get("error", "Refund validation failed.")}

    lp = Path(log_path) if log_path is not None else desk.log_path
    desk.reply(
        ticket_id,
        f"Your refund of Rs {res['amount']} has been approved (Refund ID: {res['refund_id']}).",
    )
    desk.add_note(ticket_id, f"Approved refund {res['refund_id']} for Rs {res['amount']}.", author_type="staff")
    desk.set_status(ticket_id, "resolved")
    log_event(
        lp,
        "refund_paid",
        level="INFO",
        customer_id=ticket.get("customer_id"),
        ticket_id=ticket_id,
        order_id=order_id,
        sku=sku,
        amount=res["amount"],
        refund_id=res["refund_id"],
    )
    return {"ok": True, "ticket_id": ticket_id, "refund_id": res["refund_id"], "amount": res["amount"]}


def reject_refund_ticket(
    desk: TicketDesk,
    ticket_id: str,
    reason: str,
    log_path: str | Path | None = None,
) -> dict[str, Any]:
    """Reject a pending refund_review ticket with a mandatory staff reason (T12)."""
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValueError("Rejection reason is required.")
    ticket = desk.get(ticket_id)
    if ticket is None:
        return {"ok": False, "error": f"Ticket '{ticket_id}' not found."}
    if ticket.get("status") in ("resolved", "closed"):
        return {"ok": False, "error": f"Ticket '{ticket_id}' is already {ticket.get('status')}."}

    lp = Path(log_path) if log_path is not None else desk.log_path
    desk.reply(ticket_id, f"Your refund request could not be approved: {clean_reason}")
    desk.add_note(ticket_id, f"Rejected refund: {clean_reason}", author_type="staff")
    desk.set_status(ticket_id, "resolved")
    log_event(
        lp,
        "ticket_updated",
        level="INFO",
        customer_id=ticket.get("customer_id"),
        ticket_id=ticket_id,
        action="refund_rejected",
    )
    return {"ok": True, "ticket_id": ticket_id, "reason": clean_reason}
