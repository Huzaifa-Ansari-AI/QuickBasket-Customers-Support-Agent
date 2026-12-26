"""SQLAlchemy 2.x ORM models for Neon PostgreSQL (ADR-02, T1-T13, G15-G17)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Shared declarative base for all QuickBasket PostgreSQL tables."""


class SessionRecord(Base):
    """Hashed customer Bearer sessions (A1-A3, ADR-08)."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LoginAttemptRecord(Base):
    """Atomic failed-login tracking for 5-in-10m lockout enforcement (G16)."""

    __tablename__ = "login_attempts"
    __table_args__ = (Index("ix_login_attempts_customer_time", "customer_id", "attempted_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(32), nullable=False)
    succeeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class MessageRateLimitRecord(Base):
    """Atomic per-customer message rate limiting: max 20 in 10 minutes (G15)."""

    __tablename__ = "message_rate_limits"
    __table_args__ = (Index("ix_msg_rate_customer_time", "customer_id", "sent_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(32), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class ChatRefundAttemptRecord(Base):
    """Atomic per-chat refund call tracking: max 2 request_refund calls per chat (G17)."""

    __tablename__ = "chat_refund_attempts"
    __table_args__ = (Index("ix_chat_refund_customer_chat", "customer_id", "chat_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(32), nullable=False)
    chat_id: Mapped[str] = mapped_column(String(128), nullable=False)
    order_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sku: Mapped[str | None] = mapped_column(String(32), nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class TicketRecord(Base):
    """Persistent support and refund-review tickets (T1-T10, X3, X4)."""

    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_customer_status", "customer_id", "status"),
        Index(
            "uq_open_ticket_customer_order",
            "customer_id",
            "order_id",
            unique=True,
            postgresql_where=text("status NOT IN ('resolved', 'closed') AND order_id IS NOT NULL"),
        ),
        Index(
            "ix_tickets_open_due_at",
            "due_at",
            postgresql_where=text("status NOT IN ('resolved', 'closed') AND due_at IS NOT NULL"),
        ),
    )

    ticket_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(32), nullable=False)
    order_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="other")
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="normal")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(String(200), nullable=False)
    chat_summary: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    staff_reply: Mapped[str] = mapped_column(Text, nullable=False, default="")
    internal_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    refund_sku: Mapped[str | None] = mapped_column(String(32), nullable=True)
    refund_amount: Mapped[int | None] = mapped_column(Integer, nullable=True)
    refund_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    needs_human: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )


class TicketNoteRecord(Base):
    """Audit notes and follow-ups attached to a ticket (T7, T11)."""

    __tablename__ = "ticket_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_type: Mapped[str] = mapped_column(String(32), nullable=False, default="system")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


class RefundRecord(Base):
    """Idempotent refund ledger ensuring each order item line is refunded at most once (R13, X3, ADR-09)."""

    __tablename__ = "refunds"
    __table_args__ = (UniqueConstraint("order_id", "sku", name="uq_refunds_order_sku"),)

    refund_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(32), nullable=False)
    customer_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    reason: Mapped[str] = mapped_column(String(64), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="staff")
    ticket_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("tickets.ticket_id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
