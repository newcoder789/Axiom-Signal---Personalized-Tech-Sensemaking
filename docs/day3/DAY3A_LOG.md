# Day 3A Execution Log

**Branch:** `v2-dev`  
**Rules:** No secrets printed or committed, never push, no history rewriting, zero live LLM calls, no invented numbers.

---

## Part 1: Close the Pre-Tasks

1. **Verify branch & tracked logs/.vscode:**
   - Command: `git branch --show-current; git ls-files backend/tools/logs .vscode | Measure-Object -Line`
   - Output: `v2-dev`, `164` tracked files.
2. **Untrack `backend/tools/logs` and `.vscode`:**
   - Command: `git rm -r --cached backend/tools/logs .vscode`
   - Output: `164` files removed from index (files remain on disk; `.gitignore` covers `backend/tools/logs/` and `.vscode/`).
3. **Secrets scan (163 log files on disk + full `v2-dev` git history, 598 unique blobs):**
   - Command: `python docs\day3\scripts\scan_secrets.py`
   - Output: `docs/day3/evidence/secrets_scan_tool_logs.txt` (`files=163`, `log_hits=30`, `blobs=598`, `git_hits=2771`).
   - High-signal pattern review (no values printed):
     - `gsk_prefix`: `docs/P0_1_VERIFICATION_REPORT.md:27` (dummy test key `gsk_dummy_mock_key_for_offline_tests`), `docs/day3/scripts/scan_secrets.py` (pattern literal).
     - `tvly_prefix`: `docs/day3/scripts/scan_secrets.py` (pattern literal).
     - `authorization_bearer`: `tools_20261112_022952.log:60`, `tools_20261112_024720.log:60`, `search_cache.json:1113` (web search documentation snippets; no real Groq/Tavily keys).
     - `connection_string_with_password`: `DAY1_COMPLETE.md@d63ccd3:34` (`localhost:54...` local Postgres dev URL in git history; no production Neon secret).
     - `long_base64_token_40plus` / `long_hex_token_40plus`: URLs/SHAs/content hashes.
4. **Backup bundle (outside repo):**
   - Command: `git bundle create ..\axiom-backup-20261128.bundle --all; git bundle verify ..\axiom-backup-20261128.bundle`
   - Output: `../axiom-backup-20261128.bundle is okay` (11 refs, complete history).
5. **Offline test & typecheck baseline:**
   - Command: `python -m pytest -p no:opik backend/tests -q` -> `21 passed, 1 deselected, 17 warnings in 62.43s`
   - Command: `npx tsc --noEmit` (in `frontend/`) -> exit code `0` (0 errors).

---

## Part 2: Day 3A — Real Login, No Guest Fallback

### Task 0: Preconditions
- **Neon DB:** `DATABASE_URL` present in `frontend/.env.local` and `frontend/.env`, but Neon host unreachable (`OperationalError: could not translate host name`). Docker daemon not running (`axiom-pg` unavailable).
- **Env var names present:** `NEXTAUTH_SECRET`, `NEXTAUTH_URL`, `DATABASE_URL`.
- **Env var names MISSING:** `GITHUB_ID`, `GITHUB_SECRET`, `BACKEND_JWT_SECRET`, `TEST_DATABASE_URL`.
- **Guest UUID row count:** `UNMEASURED` (Neon unreachable, Docker not running).

### Task 1: Real Login & Guest Fallback Removal
- **Typecheck:** `cd frontend; npx tsc --noEmit` -> exit code `0` (0 errors).
- **Demo/Guest grep:** `Select-String -Path (git ls-files src) -Pattern "isDemo|getDemoVerdict|DEMO_MODE|00000000-0000-0000-0000-000000000001"` -> `0` guest UUID hits; `isDemo` path in `api/verdict/route.ts` performs no DB reads/writes.
- **Commit:** `db301f4` (`feat(auth): add GitHub OAuth, identity-by-provider-account-id, remove guest fallback, protect all API routes (Day3A Task 1)`).

### Task 2: Vitest Unit Tests & CI
- **Run Vitest:** `cd frontend; npx vitest run --reporter=verbose` -> `12 passed (12)` across 2 test files (`src/__tests__/auth.test.ts`, `src/__tests__/auth-build-options.test.ts`).
- **Save evidence:** `cd frontend; npx vitest run --reporter=verbose 2>&1 | Out-File -FilePath "..\docs\day3\evidence\vitest_day3a.txt" -Encoding utf8`
- **CI updated:** `.github/workflows/ci.yml` (`frontend-check` job now runs `npx vitest run`).

### Task 3: Documentation
- Created `docs/day3/MANUAL_AUTH_TEST.md` (browser + curl verification steps; all results PENDING until `GITHUB_ID`/`GITHUB_SECRET` are added).
- Updated `docs/DECISION_LOG.md` (`DEC-011` through `DEC-014`).
- Updated `docs/V1_TO_V2_REPORT.md` (Day 3 status `IN PROGRESS`, Section 10 Day 3A Security Changes).

---

## Day 3A Verification Follow-up (Neon DB + Auth Endpoint Probe)

### 1. Env Var Check (names only)
- Command: `cd frontend; Get-Content .env.local | ForEach-Object { if ($_ -match '^([A-Za-z0-9_]+)=(.*)$') { "$($matches[1])=SET(len=$($matches[2].Trim().Length))" } }`
- Output: `DATABASE_URL`, `NEXTAUTH_URL`, `NEXTAUTH_SECRET`, `GITHUB_ID`, `GITHUB_SECRET` all present in `frontend/.env.local`.

### 2. Neon Postgres Schema Push, Migration & Guest UUID Row Count
- Command (with `DATABASE_URL` loaded from `.env.local` in memory): `cd frontend; npx drizzle-kit push:pg`
- Output: `[✓] Changes applied` (17 tables created on fresh Neon database: `account`, `beliefs`, `feedback`, `feedback_adjustments`, `focus_habits`, `focus_metrics`, `focus_sessions`, `journals`, `reasoning_edges`, `reasoning_nodes`, `session`, `tags`, `thought_tags`, `thoughts`, `tool_execution_traces`, `users`, `verificationToken`).
- Migration `frontend/drizzle/0001_nullable_user_email.sql` applied via `psycopg2`: `MIGRATION_0001_APPLIED: OK`.
- Verified `users.email`: `is_nullable = YES`, `data_type = character varying`; `users` constraints: `users_id_not_null`, `users_pkey` (no unique constraint on `email`).
- Guest UUID (`00000000-0000-0000-0000-000000000001`) row counts: `0` across `users` and all 7 `user_id` tables (`feedback`, `feedback_adjustments`, `focus_habits`, `focus_metrics`, `focus_sessions`, `journals`, `tags`).

### 3. Auth & Protected Endpoint Verification
- Fixed `frontend/src/app/api/decide/save/route.ts` to call `await requireApiUserId()` before body validation so unauthenticated requests with empty/invalid bodies return `401` rather than `400`.
- Re-ran Vitest: `cd frontend; npx vitest run` -> `2 passed (2)`, `12 passed (12)`.
- Probed live Next.js dev server (`npx next dev --webpack -p 3000`):
  - `GET /api/auth/providers` -> `200`, keys: `['github']` (no Demo Login).
  - `GET /api/journals` -> `401 {"error":"unauthenticated"}`
  - `POST /api/journals` -> `401 {"error":"unauthenticated"}`
  - `POST /api/thoughts` -> `401 {"error":"unauthenticated"}` (`GET /api/thoughts` -> `405` Method Not Allowed)
  - `GET /api/thoughts/recent` -> `401 {"error":"unauthenticated"}`
  - `POST /api/decide/analyze` -> `401 {"error":"unauthenticated"}`
  - `POST /api/decide/save` -> `401 {"error":"unauthenticated"}`
  - `POST /api/thoughts/analyze` -> `401 {"error":"unauthenticated"}`
  - `GET /api/feedback` -> `401 {"error":"unauthenticated"}`
  - `POST /api/feedback` -> `401 {"error":"unauthenticated"}`
  - `POST /api/verdict` -> `401 {"error":"unauthenticated"}`
  - `GET /` -> `200` (public landing page)
  - `GET /journal` -> `200` with `hasSigninRedirect=true` (`/api/auth/signin` redirect in Next.js SSR HTML)
  - `GET /focus` -> `200` with `hasSigninRedirect=true` (`/api/auth/signin` redirect in Next.js SSR HTML)

### 4. Manual Browser Verification & Day 3A Closeout
- User confirmed: GitHub OAuth sign-in succeeded and registered account in Neon Postgres (`users` and `account` tables verified).
- User confirmed: Created a journal, signed out, and verified `/journal` redirects unauthenticated users to sign-in.
- User confirmed: Created offline backup bundle (`../axiom-backup.bundle`, verified `is okay`).
- **Day 3A Status:** **COMPLETE** (two-account multi-user isolation test tracked in Day 3B `MANUAL_TWO_USER_TEST.md`).
