# Plan: Milestone M5 — Client Change Card (Bonus 2)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/client-change`
- Dependencies: M3 merged + Instructor's Client Change Card (`BLOCKED`)

## 1. Approach
When the user provides the instructor's Client Change Card:
1. Perform impact analysis against `copilot/store.py` (`check_refund`, `issue_refund`), `copilot/agent.py` (system prompt), `tests/test_store.py`, and `tests/test_guardrails.py`.
2. Update `specs/05-client-change-card/spec.md` and `specs/spec.md` first with exact new criteria and Change Log entry.
3. Update affected tests (explaining why old expectations changed), verify red, implement the rule changes in plain Python (`copilot/store.py`), and verify all tests + guardrails pass.

## 2. Expected Files (Subject to Change Card)
| File | Action | Purpose |
|---|---|---|
| `specs/05-client-change-card/spec.md` | update | Record Change Card rules and acceptance criteria |
| `tests/test_store.py` | update | Add/update tests for changed refund rules |
| `copilot/store.py` | update | Implement deterministic refund rule updates |

## 3. Risks & Mitigations
- **Guardrail regression:** Run full `tests/test_guardrails.py` after changes; never relax G1–G10.

## 4. Definition of Done
- Instructor Change Card received, documented, tested, implemented, and merged on `bonus/client-change` with 100% `pytest` pass.
