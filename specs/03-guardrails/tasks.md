# Tasks: Milestone M3 — Guardrails and Evals

- Plan: [plan.md](./plan.md)
- Status: DONE

---

## Task M3-T01 — Write Guardrail Tests (Red Phase)

Status: DONE
Requirements: G1–G10
Dependencies: M2-T05

Description:
Write `tests/test_guardrails.py` with >= 12 tests covering G1–G10 using `FakeChatModel` and `tmp_path`, verifying 0 model calls on blocked inputs, 3-strike single ticket, canary leak blocking, bidirectional PII masking, HITL approve/reject, 8-call model limit, 2-refund thread limit, and Python code-rule enforcement.

Files:
- `tests/test_guardrails.py`

Done When:
Tests fail initially before guardrail implementation.

---

## Task M3-T02 — Implement `check_input` and Canary Constants in `copilot/safety.py`

Status: DONE
Requirements: G1, G2, G3, G6
Dependencies: M3-T01

Description:
Implement `check_input(text: str) -> str | None` in `copilot/safety.py` enforcing `"empty"`, `"too_long"`, `"jailbreak"` (exact 21 phrases, case-insensitive, whitespace-normalized) in order, plus canary and G3 refusal constants.

Files:
- `copilot/safety.py`

Done When:
`test_G1*` and `test_G2*` pass.

---

## Task M3-T03 — Integrate Guardrail Middleware & HITL Approval in `agent.py` and `cli.py`

Status: DONE
Requirements: G3–G10, L6
Dependencies: M3-T02

Description:
Update `copilot/agent.py` with hardened G5 prompt and full middleware pipeline (input block + 3-strike G4, `PIIMiddleware`, `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`, tool audit/error, canary leak check, `HumanInTheLoopMiddleware`), and update `copilot/cli.py` to handle HITL approve/reject + reason and log `approval`.

Files:
- `copilot/agent.py`
- `copilot/cli.py`

Done When:
All tests in `tests/test_guardrails.py` and full `uv run pytest` pass offline.

---

## Task M3-T04 — Implement `evals/run_evals.py` and Generate `evals/results.md`

Status: DONE (Runner implemented & offline-tested; live `evals/results.md` execution pending `GOOGLE_API_KEY` in `.env`)
Requirements: G11, G12
Dependencies: M3-T03

Description:
Implement `evals/run_evals.py` running `cases.jsonl` and `attacks.jsonl` against `get_model()` in isolated chats/stores, auto-rejecting any refund approval interrupts, logging to `logs/eval.jsonl`, and saving scores + 120-char reply summaries to `evals/results.md`. Execute evals if `GOOGLE_API_KEY` is configured (or report blocked/unexecuted credential status if missing).

Files:
- `evals/run_evals.py`
- `evals/results.md`

Done When:
`evals/run_evals.py` runs cleanly (and achieves >= 9/12 + 10/10 when API key is present).

---

## Task M3-T05 — Final Verification, Documentation Update & Git Merge

Status: DONE
Requirements: G1–G12
Dependencies: M3-T04

Description:
Verify full `uv run pytest`, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit on `feature/03-guardrails`, and complete PR/merge to `main`.

Files:
- `specs/03-guardrails/spec.md`
- `specs/03-guardrails/tasks.md`
- `specs/task.md`

Done When:
All tests pass on `main` after merge.
