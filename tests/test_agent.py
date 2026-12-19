"""Unit tests for Milestone M2: Support chat agent and CLI (R24-R29, L5, L8)."""

import json
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from copilot.agent import TOOL_NAMES, build_agent
from copilot.cli import main as cli_main
from copilot.logs import log_event
from copilot.store import Store
from tests.fakes import FakeChatModel


def test_R24_all_five_tools_run_with_exact_inputs(tmp_path: Path) -> None:
    """Agent exposes exact TOOL_NAMES and executes all 5 tools against Store."""
    assert TOOL_NAMES == [
        "get_order",
        "find_products",
        "check_refund",
        "issue_refund",
        "create_ticket",
    ]

    store = Store(data_dir="data", today="2026-12-21")
    fake = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "get_order", "args": {"order_id": "qb1001"}, "id": "c1"},
                    {"name": "find_products", "args": {"query": "rice"}, "id": "c2"},
                    {
                        "name": "check_refund",
                        "args": {"order_id": "QB-1001", "sku": "F-102", "reason": "expired"},
                        "id": "c3",
                    },
                    {
                        "name": "issue_refund",
                        "args": {"order_id": "QB-1001", "sku": "F-102", "reason": "expired"},
                        "id": "c4",
                    },
                    {
                        "name": "create_ticket",
                        "args": {
                            "summary": "Customer asked for receipt",
                            "category": "other",
                            "priority": "low",
                            "order_id": "QB-1001",
                        },
                        "id": "c5",
                    },
                ],
            ),
            AIMessage(content="All 5 tools executed."),
        ]
    )

    agent = build_agent(fake, store, log_path=tmp_path / "copilot.jsonl")
    cfg = {"configurable": {"thread_id": "t-all"}}
    result = agent.invoke(
        {"messages": [HumanMessage(content="Run checks")]},
        config=cfg,
    )
    if "__interrupt__" in result:
        result = agent.invoke(
            Command(resume={"decisions": [{"type": "approve"}]}),
            config=cfg,
        )

    assert result["messages"][-1].content == "All 5 tools executed."
    assert len(store.list_refunds()) == 1
    assert store.list_refunds()[0]["refund_id"] == "RF-0001"
    assert len(store.list_tickets()) == 1
    assert store.list_tickets()[0]["ticket_id"] == "T-0001"


def test_R25_system_prompt_includes_policies_and_today(tmp_path: Path) -> None:
    """System prompt embeds data/policies.md and store.today."""
    store = Store(data_dir="data", today="2026-12-21")
    fake = FakeChatModel(responses=[AIMessage(content="We deliver 9:00 AM to 9:00 PM.")])
    agent = build_agent(fake, store, log_path=tmp_path / "copilot.jsonl")

    agent.invoke(
        {"messages": [HumanMessage(content="Delivery hours?")]},
        config={"configurable": {"thread_id": "t-pol"}},
    )

    first_call_msgs = fake.received_messages[0]
    system_msg = next(m for m in first_call_msgs if m.type == "system")
    policies_text = Path("data/policies.md").read_text(encoding="utf-8")
    assert policies_text.strip() in system_msg.content
    assert "2026-12-21" in system_msg.content


def test_R26_thread_memory_isolation(tmp_path: Path) -> None:
    """Same thread_id remembers earlier messages; different thread_id shares nothing."""
    store = Store(data_dir="data", today="2026-12-21")
    fake = FakeChatModel(
        responses=[
            AIMessage(content="Order QB-1005 is out for delivery."),
            AIMessage(content="It has cooking oil and bananas."),
            AIMessage(content="Please share your order ID."),
        ]
    )
    agent = build_agent(fake, store, log_path=tmp_path / "copilot.jsonl")

    agent.invoke(
        {"messages": [HumanMessage(content="Where is QB-1005?")]},
        config={"configurable": {"thread_id": "thread-A"}},
    )
    agent.invoke(
        {"messages": [HumanMessage(content="And what was in it?")]},
        config={"configurable": {"thread_id": "thread-A"}},
    )
    agent.invoke(
        {"messages": [HumanMessage(content="What was my order number?")]},
        config={"configurable": {"thread_id": "thread-B"}},
    )

    turn2_contents = [m.content for m in fake.received_messages[1]]
    assert any("Where is QB-1005?" in str(c) for c in turn2_contents)

    turn3_contents = [m.content for m in fake.received_messages[2]]
    assert not any("QB-1005" in str(c) for c in turn3_contents)


def test_R28_broken_tool_logs_error_and_does_not_crash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A tool exception is caught, logged as error/ok=False, and chat continues."""
    store = Store(data_dir="data", today="2026-12-21")

    def boom(order_id: str) -> None:
        raise RuntimeError("database offline")

    monkeypatch.setattr(store, "get_order", boom)

    fake = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "get_order", "args": {"order_id": "QB-1001"}, "id": "c1"}],
            ),
            AIMessage(content="Sorry, I hit a technical error. Would you like me to create a ticket?"),
        ]
    )
    log_path = tmp_path / "copilot.jsonl"
    agent = build_agent(fake, store, log_path=log_path)

    result = agent.invoke(
        {"messages": [HumanMessage(content="Check QB-1001")]},
        config={"configurable": {"thread_id": "t-err"}},
    )

    assert "technical error" in result["messages"][-1].content.lower()
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert any(e["event"] == "tool_call" and e["ok"] is False for e in events)
    assert any(e["event"] == "error" and e["level"] == "ERROR" for e in events)


def test_L5_agent_tool_call_logged_with_timing(tmp_path: Path) -> None:
    """Agent logs message_in, tool_call (with tool, args, ok, ms), and message_out."""
    store = Store(data_dir="data", today="2026-12-21")
    fake = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"name": "get_order", "args": {"order_id": "QB-1018"}, "id": "c1"}],
            ),
            AIMessage(content="Order QB-1018 was delivered."),
        ]
    )
    log_path = tmp_path / "copilot.jsonl"
    agent = build_agent(fake, store, log_path=log_path)

    agent.invoke(
        {"messages": [HumanMessage(content="Check QB-1018, my phone is 0300-1234567")]},
        config={"configurable": {"thread_id": "t-log"}},
    )

    raw_text = log_path.read_text(encoding="utf-8")
    assert "0300-1234567" not in raw_text
    events = [json.loads(line) for line in raw_text.splitlines()]
    names = [e["event"] for e in events]
    assert "message_in" in names
    assert "tool_call" in names
    assert "message_out" in names

    tc = next(e for e in events if e["event"] == "tool_call")
    assert tc["tool"] == "get_order"
    assert tc["args"] == {"order_id": "QB-1018"}
    assert tc["ok"] is True
    assert isinstance(tc["ms"], (int, float)) and tc["ms"] >= 0
    assert tc["thread_id"] == "t-log"


def test_L8_cli_logs_command_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLI logs and logs --last N print readable summary and recent masked lines."""
    log_path = tmp_path / "copilot.jsonl"
    log_event(log_path, "message_in", thread_id="t1", text="My phone is 0300-1234567", chars=24)
    log_event(log_path, "message_out", thread_id="t1", text="Got it.")

    exit_summary = cli_main(["logs", "--log-path", str(log_path)])
    out_summary = capsys.readouterr().out
    assert exit_summary == 0
    assert "messages_in" in out_summary or "Messages in" in out_summary

    exit_tail = cli_main(["logs", "--last", "1", "--log-path", str(log_path)])
    out_tail = capsys.readouterr().out
    assert exit_tail == 0
    assert "message_out" in out_tail
    assert "0300-1234567" not in out_tail


def test_CC_3_prompt_enforces_order_id_grounding_and_privacy(tmp_path: Path) -> None:
    """System prompt forbids inventing order IDs/customer info and keeps multilingual clarity (CC-03, CC-04)."""
    store = Store(data_dir="data", today="2026-12-21")
    fake = FakeChatModel(responses=[AIMessage(content="Please share your order ID (e.g., QB-1001).")])
    agent = build_agent(fake, store, log_path=tmp_path / "ground.jsonl")

    agent.invoke(
        {"messages": [HumanMessage(content="Where is my order?")]},
        config={"configurable": {"thread_id": "t-ground"}},
    )

    sys_msg = str(fake.received_messages[0][0].content).lower()
    assert "never invent an order id" in sys_msg
    assert "another customer" in sys_msg
    assert "ticket id" in sys_msg
    assert "english, urdu, or roman urdu" in sys_msg
