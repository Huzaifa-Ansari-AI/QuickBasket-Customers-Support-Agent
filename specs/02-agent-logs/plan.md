# Plan: Milestone M2 — Support Chat Agent and Logs

- Spec: [spec.md](./spec.md)
- Branch: `feature/02-agent-logs`
- Dependencies: M1 (`feature/01-store-tools` merged)

## 1. Approach
Implement `copilot/logs.py` first (`log_event`, `summarize_logs` with recursive PII masking), then `copilot/agent.py` using LangChain `1.x` `create_agent`, `@tool` closures bound to the injected `Store` instance, `InMemorySaver` fallback checkpointer, and custom `AgentMiddleware` for logging (`message_in`, `message_out`, `tool_call`) and tool error resilience (`R28`). Finally, build `copilot/cli.py` for interactive `chat` and `logs` inspection.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_logs.py` | new | Tests for `log_event`, recursive masking, truncation, `summarize_logs` |
| `tests/test_agent.py` | new | Tests for 5 tools, system prompt policies, thread memory, tool error resilience |
| `copilot/logs.py` | new | `log_event()`, `summarize_logs()`, recursive PII masking helper |
| `copilot/agent.py` | new | `TOOL_NAMES`, `build_agent()`, 5 tool wrappers, logging & error middleware |
| `copilot/cli.py` | new | `chat`, `logs`, `logs --last N` commands (`argparse`) |

## 3. Data & Contracts
- `copilot/logs.py`:
  - `log_event(path, event, level="INFO", **fields) -> dict`
  - `summarize_logs(path) -> dict[str, int]`
- `copilot/agent.py`:
  - `TOOL_NAMES = ["get_order", "find_products", "check_refund", "issue_refund", "create_ticket"]`
  - `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")`
  - Tools serialize dict/list results to JSON strings (or `"not found"` when `get_order` returns `None`).
- `copilot/cli.py`:
  - `python -m copilot.cli chat`
  - `python -m copilot.cli logs [--last N]`

## 4. Middleware Order (M2 Baseline; Extended in M3)
1. `LoggingMiddleware` (`@before_agent` logs `message_in`; `wrap_tool_call` measures `ms`, catches exceptions for `R28`, logs `tool_call` + `error`; `@after_agent` logs `message_out` for final text).
*(In M3, guardrail middleware and built-in PII/Limit/HITL middleware compose around this without duplicating `message_in`/`message_out` events.)*

## 5. Test Plan (`>= 8` Combined in `test_logs.py` + `test_agent.py`)
- `tests/test_logs.py`:
  - `test_L1_L2_log_event_creates_dir_and_writes_jsonl`
  - `test_L4_recursive_masking_and_truncation`
  - `test_L7a_summarize_logs_counts_all_events`
  - `test_L7b_summarize_logs_missing_file_returns_zeros`
- `tests/test_agent.py`:
  - `test_R24_all_five_tools_run_with_exact_inputs`
  - `test_R25_system_prompt_includes_policies_and_today`
  - `test_R26_thread_memory_isolation`
  - `test_R28_broken_tool_logs_error_and_does_not_crash`
  - `test_L5_agent_tool_call_logged_with_timing`
  - `test_L8_cli_logs_command_output`

## 6. Risks & Mitigations
- **Duplicate logging on multi-step tool loops:** Log `message_in` once in `before_agent` and `message_out` once in `after_agent` (not on intermediate tool-calling `after_model` turns).
- **Gemini/LangChain message formats:** Extract text cleanly whether `content` is `str` or list-of-blocks.

## 7. Git Branch Strategy
Create `feature/02-agent-logs` from `main`, write failing tests first, implement `logs.py` -> `agent.py` -> `cli.py`, run tests and manual CLI verification, update statuses, commit, PR & merge to `main`.

## 8. Definition of Done
- `uv run pytest` passes all M0, M1, and M2 tests (`>= 8` agent/log tests).
- Manual CLI walkthrough (`QB-1005`, follow-up, `LED bulbs`, `new`, ticket, `logs --last 20`, masked phone) verified.
