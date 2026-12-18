# Plan: Milestone M6 — FastAPI Backend (Bonus 3)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/backend-api`
- Dependencies: M3, M4 merged

## 1. Approach
Add `fastapi`, `uvicorn`, and `httpx` (dev) to `pyproject.toml`/`uv.lock`. Build a clean, testable `api/` package with `create_app(model=None, store=None, log_path=None)` factory in `api/main.py` (defaulting `app = create_app()` lazily using `get_model()` on first LLM request so importing `api.main` in offline tests never requires `.env`!). Write `tests/test_api.py` first using FastAPI `TestClient` and `FakeChatModel`.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `pyproject.toml`, `uv.lock` | changed | Add `fastapi`, `uvicorn`, dev `httpx` |
| `tests/test_api.py` | new | Offline `TestClient` tests for all endpoints & HITL approval |
| `api/__init__.py` | new | Package marker |
| `api/schemas.py` | new | Pydantic request/response models |
| `api/runtime.py` | new | `CopilotRuntime` holding per-app `Store`, `InMemorySaver`, pending approvals map, lazy agent builder |
| `api/main.py` | new | `create_app(...)`, `app = create_app()`, REST endpoints |

## 3. Endpoints & Contracts
- `GET /health` -> `{"status": "ok"}`
- `POST /chat` -> `{thread_id, status, reply, pending_approval}`
- `POST /approve` -> `{thread_id, status, reply, pending_approval}`
- `POST /triage` -> `TicketTriage` JSON (using `triage_message`)
- `GET /tickets` -> `{"tickets": [...]}` (or list—match clean schema and document)
- `GET /refunds` -> `{"refunds": [...]}`
- `GET /approvals/pending` -> `{"pending": [...]}` (supports Staff Dashboard UI)
- `GET /logs/summary` -> `summarize_logs(log_path)` dict

## 4. Test Plan
- `test_API_1a_chat_blocks_jailbreak_before_model`
- `test_API_1b_chat_returns_approval_required_on_issue_refund`
- `test_API_2a_approve_executes_refund_and_logs`
- `test_API_2b_reject_skips_refund_and_logs`
- `test_API_2c_approve_without_pending_returns_409`
- `test_API_3a_tickets_refunds_logs_summary_endpoints`
- `test_API_4_triage_endpoint`

## 5. Git Branch Strategy
Create `bonus/backend-api` from `main`, write `tests/test_api.py` first, implement `api/`, verify `uv run pytest`, update tasks, commit, PR & merge to `main`.

## 6. Definition of Done
- All `tests/test_api.py` and prior tests pass offline without `.env`.
- Zero extra LangChain tools added.
