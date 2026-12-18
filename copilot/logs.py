"""Structured JSON Lines logging and log summary utilities (L1-L7)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii


def _mask_recursive(value: Any) -> Any:
    """Recursively mask PII in strings, lists, tuples, and dicts."""
    if isinstance(value, str):
        return mask_pii(value)
    if isinstance(value, list):
        return [_mask_recursive(item) for item in value]
    if isinstance(value, tuple):
        return [_mask_recursive(item) for item in value]
    if isinstance(value, dict):
        return {k: _mask_recursive(v) for k, v in value.items()}
    return value


def log_event(
    path: str | Path,
    event: str,
    level: str = "INFO",
    **fields: Any,
) -> dict[str, Any]:
    """Write a single PII-masked JSONL event to path and return the record dict."""
    masked_fields = _mask_recursive(fields)

    if "text" in masked_fields and isinstance(masked_fields["text"], str):
        if event in ("message_in", "message_out"):
            masked_fields["text"] = masked_fields["text"][:500]
        elif event == "guardrail_blocked":
            masked_fields["text"] = masked_fields["text"][:200]

    record: dict[str, Any] = {
        "time": datetime.now().replace(microsecond=0).isoformat(),
        "level": level,
        "event": event,
    }
    for key, val in masked_fields.items():
        if key == "thread_id" and val is None:
            continue
        record[key] = val

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Compute summary counters from a JSONL log file (L7)."""
    counts = {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }
    target = Path(path)
    if not target.exists():
        return counts

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        event = entry.get("event")
        if event == "message_in":
            counts["messages_in"] += 1
        elif event == "message_out":
            counts["messages_out"] += 1
        elif event == "tool_call":
            counts["tool_calls"] += 1
            if entry.get("ok") is False:
                counts["tool_errors"] += 1
        elif event in ("guardrail_blocked", "prompt_leak_blocked"):
            counts["blocked"] += 1
        elif event == "approval" and entry.get("tool") == "issue_refund":
            decision = entry.get("decision")
            if decision in ("approve", "auto"):
                counts["refunds_approved"] += 1
            elif decision == "reject":
                counts["refunds_rejected"] += 1

        if entry.get("level") == "ERROR":
            counts["errors"] += 1

    return counts
