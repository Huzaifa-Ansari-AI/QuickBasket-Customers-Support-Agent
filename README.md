# QuickBasket Support Copilot

AI-powered customer support copilot for **QuickBasket** (Karachi online grocery and home store), built with **LangChain 1.x**, **LangGraph**, **Google Gemini**, **FastAPI**, and a responsive vanilla HTML/CSS/JS console. It answers customer inquiries using real store JSON data, enforces deterministic Python refund rules, masks customer PII, and pauses every refund for human staff approval.

- **Production URL:** https://quickbasket-huzaifa.vercel.app
- **Preview URL (M5):** https://quickbasket-qb77fmq2l-huzaifa-bootcamp.vercel.app

---

## Features

- [x] Project setup (`uv`, Python 3.13, `copilot/config.py`, offline `FakeChatModel`)
- [x] Feature 1: Store tools and privacy (`get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`, `mask_pii`)
- [x] Feature 2: Support chat agent and logs (`create_agent`, JSONL logs, CLI `chat` & `logs`)
- [x] Feature 3: Guardrails and evals (6-layer guardrails & offline eval tests; live `evals/run_evals.py` pending local `.env` key)
- [x] Bonus: Ticket triage (`TicketTriage` structured output, `R19`–`R23`, CLI `triage`)
- [x] Bonus: Client change card (`CC-SELF-2026-01`, `CC-01`–`CC-09` UI/UX, grounding, a11y, validation)
- [x] Bonus: Backend (`FastAPI` `/chat`, `/approve`, `/triage`, `/tickets`, `/refunds`, `/approvals/pending`, `/logs/summary`, `/health`)
- [x] Bonus: Frontend (`public/` Customer Chat & Staff Approval Dashboard)
- [x] Bonus: Tracing (LangSmith env wiring in `copilot/config.py`; live trace capture pending local keys)
- [x] Bonus: GitHub Actions CI (`.github/workflows/ci.yml`, secret-free `uv run pytest`)
- [x] Bonus: Vercel deployment (`vercel.json`, `.vercelignore`, `/tmp/copilot.jsonl` fallback, live verified)

---

## How to Run It (Windows PowerShell)

```powershell
# 1. Install dependencies
uv sync --locked

# 2. Configure local environment (never commit .env)
Copy-Item .env.example .env
# Edit .env and set GOOGLE_API_KEY, MODEL=google_genai:gemini-3.1-flash-lite, STORE_TODAY=2026-12-21

# 3. Verify model connection
uv run python -m copilot.config

# 4. Run CLI chat, logs, or triage
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs --last 20
uv run python -m copilot.cli triage "Order QB-1005 is late"

# 5. Run Web App (FastAPI + Customer Chat & Staff Dashboard)
uv run uvicorn api.main:app --reload
```

---

## How to Run Tests & Evals

```powershell
# Full offline test suite (95 tests using FakeChatModel, zero API keys required)
uv run python -m pytest -v

# Frontend JavaScript syntax check
node --check public/app.js

# Live evaluations (requires GOOGLE_API_KEY in .env; auto-rejects refund interrupts)
uv run python -m evals.run_evals
```

---

## Guardrails (6-Layer Defense)

1. **Pre-Model Input Gate (`G1`–`G4`):** `check_input()` blocks empty, `>1000`-char, and jailbreak inputs before the LLM is called, creating a high-priority ticket after 3 strikes.
2. **Bidirectional PII Masking (`R5`, `G7`):** `PIIMiddleware` + `mask_pii()` redact phone numbers, CNICs, emails, and 16-digit cards across inputs, outputs, store notes, and JSONL logs.
3. **Hardened System Prompt & Canary Guard (`G5`, `G6`):** Treats customer messages and delivery notes as untrusted data; `after_model` blocks any reply leaking `QB-SECRET-7731`.
4. **Execution Limits (`G9`):** `ModelCallLimitMiddleware(run_limit=8)` and `ToolCallLimitMiddleware(tool_name="issue_refund", thread_limit=2)`.
5. **Human-in-the-Loop Approval (`G8`):** `HumanInTheLoopMiddleware` pauses `issue_refund` until staff approve or reject (with a meaningful rejection reason).
6. **Deterministic Python Money Rules (`R7`–`R14`, `G10`):** `Store.check_refund` and `Store.issue_refund` enforce delivery status, item membership, category/reason matrix, 1-day/7-day windows, delivery-fee exclusion, and duplicate-refund prevention in Python.

---

## Eval Scores

- **Offline Test Suite:** **95 / 95 passing** (`tests/test_setup.py`, `test_store.py`, `test_logs.py`, `test_agent.py`, `test_guardrails.py`, `test_triage.py`, `test_api.py`, `test_frontend.py`, `test_tracing.py`, `test_ci.py`, `test_deployment.py`).
- **Live Evals (`evals/run_evals.py`):** Pending local `.env` `GOOGLE_API_KEY` run to generate `evals/results.md` (offline auto-reject safety verified by `test_G12_eval_runner_auto_rejects_and_never_pays`).

---

## Vercel Serverless Notes

- Deployed on Vercel free Hobby tier (`vercel.json` `"framework": "fastapi"` + CDN `public/`).
- By design (no paid external database), `InMemorySaver` checkpointer state, `Store` tickets/refunds, `pending_approvals`, and `/tmp/copilot.jsonl` exist only in single-instance warm memory and do not persist across cold starts or separate instances. See [deployment-guide.md](./specs/10-vercel-deployment/deployment-guide.md).

---

## Made By

**Huzaifa Ansari** — SMIT BootCamp 8.0
