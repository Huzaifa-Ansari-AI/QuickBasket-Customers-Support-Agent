# Phase 2 Final Audit & Submission Checklist (`P2-M09`)

- **Audit Date:** `2026-12-26`
- **Branch:** `docs/readme-phase-2`
- **Base `main`:** `e7e0497` (PR #17 merged)
- **Overall Status:** `IN_PROGRESS` (offline audit, README, and security scan complete; PR merge for `P2-B06` and live external verifications below remain pending).

---

## 1. Milestone & PR Status

| Milestone | Branch | Status | Notes |
|---|---|---|---|
| `P2-M00` | `change/phase-2` | `DONE` | Merged (PR #7) |
| `P2-M04` | `feature/04-knowledge-base` | `DONE` | Merged (PR #8) |
| `P2-M05` | `feature/05-customer-agent` | `DONE` | Merged (PR #9) |
| `P2-M06` | `feature/06-tickets` | `DONE` | Merged (PR #10) |
| `P2-M07` | `feature/07-web-chat` | `DONE` | Merged (PR #11) |
| `P2-M08` | `feature/08-guardrails-evals` | `DONE` | Merged (PR #12) |
| `P2-B01` | `bonus/phase2-streaming` | `DONE` | Merged (PR #13) |
| `P2-B02` | `bonus/phase2-staff-web` | `DONE` | Merged (PR #14) |
| `P2-B03` | `deploy/phase2-vercel` | `IN_PROGRESS` | Merged (PR #15); Preview `READY` (`quickbasket-4rizotqep-huzaifa-bootcamp.vercel.app`); Production promotion & DB/namespace split pending |
| `P2-B04` | `bonus/phase2-hybrid-search` | `DONE` | Merged (PR #16) |
| `P2-B05` | `bonus/phase2-ticket-sla` | `DONE` | Merged (PR #17) |
| `P2-B06` | `bonus/phase2-langsmith` | `IN_PROGRESS` | Pushed (`ba239eb`); PR not yet opened/merged (`https://github.com/Huzaifa-Ansari-AI/QuickBasket-Customers-Support-Agent/pull/new/bonus/phase2-langsmith`); live trace URLs pending `LANGSMITH_API_KEY` |
| `P2-M09` | `docs/readme-phase-2` | `IN_PROGRESS` | Offline audit & README complete; pending `P2-B06` merge + live checks + Answer Sheet |

---

## 2. Security & Repository Hygiene Audit

- **Tracked sensitive files (`git ls-files`):** Only `.env.example` (zero `.env`, `.env.local`, `.venv/`, `.vercel/`, `logs/`, `db/`, or `qdrant_data/`).
- **Secret pattern scan (`AIza...`, `pcsk_...`, `lsv2_pt_...`, Postgres credentials) across all tracked files:** **0 real secrets found.** The 8 regex matches occur exclusively in unit tests (`test_deployment.py`, `test_knowledge.py`, `test_phase2_deployment.py`, `test_phase2_setup.py`, `test_tracing.py`) using synthetic fake strings or negative assertions.
- **Git history scan (`git log --all -S`):** No real API keys committed; `AIzaSy` hit (`5ef10a5`) and `pcsk_` hits are synthetic test strings/assertions.
- **Frontend secret check (`public/`, `web/`):** Verified by `test_frontend.py`, `test_web_chat.py`, and `test_staff_web.py` (zero keys, zero `innerHTML`, zero localhost URLs).
- **Banned dependency check:** Zero `langchain-community`, zero Qdrant, zero SQLite in production runtime.
- **Untracked local folder:** `04.5-QuickBasket-Phase2/` (contains reference files and `QuickBasket-Phase2-Answer-Sheet.docx`) preserved untouched and excluded from Git/Vercel.

---

## 3. Manual Actions Before Final Submission

1. Open and merge PR for **`bonus/phase2-langsmith`** (`P2-B06`):
   https://github.com/Huzaifa-Ansari-AI/QuickBasket-Customers-Support-Agent/pull/new/bonus/phase2-langsmith
2. In Vercel Project Settings (`huzaifa-bootcamp/quickbasket`):
   - Split `PINECONE_NAMESPACE` (`help-preview` vs `help-prod`) and Neon `DATABASE_URL` / `DATABASE_URL_DIRECT` between Preview and Production.
   - Add `STAFF_PASSWORD` secret for `/customer/staff.html`.
3. Run one-time setup commands against each target environment (`DATABASE_URL_DIRECT` / `PINECONE_NAMESPACE`):
   - `uv run alembic upgrade head`
   - `uv run python -c "from copilot.db.session import init_checkpointer_schema; init_checkpointer_schema()"`
   - `uv run python -m copilot.cli rebuild-index`
4. Run live evaluations & PostgreSQL integration tests:
   - `uv run python -m evals.run_phase2`
   - `uv run python -m evals.run_phase2 --compare-hybrid`
   - `uv run python -m pytest -m integration -v` (against an isolated test Postgres DB, never production Neon)
5. Promote verified deployment to Production (`vercel deploy --prod`) and test live `/`, `/customer/`, `/customer/staff.html`, `/api/health`, `/api/login`, `/api/chat`, and `/api/chat/stream`.
6. Capture 3 fabricated-data LangSmith traces in `specs/phase-2/bonuses/06-langsmith/evidence.md` once `LANGSMITH_API_KEY` is configured.
7. Fill in `04.5-QuickBasket-Phase2/QuickBasket-Phase2-Answer-Sheet.docx` with the final verified live URLs, eval scores, and trace links.
