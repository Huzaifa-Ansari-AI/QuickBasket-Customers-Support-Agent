# Plan: P2-M06 — Persistent Tickets, Handover and Staff Desk (Neon PostgreSQL)

- Spec: [spec.md](./spec.md) | Branch: `feature/06-tickets`

## Approach
1. Write >= 12 unit tests (`tests/test_tickets.py` using fake repository) plus `@pytest.mark.integration` tests (`tests/test_postgres_integration.py` covering restart persistence, `UNIQUE (order_id, sku)` concurrency, and `PostgresSaver` resume).
2. Implement `copilot/tickets.py`, PostgreSQL repositories (`copilot/db/repositories.py`), and optional `repository` injection in `copilot/store.py` (Phase 1 default unchanged).
3. Wire `PostgresSaver` in `copilot/api.py` and add `staff` CLI commands + new log events in `copilot/cli.py`.

## Files
- `copilot/tickets.py`, `copilot/db/repositories.py`, `copilot/store.py`, `copilot/cli.py`, `copilot/api.py`
- `tests/test_tickets.py`, `tests/test_postgres_integration.py`
