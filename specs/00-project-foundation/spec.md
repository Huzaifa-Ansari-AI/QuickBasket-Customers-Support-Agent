# Spec: Milestone M0 — Project Foundation and Setup

- Milestone: M0 (`00-project-foundation`)
- Branch: `setup/project`
- Status: Checked

## 1. Goal
Establish a clean, reproducible Python 3.12/3.13 project managed with `uv`, environment-driven Gemini configuration, an offline fake chat model for deterministic unit testing, and baseline setup tests before any business feature code is written.

## 2. User Stories
- As a developer, I want reproducible dependencies and environment configuration, so that the copilot runs consistently locally and in CI.
- As a developer, I want an offline fake chat model supporting tool calls and structured output, so that all unit tests run fast without API keys or network access.

## 3. Rules Covered
- **S1:** Python 3.12 or 3.13 project with `langchain>=1.7` (1.x), `langgraph`, `langchain-google-genai`, `python-dotenv`, and `pytest`, managed via `pyproject.toml` and `uv.lock`.
- **S2:** Top-level `copilot/` package (not inside `src/`) and standard repo layout.
- **S3:** Settings loaded from `.env` (never committed); `.env.example` documents `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, `REQUESTS_PER_MINUTE`.
- **S4:** `copilot/config.py` provides `get_model()` and `store_today()`. `get_model()` configures the model named in `MODEL` with retries and an in-memory rate limiter honoring `REQUESTS_PER_MINUTE`, does not override Gemini 3 default temperature, and raises/exits with a clear message if `GOOGLE_API_KEY` or `MODEL` is missing.
- **S5:** `uv run python -m copilot.config` executes one real model call and prints the reply.
- **S6:** `tests/fakes.py` implements an offline fake chat model supporting `bind_tools`, scripted text/tool-call replies, message history recording, and `with_structured_output` scripted objects.
- **S7:** At least 3 setup tests: loading 25 orders and 20 products, running the fake model inside `create_agent` with a tool call, and reading environment settings.
- **R29:** Model selection and API key live strictly in settings/environment.

## 4. Acceptance Criteria
- **S1-a:** Given `pyproject.toml` and `uv.lock`, when `uv sync` runs, then Python 3.12/3.13 and `langchain>=1.7`, `langgraph`, `langchain-google-genai`, `python-dotenv`, `pytest` install cleanly.
- **S3-a:** Given `.gitignore`, when `.env` exists locally, then `git status` does not show `.env`.
- **S4-a:** Given `GOOGLE_API_KEY` is empty or unset, when `get_model()` is called, then it fails fast with a clear human-readable message (without printing raw secrets or long stack traces in CLI execution).
- **S4-b:** Given `MODEL` is empty or unset, when `get_model()` is called, then it fails fast with a clear error naming `MODEL`.
- **S4-c:** Given valid `GOOGLE_API_KEY`, `MODEL="google_genai:gemini-3.1-flash-lite"`, and `REQUESTS_PER_MINUTE="6"`, when `get_model()` is called, then it returns a configured chat model with a rate limiter and default temperature untouched.
- **S4-d:** Given `STORE_TODAY="2026-12-21"`, when `store_today()` is called, then it returns `"2026-12-21"`.
- **S6-a:** Given `FakeChatModel` scripted with a tool call then a final text reply, when invoked inside LangChain `create_agent`, then the tool executes, the fake model records both message lists, and the final reply is returned offline.
- **S7-a:** Given `data/orders.json` and `data/products.json`, when loaded in setup tests, then exactly 25 orders and 20 products are parsed.
- **S7-b:** Given monkeypatched environment variables, when `store_today()` and `get_model()` config validation run, then the environment values are respected.

## 5. Edge Cases & Negative Scenarios
- `REQUESTS_PER_MINUTE` set to invalid non-numeric or `<= 0` value: fail clearly or validate cleanly before constructing rate limiter.
- `FakeChatModel` runs out of scripted responses: raise a clear `RuntimeError` instead of returning silent `None`.
- `python -m copilot.config` invoked with missing key: prints friendly message and exits non-zero without dumping traceback.

## 6. Not Included
- Business logic in `store.py`, `safety.py`, `logs.py`, `agent.py`, `triage.py`, or `cli.py`.
- GitHub Actions CI workflow (covered in M9).

## 7. Dependencies
- None (initial milestone after Blueprint).

## 8. Change Log
- v1 (2026-12-18): Initial M0 specification.
