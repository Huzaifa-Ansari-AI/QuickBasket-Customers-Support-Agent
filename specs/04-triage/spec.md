# Spec: Milestone M4 — Ticket Triage (Bonus 1)

- Milestone: M4 (`04-triage`)
- Branch: `bonus/triage`
- Status: Checked

## 1. Goal
Implement structured-output ticket triage (`TicketTriage`) that classifies a customer message into category, priority, language, normalized order ID, one-line summary, and human escalation flag, augmented by deterministic Python safety/legal priority rules.

## 2. User Stories
- As a support staff member, I want incoming messages automatically categorized and prioritized with guaranteed schema output and safety/legal keyword escalation, so that urgent incidents reach humans immediately.

## 3. Rules Covered
- **R19:** `triage_message(text, model)` returns a `TicketTriage` Pydantic object (`category` from R16, `priority` from R16, `language` in `english|urdu|roman_urdu|mixed`, `order_id` or `None`, one-line `summary`, `needs_human` bool) via `model.with_structured_output(TicketTriage)` called once, followed by `apply_priority_rules(triage, text)`. Expose `uv run python -m copilot.cli triage "message"`.
- **R20:** `order_id` is always normalized (`QB-1001`) or `None`. If the AI misses an order ID present in `text`, extract and normalize it deterministically.
- **R21:** Safety words (whole words, case-insensitive) escalate `priority` to `urgent` and `needs_human=True`: `fire`, `smoke`, `spark`, `sparks`, `shock`, `burn`, `burnt`, `poison`, `poisoning`, `vomit`, `vomiting`, `sick`, `hospital`, `aag`, `dhuan`, `dhuaan`, `bimar`, `bimaar`, `ulti`.
- **R22:** Legal/public complaint words escalate `priority` to at least `high` (never downgrading `urgent`!) and `needs_human=True`: `lawyer`, `wakeel`, `court`, `police`, `legal`, `viral`, `social media`, `facebook`, `tiktok`.
- **R23:** `summary` is single-line (newlines stripped/collapsed) and at most 120 characters.

## 4. Acceptance Criteria
- **R19-a:** Given `"Mera order QB 1017 abhi tak nahi aaya"`, when `triage_message(text, fake_model)` runs, then `fake_model` is called once with structured output and returns a `TicketTriage` instance.
- **R20-a:** Given AI returns `order_id=None` for `"Where is qb 1017?"`, when `apply_priority_rules` runs, then `order_id` becomes `"QB-1017"`.
- **R20-b:** Given AI returns `"qb1005"`, when `apply_priority_rules` runs, then `order_id` is `"QB-1005"`.
- **R21-a:** Given `"The kettle gave a shock and there was smoke"`, when `apply_priority_rules` runs on a `low`/`needs_human=False` AI triage, then `priority == "urgent"` and `needs_human is True`.
- **R21-b:** Given `"I was shocked by the price"` (substring `"shocked"`, not whole word `"shock"`), when `apply_priority_rules` runs, then R21 does **not** trigger false escalation.
- **R22-a:** Given `"I will post on Facebook and call my wakeel"` with `priority="normal"`, when `apply_priority_rules` runs, then `priority == "high"` and `needs_human is True`; if `priority` was already `"urgent"`, it remains `"urgent"`.
- **R23-a:** Given AI returns a 160-char multi-line summary, when `apply_priority_rules` runs, then `summary` is one line with `len(summary) <= 120`.

## 5. Edge Cases & Negative Scenarios
- Multi-word legal phrase `"social media"` matched case-insensitively with word boundaries.
- Message contains both safety word (`fire`) and legal word (`court`): `urgent` wins (never downgraded to `high`).
- `triage_message` never creates a model internally; uses injected `model`.

## 6. Not Included
- Auto-creating tickets in `Store` directly from `copilot.cli triage` unless explicitly invoked.

## 7. Dependencies
- M3 (`feature/03-guardrails` merged) and M1 (`normalize_order_id`).

## 8. Change Log
- v1 (2026-12-18): Initial M4 specification.
