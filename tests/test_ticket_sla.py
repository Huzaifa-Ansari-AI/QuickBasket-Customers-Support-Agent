"""Offline tests for P2-B05: Ticket Response-Time Targets / SLA (due_at & overdue-first sort)."""

from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.db.models import TicketRecord
from copilot.repositories import InMemoryRateLimitRepository, InMemorySessionRepository
from copilot.store import Store
from copilot.tickets import SLA_HOURS, TicketDesk, calculate_due_at, is_ticket_overdue
from tests.fakes import FakeChatModel, FakeClock


def test_B05_sla_targets_exact_utc_hours() -> None:
    base = datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc)
    assert SLA_HOURS == {"urgent": 1, "high": 4, "normal": 24, "low": 48}
    assert calculate_due_at("urgent", base).isoformat() == "2026-12-21T10:00:00+00:00"
    assert calculate_due_at("high", base).isoformat() == "2026-12-21T13:00:00+00:00"
    assert calculate_due_at("normal", base).isoformat() == "2026-12-22T09:00:00+00:00"
    assert calculate_due_at("low", base).isoformat() == "2026-12-23T09:00:00+00:00"


def test_B05_ticket_desk_sets_due_at_from_final_priority(tmp_path: Path) -> None:
    clock = FakeClock(datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc))
    desk = TicketDesk(log_path=tmp_path / "copilot.jsonl", clock=clock)

    t_low = desk.create("C-101", "Low question", reason="other", priority="low")
    t_normal = desk.create("C-102", "Human request", reason="asked_for_human", priority="normal")
    t_high = desk.create("C-103", "Refund review", reason="refund_review", priority="normal")
    t_urgent = desk.create("C-104", "Product sparked", reason="safety", priority="low")

    assert t_low["due_at"] == "2026-12-23T09:00:00+00:00"
    assert t_normal["due_at"] == "2026-12-22T09:00:00+00:00"
    assert t_high["due_at"] == "2026-12-21T13:00:00+00:00"  # promoted to high
    assert t_urgent["due_at"] == "2026-12-21T10:00:00+00:00"  # promoted to urgent


def test_B05_open_tickets_sorts_overdue_first_then_earliest_due(tmp_path: Path) -> None:
    clock = FakeClock(datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc))
    desk = TicketDesk(log_path=tmp_path / "copilot.jsonl", clock=clock)

    # Create in reverse urgency order
    t_low = desk.create("C-101", "Low", reason="other", priority="low")
    t_normal = desk.create("C-102", "Normal", reason="other", priority="normal")
    t_high = desk.create("C-103", "High", reason="other", priority="high")
    t_urgent = desk.create("C-104", "Urgent", reason="safety", priority="urgent")
    # Legacy ticket without due_at goes last
    t_none = desk.repository.create(
        customer_id="C-105", summary="Legacy", category="other", priority="normal", reason="other"
    )

    # Advance 2 hours -> only urgent (1h) is overdue
    clock.advance(hours=2)
    assert is_ticket_overdue(t_urgent, now=clock.now()) is True
    assert is_ticket_overdue(t_high, now=clock.now()) is False
    ordered = desk.open_tickets()
    assert [t["ticket_id"] for t in ordered] == [
        t_urgent["ticket_id"],
        t_high["ticket_id"],
        t_normal["ticket_id"],
        t_low["ticket_id"],
        t_none["ticket_id"],
    ]

    # Advance 3 more hours (total 5h) -> urgent (1h) and high (4h) are overdue
    clock.advance(hours=3)
    assert is_ticket_overdue(t_high, now=clock.now()) is True
    ordered2 = desk.open_tickets()
    assert [t["ticket_id"] for t in ordered2[:2]] == [t_urgent["ticket_id"], t_high["ticket_id"]]


def test_B05_resolved_or_closed_ticket_is_not_overdue(tmp_path: Path) -> None:
    clock = FakeClock(datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc))
    desk = TicketDesk(log_path=tmp_path / "copilot.jsonl", clock=clock)
    t = desk.create("C-101", "Urgent solved", reason="safety", priority="urgent")
    desk.set_status(t["ticket_id"], "resolved")
    clock.advance(hours=10)
    assert is_ticket_overdue(desk.get(t["ticket_id"]), now=clock.now()) is False


def test_B05_migration_0002_revises_0001_and_defines_due_at_index() -> None:
    path = Path("migrations/versions/0002_ticket_sla_index.py")
    assert path.exists(), "Missing Alembic migration 0002_ticket_sla_index.py"
    spec = importlib.util.spec_from_file_location("mig_0002", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.down_revision == "0001_initial_phase2"
    index_names = {idx.name for idx in TicketRecord.__table__.indexes}
    assert "ix_tickets_open_due_at" in index_names


def test_B05_staff_api_sorts_pending_overdue_first(tmp_path: Path) -> None:
    clock = FakeClock(datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc))
    desk = TicketDesk(log_path=tmp_path / "copilot.jsonl", clock=clock)
    t_normal = desk.create("C-101", "Normal", reason="other", priority="normal")
    t_urgent = desk.create("C-102", "Urgent", reason="safety", priority="urgent")
    clock.advance(hours=2)

    app = create_app(
        model=FakeChatModel(responses=["ok"]),
        store=Store(data_dir="data", today="2026-12-21"),
        desk=desk,
        session_repo=InMemorySessionRepository(clock=clock),
        rate_limit_repo=InMemoryRateLimitRepository(clock=clock),
        log_path=tmp_path / "copilot.jsonl",
        staff_password="pw",
    )
    client = TestClient(app)
    token = client.post("/api/staff/login", json={"password": "pw"}).json()["token"]
    res = client.get(
        "/api/staff/tickets?status_filter=pending",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    ids = [t["ticket_id"] for t in res.json()["tickets"]]
    assert ids == [t_urgent["ticket_id"], t_normal["ticket_id"]]
