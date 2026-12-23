# Plan: P2-M08 — Guardrails and Phase 2 Evaluations

- Spec: [spec.md](./spec.md) | Branch: `feature/08-guardrails-evals`

## Approach
1. Write >= 10 guardrail unit/integration tests (`tests/test_phase2_guardrails.py`) covering `G13`–`G18` with fake clock and atomic DB counters.
2. Enforce PostgreSQL-backed `G15`, `G16`, and `G17` in `copilot/db/repositories.py`, `copilot/api.py`, and `copilot/customer_agent.py`.
3. Implement `evals/run_phase2.py` executing E1, E2, and E3 safely with fabricated data and logging to `logs/evals_phase2.jsonl` + `evals/results_phase2.md`.

## Files
- `tests/test_phase2_guardrails.py`, `copilot/db/repositories.py`, `copilot/api.py`, `copilot/customer_agent.py`, `evals/run_phase2.py`, `evals/results_phase2.md`
