# Tasks: P2-M06 — Persistent Tickets, Handover and Staff Desk (Neon PostgreSQL)

- Plan: [plan.md](./plan.md) | Status: TODO

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M06-T01 | Write >= 12 ticket, handover, refund-threshold & Postgres integration tests (Red Phase) | T1–T13, X2–X4 | P2-M05 | `tests/test_tickets.py`, `tests/test_postgres_integration.py` | `test_T1*`..`test_T13*` | `TODO` |
| P2-M06-T02 | Implement `TicketDesk`, `REASONS`, `STATUSES`, `MOVES`, `detect_handover`, `approve/reject_refund_ticket` & Postgres repos | T1–T10, X2–X4, ADR-02 | P2-M06-T01 | `copilot/tickets.py`, `copilot/db/repositories.py`, `copilot/store.py` | `test_tickets.py` | `TODO` |
| P2-M06-T03 | Wire `PostgresSaver` checkpointer, `staff` CLI commands & new log events | T11–T13, ADR-03 | P2-M06-T02 | `copilot/cli.py`, `copilot/customer_agent.py`, `copilot/api.py` | `test_T11*`, integration tests | `TODO` |
