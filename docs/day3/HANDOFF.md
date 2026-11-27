# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** (updated after Task 3 commit)  
**Date:** 2026-11-28

## Tasks Done (Day 3A)
- **Part 1 (commit `0a1e75e`):** Untracked `backend/tools/logs` and `.vscode`, ran full secrets scan (`docs/day3/evidence/secrets_scan_tool_logs.txt` — no real secrets), created & verified backup bundle (`../axiom-backup-20261128.bundle`), confirmed baseline `pytest` (21 passed, 1 deselected) and `tsc --noEmit` (0 errors).
- **Task 0:** Checked DB reachability (Neon unreachable, Docker not running) and env var names (`GITHUB_ID`, `GITHUB_SECRET`, `BACKEND_JWT_SECRET`, `TEST_DATABASE_URL` missing).
- **Task 1 (commit `db301f4`):** Added GitHub OAuth, keyed identity by `(provider, providerAccountId)` reusing `accounts` table, made `users.email` nullable (`frontend/drizzle/0001_nullable_user_email.sql`), removed guest UUID fallback (`AuthError` 401), protected all API routes, added `scripts/claim_demo_account.ts`.
- **Task 2:** Added `vitest.config.ts`, `src/__tests__/auth.test.ts`, `src/__tests__/auth-build-options.test.ts` (12/12 passing offline), saved output to `docs/day3/evidence/vitest_day3a.txt`, updated `.github/workflows/ci.yml`.
- **Task 3:** Added `docs/day3/MANUAL_AUTH_TEST.md`, updated `docs/DECISION_LOG.md` (`DEC-011`–`DEC-014`), updated `docs/V1_TO_V2_REPORT.md` (Section 10), updated `docs/day3/DAY3A_LOG.md`.

## Tasks Remaining
- Add `GITHUB_ID`, `GITHUB_SECRET`, `BACKEND_JWT_SECRET` to `frontend/.env.local` and run `docs/day3/MANUAL_AUTH_TEST.md` in a browser.
- Apply `frontend/drizzle/0001_nullable_user_email.sql` when Postgres is reachable.
- Day 3B: Unified Postgres (`pgvector`) + Next.js BFF token auth + `/api/verdict` per-user rate limit.

## Exact Next Command
```powershell
git status; git log --oneline -5
```

## Open Questions / Blockers
- Neon Postgres unreachable and Docker not running; guest UUID row count is `UNMEASURED`.
- `GITHUB_ID` and `GITHUB_SECRET` missing in dev env; browser OAuth flow is `PENDING`.
