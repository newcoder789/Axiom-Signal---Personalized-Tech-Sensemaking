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
