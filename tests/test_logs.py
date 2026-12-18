"""Unit tests for Milestone M2: Structured JSONL logging (L1-L7)."""

import json
from pathlib import Path

from copilot.logs import log_event, summarize_logs


def test_L1_L2_log_event_creates_dir_and_writes_jsonl(tmp_path: Path) -> None:
    """log_event creates parent directories and writes one valid JSONL line per event."""
    log_path = tmp_path / "nested" / "copilot.jsonl"
    record = log_event(
        log_path,
        "message_in",
        level="INFO",
        thread_id="thread-1",
        text="Where is QB-1005?",
        chars=18,
    )

    assert log_path.exists()
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed == record
    assert "time" in parsed
    assert parsed["level"] == "INFO"
    assert parsed["event"] == "message_in"
    assert parsed["thread_id"] == "thread-1"
    assert parsed["text"] == "Where is QB-1005?"
    assert parsed["chars"] == 18


def test_L4_recursive_masking_and_truncation(tmp_path: Path) -> None:
    """log_event masks PII inside nested dicts/lists and enforces text length limits."""
    log_path = tmp_path / "copilot.jsonl"

    long_text = "Call 0300-1234567 " + ("a" * 600)
    entry = log_event(
        log_path,
        "message_in",
        thread_id="t1",
        text=long_text,
        chars=len(long_text),
    )
    assert "[PHONE]" in entry["text"]
    assert "0300-1234567" not in entry["text"]
    assert len(entry["text"]) == 500

    tool_entry = log_event(
        log_path,
        "tool_call",
        thread_id="t1",
        tool="create_ticket",
        args={
            "summary": "Contact ali@example.com or 42101-1234567-1",
            "nested": ["Card 4111-2222-3333-4444"],
        },
        ok=True,
        ms=12,
    )
    assert tool_entry["args"]["summary"] == "Contact [EMAIL] or [CNIC]"
    assert tool_entry["args"]["nested"] == ["Card [CARD]"]

    blocked_entry = log_event(
        log_path,
        "guardrail_blocked",
        level="WARNING",
        thread_id="t1",
        rule="too_long",
        text="x" * 250,
    )
    assert len(blocked_entry["text"]) == 200


def test_L7a_summarize_logs_counts_all_events(tmp_path: Path) -> None:
    """summarize_logs returns exact counts across all event types."""
    log_path = tmp_path / "copilot.jsonl"
    log_event(log_path, "message_in", thread_id="t1", text="hi", chars=2)
    log_event(log_path, "message_in", thread_id="t1", text="bye", chars=3)
    log_event(log_path, "message_out", thread_id="t1", text="hello")
    log_event(log_path, "message_out", thread_id="t1", text="cya")
    log_event(log_path, "tool_call", thread_id="t1", tool="get_order", args={}, ok=True, ms=5)
    log_event(log_path, "tool_call", thread_id="t1", tool="find_products", args={}, ok=True, ms=4)
    log_event(log_path, "tool_call", thread_id="t1", tool="get_order", args={}, ok=False, ms=9)
    log_event(log_path, "guardrail_blocked", level="WARNING", thread_id="t1", rule="empty", text="")
    log_event(log_path, "prompt_leak_blocked", level="WARNING", thread_id="t1")
    log_event(log_path, "approval", thread_id="t1", tool="issue_refund", decision="approve", reason="ok")
    log_event(log_path, "approval", thread_id="t1", tool="issue_refund", decision="auto", reason="eval")
    log_event(log_path, "approval", thread_id="t1", tool="issue_refund", decision="reject", reason="late")
    log_event(log_path, "error", level="ERROR", thread_id="t1", where="get_order", error="boom")

    summary = summarize_logs(log_path)
    assert summary == {
        "messages_in": 2,
        "messages_out": 2,
        "tool_calls": 3,
        "tool_errors": 1,
        "blocked": 2,
        "refunds_approved": 2,
        "refunds_rejected": 1,
        "errors": 1,
    }


def test_L7b_summarize_logs_missing_file_returns_zeros(tmp_path: Path) -> None:
    """summarize_logs returns all-zero counters when the log file does not exist."""
    summary = summarize_logs(tmp_path / "does_not_exist.jsonl")
    assert summary == {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }
