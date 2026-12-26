"""Phase 2 Customer-Facing FastAPI router and app factory (/api/*, A1-A2, A8-A12).

Mounted cleanly into api/main.py so Vercel runs ONE unified FastAPI application
while preserving all Phase 1 staff routes unchanged (ADR-07).
"""

from __future__ import annotations

import hmac
import json
import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, Header, HTTPException, Query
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
from copilot.tickets import (
    MOVES,
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
)

_LOGIN_ERROR = "Wrong customer ID or digits."
_STAFF_LOGIN_ERROR = "Invalid staff password."
_STAFF_PRINCIPAL = "__staff__"
_SAFE_CHAT_ERROR = "Sorry, something went wrong on our side. Please try again in a moment."


class LoginRequest(BaseModel):
    customer_id: str = Field(min_length=1, max_length=32)
    last4: str = Field(min_length=4, max_length=16)


class CustomerChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    chat_id: str | None = Field(default=None, max_length=64)


class StaffLoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class StaffReplyRequest(BaseModel):
    reply: str = Field(min_length=1, max_length=2000)


class StaffStatusRequest(BaseModel):
    status: str = Field(min_length=1, max_length=32)


class StaffRejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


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
    staff_session_repo: SessionRepository | None = None,
    rate_limit_repo: RateLimitRepository | None = None,
    checkpointer: Any | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    max_messages: int | None = None,
    staff_password: str | None = None,
) -> APIRouter:
    """Create the /api/* router for Phase 2 customer authentication, chat, tickets, and staff desk."""
    router = APIRouter(prefix="/api", tags=["customer"])
    cust_map = customers if customers is not None else load_customers()
    sessions: SessionRepository = session_repo if session_repo is not None else InMemorySessionRepository()
    staff_sessions: SessionRepository = (
        staff_session_repo if staff_session_repo is not None else InMemorySessionRepository()
    )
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

    def _get_staff_password() -> str:
        if staff_password is not None:
            return staff_password.strip()
        return os.getenv("STAFF_PASSWORD", "").strip()

    def _require_staff(authorization: str | None) -> str:
        token = _extract_bearer(authorization)
        if not token:
            raise HTTPException(status_code=401, detail="Staff authentication required.")
        principal = staff_sessions.get_customer_id(token)
        if principal != _STAFF_PRINCIPAL:
            raise HTTPException(status_code=401, detail="Invalid or expired staff session.")
        return token

    @router.post("/staff/login")
    def api_staff_login(payload: StaffLoginRequest) -> dict[str, str]:
        configured = _get_staff_password()
        if not configured:
            raise HTTPException(status_code=503, detail="Staff portal is not configured.")
        if rate_limits.is_login_locked(_STAFF_PRINCIPAL):
            log_event(lp, "rate_limited", level="WARN", reason="staff_login_locked")
            raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.")
        if not hmac.compare_digest(payload.password, configured):
            rate_limits.record_login_failure(_STAFF_PRINCIPAL)
            log_event(lp, "login", level="WARN", actor="staff", ok=False)
            raise HTTPException(status_code=401, detail=_STAFF_LOGIN_ERROR)
        rate_limits.clear_login_failures(_STAFF_PRINCIPAL)
        token = staff_sessions.create(_STAFF_PRINCIPAL)
        log_event(lp, "login", level="INFO", actor="staff", ok=True)
        return {"token": token}

    @router.post("/staff/logout")
    def api_staff_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        token = _require_staff(authorization)
        staff_sessions.revoke(token)
        log_event(lp, "logout", level="INFO", actor="staff")
        return {"ok": True}

    @router.get("/staff/tickets")
    def api_staff_tickets(
        status_filter: str = Query(default="all", pattern="^(all|pending|resolved)$"),
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        all_items = ticket_desk.all_tickets()
        pending_items = [t for t in all_items if t.get("status") not in ("resolved", "closed")]
        resolved_items = [t for t in all_items if t.get("status") in ("resolved", "closed")]
        if status_filter == "pending":
            filtered = pending_items
        elif status_filter == "resolved":
            filtered = resolved_items
        else:
            filtered = all_items
        return {
            "tickets": filtered,
            "counts": {
                "all": len(all_items),
                "pending": len(pending_items),
                "resolved": len(resolved_items),
            },
        }

    @router.get("/staff/tickets/{ticket_id}")
    def api_staff_ticket_detail(
        ticket_id: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        ticket = ticket_desk.get(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
        out = dict(ticket)
        out["allowed_transitions"] = sorted(MOVES.get(str(ticket.get("status", "")), frozenset()))
        return out

    @router.post("/staff/tickets/{ticket_id}/reply")
    def api_staff_ticket_reply(
        ticket_id: str,
        payload: StaffReplyRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        try:
            return ticket_desk.reply(ticket_id, payload.reply)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/staff/tickets/{ticket_id}/status")
    def api_staff_ticket_status(
        ticket_id: str,
        payload: StaffStatusRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        try:
            return ticket_desk.set_status(ticket_id, payload.status.strip())
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/staff/tickets/{ticket_id}/approve")
    def api_staff_ticket_approve(
        ticket_id: str,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        if ticket_desk.get(ticket_id) is None:
            raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
        try:
            res = approve_refund_ticket(ticket_desk, active_store, ticket_id, log_path=lp)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if not res.get("ok"):
            raise HTTPException(status_code=409, detail=res.get("error", "Refund approval failed."))
        return res

    @router.post("/staff/tickets/{ticket_id}/reject")
    def api_staff_ticket_reject(
        ticket_id: str,
        payload: StaffRejectRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_staff(authorization)
        if ticket_desk.get(ticket_id) is None:
            raise HTTPException(status_code=404, detail=f"Ticket '{ticket_id}' not found.")
        try:
            res = reject_refund_ticket(ticket_desk, ticket_id, payload.reason, log_path=lp)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not res.get("ok"):
            raise HTTPException(status_code=409, detail=res.get("error", "Refund rejection failed."))
        return res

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
    staff_session_repo: SessionRepository | None = None,
    rate_limit_repo: RateLimitRepository | None = None,
    checkpointer: Any | None = None,
    log_path: str | Path = "logs/copilot.jsonl",
    frontend_origin: str | None = None,
    max_messages: int | None = None,
    staff_password: str | None = None,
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
        staff_session_repo=staff_session_repo,
        rate_limit_repo=rate_limit_repo,
        checkpointer=checkpointer,
        log_path=log_path,
        max_messages=max_messages,
        staff_password=staff_password,
    )
    application.include_router(router)
    return application
