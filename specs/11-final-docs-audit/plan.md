# Plan: Milestone M11 — Final README, Audit and Demo Preparation

- Spec: [spec.md](./spec.md)
- Branch: `docs/readme`
- Dependencies: M0–M4, M6–M10 merged

## 1. Approach
Audit the entire `quickbasket-copilot` repository on branch `docs/readme`: update `README.md` strictly with verified numbers, eval scores, and live URLs; run secret & `.gitignore` scans (`AIza`, `.env`, `.venv`, `logs/`); create `specs/11-final-docs-audit/demo-guide.md`; verify `uv run pytest` on `main` after merging.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `README.md` | changed | Complete project front-page documentation |
| `specs/11-final-docs-audit/demo-guide.md` | new | 5-minute desk demo & rule-to-test-to-code traceability walkthrough |

## 3. Git Branch Strategy
Create `docs/readme` from `main`, perform audit and doc updates, commit, PR & merge to `main`, then re-run `uv run pytest` on `main`.

## 4. Definition of Done
- `README.md` complete and accurate.
- Zero secrets or ignored artifacts tracked in Git.
- Full test suite passes on `main`.
