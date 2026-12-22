# Plan: P2-B06 — LangSmith Tracing
- Spec: [spec.md](./spec.md) | Files: `copilot/config.py`, `specs/phase-2/bonuses/06-langsmith/evidence.md`, `tests/test_phase2_tracing.py`
1. Verify safe env wiring (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`) and zero key leakage.
2. Record live trace evidence when keys are available.
