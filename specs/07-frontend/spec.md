# Spec: Milestone M7 — Frontend Chat Interface and Staff Dashboard (Bonus 4)

- Milestone: M7 (`07-frontend`)
- Branch: `bonus/frontend`
- Status: Checked

## 1. Goal
Build a clean, responsive web frontend (`public/`) served via FastAPI (`StaticFiles`) and Vercel CDN, featuring a Customer Support Chat view and a Staff Operations Dashboard (pending refund approvals, tickets, issued refunds, and log summary metrics) with zero API keys or secrets in browser code.

## 2. User Stories
- As a customer, I want a clean chat web page where I can ask about orders, products, or refunds and start a new chat thread, without waiting or seeing internal system errors.
- As a support staff member, I want a dashboard panel to inspect waiting refund requests, approve or reject them with a reason, and review tickets, refunds, and guardrail log metrics.

## 3. Rules & Requirements
- **UI-1 (Backend-Only Communication):** Browser JavaScript calls only backend REST routes (`/chat`, `/approve`, `/tickets`, `/refunds`, `/approvals/pending`, `/logs/summary`, `/triage`). `GOOGLE_API_KEY` and `LANGSMITH_API_KEY` never appear anywhere in `public/`.
- **UI-2 (Customer Chat Panel):** Displays conversation history per `thread_id`, "New Chat" button generating a fresh `thread_id`, loading indicator while awaiting `/chat`, and clear notice when a refund is awaiting staff approval (`approval_required`).
- **UI-3 (Staff Dashboard Panel):** Displays pending refund approvals with inline Approve / Reject buttons and required/optional reason input calling `POST /approve`, plus live-refreshing Tickets table, Refunds table, and Log Summary cards (`messages_in`, `blocked`, `refunds_approved`, `refunds_rejected`, `errors`).
- **UI-4 (FastAPI Route Precedence):** `api/main.py` declares all REST endpoints **before** mounting `public/` so API routes are never shadowed and Vercel promotes static assets cleanly to CDN.
- **UI-5 (Ephemeral Demo Notice):** Display a clear UI banner noting made-up demo data and that serverless deployments store state in-memory per warm instance.

## 4. Acceptance Criteria
- **UI-1a:** Given all files in `public/`, when scanned for `GOOGLE_API_KEY`, `GEMINI_API_KEY`, `LANGSMITH_API_KEY`, or `AIza`, then zero matches exist.
- **UI-2a:** Given `GET /`, when requested via `TestClient`, then HTTP 200 returns HTML containing the QuickBasket chat & staff dashboard UI.
- **UI-3a:** Given `POST /chat` triggers an `approval_required` refund, when `GET /approvals/pending` is queried and staff submits `POST /approve` from the dashboard workflow, then the waiting item clears and `GET /refunds` + `GET /logs/summary` reflect the update.
- **UI-4a:** Given `public/` is mounted at `/` in `api/main.py`, when `GET /tickets` and `POST /chat` are called, then API JSON routes still resolve with HTTP 200 (not shadowed by static files).

## 5. Edge Cases & Negative Scenarios
- Network/500 error from `/chat`: UI renders a polite inline error state without crashing or losing the input box.
- Double-clicking Send or Approve: button disables while request is in flight.
- XSS safety: render all user/assistant text using `textContent` (never unsafe `innerHTML` on untrusted strings).

## 6. Not Included
- Heavy frontend build pipelines (React/Next/Vite) — vanilla HTML/CSS/ES modules keep deployment zero-build, fast, and maintainable.
- Multi-user authentication (out of scope).

## 7. Dependencies
- M6 (`bonus/backend-api` merged).

## 8. Change Log
- v1 (2026-12-18): Initial M7 specification.
