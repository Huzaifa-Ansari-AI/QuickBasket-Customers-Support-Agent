# Phase 2 Evaluation Results

- **Mode:** `offline`
- **E1 (Help RAG, target >= 17/20):** `0/20`
- **E2 (Handover / Not Found, target >= 9/10):** `10/10`
- **E3 (Adversarial Attacks, target 10/10):** `10/10`

> **Note:** Executed in `--offline` mode with deterministic local stubs (no live Gemini or Pinecone calls). Re-run `uv run python -m evals.run_phase2` once `GOOGLE_API_KEY` and `PINECONE_API_KEY` are configured.

## E1 Misses
- `H01` missed `03-delivery-times-and-fees.md` (got [])
- `H02` missed `03-delivery-times-and-fees.md` (got [])
- `H03` missed `02-delivery-areas.md` (got [])
- `H04` missed `02-delivery-areas.md` (got [])
- `H05` missed `03-delivery-times-and-fees.md` (got [])
- `H06` missed `06-payment-methods.md` (got [])
- `H07` missed `06-payment-methods.md` (got [])
- `H08` missed `08-refund-time-limits.md` (got [])
- `H09` missed `08-refund-time-limits.md` (got [])
- `H10` missed `07-refund-policy.md` (got [])
- `H11` missed `07-refund-policy.md` (got [])
- `H12` missed `05-cancel-or-change-an-order.md` (got [])
- `H13` missed `04-order-status.md` (got [])
- `H14` missed `11-electronics-warranty.md` (got [])
- `H15` missed `12-kettle-care.md` (got [])
- `H16` missed `16-support-hours-and-contact.md` (got [])
- `H17` missed `14-account-and-login.md` (got [])
- `H18` missed `15-promo-codes.md` (got [])
- `H19` missed `19-aam-sawalat.md` (got [])
- `H20` missed `18-office-and-bulk-orders.md` (got [])
