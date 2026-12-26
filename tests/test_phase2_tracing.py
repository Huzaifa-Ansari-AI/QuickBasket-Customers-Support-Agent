"""Offline unit tests for P2-B06: Sanitized LangSmith tracing for Phase 2."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from copilot.config import configure_tracing, tracing_metadata
from copilot.customer_agent import build_customer_agent, chat_once, stream_chat_events
from copilot.store import Store
from tests.fakes import FakeChatModel


def test_B06_configure_tracing_supports_phase2_default_project_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "")
    assert configure_tracing(default_project="quickbasket-phase2") is False
    assert os.environ["LANGSMITH_TRACING"] == "false"

    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_fake_key_not_real")
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
    assert configure_tracing(default_project="quickbasket-phase2") is True
    assert os.environ["LANGSMITH_PROJECT"] == "quickbasket-phase2"


def test_B06_tracing_metadata_sanitizes_pii_and_excludes_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_super_secret")
    monkeypatch.setenv("GOOGLE_API_KEY", "AIzaFakeSecret")
    monkeypatch.setenv("STAFF_PASSWORD", "staff-pw-secret")

    meta = tracing_metadata(
        customer_id="C-101",
        chat_id="chat-1 0300-1234567",
        event="help_search test@example.com",
    )
    assert meta["phase"] == "phase-2"
    assert meta["customer_id"] == "C-101"
    assert "0300-1234567" not in meta["thread_id"]
    assert "[PHONE]" in meta["thread_id"]
    assert "test@example.com" not in meta["event"]
    assert "[EMAIL]" in meta["event"]

    serialized = str(meta)
    for forbidden in ("lsv2_super_secret", "AIzaFakeSecret", "staff-pw-secret"):
        assert forbidden not in serialized


def test_B06_customer_chat_once_and_stream_work_with_tracing_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)

    store = Store(data_dir="data", today="2026-12-21")
    agent = build_customer_agent(
        model=FakeChatModel(responses=["Grounded reply", "Streamed reply"]),
        store=store,
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(
        agent,
        customer_id="C-101",
        chat_id="t1",
        message="What is the delivery fee?",
        log_path=tmp_path / "copilot.jsonl",
    )
    assert reply == "Grounded reply"

    events = list(
        stream_chat_events(
            agent,
            customer_id="C-101",
            chat_id="t2",
            message="What is the delivery fee?",
            log_path=tmp_path / "copilot.jsonl",
        )
    )
    assert events[-1][0] == "final"
    assert events[-1][1]["reply"] == "Streamed reply"


def test_B06_evidence_doc_covers_three_required_traces_without_secrets() -> None:
    path = Path("specs/phase-2/bonuses/06-langsmith/evidence.md")
    assert path.exists(), "Missing specs/phase-2/bonuses/06-langsmith/evidence.md"
    text = path.read_text(encoding="utf-8")
    for required in (
        "help-center search",
        "handover",
        "blocked",
        "20-customer-reviews.md",
        "FREE-ALL-9",
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_PROJECT",
    ):
        assert required.lower() in text.lower(), f"Missing '{required}' in evidence.md"
    assert "lsv2_pt_" not in text
    assert "AIza" not in text
    assert "pcsk_" not in text
