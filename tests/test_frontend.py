"""Integration tests for Milestone M7: Frontend Chat & Staff Dashboard (Bonus 4)."""

from pathlib import Path

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from api.main import create_app
from copilot.store import Store
from tests.fakes import FakeChatModel

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"


def test_UI_1a_public_has_no_api_keys_or_secrets() -> None:
    """No API keys or secret tokens appear anywhere inside public/."""
    assert PUBLIC_DIR.exists()
    files = [p for p in PUBLIC_DIR.rglob("*") if p.is_file()]
    assert len(files) >= 3
    forbidden = ("GOOGLE_API_KEY", "GEMINI_API_KEY", "LANGSMITH_API_KEY", "AIza")
    for file_path in files:
        content = file_path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in content, f"Forbidden token {token} found in {file_path}"


def test_UI_2a_root_serves_chat_and_dashboard_html(tmp_path: Path) -> None:
    """GET / serves QuickBasket HTML and static CSS/JS assets load cleanly."""
    fake = FakeChatModel(responses=[])
    app = create_app(model=fake, store=Store(), log_path=tmp_path / "ui.jsonl")
    client = TestClient(app)

    root = client.get("/")
    assert root.status_code == 200
    assert "text/html" in root.headers["content-type"]
    assert "QuickBasket" in root.text

    css = client.get("/styles.css")
    assert css.status_code == 200
    js = client.get("/app.js")
    assert js.status_code == 200


def test_UI_4a_api_routes_take_precedence_over_static_mount(tmp_path: Path) -> None:
    """API endpoints remain reachable when static files are mounted at /."""
    fake = FakeChatModel(responses=[AIMessage(content="Order QB-1005 is out for delivery.")])
    app = create_app(model=fake, store=Store(), log_path=tmp_path / "ui.jsonl")
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/tickets").json() == {"tickets": []}
    assert client.get("/refunds").json() == {"refunds": []}

    chat = client.post("/chat", json={"thread_id": "ui-1", "message": "Where is QB-1005?"})
    assert chat.status_code == 200
    assert "QB-1005" in chat.json()["reply"]


def test_CC_1_and_CC_8_ui_accessibility_and_modern_patterns() -> None:
    """Frontend uses native dialog, accessible table regions, reduced-motion, and no secrets (CC-01..CC-09)."""
    html = (PUBLIC_DIR / "index.html").read_text(encoding="utf-8")
    css = (PUBLIC_DIR / "styles.css").read_text(encoding="utf-8")
    js = (PUBLIC_DIR / "app.js").read_text(encoding="utf-8")

    assert "<dialog" in html
    assert 'role="dialog"' not in html
    assert 'aria-modal=' not in html
    assert 'role="region"' in html
    assert 'tabindex="0"' in html
    assert 'id="ticket-search"' in html
    assert 'id="ticket-priority-filter"' in html

    assert "prefers-reduced-motion" in css
    assert ":focus-visible" in css
    assert "overscroll-behavior: contain" in css
    assert "@container" in css

    assert "showModal" in js
    assert "retry" in js.lower()
    assert "localhost" not in js.lower()
