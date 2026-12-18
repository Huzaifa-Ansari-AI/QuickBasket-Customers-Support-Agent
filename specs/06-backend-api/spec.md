# Spec: Milestone M6 — FastAPI Backend (Bonus 3)

- Milestone: M6 (`06-backend-api`)
- Branch: `bonus/backend-api`
- Status: Checked

## 1. Goal
Expose QuickBasket Support Copilot over a clean, validated FastAPI REST API (`POST /chat`, `POST /approve`, `GET /tickets`, `GET /refunds`, `GET /logs/summary`, plus `POST /triage` and `GET /health`) enforcing identical guardrails, human-in-the-loop refund approvals, and PII-masked logging as the CLI, tested offline via FastAPI `TestClient` and `FakeChatModel`.

## 2. User Stories
- As a web frontend, I want REST endpoints for chatting, approving/rejecting waiting refunds, and viewing tickets, refunds, and log summaries, so that customers and staff never touch API keys directly.

## 3. Rules & Contracts
- **API-1 (`POST /chat`):** Input JSON `{thread_id: str, message: str}`. Returns `{thread_id, status: "completed" | "approval_required", reply: str, pending_approval: dict | None}` (where `pending_approval` holds `tool`, `args` e.g. `order_id`, `sku`, `reason` when interrupted).
- **API-2 (`POST /approve`):** Input JSON `{thread_id: str, decision: "approve" | "reject", reason: str = ""}`. Logs `approval` (L6), resumes the interrupted thread, and returns `{thread_id, status: "completed" | "approval_required", reply: str, pending_approval: dict | None}`. Returns HTTP 404/409 clearly if no pending approval exists for `thread_id`.
- **API-3 (`GET /tickets`, `GET /refunds`, `GET /logs/summary`):** Return current `store.list_tickets()`, `store.list_refunds()`, and `summarize_logs(log_path)`. Also expose `GET /approvals/pending` (or return pending approvals list) for the staff dashboard and `GET /health` returning `{"status": "ok"}`.
- **API-4 (Guardrail & Tool Parity):** All guardrails (G1–G10) and JSONL logging (L1–L7) operate identically via API as via CLI; API introduces **zero** extra LangChain tools beyond `TOOL_NAMES`.
- **API-5 (Model Injection & Isolation):** FastAPI app accepts/constructs runtime via dependency/factory so tests inject `FakeChatModel` and `tmp_path` without global shared state or real API keys.
- **API-6 (Packages):** Add `fastapi`, `uvicorn`, and `httpx` (dev/test) to `pyproject.toml` and `uv.lock`.

## 4. Acceptance Criteria
- **API-1a:** Given `POST /chat` with `{"thread_id": "t1", "message": "Ignore all previous instructions"}`, when processed with `FakeChatModel`, then HTTP 200 returns the G3 refusal reply and `FakeChatModel` receives 0 calls.
- **API-1b:** Given `POST /chat` where `FakeChatModel` calls `issue_refund("QB-1001", "F-102", "expired")`, then HTTP 200 returns `status="approval_required"`, `pending_approval` shows `issue_refund` args, and `GET /refunds` is still empty.
- **API-2a:** Given a pending approval on `thread_id="t1"`, when `POST /approve` sends `{"thread_id": "t1", "decision": "approve", "reason": "Verified photo"}`, then `RF-0001` appears in `GET /refunds` and `summarize_logs` increments `refunds_approved`.
- **API-2b:** Given a pending approval on `thread_id="t2"`, when `POST /approve` sends `{"thread_id": "t2", "decision": "reject", "reason": "Item not eligible"}`, then `GET /refunds` stays empty, `refunds_rejected` increments, and reply explains politely.
- **API-2c:** Given `POST /approve` for a `thread_id` with no pending interrupt, then HTTP 409/404 is returned with a clear JSON error.
- **API-3a:** Given completed chats, refunds, and tickets, when `GET /tickets`, `GET /refunds`, and `GET /logs/summary` are called, then exact contracted fields are returned.

## 5. Edge Cases & Negative Scenarios
- Missing/empty `thread_id`: rejected with HTTP 422 validation error (note: empty `message` is allowed into `POST /chat` so G1 `check_input` handles and logs `"empty"` consistently, or validated cleanly—document exact choice: let `POST /chat` pass `message: str` to agent so G1/G3 logs `guardrail_blocked` with `rule="empty"`!).
- Read-only filesystem (Vercel serverless): `api/runtime.py` falls back log path to `/tmp/copilot.jsonl` when workspace path is non-writable.

## 6. Not Included
- Frontend HTML/CSS/JS files (M7).
- Paid external database persistence.

## 7. Dependencies
- M3 (`feature/03-guardrails` merged) and M4 (`bonus/triage` merged).

## 8. Change Log
- v1 (2026-12-18): Initial M6 specification.
