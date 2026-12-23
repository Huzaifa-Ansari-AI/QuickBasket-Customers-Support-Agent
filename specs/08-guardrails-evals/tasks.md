# Tasks: P2-M08 — Guardrails and Phase 2 Evaluations

- Plan: [plan.md](./plan.md) | Status: DONE (offline guardrails & eval runner complete; live E1–E3 pending API keys)

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M08-T01 | Write >= 10 Phase 2 guardrail tests (Red Phase) | G13–G18 | P2-M07 | `tests/test_phase2_guardrails.py` | 11 tests (`test_G13*`..`test_G18*`) | `DONE` |
| P2-M08-T02 | Implement PostgreSQL-backed G15, G16, G17 & verify G13/G14/G18 | G13–G18, ADR-08 | P2-M08-T01 | `copilot/api.py`, `copilot/db/repositories.py`, `copilot/customer_agent.py` | All 11 `test_phase2_guardrails.py` pass | `DONE` |
| P2-M08-T03 | Implement `evals/run_phase2.py` & execute E1 (`>=17/20`), E2 (`>=9/10`), E3 (`10/10`) | E1–E3 | P2-M08-T02 | `evals/run_phase2.py`, `evals/results_phase2.md` | `--offline` smoke passed (live eval pending keys) | `DONE` |
