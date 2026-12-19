"""Isolated runtime container for FastAPI backend."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from copilot.agent import _extract_text, build_agent
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.safety import G3_REFUSAL_MESSAGE, check_input
from copilot.store import Store

_DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def resolve_log_path(log_path: str | Path | None = None) -> Path:
    """Resolve a writable JSONL log path, falling back to /tmp on serverless read-only FS."""
    if log_path is not None:
        return Path(log_path)
    if os.getenv("VERCEL") == "1":
        return Path(tempfile.gettempdir()) / "copilot.jsonl"
    default = Path("logs/copilot.jsonl")
    try:
        default.parent.mkdir(parents=True, exist_ok=True)
        if not os.access(default.parent, os.W_OK):
            return Path(tempfile.gettempdir()) / "copilot.jsonl"
        return default
    except OSError:
        return Path(tempfile.gettempdir()) / "copilot.jsonl"


class CopilotRuntime:
    """Holds per-app Store, Checkpointer, Agent, and pending HITL approvals."""

    def __init__(
        self,
        model: BaseChatModel | None = None,
        store: Store | None = None,
        log_path: str | Path | None = None,
    ) -> None:
        self._model = model
        self.store = store if store is not None else Store(data_dir=_DEFAULT_DATA_DIR)
        self.log_path = resolve_log_path(log_path)
        self.checkpointer = InMemorySaver()
        self._agent: Any | None = None
        self.pending_approvals: dict[str, dict[str, Any]] = {}

    def get_or_create_model(self) -> BaseChatModel:
        """Return injected model or lazily initialize from environment."""
        if self._model is None:
            self._model = get_model()
        return self._model

    def get_agent(self) -> Any:
        """Lazily build the LangChain support agent on first use."""
        if self._agent is None:
            model = self.get_or_create_model()
            self._agent = build_agent(
                model=model,
                store=self.store,
                checkpointer=self.checkpointer,
                log_path=self.log_path,
            )
        return self._agent

    def _extract_pending(self, thread_id: str, result: dict[str, Any]) -> dict[str, Any] | None:
        interrupts = result.get("__interrupt__")
        if not interrupts:
            self.pending_approvals.pop(thread_id, None)
            return None
        intr = interrupts[0]
        value = getattr(intr, "value", intr)
        reqs = value.get("action_requests", []) if isinstance(value, dict) else []
        if not reqs:
            return None
        req = reqs[0]
        args = dict(req.get("args", {}))
        amount: int | None = None
        if str(req.get("name", "issue_refund")) == "issue_refund":
            order_id = str(args.get("order_id", "")).strip()
            sku = str(args.get("sku", "")).strip()
            reason = str(args.get("reason", "")).strip()
            if order_id and sku and reason:
                eligibility = self.store.check_refund(order_id, sku, reason)
                if eligibility.get("eligible"):
                    raw_amt = eligibility.get("amount")
                    amount = int(raw_amt) if isinstance(raw_amt, (int, float)) else None

        pending = {
            "thread_id": thread_id,
            "tool": str(req.get("name", "issue_refund")),
            "args": args,
            "amount": amount,
        }
        self.pending_approvals[thread_id] = pending
        return pending

    def _extract_reply(self, result: dict[str, Any]) -> str:
        for msg in reversed(result.get("messages", [])):
            if isinstance(msg, AIMessage):
                text = _extract_text(msg)
                if text:
                    return text
        return ""

    def chat(self, thread_id: str, message: str) -> dict[str, Any]:
        """Run one chat turn and return status, reply, and any pending approval."""
        try:
            agent = self.get_agent()
        except ValueError:
            reason = check_input(message)
            if reason is not None:
                log_event(
                    self.log_path,
                    "guardrail_blocked",
                    level="WARNING",
                    thread_id=thread_id,
                    reason=reason,
                    text=message,
                )
                return {
                    "thread_id": thread_id,
                    "status": "completed",
                    "reply": G3_REFUSAL_MESSAGE,
                    "pending_approval": None,
                }
            raise
        config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
        result = agent.invoke({"messages": [HumanMessage(content=message)]}, config=config)
        pending = self._extract_pending(thread_id, result)
        if pending is not None:
            return {
                "thread_id": thread_id,
                "status": "approval_required",
                "reply": "Refund request is awaiting staff approval.",
                "pending_approval": pending,
            }
        return {
            "thread_id": thread_id,
            "status": "completed",
            "reply": self._extract_reply(result),
            "pending_approval": None,
        }

    def approve(self, thread_id: str, decision: str, reason: str = "") -> dict[str, Any]:
        """Log staff decision and resume an interrupted thread."""
        pending = self.pending_approvals.get(thread_id)
        if pending is None:
            raise LookupError(f"No pending approval found for thread '{thread_id}'.")

        clean_reason = reason.strip() or (
            "Approved by staff" if decision == "approve" else "Rejected by staff"
        )
        log_event(
            self.log_path,
            "approval",
            level="INFO",
            thread_id=thread_id,
            tool=pending["tool"],
            decision=decision,
            reason=clean_reason,
        )

        decision_payload = (
            {"type": "approve"}
            if decision == "approve"
            else {"type": "reject", "message": clean_reason}
        )
        agent = self.get_agent()
        config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
        result = agent.invoke(
            Command(resume={"decisions": [decision_payload]}),
            config=config,
        )
        next_pending = self._extract_pending(thread_id, result)
        if next_pending is not None:
            return {
                "thread_id": thread_id,
                "status": "approval_required",
                "reply": "Another refund request is awaiting staff approval.",
                "pending_approval": next_pending,
            }
        return {
            "thread_id": thread_id,
            "status": "completed",
            "reply": self._extract_reply(result),
            "pending_approval": None,
        }

    def summary(self) -> dict[str, int]:
        """Return log summary metrics."""
        return summarize_logs(self.log_path)
