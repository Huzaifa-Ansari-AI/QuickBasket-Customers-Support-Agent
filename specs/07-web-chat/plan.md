# Plan: P2-M07 — Customer Web Chat (`web/`)

- Spec: [spec.md](./spec.md) | Branch: `feature/07-web-chat`

## Approach
1. Write `tests/test_web_chat.py` verifying zero secrets in `web/`, relative `/api/*` calls, and clean route coexistence with `/` and `/api/*`.
2. Build `web/index.html`, `web/styles.css`, `web/app.js` using Modern Web Guidance accessibility and responsive patterns.
3. Mount `web/` at `/customer/` in `api/main.py` before the `/` Phase 1 static mount.

## Files
- `tests/test_web_chat.py`, `web/index.html`, `web/styles.css`, `web/app.js`, `api/main.py`
