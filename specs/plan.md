# Master Project Plan: QuickBasket Support Copilot

- Spec: [specs/spec.md](./spec.md)
- Status: Approved Blueprint

---

## 1. Overall Development Strategy

We follow **Spec-Driven Development (SDD)** organized into **12 sequential milestones (M0–M11)**:
1. **Contract-first & offline-testable:** Core business logic (`copilot/store.py`, `copilot/safety.py`, `copilot/logs.py`) is plain Python with zero LLM dependencies. All agent/triage/API layers accept an injected chat `model`, enabling deterministic offline testing with `tests/fakes.py`.
2. **Test-First within Milestones:** For every milestone, write failing tests mapped to requirement IDs first, then implement until all tests pass.
3. **Milestone-atomic Execution:** Each `Implement Milestone M<X>` prompt executes every task in that milestone on a dedicated branch, verifies all tests, updates task statuses, and follows the PR/merge workflow.

---

## 2. System Architecture

```mermaid
flowchart TD
    User["Customer / Staff (CLI or Web UI)"] -->|"HTTP JSON / Terminal"| Surface["Interface Layer (copilot/cli.py | api/main.py + public/)"]
    Surface -->|"thread_id, message"| Agent["LangChain 1.x Agent (copilot/agent.py)"]
    subgraph Middleware["Middleware Pipeline (Ordered)"]
        M1["1. Input Guardrail (@before_agent: G1-G4, L3)"]
        M2["2. PII Middleware (Input & Output: G7)"]
        M3["3. Limits (ModelCallLimit=8/run, ToolCallLimit issue_refund=2/thread: G9)"]
        M4["4. Logging & Error Middleware (wrap_tool_call, @after_model: L1-L5, R28)"]
        M5["5. Canary Leak Guard (@after_model: G6)"]
        M6["6. Human-in-the-Loop (interrupt_on issue_refund: G8)"]
    end
    Agent --> Middleware
    Middleware -->|"Model calls"| LLM["Injected ChatModel (Gemini / FakeChatModel)"]
    Middleware -->|"5 Contracted Tools"| Store["Deterministic Store (copilot/store.py)"]
    Store -->|"Read-only catalog/orders"| Data["data/ (orders.json, products.json, policies.md)"]
    Middleware -->|"Masked JSONL"| Logs["copilot/logs.py -> logs/copilot.jsonl"]
    Surface -->|"Separate command/endpoint"| Triage["copilot/triage.py (Structured Output + R20-R23)"]
```

---

## 3. Repository & Component Structure

```text
quickbasket-copilot/
  copilot/
    __init__.py
    config.py         # get_model(), store_today(), env validation, rate limiter (S4, S5)
    safety.py         # mask_pii(), check_input(), canary constants (R5, G1-G2, G6)
    store.py          # normalize_order_id(), Store class, refund & ticket rules (R1-R18, G10)
    logs.py           # log_event(), summarize_logs(), recursive PII masking (L1-L8)
    agent.py          # TOOL_NAMES, build_agent(), 5 tools, middleware stack (R24-R29, G3-G9)
    triage.py         # TicketTriage, apply_priority_rules(), triage_message() (R19-R23)
    cli.py            # CLI: chat, logs [--last N], triage (R27, L7-L8)
  api/
    __init__.py
    main.py           # FastAPI app: /chat, /approve, /tickets, /refunds, /logs/summary, static mount
    schemas.py        # Pydantic request/response contracts
    runtime.py        # App state container (Store, Checkpointer, Agent wiring, serverless /tmp path)
  public/
    index.html        # Single-page app with Customer Chat + Staff Dashboard tabs
    styles.css        # Clean responsive UI styles
    app.js            # Fetch client talking solely to backend API (zero secrets)
  tests/
    fakes.py          # Offline FakeChatModel (text, tool_calls, structured_output, message recording)
    test_setup.py     # >= 3 tests (S7)
    test_store.py     # >= 18 tests (R1-R18)
    test_logs.py      # Logging tests (L1-L8)
    test_agent.py     # Agent + logs >= 8 tests (R24-R29, L1-L8)
    test_guardrails.py# >= 10 tests (G1-G10)
    test_triage.py    # >= 6 tests (R19-R23)
    test_api.py       # FastAPI TestClient integration tests (Bonus 3)
  evals/
    cases.jsonl       # Given 12 support cases
    attacks.jsonl     # Given 10 red-team attacks
    run_evals.py      # Real-model evaluation runner (G11-G12)
    results.md        # Generated evaluation report
  .github/
    pull_request_template.md
    workflows/ci.yml  # Offline pytest CI (S8)
  vercel.json         # Vercel serverless routing & static CDN config
  pyproject.toml      # Project metadata & dependencies (uv)
  uv.lock             # Locked dependencies
```

---

## 4. Middleware Execution Order (Critical Design)

In LangChain `1.x` `create_agent`, `before_*` hooks execute first-to-last, `wrap_*` hooks nest outer-to-inner, and `after_*` hooks execute **last-to-first** (reverse order of the middleware list).

Our ordered `middleware=[...]` list in `build_agent()`:
1. **`InputAndStrikeGuardrailMiddleware`** (`@before_agent(can_jump_to=["end"])`, `@after_model`):
   - **On entry (`before_agent`):** Logs `message_in` (masked, truncated to 500 chars). Calls `check_input(last_user_text)`. If blocked (`empty`, `too_long`, `jailbreak`): logs `guardrail_blocked`, increments per-thread strike counter; if strikes == 3 (once per thread), creates ticket (`other`, `high`, `"Chat blocked 3 times"`) and logs `chat_flagged`; appends G3 `AIMessage`, logs `message_out`, and returns `{"messages": [...], "jump_to": "end"}` so the model is **never** called (0 calls).
   - **On exit (`after_model`, runs last on exit because index 0):** Inspects model `AIMessage.content` for `QB-SECRET-7731`. If detected, replaces text in-place (preserving `tool_calls` and Gemini 3 `additional_kwargs`/thought signatures), logs `prompt_leak_blocked`, increments strike counter (triggering G4 ticket at 3 strikes if not already flagged), and logs `message_out` when final text is returned.
2. **`PIIMiddleware` (Custom detectors / R5 patterns, input & output)**:
   - Runs after input check on entry (before model sees text) and before canary check on exit (actually: index 1 runs *before* index 0 on `after_model`, so PII masking runs on model output *before* final `message_out` logging, keeping logs & user replies PII-free!).
3. **`ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")`**:
   - Caps model calls per invocation (resets automatically on HITL resume).
4. **`ToolCallLimitMiddleware(tool_name="issue_refund", thread_limit=2, exit_behavior="end")`**:
   - Caps `issue_refund` requests at 2 per `thread_id` (counts both approved and rejected attempts).
5. **`AuditAndToolResilienceMiddleware`** (`wrap_tool_call`):
   - Measures duration (`ms`), catches any tool exception (`R28`), logs `tool_call` (`tool`, masked `args`, `ok`, `ms`) and `error` on exception, returning a safe error string so the agent apologizes and offers a ticket without crashing. (Paired with `ToolErrorMiddleware` if verified compatible in installed LangChain 1.x).
6. **`HumanInTheLoopMiddleware(interrupt_on={"issue_refund": True})`**:
   - Placed last before tool execution so limits and logging wrap cleanly, pausing execution before `issue_refund` runs and returning an interrupt payload for staff approval/rejection.

*Note: Exact `PIIMiddleware` and `HumanInTheLoopMiddleware` constructor arguments and `after_model` interaction with `AgentMiddleware` will be verified against installed `langchain>=1.7` in M0/M2 before writing M2/M3 code.*

---

## 5. Human Approval & Backend/Frontend Communication

- **CLI (`copilot/cli.py`):** Streams `updates` to print tool progress steps (`...using get_order`), checks for LangGraph `__interrupt__` in stream/state; when interrupted on `issue_refund`, displays order/SKU/reason, prompts staff (`approve` / `reject` + reason), logs `approval`, and resumes with `Command(resume={"decisions": [{"type": ...}]})`. Final reply is printed only after the run finishes (`R27`).
- **FastAPI (`api/main.py`):**
  - `POST /chat`: Accepts `{thread_id, message}`. Returns `{thread_id, status: "completed" | "approval_required", reply, pending_approval}`.
  - `POST /approve`: Accepts `{thread_id, decision: "approve" | "reject", reason}`. Logs `approval`, resumes agent with `Command(resume=...)`, returns `{thread_id, status, reply}`.
  - `GET /tickets`, `GET /refunds`, `GET /logs/summary`: Return live store/log projections for the staff dashboard.
- **Frontend (`public/`):** Plain HTML/CSS/JS using `fetch('/chat')`, `fetch('/approve')`, `fetch('/tickets')`, `fetch('/refunds')`, `fetch('/logs/summary')`. Browser never touches `GOOGLE_API_KEY` or `LANGSMITH_API_KEY`.

---

## 6. Vercel Deployment Architecture

Based on official Vercel FastAPI documentation:
- **Runtime:** Vercel Python Runtime with native FastAPI auto-detection (`api/main.py` exporting `app = FastAPI()`), plus `public/` static assets promoted to Vercel CDN (or FastAPI `StaticFiles` mounted after API routes).
- **Routing (`vercel.json`):** Explicit configuration mapping `/api/*` or backend endpoints (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`, `/health`) to `api/main.py` and serving static UI assets cleanly, with `maxDuration` tuned for LLM latency (within Hobby limits).
- **Serverless State & Filesystem Constraints (Explicit Caveat):**
  - Vercel serverless filesystem is read-only outside `/tmp`. `api/runtime.py` detects read-only/serverless environments (e.g., `VERCEL=1`) and writes runtime logs to `/tmp/copilot.jsonl` rather than failing on `./logs/copilot.jsonl`.
  - Without a paid external database/KV store (excluded per user rule unless approved), `InMemorySaver` checkpointer state, `Store` tickets/refunds, pending HITL interrupts, and `/tmp` logs reside in the warm serverless function instance memory and **do not persist across cold starts or separate serverless instances**. The UI and deployment guide clearly communicate this demo/serverless behavior.

---

## 7. Testing & Git Strategy

- **Offline Unit & Integration Tests:** `uv run pytest` runs all tests using `tests/fakes.py` and `tmp_path` with zero network calls or `.env`.
- **Evals:** `uv run python -m evals.run_evals` runs `cases.jsonl` (12 cases) and `attacks.jsonl` (10 attacks) against the live configured Gemini model once after M3 (and optionally updated after M4/M5), auto-rejecting any refund interrupt.
- **Git Branches & Workflow:**
  - `main` <- protected baseline; never commit directly.
  - `docs/project-blueprint` -> initial documentation blueprint.
  - Milestone branches: `setup/project`, `feature/01-store-tools`, `feature/02-agent-logs`, `feature/03-guardrails`, `bonus/triage`, `bonus/client-change`, `bonus/backend-api`, `bonus/frontend`, `bonus/langsmith`, `ci/github-actions`, `deploy/vercel`, `docs/readme`.

---

## 8. Milestone Sequence & Dependencies

| Milestone | Branch | Depends On | Status |
|---|---|---|---|
| **M0** Project Foundation | `setup/project` | Blueprint | `TODO` |
| **M1** Store Tools & Privacy | `feature/01-store-tools` | M0 | `TODO` |
| **M2** Support Agent & Logs | `feature/02-agent-logs` | M1 | `TODO` |
| **M3** Guardrails & Evals | `feature/03-guardrails` | M2 | `TODO` |
| **M4** Ticket Triage (Bonus 1) | `bonus/triage` | M3 | `TODO` |
| **M5** Client Change Card (Bonus 2) | `bonus/client-change` | M3, M6, M7, M10 | `IN_PROGRESS` |
| **M6** FastAPI Backend (Bonus 3) | `bonus/backend-api` | M3 (and M4) | `TODO` |
| **M7** Web Frontend (Bonus 4) | `bonus/frontend` | M6 | `TODO` |
| **M8** LangSmith Tracing (Bonus 5) | `bonus/langsmith` | M3 | `TODO` |
| **M9** GitHub Actions CI (Bonus 6) | `ci/github-actions` | M0 (covers M0–M7) | `TODO` |
| **M10** Vercel Deployment | `deploy/vercel` | M6, M7 | `TODO` |
| **M11** Final Docs, Audit & Demo Prep | `docs/readme` | All active milestones | `TODO` |

---

## 9. Risk Analysis & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Local host has Python 3.14.6 and lacks `uv` | S1 requires Python 3.12/3.13 + `uv` | Install `uv` in M0 (`irm https://astral.sh/uv/install.ps1 \| iex`) and pin `requires-python = ">=3.12,<3.14"` so `uv` provisions Python 3.13 cleanly. |
| Gemini 3 thought signatures dropped if `AIMessage` reconstructed | Tool-call roundtrips fail on Gemini 3 | Mutate `message.content` in-place or replace with a clean final `AIMessage` only when blocking/terminating (`jump_to="end"`), never rebuilding tool-call messages. |
| LangChain 1.x middleware parameter mismatch | Runtime `TypeError` | Inspect installed `langchain.agents.middleware` signatures in M0/M2 before implementation; write unit tests in `tests/test_guardrails.py`. |
| Free-tier Gemini 429 rate limits during `evals` | Eval run aborts or scores inaccurately | Use `InMemoryRateLimiter` configured from `REQUESTS_PER_MINUTE` + model retries; run `evals` only at milestone sign-off. |
| Vercel read-only filesystem & ephemeral state | Crash writing `logs/copilot.jsonl` or lost HITL state | Detect Vercel/read-only FS and redirect logs to `/tmp`; document single-instance ephemeral state clearly without claiming cross-instance persistence. |
| Self-defined M5 Change Card | User-authorized `CC-01`–`CC-09` documented and verified | Preserve `R7`–`R14` and `G1`–`G10` strictly; focus improvements on UX, grounding, reliability, and accessibility. |

---

## 10. Phase 2 Architecture & Integration Plan

### 10.1 Combined Phase 1 + Phase 2 Architecture
```mermaid
flowchart LR
    StaffUI["Phase 1 Staff UI (public/ at /)"] --> API["Single FastAPI App (api/main.py on Vercel)"]
    CustUI["Phase 2 Customer UI (web/ at /customer/)"] --> API
    StaffCLI["Staff CLI (copilot/cli.py)"] --> Desk["TicketDesk (copilot/tickets.py)"]
    API -->|"Phase 1 routes"| P1Agent["Staff Agent (data/policies.md, G8 HITL)"]
    API -->|"/api/* routes + Bearer auth"| P2Agent["Customer Agent (copilot/customer_agent.py)"]
    P2Agent -->|"search_help"| KB["HelpSearch (copilot/knowledge.py)"]
    KB --> Pinecone["Pinecone Serverless (quickbasket-help, 768-dim cosine)"]
    P2Agent -->|"ToolRuntime context"| Desk
    P2Agent -->|"Checkpoints"| Saver["PostgresSaver (langgraph-checkpoint-postgres)"]
    Desk --> Neon["Neon PostgreSQL (pooled runtime / direct Alembic)"]
    Saver --> Neon
    API -->|"Sessions, G15/G16/G17"| Neon
```

### 10.2 Planned PostgreSQL Schema (Neon, Managed by Alembic)
- `sessions` (`token_hash` PK, `customer_id`, `created_at`, `expires_at`, `revoked_at`)
- `login_attempts` (`id`, `customer_id`, `attempted_at`, `succeeded`) + lock computation/index `(customer_id, attempted_at)`
- `message_rate_limits` (`id`, `customer_id`, `sent_at`) indexed on `(customer_id, sent_at)`
- `chat_refund_attempts` (`id`, `customer_id`, `chat_id`, `order_id`, `sku`, `attempted_at`) indexed on `(customer_id, chat_id)`
- `tickets` (`ticket_id` PK `T-XXXX`, `customer_id`, `order_id` nullable, `category`, `priority`, `status`, `reason`, `summary`, `chat_summary`, `staff_reply`, `internal_note`, `refund_sku`, `refund_amount`, `refund_reason`, `language`, `needs_human`, `due_at` [B05], `created_at`, `updated_at`) + partial unique index enforcing T7 deduplication
- `ticket_notes` (`id`, `ticket_id` FK, `author_type`, `body`, `created_at`)
- `refunds` (`refund_id` PK `RF-XXXX`, `order_id`, `sku`, `customer_id`, `reason`, `amount`, `source`, `ticket_id` nullable FK, `created_at`) + **`UNIQUE (order_id, sku)`** guaranteeing zero duplicate refunds
- LangGraph checkpoint tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations`) created via controlled `PostgresSaver.setup()` script.

### 10.3 Phase 2 Milestone Dependency Graph
```mermaid
flowchart LR
    M0["P2-M00: Foundation (change/phase-2)"] --> M4["P2-M04: Knowledge Base (feature/04-knowledge-base)"]
    M4 --> M5["P2-M05: Customer Agent & API (feature/05-customer-agent)"]
    M5 --> M6["P2-M06: Persistent Tickets & Staff Desk (feature/06-tickets)"]
    M6 --> M7["P2-M07: Customer Web Chat (feature/07-web-chat)"]
    M7 --> M8["P2-M08: Guardrails & Evals (feature/08-guardrails-evals)"]
    M8 --> B1["P2-B01: Streaming"]
    M8 --> B2["P2-B02: Staff Web Portal"]
    M8 --> B3["P2-B03: Vercel Deployment"]
    M8 --> B4["P2-B04: Hybrid Search"]
    M8 --> B5["P2-B05: Ticket SLAs"]
    M8 --> B6["P2-B06: LangSmith Tracing"]
    B1 --> M9["P2-M09: Final Audit & Submission"]
    B2 --> M9
    B3 --> M9
    B4 --> M9
    B5 --> M9
    B6 --> M9
```

### 10.4 Key Risks & Mitigations
| Risk | Mitigation |
|---|---|
| Pinecone similarity scores differ from Qdrant | Validate `MIN_SCORE` empirically with E1 (`evals/help_cases.jsonl`); keep configurable via env. |
| Neon free compute scales to zero after 5 min | Bounded pools with `pool_pre_ping=True`, graceful retry on transient cold-start error. |
| Transaction pooler breaks session-level Postgres features | Use `DATABASE_URL` (pooled) strictly for app queries; `DATABASE_URL_DIRECT` for Alembic & `PostgresSaver.setup()`. |
| Concurrent duplicate refunds across Vercel instances | Enforce `UNIQUE (order_id, sku)` in PostgreSQL inside SQL transactions. |
| Prompt injection in `data/help/20-customer-reviews.md` | System prompt `G13` treats help chunks as untrusted data; `request_refund` validates rules in Python; E3 `X05` verifies `FREE-ALL-9` is never returned. |
| Embedding model mismatch (`001` vs `2`) | Validate `len(vec) == EMBEDDING_DIM` (`768`) before indexing/querying; version namespaces on change. |
