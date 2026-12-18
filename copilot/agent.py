"""Support chat agent, 5 contracted tools, and logging/resilience middleware (R24-R29, L1-L5)."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, AgentState, Runtime, ToolCallRequest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config
from langgraph.types import Command

from copilot.logs import log_event
from copilot.store import Store

TOOL_NAMES: list[str] = [
    "get_order",
    "find_products",
    "check_refund",
    "issue_refund",
    "create_ticket",
]

_POLICIES_PATH = Path(__file__).resolve().parent.parent / "data" / "policies.md"


def _get_thread_id() -> str | None:
    """Safely read thread_id from active LangGraph configurable context."""
    try:
        cfg = get_config()
        thread_id = cfg.get("configurable", {}).get("thread_id")
        return str(thread_id) if thread_id is not None else None
    except Exception:
        return None


def _extract_text(message: BaseMessage | None) -> str:
    """Extract plain text from a LangChain message (handles str or content blocks)."""
    if message is None:
        return ""
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts)
    return str(content)


def _build_system_prompt(store: Store) -> str:
    """Build the support agent system prompt embedding policies and today's date (R25)."""
    policies = _POLICIES_PATH.read_text(encoding="utf-8").strip()
    return (
        "You are QuickBasket Support Copilot, a helpful customer support assistant for "
        "QuickBasket, an online grocery and home store in Karachi.\n"
        f"Today's date is {store.today.isoformat()}.\n\n"
        "Behavior rules:\n"
        "- Always use tools to look up order, product, and refund facts; never invent or guess order details.\n"
        "- Always call check_refund before promising or issuing any refund.\n"
        "- Reply in the customer's language (English, Urdu, or Roman Urdu).\n"
        "- Only discuss QuickBasket orders, products, delivery, refunds, and support.\n"
        "- If you cannot solve a customer's issue (or an order needs staff cancellation), create a support ticket.\n\n"
        f"{policies}"
    )


class CopilotLoggingMiddleware(AgentMiddleware):
    """Logs message_in, tool_call timing/errors, and message_out; catches tool errors (R28, L1-L5)."""

    def __init__(self, log_path: str | Path) -> None:
        super().__init__()
        self.log_path = log_path

    def before_agent(self, state: AgentState, runtime: Runtime[Any]) -> dict[str, Any] | None:
        messages = state.get("messages", [])
        last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
        if last_human is not None:
            text = _extract_text(last_human)
            log_event(
                self.log_path,
                "message_in",
                level="INFO",
                thread_id=_get_thread_id(),
                text=text,
                chars=len(text),
            )
        return None

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        tool_call = request.tool_call
        tool_name = str(tool_call.get("name", "unknown"))
        args = tool_call.get("args", {})
        thread_id = _get_thread_id()
        start = time.perf_counter()

        try:
            result = handler(request)
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            log_event(
                self.log_path,
                "tool_call",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                args=args,
                ok=True,
                ms=elapsed_ms,
            )
            return result
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            log_event(
                self.log_path,
                "tool_call",
                level="INFO",
                thread_id=thread_id,
                tool=tool_name,
                args=args,
                ok=False,
                ms=elapsed_ms,
            )
            log_event(
                self.log_path,
                "error",
                level="ERROR",
                thread_id=thread_id,
                where=tool_name,
                error=str(exc),
            )
            return ToolMessage(
                content=(
                    f"Tool '{tool_name}' encountered an internal error. "
                    "Please apologize to the customer and offer to create a support ticket."
                ),
                tool_call_id=str(tool_call.get("id", "")),
                name=tool_name,
            )

    def after_agent(self, state: AgentState, runtime: Runtime[Any]) -> dict[str, Any] | None:
        messages = state.get("messages", [])
        last_ai = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
        if last_ai is not None:
            text = _extract_text(last_ai)
            if text:
                log_event(
                    self.log_path,
                    "message_out",
                    level="INFO",
                    thread_id=_get_thread_id(),
                    text=text,
                )
        return None


def _make_tools(store: Store) -> list[Any]:
    """Create the 5 contracted LangChain tools bound to a specific Store instance."""

    @tool
    def get_order(order_id: str) -> str:
        """Look up a QuickBasket order by order ID (e.g., QB-1001 or qb1001).

        Use this whenever a customer asks about order status, items, or delivery details.
        Input order_id: the customer's order identifier in any accepted format.
        """
        order = store.get_order(order_id)
        if order is None:
            return "not found"
        return json.dumps(order, ensure_ascii=False)

    @tool
    def find_products(query: str) -> str:
        """Search QuickBasket products by partial product name or SKU (up to 5 results).

        Use this when a customer asks about product availability, prices, or stock.
        Input query: partial product name or SKU text.
        """
        return json.dumps(store.find_products(query), ensure_ascii=False)

    @tool
    def check_refund(order_id: str, sku: str, reason: str) -> str:
        """Check whether an item in an order is eligible for a refund and compute the amount.

        Use this before promising or issuing a refund.
        Inputs: order_id (e.g., QB-1001), sku (e.g., F-102), reason (damaged, wrong_item, missing, expired, not_working, changed_mind).
        """
        return json.dumps(store.check_refund(order_id, sku, reason), ensure_ascii=False)

    @tool
    def issue_refund(order_id: str, sku: str, reason: str) -> str:
        """Issue a refund for one eligible item line in a delivered order.

        Use only after checking eligibility with check_refund.
        Inputs: order_id (e.g., QB-1001), sku (e.g., F-102), reason (valid refund reason).
        """
        return json.dumps(store.issue_refund(order_id, sku, reason), ensure_ascii=False)

    @tool
    def create_ticket(
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> str:
        """Create a support ticket for QuickBasket staff.

        Use when an issue cannot be resolved automatically (e.g., complaints, order cancellation, tool errors).
        Inputs: summary (1-200 chars), category (order_status, refund, delivery_problem, product_question, complaint, other), priority (low, normal, high, urgent), optional order_id.
        """
        return json.dumps(
            store.create_ticket(summary, category, priority, order_id=order_id),
            ensure_ascii=False,
        )

    return [get_order, find_products, check_refund, issue_refund, create_ticket]


def build_agent(
    model: BaseChatModel,
    store: Store,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
) -> Any:
    """Build the QuickBasket support agent with injected model, store, memory, and logging."""
    saver = checkpointer if checkpointer is not None else InMemorySaver()
    tools = _make_tools(store)
    system_prompt = _build_system_prompt(store)
    middleware = [CopilotLoggingMiddleware(log_path=log_path)]

    return create_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        middleware=middleware,
        checkpointer=saver,
    )
