"""FastAPI backend entrypoint for QuickBasket Support Copilot (Bonus 3)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from langchain_core.language_models.chat_models import BaseChatModel

from api.runtime import CopilotRuntime
from api.schemas import ApproveRequest, ChatRequest, ChatResponse, TriageRequest
from copilot.logs import log_event
from copilot.store import Store
from copilot.triage import TicketTriage, triage_message

_SAFE_INTERNAL_ERROR = "An internal error occurred while processing the request."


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
            allow_headers=["Content-Type"],
        )

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.post("/chat", response_model=ChatResponse)
    def post_chat(payload: ChatRequest) -> dict[str, Any]:
        try:
            return runtime.chat(thread_id=payload.thread_id, message=payload.message)
        except ValueError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            log_event(
                runtime.log_path,
                "api_error",
                level="ERROR",
                thread_id=payload.thread_id,
                endpoint="/chat",
                error_type=type(exc).__name__,
            )
            raise HTTPException(status_code=500, detail=_SAFE_INTERNAL_ERROR) from exc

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
        except ValueError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            log_event(
                runtime.log_path,
                "api_error",
                level="ERROR",
                thread_id=payload.thread_id,
                endpoint="/approve",
                error_type=type(exc).__name__,
            )
            raise HTTPException(status_code=500, detail=_SAFE_INTERNAL_ERROR) from exc

    @application.post("/triage", response_model=TicketTriage)
    def post_triage(payload: TriageRequest) -> TicketTriage:
        try:
            chat_model = runtime.get_or_create_model()
            return triage_message(payload.message, chat_model)
        except ValueError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            log_event(
                runtime.log_path,
                "api_error",
                level="ERROR",
                endpoint="/triage",
                error_type=type(exc).__name__,
            )
            raise HTTPException(status_code=500, detail=_SAFE_INTERNAL_ERROR) from exc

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

    public_dir = Path(__file__).resolve().parent.parent / "public"
    if public_dir.exists():
        application.mount("/", StaticFiles(directory=str(public_dir), html=True), name="public")

    return application


app = create_app()
