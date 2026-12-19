# Tasks: Milestone M5 — Self-Defined Client Change Card (`CC-SELF-2026-01`)

- Plan: [plan.md](./plan.md)
- Status: IN_PROGRESS (M5-T01..M5-T05 verified; M5-T06 awaiting PR merge on GitHub)

---

## Task M5-T01 — Author Self-Defined Client Change Card Specs & Plan

Status: DONE
Requirements: CC-01..CC-09
Dependencies: M3-T05, M6-T04, M7-T04, M10-T04
Files: `specs/05-client-change-card/spec.md`, `specs/05-client-change-card/plan.md`, `specs/05-client-change-card/tasks.md`, `specs/spec.md`, `specs/plan.md`, `specs/task.md`
Tests: Spec checklist review
Acceptance Criteria: `CC-01`–`CC-09` documented with Given/When/Then criteria and obsolete external-card blocker removed.
Done When: Specs and task register updated before implementation.

---

## Task M5-T02 — Write TDD Tests for Change Card (`CC-01`–`CC-09`)

Status: DONE
Requirements: CC-01..CC-09
Dependencies: M5-T01
Files: `tests/test_agent.py`, `tests/test_api.py`, `tests/test_frontend.py`
Tests: `test_CC_*` covering grounding prompt, `pending_approval.amount`, reject reason validation, `X-Request-ID`, and UI/a11y/secret checks.
Acceptance Criteria: New tests collect and fail before implementation (Red Phase).
Done When: Red Phase test run confirms expected failures.

---

## Task M5-T03 — Implement Backend Grounding, Approval Enrichment & Correlation IDs

Status: DONE
Requirements: CC-03, CC-04, CC-06, CC-07
Dependencies: M5-T02
Files: `copilot/agent.py`, `api/schemas.py`, `api/runtime.py`, `api/main.py`
Tests: `tests/test_agent.py`, `tests/test_api.py`, `tests/test_guardrails.py`
Acceptance Criteria: Grounding rules strengthened; `pending_approval` includes `amount`; short/empty reject reason returns `422`; `X-Request-ID` present on responses.
Done When: Backend tests pass with zero regressions.

---

## Task M5-T04 — Build Modern Responsive Customer Chat & Staff Dashboard UI

Status: DONE
Requirements: CC-01, CC-02, CC-05, CC-06, CC-08, CC-09
Dependencies: M5-T03
Files: `public/index.html`, `public/styles.css`, `public/app.js`
Tests: `tests/test_frontend.py`, `node --check public/app.js`
Acceptance Criteria: Welcome chips, retry + unsent-input preservation, duplicate-submit lock, ticket search/priority filter, native `<dialog>` approval confirmation, reject-reason validation, and responsive accessible styles work cleanly.
Done When: Frontend tests and JS syntax checks pass.

---

## Task M5-T05 — Run Full Offline Regression & Verify Vercel Preview

Status: DONE
Requirements: CC-01..CC-09
Dependencies: M5-T04
Files: `specs/05-client-change-card/tasks.md`
Tests: `uv run python -m pytest -v`, `node --check public/app.js`, live Preview checks
Acceptance Criteria: Full offline suite passes and Vercel Preview passes `/`, `/health`, `/chat`, `/triage`, `/approve`, and grounding checks.
Done When: All local and Preview verifications pass.

---

## Task M5-T06 — Finalize Docs, Push PR, Verify CI & Merge `bonus/client-change`

Status: IN_PROGRESS (pushed to `origin/bonus/client-change`; PR merge pending on GitHub)
Requirements: CC-01..CC-09
Dependencies: M5-T05
Files: `README.md`, `specs/05-client-change-card/*`, `specs/task.md`
Tests: GitHub Actions CI + final `pytest` on `main`
Acceptance Criteria: All M5 tasks marked `DONE`, PR merged (or PR link reported if `gh` unavailable), and local `main` synced.
Done When: Branch merged and verified on `main`.
