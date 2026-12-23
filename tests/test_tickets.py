"""Offline unit tests for P2-M06 Tickets, Handover & Staff Desk (T1-T13, X2-X4)."""

from __future__ import annotations

from pathlib import Path

import pytest

from copilot.cli import main as cli_main
from copilot.repositories import InMemoryTicketRepository
from copilot.store import Store
from copilot.tickets import (
    MOVES,
    REASONS,
    STATUSES,
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)
from copilot.triage import TicketTriage
from tests.fakes import FakeChatModel, FakeClock


def _make_desk(tmp_path: Path, model: FakeChatModel | None = None) -> tuple[TicketDesk, FakeClock]:
    clock = FakeClock()
    repo = InMemoryTicketRepository(clock=clock)
    desk = TicketDesk(repository=repo, model=model, log_path=tmp_path / "copilot.jsonl", clock=clock)
    return desk, clock


def test_T3_status_enum_and_closed_is_final(tmp_path: Path) -> None:
    assert STATUSES == ("open", "in_progress", "waiting_on_customer", "resolved", "closed")
    assert MOVES["closed"] == frozenset()

    desk, _ = _make_desk(tmp_path)
    t = desk.create(customer_id="C-101", summary="Need help with delivery", reason="other")
    tid = t["ticket_id"]
    assert t["status"] == "open"

    updated = desk.set_status(tid, "in_progress")
    assert updated["status"] == "in_progress"
    updated = desk.set_status(tid, "waiting_on_customer")
    assert updated["status"] == "waiting_on_customer"
    updated = desk.set_status(tid, "resolved")
    assert updated["status"] == "resolved"
    updated = desk.set_status(tid, "closed")
    assert updated["status"] == "closed"

    with pytest.raises(ValueError, match="transition"):
        desk.set_status(tid, "open")


def test_T4_reasons_enum_complete() -> None:
    for required in ("safety", "legal", "asked_for_human", "refund_review", "cant_help", "not_found", "other"):
        assert required in REASONS


def test_T5_detect_handover_priority_order() -> None:
    # Safety beats legal and asked_for_human
    assert detect_handover("My kettle sparked and I will call a lawyer and want a human") == "safety"
    # Legal beats asked_for_human
    assert detect_handover("I will sue you, connect me to a human manager") == "legal"
    # Human request
    assert detect_handover("Please let me speak to a real person") == "asked_for_human"
    assert detect_handover("Mujhe kisi insan se baat karni hai") == "asked_for_human"
    # Normal message
    assert detect_handover("Where is my order QB-1001?") is None


def test_T6_triage_runs_and_falls_back_safely(tmp_path: Path) -> None:
    triage_model = FakeChatModel(
        responses=[
            TicketTriage(
                category="delivery_problem",
                priority="high",
                needs_human=True,
                language="english",
                summary="Order late by 2 days",
            )
        ]
    )
    desk, _ = _make_desk(tmp_path, model=triage_model)
    t1 = desk.create(customer_id="C-101", summary="My order is late by 2 days", reason="other")
    assert t1["category"] == "delivery_problem"
    assert t1["priority"] == "high"

    class BrokenTriageModel(FakeChatModel):
        def with_structured_output(self, schema, **kwargs):  # type: ignore[override]
            raise RuntimeError("triage exploded")

    desk_broken, _ = _make_desk(tmp_path, model=BrokenTriageModel())
    t2 = desk_broken.create(customer_id="C-101", summary="Something broke", reason="safety")
    assert t2["priority"] == "urgent"
    assert t2["needs_human"] is True


def test_T7_deduplicates_open_ticket_by_customer_and_order(tmp_path: Path) -> None:
    desk, _ = _make_desk(tmp_path)
    first = desk.create(customer_id="C-101", summary="Missing milk", order_id="QB-1001", reason="other")
    second = desk.create(customer_id="C-101", summary="Still missing milk", order_id="QB-1001", reason="other")
    assert first["ticket_id"] == second["ticket_id"]
    assert second.get("deduplicated") is True
    assert len(desk.open_tickets()) == 1

    # Different customer with same reason is NOT deduplicated
    other_cust = desk.create(customer_id="C-102", summary="Urgent safety issue", reason="safety")
    assert other_cust["ticket_id"] != first["ticket_id"]


def test_T7_deduplicates_open_handover_by_customer_and_reason(tmp_path: Path) -> None:
    desk, _ = _make_desk(tmp_path)
    first = desk.create(customer_id="C-101", summary="Need a human", reason="asked_for_human")
    second = desk.create(customer_id="C-101", summary="Please connect me", reason="asked_for_human")
    assert first["ticket_id"] == second["ticket_id"]
    assert second.get("deduplicated") is True


def test_T10_for_customer_omits_internal_notes(tmp_path: Path) -> None:
    desk, _ = _make_desk(tmp_path)
    t = desk.create(customer_id="C-101", summary="Check warranty", reason="other", internal_note="VIP secret note")
    desk.add_note(t["ticket_id"], "Internal escalation check", author_type="staff")

    customer_view = desk.for_customer("C-101")
    assert len(customer_view) == 1
    assert "internal_note" not in customer_view[0]
    assert "VIP secret note" not in str(customer_view[0])
    assert "Internal escalation check" not in str(customer_view[0])

    # Another customer sees nothing
    assert desk.for_customer("C-102") == []


def test_T11_staff_reply_and_open_tickets(tmp_path: Path) -> None:
    desk, _ = _make_desk(tmp_path)
    t = desk.create(customer_id="C-101", summary="Late delivery", reason="other")
    desk.reply(t["ticket_id"], "We dispatched a replacement rider.")
    fetched = desk.get(t["ticket_id"])
    assert fetched is not None
    assert fetched["staff_reply"] == "We dispatched a replacement rider."
    assert len(desk.open_tickets()) == 1

    desk.set_status(t["ticket_id"], "resolved")
    assert desk.open_tickets() == []


def test_T12_approve_and_reject_refund_ticket_revalidates_rules(tmp_path: Path) -> None:
    store = Store(data_dir="data", today="2026-12-21")
    desk, _ = _make_desk(tmp_path)

    # Find an eligible delivered item
    eligible = None
    for oid in ("QB-1001", "QB-1002", "QB-1003", "QB-1004", "QB-1005", "QB-1006", "QB-1007", "QB-1008"):
        order = store.get_order(oid)
        if not order or order["status"] != "delivered":
            continue
        for item in order["items"]:
            chk = store.check_refund(oid, item["sku"], "damaged")
            if chk["eligible"]:
                eligible = (oid, item["sku"], chk["amount"])
                break
        if eligible:
            break

    assert eligible is not None
    oid, sku, amt = eligible
    ticket = desk.create(
        customer_id="C-101",
        summary=f"Refund review for {oid} {sku}",
        category="refund",
        priority="high",
        reason="refund_review",
        order_id=oid,
        sku=sku,
        amount=amt,
        refund_reason="damaged",
    )
    approved = approve_refund_ticket(desk, store, ticket["ticket_id"], log_path=tmp_path / "copilot.jsonl")
    assert approved["ok"] is True
    assert approved["refund_id"].startswith("RF-")
    assert desk.get(ticket["ticket_id"])["status"] == "resolved"  # type: ignore[index]

    # Reject flow requires a non-empty reason
    ticket2 = desk.create(
        customer_id="C-102",
        summary="Refund review for second item",
        category="refund",
        priority="high",
        reason="refund_review",
        order_id="QB-1002",
        sku="SKU-FAKE",
        amount=1500,
        refund_reason="changed_mind",
    )
    with pytest.raises(ValueError, match="reason"):
        reject_refund_ticket(desk, ticket2["ticket_id"], "   ", log_path=tmp_path / "copilot.jsonl")

    rejected = reject_refund_ticket(
        desk, ticket2["ticket_id"], "Item outside refund window.", log_path=tmp_path / "copilot.jsonl"
    )
    assert rejected["ok"] is True
    assert desk.get(ticket2["ticket_id"])["status"] == "resolved"  # type: ignore[index]


def test_T13_log_events_recorded(tmp_path: Path) -> None:
    log_path = tmp_path / "copilot.jsonl"
    desk, _ = _make_desk(tmp_path)
    t = desk.create(customer_id="C-101", summary="Need a human right now", reason="asked_for_human")
    desk.set_status(t["ticket_id"], "in_progress")
    text = log_path.read_text(encoding="utf-8")
    assert "ticket_created" in text
    assert "escalated" in text
    assert "ticket_updated" in text


def test_T11_cli_staff_subcommands_registered(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli_main(["staff", "tickets"])
    assert code == 0
    out = capsys.readouterr().out
    assert "ticket" in out.lower() or "no " in out.lower()


def test_T5_api_chat_handover_appends_ticket_and_24h_message(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from copilot.api import create_app

    desk, _ = _make_desk(tmp_path)
    app = create_app(
        model=FakeChatModel(responses=["I am escalating this to our team."]),
        store=Store(data_dir="data", today="2026-12-21"),
        desk=desk,
        log_path=tmp_path / "copilot.jsonl",
    )
    client = TestClient(app)
    token = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()["token"]
    res = client.post(
        "/api/chat",
        json={"message": "I want to talk to a human manager", "chat_id": "h1"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    reply = res.json()["reply"]
    assert "T-0001" in reply
    assert "Our team replies within 24 hours." in reply


def test_T8_store_with_refund_repository_enforces_idempotency() -> None:
    calls: set[tuple[str, str]] = set()

    class FakeRefundRepo:
        def record_refund(self, *, order_id: str, sku: str, reason: str, amount: int) -> dict[str, object]:
            key = (order_id, sku.upper())
            if key in calls:
                return {"ok": False, "error": f"Item {sku} in {order_id} has already been refunded."}
            calls.add(key)
            return {"ok": True, "refund_id": "RF-DB01", "amount": amount}

    store = Store(data_dir="data", today="2026-12-21", repository=FakeRefundRepo())
    eligible = None
    for oid in ("QB-1001", "QB-1002", "QB-1003", "QB-1004", "QB-1005"):
        order = store.get_order(oid)
        if not order or order["status"] != "delivered":
            continue
        for item in order["items"]:
            chk = store.check_refund(oid, item["sku"], "damaged")
            if chk["eligible"]:
                eligible = (oid, item["sku"])
                break
        if eligible:
            break

    assert eligible is not None
    oid, sku = eligible
    first = store.issue_refund(oid, sku, "damaged")
    assert first["ok"] is True
    assert first["refund_id"] == "RF-DB01"
    second = store.issue_refund(oid, sku, "damaged")
    assert second["ok"] is False
