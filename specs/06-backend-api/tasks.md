# Tasks: Milestone M6 — FastAPI Backend (Bonus 3)

- Plan: [plan.md](./plan.md)
- Status: DONE

---

## Task M6-T01 — Add FastAPI Packages and Write API Test Suite (Red Phase)

Status: DONE
Requirements: Bonus 3 (API-1..API-6)
Dependencies: M3-T05, M4-T04

Description:
Add `fastapi`, `uvicorn` (`uv add fastapi uvicorn`) and `httpx` (`uv add --dev httpx`), then create `tests/test_api.py` using FastAPI `TestClient` and `FakeChatModel` covering `/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`, `/triage`, and error handling.

Files:
- `pyproject.toml`
- `uv.lock`
- `tests/test_api.py`

Done When:
`tests/test_api.py` collects >= 7 tests and fails before `api/` is implemented.

---

## Task M6-T02 — Implement `api/schemas.py` and `api/runtime.py`

Status: DONE
Requirements: API-4, API-5, R18, L1–L7
Dependencies: M6-T01

Description:
Create `api/__init__.py`, Pydantic schemas in `api/schemas.py`, and `CopilotRuntime` in `api/runtime.py` with isolated `Store`, `InMemorySaver`, pending-approval tracking, lazy model resolution, and writable `/tmp` log fallback on read-only serverless filesystems.

Files:
- `api/__init__.py`
- `api/schemas.py`
- `api/runtime.py`

Done When:
Runtime unit checks import cleanly without `.env` or network access.

---

## Task M6-T03 — Implement FastAPI Endpoints in `api/main.py`

Status: DONE
Requirements: API-1, API-2, API-3, G1–G10
Dependencies: M6-T02

Description:
Implement `create_app(...)` and `app = create_app()` in `api/main.py` exposing `GET /health`, `POST /chat`, `POST /approve`, `POST /triage`, `GET /tickets`, `GET /refunds`, `GET /approvals/pending`, and `GET /logs/summary`.

Files:
- `api/main.py`

Done When:
All tests in `tests/test_api.py` pass (`uv run pytest`).

---

## Task M6-T04 — Final Verification, Documentation Update & Git Merge

Status: DONE
Requirements: Bonus 3
Dependencies: M6-T03

Description:
Run full `uv run pytest`, verify `uvicorn api.main:app` startup locally, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit on `bonus/backend-api`, and merge to `main`.

Files:
- `specs/06-backend-api/spec.md`
- `specs/06-backend-api/tasks.md`
- `specs/task.md`

Done When:
Full `pytest` suite passes on `main` after merge.
