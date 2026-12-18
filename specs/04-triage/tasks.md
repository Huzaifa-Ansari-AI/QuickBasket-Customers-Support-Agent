# Tasks: Milestone M4 — Ticket Triage (Bonus 1)

- Plan: [plan.md](./plan.md)
- Status: TODO

---

## Task M4-T01 — Write Ticket Triage Tests (Red Phase)

Status: TODO
Requirements: R19–R23
Dependencies: M3-T05

Description:
Create `tests/test_triage.py` with >= 7 tests using `FakeChatModel` scripted `TicketTriage` responses, including `"shocked"` whole-word boundary check, order ID extraction fallback, legal vs urgent priority preservation, and 120-char single-line truncation.

Files:
- `tests/test_triage.py`

Done When:
Tests collect >= 6 cases and fail before `copilot/triage.py` exists.

---

## Task M4-T02 — Implement `copilot/triage.py`

Status: TODO
Requirements: R19–R23
Dependencies: M4-T01

Description:
Implement `TicketTriage`, `apply_priority_rules(triage, text)`, and `triage_message(text, model)` in `copilot/triage.py`.

Files:
- `copilot/triage.py`

Done When:
All `tests/test_triage.py` unit tests pass.

---

## Task M4-T03 — Add `triage` CLI Subcommand and Eval Scoring Support

Status: TODO
Requirements: R19, G11
Dependencies: M4-T02

Description:
Add `triage` command to `copilot/cli.py` and include triage category scoring in `evals/run_evals.py`.

Files:
- `copilot/cli.py`
- `evals/run_evals.py`

Done When:
`test_R19_cli_triage_command` passes and full `uv run pytest` passes.

---

## Task M4-T04 — Final Verification, Documentation Update & Git Merge

Status: TODO
Requirements: R19–R23
Dependencies: M4-T03

Description:
Verify full test suite, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit on `bonus/triage`, and complete PR/merge to `main`.

Files:
- `specs/04-triage/spec.md`
- `specs/04-triage/tasks.md`
- `specs/task.md`

Done When:
All tests pass on `main` after merge.
