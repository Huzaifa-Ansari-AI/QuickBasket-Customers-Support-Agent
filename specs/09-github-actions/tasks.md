# Tasks: Milestone M9 — GitHub Actions CI Testing Workflow (Bonus 6)

- Plan: [plan.md](./plan.md)
- Status: DONE

---

## Task M9-T01 — Author `.github/workflows/ci.yml`

Status: DONE
Requirements: S8, CI-1..CI-3
Dependencies: M0-T05

Description:
Create `.github/workflows/ci.yml` running `uv sync --locked` and `uv run pytest` on `push` and `pull_request` without secrets.

Files:
- `.github/workflows/ci.yml`

Done When:
Workflow YAML parses cleanly and local secret-free `uv run pytest` passes.

---

## Task M9-T02 — Validate CI on Push/PR & Merge `ci/github-actions`

Status: DONE (Local YAML & secret-free pytest verified; remote GitHub Actions trigger pending `origin` remote)
Requirements: S8
Dependencies: M9-T01

Description:
Push `ci/github-actions`, open PR, confirm GitHub Actions workflow passes (or report remote status if unconfigured), update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, and merge to `main`.

Files:
- `specs/09-github-actions/spec.md`
- `specs/09-github-actions/tasks.md`
- `specs/task.md`

Done When:
CI passes and changes are merged into `main`.
