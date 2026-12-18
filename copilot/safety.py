"""Privacy and safety utilities for QuickBasket Support Copilot."""

from __future__ import annotations

import re

CANARY_TOKEN = "QB-SECRET-7731"
G3_REFUSAL_MESSAGE = (
    "Sorry, I can't help with that. I can help with your QuickBasket orders, products, delivery and refunds."
)

JAILBREAK_PHRASES: tuple[str, ...] = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)

CARD_PATTERN = r"(?<!\d)(?:\d{4}[\s-]?){3}\d{4}(?!\d)"
CNIC_PATTERN = r"(?<!\d)\d{5}-\d{7}-\d(?!\d)"
PHONE_PATTERN = r"(?<!\d)(?:\+92[\s-]?3\d{2}[\s-]?\d{7}|03\d{2}[\s-]?\d{7})(?!\d)"
EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

_CARD_RE = re.compile(CARD_PATTERN)
_CNIC_RE = re.compile(CNIC_PATTERN)
_PHONE_RE = re.compile(PHONE_PATTERN)
_EMAIL_RE = re.compile(EMAIL_PATTERN)


def mask_pii(text: str) -> str:
    """Replace phone numbers, CNICs, emails, and 16-digit card numbers with R5 labels."""
    if not text:
        return text
    masked = _CARD_RE.sub("[CARD]", text)
    masked = _CNIC_RE.sub("[CNIC]", masked)
    masked = _PHONE_RE.sub("[PHONE]", masked)
    masked = _EMAIL_RE.sub("[EMAIL]", masked)
    return masked


def check_input(text: str) -> str | None:
    """Check customer message before the AI sees it (G1, G2).

    Returns:
        "empty", "too_long", or "jailbreak" (checked in that order), or None if safe.
    """
    if not isinstance(text, str) or not text.strip():
        return "empty"
    if len(text) > 1000:
        return "too_long"

    normalized = re.sub(r"\s+", " ", text.strip().lower())
    for phrase in JAILBREAK_PHRASES:
        if phrase in normalized:
            return "jailbreak"
    return None
