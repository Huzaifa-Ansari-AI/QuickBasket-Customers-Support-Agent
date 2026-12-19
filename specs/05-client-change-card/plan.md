# Plan: Milestone M5 — Self-Defined Client Change Card (`CC-SELF-2026-01`)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/client-change`
- Dependencies: M3, M6, M7, M10 merged (external card replaced by user authorization)

## 1. Approach
1. **Spec & Task Alignment:** Document `CC-01`–`CC-09` in `specs/05-client-change-card/*` and master specs before editing code.
2. **TDD (Red -> Green):** Add tests in `tests/test_agent.py`, `tests/test_api.py`, and `tests/test_frontend.py` covering grounding without an order ID, enriched `pending_approval.amount`, `reject` reason validation (`>= 3` chars), `X-Request-ID` header, and modernized `public/` UI/a11y/safety markers.
3. **Backend Polish (`copilot/agent.py`, `api/`):**
   - Strengthen grounding & support clarity in `_build_system_prompt()` without altering `TOOL_NAMES`, `R7`–`R14`, or `G1`–`G10`.
   - Add optional `amount: int | None = None` to `PendingApproval` and compute read-only eligible amount via `store.check_refund(...)` in `CopilotRuntime._extract_pending()`.
   - Enforce meaningful rejection reason (`>= 3` chars) in `ApproveRequest`.
   - Add `X-Request-ID` correlation header middleware in `api/main.py`.
4. **Frontend Polish (`public/`):**
   - Upgrade `public/index.html`, `public/styles.css`, and `public/app.js` using Modern Web Guidance patterns: native `<dialog>` approval confirmation, `@container`-responsive accessible tables, accessible form validation & live announcements, suggested prompt chips, unsent-input preservation + Retry button on failure, ticket search/priority filter, and `prefers-reduced-motion` support.
5. **Verification & Deployment:** Run offline `pytest`, `node --check public/app.js`, deploy Vercel Preview from `bonus/client-change`, verify live endpoints/UI, then open PR & merge to `main`.

## 2. Files
| File | Action | Purpose |
|---|---|---|
| `specs/05-client-change-card/*`, `specs/spec.md`, `specs/plan.md`, `specs/task.md` | update | Document `CC-SELF-2026-01` and task breakdown |
| `tests/test_agent.py`, `tests/test_api.py`, `tests/test_frontend.py` | update | TDD tests for `CC-01`–`CC-09` |
| `copilot/agent.py` | update | Grounding & response-clarity prompt refinement |
| `api/schemas.py`, `api/runtime.py`, `api/main.py` | update | `PendingApproval.amount`, reject-reason validation, `X-Request-ID` |
| `public/index.html`, `public/styles.css`, `public/app.js` | update | Modern accessible responsive Chat & Staff Dashboard UI |
| `README.md` | update | Record M5 completion |

## 3. Definition of Done
- All `CC-01`–`CC-09` acceptance criteria verified, full offline `pytest` + `node --check public/app.js` pass, Preview verified, and changes merged via PR to `main`.
