# Plan: Milestone M9 — GitHub Actions CI Testing Workflow (Bonus 6)

- Spec: [spec.md](./spec.md)
- Branch: `ci/github-actions`
- Dependencies: M0 merged

## 1. Approach
Create `.github/workflows/ci.yml` using `actions/checkout@v4` and `astral-sh/setup-uv@v5` with Python 3.13, running `uv sync --locked` and `uv run pytest -v`. Validate YAML syntax locally and confirm `uv run pytest` passes with empty env vars.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `.github/workflows/ci.yml` | new | Automated `push` / `pull_request` pytest CI workflow |

## 3. Git Branch Strategy
Create `ci/github-actions` from `main`, author and validate workflow, commit, push, open PR to verify live GitHub Actions check if remote is connected, and merge to `main`.

## 4. Definition of Done
- `.github/workflows/ci.yml` is valid and `uv run pytest` passes offline without any API keys.
- Live GitHub Actions run passes (or pending remote push clearly reported if no GitHub remote configured).
