# Plan: Milestone M10 — Vercel Deployment and Verification

- Spec: [spec.md](./spec.md)
- Branch: `deploy/vercel`
- Dependencies: M6, M7 merged

## 1. Approach
Follow official Vercel Python/FastAPI documentation:
1. Keep `api/main.py` exporting `app = FastAPI(...)` with all API routes declared before `StaticFiles(directory="public", html=True)` so Vercel promotes `public/` to CDN.
2. Add `vercel.json` specifying Python function config (`maxDuration`, exclusions for `tests/`, `specs/`, `.venv/`, `logs/`) and verify whether Vercel Python builder reads `pyproject.toml` + `uv.lock` directly (verified supported on modern Vercel Python runtime).
3. Ensure `api/runtime.py` seamlessly detects `VERCEL=1` / read-only FS to route runtime JSONL logs to `/tmp/copilot.jsonl` and handles missing `GOOGLE_API_KEY` gracefully in HTTP responses.
4. Write `tests/test_deployment.py` first, implement config & runtime hardening, write `specs/10-vercel-deployment/deployment-guide.md`, and run Vercel CLI / Git deploy verification.

## 2. Files
| File | New or Changed | Responsibility |
|---|---|---|
| `tests/test_deployment.py` | new | Verify `VERCEL=1` `/tmp` log fallback, `vercel.json` validity, CORS, missing-key error safety |
| `vercel.json` | new | Vercel deployment config (function duration, routes/exclusions) |
| `api/runtime.py` | changed | Ensure `/tmp` log fallback and clean error surface on missing key |
| `api/main.py` | changed | CORS setup & clean LLM config error handling |
| `specs/10-vercel-deployment/deployment-guide.md` | new | Complete Vercel setup, env vars, caveats, and verification checklist |

## 3. Test Plan
- `test_DEP_1_vercel_json_valid_and_secrets_excluded`
- `test_DEP_3_vercel_env_uses_tmp_log_path`
- `test_DEP_5_missing_api_key_returns_safe_http_error`

## 4. Git Branch Strategy
Create `deploy/vercel` from `main`, write `tests/test_deployment.py` first, configure `vercel.json` & runtime, verify offline tests, deploy via Vercel CLI/Git (if authenticated) and test live endpoints, commit, PR & merge to `main`.

## 5. Definition of Done
- `tests/test_deployment.py` and full `uv run pytest` pass.
- Deployment guide documents all env vars and serverless state limitations accurately.
- Live Vercel URL verified (or exact pending auth/deploy instructions reported if Vercel CLI/account auth is unavailable).
