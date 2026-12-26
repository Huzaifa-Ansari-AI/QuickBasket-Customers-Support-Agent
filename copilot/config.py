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


def configure_tracing(*, default_project: str = "quickbasket-copilot") -> bool:
    """Normalize LangSmith tracing env vars safely without leaking or failing when unconfigured."""
    tracing_raw = os.getenv("LANGSMITH_TRACING", "").strip().lower()
    api_key = os.getenv("LANGSMITH_API_KEY", "").strip()
    if tracing_raw == "true" and api_key:
        if not os.getenv("LANGSMITH_PROJECT", "").strip():
            os.environ["LANGSMITH_PROJECT"] = default_project
        return True
    if tracing_raw == "true" and not api_key:
        os.environ["LANGSMITH_TRACING"] = "false"
    return False


def tracing_metadata(
    customer_id: str,
    chat_id: str,
    *,
    event: str | None = None,
) -> dict[str, str]:
    """Return PII-masked, secret-free LangSmith run metadata for Phase 2 traces (P2-B06)."""
    from copilot.safety import mask_pii

    safe_cid = mask_pii((customer_id or "").strip())
    safe_chat = mask_pii((chat_id or "").strip())
    meta: dict[str, str] = {
        "phase": "phase-2",
        "customer_id": safe_cid,
        "thread_id": f"{safe_cid}:{safe_chat}",
    }
    if event:
        meta["event"] = mask_pii(event.strip())
    return meta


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


def _normalize_pg_url(url: str) -> str:
    """Normalize postgres:// or postgresql:// URLs to SQLAlchemy psycopg3 dialect."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def get_embedding_dim() -> int:
    """Return configured embedding dimension (default 768 for gemini-embedding-001)."""
    load_dotenv()
    raw = os.getenv("EMBEDDING_DIM", "768").strip() or "768"
    try:
        dim = int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid EMBEDDING_DIM '{raw}'. Must be a positive integer.") from exc
    if dim <= 0:
        raise ValueError("EMBEDDING_DIM must be greater than 0.")
    return dim


def get_embeddings() -> object:
    """Create Gemini embeddings configured to EMBEDDING_DIM (never sets task_type)."""
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Missing GOOGLE_API_KEY. Set it in your .env file or environment variables."
        )
    model_name = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001").strip() or "gemini-embedding-001"
    dim = get_embedding_dim()
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(
        model=model_name,
        google_api_key=api_key,
        output_dimensionality=dim,
    )


def get_pinecone_index_name() -> str:
    """Return configured Pinecone index name."""
    load_dotenv()
    return os.getenv("PINECONE_INDEX_NAME", "quickbasket-help").strip() or "quickbasket-help"


def get_pinecone_namespace() -> str:
    """Return environment-specific Pinecone namespace."""
    load_dotenv()
    return os.getenv("PINECONE_NAMESPACE", "help-dev").strip() or "help-dev"


def get_vector_client() -> object:
    """Create Pinecone client from PINECONE_API_KEY (never exposes the key)."""
    load_dotenv()
    api_key = os.getenv("PINECONE_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "Missing PINECONE_API_KEY. Set it in your .env file or Vercel environment variables."
        )
    from pinecone import Pinecone

    return Pinecone(api_key=api_key)


def get_pinecone_index(client: object | None = None, index_name: str | None = None) -> object:
    """Return the configured Pinecone index handle."""
    pc = client if client is not None else get_vector_client()
    name = index_name or get_pinecone_index_name()
    return pc.Index(name)  # type: ignore[attr-defined]


def get_database_url() -> str:
    """Return pooled runtime PostgreSQL URL (DATABASE_URL)."""
    load_dotenv()
    raw = os.getenv("DATABASE_URL", "").strip()
    if not raw:
        raise ValueError(
            "Missing DATABASE_URL. Set the Neon pooled connection string in .env or Vercel env."
        )
    return _normalize_pg_url(raw)


def get_direct_database_url() -> str:
    """Return direct/unpooled PostgreSQL URL (DATABASE_URL_DIRECT or Vercel DATABASE_URL_UNPOOLED)."""
    load_dotenv()
    raw = os.getenv("DATABASE_URL_DIRECT", "").strip() or os.getenv("DATABASE_URL_UNPOOLED", "").strip()
    if not raw:
        raise ValueError(
            "Missing DATABASE_URL_DIRECT (or DATABASE_URL_UNPOOLED). Set the Neon direct connection string."
        )
    return _normalize_pg_url(raw)


def _check_rag() -> int:
    """Verify Gemini embedding dimension and Pinecone connectivity."""
    try:
        embeddings = get_embeddings()
        vec = embeddings.embed_query("QuickBasket RAG connectivity check")  # type: ignore[attr-defined]
        expected_dim = get_embedding_dim()
        print(f"Embedding length: {len(vec)} (expected {expected_dim})")
        if len(vec) != expected_dim:
            print("Embedding dimension mismatch!", file=sys.stderr)
            return 1
        pc = get_vector_client()
        idx_name = get_pinecone_index_name()
        if not pc.has_index(idx_name):  # type: ignore[attr-defined]
            print(f"Pinecone connected, but index '{idx_name}' does not exist yet.", file=sys.stderr)
            return 1
        print("Pinecone OK")
        return 0
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"RAG check failed: {type(exc).__name__}", file=sys.stderr)
        return 1


def main() -> int:
    """Run a smoke-test call against Gemini, or 'rag' for embeddings + Pinecone."""
    if len(sys.argv) > 1 and sys.argv[1] == "rag":
        return _check_rag()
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
