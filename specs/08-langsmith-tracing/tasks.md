# Tasks: Milestone M8 — LangSmith Tracing and Evidence (Bonus 5)

- Plan: [plan.md](./plan.md)
- Status: DONE

---

## Task M8-T01 — Write Tracing Configuration Tests (Red Phase)

Status: DONE
Requirements: LS-1, LS-2
Dependencies: M3-T05

Description:
Create `tests/test_tracing.py` verifying tracing stays disabled when `LANGSMITH_API_KEY` is absent and no tracing keys appear in logs or config errors.

Files:
- `tests/test_tracing.py`

Done When:
Tests collect and fail before tracing helper is added.

---

## Task M8-T02 — Configure LangSmith Support in `.env.example` and `copilot/config.py`

Status: DONE
Requirements: LS-1, LS-2
Dependencies: M8-T01

Description:
Update `.env.example` with `LANGSMITH_PROJECT` and add safe tracing configuration handling in `copilot/config.py`.

Files:
- `.env.example`
- `copilot/config.py`

Done When:
All `tests/test_tracing.py` tests pass offline.

---

## Task M8-T03 — Capture Trace Evidence or Record Pending Status

Status: DONE (Configuration verified; live trace capture pending `LANGSMITH_API_KEY` + `GOOGLE_API_KEY`)
Requirements: LS-3
Dependencies: M8-T02

Description:
If `LANGSMITH_API_KEY` and `GOOGLE_API_KEY` are configured, run one blocked-attack turn and one refund-approval chat and record trace details in `specs/08-langsmith-tracing/evidence.md`; otherwise document exact verification commands and mark trace capture as pending credentials.

Files:
- `specs/08-langsmith-tracing/evidence.md`

Done When:
`evidence.md` is accurate and verified.

---

## Task M8-T04 — Verify Tests, Update Docs & Merge `bonus/langsmith`

Status: DONE
Requirements: Bonus 5
Dependencies: M8-T03

Description:
Run `uv run pytest`, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit on `bonus/langsmith`, and merge to `main`.

Files:
- `specs/08-langsmith-tracing/spec.md`
- `specs/08-langsmith-tracing/tasks.md`
- `specs/task.md`

Done When:
Full `pytest` suite passes on `main` after merge.
