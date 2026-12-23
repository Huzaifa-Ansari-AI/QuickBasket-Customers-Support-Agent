"""Offline static, security, accessibility, and routing tests for P2-M07 (W1-W8)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app
from copilot.store import Store
from tests.fakes import FakeChatModel

WEB_DIR = Path("web")


def test_W8_web_assets_exist_and_contain_no_secrets() -> None:
    for name in ("index.html", "styles.css", "app.js"):
        path = WEB_DIR / name
        assert path.exists(), f"Missing {path}"
        content = path.read_text(encoding="utf-8")
        assert content.strip()
        assert "AIza" not in content
        assert "pcsk_" not in content
        assert "GOOGLE_API_KEY" not in content
        assert "PINECONE_API_KEY" not in content
        assert "DATABASE_URL" not in content
        assert "STAFF_PASSWORD" not in content
        assert not re.search(r"http://localhost|http://127\.0\.0\.1", content)


def test_W1_W7_html_contains_required_views_and_a11y_labels() -> None:
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    # W1: login
    assert 'id="login-form"' in html
    assert 'id="customer-id"' in html
    assert 'id="phone-last4"' in html
    # W2: chat
    assert 'id="chat-form"' in html
    assert 'id="message-input"' in html
    assert 'id="send-btn"' in html
    assert 'id="typing-indicator"' in html
    # W4: ticket banner
    assert 'id="ticket-banner"' in html
    # W5: my tickets
    assert 'id="tickets-list"' in html
    assert 'id="refresh-tickets-btn"' in html
    # W6: talk to a person
    assert 'id="human-btn"' in html
    # W7: new chat & logout
    assert 'id="new-chat-btn"' in html
    assert 'id="logout-btn"' in html
    # Accessibility essentials
    assert 'lang="en"' in html
    assert 'aria-live="polite"' in html


def test_W1_W8_js_uses_relative_api_routes_and_safe_dom() -> None:
    js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    for route in ("/api/login", "/api/logout", "/api/chat", "/api/tickets"):
        assert route in js
    # No dangerous innerHTML interpolation
    assert "innerHTML" not in js
    assert "textContent" in js
    # W3: renders source citations & W6: sends human request
    assert "From:" in js
    assert "talk to a human" in js.lower()


def test_W8_mounted_at_customer_without_breaking_phase1_or_api(tmp_path: Path) -> None:
    app = create_app(
        model=FakeChatModel(responses=["ok"]),
        store=Store(data_dir="data", today="2026-12-21"),
        log_path=tmp_path / "copilot.jsonl",
    )
    client = TestClient(app)

    # Customer web chat UI at /customer/
    cust_res = client.get("/customer/")
    assert cust_res.status_code == 200
    assert "QuickBasket" in cust_res.text
    assert 'id="login-form"' in cust_res.text

    # Phase 1 staff UI at / remains intact
    staff_res = client.get("/")
    assert staff_res.status_code == 200

    # API routes remain intact
    assert client.get("/health").status_code == 200
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/tickets").status_code == 401
