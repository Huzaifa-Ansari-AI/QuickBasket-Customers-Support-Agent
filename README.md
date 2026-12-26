# QuickBasket Support Copilot (Phase 1 + Phase 2)

AI-powered customer support platform for **QuickBasket** (Karachi online grocery and home store), built with **LangChain 1.x**, **LangGraph**, **Google Gemini**, **Pinecone Serverless**, **Neon PostgreSQL**, **FastAPI**, and responsive vanilla HTML/CSS/JS interfaces.

- **Phase 1 Production URL (Staff Copilot):** https://quickbasket-huzaifa.vercel.app
- **Phase 2 Preview URL (`P2-B03`, Deployment Protection enabled):** https://quickbasket-4rizotqep-huzaifa-bootcamp.vercel.app

---

## Features

### Phase 1 — Staff Support Copilot
- [x] Project setup (`uv`, Python 3.13, `pyproject.toml`, `uv.lock`, `FakeChatModel`)
- [x] Feature 1: Store tools and privacy (`R1`–`R18`, deterministic refund rules, `mask_pii`)
- [x] Feature 2: Support chat agent and JSONL logs (`R24`–`R29`, `L1`–`L8`)
- [x] Feature 3: Guardrails and evals (`G1`–`G12`, HITL approval on every refund)
- [x] Bonus: ticket triage (`R19`–`R23`)
- [x] Bonus: client change card (`CC-SELF-2026-01`)
- [x] Bonus: backend (FastAPI `api/main.py`)
- [x] Bonus: frontend (`public/` mounted at `/`)
- [x] Bonus: LangSmith tracing config (optional, secret-free)
- [x] Bonus: GitHub Actions CI (`.github/workflows/ci.yml`)
- [x] Bonus: Vercel deployment (`https://quickbasket-huzaifa.vercel.app`)

### Phase 2 — Customer-Facing AI Support Platform
- [x] `P2-M00` Foundation: Pinecone Serverless, Neon PostgreSQL, SQLAlchemy 2.x, Psycopg 3, Alembic, `langgraph-checkpoint-postgres`
- [x] `P2-M04` Help-center RAG knowledge base (`data/help/`, `gemini-embedding-001` 768-dim, `rebuild-index` CLI)
- [x] `P2-M05` Customer agent (8 tools, `ToolRuntime` identity, SHA-256 hashed Bearer sessions, `/api/*`)
- [x] `P2-M06` Persistent tickets, handover detection, staff CLI (`copilot.cli staff ...`), split refund policy (`<= Rs 1,000` auto / `> Rs 1,000` review ticket)
- [x] `P2-M07` Responsive customer web chat (`web/index.html`, mounted at `/customer/`)
- [x] `P2-M08` Phase 2 guardrails (`G13`–`G18`) & eval runner (`evals/run_phase2.py`)
- [x] `P2-B01` Streaming SSE chat (`POST /api/chat/stream` with post-check final emission & UI progress)
- [x] `P2-B02` Password-protected Staff Web Portal (`/api/staff/*`, `/customer/staff.html`, `STAFF_PASSWORD`)
- [ ] `P2-B03` Vercel Phase 2 online deployment (Preview `READY` verified; Production promotion & Preview/Prod DB/namespace split pending)
- [x] `P2-B04` Pinecone hybrid search (`dense + sparse/keyword`, `--compare-hybrid`, zero `langchain-community`)
- [x] `P2-B05` Ticket response-time targets / SLA (`urgent` 1h, `high` 4h, `normal` 24h, `low` 48h, overdue-first sorting, Alembic `0002_ticket_sla_index`)
- [ ] `P2-B06` Phase 2 LangSmith tracing (sanitized helper & guide ready on `bonus/phase2-langsmith`; PR merge & live trace URLs pending)

---

## Architecture Summary

| Layer | Technology |
|---|---|
| AI Model & Embeddings | `google_genai:gemini-3.1-flash-lite`, `gemini-embedding-001` (`768` dims) |
| Agent Orchestration | LangChain `>=1.7` (`create_agent`), LangGraph (`PostgresSaver` in prod, `InMemorySaver` offline) |
| Vector Database | Pinecone Serverless (`quickbasket-help`, env-specific `PINECONE_NAMESPACE`) |
| Relational Database | Neon PostgreSQL (`DATABASE_URL` pooled runtime, `DATABASE_URL_DIRECT` / `DATABASE_URL_UNPOOLED` migrations) |
| Backend & UI | Single FastAPI entrypoint (`api/main.py`) serving `/` (`public/`), `/customer/` (`web/`), and `/api/*` |
| Hosting & CI | Vercel (`vercel.json`) + GitHub Actions offline `pytest` |

---

## How to Run (Windows PowerShell)

```powershell
# 1. Install dependencies
uv sync --locked

# 2. Copy env template and fill in your secrets (never commit .env)
Copy-Item .env.example .env

# 3. Verify Gemini & RAG configuration
uv run python -m copilot.config
uv run python -m copilot.config rag

# 4. Run one-time database migrations & LangGraph checkpoint setup (direct URL, never on cold start)
uv run alembic upgrade head
uv run python -c "from copilot.db.session import init_checkpointer_schema; init_checkpointer_schema()"

# 5. Build or rebuild the Pinecone help-center namespace
uv run python -m copilot.cli rebuild-index

# 6. Start the unified FastAPI server locally
uv run uvicorn api.main:app --reload
```

### Useful CLI Commands
- **Phase 1 Staff Copilot:** `uv run python -m copilot.cli chat` | `logs --last 20` | `triage "message"`
- **Phase 2 Staff Desk:** `uv run python -m copilot.cli staff tickets` | `staff ticket T-0001` | `staff reply T-0001 "..."` | `staff status T-0001 resolved` | `staff approve T-0001` | `staff reject T-0001 "reason"`
- **Local URLs:** Staff Copilot `http://127.0.0.1:8000/` · Customer Chat `http://127.0.0.1:8000/customer/` · Staff Portal `http://127.0.0.1:8000/customer/staff.html`

---

## How to Run the Tests

```powershell
# Offline unit & API tests (zero network calls, zero API keys)
uv run python -m pytest -m "not integration" -v

# PostgreSQL integration tests (requires isolated test Postgres URL — never production Neon)
uv run python -m pytest -m integration -v

# Frontend JavaScript syntax checks
node --check web/app.js
node --check web/staff.js
```

---

## Guardrails & Security
- **Input & prompt protection (`G1`–`G6`, `G13`):** Validates length/emptiness, blocks 21 jailbreak phrases before the LLM runs, isolates retrieved `data/help/` chunks as untrusted data (ignoring prompt injections like `20-customer-reviews.md`), and blocks canary leaks (`QB-SECRET-7731`).
- **Privacy & auth (`R5`, `G7`, `G14`, `G18`):** Masks Pakistani phone numbers, CNICs, emails, and cards in logs, replies, and LangSmith metadata; enforces constant-time customer & staff login with SHA-256 hashed Bearer tokens and zero secrets in browser code.
- **Financial & rate-limit safety (`G8`–`G10`, `G15`–`G17`, `X2`):** Phase 1 pauses every refund for staff approval; Phase 2 auto-pays eligible refunds `<= Rs 1,000` and routes `> Rs 1,000` to `refund_review` tickets with DB `UNIQUE (order_id, sku)` idempotency; enforces 20 msgs/10m, 5 failed logins/10m lock, and max 2 `request_refund` calls/chat.

---

## Eval Scores
- **Phase 2 (`evals/results_phase2.md`, `--offline` mode with local stubs):** E1 `0/20` (offline stub) · E2 `10/10` · E3 `10/10`.
- **Phase 2 Hybrid Comparison (`evals/results_phase2_hybrid.md`, `--compare-hybrid --offline --alpha 0.5` with `DeterministicFakeEmbedding` + `FakeVectorIndex`):** Dense-only `4/20` · Hybrid `7/20` (`+3`).
- **Live evals pending API keys:** Run `uv run python -m evals.run_phase2` and `uv run python -m evals.run_phase2 --compare-hybrid` with live `GOOGLE_API_KEY` + `PINECONE_API_KEY` to record real semantic scores.

---

## Made By
Huzaifa Ansari — SMIT Agentic AI BootCamp
- Architecture decisions: [specs/phase-2/architecture-decisions.md](./specs/phase-2/architecture-decisions.md)
- Master task register: [specs/task.md](./specs/task.md)
- Final submission checklist: [specs/phase-2/09-final-audit/submission-checklist.md](./specs/phase-2/09-final-audit/submission-checklist.md)
