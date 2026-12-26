"""SQLAlchemy 2.x PostgreSQL repositories for Neon (ADR-02, ADR-08, ADR-09)."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from copilot.db.models import (
    ChatRefundAttemptRecord,
    LoginAttemptRecord,
    MessageRateLimitRecord,
    RefundRecord,
    SessionRecord,
    TicketNoteRecord,
    TicketRecord,
)
from copilot.repositories import hash_token


def _utc_now(clock: Any | None) -> datetime:
    if clock is not None and hasattr(clock, "now"):
        return clock.now()
    return datetime.now(timezone.utc)


def _ticket_to_dict(row: TicketRecord) -> dict[str, Any]:
    return {
        "ticket_id": row.ticket_id,
        "customer_id": row.customer_id,
        "order_id": row.order_id,
        "category": row.category,
        "priority": row.priority,
        "status": row.status,
        "reason": row.reason,
        "summary": row.summary,
        "chat_summary": row.chat_summary,
        "staff_reply": row.staff_reply,
        "internal_note": row.internal_note,
        "refund_sku": row.refund_sku,
        "refund_amount": row.refund_amount,
        "refund_reason": row.refund_reason,
        "language": row.language,
        "needs_human": row.needs_human,
        "due_at": row.due_at.isoformat() if row.due_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


class PostgresSessionRepository:
    """PostgreSQL-backed hashed session repository (A1-A3, ADR-08)."""

    def __init__(self, session_factory: sessionmaker[Any], clock: Any | None = None) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def create(self, customer_id: str, ttl_minutes: int = 60) -> str:
        raw_token = secrets.token_urlsafe(32)
        now = _utc_now(self._clock)
        with self._session_factory() as db:
            db.add(
                SessionRecord(
                    token_hash=hash_token(raw_token),
                    customer_id=customer_id,
                    created_at=now,
                    expires_at=now + timedelta(minutes=ttl_minutes),
                    revoked_at=None,
                )
            )
            db.commit()
        return raw_token

    def get_customer_id(self, raw_token: str) -> str | None:
        if not raw_token:
            return None
        now = _utc_now(self._clock)
        with self._session_factory() as db:
            row = db.get(SessionRecord, hash_token(raw_token))
            if row is None or row.revoked_at is not None or now >= row.expires_at:
                return None
            return row.customer_id

    def revoke(self, raw_token: str) -> None:
        if not raw_token:
            return
        with self._session_factory() as db:
            row = db.get(SessionRecord, hash_token(raw_token))
            if row is not None and row.revoked_at is None:
                row.revoked_at = _utc_now(self._clock)
                db.commit()


class PostgresTicketRepository:
    """PostgreSQL-backed TicketRepository for Neon (T1-T13, ADR-02)."""

    def __init__(self, session_factory: sessionmaker[Any], clock: Any | None = None) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def _next_ticket_id(self) -> str:
        return f"T-{uuid.uuid4().hex[:8].upper()}"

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
        now = _utc_now(self._clock)
        row = TicketRecord(
            ticket_id=self._next_ticket_id(),
            customer_id=customer_id,
            order_id=order_id,
            category=category,
            priority=priority,
            status="open",
            reason=reason,
            summary=summary[:200],
            chat_summary=chat_summary[:500],
            staff_reply="",
            internal_note=internal_note,
            refund_sku=sku,
            refund_amount=amount,
            refund_reason=refund_reason,
            language=language,
            needs_human=needs_human,
            due_at=due_at,
            created_at=now,
            updated_at=now,
        )
        with self._session_factory() as db:
            db.add(row)
            db.commit()
            db.refresh(row)
            return _ticket_to_dict(row)

    def get(self, ticket_id: str) -> dict[str, Any] | None:
        with self._session_factory() as db:
            row = db.get(TicketRecord, ticket_id)
            if row is None:
                return None
            out = _ticket_to_dict(row)
            note_stmt = (
                select(TicketNoteRecord)
                .where(TicketNoteRecord.ticket_id == ticket_id)
                .order_by(TicketNoteRecord.created_at.asc())
            )
            out["notes"] = [
                {
                    "id": n.id,
                    "ticket_id": n.ticket_id,
                    "author_type": n.author_type,
                    "body": n.body,
                    "created_at": n.created_at.isoformat(),
                }
                for n in db.scalars(note_stmt).all()
            ]
            return out

    def for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        with self._session_factory() as db:
            stmt = (
                select(TicketRecord)
                .where(TicketRecord.customer_id == customer_id)
                .order_by(TicketRecord.created_at.desc())
            )
            return [_ticket_to_dict(r) for r in db.scalars(stmt).all()]

    def open_tickets(self) -> list[dict[str, Any]]:
        with self._session_factory() as db:
            stmt = (
                select(TicketRecord)
                .where(TicketRecord.status.notin_(("resolved", "closed")))
                .order_by(TicketRecord.created_at.asc())
            )
            return [_ticket_to_dict(r) for r in db.scalars(stmt).all()]

    def all_tickets(self) -> list[dict[str, Any]]:
        with self._session_factory() as db:
            stmt = select(TicketRecord).order_by(TicketRecord.created_at.desc())
            return [_ticket_to_dict(r) for r in db.scalars(stmt).all()]

    def find_open_by_order(self, customer_id: str, order_id: str) -> dict[str, Any] | None:
        with self._session_factory() as db:
            stmt = select(TicketRecord).where(
                TicketRecord.customer_id == customer_id,
                TicketRecord.order_id == order_id,
                TicketRecord.status.notin_(("resolved", "closed")),
            )
            row = db.scalars(stmt).first()
            return _ticket_to_dict(row) if row is not None else None

    def find_open_by_reason(self, customer_id: str, reason: str) -> dict[str, Any] | None:
        with self._session_factory() as db:
            stmt = select(TicketRecord).where(
                TicketRecord.customer_id == customer_id,
                TicketRecord.reason == reason,
                TicketRecord.status.notin_(("resolved", "closed")),
            )
            row = db.scalars(stmt).first()
            return _ticket_to_dict(row) if row is not None else None

    def set_status(self, ticket_id: str, new_status: str) -> dict[str, Any]:
        with self._session_factory() as db:
            row = db.get(TicketRecord, ticket_id)
            if row is None:
                raise LookupError(f"Ticket '{ticket_id}' not found.")
            row.status = new_status
            row.updated_at = _utc_now(self._clock)
            db.commit()
            db.refresh(row)
            return _ticket_to_dict(row)

    def reply(self, ticket_id: str, text: str) -> dict[str, Any]:
        with self._session_factory() as db:
            row = db.get(TicketRecord, ticket_id)
            if row is None:
                raise LookupError(f"Ticket '{ticket_id}' not found.")
            row.staff_reply = text
            row.updated_at = _utc_now(self._clock)
            db.commit()
            db.refresh(row)
            return _ticket_to_dict(row)

    def add_note(self, ticket_id: str, body: str, author_type: str = "staff") -> dict[str, Any]:
        now = _utc_now(self._clock)
        with self._session_factory() as db:
            note = TicketNoteRecord(
                ticket_id=ticket_id,
                author_type=author_type,
                body=body,
                created_at=now,
            )
            db.add(note)
            db.commit()
            db.refresh(note)
            return {
                "id": note.id,
                "ticket_id": note.ticket_id,
                "author_type": note.author_type,
                "body": note.body,
                "created_at": note.created_at.isoformat(),
            }


class PostgresRefundRepository:
    """PostgreSQL refund ledger enforcing UNIQUE (order_id, sku) idempotency (ADR-09)."""

    def __init__(self, session_factory: sessionmaker[Any], clock: Any | None = None) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def record_refund(
        self,
        *,
        order_id: str,
        sku: str,
        reason: str,
        amount: int,
        customer_id: str | None = None,
        source: str = "staff",
        ticket_id: str | None = None,
    ) -> dict[str, Any]:
        refund_id = f"RF-{uuid.uuid4().hex[:8].upper()}"
        record = RefundRecord(
            refund_id=refund_id,
            order_id=order_id,
            sku=sku.upper(),
            customer_id=customer_id,
            reason=reason,
            amount=amount,
            source=source,
            ticket_id=ticket_id,
            created_at=_utc_now(self._clock),
        )
        with self._session_factory() as db:
            db.add(record)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                return {
                    "ok": False,
                    "error": f"Item {sku} in {order_id} has already been refunded.",
                }
        return {"ok": True, "refund_id": refund_id, "amount": amount}


class PostgresRateLimitRepository:
    """Atomic PostgreSQL-backed rate limits & login lockouts (G15-G17, ADR-08)."""

    def __init__(self, session_factory: sessionmaker[Any], clock: Any | None = None) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def is_login_locked(self, customer_id: str) -> bool:
        cutoff = _utc_now(self._clock) - timedelta(minutes=10)
        with self._session_factory() as db:
            stmt = select(func.count(LoginAttemptRecord.id)).where(
                LoginAttemptRecord.customer_id == customer_id,
                LoginAttemptRecord.succeeded.is_(False),
                LoginAttemptRecord.attempted_at >= cutoff,
            )
            return int(db.scalar(stmt) or 0) >= 5

    def record_login_failure(self, customer_id: str) -> None:
        with self._session_factory() as db:
            db.add(
                LoginAttemptRecord(
                    customer_id=customer_id,
                    succeeded=False,
                    attempted_at=_utc_now(self._clock),
                )
            )
            db.commit()

    def clear_login_failures(self, customer_id: str) -> None:
        with self._session_factory() as db:
            db.add(
                LoginAttemptRecord(
                    customer_id=customer_id,
                    succeeded=True,
                    attempted_at=_utc_now(self._clock),
                )
            )
            db.commit()

    def allow_message(self, customer_id: str, limit: int = 20) -> bool:
        now = _utc_now(self._clock)
        cutoff = now - timedelta(minutes=10)
        with self._session_factory() as db:
            stmt = select(func.count(MessageRateLimitRecord.id)).where(
                MessageRateLimitRecord.customer_id == customer_id,
                MessageRateLimitRecord.sent_at >= cutoff,
            )
            if int(db.scalar(stmt) or 0) >= limit:
                return False
            db.add(MessageRateLimitRecord(customer_id=customer_id, sent_at=now))
            db.commit()
            return True

    def allow_refund_attempt(self, thread_id: str, limit: int = 2) -> bool:
        parts = thread_id.split(":", 1)
        customer_id, chat_id = (parts[0], parts[1]) if len(parts) == 2 else ("unknown", thread_id)
        with self._session_factory() as db:
            stmt = select(func.count(ChatRefundAttemptRecord.id)).where(
                ChatRefundAttemptRecord.customer_id == customer_id,
                ChatRefundAttemptRecord.chat_id == chat_id,
            )
            if int(db.scalar(stmt) or 0) >= limit:
                return False
            db.add(
                ChatRefundAttemptRecord(
                    customer_id=customer_id,
                    chat_id=chat_id,
                    attempted_at=_utc_now(self._clock),
                )
            )
            db.commit()
            return True
