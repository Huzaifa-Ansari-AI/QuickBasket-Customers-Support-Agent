"""Repository protocols and in-memory implementations for Phase 2 (ADR-02, ADR-08).

PostgreSQL-backed implementations are wired in P2-M06. Keeping explicit protocols
lets unit tests stay completely offline without global mutable state.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of a session token (never store raw tokens)."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _utc_now(clock: Any | None) -> datetime:
    if clock is not None and hasattr(clock, "now"):
        return clock.now()
    return datetime.now(timezone.utc)


class SessionRepository(Protocol):
    """Contract for hashed customer session storage."""

    def create(self, customer_id: str, ttl_minutes: int = 60) -> str:
        """Create a session and return the raw high-entropy Bearer token once."""
        ...

    def get_customer_id(self, raw_token: str) -> str | None:
        """Return customer_id if token exists, is not revoked, and has not expired."""
        ...

    def revoke(self, raw_token: str) -> None:
        """Revoke the session matching raw_token."""
        ...


class TicketRepository(Protocol):
    """Contract for persistent customer support ticket storage."""

    def create(
        self,
        *,
        customer_id: str,
        summary: str,
        category: str,
        priority: str,
        reason: str = "other",
        order_id: str | None = None,
        sku: str | None = None,
        amount: int | None = None,
    ) -> dict[str, Any]: ...

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]: ...


class RateLimitRepository(Protocol):
    """Contract for multi-instance login lockout, message limits, and refund-call limits."""

    def is_login_locked(self, customer_id: str) -> bool: ...

    def record_login_failure(self, customer_id: str) -> None: ...

    def clear_login_failures(self, customer_id: str) -> None: ...

    def allow_message(self, customer_id: str, limit: int = 20) -> bool: ...

    def allow_refund_attempt(self, thread_id: str, limit: int = 2) -> bool: ...


class InMemorySessionRepository:
    """In-memory SessionRepository for offline tests and pre-DB local development."""

    def __init__(self, clock: Any | None = None) -> None:
        self._clock = clock
        self._sessions: dict[str, dict[str, Any]] = {}

    def create(self, customer_id: str, ttl_minutes: int = 60) -> str:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hash_token(raw_token)
        now = _utc_now(self._clock)
        self._sessions[token_hash] = {
            "customer_id": customer_id,
            "created_at": now,
            "expires_at": now + timedelta(minutes=ttl_minutes),
            "revoked": False,
        }
        return raw_token

    def get_customer_id(self, raw_token: str) -> str | None:
        if not raw_token:
            return None
        record = self._sessions.get(hash_token(raw_token))
        if record is None or record["revoked"]:
            return None
        if _utc_now(self._clock) >= record["expires_at"]:
            return None
        return str(record["customer_id"])

    def revoke(self, raw_token: str) -> None:
        if not raw_token:
            return
        record = self._sessions.get(hash_token(raw_token))
        if record is not None:
            record["revoked"] = True


class InMemoryTicketRepository:
    """In-memory TicketRepository supporting TicketDesk operations offline."""

    def __init__(self, clock: Any | None = None) -> None:
        self._clock = clock
        self._tickets: list[dict[str, Any]] = []
        self._notes: dict[str, list[dict[str, Any]]] = {}

    def create(
        self,
        *,
        customer_id: str,
        summary: str,
        category: str,
        priority: str,
        reason: str = "other",
        order_id: str | None = None,
        sku: str | None = None,
        amount: int | None = None,
        refund_reason: str | None = None,
        chat_summary: str = "",
        language: str | None = None,
        internal_note: str = "",
        needs_human: bool = True,
        due_at: datetime | None = None,
    ) -> dict[str, Any]:
        ticket_id = f"T-{len(self._tickets) + 1:04d}"
        now = _utc_now(self._clock).isoformat()
        record = {
            "ticket_id": ticket_id,
            "customer_id": customer_id,
            "summary": summary,
            "category": category,
            "priority": priority,
            "reason": reason,
            "status": "open",
            "order_id": order_id,
            "sku": sku,
            "refund_sku": sku,
            "amount": amount,
            "refund_amount": amount,
            "refund_reason": refund_reason,
            "chat_summary": chat_summary,
            "language": language,
            "staff_reply": "",
            "internal_note": internal_note,
            "needs_human": needs_human,
            "due_at": due_at.isoformat() if due_at is not None else None,
            "created_at": now,
            "updated_at": now,
        }
        self._tickets.append(record)
        self._notes[ticket_id] = []
        return dict(record)

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        for t in self._tickets:
            if t["ticket_id"] == ticket_id:
                out = dict(t)
                out["notes"] = [dict(n) for n in self._notes.get(ticket_id, [])]
                return out
        return None

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        return [dict(t) for t in self._tickets if t["customer_id"] == customer_id]

    def open_tickets(self) -> list[dict[str, Any]]:
        return [dict(t) for t in self._tickets if t["status"] not in ("resolved", "closed")]

    def all_tickets(self) -> list[dict[str, Any]]:
        return [dict(t) for t in self._tickets]

    def find_open_by_order(self, customer_id: str, order_id: str) -> dict[str, Any] | None:
        for t in self._tickets:
            if (
                t["customer_id"] == customer_id
                and t["order_id"] == order_id
                and t["status"] not in ("resolved", "closed")
            ):
                return dict(t)
        return None

    def find_open_by_reason(self, customer_id: str, reason: str) -> dict[str, Any] | None:
        for t in self._tickets:
            if (
                t["customer_id"] == customer_id
                and t["reason"] == reason
                and t["status"] not in ("resolved", "closed")
            ):
                return dict(t)
        return None

    def set_status(self, ticket_id: str, new_status: str) -> dict[str, Any]:
        for t in self._tickets:
            if t["ticket_id"] == ticket_id:
                t["status"] = new_status
                t["updated_at"] = _utc_now(self._clock).isoformat()
                return dict(t)
        raise LookupError(f"Ticket '{ticket_id}' not found.")

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        for t in self._tickets:
            if t["ticket_id"] == ticket_id:
                t["staff_reply"] = text
                t["updated_at"] = _utc_now(self._clock).isoformat()
                return dict(t)
        raise LookupError(f"Ticket '{ticket_id}' not found.")

    def add_note(self, ticket_id: str, body: str, author_type: str = "staff") -> dict[str, Any]:
        note = {
            "id": len(self._notes.setdefault(ticket_id, [])) + 1,
            "ticket_id": ticket_id,
            "author_type": author_type,
            "body": body,
            "created_at": _utc_now(self._clock).isoformat(),
        }
        self._notes[ticket_id].append(note)
        return dict(note)


class InMemoryRateLimitRepository:
    """In-memory RateLimitRepository for offline unit testing (replaced by PG in P2-M06/M08)."""

    def __init__(self, clock: Any | None = None) -> None:
        self._clock = clock
        self._login_failures: dict[str, list[datetime]] = {}
        self._locked_until: dict[str, datetime] = {}
        self._messages: dict[str, list[datetime]] = {}
        self._refund_attempts: dict[str, int] = {}

    def is_login_locked(self, customer_id: str) -> bool:
        until = self._locked_until.get(customer_id)
        if until is None:
            return False
        if _utc_now(self._clock) >= until:
            self._locked_until.pop(customer_id, None)
            return False
        return True

    def record_login_failure(self, customer_id: str) -> None:
        now = _utc_now(self._clock)
        cutoff = now - timedelta(minutes=10)
        attempts = [ts for ts in self._login_failures.get(customer_id, []) if ts > cutoff]
        attempts.append(now)
        self._login_failures[customer_id] = attempts
        if len(attempts) >= 5:
            self._locked_until[customer_id] = now + timedelta(minutes=10)

    def clear_login_failures(self, customer_id: str) -> None:
        self._login_failures.pop(customer_id, None)
        self._locked_until.pop(customer_id, None)

    def allow_message(self, customer_id: str, limit: int = 20) -> bool:
        now = _utc_now(self._clock)
        cutoff = now - timedelta(minutes=10)
        recent = [ts for ts in self._messages.get(customer_id, []) if ts > cutoff]
        if len(recent) >= limit:
            self._messages[customer_id] = recent
            return False
        recent.append(now)
        self._messages[customer_id] = recent
        return True

    def allow_refund_attempt(self, thread_id: str, limit: int = 2) -> bool:
        count = self._refund_attempts.get(thread_id, 0)
        if count >= limit:
            return False
        self._refund_attempts[thread_id] = count + 1
        return True
