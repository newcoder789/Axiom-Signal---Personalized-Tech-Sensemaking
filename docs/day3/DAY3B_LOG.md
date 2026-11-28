# Day 3B Execution Log

**Branch:** `v2-dev`  
**Rules:** No secrets printed or committed (env var NAMES only), NEVER push, no history rewriting, ZERO live LLM calls, no invented numbers (`UNMEASURED`/`UNVERIFIED`), small commits.

---

## Part 0: Housekeeping

### a) Secrets scan verification
- File checked: `docs/day3/evidence/secrets_scan_tool_logs.txt` (exists).
- Summary (hit types only, no values):
  - `backend/tools/logs` on disk: `163` files scanned, `30` hits (`long_base64_token_40plus`, `api_key`, `authorization_bearer`).
  - Full `v2-dev` git history: `598` unique blobs scanned, `2771` hits (`api_key`, `authorization_bearer`, `gsk_prefix`, `tvly_prefix`, `connection_string_with_password`, `long_hex_token_40plus`, `long_base64_token_40plus`).
  - Confirmed benign (no real secrets).

### b) Git bundle backup verification
- Command: `Get-ChildItem ..\axiom-backup*.bundle | ForEach-Object { $_.FullName; git bundle verify $_.FullName 2>&1 }`
- Output:
  - `..\axiom-backup-20261128.bundle is okay` (11 refs, complete history).
  - `..\axiom-backup.bundle is okay` (11 refs, complete history).

### c) Dev helper scripts (`scripts/dev/`)
- `git ls-files "*check_neon*" "*probe_auth*"` -> untracked (were in scratch).
- Moved into `scripts/dev/check_neon.js`, `scripts/dev/check_neon.py`, `scripts/dev/probe_auth.js` reading `DATABASE_URL` from env or `frontend/.env.local`, with zero hardcoded secrets and zero env value printing.

### d) Clean `tsc --noEmit`
- Removed `.next/types/**/*.ts` and `.next/dev/types/**/*.ts` from `include` in `frontend/tsconfig.json`, and added `.next` to `exclude`.
- Command: `cd frontend; Remove-Item -Recurse -Force .next -ErrorAction SilentlyContinue; npx tsc --noEmit` -> `TSC_EXIT=0` (0 errors).

### e) Vitest mapping & additions
- Previous 12 tests: `handleApiAuthError` (3), `requireApiUserId` (3), Guest UUID elimination (3), `buildAuthOptions` Demo Login guard (3).
- Added `frontend/src/__tests__/auth-routes-and-jwt.test.ts` (15 tests):
  - `(i)` Parametrized `401 {"error":"unauthenticated"}` across 13 protected API route handlers (fixed `POST /api/thoughts/[id]/feedback` to call `requireApiUserId()` before Zod body validation).
  - `(ii)` First vs second GitHub sign-in creates 1 user + 1 account and returns same UUID with no duplicates.
  - `(iii)` Second GitHub account with same email gets a different user UUID.
- Added `frontend/src/__tests__/middleware.test.ts` (9 tests): verifies `307` redirect to `/api/auth/signin` for unauthenticated protected pages.

### f) Protected pages middleware
- Created `frontend/src/middleware.ts` protecting `/decide`, `/explore`, `/focus`, `/history`, `/journal`, `/journal-new`, `/settings` with HTTP `307` redirect to `/api/auth/signin` while keeping `/` and `/api/auth/*` public.

### g) Neon schema migration rule
- Dev server uses `DATABASE_URL` from `frontend/.env.local` (Neon Postgres).
- Rule recorded in `docs/day3/HANDOFF.md`: **Do NOT run `drizzle-kit push` again; use `drizzle-kit generate` + `migrate` with migration files committed.**

---

## Task 2: BFF HS256 JWT, FastAPI Auth, CORS & WS-1008
- Added `frontend/src/lib/backendToken.ts` (`mintBackendToken(userId)` using `jose` `SignJWT`, HS256, `iss="axiom-web"`, `aud="axiom-api"`, 60s `exp`, `jti`, requires `BACKEND_JWT_SECRET` >= 32 chars).
- Added `backend/auth.py` (`get_current_user`, `assert_matching_user_id` returning HTTP 400 on `user_id` mismatch) and `PyJWT>=2.8.0` in `backend/requirements.txt`.
- Updated `backend/app.py`: protected user endpoints with `Depends(get_current_user)`, defaulted `CORS_ALLOWED_ORIGINS` to empty, and closed `/ws` + `/ws/notifications` with `1008` when token is missing/invalid.
- Added Next.js BFF routes `frontend/src/app/api/memory/search/route.ts` and `frontend/src/app/api/memory/patterns/route.ts`; updated `verdict/route.ts`, `thoughts/analyze/route.ts`, `lib/memory.ts`, `lib/axiom.ts`, and `lib/config.ts` to remove client-side `NEXT_PUBLIC_API_URL` / `localhost:8000` calls.
- Committed as `29415cd`.

## Task 3: Ownership Audit, IDOR Fixes & `backend/repository.py`
- Created `docs/day3/OWNERSHIP_AUDIT.md` auditing all 18 operations.
- Created `backend/repository.py` as the single per-user query layer for FastAPI.
- Enforced `journals.userId` ownership in `frontend/src/lib/actions.ts`, `frontend/src/lib/actions/feedback.ts`, `frontend/src/app/api/thoughts/[id]/route.ts`, and `frontend/src/app/api/decide/save/route.ts` (returning `404` on non-owned resources).
- Committed as `9fb266c`.

## Task 4: Offline Security Tests & CI Updates
- Added `backend/tests/test_day3b_security.py` (token matrix, two-user repository isolation on in-memory SQLite, WS `1008`, parametrized `401` across all protected FastAPI routes, static `app.py` check).
- Updated `backend/tests/test_day2_hardening.py` and `backend/tests/test_p0_integration.py` with `get_current_user` dependency override fixture for offline mocked runs.
- Added `frontend/src/__tests__/day3b-bff-and-idor.test.ts` (BFF bearer token + 404 IDOR checks).
- Updated `.github/workflows/ci.yml` with `BACKEND_JWT_SECRET` and `test_day3b_security.py`.
- Commands & results:
  - `cd frontend; npx vitest run` -> `41 passed` (5 test files), saved to `docs/day3/evidence/vitest_day3b.txt`.
  - `C:\Users\aryan\anaconda3\python.exe -m pytest -p no:opik -p no:brownie backend/tests -v --tb=short 2>&1 | Tee-Object -FilePath "docs\day3\evidence\pytest_day3b.txt"` -> `51 passed, 1 deselected` (`PYTEST_EXIT=0`).
- Committed as `74b5fd9`.

## Task 5: Documentation & Final Verification
- Updated `docs/DECISION_LOG.md` (`DEC-015` to `DEC-019`), `docs/V1_TO_V2_REPORT.md` (Section 11), `docs/day2/ROUTE_INVENTORY.md` (`v2 Auth` column), `docs/day3/MANUAL_TWO_USER_TEST.md`, and `docs/day3/HANDOFF.md`.
