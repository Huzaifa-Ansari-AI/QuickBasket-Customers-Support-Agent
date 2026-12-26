# Tasks: P2-B05 — Ticket Response-Time Targets (SLA)
| Task ID | Title | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|
| P2-B05-T01 | Add UTC `due_at` targets (`1h`/`4h`/`24h`/`48h`) and sort overdue tickets first | P2-M08 | `copilot/tickets.py`, `copilot/repositories.py`, `copilot/db/repositories.py`, `copilot/db/models.py`, `copilot/api.py`, `migrations/versions/0002_ticket_sla_index.py`, `tests/test_ticket_sla.py` | 6 tests (`test_B05_*`) | `DONE` |
