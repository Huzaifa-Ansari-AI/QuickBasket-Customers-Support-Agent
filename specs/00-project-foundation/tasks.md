# Tasks: Milestone M0 — Project Foundation and Setup

- Plan: [plan.md](./plan.md)
- Status: TODO

---

## Task M0-T01 — Provision `uv`, Python 3.13, `pyproject.toml`, and Package Skeleton

Status: TODO
Requirements: S1, S2, S3
Dependencies: Blueprint

Description:
Ensure `uv` is available on Windows, initialize `pyproject.toml` pinned to Python `>=3.12,<3.14` (`3.13`), add core dependencies (`langchain>=1.7`, `langgraph`, `langchain-google-genai`, `python-dotenv`) and dev dependency (`pytest`), generate `uv.lock`, and create `copilot/__init__.py` and `tests/__init__.py`.

Files:
- `pyproject.toml`
- `uv.lock`
- `.python-version`
- `copilot/__init__.py`
- `tests/__init__.py`

Acceptance Criteria:
- `uv sync` succeeds with Python 3.12/3.13 and `langchain >= 1.7`.
- `copilot/` sits at repo root (not inside `src/`).

Tests:
- `uv run pytest --collect-only`

Done When:
`uv run python -c "import langchain, langgraph, langchain_google_genai, dotenv; print(langchain.__version__)"` prints `1.7+`.

---

## Task M0-T02 — Write Setup Unit Tests (Red Phase)

Status: TODO
Requirements: S4, S6, S7
Dependencies: M0-T01

Description:
Write `tests/test_setup.py` with tests covering data file counts (`25` orders, `20` products), environment variable loading (`STORE_TODAY`), missing `GOOGLE_API_KEY`/`MODEL` clear errors, and `FakeChatModel` inside `create_agent` executing a tool.

Files:
- `tests/test_setup.py`

Acceptance Criteria:
- At least 5 setup test functions exist named by criterion IDs.
- Running `uv run pytest` fails initially (red) before `config.py` and `fakes.py` are implemented.

Tests:
- `test_S7a_data_files_load`
- `test_S7b_settings_read_from_env`
- `test_S4a_missing_api_key_clear_error`
- `test_S4b_missing_model_clear_error`
- `test_S7c_fake_model_tool_call_in_agent`

Done When:
Test file is written and fails for missing implementation modules.

---

## Task M0-T03 — Implement `copilot/config.py`

Status: TODO
Requirements: S3, S4, S5, R29
Dependencies: M0-T02

Description:
Implement `store_today()` and `get_model()` in `copilot/config.py` using `python-dotenv`, `init_chat_model`, retries, and `InMemoryRateLimiter` from `REQUESTS_PER_MINUTE` without setting `temperature`. Implement `__main__` block for single-call live verification and friendly missing-key exit.

Files:
- `copilot/config.py`

Acceptance Criteria:
- Missing `GOOGLE_API_KEY` or `MODEL` raises `ValueError` (and exits cleanly in `__main__`).
- `temperature` is never passed/overridden.
- `test_S7b_settings_read_from_env`, `test_S4a_missing_api_key_clear_error`, `test_S4b_missing_model_clear_error` pass.

Tests:
- `tests/test_setup.py`

Done When:
Config tests pass offline and `python -m copilot.config` behaves cleanly without a key.

---

## Task M0-T04 — Implement Offline `FakeChatModel` in `tests/fakes.py`

Status: TODO
Requirements: S6
Dependencies: M0-T02

Description:
Implement `FakeChatModel` subclassing `BaseChatModel` with scripted responses (text, tool-call `AIMessage`, or structured output objects), `received_messages` tracking, `bind_tools` support compatible with `create_agent`, and `with_structured_output` support.

Files:
- `tests/fakes.py`

Acceptance Criteria:
- Works inside `langchain.agents.create_agent` with tools and records every message list received.
- Works offline without network or `.env`.

Tests:
- `test_S7c_fake_model_tool_call_in_agent`

Done When:
All `tests/test_setup.py` tests pass (`uv run pytest`).

---

## Task M0-T05 — Final Verification, Documentation Update & Git Workflow

Status: TODO
Requirements: S1–S7
Dependencies: M0-T03, M0-T04

Description:
Run full `uv run pytest`, verify `.gitignore` excludes `.env`, `.venv`, and `logs/`, update `tasks.md` and `specs/task.md` to `DONE`, commit on `setup/project`, and complete PR/merge workflow.

Files:
- `specs/00-project-foundation/tasks.md`
- `specs/task.md`

Acceptance Criteria:
- `uv run pytest` passes with 0 failures and 0 network calls.
- No secrets committed.

Done When:
`setup/project` is committed and merged (or PR-ready if remote unavailable) and all M0 tasks are marked `DONE`.
