# Plan: Milestone M8 — LangSmith Tracing and Evidence (Bonus 5)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/langsmith`
- Dependencies: M3 (`feature/03-guardrails` merged)

## 1. Approach
Verify `.env.example` includes `LANGSMITH_PROJECT=quickbasket-copilot` alongside `LANGSMITH_TRACING` and `LANGSMITH_API_KEY`, add a lightweight helper/documentation in `copilot/config.py` to normalize tracing settings safely (disabling tracing when `LANGSMITH_TRACING=true` has an empty key so local runs don't spam auth warnings), write `tests/test_tracing.py` first, and execute/record trace evidence in `specs/08-langsmith-tracing/evidence.md` when credentials exist.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_tracing.py` | new | Verify LangSmith env handling and key-leak prevention |
| `.env.example` | changed | Ensure `LANGSMITH_PROJECT` is documented cleanly |
| `copilot/config.py` | changed | Safe `configure_tracing()` helper honoring env vars |
| `specs/08-langsmith-tracing/evidence.md` | new | Blocked attack & refund approval trace evidence (or pending credential instructions) |

## 3. Test Plan
- `test_LS1_tracing_disabled_when_api_key_missing`
- `test_LS2_langsmith_key_never_logged`

## 4. Git Branch Strategy
Create `bonus/langsmith` from `main`, write tests first, update config/docs, capture evidence, commit, PR & merge to `main`.

## 5. Definition of Done
- `tests/test_tracing.py` and full `uv run pytest` pass offline.
- `evidence.md` accurately reflects real observed trace results or clearly marks pending credentials.
