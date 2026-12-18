# Plan: Milestone M7 — Frontend Chat Interface and Staff Dashboard (Bonus 4)

- Spec: [spec.md](./spec.md)
- Branch: `bonus/frontend`
- Dependencies: M6 (`bonus/backend-api` merged)

## 1. Approach
Build a lightweight, modern, responsive single-page application in `public/` (`index.html`, `styles.css`, `app.js`) using semantic HTML, accessible contrast, and strict `textContent` DOM rendering (XSS-safe). Mount `public/` at `/` in `api/main.py` **after** all API route definitions (matching Vercel FastAPI CDN promotion best practices). Write `tests/test_frontend.py` first to verify static serving, secret absence, and API route precedence.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_frontend.py` | new | Verify `/` HTML serving, `/styles.css`, `/app.js`, no secrets in `public/`, API precedence |
| `public/index.html` | new | Customer Chat + Staff Dashboard layout |
| `public/styles.css` | new | Clean QuickBasket styling (desktop two-column / mobile tabs) |
| `public/app.js` | new | Chat state, New Chat, pending approval cards, approve/reject actions, metrics refresh |
| `api/main.py` | changed | Mount `StaticFiles(directory="public", html=True)` after API routes |

## 3. Test Plan
- `test_UI_1a_public_has_no_api_keys_or_secrets`
- `test_UI_2a_root_serves_chat_and_dashboard_html`
- `test_UI_4a_api_routes_take_precedence_over_static_mount`

## 4. Git Branch Strategy
Create `bonus/frontend` from `main`, write `tests/test_frontend.py` first, build `public/*` and mount in `api/main.py`, verify `uv run pytest` and local browser check (if server started), update tasks, commit, PR & merge to `main`.

## 5. Definition of Done
- `tests/test_frontend.py` and full `uv run pytest` pass offline.
- Customer chat and staff approval dashboard work end-to-end against FastAPI locally.
