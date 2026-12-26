# Spec: P2-B03 — Vercel Online Deployment (Bonus 3)
- Milestone: `P2-B03` | Branch: `deploy/phase2-vercel` | Depends On: `P2-M08` | Status: IN_PROGRESS
## Goal & Rules
Deploy the unified Phase 1 + Phase 2 FastAPI app (`api/main.py`) + static UIs (`public/` at `/`, `web/` at `/customer/`) to the existing Vercel project (`huzaifa-bootcamp/quickbasket`), connected to **Neon PostgreSQL** (pooled `DATABASE_URL` / direct `DATABASE_URL_DIRECT`), **Pinecone Serverless** (`PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, env-specific `PINECONE_NAMESPACE`), and **Gemini**. Zero secrets in browser code; no destructive migrations or index wipes on deploy.
