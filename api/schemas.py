"""Pydantic request and response schemas for QuickBasket FastAPI backend."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Input payload for POST /chat."""

    thread_id: str = Field(..., min_length=1, max_length=100)
    message: str


class PendingApproval(BaseModel):
    """Details of a tool call paused for staff approval."""

    thread_id: str
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Output payload for POST /chat and POST /approve."""

    thread_id: str
    status: Literal["completed", "approval_required"]
    reply: str
    pending_approval: PendingApproval | None = None


class ApproveRequest(BaseModel):
    """Input payload for POST /approve."""

    thread_id: str = Field(..., min_length=1, max_length=100)
    decision: Literal["approve", "reject"]
    reason: str = ""


class TriageRequest(BaseModel):
    """Input payload for POST /triage."""

    message: str = Field(..., min_length=1, max_length=2000)
