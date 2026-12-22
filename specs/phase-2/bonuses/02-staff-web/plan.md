# Plan: P2-B02 — Staff Web Portal
- Spec: [spec.md](./spec.md) | Files: `copilot/api.py`, `web/staff.html`, `web/staff.js`, `web/styles.css`, `tests/test_staff_web.py`
1. Write `tests/test_staff_web.py` verifying `401` without staff auth, status rules, and refund approval/rejection.
2. Implement backend `/api/staff/*` routes and password-gated `web/staff.html` UI.
