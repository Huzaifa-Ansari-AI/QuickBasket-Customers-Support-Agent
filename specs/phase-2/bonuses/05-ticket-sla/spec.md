# Spec: P2-B05 — Ticket Response-Time Targets / SLA (Bonus 5)
- Milestone: `P2-B05` | Branch: `bonus/phase2-ticket-sla` | Depends On: `P2-M08` | Status: TODO
## Goal & Rules
Add UTC response-time target (`due_at`) on tickets: `urgent` = 1h, `high` = 4h, `normal` = 24h, `low` = 48h. Sort overdue tickets first in `desk.open_tickets()` while preserving existing priority and status contracts.
