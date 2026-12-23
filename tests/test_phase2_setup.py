"""Offline setup tests for Milestone P2-M00: Phase 2 Foundation (P1-P7, ADR-01..ADR-05)."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path

import pytest

from copilot import config
from tests.fakes import FakeClock, FakeVectorIndex, fake_embeddings

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_P2_S1_phase2_assets_and_dependencies_clean() -> None:
    """Supplied Phase 2 data/eval files exist; pyproject avoids Qdrant and langchain-community."""
    help_pages = list((REPO_ROOT / "data" / "help").glob("*.md"))
    assert len(help_pages) == 20

    customers = json.loads((REPO_ROOT / "data" / "customers.json").read_text(encoding="utf-8"))
    assert len(customers) == 25

    for eval_name in ("help_cases.jsonl", "handover_cases.jsonl", "attacks_phase2.jsonl"):
        assert (REPO_ROOT / "evals" / eval_name).exists()

    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8").lower()
    assert "langchain-pinecone" in pyproject
    assert "pinecone" in pyproject
    assert "sqlalchemy" in pyproject
    assert "psycopg" in pyproject
    assert "alembic" in pyproject
    assert "langgraph-checkpoint-postgres" in pyproject
    assert "langchain-community" not in pyproject
    assert "qdrant" not in pyproject

    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "db/" in gitignore
    assert "qdrant_data/" in gitignore


def test_P2_S2_fake_embeddings_and_vector_index_deterministic() -> None:
    """fake_embeddings() and FakeVectorIndex work offline with cosine scoring and dim checks."""
    emb = fake_embeddings(size=64)
    v1 = emb.embed_query("delivery fee is Rs 150")
    v2 = emb.embed_query("delivery fee is Rs 150")
    assert len(v1) == 64
    assert v1 == v2

    index = FakeVectorIndex(dimension=64)
    index.upsert(
        [{"id": "c1", "values": v1, "metadata": {"file": "03-delivery-times-and-fees.md"}}],
        namespace="help-test",
    )
    res = index.query(v2, top_k=3, namespace="help-test")
    assert len(res["matches"]) == 1
    assert res["matches"][0]["score"] > 0.99
    assert index.query(v2, top_k=3, namespace="other-ns")["matches"] == []

    with pytest.raises(ValueError, match="dimension mismatch"):
        index.upsert([{"id": "bad", "values": [0.1, 0.2]}], namespace="help-test")

    clock = FakeClock()
    start = clock.now()
    assert (clock.advance(minutes=10) - start).total_seconds() == 600


def test_P2_S3_db_url_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_database_url and get_direct_database_url normalize DATABASE_URL_UNPOOLED safely."""
    monkeypatch.setattr("copilot.config.load_dotenv", lambda *a, **kw: False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_DIRECT", raising=False)
    monkeypatch.delenv("DATABASE_URL_UNPOOLED", raising=False)

    with pytest.raises(ValueError, match="DATABASE_URL"):
        config.get_database_url()
    with pytest.raises(ValueError, match="DATABASE_URL_DIRECT"):
        config.get_direct_database_url()

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@ep-pooler.neon.tech/qb?sslmode=require")
    monkeypatch.setenv("DATABASE_URL_UNPOOLED", "postgresql://user:pass@ep-direct.neon.tech/qb?sslmode=require")
    assert "ep-pooler" in config.get_database_url()
    assert "ep-direct" in config.get_direct_database_url()

    monkeypatch.setenv("DATABASE_URL_DIRECT", "postgresql://user:pass@ep-override.neon.tech/qb?sslmode=require")
    assert "ep-override" in config.get_direct_database_url()


def test_P2_S4_missing_embeddings_or_pinecone_key_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing GOOGLE_API_KEY or PINECONE_API_KEY raises clear ValueError without leaking secrets."""
    monkeypatch.setattr("copilot.config.load_dotenv", lambda *a, **kw: False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("PINECONE_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
        config.get_embeddings()

    with pytest.raises(ValueError, match="PINECONE_API_KEY"):
        config.get_vector_client()


def test_P2_S5_sqlalchemy_models_and_constraints_defined() -> None:
    """SQLAlchemy metadata includes required Phase 2 tables and UNIQUE(order_id, sku) refund guard."""
    from copilot.db.models import Base

    table_names = set(Base.metadata.tables.keys())
    expected = {
        "sessions",
        "login_attempts",
        "message_rate_limits",
        "chat_refund_attempts",
        "tickets",
        "ticket_notes",
        "refunds",
    }
    assert expected.issubset(table_names)

    refunds_table = Base.metadata.tables["refunds"]
    unique_col_sets = [
        {col.name for col in constraint.columns}
        for constraint in refunds_table.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    ]
    assert {"order_id", "sku"} in unique_col_sets


def test_P2_S6_alembic_initial_migration_compiles() -> None:
    """Alembic config and initial migration compile cleanly offline."""
    assert (REPO_ROOT / "alembic.ini").exists()
    migration_file = REPO_ROOT / "migrations" / "versions" / "0001_initial_phase2_schema.py"
    assert migration_file.exists()
    py_compile.compile(str(migration_file), doraise=True)
