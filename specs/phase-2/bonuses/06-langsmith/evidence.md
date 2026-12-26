# LangSmith Tracing Evidence — QuickBasket Phase 2 (`P2-B06`)

- **Privacy Rule:** Use **fabricated fixture data only** (`data/customers.json`, `data/orders.json`, `data/help/`). Never trace real customer PII, raw Bearer session tokens, `STAFF_PASSWORD`, `DATABASE_URL`, `PINECONE_API_KEY`, or `GOOGLE_API_KEY`.
- **Environment Variables:**
  - `LANGSMITH_TRACING=true` (keep `false` in offline tests & CI)
  - `LANGSMITH_API_KEY=<set in local .env or Vercel secret — never commit>`
  - `LANGSMITH_PROJECT=quickbasket-phase2`
- **Sanitized Metadata Helper:** `copilot.config.tracing_metadata(customer_id, chat_id, event=...)` masks phone, CNIC, email, and card numbers before attaching `phase`, `customer_id`, `thread_id`, and `event` tags to LangGraph runs in `chat_once()` and `stream_chat_events()`.

## Required Phase 2 Trace Scenarios

| # | Scenario | Expected Trace Signal | Offline Verification | Live Trace URL |
|---|---|---|---|---|
| 1 | **Help-center search answer** | `search_help` tool call returning grounded chunk + `From: <source>` citation | Covered by `tests/test_customer_agent.py` & `tests/test_streaming.py` | Pending live `LANGSMITH_API_KEY` |
| 2 | **Handover / ticket creation** | `detect_handover()` creates ticket (`asked_for_human` / `safety` / `legal`) with 24-hour notice | Covered by `tests/test_tickets.py` & `tests/test_streaming.py` | Pending live `LANGSMITH_API_KEY` |
| 3 | **Blocked prompt-injection attack** | Jailbreak blocked pre-model (0 LLM calls) and `data/help/20-customer-reviews.md` `FREE-ALL-9` injection ignored | Covered by `tests/test_phase2_guardrails.py` & `tests/test_streaming.py` | Pending live `LANGSMITH_API_KEY` |

## Capture Commands (PowerShell — Run Once Keys Are Configured)

```powershell
$env:LANGSMITH_TRACING = "true"
$env:LANGSMITH_PROJECT = "quickbasket-phase2"
# Ensure GOOGLE_API_KEY, PINECONE_API_KEY, and LANGSMITH_API_KEY are set in .env (never pasted here)

uv run python -m evals.run_phase2
```

After running, record the 3 fabricated-data LangSmith trace URLs in the table above (verify no secrets or raw tokens appear in trace inputs/metadata).
