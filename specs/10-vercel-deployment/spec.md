# Spec: Milestone M10 — Vercel Deployment and Verification

- Milestone: M10 (`10-vercel-deployment`)
- Branch: `deploy/vercel`
- Status: BLOCKED (config, hardening, tests, and guide complete; live deploy pending Vercel auth & `GOOGLE_API_KEY`)

## 1. Goal
Package and deploy the complete QuickBasket Support Copilot (FastAPI backend + static frontend UI) to Vercel's free Hobby tier using official Vercel Python/FastAPI patterns, while protecting API keys, keeping made-up data only, and accurately documenting serverless state/persistence constraints.

## 2. User Stories
- As a user or instructor, I want to open a live Vercel URL to chat with QuickBasket Support Copilot and approve refunds from the Staff Dashboard without running anything locally.
- As a security engineer, I want `GOOGLE_API_KEY` stored solely in Vercel server environment variables and never exposed to browser JS.

## 3. Rules & Requirements
- **DEP-1 (Vercel Architecture):** Deploy FastAPI entrypoint (`api/main.py`) on Vercel Python runtime alongside `public/` static frontend promoted to Vercel CDN, configured cleanly via `vercel.json` and `pyproject.toml` / `requirements.txt` (if needed by Vercel builder—verify exact Vercel Python dependency resolution).
- **DEP-2 (Environment Variables & Secrets):** Document required Vercel server env vars (`GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, `REQUESTS_PER_MINUTE`, optional `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`). Never expose secrets to frontend.
- **DEP-3 (Read-Only Filesystem Safety):** On serverless environments where repo root is read-only (`VERCEL=1` or non-writable `logs/`), direct runtime logs to `/tmp/copilot.jsonl` cleanly without crashing.
- **DEP-4 (Honest Serverless State Limitations):** Explicitly document and surface in the UI/guide that without a paid external DB/KV store, `InMemorySaver` checkpointer state, `Store` tickets/refunds, pending HITL interrupts, and `/tmp` logs exist only in warm function memory and **do not persist** reliably across cold starts or multiple serverless instances.
- **DEP-5 (No Paid Services):** Use only free-tier capabilities; do not provision paid databases, Redis, or plans without explicit user approval.
- **DEP-6 (Verification):** Verify frontend build/serving, `/health`, `/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`, and record actual live deployment URLs (or exact pending CLI/auth steps if Vercel auth is absent).

## 4. Acceptance Criteria
- **DEP-1a:** Given `vercel.json` and `api/main.py`, when validated against Vercel FastAPI config schema, routes map cleanly to `api/main.py` and `public/` assets serve at `/`.
- **DEP-2a:** Given built frontend/API code, zero server secrets appear in `public/` or HTTP responses.
- **DEP-3a:** Given a simulated read-only log path / `VERCEL=1` environment in tests, when `CopilotRuntime` initializes and handles `/chat`, logging succeeds using `/tmp` without `PermissionError` or `OSError`.
- **DEP-4a:** Given `specs/10-vercel-deployment/deployment-guide.md`, serverless cold-start and cross-instance non-persistence of `InMemorySaver`/`Store` are clearly explained.
- **DEP-6a:** Given live Vercel deployment (when auth available), `GET /health`, `GET /`, `POST /chat`, and `POST /approve` succeed on the deployed URL.

## 5. Edge Cases & Negative Scenarios
- Missing `GOOGLE_API_KEY` on Vercel: `/health`, `/tickets`, `/refunds`, `/logs/summary`, and blocked G1–G3 chat messages still respond cleanly; LLM-dependent `/chat` returns a structured HTTP 503/500 JSON error without leaking env details.
- Serverless function timeout: configure `maxDuration` appropriately within Hobby plan limits.
- CORS headers if accessed across preview/custom domains: configure safe CORS middleware.

## 6. Not Included
- Paid Postgres / Vercel KV / Upstash Redis state persistence (excluded unless user explicitly approves).

## 7. Dependencies
- M6 (`bonus/backend-api` merged) and M7 (`bonus/frontend` merged).

## 8. Change Log
- v1 (2026-12-18): Initial M10 specification based on official Vercel FastAPI docs.
