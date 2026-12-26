"""FastAPI backend entrypoint for QuickBasket Support Copilot (Bonus 3)."""

from __future__ import annotations

import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from langchain_core.language_models.chat_models import BaseChatModel

from api.runtime import CopilotRuntime
from api.schemas import ApproveRequest, ChatRequest, ChatResponse, TriageRequest
from copilot.api import create_customer_router
from copilot.config import (
    get_embeddings,
    get_pinecone_index,
    get_pinecone_namespace,
    store_today,
)
from copilot.customer_agent import load_customers
from copilot.db.repositories import (
    PostgresRateLimitRepository,
    PostgresRefundRepository,
    PostgresSessionRepository,
    PostgresTicketRepository,
)
from copilot.db.session import get_runtime_session_factory
from copilot.knowledge import HelpSearch
from copilot.logs import log_event
from copilot.safety import mask_pii
from copilot.store import Store
from copilot.tickets import TicketDesk
from copilot.triage import TicketTriage, triage_message

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_DATA_DIR = _REPO_ROOT / "data"


class LazyHelpSearch:
    """Defer Pinecone and embedding client construction until the first search call."""

    def __init__(self, factory: Any) -> None:
        self._factory = factory
        self._instance: Any | None = None

    def _get(self) -> Any:
        if self._instance is None:
            self._instance = self._factory()
        return self._instance

    def search(self, query: str) -> dict[str, Any]:
        return self._get().search(query)


def _build_postgres_checkpointer(database_url: str) -> Any | None:
    """Build a lazy PostgresSaver backed by a small pooled psycopg3 connection pool."""
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        raw_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        pool = ConnectionPool(
            conninfo=raw_url,
            min_size=0,
            max_size=2,
            open=True,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
        return PostgresSaver(pool)
    except Exception as exc:
        print(
            json.dumps(
                {
                    "event": "checkpointer_init_warning",
                    "level": "WARN",
                    "error_type": type(exc).__name__,
                }
            ),
            file=sys.stderr,
            flush=True,
        )
        return None


def build_phase2_dependencies(
    *,
    store: Store,
    log_path: str | Path,
    data_dir: Path = _DEFAULT_DATA_DIR,
    use_live_services: bool = True,
) -> dict[str, Any]:
    """Assemble Phase 2 customer router dependencies without cold-start migrations or wipes."""
    customers_file = data_dir / "customers.json"
    customers = load_customers(customers_file) if customers_file.exists() else None

    deps: dict[str, Any] = {
        "store": store,
        "desk": None,
        "search": None,
        "customers": customers,
        "session_repo": None,
        "staff_session_repo": None,
        "rate_limit_repo": None,
        "checkpointer": None,
    }
    if not use_live_services:
        return deps

    db_url = os.getenv("DATABASE_URL", "").strip()
    if db_url:
        try:
            session_factory = get_runtime_session_factory()
            deps["session_repo"] = PostgresSessionRepository(session_factory)
            deps["staff_session_repo"] = PostgresSessionRepository(session_factory)
            deps["rate_limit_repo"] = PostgresRateLimitRepository(session_factory)
            deps["desk"] = TicketDesk(
                repository=PostgresTicketRepository(session_factory),
                log_path=log_path,
            )
            deps["store"] = Store(
                data_dir=data_dir,
                today=store_today(),
                repository=PostgresRefundRepository(session_factory),
            )
            deps["checkpointer"] = _build_postgres_checkpointer(db_url)
        except Exception as exc:
            print(
                json.dumps(
                    {
                        "event": "phase2_db_init_warning",
                        "level": "WARN",
                        "error_type": type(exc).__name__,
                    }
                ),
                file=sys.stderr,
                flush=True,
            )

    if os.getenv("PINECONE_API_KEY", "").strip() and os.getenv("GOOGLE_API_KEY", "").strip():
        min_score_raw = os.getenv("MIN_SCORE", "0.6").strip() or "0.6"
        try:
            min_score = float(min_score_raw)
        except ValueError:
            min_score = 0.6

        def _make_search() -> HelpSearch:
            return HelpSearch(
                index=get_pinecone_index(),
                embeddings=get_embeddings(),
                namespace=get_pinecone_namespace(),
                min_score=min_score,
            )

        deps["search"] = LazyHelpSearch(_make_search)

    return deps

_SAFE_INTERNAL_ERROR = "An internal error occurred while processing the request."
_PROVIDER_STATUS_RE = re.compile(r"\b(400|401|402|403|404|408|429|500|502|503|504)\b")
_PROVIDER_STATUS_MAP: dict[int, tuple[int, str]] = {
    401: (503, "AI provider authentication error (HTTP 401): verify GOOGLE_API_KEY."),
    402: (
        503,
        "AI provider billing error (HTTP 402 Payment Required): Gemini API credits or free-tier access must be active for the configured project.",
    ),
    403: (503, "AI provider permission error (HTTP 403): verify GOOGLE_API_KEY project access."),
    404: (503, "Configured AI model was not found (HTTP 404): verify the MODEL setting."),
    408: (504, "AI provider request timed out (HTTP 408). Please try again."),
    429: (429, "AI provider rate limit or quota exceeded (HTTP 429). Please wait and try again."),
    504: (504, "AI provider request timed out (HTTP 504). Please try again."),
}


def _iter_exception_chain(exc: BaseException) -> list[BaseException]:
    """Walk __cause__/__context__ chain up to 6 hops without cycles."""
    chain: list[BaseException] = []
    seen: set[int] = set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen and len(chain) < 6:
        seen.add(id(cur))
        chain.append(cur)
        cur = cur.__cause__ or cur.__context__
    return chain


def _extract_provider_status(chain: list[BaseException]) -> int | None:
    """Extract an upstream HTTP status code from provider/LangChain exceptions."""
    for item in chain:
        for attr in ("status_code", "code"):
            val = getattr(item, attr, None)
            if isinstance(val, int) and 400 <= val <= 599:
                return val
    for item in chain:
        name = type(item).__name__
        if any(tok in name for tok in ("ClientError", "ServerError", "Google", "APIError")):
            match = _PROVIDER_STATUS_RE.search(str(item))
            if match:
                return int(match.group(1))
    return None


def _handle_api_exception(
    runtime: CopilotRuntime,
    endpoint: str,
    exc: Exception,
    thread_id: str | None = None,
) -> HTTPException:
    """Log sanitized diagnostic metadata to JSONL + stderr and return a safe HTTPException."""
    chain = _iter_exception_chain(exc)
    error_chain = [type(item).__name__ for item in chain]
    provider_status = _extract_provider_status(chain)

    if isinstance(exc, ValueError):
        http_status, detail = 503, str(exc)
    elif provider_status in _PROVIDER_STATUS_MAP:
        http_status, detail = _PROVIDER_STATUS_MAP[provider_status]
    elif provider_status is not None and 500 <= provider_status <= 599:
        http_status, detail = 503, f"AI provider is temporarily unavailable (HTTP {provider_status}). Please try again."
    else:
        http_status, detail = 500, _SAFE_INTERNAL_ERROR

    log_fields: dict[str, Any] = {
        "endpoint": endpoint,
        "http_status": http_status,
        "provider_status": provider_status,
        "error_type": type(exc).__name__,
        "error_chain": error_chain,
        "model": os.getenv("MODEL", "").strip() or None,
    }
    if thread_id is not None:
        log_fields["thread_id"] = mask_pii(thread_id)

    try:
        log_event(runtime.log_path, "api_error", level="ERROR", **log_fields)
    except OSError:
        pass

    stderr_payload = {"event": "api_error", "level": "ERROR", **log_fields}
    print(json.dumps(stderr_payload, ensure_ascii=False), file=sys.stderr, flush=True)
    return HTTPException(status_code=http_status, detail=detail)


def _get_allowed_origins() -> list[str]:
    """Build explicit CORS origins from CORS_ORIGINS and Vercel host env vars."""
    origins: list[str] = []
    raw = os.getenv("CORS_ORIGINS", "")
    for item in raw.split(","):
        cleaned = item.strip().rstrip("/")
        if cleaned:
            origins.append(cleaned)
    for host_var in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
        host = os.getenv(host_var, "").strip().rstrip("/")
        if host:
            origin = host if host.startswith("http") else f"https://{host}"
            if origin not in origins:
                origins.append(origin)
    return origins


def create_app(
    model: BaseChatModel | None = None,
    store: Store | None = None,
    log_path: str | Path | None = None,
) -> FastAPI:
    """Create a FastAPI app with an isolated CopilotRuntime."""
    application = FastAPI(title="QuickBasket Support Copilot API", version="0.1.0")
    runtime = CopilotRuntime(model=model, store=store, log_path=log_path)

    allowed_origins = _get_allowed_origins()
    if allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Authorization"],
        )

    @application.middleware("http")
    async def attach_request_id(request: Request, call_next: Any) -> Any:
        raw_id = request.headers.get("x-request-id", "").strip()
        req_id = raw_id if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", raw_id) else f"req-{uuid.uuid4().hex[:12]}"
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.post("/chat", response_model=ChatResponse)
    def post_chat(payload: ChatRequest) -> dict[str, Any]:
        try:
            return runtime.chat(thread_id=payload.thread_id, message=payload.message)
        except Exception as exc:
            raise _handle_api_exception(runtime, "/chat", exc, thread_id=payload.thread_id) from exc

    @application.post("/approve", response_model=ChatResponse)
    def post_approve(payload: ApproveRequest) -> dict[str, Any]:
        try:
            return runtime.approve(
                thread_id=payload.thread_id,
                decision=payload.decision,
                reason=payload.reason,
            )
        except LookupError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except Exception as exc:
            raise _handle_api_exception(runtime, "/approve", exc, thread_id=payload.thread_id) from exc

    @application.post("/triage", response_model=TicketTriage)
    def post_triage(payload: TriageRequest) -> TicketTriage:
        try:
            chat_model = runtime.get_or_create_model()
            return triage_message(payload.message, chat_model)
        except Exception as exc:
            raise _handle_api_exception(runtime, "/triage", exc) from exc

    @application.get("/tickets")
    def get_tickets() -> dict[str, list[dict[str, Any]]]:
        return {"tickets": runtime.store.list_tickets()}

    @application.get("/refunds")
    def get_refunds() -> dict[str, list[dict[str, Any]]]:
        return {"refunds": runtime.store.list_refunds()}

    @application.get("/approvals/pending")
    def get_pending_approvals() -> dict[str, list[dict[str, Any]]]:
        return {"pending": list(runtime.pending_approvals.values())}

    @application.get("/logs/summary")
    def get_logs_summary() -> dict[str, int]:
        return runtime.summary()

    # Mount Phase 2 customer API under /api/* before the '/' static UI mount (ADR-07).
    phase2_deps = build_phase2_dependencies(
        store=runtime.store,
        log_path=runtime.log_path,
        data_dir=_DEFAULT_DATA_DIR,
        use_live_services=model is None,
    )
    application.include_router(
        create_customer_router(
            model=model,
            store=phase2_deps["store"],
            desk=phase2_deps["desk"],
            search=phase2_deps["search"],
            customers=phase2_deps["customers"],
            session_repo=phase2_deps["session_repo"],
            staff_session_repo=phase2_deps["staff_session_repo"],
            rate_limit_repo=phase2_deps["rate_limit_repo"],
            checkpointer=phase2_deps["checkpointer"],
            log_path=runtime.log_path,
        )
    )

    web_dir = Path(__file__).resolve().parent.parent / "web"
    if web_dir.exists():
        application.mount("/customer", StaticFiles(directory=str(web_dir), html=True), name="customer_web")

    public_dir = Path(__file__).resolve().parent.parent / "public"
    if public_dir.exists():
        application.mount("/", StaticFiles(directory=str(public_dir), html=True), name="public")

    return application


app = create_app()
