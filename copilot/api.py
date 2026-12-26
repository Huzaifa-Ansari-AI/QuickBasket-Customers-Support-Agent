"""Phase 2 Customer-Facing FastAPI router and app factory (/api/*, A1-A2, A8-A12).

Mounted cleanly into api/main.py so Vercel runs ONE unified FastAPI application
while preserving all Phase 1 staff routes unchanged (ADR-07).
"""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel, Field

from copilot.config import get_model
from copilot.customer_agent import (
    build_customer_agent,
    chat_once,
    check_login,
    load_customers,
    stream_chat_events,
)
from copilot.logs import log_event
from copilot.repositories import (
    InMemoryRateLimitRepository,
    InMemorySessionRepository,
    RateLimitRepository,
    SessionRepository,
)
from copilot.store import Store
from copilot.tickets import TicketDesk, detect_handover

_LOGIN_ERROR = "Wrong customer ID or digits."
_SAFE_CHAT_ERROR = "Sorry, something went wrong on our side. Please try again in a moment."


class LoginRequest(BaseModel):
    customer_id: str = Field(min_length=1, max_length=32)
    last4: str = Field(min_length=4, max_length=16)


class CustomerChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    chat_id: str | None = Field(default=None, max_length=64)


def _format_sse(event: str, payload: dict[str, Any]) -> str:
    """Serialize one Server-Sent Event frame with JSON data."""
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _create_handover_note(ticket_desk: Any, customer_id: str, message: str) -> str:
    """Detect handover intent, create a ticket if needed, and format the reply note."""
    handover_reason = detect_handover(message)
    if handover_reason is None:
        return ""
    ticket = ticket_desk.create(
        customer_id=customer_id,
        summary=message[:200],
        reason=handover_reason,
        category="complaint" if handover_reason in ("safety", "legal") else "other",
        priority="urgent" if handover_reason == "safety" else "high",
    )
    return (
        f"\n\n[Ticket {ticket['ticket_id']} ({ticket.get('status', 'open')}): "
        "Our team replies within 24 hours.]"
    )


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def create_customer_router(
    *,
    model: BaseChatModel | None = None,
    store: Store | None = None,
    desk: Any | None = None,
    search: Any | None = None,
    customers: dict[str, dict[str, Any]] | None = None,
    session_repo: SessionRepository | None = None,
    rate_limit_repo: RateLimitRepository | None = None,
    checkpointer: Any | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    max_messages: int | None = None,
) -> APIRouter:
    """Create the /api/* router for Phase 2 customer authentication, chat, and tickets."""
    router = APIRouter(prefix="/api", tags=["customer"])
    cust_map = customers if customers is not None else load_customers()
    sessions: SessionRepository = session_repo if session_repo is not None else InMemorySessionRepository()
    rate_limits: RateLimitRepository = (
        rate_limit_repo if rate_limit_repo is not None else InMemoryRateLimitRepository()
    )
    ticket_desk = desk if desk is not None else TicketDesk(log_path=log_path)
    active_store = store if store is not None else Store()
    lp = Path(log_path)
    msg_limit = max_messages if max_messages is not None else int(os.getenv("MAX_MESSAGES_PER_10_MIN", "20"))
    agent_holder: dict[str, Any] = {"agent": None}

    def _get_agent() -> Any:
        if agent_holder["agent"] is None:
            active_model = model if model is not None else get_model()
            agent_holder["agent"] = build_customer_agent(
                model=active_model,
                store=active_store,
                search=search,
                desk=ticket_desk,
                customers=cust_map,
                checkpointer=checkpointer,
                rate_limit_repo=rate_limits,
                log_path=lp,
            )
        return agent_holder["agent"]

    def _require_customer(authorization: str | None) -> tuple[str, str]:
        token = _extract_bearer(authorization)
        if not token:
            raise HTTPException(status_code=401, detail="Authentication required.")
        customer_id = sessions.get_customer_id(token)
        if not customer_id:
            raise HTTPException(status_code=401, detail="Invalid or expired session.")
        return customer_id, token

    @router.get("/health")
    def api_health() -> dict[str, str]:
        return {"status": "ok"}

    @router.post("/login")
    def api_login(payload: LoginRequest) -> dict[str, Any]:
        cid = payload.customer_id.strip().upper()
        if rate_limits.is_login_locked(cid):
            log_event(lp, "rate_limited", level="WARN", customer_id=cid, reason="login_locked")
            raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.")

        record = check_login(cid, payload.last4, cust_map)
        if record is None:
            rate_limits.record_login_failure(cid)
            log_event(lp, "login", level="WARN", customer_id=cid, ok=False)
            raise HTTPException(status_code=401, detail=_LOGIN_ERROR)

        rate_limits.clear_login_failures(cid)
        token = sessions.create(record["customer_id"])
        log_event(lp, "login", level="INFO", customer_id=record["customer_id"], ok=True)
        return {
            "token": token,
            "customer_id": record["customer_id"],
            "name": record.get("name", ""),
        }

    @router.post("/logout")
    def api_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        customer_id, token = _require_customer(authorization)
        sessions.revoke(token)
        log_event(lp, "logout", level="INFO", customer_id=customer_id)
        return {"ok": True}

    @router.post("/chat")
    def api_chat(
        payload: CustomerChatRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, str]:
        customer_id, _token = _require_customer(authorization)
        if not rate_limits.allow_message(customer_id, limit=msg_limit):
            log_event(lp, "rate_limited", level="WARN", customer_id=customer_id, reason="messages")
            raise HTTPException(
                status_code=429,
                detail="Too many messages sent recently. Please wait a few minutes and try again.",
            )

        chat_id = (payload.chat_id or "").strip() or uuid.uuid4().hex[:8]
        handover_note = _create_handover_note(ticket_desk, customer_id, payload.message)
        try:
            reply = chat_once(
                _get_agent(),
                customer_id=customer_id,
                chat_id=chat_id,
                message=payload.message,
                log_path=lp,
            )
            return {
                "reply": reply + handover_note,
                "chat_id": chat_id,
                "customer_id": customer_id,
            }
        except Exception as exc:
            log_event(
                lp,
                "customer_api_error",
                level="ERROR",
                customer_id=customer_id,
                error_type=type(exc).__name__,
            )
            raise HTTPException(status_code=500, detail=_SAFE_CHAT_ERROR) from exc

    @router.post("/chat/stream")
    def api_chat_stream(
        payload: CustomerChatRequest,
        authorization: str | None = Header(default=None),
    ) -> StreamingResponse:
        customer_id, _token = _require_customer(authorization)
        if not rate_limits.allow_message(customer_id, limit=msg_limit):
            log_event(lp, "rate_limited", level="WARN", customer_id=customer_id, reason="messages")
            raise HTTPException(
                status_code=429,
                detail="Too many messages sent recently. Please wait a few minutes and try again.",
            )

        chat_id = (payload.chat_id or "").strip() or uuid.uuid4().hex[:8]
        handover_note = _create_handover_note(ticket_desk, customer_id, payload.message)

        def _event_stream() -> Iterator[str]:
            try:
                for event_name, event_payload in stream_chat_events(
                    _get_agent(),
                    customer_id=customer_id,
                    chat_id=chat_id,
                    message=payload.message,
                    handover_note=handover_note,
                    log_path=lp,
                ):
                    yield _format_sse(event_name, event_payload)
            except Exception as exc:
                log_event(
                    lp,
                    "customer_api_error",
                    level="ERROR",
                    customer_id=customer_id,
                    error_type=type(exc).__name__,
                )
                yield _format_sse("error", {"detail": _SAFE_CHAT_ERROR})

        return StreamingResponse(
            _event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )

    @router.get("/tickets")
    def api_tickets(authorization: str | None = Header(default=None)) -> dict[str, list[dict[str, Any]]]:
        customer_id, _token = _require_customer(authorization)
        return {"tickets": ticket_desk.for_customer(customer_id)}

    return router


def _allowed_origins(frontend_origin: str | None) -> list[str]:
    origins: list[str] = []
    if frontend_origin:
        cleaned = frontend_origin.strip().rstrip("/")
        if cleaned:
            origins.append(cleaned)
    env_origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")
    if env_origin and env_origin not in origins:
        origins.append(env_origin)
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
    desk: Any | None = None,
    search: Any | None = None,
    customers: dict[str, dict[str, Any]] | None = None,
    session_repo: SessionRepository | None = None,
    rate_limit_repo: RateLimitRepository | None = None,
    checkpointer: Any | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    frontend_origin: str | None = None,
    max_messages: int | None = None,
) -> FastAPI:
    """Create a standalone FastAPI app exposing Phase 2 /api/* endpoints."""
    application = FastAPI(title="QuickBasket Customer Support API", version="0.2.0")
    origins = _allowed_origins(frontend_origin)
    if origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Authorization"],
        )

    router = create_customer_router(
        model=model,
        store=store,
        desk=desk,
        search=search,
        customers=customers,
        session_repo=session_repo,
        rate_limit_repo=rate_limit_repo,
        checkpointer=checkpointer,
        log_path=log_path,
        max_messages=max_messages,
    )
    application.include_router(router)
    return application
