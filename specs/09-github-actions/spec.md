# Spec: Milestone M9 — GitHub Actions CI Testing Workflow (Bonus 6)

- Milestone: M9 (`09-github-actions`)
- Branch: `ci/github-actions`
- Status: Checked

## 1. Goal
Automate running the full offline `pytest` suite on every push and pull request via GitHub Actions with zero API keys or secrets required.

## 2. User Stories
- As a developer and reviewer, I want every push and pull request automatically tested on a clean Linux runner without secrets, so that regressions are caught before merging to `main`.

## 3. Rules & Requirements
- **S8 / CI-1:** `.github/workflows/ci.yml` triggers on `push` and `pull_request` (including `main` and feature branches).
- **CI-2:** Installs `uv` (`astral-sh/setup-uv`), installs dependencies (`uv sync --locked` or `uv sync`), and executes `uv run pytest`.
- **CI-3:** Passes completely with **no** `GOOGLE_API_KEY`, `.env`, or `LANGSMITH_API_KEY` secret configured.

## 4. Acceptance Criteria
- **S8-a:** Given `.github/workflows/ci.yml`, when parsed as YAML, then `on: [push, pull_request]` and `uv run pytest` step are valid and use no secrets.
- **S8-b:** Given an environment with `GOOGLE_API_KEY` unset, when `uv run pytest` runs, then 100% of tests pass.

## 5. Edge Cases & Negative Scenarios
- Fork PRs without repository secrets: CI still succeeds because zero secrets are referenced.
- Windows vs Linux line endings or paths: tests use `pathlib.Path` so Linux Ubuntu runners pass identically.

## 6. Not Included
- Running live-model `evals/run_evals.py` in CI (requires API key and burns quota).

## 7. Dependencies
- M0 (`pyproject.toml`, `uv.lock`); validates all tests added through M0–M8/M10.

## 8. Change Log
- v1 (2026-12-18): Initial M9 specification.
