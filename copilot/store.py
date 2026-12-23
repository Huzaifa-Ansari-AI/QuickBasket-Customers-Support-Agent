"""Deterministic store operations, refund rules, and ticket management (R1-R18)."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from copilot.config import store_today
from copilot.safety import mask_pii

_ORDER_ID_RE = re.compile(r"#?\s*qb[\s-]?(\d{4})", re.IGNORECASE)

VALID_CATEGORIES = frozenset(
    {"order_status", "refund", "delivery_problem", "product_question", "complaint", "other"}
)
VALID_PRIORITIES = frozenset({"low", "normal", "high", "urgent"})

_ALLOWED_CATEGORIES_BY_REASON: dict[str, frozenset[str]] = {
    "damaged": frozenset({"fresh", "grocery", "household", "electronics"}),
    "wrong_item": frozenset({"fresh", "grocery", "household", "electronics"}),
    "missing": frozenset({"fresh", "grocery", "household", "electronics"}),
    "expired": frozenset({"fresh", "grocery"}),
    "not_working": frozenset({"electronics"}),
    "changed_mind": frozenset({"grocery", "household"}),
}


def normalize_order_id(text: str) -> str | None:
    """Normalize accepted QuickBasket order IDs to 'QB-XXXX', or return None."""
    if not isinstance(text, str):
        return None
    match = _ORDER_ID_RE.fullmatch(text.strip())
    if not match:
        return None
    return f"QB-{match.group(1)}"


def _mask_phone_digits(phone: str) -> str:
    """Mask phone number showing only first 4 and last 2 digits (R3)."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 6:
        return "[PHONE]"
    return f"{digits[:4]}-*****{digits[-2:]}"


def _normalize_reason(reason: str) -> str:
    """Normalize refund reason text (R9)."""
    cleaned = re.sub(r"[\s-]+", "_", reason.strip().lower())
    return re.sub(r"_+", "_", cleaned)


class Store:
    """Isolated QuickBasket store holding orders, products, tickets, and refunds."""

    def __init__(
        self,
        data_dir: str | Path = "data",
        today: str | None = None,
        repository: Any | None = None,
    ) -> None:
        base_dir = Path(data_dir)
        orders_raw: list[dict[str, Any]] = json.loads(
            (base_dir / "orders.json").read_text(encoding="utf-8")
        )
        products_raw: list[dict[str, Any]] = json.loads(
            (base_dir / "products.json").read_text(encoding="utf-8")
        )

        self._orders_by_id: dict[str, dict[str, Any]] = {
            order["order_id"]: order for order in orders_raw
        }
        self._products: list[dict[str, Any]] = products_raw
        self._products_by_sku: dict[str, dict[str, Any]] = {
            prod["sku"].upper(): prod for prod in products_raw
        }

        today_str = today if today is not None else store_today()
        self.today: date = date.fromisoformat(today_str)
        self._refund_repository = repository

        self._tickets: list[dict[str, Any]] = []
        self._refunds: list[dict[str, Any]] = []
        self._refunded_keys: set[tuple[str, str]] = set()

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        """Return masked and item-enriched order details, or None if not found."""
        norm_id = normalize_order_id(order_id)
        if norm_id is None:
            return None
        raw = self._orders_by_id.get(norm_id)
        if raw is None:
            return None

        enriched_items: list[dict[str, Any]] = []
        for item in raw["items"]:
            sku_upper = item["sku"].upper()
            product = self._products_by_sku.get(sku_upper, {})
            qty = int(item["qty"])
            price = int(item["price"])
            enriched_items.append(
                {
                    "sku": item["sku"],
                    "name": product.get("name", item["sku"]),
                    "category": product.get("category", "unknown"),
                    "qty": qty,
                    "price": price,
                    "line_total": qty * price,
                }
            )

        return {
            "order_id": raw["order_id"],
            "customer_name": raw["customer_name"],
            "phone": _mask_phone_digits(raw["phone"]),
            "area": raw["area"],
            "note": mask_pii(raw.get("note", "")),
            "status": raw["status"],
            "placed_on": raw["placed_on"],
            "delivered_on": raw["delivered_on"],
            "items": enriched_items,
            "delivery_fee": int(raw["delivery_fee"]),
            "total": int(raw["total"]),
        }

    def find_products(self, query: str) -> list[dict[str, Any]]:
        """Search products by partial name or SKU (case-insensitive, max 5 results)."""
        if not isinstance(query, str):
            return []
        needle = query.strip().lower()
        if not needle:
            return []

        matches: list[dict[str, Any]] = []
        for prod in self._products:
            if needle in prod["name"].lower() or needle in prod["sku"].lower():
                matches.append(
                    {
                        "sku": prod["sku"],
                        "name": prod["name"],
                        "category": prod["category"],
                        "price": int(prod["price"]),
                        "in_stock": bool(prod["in_stock"]),
                    }
                )
                if len(matches) == 5:
                    break
        return matches

    def check_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Validate refund eligibility and compute amount (R7-R13)."""
        order = self.get_order(order_id)
        if order is None:
            return {"eligible": False, "amount": 0, "message": "Order not found."}

        if order["status"] != "delivered" or not order["delivered_on"]:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Order {order['order_id']} is '{order['status']}' and not delivered.",
            }

        sku_clean = sku.strip().upper() if isinstance(sku, str) else ""
        matched_item = next(
            (item for item in order["items"] if item["sku"].upper() == sku_clean),
            None,
        )
        if matched_item is None:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Item {sku} is not in order {order['order_id']}.",
            }

        norm_reason = _normalize_reason(reason) if isinstance(reason, str) else ""
        allowed_categories = _ALLOWED_CATEGORIES_BY_REASON.get(norm_reason)
        if allowed_categories is None:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Refund reason '{reason}' is not valid.",
            }

        category = matched_item["category"]
        if category not in allowed_categories:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Reason '{norm_reason}' is not allowed for category '{category}'.",
            }

        delivered_date = date.fromisoformat(order["delivered_on"])
        days_since_delivery = (self.today - delivered_date).days
        max_days = 1 if category == "fresh" else 7
        if days_since_delivery < 0 or days_since_delivery > max_days:
            return {
                "eligible": False,
                "amount": 0,
                "message": (
                    f"Refund window expired: {days_since_delivery} day(s) since delivery "
                    f"(limit is {max_days} day(s) for {category})."
                ),
            }

        refund_key = (order["order_id"], matched_item["sku"].upper())
        if refund_key in self._refunded_keys:
            return {
                "eligible": False,
                "amount": 0,
                "message": f"Item {matched_item['sku']} in {order['order_id']} has already been refunded.",
            }

        amount = int(matched_item["line_total"])
        return {
            "eligible": True,
            "amount": amount,
            "message": f"Eligible for refund of Rs {amount} ({days_since_delivery} day(s) since delivery).",
        }

    def issue_refund(self, order_id: str, sku: str, reason: str) -> dict[str, Any]:
        """Re-validate all refund rules and issue a refund ID if eligible (R14)."""
        check = self.check_refund(order_id, sku, reason)
        if not check["eligible"]:
            return {"ok": False, "error": check["message"]}

        order = self.get_order(order_id)
        assert order is not None
        sku_clean = sku.strip().upper()
        matched_item = next(
            item for item in order["items"] if item["sku"].upper() == sku_clean
        )
        norm_reason = _normalize_reason(reason)

        if self._refund_repository is not None:
            persisted = self._refund_repository.record_refund(
                order_id=order["order_id"],
                sku=matched_item["sku"],
                reason=norm_reason,
                amount=check["amount"],
            )
            if not persisted.get("ok"):
                return persisted
            refund_id = persisted["refund_id"]
        else:
            refund_id = f"RF-{len(self._refunds) + 1:04d}"

        self._refunded_keys.add((order["order_id"], matched_item["sku"].upper()))
        self._refunds.append(
            {
                "refund_id": refund_id,
                "order_id": order["order_id"],
                "sku": matched_item["sku"],
                "reason": norm_reason,
                "amount": check["amount"],
            }
        )
        return {"ok": True, "refund_id": refund_id, "amount": check["amount"]}

    def create_ticket(
        self,
        summary: str,
        category: str,
        priority: str,
        order_id: str | None = None,
    ) -> dict[str, Any]:
        """Validate and create a support ticket (R15-R17)."""
        clean_summary = summary.strip() if isinstance(summary, str) else ""
        if not (1 <= len(clean_summary) <= 200):
            return {"ok": False, "error": "Ticket summary must be between 1 and 200 characters."}

        if category not in VALID_CATEGORIES:
            return {"ok": False, "error": f"Invalid ticket category '{category}'."}

        if priority not in VALID_PRIORITIES:
            return {"ok": False, "error": f"Invalid ticket priority '{priority}'."}

        norm_order_id: str | None = None
        if order_id is not None:
            norm_order_id = normalize_order_id(order_id)
            if norm_order_id is None or norm_order_id not in self._orders_by_id:
                return {"ok": False, "error": f"Order '{order_id}' does not exist."}

        ticket_id = f"T-{len(self._tickets) + 1:04d}"
        self._tickets.append(
            {
                "ticket_id": ticket_id,
                "summary": clean_summary,
                "category": category,
                "priority": priority,
                "order_id": norm_order_id,
            }
        )
        return {"ok": True, "ticket_id": ticket_id}

    def list_tickets(self) -> list[dict[str, Any]]:
        """Return a copy of all tickets created in this Store instance."""
        return [dict(t) for t in self._tickets]

    def list_refunds(self) -> list[dict[str, Any]]:
        """Return a copy of all refunds issued in this Store instance."""
        return [dict(r) for r in self._refunds]
