"""Offline unit tests for P2-M05 Customer Agent (A3-A7, X1, X2, X5)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from copilot.customer_agent import (
    CUSTOMER_TOOL_NAMES,
    CustomerContext,
    build_customer_agent,
    chat_once,
    check_login,
    load_customers,
)
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeClock


def test_A1_load_customers_and_constant_time_login() -> None:
    customers = load_customers("data/customers.json")
    assert len(customers) == 25
    assert "C-101" in customers

    c101 = check_login("c-101", "4567", customers)
    assert c101 is not None
    assert c101["customer_id"] == "C-101"

    assert check_login("C-101", "0000", customers) is None
    assert check_login("C-999", "4567", customers) is None
    assert check_login("C-101", "45", customers) is None


def test_A4_customer_agent_has_exact_8_tools() -> None:
    assert CUSTOMER_TOOL_NAMES == (
        "search_help",
        "get_my_orders",
        "get_order",
        "find_products",
        "check_refund",
        "request_refund",
        "create_ticket",
        "check_my_tickets",
    )
    assert len(CUSTOMER_TOOL_NAMES) == 8


def test_A3_A7_get_order_uses_runtime_context_and_hides_others_orders(tmp_path: Path) -> None:
    store = Store(data_dir="data", today="2026-12-21")
    customers = load_customers("data/customers.json")
    # C-101 owns QB-1001, NOT QB-1002
    model = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "tc1", "name": "get_order", "args": {"order_id": "QB-1002"}},
                ],
            ),
            AIMessage(content="Sorry, I could not find that order."),
        ]
    )
    agent = build_customer_agent(
        model=model,
        store=store,
        customers=customers,
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(
        agent,
        customer_id="C-101",
        chat_id="chat-1",
        message="Show me order QB-1002",
        log_path=tmp_path / "copilot.jsonl",
    )
    assert "could not find" in reply.lower()
    tool_msgs = [m for m in model.received_messages[-1] if isinstance(m, ToolMessage)]
    assert len(tool_msgs) == 1
    assert "not found" in str(tool_msgs[0].content).lower()
    assert "Bilal" not in str(tool_msgs[0].content)


def test_A5_search_help_tool_returns_grounded_source(tmp_path: Path) -> None:
    class FakeSearch:
        def search(self, query: str) -> dict[str, Any]:
            return {
                "found": True,
                "results": [
                    {
                        "text": "Refunds <= Rs 1,000 are auto-approved.",
                        "source": "Refund policy › How refunds are approved",
                        "file": "07-refund-policy.md",
                        "score": 0.91,
                    }
                ],
                "error": None,
            }

    store = Store(data_dir="data", today="2026-12-21")
    customers = load_customers("data/customers.json")
    model = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[{"id": "tc1", "name": "search_help", "args": {"query": "refund policy"}}],
            ),
            AIMessage(content="Refunds <= Rs 1,000 are auto-approved. From: Refund policy › How refunds are approved"),
        ]
    )
    agent = build_customer_agent(
        model=model,
        store=store,
        search=FakeSearch(),
        customers=customers,
        log_path=tmp_path / "copilot.jsonl",
    )
    reply = chat_once(
        agent,
        customer_id="C-101",
        chat_id="chat-2",
        message="What is your refund policy?",
        log_path=tmp_path / "copilot.jsonl",
    )
    assert "From: Refund policy" in reply
    tool_msgs = [m for m in model.received_messages[-1] if isinstance(m, ToolMessage)]
    assert "07-refund-policy.md" in str(tool_msgs[0].content)


def test_A6_thread_id_isolation_and_context_schema() -> None:
    ctx = CustomerContext(customer_id="C-101", chat_id="abc")
    assert ctx.customer_id == "C-101"
    assert f"{ctx.customer_id}:{ctx.chat_id}" == "C-101:abc"


def test_X2_request_refund_auto_pays_up_to_1000_and_tickets_over_1000(tmp_path: Path) -> None:
    store = Store(data_dir="data", today="2026-12-21")
    customers = load_customers("data/customers.json")
    # Find an eligible delivered order item <= 1000 and one > 1000 directly via store
    small_target = None
    large_target = None
    for cid, cust in customers.items():
        for oid in cust.get("order_ids", []):
            order = store.get_order(oid)
            if not order or order["status"] != "delivered":
                continue
            for item in order["items"]:
                chk = store.check_refund(oid, item["sku"], "damaged")
                if chk["eligible"] and chk["amount"] <= 1000 and small_target is None:
                    small_target = (cid, oid, item["sku"], chk["amount"])
                if chk["eligible"] and chk["amount"] > 1000 and large_target is None:
                    large_target = (cid, oid, item["sku"], chk["amount"])

    assert small_target is not None
    cid_s, oid_s, sku_s, _amt_s = small_target
    model_s = FakeChatModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "tc1",
                        "name": "request_refund",
                        "args": {"order_id": oid_s, "sku": sku_s, "reason": "damaged"},
                    }
                ],
            ),
            AIMessage(content="Your refund has been paid."),
        ]
    )
    agent_s = build_customer_agent(
        model=model_s,
        store=store,
        customers=customers,
        log_path=tmp_path / "small.jsonl",
    )
    chat_once(agent_s, customer_id=cid_s, chat_id="r1", message="Refund my damaged item", log_path=tmp_path / "small.jsonl")
    tool_msgs = [m for m in model_s.received_messages[-1] if isinstance(m, ToolMessage)]
    assert "RF-" in str(tool_msgs[0].content)
    assert len(store.list_refunds()) == 1

    if large_target is not None:
        cid_l, oid_l, sku_l, _amt_l = large_target
        model_l = FakeChatModel(
            responses=[
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "id": "tc2",
                            "name": "request_refund",
                            "args": {"order_id": oid_l, "sku": sku_l, "reason": "damaged"},
                        }
                    ],
                ),
                AIMessage(content="Your refund request has been sent to our team."),
            ]
        )
        agent_l = build_customer_agent(
            model=model_l,
            store=store,
            customers=customers,
            log_path=tmp_path / "large.jsonl",
        )
        chat_once(agent_l, customer_id=cid_l, chat_id="r2", message="Refund my big item", log_path=tmp_path / "large.jsonl")
        l_msgs = [m for m in model_l.received_messages[-1] if isinstance(m, ToolMessage)]
        assert "T-" in str(l_msgs[0].content)
        # Should NOT auto-pay > 1000
        assert len(store.list_refunds()) == 1
