# Plan: P2-B01 — Streaming Chat
- Spec: [spec.md](./spec.md) | Files: `copilot/api.py`, `web/app.js`, `tests/test_streaming.py`
1. Write `tests/test_streaming.py` asserting progress events + post-guardrail final reply.
2. Implement SSE streaming compatible with Vercel/FastAPI and update `web/app.js` with progressive rendering.
