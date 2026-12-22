# Tasks: P2-M05 — Customer Agent, Login and Backend

- Plan: [plan.md](./plan.md) | Status: TODO

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M05-T01 | Write >= 10 customer agent & API tests (Red Phase) | A1–A12 | P2-M04 | `tests/test_customer_agent.py`, `tests/test_customer_api.py` | `test_A1*`..`test_A12*` | `TODO` |
| P2-M05-T02 | Implement `copilot/repositories.py` protocols + `copilot/customer_agent.py` (8 tools, `ToolRuntime`, A5 prompt) | A3–A7, X1, X5 | P2-M05-T01 | `copilot/repositories.py`, `copilot/customer_agent.py` | `test_customer_agent.py` | `TODO` |
| P2-M05-T03 | Implement `copilot/api.py` (`/api/*`) with hashed Bearer auth & mount in `api/main.py` | A1–A2, A8–A12, ADR-07..08 | P2-M05-T02 | `copilot/api.py`, `api/main.py` | `test_customer_api.py` | `TODO` |
