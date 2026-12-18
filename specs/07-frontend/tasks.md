# Tasks: Milestone M7 — Frontend Chat Interface and Staff Dashboard (Bonus 4)

- Plan: [plan.md](./plan.md)
- Status: DONE

---

## Task M7-T01 — Write Frontend Serving & Secret-Hygiene Tests (Red Phase)

Status: DONE
Requirements: UI-1..UI-4
Dependencies: M6-T04

Description:
Write `tests/test_frontend.py` verifying `GET /` serves HTML, static assets load, no API keys/secrets exist in `public/`, and API endpoints retain precedence over static mounts.

Files:
- `tests/test_frontend.py`

Done When:
Tests collect and fail before `public/` and static mount exist.

---

## Task M7-T02 — Implement Customer Chat & Staff Dashboard (`public/`)

Status: DONE
Requirements: UI-1, UI-2, UI-3, UI-5
Dependencies: M7-T01

Description:
Create `public/index.html`, `public/styles.css`, and `public/app.js` implementing the Customer Chat (`New Chat`, `thread_id`, approval-pending state), Staff Dashboard (pending refund queue with approve/reject + reason, tickets table, refunds table, log summary cards), and XSS-safe rendering.

Files:
- `public/index.html`
- `public/styles.css`
- `public/app.js`

Done When:
All static files exist with zero secrets and clean responsive UI.

---

## Task M7-T03 — Mount Static Frontend in `api/main.py`

Status: DONE
Requirements: UI-4
Dependencies: M7-T02

Description:
Mount `public/` via `StaticFiles` after all API route definitions in `api/main.py` (guarding path resolution cleanly so tests and Vercel root work identically).

Files:
- `api/main.py`

Done When:
`tests/test_frontend.py` and `tests/test_api.py` pass (`uv run pytest`).

---

## Task M7-T04 — Verify UI Flows, Update Docs & Merge `bonus/frontend`

Status: DONE
Requirements: Bonus 4
Dependencies: M7-T03

Description:
Run full `uv run pytest`, verify UI locally against FastAPI, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit on `bonus/frontend`, and merge to `main`.

Files:
- `specs/07-frontend/spec.md`
- `specs/07-frontend/tasks.md`
- `specs/task.md`

Done When:
Full `pytest` suite passes on `main` after merge.
