# Master Task Register: QuickBasket Support Copilot

- Spec: [specs/spec.md](./spec.md)
- Plan: [specs/plan.md](./plan.md)
- Status Values: `TODO` | `IN_PROGRESS` | `BLOCKED` | `DONE`

---

## 1. Milestone Overview

| ID | Milestone | Branch | Spec Folder | Dependencies | Status |
|---|---|---|---|---|---|
| M0 | Project Foundation & Setup | `setup/project` | `specs/00-project-foundation/` | Blueprint | `DONE` |
| M1 | Store Tools & Privacy | `feature/01-store-tools` | `specs/01-store-tools/` | M0 | `DONE` |
| M2 | Support Chat Agent & Logs | `feature/02-agent-logs` | `specs/02-agent-logs/` | M1 | `DONE` |
| M3 | Guardrails & Evals | `feature/03-guardrails` | `specs/03-guardrails/` | M2 | `DONE` |
| M4 | Ticket Triage (Bonus 1) | `bonus/triage` | `specs/04-triage/` | M3 | `DONE` |
| M5 | Client Change Card (Bonus 2) | `bonus/client-change` | `specs/05-client-change-card/` | M3, M6, M7, M10 | `DONE` |
| M6 | FastAPI Backend (Bonus 3) | `bonus/backend-api` | `specs/06-backend-api/` | M3, M4 | `DONE` |
| M7 | Frontend UI & Dashboard (Bonus 4) | `bonus/frontend` | `specs/07-frontend/` | M6 | `DONE` |
| M8 | LangSmith Tracing (Bonus 5) | `bonus/langsmith` | `specs/08-langsmith-tracing/` | M3 | `DONE` |
| M9 | GitHub Actions CI (Bonus 6) | `ci/github-actions` | `specs/09-github-actions/` | M0 | `DONE` |
| M10 | Vercel Deployment | `deploy/vercel` | `specs/10-vercel-deployment/` | M6, M7 | `DONE` |
| M11 | Final Docs, Audit & Demo Prep | `docs/readme` | `specs/11-final-docs-audit/` | M0–M4, M6–M10 | `IN_PROGRESS` |

---

## 2. Detailed Task Register

### Milestone M0 — Project Foundation (`specs/00-project-foundation/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M0-T01 | Provision `uv`, Python 3.13, `pyproject.toml`, `uv.lock`, and package skeleton | S1, S2, S3 | Blueprint | `pyproject.toml`, `uv.lock`, `copilot/__init__.py`, `tests/__init__.py` | `uv run pytest --collect-only` | `DONE` |
| M0-T02 | Write setup unit tests (data load, settings, fake model agent loop) | S6, S7 | M0-T01 | `tests/test_setup.py` | `test_S7a_data_files_load`, `test_S7b_settings_read_from_env`, `test_S7c_fake_model_tool_call_in_agent` | `DONE` |
| M0-T03 | Implement `copilot/config.py` (`get_model()`, `store_today()`, `__main__` smoke check) | S3, S4, S5, R29 | M0-T02 | `copilot/config.py` | `test_S4a_missing_api_key_clear_error`, `test_S7b_settings_read_from_env` | `DONE` |
| M0-T04 | Implement offline `FakeChatModel` in `tests/fakes.py` | S6 | M0-T02 | `tests/fakes.py` | `test_S7c_fake_model_tool_call_in_agent` | `DONE` |
| M0-T05 | Verify M0 tests, `.gitignore` safety, and merge `setup/project` | S1–S7 | M0-T03, M0-T04 | `specs/00-project-foundation/tasks.md`, `specs/task.md` | All `tests/test_setup.py` pass | `DONE` |

### Milestone M1 — Store Tools & Privacy (`specs/01-store-tools/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M1-T01 | Write comprehensive store & privacy tests (`>= 18` tests) | R1–R18 | M0-T05 | `tests/test_store.py` | `test_R1*`..`test_R18*` | `DONE` |
| M1-T02 | Implement `mask_pii(text)` in `copilot/safety.py` | R3, R4, R5 | M1-T01 | `copilot/safety.py` | `test_R5a_phone_formats_masked`, `test_R5b_cnic_email_card_masked`, `test_R5c_order_ids_and_prices_preserved` | `DONE` |
| M1-T03 | Implement `normalize_order_id`, `Store` data loading, `get_order`, and `find_products` | R1–R4, R6, R18 | M1-T02 | `copilot/store.py` | `test_R1*`..`test_R6*` | `DONE` |
| M1-T04 | Implement `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, `list_refunds` | R7–R18 | M1-T03 | `copilot/store.py` | `test_R7*`..`test_R18*` | `DONE` |
| M1-T05 | Run manual verification checks, update spec/tasks, and merge `feature/01-store-tools` | R1–R18 | M1-T04 | `specs/01-store-tools/*`, `specs/task.md` | All `tests/test_store.py` pass | `DONE` |

### Milestone M2 — Support Chat Agent & Logs (`specs/02-agent-logs/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M2-T01 | Write agent and logging tests (`>= 8` combined tests) | R24–R29, L1–L8 | M1-T05 | `tests/test_logs.py`, `tests/test_agent.py` | `test_L1*`..`test_L8*`, `test_R24*`..`test_R28*` | `DONE` |
| M2-T02 | Implement `copilot/logs.py` (`log_event`, `summarize_logs`, recursive masking) | L1–L7 | M2-T01 | `copilot/logs.py` | `test_L1*`..`test_L7*` | `DONE` |
| M2-T03 | Implement `copilot/agent.py` (`TOOL_NAMES`, 5 tools, system prompt, `build_agent`, logging & error middleware) | R24–R29, L1–L5 | M2-T02 | `copilot/agent.py` | `test_R24*`..`test_R28*` | `DONE` |
| M2-T04 | Implement `copilot/cli.py` (`chat`, `logs`, `logs --last N`) | R27, L8 | M2-T03 | `copilot/cli.py` | `test_L8_cli_logs_output` + manual CLI smoke check | `DONE` |
| M2-T05 | Verify tests, update spec/tasks, and merge `feature/02-agent-logs` | R24–R29, L1–L8 | M2-T04 | `specs/02-agent-logs/*`, `specs/task.md` | All tests pass | `DONE` |

### Milestone M3 — Guardrails & Evals (`specs/03-guardrails/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M3-T01 | Write guardrail tests (`>= 10` tests covering G1–G10) | G1–G10 | M2-T05 | `tests/test_guardrails.py` | `test_G1*`..`test_G10*` | `DONE` |
| M3-T02 | Implement `check_input(text)` and canary constants in `copilot/safety.py` | G1, G2, G6 | M3-T01 | `copilot/safety.py` | `test_G1*`, `test_G2*` | `DONE` |
| M3-T03 | Integrate G3–G9 middleware & hardened prompt into `copilot/agent.py` and HITL handling into `copilot/cli.py` | G3–G10, L6 | M3-T02 | `copilot/agent.py`, `copilot/cli.py` | `test_G3*`..`test_G10*` | `DONE` |
| M3-T04 | Implement `evals/run_evals.py` and run evaluations (`cases.jsonl` + `attacks.jsonl`) | G11, G12 | M3-T03 | `evals/run_evals.py`, `evals/results.md` | Support >= 9/12, Attacks 10/10 (live run pending `.env` key) | `DONE` |
| M3-T05 | Verify tests & evals, update spec/tasks, and merge `feature/03-guardrails` | G1–G12 | M3-T04 | `specs/03-guardrails/*`, `specs/task.md` | All tests pass | `DONE` |

### Milestone M4 — Ticket Triage (`specs/04-triage/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M4-T01 | Write ticket triage unit tests (`>= 6` tests) | R19–R23 | M3-T05 | `tests/test_triage.py` | `test_R19*`..`test_R23*` | `DONE` |
| M4-T02 | Implement `TicketTriage`, `apply_priority_rules`, `triage_message` in `copilot/triage.py` | R19–R23 | M4-T01 | `copilot/triage.py` | `test_R19*`..`test_R23*` | `DONE` |
| M4-T03 | Add `triage` command to `copilot/cli.py` and triage score support to `evals/run_evals.py` | R19, G11 | M4-T02 | `copilot/cli.py`, `evals/run_evals.py` | `test_R19_cli_triage` | `DONE` |
| M4-T04 | Verify tests, update spec/tasks, and merge `bonus/triage` | R19–R23 | M4-T03 | `specs/04-triage/*`, `specs/task.md` | All `tests/test_triage.py` pass | `DONE` |

### Milestone M5 — Self-Defined Client Change Card (`specs/05-client-change-card/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M5-T01 | Author self-defined Client Change Card (`CC-01`–`CC-09`) in specs & plan | CC-01..CC-09 | M3, M6, M7, M10 | `specs/05-client-change-card/*`, `specs/spec.md`, `specs/plan.md`, `specs/task.md` | Spec checklist | `DONE` |
| M5-T02 | Write TDD tests for `CC-01`–`CC-09` (grounding, approval amount, reject validation, `X-Request-ID`, UI) | CC-01..CC-09 | M5-T01 | `tests/test_agent.py`, `tests/test_api.py`, `tests/test_frontend.py` | `test_CC_*` | `DONE` |
| M5-T03 | Implement backend grounding prompt, `pending_approval.amount`, reject validation, `X-Request-ID` | CC-03, CC-04, CC-06, CC-07 | M5-T02 | `copilot/agent.py`, `api/schemas.py`, `api/runtime.py`, `api/main.py` | `test_api.py`, `test_agent.py` | `DONE` |
| M5-T04 | Build modern responsive Customer Chat & Staff Dashboard UI (`public/`) | CC-01, CC-02, CC-05, CC-06, CC-08, CC-09 | M5-T03 | `public/index.html`, `public/styles.css`, `public/app.js` | `test_frontend.py`, `node --check` | `DONE` |
| M5-T05 | Run full offline `pytest` suite and verify Vercel Preview deployment | CC-01..CC-09 | M5-T04 | `specs/05-client-change-card/tasks.md` | Full `pytest` + Preview | `DONE` |
| M5-T06 | Update docs, push `bonus/client-change`, verify CI, and merge PR | CC-01..CC-09 | M5-T05 | `README.md`, `specs/05-client-change-card/*`, `specs/task.md` | CI green & merged (`093e990`) | `DONE` |

### Milestone M6 — FastAPI Backend (`specs/06-backend-api/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M6-T01 | Add `fastapi`, `uvicorn`, `httpx` to `pyproject.toml` and write API test suite | Bonus 3 | M3-T05, M4-T04 | `pyproject.toml`, `uv.lock`, `tests/test_api.py` | `test_API_*` | `DONE` |
| M6-T02 | Implement `api/schemas.py` and `api/runtime.py` (isolated runtime, `/tmp` log fallback) | Bonus 3, R18, L1–L7 | M6-T01 | `api/__init__.py`, `api/schemas.py`, `api/runtime.py` | `test_API_isolation` | `DONE` |
| M6-T03 | Implement `api/main.py` endpoints (`/chat`, `/approve`, `/tickets`, `/refunds`, `/logs/summary`, `/triage`, `/health`) | Bonus 3, G1–G10 | M6-T02 | `api/main.py` | All `tests/test_api.py` pass | `DONE` |
| M6-T04 | Verify tests, update spec/tasks, and merge `bonus/backend-api` | Bonus 3 | M6-T03 | `specs/06-backend-api/*`, `specs/task.md` | Full `pytest` green | `DONE` |

### Milestone M7 — Web Frontend (`specs/07-frontend/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M7-T01 | Write frontend integration & static-serving tests (verify no API keys in `public/`) | Bonus 4 | M6-T04 | `tests/test_frontend.py` | `test_UI_served_and_no_secrets` | `DONE` |
| M7-T02 | Build Customer Chat & Staff Dashboard UI (`public/index.html`, `styles.css`, `app.js`) | Bonus 4 | M7-T01 | `public/index.html`, `public/styles.css`, `public/app.js` | Manual & HTTP check | `DONE` |
| M7-T03 | Mount static frontend cleanly in `api/main.py` without breaking API precedence | Bonus 4 | M7-T02 | `api/main.py` | `tests/test_frontend.py`, `tests/test_api.py` | `DONE` |
| M7-T04 | Verify UI flows locally, update spec/tasks, and merge `bonus/frontend` | Bonus 4 | M7-T03 | `specs/07-frontend/*`, `specs/task.md` | Full `pytest` green | `DONE` |

### Milestone M8 — LangSmith Tracing (`specs/08-langsmith-tracing/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M8-T01 | Write tracing configuration tests (verify env wiring without leaking keys or real data) | Bonus 5 | M3-T05 | `tests/test_tracing.py` | `test_LS_env_config_safe` | `DONE` |
| M8-T02 | Configure LangSmith tracing support in `.env.example`, `copilot/config.py`, and tracing docs | Bonus 5 | M8-T01 | `.env.example`, `copilot/config.py` | `tests/test_tracing.py` | `DONE` |
| M8-T03 | Capture blocked-attack and refund-approval trace evidence (when LangSmith key available) | Bonus 5 | M8-T02 | `specs/08-langsmith-tracing/evidence.md` | Evidence recorded or marked pending key | `DONE` |
| M8-T04 | Verify tests, update spec/tasks, and merge `bonus/langsmith` | Bonus 5 | M8-T03 | `specs/08-langsmith-tracing/*`, `specs/task.md` | Full `pytest` green | `DONE` |

### Milestone M9 — GitHub Actions CI (`specs/09-github-actions/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M9-T01 | Author `.github/workflows/ci.yml` (`uv sync` + `uv run pytest` with zero API keys) | S8, Bonus 6 | M0-T05 | `.github/workflows/ci.yml` | YAML syntax & offline pytest check | `DONE` |
| M9-T02 | Validate CI workflow locally / via GitHub push & PR check | S8, Bonus 6 | M9-T01 | `specs/09-github-actions/tasks.md`, `specs/task.md` | CI passes on push/PR (remote push pending) | `DONE` |

### Milestone M10 — Vercel Deployment (`specs/10-vercel-deployment/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M10-T01 | Write deployment readiness tests (serverless log path fallback, CORS, health, entrypoint) | DEP1–DEP6 | M6-T04, M7-T04 | `tests/test_deployment.py` | `test_DEP_*` | `DONE` |
| M10-T02 | Create `vercel.json`, verify `api/main.py` & `public/` CDN compatibility, update `api/runtime.py` | DEP1–DEP5 | M10-T01 | `vercel.json`, `api/runtime.py`, `api/main.py` | `tests/test_deployment.py` | `DONE` |
| M10-T03 | Write Vercel deployment guide & env var reference (explicitly documenting stateless limitations) | DEP4, DEP6 | M10-T02 | `specs/10-vercel-deployment/deployment-guide.md` | Doc review | `DONE` |
| M10-T04 | Deploy to Vercel and verify live `/health`, chat, approval, and dashboard (or record pending auth) | DEP6 | M10-T03 | `specs/10-vercel-deployment/tasks.md`, `specs/task.md` | Live Preview (`quickbasket-2g7m0zxp6-huzaifa-bootcamp.vercel.app`) & Production (`quickbasket-huzaifa.vercel.app`) verified | `DONE` |

### Milestone M11 — Final Docs, Audit & Demo Prep (`specs/11-final-docs-audit/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M11-T01 | Complete `README.md` with features, commands, guardrails, eval scores, and Vercel URL | DOC1 | M0–M10 | `README.md` | Doc checklist | `DONE` |
| M11-T02 | Run full security & repo hygiene audit (scan for `AIza`, `.env`, `.venv`, `logs/`, unmasked PII) | DOC2 | M11-T01 | Audit checklist | Zero secret findings | `DONE` |
| M11-T03 | Verify fresh-clone install & full offline `pytest` suite on `main` | DOC3 | M11-T02 | `specs/11-final-docs-audit/tasks.md`, `specs/task.md` | Full suite green (95/95) | `DONE` |
| M11-T04 | Prepare desk-demo walkthrough & rule-to-test-to-code reference | DOC4 | M11-T03 | `specs/11-final-docs-audit/demo-guide.md` | Ready; PR merge pending | `IN_PROGRESS` |

---

## 3. Requirement Traceability Matrix

| Source Rule | Spec Section | Milestone | Task(s) | Test(s) | Implementation File(s) |
|---|---|---|---|---|---|
| S1–S3 | Spec §3.1 | M0 | M0-T01, M0-T03 | `test_S7a*`, `test_S7b*` | `pyproject.toml`, `uv.lock`, `.env.example` |
| S4–S5, R29 | Spec §3.1, §3.3 | M0 | M0-T03 | `test_S4a*`, `test_S7b*` | `copilot/config.py` |
| S6–S7 | Spec §3.1 | M0 | M0-T02, M0-T04 | `test_S7a*`..`test_S7c*` | `tests/fakes.py`, `tests/test_setup.py` |
| R1–R4 | Spec §3.2 | M1 | M1-T01, M1-T03 | `test_R1*`..`test_R4*` | `copilot/store.py`, `copilot/safety.py` |
| R5 | Spec §3.2 | M1 | M1-T01, M1-T02 | `test_R5*` | `copilot/safety.py` |
| R6 | Spec §3.2 | M1 | M1-T01, M1-T03 | `test_R6*` | `copilot/store.py` |
| R7–R14, G10 | Spec §3.2, §3.4 | M1 | M1-T01, M1-T04 | `test_R7*`..`test_R14*` | `copilot/store.py` |
| R15–R18 | Spec §3.2 | M1 | M1-T01, M1-T04 | `test_R15*`..`test_R18*` | `copilot/store.py` |
| R19–R23 | Spec §3.5 | M4 | M4-T01..M4-T03 | `test_R19*`..`test_R23*` | `copilot/triage.py`, `copilot/cli.py` |
| R24–R29 | Spec §3.3 | M2 | M2-T01, M2-T03, M2-T04 | `test_R24*`..`test_R28*` | `copilot/agent.py`, `copilot/cli.py` |
| L1–L8 | Spec §3.3 | M2 | M2-T01, M2-T02, M2-T04 | `test_L1*`..`test_L8*` | `copilot/logs.py`, `copilot/agent.py`, `copilot/cli.py` |
| G1–G10 | Spec §3.4 | M3 | M3-T01..M3-T03 | `test_G1*`..`test_G10*` | `copilot/safety.py`, `copilot/agent.py`, `copilot/cli.py` |
| G11–G12 | Spec §3.4 | M3 | M3-T04 | `evals/run_evals.py` | `evals/run_evals.py`, `evals/results.md` |
| Bonus 2 (Change Card) | Spec §3.5 | M5 | M5-T01..M5-T04 | Pending Change Card | Pending Change Card (`BLOCKED`) |
| Bonus 3 (FastAPI) | Spec §3.5 | M6 | M6-T01..M6-T03 | `test_API_*` | `api/main.py`, `api/schemas.py`, `api/runtime.py` |
| Bonus 4 (Frontend) | Spec §3.5 | M7 | M7-T01..M7-T03 | `test_UI_*` | `public/index.html`, `public/styles.css`, `public/app.js` |
| Bonus 5 (LangSmith) | Spec §3.5 | M8 | M8-T01..M8-T03 | `test_LS_*` | `copilot/config.py`, `.env.example`, `specs/08-langsmith-tracing/evidence.md` |
| S8 / Bonus 6 (CI) | Spec §3.5 | M9 | M9-T01..M9-T02 | CI workflow run | `.github/workflows/ci.yml` |
| Vercel Deployment | Spec §3.5 | M10 | M10-T01..M10-T04 | `test_DEP_*` | `vercel.json`, `api/runtime.py`, `api/main.py` |
| Final Docs & Audit | Spec §7 | M11 | M11-T01..M11-T04 | Secret scan & fresh-clone test | `README.md`, `specs/11-final-docs-audit/demo-guide.md` |

---

## 4. Phase 2 Master Task Register (Pinecone + Neon PostgreSQL + Vercel)

> Phase 2 milestone IDs are separated from Phase 1 (`M0`–`M11`). Execute via **`Implement next eligible milestone`** or **`Implement P2-M<X>`**.

### Phase 2 Milestone Overview
| ID | Milestone | Branch | Spec Folder | Dependencies | Status |
|---|---|---|---|---|---|
| P2-M00 | Foundation & DB/Vector Setup | `change/phase-2` | `specs/phase-2/00-foundation/` | Phase 1 merged | `DONE` |
| P2-M04 | Help Center Knowledge Base (Pinecone) | `feature/04-knowledge-base` | `specs/04-knowledge-base/` | P2-M00 | `DONE` |
| P2-M05 | Customer Agent, Login & Backend | `feature/05-customer-agent` | `specs/05-customer-agent/` | P2-M04 | `DONE` |
| P2-M06 | Persistent Tickets, Refunds & Staff Desk | `feature/06-tickets` | `specs/06-tickets/` | P2-M05 | `DONE` |
| P2-M07 | Customer Web Chat (`web/`) | `feature/07-web-chat` | `specs/07-web-chat/` | P2-M06 | `DONE` |
| P2-M08 | Guardrails & Phase 2 Evals | `feature/08-guardrails-evals` | `specs/08-guardrails-evals/` | P2-M07 | `DONE` |
| P2-B01 | Bonus 1: Streaming Chat | `bonus/phase2-streaming` | `specs/phase-2/bonuses/01-streaming/` | P2-M08 | `DONE` |
| P2-B02 | Bonus 2: Staff Web Portal | `bonus/phase2-staff-web` | `specs/phase-2/bonuses/02-staff-web/` | P2-M08 | `DONE` |
| P2-B03 | Bonus 3: Vercel Online Deployment | `deploy/phase2-vercel` | `specs/phase-2/bonuses/03-vercel-deployment/` | P2-M08 | `IN_PROGRESS` |
| P2-B04 | Bonus 4: Pinecone Hybrid Search | `bonus/phase2-hybrid-search` | `specs/phase-2/bonuses/04-hybrid-search/` | P2-M08 | `DONE` |
| P2-B05 | Bonus 5: Ticket Response-Time Targets (SLA) | `bonus/phase2-ticket-sla` | `specs/phase-2/bonuses/05-ticket-sla/` | P2-M08 | `DONE` |
| P2-B06 | Bonus 6: LangSmith Tracing | `bonus/phase2-langsmith` | `specs/phase-2/bonuses/06-langsmith/` | P2-M08 | `IN_PROGRESS` |
| P2-M09 | Final Phase 2 Docs, Audit & Submission | `docs/readme-phase-2` | `specs/phase-2/09-final-audit/` | P2-M00..M08, P2-B01..B06 | `TODO` |

### Phase 2 Task Breakdown
| Task ID | Milestone | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|---|
| P2-M00-T01 | P2-M00 | Copy Phase 2 supplied `data/help/`, `data/customers.json`, `evals/` & merge `.env.example` / `.gitignore` | P1, P2, P5 | Phase 1 merged | `data/help/*`, `data/customers.json`, `evals/*_phase2*`, `evals/help_cases.jsonl`, `evals/handover_cases.jsonl`, `.env.example`, `.gitignore` | Asset count checks | `DONE` |
| P2-M00-T02 | P2-M00 | Add Phase 2 deps (`langchain-pinecone`, `pinecone`, `langchain-text-splitters`, `sqlalchemy`, `psycopg[binary,pool]`, `alembic`, `langgraph-checkpoint-postgres`) & fakes | P1, P4, P6, ADR-01..02 | P2-M00-T01 | `pyproject.toml`, `uv.lock`, `tests/fakes.py`, `tests/test_phase2_setup.py` | `test_P2_S*` (>= 3) | `DONE` |
| P2-M00-T03 | P2-M00 | Add `get_embeddings()`, `get_pinecone_index()`, DB URL normalization (`DATABASE_URL`, `DATABASE_URL_DIRECT`/`UNPOOLED`) & `config rag` check | P3, ADR-04..05 | P2-M00-T02 | `copilot/config.py` | `test_P2_S*` (live `config rag` pending Pinecone key) | `DONE` |
| P2-M00-T04 | P2-M00 | Create SQLAlchemy models, Alembic scaffold, initial Neon schema migration & Postgres integration marker | X3, ADR-02..04 | P2-M00-T03 | `copilot/db/*`, `alembic.ini`, `migrations/*`, `pyproject.toml` | Offline DDL + 101/101 offline tests (live DB migration pending Neon URL) | `DONE` |
| P2-M04-T01 | P2-M04 | Write knowledge base unit tests (>= 8 tests covering K1–K8, chunking, dim check, idempotency, cutoff, failure) | K1–K8 | P2-M00 | `tests/test_knowledge.py` | 10 tests (`test_K1*`..`test_K8*`) | `DONE` |
| P2-M04-T02 | P2-M04 | Implement `load_help_pages`, `split_pages`, `build_index`, `HelpSearch` in `copilot/knowledge.py` | K1–K8, ADR-01 | P2-M04-T01 | `copilot/knowledge.py` | All 10 `test_knowledge.py` | `DONE` |
| P2-M04-T03 | P2-M04 | Add `rebuild-index` CLI command and verify idempotency + Pinecone live rebuild (when keyed) | K5 | P2-M04-T02 | `copilot/cli.py` | `test_K5_*` (live rebuild pending Pinecone key) | `DONE` |
| P2-M05-T01 | P2-M05 | Write customer agent, login, session, isolation & API tests (>= 10 tests) | A1–A12 | P2-M04 | `tests/test_customer_agent.py`, `tests/test_customer_api.py` | 11 tests (`test_A1*`..`test_A12*`, `test_X2*`) | `DONE` |
| P2-M05-T02 | P2-M05 | Implement `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, 8 tools & `build_customer_agent` with repository protocols | A3–A7, X1, X5 | P2-M05-T01 | `copilot/customer_agent.py`, `copilot/repositories.py` | All 6 `test_customer_agent.py` | `DONE` |
| P2-M05-T03 | P2-M05 | Implement `copilot/api.py` (`/api/health`, `/api/login`, `/api/logout`, `/api/chat`, `/api/tickets`) with hashed DB sessions & mount into `api/main.py` | A1–A2, A8–A12, ADR-07..08 | P2-M05-T02 | `copilot/api.py`, `api/main.py` | All 5 `test_customer_api.py` | `DONE` |
| P2-M06-T01 | P2-M06 | Write ticket, handover, refund threshold, idempotency & PostgreSQL restart/concurrency tests (>= 12 tests) | T1–T13, X2–X4 | P2-M05 | `tests/test_tickets.py`, `tests/test_postgres_integration.py` | 13 unit + 1 integration test | `DONE` |
| P2-M06-T02 | P2-M06 | Implement `TicketDesk`, `REASONS`, `STATUSES`, `MOVES`, `detect_handover`, `approve_refund_ticket`, `reject_refund_ticket` & Postgres repositories | T1–T10, X2–X4, ADR-02 | P2-M06-T01 | `copilot/tickets.py`, `copilot/db/repositories.py`, `copilot/store.py`, `copilot/repositories.py` | All 13 `test_tickets.py` | `DONE` |
| P2-M06-T03 | P2-M06 | Wire `PostgresSaver` checkpointer + `staff` CLI commands + new log events | T11–T13, ADR-03 | P2-M06-T02 | `copilot/cli.py`, `copilot/api.py` | `test_T11*` (live Postgres pending DB URL) | `DONE` |
| P2-M07-T01 | P2-M07 | Write customer web chat static/security/a11y tests (no secrets, relative `/api/*`, mobile responsive) | W1–W8 | P2-M06 | `tests/test_web_chat.py` | 4 tests (`test_W*`) | `DONE` |
| P2-M07-T02 | P2-M07 | Build responsive Customer Web Chat in `web/` (`index.html`, `styles.css`, `app.js`) | W1–W8 | P2-M07-T01 | `web/index.html`, `web/styles.css`, `web/app.js` | `test_web_chat.py`, `node --check` | `DONE` |
| P2-M07-T03 | P2-M07 | Mount `web/` cleanly at `/customer/` in `api/main.py` without breaking `/` staff UI or `/api/*` | W8, ADR-07 | P2-M07-T02 | `api/main.py` | `test_web_chat.py`, `test_frontend.py` | `DONE` |
| P2-M08-T01 | P2-M08 | Write Phase 2 guardrail tests (>= 10 tests: G13–G18, atomic DB rate limits, lockouts, refund limit) | G13–G18 | P2-M07 | `tests/test_phase2_guardrails.py` | 11 tests (`test_G13*`..`test_G18*`) | `DONE` |
| P2-M08-T02 | P2-M08 | Enforce PostgreSQL-backed G15 (20 msgs/10m), G16 (5 fails/10m lock), G17 (2 refunds/chat) & G13/G14/G18 | G13–G18, ADR-08 | P2-M08-T01 | `copilot/api.py`, `copilot/db/repositories.py`, `copilot/customer_agent.py` | All 11 `test_phase2_guardrails.py` | `DONE` |
| P2-M08-T03 | P2-M08 | Implement `evals/run_phase2.py` and run E1 (`>=17/20`), E2 (`>=9/10`), E3 (`10/10`) → `evals/results_phase2.md` | E1–E3 | P2-M08-T02 | `evals/run_phase2.py`, `evals/results_phase2.md` | `--offline` smoke (live pending keys) | `DONE` |
| P2-B01-T01 | P2-B01 | Implement SSE/streaming `/api/chat/stream` emitting tool progress steps & checked final reply | Bonus 1 | P2-M08 | `copilot/api.py`, `copilot/customer_agent.py`, `web/app.js`, `tests/test_streaming.py` | 9 tests (`test_B01_*`) | `DONE` |
| P2-B02-T01 | P2-B02 | Build password-protected Staff Web Portal (`STAFF_PASSWORD`) for tickets, replies, status & refunds | Bonus 2 | P2-M08 | `copilot/api.py`, `web/staff.html`, `web/staff.js`, `web/styles.css`, `tests/test_staff_web.py` | 8 tests (`test_B02_*`) | `DONE` |
| P2-B03-T01 | P2-B03 | Configure & verify Vercel Preview + Production with Neon, Pinecone, Gemini, and env isolation | Bonus 3, ADR-06..07 | P2-M08 | `api/main.py`, `vercel.json`, `.vercelignore`, `tests/test_phase2_deployment.py`, `specs/phase-2/bonuses/03-vercel-deployment/deployment-notes.md` | 7 offline tests + Preview READY; Prod/split pending | `IN_PROGRESS` |
| P2-B04-T01 | P2-B04 | Implement Pinecone hybrid (dense + sparse) search and compare E1 vs dense-only | Bonus 4 | P2-M08 | `copilot/knowledge.py`, `evals/run_phase2.py`, `evals/results_phase2_hybrid.md`, `tests/test_hybrid_search.py` | 7 tests (`test_B04_*`) + offline E1 compare | `DONE` |
| P2-B05-T01 | P2-B05 | Add UTC SLA `due_at` targets (`1h`/`4h`/`24h`/`48h`) and sort overdue tickets first | Bonus 5 | P2-M08 | `copilot/tickets.py`, `copilot/repositories.py`, `copilot/db/repositories.py`, `copilot/db/models.py`, `copilot/api.py`, `migrations/versions/0002_ticket_sla_index.py`, `tests/test_ticket_sla.py` | 6 tests (`test_B05_*`) | `DONE` |
| P2-B06-T01 | P2-B06 | Configure sanitized LangSmith tracing & record search/handover/blocked-attack trace evidence | Bonus 6 | P2-M08 | `copilot/config.py`, `copilot/customer_agent.py`, `specs/phase-2/bonuses/06-langsmith/evidence.md`, `tests/test_phase2_tracing.py` | 4 tests (`test_B06_*`); live traces pending key | `IN_PROGRESS` |
| P2-M09-T01 | P2-M09 | Update `README.md`, run full secret scan (`AIza`, `PINECONE_API_KEY`, `DATABASE_URL`, tokens), fresh-clone test & Phase 2 answer-sheet checklist | Final Audit | P2-M00..M08, P2-B01..B06 | `README.md`, `specs/phase-2/09-final-audit/*`, `specs/task.md` | Full unit + integration + scan | `TODO` |
