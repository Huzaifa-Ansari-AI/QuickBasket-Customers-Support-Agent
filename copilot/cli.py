"""Command-line interface for QuickBasket Support Copilot (R27, L8)."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from copilot.agent import _extract_text, build_agent
from copilot.config import get_model
from copilot.logs import summarize_logs
from copilot.store import Store

DEFAULT_LOG_PATH = Path("logs/copilot.jsonl")


def _print_summary(log_path: Path) -> None:
    """Print log summary counts in a staff-friendly format (L7, L8)."""
    summary = summarize_logs(log_path)
    print("QuickBasket Log Summary")
    print("-" * 28)
    for key, value in summary.items():
        print(f"{key}: {value}")


def _print_last_lines(log_path: Path, count: int) -> None:
    """Print the last N JSONL log entries in a readable format (L8)."""
    if not log_path.exists():
        print(f"No log file found at {log_path}.")
        return
    lines = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        print("Log file is empty.")
        return
    for raw in lines[-max(1, count) :]:
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            print(raw)
            continue
        ts = entry.get("time", "")
        level = entry.get("level", "INFO")
        event = entry.get("event", "")
        tid = entry.get("thread_id", "-")
        extras = {
            k: v
            for k, v in entry.items()
            if k not in ("time", "level", "event", "thread_id")
        }
        print(f"[{ts}] {level:<7} {event} (thread={tid}) {json.dumps(extras, ensure_ascii=False)}")


def _run_chat(log_path: Path) -> int:
    """Run interactive staff chat in the terminal (R27)."""
    try:
        model = get_model()
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    store = Store()
    agent = build_agent(model=model, store=store, log_path=log_path)
    thread_id = uuid.uuid4().hex[:8]
    print(f"QuickBasket Support Copilot (thread={thread_id}). Type 'new' for new chat, 'exit' to quit.")

    while True:
        try:
            user_input = input("\nCustomer> ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        cmd = user_input.strip().lower()
        if cmd == "exit":
            print("Goodbye.")
            break
        if cmd == "new":
            thread_id = uuid.uuid4().hex[:8]
            print(f"Started new chat (thread={thread_id}).")
            continue

        config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
        final_reply = ""
        for chunk in agent.stream(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
            stream_mode="updates",
        ):
            for node_update in chunk.values():
                if not isinstance(node_update, dict):
                    continue
                for msg in node_update.get("messages", []):
                    if isinstance(msg, AIMessage):
                        for tc in getattr(msg, "tool_calls", []) or []:
                            print(f"...using {tc.get('name', 'tool')}")
                        text = _extract_text(msg)
                        if text:
                            final_reply = text

        if final_reply:
            print(f"\nCopilot> {final_reply}")
        else:
            print("\nCopilot> (no reply)")

    return 0


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(prog="copilot.cli", description="QuickBasket Support Copilot CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    chat_parser = subparsers.add_parser("chat", help="Start interactive support chat")
    chat_parser.add_argument("--log-path", default=str(DEFAULT_LOG_PATH), help="Path to JSONL log file")

    logs_parser = subparsers.add_parser("logs", help="Show log summary or recent entries")
    logs_parser.add_argument("--last", type=int, default=None, help="Show last N log lines")
    logs_parser.add_argument("--log-path", default=str(DEFAULT_LOG_PATH), help="Path to JSONL log file")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    log_path = Path(args.log_path)

    if args.command == "chat":
        return _run_chat(log_path)
    if args.command == "logs":
        if args.last is not None:
            _print_last_lines(log_path, args.last)
        else:
            _print_summary(log_path)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
