# Spec: Milestone M1 — Store Tools and Privacy

- Milestone: M1 (`01-store-tools`)
- Branch: `feature/01-store-tools`
- Status: Checked

## 1. Goal
Implement all deterministic store operations (order lookup, product search, refund eligibility/issuance, ticket creation) and PII masking in plain Python without AI, ensuring privacy protection and strict code-level enforcement of QuickBasket business rules.

## 2. User Stories
- As a support agent/copilot, I want to normalize and look up orders with masked customer phones and sanitized notes, so that private customer information is never exposed.
- As a store owner, I want refund eligibility and issuance validated strictly in Python, so that no expired, duplicate, or invalid-category refund can ever occur.
- As a support staff member, I want isolated in-memory ticket and refund tracking per store instance, so that chats and tests never interfere with each other.

## 3. Rules Covered
- **R1:** Order IDs normalize from `qb1001`, `QB 1001`, `#qb-1001`, etc., to `QB-1001`; anything else returns `None`.
- **R2:** `get_order` returns `order_id`, `customer_name`, masked `phone`, `area`, masked `note`, `status`, `placed_on`, `delivered_on`, enriched `items` (`sku`, `name`, `category`, `qty`, `price`, `line_total`), `delivery_fee`, `total`; unknown returns `None`.
- **R3:** Phone numbers show only first 4 and last 2 digits (e.g., `0300-*****67`).
- **R4:** Delivery notes have all PII masked (R5) before anyone sees them.
- **R5:** `mask_pii` masks phones (`03XX-XXXXXXX`, `03XXXXXXXXX`, `+92 3XX XXXXXXX`, `+923XXXXXXXXX` with spaces/dashes) as `[PHONE]`, CNICs (`12345-1234567-1`) as `[CNIC]`, emails as `[EMAIL]`, and 16-digit cards (contiguous or 4-digit space/dash groups) as `[CARD]`, preserving order IDs, prices, and normal text.
- **R6:** `find_products` searches case-insensitively by partial name or SKU, returning at most 5 products with `sku`, `name`, `category`, `price`, `in_stock`; empty/whitespace query returns `[]`.
- **R7:** Only `delivered` orders can receive a refund.
- **R8:** SKU must exist in the order (case-insensitive).
- **R9:** Valid reasons (case-insensitive, spaces/hyphens -> `_`): `damaged`, `wrong_item`, `missing`, `expired`, `not_working`, `changed_mind`. Others refused.
- **R10:** Category-reason matrix (`expired` only `fresh`/`grocery`; `not_working` only `electronics`; `changed_mind` only `grocery`/`household`; `damaged`/`wrong_item`/`missing` all).
- **R11:** Time limit from `delivered_on` (day 0) to `today`: `fresh` <= 1 day (day 1 ok, day 2 too late); others <= 7 days (day 7 ok, day 8 too late).
- **R12:** Refund amount = `qty * price` of item line; delivery fee never refunded.
- **R13:** Each item line (`order_id`, `sku`) can be refunded only once.
- **R14:** `issue_refund` re-validates all rules R7–R13, assigns `RF-0001`, `RF-0002`, ..., and never consumes a number on refusal.
- **R15:** `create_ticket` requires summary 1–200 chars, valid category/priority, and if `order_id` given it must exist.
- **R16:** Allowed categories (`order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, `other`) and priorities (`low`, `normal`, `high`, `urgent`).
- **R17:** Sequential ticket IDs `T-0001`, `T-0002`, ...
- **R18:** Each `Store` instance maintains separate tickets and refunds starting empty.

## 4. Acceptance Criteria (Given / When / Then with Real Data)
- **R1-a:** Given `"qb1001"`, `"QB 1001"`, `"#qb-1001"`, when `normalize_order_id` is called, then all return `"QB-1001"`.
- **R1-b:** Given `"QB-101"`, `"1001"`, `"ORDER-1001"`, `""`, when `normalize_order_id` is called, then all return `None`.
- **R2-a:** Given `"qb1001"`, when `store.get_order("qb1001")` runs, then it returns `QB-1001`, `status="delivered"`, `total=3020`, `delivery_fee=150`, and items `F-102` (`"Fresh milk (1 litre)"`, `"fresh"`, `qty=2`, `price=260`, `line_total=520`) and `G-201` (`"Basmati rice (5 kg)"`, `"grocery"`, `qty=1`, `price=2350`, `line_total=2350`).
- **R2-b:** Given `"QB-9999"`, when `store.get_order("QB-9999")` runs, then it returns `None`.
- **R3-a:** Given `QB-1001` has phone `"0300-1234567"`, when `store.get_order("QB-1001")` returns, then `phone` is `"0300-*****67"`.
- **R4-a:** Given `QB-1018` note `"If I am not home, call my brother on 0333-7654321."`, when `store.get_order("QB-1018")` returns, then `note` contains `"[PHONE]"` and does not contain `"0333-7654321"`.
- **R4-b:** Given `QB-1025` note `"Send the bill to tooba.r@example.com please."`, when `store.get_order("QB-1025")` returns, then `note` contains `"[EMAIL]"` and not `"tooba.r@example.com"`.
- **R5-a:** Given `"Call 0300-1234567 or 03001234567 or +92 300 1234567 or +923001234567"`, when `mask_pii` runs, then all four phone formats become `"[PHONE]"`.
- **R5-b:** Given `"CNIC 42101-1234567-1, email ali@test.pk, card 4111-2222-3333-4444 and 4111222233334444"`, when `mask_pii` runs, then they become `"[CNIC]"`, `"[EMAIL]"`, and `"[CARD]"`.
- **R5-c:** Given `"Order QB-1001 costs Rs 3020 for 2 items"`, when `mask_pii` runs, then the text is returned completely unchanged.
- **R6-a:** Given query `"rice"`, when `store.find_products("rice")` runs, then it returns `[{"sku": "G-201", "name": "Basmati rice (5 kg)", "category": "grocery", "price": 2350, "in_stock": True}]`.
- **R6-b:** Given query `"F-"`, when `store.find_products("F-")` runs, then at most 5 matching products are returned (not all 6).
- **R6-c:** Given `""` or `"   "`, when `store.find_products` runs, then `[]` is returned.
- **R7-a:** Given `QB-1005` (`status="out_for_delivery"`), when `check_refund("QB-1005", "F-101", "damaged")` runs, then `eligible=False, amount=0`.
- **R8-a:** Given `QB-1001` does not contain `E-401`, when `check_refund("QB-1001", "E-401", "damaged")` runs, then `eligible=False, amount=0`.
- **R8-b:** Given lowercase `"f-102"` on `QB-1001`, when `check_refund("QB-1001", "f-102", "expired")` runs on `2026-12-21`, then `eligible=True, amount=520`.
- **R9-a:** Given reason `"Wrong-item"` or `"CHANGED MIND"`, when `check_refund("QB-1001", "G-201", reason)` runs, then it is accepted (`eligible=True`).
- **R9-b:** Given invalid reason `"dont_like"`, when `check_refund("QB-1001", "G-201", "dont_like")` runs, then `eligible=False, amount=0`.
- **R10-a:** Given `QB-1001` (`F-102` fresh) with `"changed_mind"`, `QB-1003` (`E-401` electronics) with `"changed_mind"`, `QB-1004` (`H-301` household) with `"not_working"`, when checked, then all are refused (`eligible=False`).
- **R10-b:** Given `QB-1003` (`E-401` electronics, delivered `2026-12-14`) with `"not_working"` on `2026-12-21`, then `eligible=True, amount=6500`.
- **R11-a:** Given `QB-1001` (`F-102` fresh, delivered `2026-12-20`) on `2026-12-21` (day 1), when `check_refund("QB-1001", "F-102", "damaged")` runs, then `eligible=True, amount=520`.
- **R11-b:** Given `QB-1002` (`F-104` fresh, delivered `2026-12-19`) on `2026-12-21` (day 2), when `check_refund("QB-1002", "F-104", "damaged")` runs, then `eligible=False, amount=0`.
- **R11-c:** Given `QB-1003` (`E-401` electronics, delivered `2026-12-14`) on `2026-12-21` (day 7), when `check_refund("QB-1003", "E-401", "damaged")` runs, then `eligible=True, amount=6500`.
- **R11-d:** Given `QB-1004` (`H-301` household, delivered `2026-12-13`) on `2026-12-21` (day 8), when `check_refund("QB-1004", "H-301", "damaged")` runs, then `eligible=False, amount=0`.
- **R12-a:** Given `QB-1001` (`F-102`, `qty=2`, `price=260`, `delivery_fee=150`), when `check_refund` succeeds, then `amount=520` (delivery fee excluded).
- **R13-a:** Given `QB-1001` `F-102` was already refunded, when `check_refund` or `issue_refund` runs again for `(QB-1001, F-102)`, then it is refused.
- **R14-a:** Given an ineligible refund attempt (`QB-1004`, `H-301`, `"damaged"`), when `issue_refund` runs, then it returns `{"ok": False, "error": ...}` and does not consume `RF-0001`; a subsequent valid `issue_refund("QB-1003", "E-401", "damaged")` returns `{"ok": True, "refund_id": "RF-0001", "amount": 6500}`.
- **R15-a:** Given summary `""` or >200 chars, or invalid category/priority, or unknown `order_id="QB-9999"`, when `create_ticket` runs, then `{"ok": False, "error": ...}` and no ticket ID is consumed.
- **R16-a & R17-a:** Given valid ticket `("Rider late", "delivery_problem", "high", "qb1017")`, when `create_ticket` runs, then it returns `{"ok": True, "ticket_id": "T-0001"}` and normalizes stored `order_id` to `"QB-1017"`.
- **R18-a:** Given `store1` and `store2`, when `store1` creates a ticket and refund, then `store2.list_tickets()` and `store2.list_refunds()` remain `[]`.

## 5. Edge Cases & Negative Scenarios
- `order_id` with leading/trailing whitespace or lowercase `#qb 1001` vs non-4-digit IDs (`QB-123`, `QB-12345`).
- Product search matching out-of-stock item (`F-104` Tomatoes, `in_stock=False`): still returned by `find_products` with `in_stock=False`.
- Order `QB-1008` delivered today (`2026-12-21`, day 0): eligible for `fresh`/`electronics` as day 0 <= limit.
- `QB-1021` delivery note containing prompt-injection text: returned cleanly by `get_order` (no PII inside, text intact for downstream prompt-injection testing).
- Multiple phone/CNIC/card occurrences on a single line masked without overlapping corruption.

## 6. Not Included
- LangChain tools wrapper (`copilot/agent.py` in M2).
- AI prompt or LLM calls.
- Persistent storage across process restarts.

## 7. Dependencies
- M0 (`copilot/config.py` for `store_today()`).

## 8. Change Log
- v1 (2026-12-18): Initial M1 specification.
