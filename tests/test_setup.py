"""Setup verification tests for Milestone M0 (S1-S7)."""

import json
from pathlib import Path

import pytest
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool

from copilot.config import get_model, store_today
from tests.fakes import FakeChatModel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_S7a_data_files_load() -> None:
    """Data files load cleanly with 25 orders and 20 products."""
    orders = json.loads((DATA_DIR / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))
    policies = (DATA_DIR / "policies.md").read_text(encoding="utf-8")

    assert len(orders) == 25
    assert len(products) == 20
    assert "QuickBasket" in policies


def test_S7b_settings_read_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings are read from environment variables and temperature is not forced."""
    monkeypatch.setenv("STORE_TODAY", "2026-12-25")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-fake-key-123")
    monkeypatch.setenv("MODEL", "google_genai:gemini-3.1-flash-lite")
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "6")

    assert store_today() == "2026-12-25"
    model = get_model()
    assert model is not None
    # Gemini 3 default temperature must not be overridden to a low value
    temp = getattr(model, "temperature", None)
    assert temp is None or temp == 1.0


def test_S4a_missing_api_key_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing GOOGLE_API_KEY raises a clear ValueError naming GOOGLE_API_KEY."""
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    monkeypatch.setenv("MODEL", "google_genai:gemini-3.1-flash-lite")

    with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
        get_model()


def test_S4b_missing_model_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing MODEL raises a clear ValueError naming MODEL."""
    monkeypatch.setenv("GOOGLE_API_KEY", "test-fake-key-123")
    monkeypatch.setenv("MODEL", "")

    with pytest.raises(ValueError, match="MODEL"):
        get_model()


def test_S7c_fake_model_tool_call_in_agent() -> None:
    """FakeChatModel executes a scripted tool call inside create_agent and records messages."""
    calls: list[str] = []

    @tool
    def ping(target: str) -> str:
        """Ping a target name."""
        calls.append(target)
        return f"pong:{target}"

    fake_model = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "ping", "args": {"target": "quickbasket"}, "id": "call_1"}],
            ),
            AIMessage(content="Pinged quickbasket successfully."),
        ]
    )

    agent = create_agent(model=fake_model, tools=[ping])
    result = agent.invoke({"messages": [HumanMessage(content="Ping quickbasket")]})

    assert calls == ["quickbasket"]
    assert result["messages"][-1].content == "Pinged quickbasket successfully."
    assert len(fake_model.received_messages) == 2
