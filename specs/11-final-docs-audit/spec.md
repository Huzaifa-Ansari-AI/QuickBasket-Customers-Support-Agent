# Spec: Milestone M11 — Final README, Audit and Demo Preparation

- Milestone: M11 (`11-final-docs-audit`)
- Branch: `docs/readme`
- Status: IN_PROGRESS (M11-T01..T03 DONE; M11-T04 PR merge pending on GitHub)

## 1. Goal
Synchronize all documentation with the final tested implementation, complete `README.md`, run a full security/secret hygiene audit across the repository, verify a clean-environment `uv sync` + `uv run pytest` run on `main`, and prepare the 5-minute desk demo & rule-to-test-to-code guide.

## 2. User Stories
- As an instructor or portfolio reviewer, I want a clear `README.md` summarizing capabilities, guardrails, eval scores, setup commands, and live deployment URL, plus verified repo hygiene with zero leaked secrets.

## 3. Rules & Requirements
- **DOC-1 (`README.md`):** Fill all sections of `README.md`: What it does, ticked Features checklist (accurate to actual completed/blocked status), run commands (`uv`), test command (`uv run pytest`), guardrail layers summary, eval scores (`evals/results.md`), Vercel deployment URL/caveats, and author section.
- **DOC-2 (Security Hygiene Audit):** Scan repo and Git history for `AIza`, `.env`, `.venv`, `logs/`, `GOOGLE_API_KEY`, `LANGSMITH_API_KEY`, and unmasked PII; confirm zero leaks.
- **DOC-3 (Clean Verification):** Verify `uv sync` and `uv run pytest` pass 100% on `main` (simulating fresh clone).
- **DOC-4 (Demo Guide):** Produce `specs/11-final-docs-audit/demo-guide.md` mapping sample rules from `CLIENT-BRIEF.md` -> test name -> Python code, plus walkthrough for approved/rejected refunds, blocked attacks, and log summary.

## 4. Acceptance Criteria
- **DOC-1a:** `README.md` contains no placeholder lines (`Write 2 or 3 lines`, `Your name`), matches actual completed features, and cites verified eval/test counts.
- **DOC-2a:** Automated secret scan across tracked files finds 0 `AIza` keys, 0 `.env` files, 0 `.venv/` files, 0 `logs/` files.
- **DOC-3a:** `uv run pytest` passes 100% on `main`.
- **DOC-4a:** `specs/11-final-docs-audit/demo-guide.md` exists with accurate file paths, line references, and test names.

## 5. Not Included
- Any new feature code or guardrail modifications.

## 6. Dependencies
- M0–M4, M6–M10 completed (and M5 if unblocked).

## 7. Change Log
- v1 (2026-12-18): Initial M11 specification.
