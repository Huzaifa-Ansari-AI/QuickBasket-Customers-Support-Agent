# Spec: Milestone M8 — LangSmith Tracing and Evidence (Bonus 5)

- Milestone: M8 (`08-langsmith-tracing`)
- Branch: `bonus/langsmith`
- Status: Checked

## 1. Goal
Configure LangSmith tracing cleanly via environment variables (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`) using made-up data only, verify trace metadata/safety without exposing keys, and record trace evidence for one blocked attack and one refund approval flow.

## 2. User Stories
- As an AI engineer, I want LangSmith tracing enabled via `.env` / Vercel env vars, so that I can inspect agent tool calls, guardrails, and HITL interrupts visually without leaking secrets or real customer data.

## 3. Rules & Requirements
- **LS-1:** Support `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` in `.env.example` and `copilot/config.py` (optional; disabled cleanly when unset so offline tests and CI never fail or make network trace calls).
- **LS-2:** Never hardcode `LANGSMITH_API_KEY` or log it; never send real customer data to LangSmith.
- **LS-3:** Capture trace evidence (run IDs / trace summary / screenshot notes) in `specs/08-langsmith-tracing/evidence.md` for (a) one blocked attack and (b) one refund approval chat (or explicitly mark pending if `LANGSMITH_API_KEY` is not yet provisioned in environment).

## 4. Acceptance Criteria
- **LS-1a:** Given `.env.example`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, and `LANGSMITH_PROJECT` are documented with no secret values.
- **LS-1b:** Given `LANGSMITH_TRACING` is unset or `"false"`, when `tests/` run, no LangSmith network calls occur.
- **LS-2a:** Given `LANGSMITH_API_KEY` is set in env, when `copilot/logs.py` logs events, `LANGSMITH_API_KEY` never appears in logs.
- **LS-3a:** `specs/08-langsmith-tracing/evidence.md` documents verified traces or exact steps + pending status if key unavailable.

## 5. Edge Cases & Negative Scenarios
- `LANGSMITH_TRACING=true` with empty `LANGSMITH_API_KEY`: `copilot/config.py` warns or handles gracefully without crashing local model checks.

## 6. Not Included
- Paid LangSmith organization plans or PII scrubbing SaaS add-ons.

## 7. Dependencies
- M3 (`feature/03-guardrails` merged).

## 8. Change Log
- v1 (2026-12-18): Initial M8 specification.
