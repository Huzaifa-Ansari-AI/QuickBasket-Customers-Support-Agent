# Spec: Milestone M5 — Self-Defined Client Change Card (Bonus 2)

- Milestone: M5 (`05-client-change-card`)
- Change Card ID: `CC-SELF-2026-01` (User-authorized, project-owner-defined Change Card replacing the missing instructor-issued card)
- Branch: `bonus/client-change`
- Status: DONE (Merged via PR #4 `093e990`)

---

## 1. Client Objectives
Transform QuickBasket Support Copilot into a polished, responsive, accessible, and reliable modern SaaS support application across customer chat, staff operations, grounding, and API/frontend error handling—while strictly preserving all existing business/refund rules (`R1`–`R29`, `L1`–`L8`, `G1`–`G12`) and Vercel serverless compatibility.

---

## 2. Change Requirements (`CC-01` – `CC-09`)

- **CC-01 (Modern Customer Chat Experience):** Responsive desktop/tablet/mobile layout, clear user/assistant/system message distinction, welcome state with suggested quick-start questions, polished input & Send button, New Chat isolation, auto-scroll, keyboard accessibility, and clear loading/empty/success/error states.
- **CC-02 (Better Conversation Experience):** Meaningful processing state, duplicate-submission prevention, unsent input preservation on failure, understandable error messages with Retry action, graceful network error handling, thread continuity, and isolated New Chat threads without exposing prompts, tool args, or secrets.
- **CC-03 (Accurate Order Identification & Customer Privacy):** Never invent an order ID, customer name, or order details; use `get_order` for every order fact; politely ask for an order ID when missing; never reveal another customer's info; preserve PII masking and G1–G10.
- **CC-04 (Better Customer Support Responses):** Clear, concise, polite replies in English, Urdu, or Roman Urdu; clear explanation of refund eligibility/rejection reasons; ticket confirmation with ticket ID and next steps.
- **CC-05 (Professional Staff Dashboard):** Clean dashboard layout with clear metrics, improved pending approval cards, readable responsive support ticket table with client-side search & priority filter, priority/category badges, empty/loading/error states, and refresh button.
- **CC-06 (Improved Refund Approval Experience):** Display order ID, SKU, reason, and refund amount (`Rs ...`); clearly distinguish pending/approved/rejected outcomes; native `<dialog>` confirmation before approval; require a meaningful rejection reason (`>= 3` chars); prevent duplicate clicks; show clear action result; auto-refresh dashboard after decision without bypassing HITL or Python rules.
- **CC-07 (Frontend & Backend Reliability):** Frontend input validation, preserved API contracts, consistent HTTP/network error handling, duplicate request prevention, `X-Request-ID` correlation header, preserved CORS restrictions, and zero leaked tracebacks or secrets.
- **CC-08 (Accessibility & Responsive Design):** Semantic HTML, accessible labels/buttons, keyboard navigation, visible `:focus-visible` indicators, WCAG AA contrast, readable `rem` typography, polite `aria-live` status announcements, `prefers-reduced-motion` support, and mobile responsiveness.
- **CC-09 (Overall Product Polish):** Consistent modern SaaS visual hierarchy without bloat, extra dependencies, or unnecessary animations.

---

## 3. Acceptance Criteria (Given / When / Then)

- **CC-01a:** Given a user opens `/`, when the page renders on desktop or mobile, then welcome suggestions, distinct message bubbles, accessible controls, and a responsive layout appear with zero API keys in `public/`.
- **CC-02a:** Given `POST /chat` fails with a network or HTTP error, when the UI handles the failure, then the unsent message is restored in the input, duplicate submissions are unlocked, and an understandable error with a Retry button is shown.
- **CC-03a:** Given a customer asks about an order without providing an order ID (or provides only a customer name), when the agent responds, then it calls zero fabricated `get_order` IDs and politely asks for a `QB-XXXX` order ID without revealing other customers' data.
- **CC-04a:** Given the agent system prompt in `copilot/agent.py`, when inspected, then English/Urdu/Roman Urdu instructions, clear refund explanations, and ticket-ID next-step guidance are explicitly present alongside `G5` security rules.
- **CC-05a:** Given tickets returned by `GET /tickets`, when staff filter by search text or priority in the Staff Dashboard, then matching rows render with priority/category badges and an accessible empty state when none match.
- **CC-06a:** Given a pending refund approval, when `CopilotRuntime` extracts it, then `pending_approval` includes `amount` when eligible; `POST /approve` with `decision="reject"` and empty/short reason (`< 3` chars) is rejected with HTTP `422`; and the UI requires confirmation before `Approve`.
- **CC-07a:** Given any request to `api/main.py`, when a response is returned, then it includes an `X-Request-ID` header and preserves existing JSON schemas and CORS behavior.
- **CC-08a:** Given the HTML/CSS/JS in `public/`, when inspected, then native `<dialog>` is used for approval confirmation, tables sit in keyboard-scrollable `role="region"` wrappers, and `@media (prefers-reduced-motion: reduce)` is present.

---

## 4. Impacted Files & Security Implications
- **Impacted files:** `copilot/agent.py`, `api/schemas.py`, `api/runtime.py`, `api/main.py`, `public/index.html`, `public/styles.css`, `public/app.js`, `tests/test_agent.py`, `tests/test_api.py`, `tests/test_frontend.py`, `specs/05-client-change-card/*`, `specs/spec.md`, `specs/plan.md`, `specs/task.md`, `README.md`.
- **Security:** No weakening of `G1`–`G10`, `R7`–`R14`, PII masking, HITL middleware, or CORS; `X-Request-ID` contains only an opaque UUID/hex token; no secrets in `public/`.

---

## 5. Dependencies
- M3 (`feature/03-guardrails` merged), M6 (`bonus/backend-api` merged), M7 (`bonus/frontend` merged), M10 (`deploy/vercel` merged).
- External instructor card dependency **replaced** by explicit user authorization (`2026-12-19`).

---

## 6. Change Log
- v0 (2026-12-18): Workflow scaffold created; marked `BLOCKED` awaiting instructor Change Card.
- v1 (2026-12-19): Replaced missing instructor card with user-authorized self-defined Client Change Card (`CC-SELF-2026-01`, `CC-01`–`CC-09`); removed external blocker.
