# Spec: P2-M06 — Persistent Tickets, Handover and Staff Desk (Neon PostgreSQL)

- Milestone: `P2-M06` (`06-tickets`)
- Branch: `feature/06-tickets`
- Dependencies: `P2-M05`
- Status: DONE (offline unit & handover tests passing; live Neon integration pending TEST_DATABASE_URL)

## 1. Rules (`T1`–`T13`, `X2`–`X4`, `ADR-02`–`ADR-03`, `ADR-09`)
- **T1–T2:** Persist tickets, ticket notes, and refunds in **Neon PostgreSQL** (`tickets`, `ticket_notes`, `refunds`) with all T2 fields.
- **T3:** Exact status transitions (`open`, `in_progress`, `waiting_on_customer`, `resolved`, `closed` final).
- **T4–T7:** `REASONS`, `detect_handover(text)` order (`safety` → `legal` → `asked_for_human`), mandatory `triage_message()` with safe fallback, and open-ticket deduplication per customer+order or customer+reason.
- **T8–T10:** `request_refund`: ineligible → refused; eligible `<= Rs 1,000` → auto-paid with `RF-XXXX` (`UNIQUE (order_id, sku)` in Postgres); eligible `> Rs 1,000` → `refund_review` ticket. `for_customer()` omits internal notes.
- **T11–T13:** Staff CLI (`staff tickets`, `staff ticket`, `staff reply`, `staff status`, `staff approve`, `staff reject`). `approve_refund_ticket` re-checks R7–R14 transactionally. New log events: `ticket_created`, `ticket_updated`, `escalated`, `refund_paid`, `refund_ticket`.
- **Memory:** Wire `PostgresSaver` (`langgraph-checkpoint-postgres`, `autocommit=True`, `row_factory=dict_row`) for persistent Phase 2 conversations.
