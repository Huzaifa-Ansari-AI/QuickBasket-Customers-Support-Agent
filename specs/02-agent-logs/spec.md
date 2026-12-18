# Spec: Milestone M2 — Support Chat Agent and Logs

- Milestone: M2 (`02-agent-logs`)
- Branch: `feature/02-agent-logs`
- Status: Checked

## 1. Goal
Build the LangChain `1.x` support chat agent (`create_agent`) wired with the 5 contracted store tools, store policy system prompt, per-thread conversation memory, resilient tool error handling, structured PII-masked JSON Lines logging, and an interactive terminal CLI.

## 2. User Stories
- As a customer, I want the copilot to look up my real order, remember earlier messages in our chat, and speak my language (English, Urdu, or Roman Urdu), so that I get accurate support quickly.
- As a support staff member, I want a terminal chat that displays tool usage steps, allows starting fresh chats (`new`), never crashes when a tool errors, and lets me inspect log summaries and recent events without exposing customer PII.

## 3. Rules Covered
- **R24:** Exactly 5 tools: `get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`, with exact input names from `TECH-REQUIREMENTS.md` Section 5.
- **R25:** System prompt embeds `data/policies.md`, `store_today()`, and rules: always use tools for order facts (never invent), check refund before promising, reply in customer's language (English/Urdu/Roman Urdu), discuss only QuickBasket, and create a ticket when unable to solve.
- **R26:** Conversation memory via checkpointer (`InMemorySaver` default) isolated by `thread_id`; separate threads share nothing.
- **R27:** Terminal CLI (`copilot.cli chat`) streams tool steps while running, prints final reply only after run completes, supports `new` (fresh `thread_id`) and `exit`.
- **R28:** If a tool raises an exception, catch it via middleware, log `error`, apologize/offer a ticket gracefully, and continue the chat without crashing.
- **R29:** Model and API key are injected/configured via environment, never hardcoded in `agent.py`, `logs.py`, or `cli.py`.
- **L1:** Single JSON Lines log file (`logs/copilot.jsonl` by default, or `log_path` passed).
- **L2:** Every line contains `time` (ISO), `level` (`INFO`, `WARNING`, `ERROR`), `event`, and `thread_id` (when in a chat).
- **L3:** Events: `message_in`, `message_out`, `tool_call`, `approval`, `guardrail_blocked`, `prompt_leak_blocked`, `chat_flagged`, `error`.
- **L4:** All PII masked via `mask_pii` recursively in strings, dicts, and lists; API keys never logged; `message_in` / `message_out` text truncated to <= 500 chars.
- **L5:** `tool_call` logs `tool`, masked `args`, `ok` (`bool`), and `ms` (`int`/`float` milliseconds).
- **L6:** `approval` logs `tool`, `decision` (`approve`, `reject`, `auto`), and `reason`.
- **L7:** `summarize_logs(path)` returns exact keys: `messages_in`, `messages_out`, `tool_calls`, `tool_errors`, `blocked`, `refunds_approved`, `refunds_rejected`, `errors` (all zeros if missing).
- **L8:** `copilot.cli logs` prints readable summary (L7); `copilot.cli logs --last 20` prints last 20 lines readably.

## 4. Acceptance Criteria
- **R24-a:** Given `build_agent(fake_model, store)`, when inspected, then `TOOL_NAMES == ["get_order", "find_products", "check_refund", "issue_refund", "create_ticket"]` and every tool runs its matching `Store` method with exact parameter names.
- **R25-a:** Given a chat turn invoking the agent, when `fake_model.received_messages` is inspected, then the system message includes the full contents of `data/policies.md` and `store_today()`.
- **R26-a:** Given `thread_id="t1"`, when message 1 mentions `"QB-1005"` and message 2 asks `"And what was in it?"`, then `fake_model` receives message 1's history on message 2; given `thread_id="t2"`, message 1's history is absent.
- **R27-a:** Given `copilot.cli chat`, when user types `new`, a new `thread_id` is generated; when user types `exit`, the CLI terminates cleanly.
- **R28-a:** Given a tool or underlying store method that raises `RuntimeError("db down")`, when the agent calls that tool, then the run does not raise, an `error` / `tool_call` (`ok=False`) event is logged, and the agent returns an apology/fallback message.
- **L1-a & L2-a:** Given `log_event(log_path, "message_in", thread_id="t1", text="hi", chars=2)`, when read back from `log_path`, then one valid JSON line exists with `time`, `level="INFO"`, `event="message_in"`, `thread_id="t1"`, `text="hi"`, `chars=2`.
- **L4-a:** Given `log_event` receives `{"args": {"note": "call 0300-1234567"}, "items": ["a@b.com"]}` and a 600-char `message_in` text, when written to JSONL, then phone and email are replaced with `[PHONE]` and `[EMAIL]` inside nested dicts/lists, and `text` length is <= 500.
- **L5-a:** Given the agent executes `get_order("qb1001")`, when logs are read, then a `tool_call` event exists with `tool="get_order"`, `args`, `ok=True`, and non-negative `ms`.
- **L7-a:** Given a log file with 2 `message_in`, 2 `message_out`, 3 `tool_call` (1 `ok=False`), 1 `guardrail_blocked`, 1 `prompt_leak_blocked`, 1 `approval` (`issue_refund`, `approve`), 1 `approval` (`issue_refund`, `reject`), and 1 `ERROR` event, when `summarize_logs` runs, then it returns `{messages_in: 2, messages_out: 2, tool_calls: 3, tool_errors: 1, blocked: 2, refunds_approved: 1, refunds_rejected: 1, errors: 1}`.
- **L7-b:** Given a non-existent log file path, when `summarize_logs` runs, then all 8 counters equal `0`.
- **L8-a:** Given `copilot.cli logs` and `logs --last 20`, when invoked against a populated JSONL file, then readable summary and tail lines are printed without raw PII.

## 5. Edge Cases & Negative Scenarios
- `log_event` called when parent directory (`logs/`) does not exist yet: directory is created automatically.
- `summarize_logs` encountering a malformed/blank trailing line: handles blank lines gracefully without crashing.
- Two agents built with two separate `Store` instances and separate checkpointers: completely isolated state.

## 6. Not Included
- Input/output guardrails G1–G9 (`feature/03-guardrails` in M3).
- Ticket triage CLI command (`bonus/triage` in M4).

## 7. Dependencies
- M1 (`copilot/store.py`, `copilot/safety.py`).

## 8. Change Log
- v1 (2026-12-18): Initial M2 specification.
