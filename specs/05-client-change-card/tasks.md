# Tasks: Milestone M5 — Client Change Card (Bonus 2)

- Plan: [plan.md](./plan.md)
- Status: BLOCKED (Awaiting instructor's Client Change Card)

---

## Task M5-T01 — Document Instructor Change Card in Spec

Status: BLOCKED
Requirements: Bonus 2 (Client Change Card)
Dependencies: M3-T05, External Instructor Change Card

Description:
Record the exact instructor Change Card rules, Given/When/Then criteria, and Change Log entry in `specs/05-client-change-card/spec.md`.

Files:
- `specs/05-client-change-card/spec.md`

Done When:
Change Card criteria are documented and verified against the user-provided card.

---

## Task M5-T02 — Update Impacted Tests First (Red Phase)

Status: BLOCKED
Requirements: Bonus 2
Dependencies: M5-T01

Description:
Update existing tests that disagree with the Change Card (recording why in comments/PR) and add tests for new criteria.

Files:
- `tests/test_store.py`
- `tests/test_guardrails.py`

Done When:
Updated tests fail as expected before code modification.

---

## Task M5-T03 — Implement Change Card Rules in Python & Verify Guardrails

Status: BLOCKED
Requirements: Bonus 2, G1–G10
Dependencies: M5-T02

Description:
Update `copilot/store.py` (and prompt/config if specified by the card) and run full `uv run pytest`.

Files:
- `copilot/store.py`

Done When:
All tests and guardrails pass.

---

## Task M5-T04 — Update Statuses & Merge `bonus/client-change`

Status: BLOCKED
Requirements: Bonus 2
Dependencies: M5-T03

Description:
Set M5 tasks and spec status to `DONE`, update `specs/task.md`, commit, and merge `bonus/client-change` to `main`.

Files:
- `specs/05-client-change-card/*`
- `specs/task.md`

Done When:
Merged to `main` with full suite green.
