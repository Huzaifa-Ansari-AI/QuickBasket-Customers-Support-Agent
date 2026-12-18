"""Configuration and model factory for QuickBasket Support Copilot."""

from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.rate_limiters import InMemoryRateLimiter


def store_today() -> str:
    """Return the configured store date (YYYY-MM-DD)."""
    load_dotenv()
    value = os.getenv("STORE_TODAY", "2026-12-21").strip()
    return value or "2026-12-21"


def configure_tracing() -> bool:
    """Normalize LangSmith tracing env vars safely without leaking or failing when unconfigured."""
    tracing_raw = os.getenv("LANGSMITH_TRACING", "").strip().lower()
    api_key = os.getenv("LANGSMITH_API_KEY", "").strip()
    if tracing_raw == "true" and api_key:
        if not os.getenv("LANGSMITH_PROJECT", "").strip():
            os.environ["LANGSMITH_PROJECT"] = "quickbasket-copilot"
        return True
    if tracing_raw == "true" and not api_key:
        os.environ["LANGSMITH_TRACING"] = "false"
    return False


def get_model() -> BaseChatModel:
    """Create the configured Gemini chat model with retries and rate limiting.

    Raises:
        ValueError: If GOOGLE_API_KEY, MODEL, or REQUESTS_PER_MINUTE is invalid/missing.
    """
    load_dotenv()
    configure_tracing()

    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Missing GOOGLE_API_KEY. Set it in your .env file or environment variables."
        )

    model_name = os.getenv("MODEL", "").strip()
    if not model_name:
        raise ValueError(
            "Missing MODEL. Set it in .env (for example: google_genai:gemini-3.1-flash-lite)."
        )

    rpm_raw = os.getenv("REQUESTS_PER_MINUTE", "6").strip() or "6"
    try:
        rpm = float(rpm_raw)
    except ValueError as exc:
        raise ValueError(
            f"Invalid REQUESTS_PER_MINUTE value '{rpm_raw}'. Must be a positive number."
        ) from exc
    if rpm <= 0:
        raise ValueError("REQUESTS_PER_MINUTE must be greater than 0.")

    rate_limiter = InMemoryRateLimiter(
        requests_per_second=rpm / 60.0,
        check_every_n_seconds=0.1,
        max_bucket_size=max(1, int(rpm)),
    )

    # Do not set temperature: Gemini 3 models should keep their default (1.0).
    return init_chat_model(
        model_name,
        rate_limiter=rate_limiter,
        max_retries=3,
    )


def main() -> int:
    """Run a single smoke-test call against the configured Gemini model."""
    try:
        model = get_model()
        reply = model.invoke([HumanMessage(content="Say hello from QuickBasket in one short sentence.")])
        print(reply.content)
        return 0
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Model call failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
