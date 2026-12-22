# Plan: P2-B05 — Ticket Response-Time Targets (SLA)
- Spec: [spec.md](./spec.md) | Files: `copilot/tickets.py`, `copilot/db/models.py`, `migrations/*`, `tests/test_ticket_sla.py`
1. Write unit tests with fake clock verifying `due_at` calculation and overdue-first sorting.
2. Add Alembic migration for nullable `due_at` UTC column and update `TicketDesk`.
