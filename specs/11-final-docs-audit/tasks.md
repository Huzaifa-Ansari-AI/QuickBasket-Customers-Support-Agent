# Tasks: Milestone M11 — Final README, Audit and Demo Preparation

- Plan: [plan.md](./plan.md)
- Status: IN_PROGRESS (M11-T01..T03 DONE; M11-T04 PR merge pending)

---

## Task M11-T01 — Complete `README.md`

Status: DONE
Requirements: DOC-1
Dependencies: M0–M4, M6–M10

Description:
Populate `README.md` with accurate overview, completed feature checkboxes, setup/run/test commands, 6-layer guardrails summary, actual eval scores, and Vercel deployment link/notes.

Files:
- `README.md`

Done When:
All placeholder text removed and numbers match actual verified outputs.

---

## Task M11-T02 — Security, Privacy & Git Hygiene Audit

Status: DONE
Requirements: DOC-2
Dependencies: M11-T01

Description:
Scan tracked files and Git history for `AIza`, `.env`, `.venv`, `logs/`, and unmasked PII; verify all spec/plan/task statuses match reality.

Files:
- `specs/task.md`

Done When:
Zero secrets or ignored artifacts found.

---

## Task M11-T03 — Fresh-Environment Verification & Demo Guide

Status: DONE
Requirements: DOC-3, DOC-4
Dependencies: M11-T02

Description:
Create `specs/11-final-docs-audit/demo-guide.md` and verify `uv sync` + `uv run pytest` passes 100%.

Files:
- `specs/11-final-docs-audit/demo-guide.md`

Done When:
Demo guide ready and full suite green.

---

## Task M11-T04 — Final Status Update & Merge `docs/readme`

Status: IN_PROGRESS (pushed to `origin/docs/readme`; PR merge pending on GitHub)
Requirements: DOC-1..DOC-4
Dependencies: M11-T03

Description:
Set M11 tasks and spec status to `DONE`, update `specs/task.md`, commit on `docs/readme`, merge to `main`, and re-run `uv run pytest` on `main`.

Files:
- `specs/11-final-docs-audit/spec.md`
- `specs/11-final-docs-audit/tasks.md`
- `specs/task.md`

Done When:
`main` is completely up to date and all tests pass.
