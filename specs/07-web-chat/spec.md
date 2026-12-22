# Spec: P2-M07 — Customer Web Chat (`web/`)

- Milestone: `P2-M07` (`07-web-chat`)
- Branch: `feature/07-web-chat`
- Dependencies: `P2-M06`
- Status: TODO

## 1. Rules (`W1`–`W8`, `ADR-07`)
- Separate lightweight HTML/CSS/JS customer interface in `web/` served cleanly at `/customer/` without breaking Phase 1 staff UI at `/` or `/api/*`.
- **W1:** Login screen (`customer_id`, last 4 phone digits) with clear error message on `401` / `429`.
- **W2:** Chat screen with conversation bubbles, message input, Send button, disabled state + `"typing..."` indicator while waiting.
- **W3:** Sources rendered under assistant answers.
- **W4:** Ticket number and status banner when a ticket is created.
- **W5:** "My tickets" view showing customer's tickets with status and staff reply (never internal notes).
- **W6:** "Talk to a person" button sending `asked_for_human` handover request.
- **W7:** "New chat" (fresh `chat_id`) and "Log out" (`POST /api/logout` + clear session).
- **W8:** Zero API keys, Pinecone keys, or DB credentials in `web/`; talks solely to `/api/*`; mobile-responsive & accessible.
