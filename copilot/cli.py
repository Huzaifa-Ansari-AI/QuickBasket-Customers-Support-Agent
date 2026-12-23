"""Command-line interface for QuickBasket Support Copilot (R27, L6, L8, G8)."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from copilot.agent import _extract_text, build_agent
from copilot.config import (
    get_embeddings,
    get_model,
    get_pinecone_index,
    get_pinecone_namespace,
)
from copilot.knowledge import build_index
from copilot.logs import log_event, summarize_logs
from copilot.store import Store
from copilot.triage import triage_message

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


def _stream_turn(
    agent: Any,
    payload: Any,
    config: dict[str, Any],
) -> tuple[str, list[Any]]:
    """Stream one agent turn, printing tool steps and returning (final_reply, interrupts)."""
    final_reply = ""
    interrupts: list[Any] = []
    for chunk in agent.stream(payload, config=config, stream_mode="updates"):
        if "__interrupt__" in chunk:
            interrupts.extend(chunk["__interrupt__"])
            continue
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
    return final_reply, interrupts


def _prompt_staff_decisions(
    interrupts: list[Any],
    log_path: Path,
    thread_id: str,
) -> list[dict[str, str]]:
    """Prompt staff to approve or reject pending refund calls and log each decision (G8, L6)."""
    decisions: list[dict[str, str]] = []
    for intr in interrupts:
        value = getattr(intr, "value", intr)
        action_requests = value.get("action_requests", []) if isinstance(value, dict) else []
        for req in action_requests:
            tool_name = req.get("name", "issue_refund")
            args = req.get("args", {})
            print(f"\n[Staff Approval Required] {tool_name}({json.dumps(args, ensure_ascii=False)})")
            while True:
                choice = input("Decision (approve/reject): ").strip().lower()
                if choice in ("approve", "reject"):
                    break
                print("Please enter 'approve' or 'reject'.")
            reason = input("Reason: ").strip() or ("Approved by staff" if choice == "approve" else "Rejected by staff")
            log_event(
                log_path,
                "approval",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                decision=choice,
                reason=reason,
            )
            if choice == "approve":
                decisions.append({"type": "approve"})
            else:
                decisions.append({"type": "reject", "message": reason})
    return decisions


def _run_chat(log_path: Path) -> int:
    """Run interactive staff chat in the terminal with HITL refund approvals (R27, G8)."""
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
        final_reply, interrupts = _stream_turn(
            agent,
            {"messages": [HumanMessage(content=user_input)]},
            config,
        )

        while interrupts:
            decisions = _prompt_staff_decisions(interrupts, log_path, thread_id)
            final_reply, interrupts = _stream_turn(
                agent,
                Command(resume={"decisions": decisions}),
                config,
            )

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

    triage_parser = subparsers.add_parser("triage", help="Triage a single customer message")
    triage_parser.add_argument("message", help="Customer message to triage")

    rebuild_parser = subparsers.add_parser(
        "rebuild-index",
        help="Rebuild the Pinecone help-center knowledge base namespace idempotently",
    )
    rebuild_parser.add_argument("--folder", default="data/help", help="Help Markdown folder")
    rebuild_parser.add_argument(
        "--namespace",
        default=None,
        help="Pinecone namespace (defaults to PINECONE_NAMESPACE env var)",
    )

    return parser


def _run_triage(message: str) -> int:
    """Classify one customer message and print structured JSON output (R19)."""
    try:
        model = get_model()
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    result = triage_message(message, model)
    print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    return 0


def _run_rebuild_index(folder: str, namespace: str | None) -> int:
    """Rebuild the Pinecone help-center index idempotently (K5)."""
    try:
        embeddings = get_embeddings()
        index = get_pinecone_index()
        target_ns = namespace or get_pinecone_namespace()
        stats = build_index(index=index, embeddings=embeddings, namespace=target_ns, folder=folder)
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Index rebuild failed: {type(exc).__name__}", file=sys.stderr)
        return 1

    print(
        f"Rebuilt namespace '{target_ns}': "
        f"{stats['pages']} pages, {stats['chunks']} chunks."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "triage":
        return _run_triage(args.message)
    if args.command == "rebuild-index":
        return _run_rebuild_index(args.folder, args.namespace)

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
