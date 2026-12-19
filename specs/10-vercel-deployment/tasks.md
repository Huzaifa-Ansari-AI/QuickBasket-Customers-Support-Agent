# Tasks: Milestone M10 — Vercel Deployment and Verification

- Plan: [plan.md](./plan.md)
- Status: BLOCKED (M10-T01..T03 DONE; M10-T04 BLOCKED pending Vercel auth and `GOOGLE_API_KEY`)

---

## Task M10-T01 — Write Deployment Readiness Tests (Red Phase)

Status: DONE
Requirements: DEP-1..DEP-5
Dependencies: M6-T04, M7-T04

Description:
Create `tests/test_deployment.py` testing `vercel.json` validity, `VERCEL=1` `/tmp` log path fallback, CORS headers, and safe HTTP error handling when `GOOGLE_API_KEY` is missing.

Files:
- `tests/test_deployment.py`

Done When:
Tests collect and fail before `vercel.json` and deployment hardening are added.

---

## Task M10-T02 — Configure `vercel.json` and Harden `api/` for Serverless

Status: DONE
Requirements: DEP-1, DEP-3, DEP-5
Dependencies: M10-T01

Description:
Create `vercel.json` and update `api/runtime.py` and `api/main.py` for read-only `/tmp` logging, CORS, and safe error responses.

Files:
- `vercel.json`
- `api/runtime.py`
- `api/main.py`

Done When:
All `tests/test_deployment.py` pass (`uv run pytest`).

---

## Task M10-T03 — Write Vercel Deployment Guide & Serverless Caveats

Status: DONE
Requirements: DEP-2, DEP-4
Dependencies: M10-T02

Description:
Create `specs/10-vercel-deployment/deployment-guide.md` documenting exact Vercel environment variables, free-tier limits, and explicit persistence limitations of `InMemorySaver` and `Store` on serverless functions.

Files:
- `specs/10-vercel-deployment/deployment-guide.md`

Done When:
Deployment guide is complete and accurate.

---

## Task M10-T04 — Deploy to Vercel, Verify Live App & Merge `deploy/vercel`

Status: BLOCKED (Production URL https://quickbasket-huzaifa.vercel.app deployed; static, GET endpoints, /approve 409, and /chat jailbreak pass, but live LLM /chat & /triage return Gemini HTTP 402 Payment Required until Google AI Studio Prepay credits/Free Tier project key are updated)
Requirements: DEP-6
Dependencies: M10-T03

Description:
Run Vercel deployment (if CLI/platform auth is available), test live `/health`, `/`, `/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`, record actual live URLs (or clearly report pending auth steps), update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, and merge to `main`.

Files:
- `specs/10-vercel-deployment/spec.md`
- `specs/10-vercel-deployment/tasks.md`
- `specs/task.md`

Done When:
Deployment verified (or pending auth documented cleanly) and full `pytest` passes on `main`.
