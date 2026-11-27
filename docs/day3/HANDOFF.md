# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** (updated with Day 3A Neon + endpoint verification)  
**Date:** 2026-11-28

## Tasks Done (Day 3A)
- **Part 1 (commit `0a1e75e`):** Untracked `backend/tools/logs` and `.vscode`, ran full secrets scan (`docs/day3/evidence/secrets_scan_tool_logs.txt` — no real secrets), created & verified backup bundle (`../axiom-backup-20261128.bundle`), confirmed baseline `pytest` (21 passed, 1 deselected) and `tsc --noEmit` (0 errors).
- **Task 0:** Checked env vars (`GITHUB_ID`, `GITHUB_SECRET`, `NEXTAUTH_URL`, `NEXTAUTH_SECRET`, `DATABASE_URL` now all set in `frontend/.env.local`).
- **Task 1 (commit `db301f4`):** Added GitHub OAuth, keyed identity by `(provider, providerAccountId)` reusing `accounts` table, made `users.email` nullable (`frontend/drizzle/0001_nullable_user_email.sql`), removed guest UUID fallback (`AuthError` 401), protected all API routes, added `scripts/claim_demo_account.ts`.
- **Task 2 (commits `e95f056`, `3c9bf9f`):** Added `vitest.config.ts`, `src/__tests__/auth.test.ts`, `src/__tests__/auth-build-options.test.ts` (12/12 passing offline), saved output to `docs/day3/evidence/vitest_day3a.txt`, updated `.github/workflows/ci.yml`.
- **Task 3 (commit `5192571`):** Added `docs/day3/MANUAL_AUTH_TEST.md`, updated `docs/DECISION_LOG.md` (`DEC-011`–`DEC-014`), updated `docs/V1_TO_V2_REPORT.md` (Section 10), updated `docs/day3/DAY3A_LOG.md`.
- **Day 3A Verification Follow-up:**
  - Pushed Drizzle schema to Neon Postgres (`17` tables), applied `frontend/drizzle/0001_nullable_user_email.sql`, verified `users.email` is nullable with no unique constraint.
  - Measured guest UUID (`00000000-0000-0000-0000-000000000001`) row count: **0 rows** across `users` and all 7 `user_id` tables.
  - Fixed `frontend/src/app/api/decide/save/route.ts` to call `requireApiUserId()` before body validation.
  - Verified live Next.js server endpoints: `/api/auth/providers` returns `github` only, all 10 protected API routes return `401 {"error":"unauthenticated"}`, `/journal` & `/focus` redirect to `/api/auth/signin`, `/` stays public (`200`).

## Tasks Remaining
- Run interactive browser OAuth steps (Sections 2–4, 6 in `docs/day3/MANUAL_AUTH_TEST.md`) manually to verify GitHub sign-in & multi-account isolation in a real browser.
- Add `build/` to `.gitignore` if desired (left untouched per instructions).
- Day 3B: Unified Postgres (`pgvector`) + Next.js BFF token auth (`BACKEND_JWT_SECRET`) + `/api/verdict` per-user rate limit.

## Exact Next Command
```powershell
cd frontend; npm run dev
```
Then open `http://localhost:3000/api/auth/signin` in your browser and follow Sections 2–4 and 6 of `docs/day3/MANUAL_AUTH_TEST.md`.

## Open Questions / Blockers
- Interactive browser GitHub OAuth click-through is `PENDING` (requires manual browser login).
- `BACKEND_JWT_SECRET` and `TEST_DATABASE_URL` not yet set (needed for Day 3B).
