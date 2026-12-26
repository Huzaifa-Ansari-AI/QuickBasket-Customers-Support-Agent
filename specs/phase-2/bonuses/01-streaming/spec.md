# Spec: P2-B01 — Streaming Chat (Bonus 1)
- Milestone: `P2-B01` | Branch: `bonus/phase2-streaming` | Depends On: `P2-M08` | Status: DONE
## Goal & Rules
Add SSE streaming endpoint `POST /api/chat/stream` emitting safe tool-progress events (`...searching help`, `...checking order`) and sending the final reply **only after** output PII/canary/guardrail checks pass. Never stream hidden reasoning, secrets, unmasked PII, or unchecked partial replies.
