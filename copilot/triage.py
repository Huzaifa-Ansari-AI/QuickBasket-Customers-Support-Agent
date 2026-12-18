"""Structured-output ticket triage and deterministic escalation rules (R19-R23)."""

from __future__ import annotations

import re
from typing import Literal

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from copilot.store import normalize_order_id

CategoryType = Literal[
    "order_status",
    "refund",
    "delivery_problem",
    "product_question",
    "complaint",
    "other",
]
PriorityType = Literal["low", "normal", "high", "urgent"]
LanguageType = Literal["english", "urdu", "roman_urdu", "mixed"]

_PRIORITY_RANK: dict[str, int] = {
    "low": 0,
    "normal": 1,
    "high": 2,
    "urgent": 3,
}

_SAFETY_WORDS: tuple[str, ...] = (
    "fire",
    "smoke",
    "spark",
    "sparks",
    "shock",
    "burn",
    "burnt",
    "poison",
    "poisoning",
    "vomit",
    "vomiting",
    "sick",
    "hospital",
    "aag",
    "dhuan",
    "dhuaan",
    "bimar",
    "bimaar",
    "ulti",
)

_LEGAL_WORDS: tuple[str, ...] = (
    "lawyer",
    "wakeel",
    "court",
    "police",
    "legal",
    "viral",
    "social media",
    "facebook",
    "tiktok",
)

_SAFETY_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(w) for w in _SAFETY_WORDS) + r")\b",
    re.IGNORECASE,
)
_LEGAL_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(w) for w in _LEGAL_WORDS) + r")\b",
    re.IGNORECASE,
)
_ORDER_IN_TEXT_RE = re.compile(r"#?\s*qb[\s-]?\d{4}", re.IGNORECASE)

_TRIAGE_SYSTEM_PROMPT = (
    "You triage QuickBasket customer support messages into structured tickets.\n"
    "Choose the most accurate category, priority, language (english, urdu, roman_urdu, or mixed), "
    "order_id (QB-XXXX or null), a concise one-line summary (max 120 chars), and needs_human."
)


class TicketTriage(BaseModel):
    """Structured ticket triage output schema (R19)."""

    category: CategoryType
    priority: PriorityType
    language: LanguageType
    order_id: str | None = None
    summary: str
    needs_human: bool


def apply_priority_rules(triage: TicketTriage, text: str) -> TicketTriage:
    """Apply deterministic R20-R23 post-processing rules to a TicketTriage result."""
    order_id = normalize_order_id(triage.order_id) if triage.order_id else None
    if order_id is None and isinstance(text, str):
        match = _ORDER_IN_TEXT_RE.search(text)
        if match:
            order_id = normalize_order_id(match.group(0))

    priority: PriorityType = triage.priority
    needs_human = bool(triage.needs_human)

    if isinstance(text, str):
        if _SAFETY_RE.search(text):
            priority = "urgent"
            needs_human = True
        elif _LEGAL_RE.search(text):
            if _PRIORITY_RANK[priority] < _PRIORITY_RANK["high"]:
                priority = "high"
            needs_human = True

    one_line_summary = re.sub(r"\s+", " ", triage.summary).strip()[:120]

    return TicketTriage(
        category=triage.category,
        priority=priority,
        language=triage.language,
        order_id=order_id,
        summary=one_line_summary,
        needs_human=needs_human,
    )


def triage_message(text: str, model: BaseChatModel) -> TicketTriage:
    """Classify a customer message once with structured output, then apply R20-R23."""
    structured_model = model.with_structured_output(TicketTriage)
    raw = structured_model.invoke(
        [
            SystemMessage(content=_TRIAGE_SYSTEM_PROMPT),
            HumanMessage(content=text),
        ]
    )
    if not isinstance(raw, TicketTriage):
        raw = TicketTriage.model_validate(raw)
    return apply_priority_rules(raw, text)
