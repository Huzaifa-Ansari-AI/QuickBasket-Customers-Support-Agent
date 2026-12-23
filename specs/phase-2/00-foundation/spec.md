# Spec: P2-M00 — Phase 2 Foundation and Database/Vector Setup

- Milestone: `P2-M00` (`phase-2/00-foundation`)
- Branch: `change/phase-2`
- Status: DONE (offline foundation complete; live Pinecone/Neon verification pending credentials)

## 1. Goal
Copy supplied Phase 2 assets into the repository, install approved Pinecone & Neon PostgreSQL dependencies, extend `copilot/config.py` and `tests/fakes.py`, and establish the SQLAlchemy 2.x + Alembic PostgreSQL migration scaffold without writing feature logic or breaking Phase 1.

## 2. Requirements (`P1`–`P7`, `ADR-01`–`ADR-05`)
- Copy `data/help/` (20 `.md` files), `data/customers.json` (25 customers), and `evals/` (`help_cases.jsonl`, `handover_cases.jsonl`, `attacks_phase2.jsonl`) from `04.5-QuickBasket-Phase2/phase2-files/` (keep source folder untouched or reference accurately).
- Merge Phase 2 env var names into `.env.example` (`EMBEDDING_MODEL`, `EMBEDDING_DIM`, `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE`, `DATABASE_URL`, `DATABASE_URL_DIRECT`, `MIN_SCORE`, `MAX_MESSAGES_PER_10_MIN`, `FRONTEND_ORIGIN`) and ignore `db/` & `qdrant_data/` in `.gitignore`.
- Add packages to `pyproject.toml` / `uv.lock`: `langchain-pinecone`, `pinecone`, `langchain-text-splitters`, `sqlalchemy>=2.0`, `psycopg[binary,pool]>=3.2`, `alembic`, `langgraph-checkpoint-postgres`. Never add `langchain-community`, `qdrant-client`, or `langchain-qdrant`.
- `copilot/config.py` adds:
  - `get_embeddings()`: `GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, output_dimensionality=EMBEDDING_DIM)` (no `task_type`).
  - `get_pinecone_index()` / `get_vector_client()`: Pinecone client + `quickbasket-help` index validation.
  - `get_database_url()` / `get_direct_database_url()`: normalizes `DATABASE_URL_UNPOOLED` → `DATABASE_URL_DIRECT`.
  - `python -m copilot.config rag`: prints embedding vector length (`768`) and Pinecone connectivity check.
- `tests/fakes.py` adds `fake_embeddings()` (`DeterministicFakeEmbedding(size=64)`), `FakeVectorIndex`, and fake clock helper.
- `copilot/db/`: SQLAlchemy Base, models, pooled engine factory, Alembic `alembic.ini` + initial schema migration (not executed on cold start).

## 3. Acceptance Criteria
- **P1a:** Zero `langchain-community` or Qdrant dependencies in `pyproject.toml`.
- **P2a:** `.env.example` documents all Phase 2 vars with empty secret values.
- **P3a:** `get_embeddings()` and `get_pinecone_index()` raise clear `ValueError` when missing config.
- **P6a:** >= 3 offline setup tests pass (`tests/test_phase2_setup.py`).
- **P7a:** All 95 Phase 1 tests remain green.

## 4. Dependencies
- Phase 1 milestones `M0`–`M11` merged into `main`.
