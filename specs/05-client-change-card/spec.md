# Spec: Milestone M5 — Client Change Card (Bonus 2)

- Milestone: M5 (`05-client-change-card`)
- Branch: `bonus/client-change`
- Status: BLOCKED (Awaiting Instructor's Client Change Card)

## 1. Goal
Provide a disciplined, spec-first change-management workflow to implement the instructor's Client Change Card (which modifies QuickBasket refund rules after Feature 3 is merged) without inventing unsupported rules or weakening any security/guardrail protections.

## 2. External Dependency / Blocker
- **BLOCKED:** The Client Change Card is distributed by the instructor only after reviewing merged Feature 3 and is **not present** in the starter kit or provided PDFs.
- **Strict Rule:** Do NOT fabricate or guess refund rule changes. Keep all M5 implementation tasks `BLOCKED` until the user supplies the exact Change Card text.

## 3. Workflow & Rules When Unblocked
1. Record the verbatim instructor Change Card in Section 7 ("Client Change Card Intake") and update Section 4 acceptance criteria + Section 8 Change Log.
2. Update impacted `tests/test_store.py` / `tests/test_guardrails.py` **only** where the new card explicitly overrides prior expectations, documenting why each changed assertion differs.
3. Update `copilot/store.py` (and `copilot/agent.py` system prompt / `data/policies.md` only if permitted by the card).
4. Verify **every** guardrail test (`G1`–`G10`) still passes without weakening any security control.

## 4. Acceptance Criteria (Template — To Be Populated from Change Card)
- **CC-1:** Given the instructor's Change Card is received, when documented in this spec, then every new or modified rule has explicit Given/When/Then criteria and a Change Log entry.
- **CC-2:** Given updated tests reflecting the Change Card, when implemented in `copilot/`, then all new, unchanged, and guardrail tests pass (`uv run pytest`).

## 5. Not Included
- Any guessed or unapproved modifications to R7–R14.
- Weakening G1–G10 guardrails.

## 6. Dependencies
- M3 (`feature/03-guardrails` merged).
- External: Instructor's Client Change Card provided by user.

## 7. Client Change Card Intake
- Status: **Not yet provided.**

## 8. Change Log
- v0 (2026-12-18): Workflow scaffold created; marked `BLOCKED` awaiting instructor Change Card.
