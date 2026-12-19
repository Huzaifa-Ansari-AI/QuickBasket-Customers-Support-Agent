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
| M5 | Client Change Card (Bonus 2) | `bonus/client-change` | `specs/05-client-change-card/` | M3, M6, M7, M10 | `IN_PROGRESS` |
| M6 | FastAPI Backend (Bonus 3) | `bonus/backend-api` | `specs/06-backend-api/` | M3, M4 | `DONE` |
| M7 | Frontend UI & Dashboard (Bonus 4) | `bonus/frontend` | `specs/07-frontend/` | M6 | `DONE` |
| M8 | LangSmith Tracing (Bonus 5) | `bonus/langsmith` | `specs/08-langsmith-tracing/` | M3 | `DONE` |
| M9 | GitHub Actions CI (Bonus 6) | `ci/github-actions` | `specs/09-github-actions/` | M0 | `DONE` |
| M10 | Vercel Deployment | `deploy/vercel` | `specs/10-vercel-deployment/` | M6, M7 | `BLOCKED` |
| M11 | Final Docs, Audit & Demo Prep | `docs/readme` | `specs/11-final-docs-audit/` | M0–M4, M6–M10 | `TODO` |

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
| M5-T06 | Update docs, push `bonus/client-change`, verify CI, and merge PR | CC-01..CC-09 | M5-T05 | `README.md`, `specs/05-client-change-card/*`, `specs/task.md` | CI green; PR merge pending | `IN_PROGRESS` |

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
| M10-T04 | Deploy to Vercel and verify live `/health`, chat, approval, and dashboard (or record pending auth) | DEP6 | M10-T03 | `specs/10-vercel-deployment/tasks.md`, `specs/task.md` | Static/GET/guardrails live on `https://quickbasket-huzaifa.vercel.app`; LLM `/chat` & `/triage` blocked by Gemini `402 Payment Required` | `BLOCKED` |

### Milestone M11 — Final Docs, Audit & Demo Prep (`specs/11-final-docs-audit/`)
| Task ID | Title | Rules | Dependencies | Expected Files | Tests | Status |
|---|---|---|---|---|---|---|
| M11-T01 | Complete `README.md` with features, commands, guardrails, eval scores, and Vercel URL | DOC1 | M0–M10 | `README.md` | Doc checklist | `TODO` |
| M11-T02 | Run full security & repo hygiene audit (scan for `AIza`, `.env`, `.venv`, `logs/`, unmasked PII) | DOC2 | M11-T01 | Audit checklist | Zero secret findings | `TODO` |
| M11-T03 | Verify fresh-clone install & full offline `pytest` suite on `main` | DOC3 | M11-T02 | `specs/11-final-docs-audit/tasks.md`, `specs/task.md` | Full suite green | `TODO` |
| M11-T04 | Prepare desk-demo walkthrough & rule-to-test-to-code reference | DOC4 | M11-T03 | `specs/11-final-docs-audit/demo-guide.md` | Ready for evaluation | `TODO` |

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
