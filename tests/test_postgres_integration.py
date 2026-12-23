"""PostgreSQL integration tests for P2-M06 (skipped offline without TEST_DATABASE_URL)."""

from __future__ import annotations

import os

import pytest

pytestmark = pytest.mark.integration

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "").strip()


@pytest.mark.skipif(not TEST_DB_URL, reason="TEST_DATABASE_URL not configured")
def test_P2_DB_migration_and_ticket_persistence() -> None:
    from copilot.db.models import Base
    from copilot.db.repositories import PostgresRefundRepository, PostgresTicketRepository
    from copilot.db.session import create_runtime_engine, get_runtime_session_factory

    engine = create_runtime_engine(TEST_DB_URL)
    Base.metadata.create_all(engine)
    factory = get_runtime_session_factory(engine)

    tickets = PostgresTicketRepository(factory)
    created = tickets.create(
        customer_id="C-101",
        summary="Integration test ticket",
        category="other",
        priority="normal",
        reason="other",
    )
    assert tickets.get(created["ticket_id"]) is not None

    refunds = PostgresRefundRepository(factory)
    first = refunds.record_refund(
        order_id="QB-9001",
        sku="SKU-INT-1",
        customer_id="C-101",
        reason="damaged",
        amount=250,
        source="customer_auto",
    )
    second = refunds.record_refund(
        order_id="QB-9001",
        sku="SKU-INT-1",
        customer_id="C-101",
        reason="damaged",
        amount=250,
        source="customer_auto",
    )
    assert first["ok"] is True
    assert second["ok"] is False
    assert "already" in second["error"].lower()
