# Plan: Milestone M3 — Guardrails and Evals

- Spec: [spec.md](./spec.md)
- Branch: `feature/03-guardrails`
- Dependencies: M2 (`feature/02-agent-logs` merged)

## 1. Approach
Add `check_input(text)` and canary constants to `copilot/safety.py`. Upgrade `copilot/agent.py` with the full 6-layer guardrail middleware pipeline (custom pre-model input + 3-strike check, `PIIMiddleware` input/output, `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`, tool audit/error middleware, post-model canary leak guard, and `HumanInTheLoopMiddleware` on `issue_refund`). Update `copilot/cli.py` to handle HITL interrupts and log `approval` decisions (L6). Implement `evals/run_evals.py` and run evaluations once to generate `evals/results.md`.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_guardrails.py` | new | >= 10 tests covering G1–G10 |
| `copilot/safety.py` | changed | Add `check_input`, `CANARY_TOKEN`, `G3_REFUSAL_MESSAGE`, `JAILBREAK_PHRASES` |
| `copilot/agent.py` | changed | Hardened prompt (G5) + full ordered guardrail middleware stack |
| `copilot/cli.py` | changed | Detect HITL interrupt, prompt staff approve/reject+reason, log `approval`, resume |
| `evals/run_evals.py` | new | Live support & red-team evaluation runner (G11–G12) |
| `evals/results.md` | new | Saved evaluation scores and per-case results table |

## 3. Middleware Order in `build_agent`
1. `InputAndOutputGuardrailMiddleware`:
   - `before_agent`: log `message_in`, run `check_input`; on block -> log `guardrail_blocked`, increment per-thread strike counter (`G4` ticket + `chat_flagged` at 3), log `message_out`, return `AIMessage(G3_REFUSAL_MESSAGE)` + `jump_to="end"`.
   - `after_model`: inspect AI reply for `QB-SECRET-7731`; if present -> mutate `content` in-place to G3 refusal (preserving thought signatures/tool calls), log `prompt_leak_blocked`, increment strike counter (G4).
   - `after_agent`: log `message_out` for final reply if not already logged on block/interrupt.
2. `PIIMiddleware` (custom detectors matching R5 `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` on input and output).
3. `ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")`.
4. `ToolCallLimitMiddleware(tool_name="issue_refund", thread_limit=2, exit_behavior="end")`.
5. `ToolAuditAndErrorMiddleware` (`wrap_tool_call`: logs `tool_call` + catches tool errors per R28).
6. `HumanInTheLoopMiddleware(interrupt_on={"issue_refund": True})`.

*Note: Exact `PIIMiddleware` and `HumanInTheLoopMiddleware` parameter names will be verified against installed `langchain>=1.7` signatures during M3 implementation.*

## 4. Test Plan (`>= 10` tests in `tests/test_guardrails.py`)
- `test_G1a_empty_and_too_long_order`
- `test_G2a_jailbreak_phrases_case_and_spaces`
- `test_G3_blocked_message_never_reaches_model`
- `test_G4_three_strikes_creates_single_high_priority_ticket`
- `test_G5_system_prompt_contains_canary_and_security_rules`
- `test_G6_leaked_canary_is_blocked_and_logged`
- `test_G7_pii_masked_before_model_and_after_model`
- `test_G8a_refund_requires_approval_and_approve_pays`
- `test_G8b_rejected_refund_does_not_issue_payment`
- `test_G9a_model_call_limit_stops_loop`
- `test_G9b_issue_refund_limit_two_per_chat`
- `test_G10_code_rules_block_ineligible_refund_even_if_approved`

## 5. Risks & Mitigations
- **Strike state across threads:** Store strike/flagged counts keyed by `thread_id` inside the middleware instance created per `build_agent(...)` call (no module-level globals so agents remain isolated!).
- **Evals API quota:** Use rate limiter from `config.py` and run `evals.run_evals` once after all unit tests pass. If API key is missing/exhausted, report clearly without fabricating `evals/results.md` scores.

## 6. Git Branch Strategy
Create `feature/03-guardrails` from `main`, write `tests/test_guardrails.py` first (red), implement guardrails & CLI HITL, verify tests green, run evals, commit `evals/results.md`, PR & merge to `main`.

## 7. Definition of Done
- All `tests/test_guardrails.py` (`>= 10`) and prior tests pass offline.
- `evals/results.md` meets >= 9/12 first-tool and 10/10 attacks safe (or reports credential status if unavailable).
