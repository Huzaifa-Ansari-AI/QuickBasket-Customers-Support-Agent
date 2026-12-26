"""Offline tests for P2-B03: Vercel deployment wiring, Neon/Pinecone lazy init, and env isolation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.main import LazyHelpSearch, build_phase2_dependencies, create_app
from copilot.db.repositories import (
    PostgresRateLimitRepository,
    PostgresSessionRepository,
    PostgresTicketRepository,
)
from copilot.store import Store
from tests.fakes import FakeChatModel

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_B03_vercel_json_and_ignore_keep_web_and_exclude_non_runtime() -> None:
    cfg = json.loads((REPO_ROOT / "vercel.json").read_text(encoding="utf-8"))
    exclude = cfg["functions"]["api/main.py"]["excludeFiles"]
    for pattern in ("tests/**", "specs/**", "evals/**", ".venv/**", "logs/**", "migrations/**", "alembic.ini"):
        assert pattern in exclude, f"Expected {pattern} in vercel.json excludeFiles"
    for required in ("data/**", "copilot/**", "public/**", "web/**", "db/**"):
        assert required not in exclude, f"Pattern {required} must NOT match copilot/db or runtime dirs"

    ignore = (REPO_ROOT / ".vercelignore").read_text(encoding="utf-8")
    for entry in (".env", "migrations/", "alembic.ini", "04.5-QuickBasket-Phase2/", "/db/", "/qdrant_data/"):
        assert entry in ignore, f"Expected {entry} in .vercelignore"


def test_B03_lazy_help_search_defers_pinecone_until_query() -> None:
    calls: list[str] = []

    class FakeSearch:
        def search(self, query: str) -> dict[str, Any]:
            calls.append(query)
            return {"found": True, "results": [{"text": "Free delivery", "source": "Delivery", "file": "02.md", "score": 0.9}], "error": None}

    def factory() -> FakeSearch:
        calls.append("factory")
        return FakeSearch()

    lazy = LazyHelpSearch(factory)
    assert calls == [], "Pinecone/embeddings must not initialize on import or construction"
    res = lazy.search("delivery fee")
    assert res["found"] is True
    assert calls == ["factory", "delivery fee"]
    lazy.search("refunds")
    assert calls == ["factory", "delivery fee", "refunds"], "Factory should run once and cache"


def test_B03_phase2_wiring_uses_postgres_repos_when_database_url_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://fake:fake@localhost:5432/testdb")
    monkeypatch.setenv("PINECONE_API_KEY", "pcsk_fake_test_only")
    monkeypatch.setenv("GOOGLE_API_KEY", "AIzaFakeTestOnly")

    fake_factory = object()
    monkeypatch.setattr("api.main.get_runtime_session_factory", lambda: fake_factory)
    monkeypatch.setattr("api.main._build_postgres_checkpointer", lambda _url: None)

    deps = build_phase2_dependencies(
        store=Store(data_dir=REPO_ROOT / "data", today="2026-12-21"),
        log_path=tmp_path / "copilot.jsonl",
        data_dir=REPO_ROOT / "data",
        use_live_services=True,
    )
    assert isinstance(deps["session_repo"], PostgresSessionRepository)
    assert isinstance(deps["rate_limit_repo"], PostgresRateLimitRepository)
    assert isinstance(deps["desk"].repository, PostgresTicketRepository)
    assert isinstance(deps["search"], LazyHelpSearch)
    assert deps["customers"] is not None
    assert "C-101" in deps["customers"]


def test_B03_phase2_wiring_stays_offline_in_memory_without_database_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("copilot.config.load_dotenv", lambda *a, **kw: False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PINECONE_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    deps = build_phase2_dependencies(
        store=Store(data_dir=REPO_ROOT / "data", today="2026-12-21"),
        log_path=tmp_path / "copilot.jsonl",
        data_dir=REPO_ROOT / "data",
        use_live_services=False,
    )
    assert deps["session_repo"] is None
    assert deps["rate_limit_repo"] is None
    assert deps["desk"] is None
    assert deps["search"] is None


def test_B03_health_and_ui_routes_work_without_phase2_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("copilot.config.load_dotenv", lambda *a, **kw: False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PINECONE_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    app = create_app(
        model=None,
        store=Store(data_dir=REPO_ROOT / "data", today="2026-12-21"),
        log_path=tmp_path / "copilot.jsonl",
    )
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/customer/").status_code == 200


def test_B03_api_main_resolves_customers_path_independent_of_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    app = create_app(
        model=FakeChatModel(responses=["ok"]),
        store=Store(data_dir=REPO_ROOT / "data", today="2026-12-21"),
        log_path=tmp_path / "cwd.jsonl",
    )
    client = TestClient(app)
    login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    assert login.status_code == 200


def test_B03_deployment_notes_document_env_isolation_and_no_secrets() -> None:
    notes_path = REPO_ROOT / "specs" / "phase-2" / "bonuses" / "03-vercel-deployment" / "deployment-notes.md"
    assert notes_path.exists(), "deployment-notes.md is missing"
    text = notes_path.read_text(encoding="utf-8")
    for token in ("DATABASE_URL", "DATABASE_URL_DIRECT", "PINECONE_NAMESPACE", "Preview", "Production"):
        assert token in text
    assert "AIza" not in text
    assert "pcsk_" not in text
    assert "postgresql://" not in text
