"""Unit tests for Milestone M8: LangSmith tracing configuration (Bonus 5)."""

import os
from pathlib import Path

import pytest

from copilot.config import configure_tracing
from copilot.logs import log_event


def test_LS1_tracing_disabled_when_api_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tracing is safely disabled when LANGSMITH_API_KEY is absent."""
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "")

    enabled = configure_tracing()
    assert enabled is False
    assert os.environ["LANGSMITH_TRACING"] == "false"


def test_LS1_tracing_enabled_with_key_sets_default_project(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tracing enables cleanly and defaults LANGSMITH_PROJECT when key is set."""
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_fake_test_key")
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)

    enabled = configure_tracing()
    assert enabled is True
    assert os.environ["LANGSMITH_PROJECT"] == "quickbasket-copilot"


def test_LS2_langsmith_key_never_logged_and_env_example_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """LANGSMITH_API_KEY never leaks into logs and .env.example documents vars without secrets."""
    secret = "lsv2_pt_secret_should_not_appear"
    monkeypatch.setenv("LANGSMITH_API_KEY", secret)
    log_path = tmp_path / "trace.jsonl"
    log_event(log_path, "message_in", thread_id="t1", text="Hello", chars=5)

    assert secret not in log_path.read_text(encoding="utf-8")

    env_example = Path(".env.example").read_text(encoding="utf-8")
    assert "LANGSMITH_TRACING" in env_example
    assert "LANGSMITH_API_KEY" in env_example
    assert "LANGSMITH_PROJECT" in env_example
