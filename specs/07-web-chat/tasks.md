# Tasks: P2-M07 — Customer Web Chat (`web/`)

- Plan: [plan.md](./plan.md) | Status: DONE

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M07-T01 | Write customer web chat static/security/routing tests (Red Phase) | W1–W8 | P2-M06 | `tests/test_web_chat.py` | 4 tests (`test_W*`) | `DONE` |
| P2-M07-T02 | Build responsive Customer Web Chat (`web/index.html`, `styles.css`, `app.js`) | W1–W8 | P2-M07-T01 | `web/index.html`, `web/styles.css`, `web/app.js` | `test_web_chat.py`, `node --check web/app.js` | `DONE` |
| P2-M07-T03 | Mount `web/` at `/customer/` in `api/main.py` without breaking `/` or `/api/*` | W8, ADR-07 | P2-M07-T02 | `api/main.py` | `test_web_chat.py`, `test_frontend.py` | `DONE` |
