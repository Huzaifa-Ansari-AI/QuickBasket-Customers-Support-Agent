"""Bounded SQLAlchemy engines and controlled PostgresSaver schema setup (ADR-03, ADR-04)."""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from copilot.config import get_database_url, get_direct_database_url

_runtime_engine: Engine | None = None
_runtime_session_factory: sessionmaker | None = None


def create_runtime_engine(url: str | None = None) -> Engine:
    """Create a bounded pooled engine suitable for Vercel serverless runtime requests."""
    target = url or get_database_url()
    return create_engine(
        target,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=3,
        pool_recycle=300,
    )


def create_direct_engine(url: str | None = None) -> Engine:
    """Create a direct/unpooled engine for Alembic migrations and admin operations."""
    target = url or get_direct_database_url()
    return create_engine(target, pool_pre_ping=True)


def get_runtime_session_factory() -> sessionmaker:
    """Return a cached sessionmaker bound to the pooled runtime engine."""
    global _runtime_engine, _runtime_session_factory
    if _runtime_session_factory is None:
        _runtime_engine = create_runtime_engine()
        _runtime_session_factory = sessionmaker(bind=_runtime_engine, expire_on_commit=False)
    return _runtime_session_factory


def init_checkpointer_schema(direct_url: str | None = None) -> None:
    """Run controlled one-time LangGraph PostgresSaver schema setup on direct connection.

    Never call this per request or on serverless cold start (ADR-03, ADR-04).
    """
    import psycopg
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row

    raw_url = (direct_url or get_direct_database_url()).replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(raw_url, autocommit=True, row_factory=dict_row) as conn:
        saver = PostgresSaver(conn)
        saver.setup()
