# Tasks: Milestone M1 — Store Tools and Privacy

- Plan: [plan.md](./plan.md)
- Status: TODO

---

## Task M1-T01 — Write Store and Privacy Test Suite (Red Phase)

Status: TODO
Requirements: R1–R18
Dependencies: M0-T05

Description:
Create `tests/test_store.py` with unit tests covering every acceptance criterion for R1–R18 using real order IDs and SKUs from `data/`, including day 1/2 fresh limits, day 7/8 standard limits, refused refund ID non-consumption, and `QB-1018` / `QB-1025` delivery notes.

Files:
- `tests/test_store.py`

Acceptance Criteria:
- At least 18 test functions named after criterion IDs.
- Tests fail initially before implementation.

Done When:
`uv run pytest tests/test_store.py` collects >= 18 tests and fails only due to missing implementation.

---

## Task M1-T02 — Implement `mask_pii` in `copilot/safety.py`

Status: TODO
Requirements: R3, R4, R5
Dependencies: M1-T01

Description:
Implement `mask_pii(text: str) -> str` in `copilot/safety.py` replacing `[PHONE]`, `[CNIC]`, `[EMAIL]`, and `[CARD]` patterns while preserving order IDs, prices, and normal words.

Files:
- `copilot/safety.py`

Acceptance Criteria:
- All R5 tests pass (`test_R5a*`, `test_R5b*`, `test_R5c*`).

Done When:
All PII masking tests in `tests/test_store.py` pass.

---

## Task M1-T03 — Implement `normalize_order_id`, `Store` Lookup, and Product Search

Status: TODO
Requirements: R1–R4, R6, R18
Dependencies: M1-T02

Description:
Implement `normalize_order_id(text)` and `Store.__init__`, `get_order`, and `find_products` in `copilot/store.py` with phone masking (`0300-*****67`), note PII masking, product enrichment, and per-instance isolation.

Files:
- `copilot/store.py`

Acceptance Criteria:
- Tests for R1–R4 and R6 pass.
- Delivery notes on `QB-1018` and `QB-1025` are masked.

Done When:
Order and product lookup tests pass.

---

## Task M1-T04 — Implement Refunds and Tickets in `copilot/store.py`

Status: TODO
Requirements: R7–R18, G10
Dependencies: M1-T03

Description:
Implement `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, and `list_refunds` in `copilot/store.py` enforcing R7–R18 deterministically in Python.

Files:
- `copilot/store.py`

Acceptance Criteria:
- `issue_refund` re-validates R7–R13 and never consumes an `RF-XXXX` number on refusal.
- All `tests/test_store.py` (`>= 18`) pass.

Done When:
`uv run pytest` passes all setup and store tests.

---

## Task M1-T05 — Manual Verification, Documentation Update & Git Merge

Status: TODO
Requirements: R1–R18
Dependencies: M1-T04

Description:
Execute Part 7 manual verification calls (`QB-1001`, `QB-1018`, `QB-1003`, `QB-1004`, `QB-1002`, `mask_pii`), verify outputs match exactly, update `tasks.md`, `spec.md` (`Done`), and `specs/task.md`, commit, and complete PR/merge on `feature/01-store-tools`.

Files:
- `specs/01-store-tools/spec.md`
- `specs/01-store-tools/tasks.md`
- `specs/task.md`

Done When:
All tests pass on `main` after merging `feature/01-store-tools`.
