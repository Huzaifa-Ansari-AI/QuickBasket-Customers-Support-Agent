# Plan: P2-M00 — Phase 2 Foundation and Database/Vector Setup

- Spec: [spec.md](./spec.md)
- Branch: `change/phase-2`

## 1. Approach
1. Copy supplied Phase 2 data & eval files into `data/` and `evals/`, merge `.env.example` and `.gitignore`.
2. Add approved dependencies via `uv add` (Pinecone, Neon PostgreSQL, Alembic, LangGraph Postgres checkpointer).
3. Write `tests/test_phase2_setup.py` first (Red Phase), then extend `tests/fakes.py` and `copilot/config.py`.
4. Add `copilot/db/models.py`, `copilot/db/session.py`, and Alembic initial migration covering `sessions`, `login_attempts`, `message_rate_limits`, `chat_refund_attempts`, `tickets`, `ticket_notes`, and `refunds`.
5. Register `integration` pytest marker in `pyproject.toml` and verify offline unit suite stays 100% green.

## 2. Files
- `data/help/*`, `data/customers.json`, `evals/help_cases.jsonl`, `evals/handover_cases.jsonl`, `evals/attacks_phase2.jsonl`
- `.env.example`, `.gitignore`, `pyproject.toml`, `uv.lock`
- `copilot/config.py`, `copilot/db/__init__.py`, `copilot/db/models.py`, `copilot/db/session.py`, `alembic.ini`, `migrations/*`
- `tests/fakes.py`, `tests/test_phase2_setup.py`

## 3. Definition of Done
- `tests/test_phase2_setup.py` (>= 3 tests) and all 95 Phase 1 tests pass offline; Alembic migration script parses cleanly.
