"""Validation tests for Milestone M9: GitHub Actions CI workflow (S8)."""

from pathlib import Path

import yaml


def test_S8a_ci_workflow_valid_and_secret_free() -> None:
    """CI workflow triggers on push/pull_request, uses uv, and requires no API keys."""
    ci_path = Path(".github/workflows/ci.yml")
    assert ci_path.exists()

    raw = ci_path.read_text(encoding="utf-8")
    assert "secrets." not in raw
    assert "GOOGLE_API_KEY" not in raw
    assert "LANGSMITH_API_KEY" not in raw

    parsed = yaml.safe_load(raw)
    # PyYAML parses unquoted 'on' key as boolean True
    triggers = parsed.get("on") or parsed.get(True)
    assert "push" in triggers
    assert "pull_request" in triggers

    steps = parsed["jobs"]["test"]["steps"]
    commands = "\n".join(str(s.get("run", "")) for s in steps)
    assert "uv sync" in commands
    assert "uv run pytest" in commands
