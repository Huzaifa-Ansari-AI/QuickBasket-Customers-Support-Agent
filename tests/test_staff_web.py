"""Offline tests for P2-B02: Password-protected Staff Web Portal (/api/staff/*, web/staff.*)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app as create_root_app
from copilot.api import create_app
from copilot.repositories import InMemoryRateLimitRepository, InMemorySessionRepository
from copilot.store import Store
from copilot.tickets import TicketDesk
from tests.fakes import FakeChatModel, FakeClock

STAFF_PW = "unit-test-staff-pass-123"


def _make_setup(
    tmp_path: Path,
    *,
    staff_password: str | None = STAFF_PW,
) -> tuple[TestClient, TicketDesk, Store]:
    clock = FakeClock()
    store = Store(data_dir="data", today="2026-12-21")
    desk = TicketDesk(log_path=tmp_path / "copilot.jsonl", clock=clock)
    app = create_app(
        model=FakeChatModel(responses=["ok"]),
        store=store,
        desk=desk,
        session_repo=InMemorySessionRepository(clock=clock),
        rate_limit_repo=InMemoryRateLimitRepository(clock=clock),
        log_path=tmp_path / "copilot.jsonl",
        staff_password=staff_password,
    )
    return TestClient(app), desk, store


def _staff_headers(client: TestClient, password: str = STAFF_PW) -> dict[str, str]:
    res = client.post("/api/staff/login", json={"password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_B02_staff_endpoints_require_auth_and_reject_customer_token(tmp_path: Path) -> None:
    client, desk, _ = _make_setup(tmp_path)
    ticket = desk.create(customer_id="C-101", summary="Need help", reason="asked_for_human")
    tid = ticket["ticket_id"]

    # No token -> 401 on every protected staff endpoint
    assert client.get("/api/staff/tickets").status_code == 401
    assert client.get(f"/api/staff/tickets/{tid}").status_code == 401
    assert client.post(f"/api/staff/tickets/{tid}/reply", json={"reply": "hi"}).status_code == 401
    assert client.post(f"/api/staff/tickets/{tid}/status", json={"status": "resolved"}).status_code == 401
    assert client.post(f"/api/staff/tickets/{tid}/approve").status_code == 401
    assert client.post(f"/api/staff/tickets/{tid}/reject", json={"reason": "no"}).status_code == 401
    assert client.post("/api/staff/logout").status_code == 401

    # Valid CUSTOMER token must NOT grant access to staff routes
    cust_login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    assert cust_login.status_code == 200
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['token']}"}
    assert client.get("/api/staff/tickets", headers=cust_headers).status_code == 401


def test_B02_staff_login_fail_closed_when_password_unset(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("STAFF_PASSWORD", raising=False)
    client, _desk, _ = _make_setup(tmp_path, staff_password="")
    login = client.post("/api/staff/login", json={"password": "anything"})
    assert login.status_code == 503
    assert client.get("/api/staff/tickets", headers={"Authorization": "Bearer fake"}).status_code == 401


def test_B02_staff_login_wrong_password_lockout_and_logout(tmp_path: Path) -> None:
    client, _desk, _ = _make_setup(tmp_path)
    for _ in range(5):
        bad = client.post("/api/staff/login", json={"password": "wrong-password"})
        assert bad.status_code == 401
        assert STAFF_PW not in bad.text

    locked = client.post("/api/staff/login", json={"password": STAFF_PW})
    assert locked.status_code == 429

    # Fresh app confirms normal login + logout revokes token
    client2, _desk2, _ = _make_setup(tmp_path / "fresh")
    headers = _staff_headers(client2)
    assert client2.get("/api/staff/tickets", headers=headers).status_code == 200
    assert client2.post("/api/staff/logout", headers=headers).status_code == 200
    assert client2.get("/api/staff/tickets", headers=headers).status_code == 401

    log_text = (tmp_path / "fresh" / "copilot.jsonl").read_text(encoding="utf-8")
    assert STAFF_PW not in log_text
    assert headers["Authorization"].split(" ")[1] not in log_text


def test_B02_staff_list_filter_and_detail_with_transitions(tmp_path: Path) -> None:
    client, desk, _ = _make_setup(tmp_path)
    t_open = desk.create(customer_id="C-101", summary="Open issue", reason="asked_for_human")
    t_done = desk.create(customer_id="C-102", summary="Done issue", reason="other")
    desk.add_note(t_open["ticket_id"], "Internal staff check", author_type="staff")
    desk.set_status(t_done["ticket_id"], "resolved")

    headers = _staff_headers(client)

    all_res = client.get("/api/staff/tickets?status_filter=all", headers=headers)
    assert all_res.status_code == 200
    data = all_res.json()
    assert data["counts"] == {"all": 2, "pending": 1, "resolved": 1}

    pending_res = client.get("/api/staff/tickets?status_filter=pending", headers=headers)
    assert [t["ticket_id"] for t in pending_res.json()["tickets"]] == [t_open["ticket_id"]]

    resolved_res = client.get("/api/staff/tickets?status_filter=resolved", headers=headers)
    assert [t["ticket_id"] for t in resolved_res.json()["tickets"]] == [t_done["ticket_id"]]

    detail = client.get(f"/api/staff/tickets/{t_open['ticket_id']}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert "allowed_transitions" in body
    assert "in_progress" in body["allowed_transitions"]
    assert body["notes"][0]["body"] == "Internal staff check"

    assert client.get("/api/staff/tickets/T-9999", headers=headers).status_code == 404


def test_B02_staff_reply_and_status_transitions_enforced(tmp_path: Path) -> None:
    client, desk, _ = _make_setup(tmp_path)
    ticket = desk.create(customer_id="C-101", summary="Need update", reason="asked_for_human")
    tid = ticket["ticket_id"]
    headers = _staff_headers(client)

    # Empty reply rejected
    assert client.post(f"/api/staff/tickets/{tid}/reply", json={"reply": "   "}, headers=headers).status_code == 400

    reply_res = client.post(
        f"/api/staff/tickets/{tid}/reply",
        json={"reply": "We are checking your order now."},
        headers=headers,
    )
    assert reply_res.status_code == 200
    assert reply_res.json()["staff_reply"] == "We are checking your order now."

    # Valid transitions: open -> in_progress -> closed; closed is final (T3)
    s1 = client.post(f"/api/staff/tickets/{tid}/status", json={"status": "in_progress"}, headers=headers)
    assert s1.status_code == 200
    assert s1.json()["status"] == "in_progress"

    s2 = client.post(f"/api/staff/tickets/{tid}/status", json={"status": "closed"}, headers=headers)
    assert s2.status_code == 200
    assert s2.json()["status"] == "closed"

    bad = client.post(f"/api/staff/tickets/{tid}/status", json={"status": "open"}, headers=headers)
    assert bad.status_code == 400


def test_B02_staff_approve_refund_ticket_and_block_double_approve(tmp_path: Path) -> None:
    client, desk, store = _make_setup(tmp_path)
    # Find an eligible delivered order item from data/orders.json
    orders_data = json.loads(Path("data/orders.json").read_text(encoding="utf-8"))
    target = None
    for order in orders_data:
        if order.get("status") != "delivered":
            continue
        for item in order.get("items", []):
            check = store.check_refund(order["order_id"], item["sku"], "damaged")
            if check["eligible"]:
                target = (order["order_id"], item["sku"], check["amount"])
                break
        if target:
            break
    assert target is not None, "Expected at least one eligible delivered item in fixture data"
    order_id, sku, amount = target

    ticket = desk.create(
        customer_id="C-101",
        summary=f"Refund review {order_id} {sku}",
        reason="refund_review",
        category="refund",
        priority="high",
        order_id=order_id,
        sku=sku,
        amount=amount,
        refund_reason="damaged",
    )
    tid = ticket["ticket_id"]
    headers = _staff_headers(client)

    ok = client.post(f"/api/staff/tickets/{tid}/approve", headers=headers)
    assert ok.status_code == 200
    body = ok.json()
    assert body["ok"] is True
    assert body["amount"] == amount
    assert body["refund_id"].startswith("RF-")

    # Second approval must fail (409) and never double-pay
    again = client.post(f"/api/staff/tickets/{tid}/approve", headers=headers)
    assert again.status_code == 409
    assert len(store.list_refunds()) == 1


def test_B02_staff_reject_refund_ticket_requires_reason(tmp_path: Path) -> None:
    client, desk, store = _make_setup(tmp_path)
    ticket = desk.create(
        customer_id="C-101",
        summary="Refund review request",
        reason="refund_review",
        category="refund",
        priority="high",
        order_id="QB-1001",
        sku="SKU-1",
        amount=1500,
        refund_reason="damaged",
    )
    tid = ticket["ticket_id"]
    headers = _staff_headers(client)

    empty = client.post(f"/api/staff/tickets/{tid}/reject", json={"reason": "  "}, headers=headers)
    assert empty.status_code == 400

    ok = client.post(
        f"/api/staff/tickets/{tid}/reject",
        json={"reason": "Outside refund window"},
        headers=headers,
    )
    assert ok.status_code == 200
    assert ok.json()["ok"] is True
    assert len(store.list_refunds()) == 0
    assert desk.get(tid)["status"] == "resolved"


def test_B02_staff_portal_assets_safe_and_mounted(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("STAFF_PASSWORD", STAFF_PW)
    web_dir = Path("web")
    for name in ("staff.html", "staff.js", "styles.css"):
        path = web_dir / name
        assert path.exists(), f"Missing {path}"
        content = path.read_text(encoding="utf-8")
        assert content.strip()
        assert "AIza" not in content
        assert "pcsk_" not in content
        assert "STAFF_PASSWORD" not in content
        assert STAFF_PW not in content
        assert "DATABASE_URL" not in content
        assert not re.search(r"http://localhost|http://127\.0\.0\.1", content)

    js = (web_dir / "staff.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js
    assert "textContent" in js
    for route in ("/api/staff/login", "/api/staff/logout", "/api/staff/tickets"):
        assert route in js

    html = (web_dir / "staff.html").read_text(encoding="utf-8")
    assert 'type="password"' in html
    assert 'lang="en"' in html
    assert 'aria-live="polite"' in html

    root_app = create_root_app(
        model=FakeChatModel(responses=["ok"]),
        store=Store(data_dir="data", today="2026-12-21"),
        log_path=tmp_path / "root.jsonl",
    )
    client = TestClient(root_app)
    res = client.get("/customer/staff.html")
    assert res.status_code == 200
    assert "Staff Portal" in res.text
    assert client.get("/api/staff/tickets").status_code == 401
