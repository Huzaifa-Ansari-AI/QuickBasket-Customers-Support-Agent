"""Offline API integration tests for P2-M05 Customer API (/api/*, A1-A2, A8-A12)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app as create_root_app
from copilot.api import create_app
from copilot.repositories import InMemorySessionRepository, hash_token
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeClock


def _make_client(tmp_path: Path, model: FakeChatModel | None = None) -> tuple[TestClient, InMemorySessionRepository, FakeClock]:
    clock = FakeClock()
    sessions = InMemorySessionRepository(clock=clock)
    app = create_app(
        model=model or FakeChatModel(responses=["Hello from QuickBasket!"]),
        store=Store(data_dir="data", today="2026-12-21"),
        session_repo=sessions,
        log_path=tmp_path / "copilot.jsonl",
        frontend_origin="https://quickbasket-huzaifa.vercel.app",
    )
    return TestClient(app), sessions, clock


def test_A8_health_endpoint_ok(tmp_path: Path) -> None:
    client, _sessions, _clock = _make_client(tmp_path)
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_A1_A2_login_identical_401_and_hashed_session_token(tmp_path: Path) -> None:
    client, sessions, _clock = _make_client(tmp_path)

    bad_id = client.post("/api/login", json={"customer_id": "C-999", "last4": "4567"})
    bad_digits = client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"})
    assert bad_id.status_code == 401
    assert bad_digits.status_code == 401
    assert bad_id.json()["detail"] == "Wrong customer ID or digits."
    assert bad_digits.json()["detail"] == "Wrong customer ID or digits."

    ok = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    assert ok.status_code == 200
    body = ok.json()
    token = body["token"]
    assert body["customer_id"] == "C-101"
    assert token not in sessions._sessions  # raw token never stored
    assert hash_token(token) in sessions._sessions

    # Raw token must never appear in logs
    log_text = (tmp_path / "copilot.jsonl").read_text(encoding="utf-8")
    assert token not in log_text
    assert "C-101" in log_text


def test_A9_protected_routes_require_valid_token_and_logout_revokes(tmp_path: Path) -> None:
    client, _sessions, _clock = _make_client(tmp_path)

    assert client.post("/api/chat", json={"message": "hi"}).status_code == 401
    assert client.get("/api/tickets").status_code == 401
    assert (
        client.get("/api/tickets", headers={"Authorization": "Bearer invalid-token"}).status_code
        == 401
    )

    login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()
    headers = {"Authorization": f"Bearer {login['token']}"}

    chat_res = client.post("/api/chat", json={"message": "hi", "chat_id": "c1"}, headers=headers)
    assert chat_res.status_code == 200
    assert chat_res.json()["reply"] == "Hello from QuickBasket!"
    assert chat_res.json()["customer_id"] == "C-101"

    tickets_res = client.get("/api/tickets", headers=headers)
    assert tickets_res.status_code == 200
    assert tickets_res.json() == {"tickets": []}

    logout_res = client.post("/api/logout", headers=headers)
    assert logout_res.status_code == 200
    assert client.get("/api/tickets", headers=headers).status_code == 401


def test_A11_chat_error_returns_safe_apology_without_secret(tmp_path: Path) -> None:
    class ExplodingModel(FakeChatModel):
        def _generate(self, *args, **kwargs):  # type: ignore[override]
            raise RuntimeError("AIzaSecretKeyLeak boom")

    client, _sessions, _clock = _make_client(tmp_path, model=ExplodingModel())
    login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()
    headers = {"Authorization": f"Bearer {login['token']}"}

    res = client.post("/api/chat", json={"message": "hello"}, headers=headers)
    assert res.status_code == 500
    detail = res.json()["detail"]
    assert "AIzaSecretKeyLeak" not in detail
    assert "sorry" in detail.lower() or "error" in detail.lower()


def test_A12_mounted_in_root_app_preserves_phase1_routes(tmp_path: Path) -> None:
    root_app = create_root_app(
        model=FakeChatModel(responses=["Root reply"]),
        store=Store(data_dir="data", today="2026-12-21"),
        log_path=tmp_path / "root.jsonl",
    )
    client = TestClient(root_app)
    assert client.get("/health").status_code == 200
    assert client.get("/api/health").status_code == 200
    assert client.get("/tickets").status_code == 200
    assert client.get("/api/tickets").status_code == 401
