# Architecture Decision Records — QuickBasket Phase 2

- Status: Approved Blueprint (`2026-12-22`)
- Scope: Explicit technology migrations and architectural decisions superseding conflicting Qdrant/SQLite references in `04.5-QuickBasket-Phase2/phase2-files/TECH-REQUIREMENTS-PHASE-2.md` and source PDFs.
- Original source PDFs and Markdown briefs remain **unmodified** as reference documents.

---

## ADR-01: Vector Database — Qdrant → Pinecone Serverless

- **Original Requirement:** Qdrant (`langchain-qdrant`, `qdrant-client`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_PATH`, `QDRANT_COLLECTION`).
- **Approved Replacement:** **Pinecone Serverless** (`langchain-pinecone`, `pinecone` SDK, `PINECONE_API_KEY`, `PINECONE_INDEX_NAME=quickbasket-help`, `PINECONE_NAMESPACE`).
- **Rationale:** Serverless managed vector storage with zero idle server pause issues (Qdrant free clusters pause after 1 week idle), native Starter free tier (no credit card, AWS `us-east-1`, 2 GB storage, up to 5 indexes, 100 namespaces/index, 2M WUs/mo, 1M RUs/mo), clean Vercel compatibility without local filesystem lock conflicts (`qdrant_data/`), and sparse/hybrid search support for Bonus 4 (`P2-B04`).
- **Impacted APIs & Components:**
  - `copilot/config.py`: `get_vector_client()` / `get_pinecone_index()` replace Qdrant client creation.
  - `copilot/knowledge.py`: `build_index(index, embeddings, namespace=..., folder="data/help")` and `HelpSearch(index, embeddings, namespace=..., min_score=0.6)` preserve return contract `{"found": bool, "results": [{"text", "source", "file", "score"}], "error": str | None}`.
  - `.env.example`: Replace `QDRANT_*` with `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE`.
- **Testing Change:** Unit tests use an in-memory fake vector-store adapter + `DeterministicFakeEmbedding(size=64)` (zero Pinecone network calls).
- **Security:** Help-center chunks are public content only. Never store customer orders, tickets, PII, or session tokens in Pinecone.
- **Validation Criteria:** Rebuild twice produces identical chunk count with deterministic IDs and stale-chunk cleanup; E1 (`evals/help_cases.jsonl`) achieves `>= 17/20` hits with calibrated `MIN_SCORE`.

---

## ADR-02: Relational Database — SQLite → Neon PostgreSQL

- **Original Requirement:** SQLite (`db/quickbasket.db`, `DB_PATH`, `db_path` parameter on `Store` and `TicketDesk`).
- **Approved Replacement:** **Neon PostgreSQL** (`sqlalchemy>=2.0`, `psycopg[binary,pool]>=3.2`, `alembic`).
- **Rationale:** SQLite files do not persist across Vercel serverless cold starts or separate Function instances. Neon Free requires no credit card (1 GB/project, 100 CU-hours/mo, scale-to-zero, 10 branches, native Vercel integration with Preview branching).
- **Impacted APIs & Components:**
  - `copilot/db/`: SQLAlchemy 2.x models, engine/session factory, Alembic migrations, repository protocol + PostgreSQL & fake in-memory implementations.
  - `copilot/store.py`: `Store(data_dir="data", today=None, repository=None)` preserves Phase 1 offline default (`repository=None` keeps in-memory Phase 1 behavior so all Phase 1 tests pass unchanged).
  - `copilot/tickets.py`: `TicketDesk(repository=...)` preserves every method contract (`create`, `get`, `for_customer`, `open_tickets`, `set_status`, `reply`, `add_note`) and accepts a fake repository for unit tests or a PostgreSQL repository in production.
- **Testing Change:** Unit tests use fake repositories + fake clock; dedicated `@pytest.mark.integration` tests run against a local/CI PostgreSQL service container (never production Neon).
- **Security & Correctness:** Database-level unique constraints prevent duplicate item refunds (`UNIQUE (order_id, sku)`) and duplicate open tickets per customer/order or customer/reason. All critical updates run inside SQL transactions.
- **Validation Criteria:** Data survives process restarts, cold starts, and concurrent requests; duplicate/concurrent refund attempts never pay twice.

---

## ADR-03: LangGraph Conversation Memory — `InMemorySaver` → `PostgresSaver`

- **Original Requirement:** Process-local `InMemorySaver` (Phase 1).
- **Approved Replacement:** `langgraph-checkpoint-postgres` (`PostgresSaver`) for deployed/persistent Phase 2 customer conversations (`InMemorySaver` retained solely for offline unit tests and Phase 1 CLI fallback).
- **Rationale:** Vercel serverless instances do not share RAM; customers resuming a conversation across cold starts or instances require PostgreSQL-backed checkpoints.
- **Connection Requirements:** Official `PostgresSaver` requires `autocommit=True` and `row_factory=dict_row` on `psycopg` 3 connections. Schema creation (`checkpointer.setup()`) executes via controlled setup/migration script — **never** on every customer request.
- **Thread Isolation:** Stable `thread_id = f"{customer_id}:{chat_id}"` derived exclusively from authenticated session identity. Never include raw session tokens in `thread_id`.
- **Validation Criteria:** Two separate app instances pointed at the same PostgreSQL test DB resume the exact same customer thread without leaking across customers or chats.

---

## ADR-04: Connection Pooling & Migration Separation (Neon + Vercel)

- **Decision:** Separate two connection strings:
  - `DATABASE_URL`: Neon **pooled** (`-pooler` hostname) connection for FastAPI runtime requests with bounded SQLAlchemy pool (`pool_pre_ping=True`, small `pool_size` suitable for serverless).
  - `DATABASE_URL_DIRECT`: Neon **direct/unpooled** connection for Alembic migrations, `PostgresSaver.setup()`, and admin tasks.
- **Normalization:** If Vercel's Neon integration supplies `DATABASE_URL_UNPOOLED`, `copilot/config.py` normalizes it automatically as fallback for `DATABASE_URL_DIRECT`.
- **Prohibitions:** Never run Alembic migrations on cold start; never create a new SQLAlchemy `Engine` per request; never depend on session-level Postgres features unsupported by transaction pooling on `DATABASE_URL`.

---

## ADR-05: Embedding Model & Fixed Dimensionality

- **Decision:** Use Google's `gemini-embedding-001` configured with `output_dimensionality=768` (never manual vector truncation, never set `task_type` in LangChain since LangChain handles document vs query task types).
- **Compatibility Note:** `gemini-embedding-001` and `gemini-embedding-2` embedding spaces are incompatible. Changing embedding model or dimension requires a new Pinecone index or versioned namespace (`help-v2`), never mixing vectors in the same namespace.
- **Validation:** `uv run python -m copilot.config rag` verifies actual returned vector length equals `EMBEDDING_DIM` (`768`).

---

## ADR-06: Preview & Production Data Isolation

- **Decision:**
  - **Pinecone:** Separate namespaces per environment via `PINECONE_NAMESPACE` (e.g., `help-prod` vs `help-preview` vs `help-dev`) within `quickbasket-help`. Indexing and retrieval always read the same env var.
  - **Neon:** Separate Neon branches/databases for Preview and Production via Vercel Neon integration. Never point unit tests or CI at Production Neon.

---

## ADR-07: Unified Vercel Project & FastAPI Entrypoint

- **Decision:** Keep the existing Vercel project (`huzaifa-bootcamp/quickbasket`) and `api/main.py` as the single FastAPI deployment entrypoint (`vercel.json` `"framework": "fastapi"`).
- **Routing Strategy:**
  - Phase 1 Staff Copilot UI stays at `/` (`public/`).
  - Phase 1 Staff API endpoints remain unchanged (`/health`, `/chat`, `/approve`, `/triage`, `/tickets`, `/refunds`, `/approvals/pending`, `/logs/summary`).
  - Phase 2 Customer API routes mount under `/api/*` (`GET /api/health`, `POST /api/login`, `POST /api/logout`, `POST /api/chat`, `GET /api/tickets`).
  - Phase 2 Customer Web Chat (`web/`) deploys cleanly under `/customer/` (or promoted CDN path) via FastAPI static mount / Vercel routing without colliding with `/` or `/api/*`.
- **No Conflicting Apps:** `copilot/api.py` defines `create_app(...)` per Phase 2 contract, and `api/main.py` mounts/includes the Phase 2 router cleanly so there is only **one** FastAPI server deployed on Vercel.

---

## ADR-08: Customer Auth, Sessions & Multi-Instance Rate Limits

- **Decision:** Store hashed high-entropy session tokens (`SHA-256` of `secrets.token_urlsafe(32)`), expiration timestamps, and revocation flags in PostgreSQL `sessions` table.
- **Multi-Instance Enforcement:** Store `login_attempts` (G16: 5 failures / 10 min → 10 min lockout), `message_rate_limits` (G15: 20 msgs / 10 min), and `chat_refund_attempts` (G17: max 2 `request_refund` calls per chat) in PostgreSQL with atomic transactional updates — never relying solely on process-local dictionaries.
- **Security:** Identical `401` message for unknown customer ID and wrong last-4 phone digits. Never log raw session tokens.

---

## ADR-09: Refund Rule Separation (`X2`) & Idempotency

- **Decision:**
  - **Phase 1 Staff Copilot:** Every refund still requires `HumanInTheLoopMiddleware` staff approval (`G8` unchanged).
  - **Phase 2 Customer Assistant:** Eligible refund `<= Rs 1,000` is issued automatically; eligible refund `> Rs 1,000` creates a `high`-priority `refund_review` ticket; ineligible refund is refused.
  - **Idempotency:** Enforce `UNIQUE (order_id, sku)` in PostgreSQL `refunds` table + re-validate all R7–R14 rules inside a DB transaction on both auto-refund and staff approval (`approve_refund_ticket`).

---

## Change History
- `2026-12-22`: Initial Phase 2 ADRs (`ADR-01`–`ADR-09`) approved for blueprint branch `docs/phase-2-blueprint`.
