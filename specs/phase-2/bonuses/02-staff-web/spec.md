# Spec: P2-B02 — Staff Web Portal (Bonus 2)
- Milestone: `P2-B02` | Branch: `bonus/phase2-staff-web` | Depends On: `P2-M08` | Status: DONE
## Goal & Rules
Build a password-protected Staff Web Portal (`STAFF_PASSWORD` stored solely as a backend env secret) for ticket listing, ticket details, staff replies, status transitions (`T3`), refund approval/rejection (`approve_refund_ticket`/`reject_refund_ticket`), and pending/resolved filtering. Every staff endpoint verifies auth on the backend.
