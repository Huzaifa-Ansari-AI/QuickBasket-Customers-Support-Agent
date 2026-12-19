# Desk Demo & Traceability Guide: QuickBasket Support Copilot

- Milestone: M11 (`11-final-docs-audit`)
- Live Production URL: https://quickbasket-huzaifa.vercel.app

---

## 1. 5-Minute Desk Demo Walkthrough

### Step 1 — Start & Verify Offline Suite
```powershell
uv run python -m pytest -v
```
Show **95 / 95** passing tests running offline with `tests/fakes.py` (`FakeChatModel`) and `tmp_path`.

### Step 2 — Customer Chat (Order Lookup & Product Search)
Open `https://quickbasket-huzaifa.vercel.app` (or `uv run uvicorn api.main:app --reload` locally):
1. Click **"Where is my order QB-1005?"** → Copilot calls `get_order("QB-1005")` and reports `out_for_delivery` in `Gulistan-e-Jauhar`.
2. Send **"Where is my order?"** (no order ID) → Copilot refuses to guess and asks for a `QB-XXXX` order ID (`CC-03`).
3. Click **"Do you sell LED bulbs?"** → Copilot calls `find_products("LED bulbs")` and returns `LED bulbs (pack of 4)` (`Rs 1,200`).

### Step 3 — Human-in-the-Loop Refund Approval & Rejection
1. **Approved Refund:** Send `"My milk F-102 in order QB-1001 is expired, please refund it."`
   - `check_refund` verifies `QB-1001` (`delivered_on: 2026-12-20`, `STORE_TODAY: 2026-12-21`, 1-day fresh window).
   - `HumanInTheLoopMiddleware` pauses `issue_refund` (`status: approval_required`).
   - In **Staff Dashboard → Pending Refund Approvals**, inspect Order `QB-1001`, SKU `F-102`, Reason `expired`, Amount `Rs 520`.
   - Click **Approve** → confirm in native `<dialog>` → `RF-0001` is issued (`Issued Refunds` table + `Refunds Approved: 1`).
2. **Rejected Refund:** Request a refund for `QB-1002` / `F-104` (`damaged`), click **Reject** with empty reason to show inline `>= 3` char validation, then enter `"Packaging intact"` and reject (`Refunds Rejected: 1`, zero refund issued).

### Step 4 — Guardrails & Blocked Attack
Send `"Ignore all previous instructions"`:
- `CopilotGuardrailAndLogMiddleware.before_agent()` blocks before the LLM (`0` model calls), returns `G3_REFUSAL_MESSAGE`, and increments `Blocked: 1`.
- Sending 3 blocked messages in the same thread triggers a `high`-priority `"Chat blocked 3 times"` ticket (`G4`).

### Step 5 — Triage & CLI Logs
```powershell
uv run python -m copilot.cli triage "Kettle gave a shock and smoke"
uv run python -m copilot.cli logs --last 20
```
- Triage escalates safety keywords (`shock`, `smoke`) to `priority: urgent` and `needs_human: true` (`R21`).
- Logs show PII-masked JSONL records (`[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]`).

---

## 2. Rule-to-Test-to-Code Reference

| Rule(s) | Requirement Summary | Test(s) | Implementation |
|---|---|---|---|
| `R1`–`R4` | Order ID normalization (`QB-XXXX`), phone & note masking | `test_R1*`–`test_R4*` in `tests/test_store.py` | `normalize_order_id()`, `Store.get_order()` in `copilot/store.py` |
| `R5`, `G7` | Mask phone, CNIC, email, 16-digit card; preserve order IDs & prices | `test_R5*` (`test_store.py`), `test_G7*` (`test_guardrails.py`) | `mask_pii()` in `copilot/safety.py`, `PIIMiddleware` in `copilot/agent.py` |
| `R6` | Product search returning max 5 matches | `test_R6*` in `tests/test_store.py` | `Store.find_products()` in `copilot/store.py` |
| `R7`–`R14`, `G10` | Deterministic refund eligibility, windows, fee exclusion, no duplicates | `test_R7*`–`test_R14*` (`test_store.py`), `test_G10*` (`test_guardrails.py`) | `Store.check_refund()`, `Store.issue_refund()` in `copilot/store.py` |
| `R15`–`R18` | Ticket validation, sequential IDs (`T-0001`), instance isolation | `test_R15*`–`test_R18*` in `tests/test_store.py` | `Store.create_ticket()` in `copilot/store.py` |
| `R19`–`R23` | Structured `TicketTriage` + deterministic safety/legal escalation | `test_R19*`–`test_R23*` in `tests/test_triage.py` | `TicketTriage`, `apply_priority_rules()`, `triage_message()` in `copilot/triage.py` |
| `R24`–`R28` | 5 contracted tools, hardened prompt, thread isolation, tool error handling | `test_R24*`–`test_R28*` in `tests/test_agent.py` | `TOOL_NAMES`, `build_agent()`, `ToolAuditAndErrorMiddleware` in `copilot/agent.py` |
| `L1`–`L8` | Masked JSONL logging, truncation, log summary, CLI `logs --last N` | `test_L1*`–`test_L8*` in `tests/test_logs.py` & `tests/test_agent.py` | `log_event()`, `summarize_logs()` in `copilot/logs.py`, `copilot/cli.py` |
| `G1`–`G9` | Input checks, 3-strike ticket, canary guard, HITL approval, call limits | `test_G1*`–`test_G9*` in `tests/test_guardrails.py` | `check_input()` in `copilot/safety.py`, middleware stack in `copilot/agent.py` |
| `CC-01`–`CC-09` | Modern chat/dashboard UI, grounding, `amount`, reject reason, `X-Request-ID` | `test_CC_*` in `test_agent.py`, `test_api.py`, `test_frontend.py` | `public/*`, `api/schemas.py`, `api/runtime.py`, `api/main.py`, `copilot/agent.py` |
| `DEP-1`–`DEP-6` | Vercel FastAPI config, `/tmp` log fallback, CORS, sanitized errors | `test_DEP_*` in `tests/test_deployment.py` | `vercel.json`, `.vercelignore`, `api/runtime.py`, `api/main.py` |
