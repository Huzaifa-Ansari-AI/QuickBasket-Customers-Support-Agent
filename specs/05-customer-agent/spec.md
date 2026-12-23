# Spec: P2-M05 — Customer Agent, Login and Backend

- Milestone: `P2-M05` (`05-customer-agent`)
- Branch: `feature/05-customer-agent`
- Dependencies: `P2-M04`
- Status: DONE

## 1. Rules (`A1`–`A12`, `X1`, `X5`, `ADR-07`–`ADR-08`)
- **A1–A3:** Login with `customer_id` + last 4 phone digits (`data/customers.json`, 25 customers). Identical `401` `"Wrong customer ID or digits."` for unknown ID or wrong digits. High-entropy Bearer token stored SHA-256 hashed in session repository with expiration & revocation. Customer ID comes **exclusively** from `runtime.context.customer_id` via LangChain `ToolRuntime`.
- **A4:** Exactly 8 customer tools: `search_help`, `get_my_orders`, `get_order`, `find_products`, `check_refund`, `request_refund`, `create_ticket`, `check_my_tickets`.
- **A5–A7:** Cite search sources (`From: ...`), say "not found" + offer ticket when missing, English/Urdu/Roman Urdu, thread ID `f"{customer_id}:{chat_id}"`, identical "not found" answer for another customer's order (`A7`).
- **A8–A12:** `GET /api/health`, `POST /api/login`, `POST /api/logout`, `POST /api/chat` (runs `detect_handover()` pre-agent, appends ticket ID/status/"Our team replies within 24 hours."), `GET /api/tickets`. `401` on bad/missing token; CORS restricted to `FRONTEND_ORIGIN`/Vercel hosts; safe apologies on errors; `customer_id` in all logs, never tokens.

## 2. Public Contracts
- `copilot/customer_agent.py`: `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, `build_customer_agent`, `chat_once`.
- `copilot/api.py`: `create_app(model=None, store=None, desk=None, search=None, customers=None, session_repo=None, rate_limit_repo=None, checkpointer=None, log_path="logs/copilot.jsonl", frontend_origin=None, max_messages=None)`.
- Mounted cleanly into `api/main.py` under `/api/*` without breaking Phase 1 routes.
