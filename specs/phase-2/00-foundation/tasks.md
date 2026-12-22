# Tasks: P2-M00 — Phase 2 Foundation and Database/Vector Setup

- Plan: [plan.md](./plan.md)
- Status: TODO

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M00-T01 | Copy Phase 2 data/eval assets & merge `.env.example` / `.gitignore` | P1, P2, P5 | Phase 1 merged | `data/help/*`, `data/customers.json`, `evals/*`, `.env.example`, `.gitignore` | Asset count checks | `TODO` |
| P2-M00-T02 | Add approved packages (`langchain-pinecone`, `pinecone`, `sqlalchemy`, `psycopg[binary,pool]`, `alembic`, `langgraph-checkpoint-postgres`, `langchain-text-splitters`) & fakes | P1, P4, P6 | P2-M00-T01 | `pyproject.toml`, `uv.lock`, `tests/fakes.py`, `tests/test_phase2_setup.py` | `test_P2_S1_assets_present`, `test_P2_S2_fake_embeddings_deterministic`, `test_P2_S3_db_url_normalization` | `TODO` |
| P2-M00-T03 | Implement `get_embeddings()`, `get_pinecone_index()`, DB URL helpers & `config rag` CLI check | P3, ADR-04..05 | P2-M00-T02 | `copilot/config.py` | `test_P2_S4_missing_pinecone_key_clear_error` | `TODO` |
| P2-M00-T04 | Add SQLAlchemy 2.x models, session factory, Alembic config & initial migration | X3, ADR-02..04 | P2-M00-T03 | `copilot/db/*`, `alembic.ini`, `migrations/*`, `pyproject.toml` | Offline metadata/migration compile + Phase 1 regression | `TODO` |
