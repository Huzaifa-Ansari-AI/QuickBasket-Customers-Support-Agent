# Tasks: Milestone M2 — Support Chat Agent and Logs

- Plan: [plan.md](./plan.md)
- Status: TODO

---

## Task M2-T01 — Write Agent and Logging Tests (Red Phase)

Status: TODO
Requirements: R24–R29, L1–L8
Dependencies: M1-T05

Description:
Create `tests/test_logs.py` and `tests/test_agent.py` using `tests/fakes.py` and `tmp_path` covering all 5 tools, system prompt contents, per-thread memory, tool error resilience, recursive PII log masking, log summary counters, and CLI log formatting (`>= 8` tests total).

Files:
- `tests/test_logs.py`
- `tests/test_agent.py`

Done When:
Tests collect >= 8 functions and fail before `logs.py`, `agent.py`, `cli.py` exist.

---

## Task M2-T02 — Implement `copilot/logs.py`

Status: TODO
Requirements: L1–L7
Dependencies: M2-T01

Description:
Implement `log_event(path, event, level="INFO", **fields)` and `summarize_logs(path)` with automatic folder creation, recursive `mask_pii` across nested dicts/lists, message truncation (`500` / `200`), and exact summary dict keys.

Files:
- `copilot/logs.py`

Done When:
All tests in `tests/test_logs.py` pass.

---

## Task M2-T03 — Implement `copilot/agent.py`

Status: TODO
Requirements: R24–R29, L1–L5
Dependencies: M2-T02

Description:
Implement `TOOL_NAMES` and `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` using `langchain.agents.create_agent`, the 5 store tools with clear docstrings and exact input names, system prompt embedding `data/policies.md` and `store.today`, `InMemorySaver` default checkpointer, and logging + tool-error resilience middleware.

Files:
- `copilot/agent.py`

Done When:
All tests in `tests/test_agent.py` (except CLI-specific if separate) pass.

---

## Task M2-T04 — Implement `copilot/cli.py` (`chat` and `logs`)

Status: TODO
Requirements: R27, L8
Dependencies: M2-T03

Description:
Implement `python -m copilot.cli chat` (streaming tool steps, printing final reply at end, `new`, `exit`, `thread_id` isolation) and `python -m copilot.cli logs [--last N]` (readable summary and recent lines).

Files:
- `copilot/cli.py`

Done When:
`test_L8_cli_logs_command_output` passes and manual CLI smoke checks work.

---

## Task M2-T05 — Final Verification, Documentation Update & Git Merge

Status: TODO
Requirements: R24–R29, L1–L8
Dependencies: M2-T04

Description:
Run full `uv run pytest`, perform manual CLI check (or scripted offline check if no API key), update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit, and complete PR/merge on `feature/02-agent-logs`.

Files:
- `specs/02-agent-logs/spec.md`
- `specs/02-agent-logs/tasks.md`
- `specs/task.md`

Done When:
`uv run pytest` is green on `main` after merge.
