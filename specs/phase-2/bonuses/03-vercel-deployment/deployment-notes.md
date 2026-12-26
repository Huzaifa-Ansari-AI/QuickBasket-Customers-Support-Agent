# Vercel Deployment Notes — QuickBasket Phase 2 (`P2-B03`)

- **Vercel Project:** `huzaifa-bootcamp/quickbasket`
- **Entrypoint:** `api/main.py` (`framework: fastapi`, single FastAPI server)
- **Routes:**
  - Phase 1 Staff UI: `/` (`public/`)
  - Phase 1 Staff API: `/health`, `/chat`, `/approve`, `/triage`, `/tickets`, `/refunds`, `/approvals/pending`, `/logs/summary`
  - Phase 2 Customer UI: `/customer/` (`web/index.html`)
  - Phase 2 Staff Portal UI: `/customer/staff.html` (`web/staff.html`, once `P2-B02` is merged)
  - Phase 2 API: `/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/chat/stream`, `/api/tickets`, `/api/staff/*`

## Runtime Wiring (`api/main.py`)
- `build_phase2_dependencies(...)` wires Neon PostgreSQL repositories (`PostgresSessionRepository`, `PostgresTicketRepository`, `PostgresRefundRepository`, `PostgresRateLimitRepository`) and lazy `PostgresSaver` checkpointer whenever `DATABASE_URL` is configured at runtime (`model is None`).
- `LazyHelpSearch` defers Pinecone and Gemini embedding initialization until the first `search_help` query so cold starts and `/health` stay fast and never crash at import time.
- Alembic migrations and `PostgresSaver.setup()` are **never** executed on cold start or per request.
- `customers.json` and `data/` resolve relative to `api/main.py` (`_DEFAULT_DATA_DIR`), independent of working directory.
- Bundle exclusions in `vercel.json` and `.vercelignore` exclude `tests/`, `specs/`, `evals/`, `migrations/`, `alembic.ini`, `db/`, `qdrant_data/`, and `04.5-QuickBasket-Phase2/` while keeping `data/`, `copilot/`, `public/`, and `web/`.

## Verified Vercel Environment Variable Names (Values Never Printed)
Checked via `vercel env ls` on `2026-12-26`:
- `GOOGLE_API_KEY` (Secret — Preview, Production)
- `MODEL` (Config — Preview, Production)
- `STORE_TODAY` (Secret — Preview, Production)
- `REQUESTS_PER_MINUTE` (Config — Preview, Production)
- `EMBEDDING_MODEL` (Config — Preview, Production)
- `EMBEDDING_DIM` (Config — Preview, Production)
- `PINECONE_API_KEY` (Secret — Preview, Production)
- `PINECONE_INDEX_NAME` (Config — Preview, Production)
- `PINECONE_NAMESPACE` (Config — Preview, Production)
- `MIN_SCORE` (Config — Preview, Production)
- `DATABASE_URL` (Secret — Preview, Production)
- `DATABASE_URL_DIRECT` (Secret — Preview, Production)
- `FRONTEND_ORIGIN` (Config — Preview, Production)
- `MAX_MESSAGES_PER_10_MIN` (Config — Preview, Production)

## Environment Isolation Action Items
1. **Split Preview vs Production data (ADR-06):** Currently `PINECONE_NAMESPACE`, `DATABASE_URL`, and `DATABASE_URL_DIRECT` share both `Preview, Production`. Recommended manual setup in Vercel Project Settings:
   - Preview: `PINECONE_NAMESPACE=help-preview` + Neon Preview branch URLs.
   - Production: `PINECONE_NAMESPACE=help-prod` + Neon Production branch URLs.
2. **Add `STAFF_PASSWORD`:** Not yet listed in `vercel env ls`. Set it as a Secret in Vercel for the `P2-B02` Staff Web Portal (fails closed until set).
3. **One-time controlled schema & index setup (run manually, never in app startup):**
   - `uv run alembic upgrade head` (uses `DATABASE_URL_DIRECT`)
   - `uv run python -c "from copilot.db.session import init_checkpointer_schema; init_checkpointer_schema()"`
   - `uv run python -m copilot.cli rebuild-index` (uses `PINECONE_NAMESPACE`)

## Live Verification Status
- **Preview Deployment ID:** `dpl_5tEDMZUAou14kWPvYrWxCaiTZNDE`
- **Preview URL:** `https://quickbasket-4rizotqep-huzaifa-bootcamp.vercel.app`
- **Build Result:** `READY` (25.3s build; Deployment Protection enabled)
- **Bug Caught & Fixed During Preview Verification:** Initial Preview (`dpl_4BnYUN88nqtZF3kwC3ghzMzPbGfc`) returned `500 ModuleNotFoundError: No module named 'copilot.db'` because unanchored `db/**` in `vercel.json` (and `db/` in `.vercelignore`) excluded `copilot/db/`. Removed `db/**` from `vercel.json`, anchored `/db/` and `/qdrant_data/` in `.vercelignore`, and added a regression test in `tests/test_phase2_deployment.py`.
- **Verified Preview Routes (read-only checks via `vercel curl`):**
  - `GET /health` → `200` `{"status":"ok"}`
  - `GET /api/health` → `200` `{"status":"ok"}`
  - `GET /api/tickets` → `401` `{"detail":"Authentication required."}`
  - `GET /api/staff/tickets` → `401` `{"detail":"Staff authentication required."}`
  - `GET /customer/staff.html` → `200` (`QuickBasket — Staff Portal`)
  - `GET /customer/` → `200` (`QuickBasket — Customer Support Chat`)
  - `GET /` → `200` (`QuickBasket Support Copilot`)
- **Runtime Log Check:** Zero errors, warnings, `phase2_db_init_warning`, or `checkpointer_init_warning` entries on Preview cold start.
- **Pending Manual Verification (before marking `P2-B03` `DONE`):**
  1. Split `PINECONE_NAMESPACE`, `DATABASE_URL`, and `DATABASE_URL_DIRECT` between Preview (`help-preview` + Neon Preview branch) and Production (`help-prod` + Neon Production branch).
  2. Add `STAFF_PASSWORD` secret in Vercel Project Settings.
  3. Confirm one-time Alembic migration, `PostgresSaver.setup()`, and Pinecone `rebuild-index` on target DB/namespace.
  4. Test authenticated `/api/login` → `/api/chat` → `/api/chat/stream` → reload/resume on isolated Preview DB.
  5. Promote to Production (`vercel deploy --prod`) and verify live Production URLs.
  6. Optional account security reminder from Vercel CLI: enable 2FA at `https://vercel.com/account/settings/authentication?setup=authenticator`.
