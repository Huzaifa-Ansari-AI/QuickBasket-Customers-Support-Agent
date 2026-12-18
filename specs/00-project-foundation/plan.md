# Plan: Milestone M0 — Project Foundation and Setup

- Spec: [spec.md](./spec.md)
- Branch: `setup/project`
- Dependencies: Blueprint (`docs/project-blueprint` merged/applied)

## 1. Approach
Install `uv` on the Windows workstation (if missing) so Python 3.13 (`>=3.12,<3.14`) and `pyproject.toml`/`uv.lock` are provisioned deterministically. Create the top-level `copilot/` and `tests/` packages, write failing setup tests first (`tests/test_setup.py`), implement `copilot/config.py` using `init_chat_model` and `InMemoryRateLimiter`, and implement `tests/fakes.py` extending `BaseChatModel` so it works seamlessly with LangChain `create_agent` (`bind_tools`) and `with_structured_output`.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `pyproject.toml` | new | Python `>=3.12,<3.14` and core dependencies (`langchain>=1.7`, `langgraph`, `langchain-google-genai`, `python-dotenv`, dev `pytest`) |
| `uv.lock` | new | Reproducible dependency lockfile |
| `.python-version` | new | Pins `3.13` for `uv` |
| `copilot/__init__.py` | new | Marks `copilot` top-level package |
| `copilot/config.py` | new | `get_model()`, `store_today()`, `__main__` smoke test |
| `tests/__init__.py` | new | Marks `tests` package |
| `tests/fakes.py` | new | `FakeChatModel` supporting text, tool calls, message capture, structured output |
| `tests/test_setup.py` | new | Setup verification tests (`>= 3` tests) |

## 3. Data & Contracts
- `copilot/config.py`:
  - `store_today() -> str` (reads `STORE_TODAY`, defaults `"2026-12-21"`).
  - `get_model() -> BaseChatModel` (validates `GOOGLE_API_KEY` and `MODEL`, builds `InMemoryRateLimiter(requests_per_second=rpm/60.0)`, calls `init_chat_model(model_name, rate_limiter=..., max_retries=3)` without setting `temperature`).
- `tests/fakes.py`:
  - `FakeChatModel(responses: list[AIMessage | str | BaseModel])`: stores `received_messages: list[list[BaseMessage]]`, implements `_generate`, `bind_tools` (returns self/copy preserving shared call log), and `with_structured_output` (returns a runnable returning the scripted Pydantic object while recording messages).

## 4. Test Plan
| Test Name | Criterion | File |
|---|---|---|
| `test_S7a_data_files_load` | S7-a | `tests/test_setup.py` |
| `test_S7b_settings_read_from_env` | S4-d, S7-b | `tests/test_setup.py` |
| `test_S4a_missing_api_key_clear_error` | S4-a | `tests/test_setup.py` |
| `test_S4b_missing_model_clear_error` | S4-b | `tests/test_setup.py` |
| `test_S7c_fake_model_tool_call_in_agent` | S6-a | `tests/test_setup.py` |

## 5. Git Branch Strategy
1. Ensure `main` is clean and up to date.
2. Create `setup/project` from `main`.
3. Execute M0-T01 through M0-T05 sequentially.
4. Verify `uv run pytest` passes offline, verify `.env` is untracked, commit, push/PR/merge to `main` (as repository access permits).

## 6. Definition of Done
- `uv run pytest` passes all M0 tests (`>= 3`) without `.env` or network access.
- `uv run python -m copilot.config` works cleanly with a valid `.env` (or exits clearly without key).
- `specs/00-project-foundation/tasks.md` and `specs/task.md` updated to `DONE`.
