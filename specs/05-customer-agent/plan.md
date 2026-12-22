# Plan: P2-M05 — Customer Agent, Login and Backend

- Spec: [spec.md](./spec.md) | Branch: `feature/05-customer-agent`

## Approach
1. Define clean repository protocols (`SessionRepository`, `TicketRepository`, `RateLimitRepository`) with in-memory fakes for Feature 5 offline testing (PostgreSQL implementations completed in `P2-M06`).
2. Write >= 10 tests in `tests/test_customer_agent.py` and `tests/test_customer_api.py` first.
3. Implement `copilot/customer_agent.py` using `create_agent(..., context_schema=CustomerContext)` and `ToolRuntime`.
4. Implement `copilot/api.py` and mount its `/api/*` router into `api/main.py` (single Vercel FastAPI app).

## Files
- `copilot/repositories.py`, `copilot/customer_agent.py`, `copilot/api.py`, `api/main.py`
- `tests/test_customer_agent.py`, `tests/test_customer_api.py`
