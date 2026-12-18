# Plan: Milestone M1 — Store Tools and Privacy

- Spec: [spec.md](./spec.md)
- Branch: `feature/01-store-tools`
- Dependencies: M0 (`setup/project` merged)

## 1. Approach
Implement PII masking in `copilot/safety.py` (`mask_pii`) and the pure-Python `Store` domain model in `copilot/store.py` (`normalize_order_id`, `Store`). Write all >= 18 unit tests in `tests/test_store.py` first (covering R1–R18 including boundary days 0/1/2 and 7/8, refused refund ID non-consumption, and `QB-1018` note masking), verify them failing, then implement `safety.py` and `store.py` cleanly until all tests pass.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_store.py` | new | >= 18 unit tests mapped to R1–R18 |
| `copilot/safety.py` | new | `mask_pii(text)` implementing R5 patterns |
| `copilot/store.py` | new | `normalize_order_id`, `Store` class, all order/product/refund/ticket methods |

## 3. Data Shapes
- `Store.__init__(self, data_dir: str | Path = "data", today: str | None = None)`:
  - Loads `orders.json` (25 orders) and `products.json` (20 products) into instance attributes (`_orders_by_id`, `_products_by_sku`).
  - Initializes `_tickets: list[dict]` and `_refunds: list[dict]` and `_refunded_keys: set[tuple[str, str]]` per instance (R18).
  - Resolves `today` as `date.fromisoformat(today or store_today())`.
- Order item enrichment: raw `orders.json` items have `{sku, qty, price}`; `get_order()` enriches from `products.json` to `{sku, name, category, qty, price, line_total}` where `line_total = qty * price`.

## 4. Functions & Methods
| Symbol | Input | Output | Rules |
|---|---|---|---|
| `mask_pii(text)` | `str` | `str` with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` | R4, R5 |
| `normalize_order_id(text)` | `str` | `"QB-1001"` or `None` | R1 |
| `Store.get_order(order_id)` | `str` | Enriched masked dict or `None` | R1–R4 |
| `Store.find_products(query)` | `str` | `list[dict]` (max 5) | R6 |
| `Store.check_refund(order_id, sku, reason)` | `str, str, str` | `{"eligible": bool, "amount": int, "message": str}` | R7–R13 |
| `Store.issue_refund(order_id, sku, reason)` | `str, str, str` | `{"ok": True, "refund_id": "RF-0001", "amount": int}` or `{"ok": False, "error": str}` | R14 |
| `Store.create_ticket(summary, category, priority, order_id=None)` | `str, str, str, str \| None` | `{"ok": True, "ticket_id": "T-0001"}` or `{"ok": False, "error": str}` | R15–R17 |
| `Store.list_tickets()` | — | `list[dict]` | R18 |
| `Store.list_refunds()` | — | `list[dict]` | R18 |

## 5. Test Plan
Tests in `tests/test_store.py` (minimum 18, planned ~26):
- `test_R1a_valid_order_formats`, `test_R1b_invalid_order_ids`
- `test_R2a_get_order_returns_enriched_fields`, `test_R2b_unknown_order_returns_none`
- `test_R3a_phone_number_masked`, `test_R4a_note_phone_masked_QB1018`, `test_R4b_note_email_masked_QB1025`
- `test_R5a_phone_formats_masked`, `test_R5b_cnic_email_card_masked`, `test_R5c_order_ids_and_prices_preserved`
- `test_R6a_find_products_by_name_and_sku`, `test_R6b_find_products_max_five`, `test_R6c_find_products_empty_query`
- `test_R7a_non_delivered_order_refused`, `test_R8a_sku_not_in_order_refused`, `test_R8b_sku_case_insensitive`
- `test_R9a_reason_normalization`, `test_R9b_invalid_reason_refused`
- `test_R10a_category_reason_matrix_refusals`, `test_R10b_electronics_not_working_allowed`
- `test_R11a_fresh_day_1_eligible`, `test_R11b_fresh_day_2_too_late`, `test_R11c_day_7_eligible`, `test_R11d_day_8_is_too_late`
- `test_R12a_delivery_fee_excluded`, `test_R13a_duplicate_refund_refused`
- `test_R14a_refused_refund_uses_no_number`, `test_R15a_ticket_validation`, `test_R16_R17_ticket_creation_sequential`, `test_R18a_store_instance_isolation`

## 6. Risks & Mitigations
- **Regex collisions (R5):** 16-digit card regex could match parts of longer digit runs or fail on `+92` prefixes; use word-boundary-aware patterns and order replacements (`CARD`, `CNIC`, `PHONE`, `EMAIL`) carefully while verifying `QB-1001` and prices like `3020` remain untouched.
- **Mutating loaded data:** Always return copies of order/product dicts so callers cannot mutate `Store` internal state.

## 7. Git Branch Strategy
1. Switch to updated `main`, create `feature/01-store-tools`.
2. Write `tests/test_store.py` (red), then implement `copilot/safety.py` and `copilot/store.py` (green).
3. Run manual verification script matching Part 7 checks.
4. Commit, update task statuses, PR & merge to `main`.

## 8. Definition of Done
- All `tests/test_store.py` (`>= 18`) and `tests/test_setup.py` pass offline.
- Part 7 manual verification checks match expected outputs.
- No AI model imported or called in `store.py` or `safety.py`.
