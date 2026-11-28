# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** `69195a2` (Task 3 doc commit pending immediately after this update)  
**Date:** 2026-11-28

## Status
- **Day 3A:** **COMPLETE** (GitHub OAuth sign-in, Neon `users`/`account` rows verified, journal creation, sign-out + `/journal` redirect verified, `../axiom-backup.bundle` created & verified).
- **Day 3B:** **COMPLETE** (BFF HS256 JWT, `backend/auth.py`, IDOR 404 ownership checks, `backend/repository.py`, middleware 307; two-account browser isolation remains **MANUAL PENDING** in `docs/day3/MANUAL_TWO_USER_TEST.md`).
- **Day 3C:** **COMPLETE** (Part 0 closeout + `DIRECT_ACCESS_AUDIT.md`; Task 1 per-user/global daily quota `usage_quota` + `usage_quota_global` with `0002_quota_tables.sql`; Task 2 `DAY_03_STORY.md` + glossary; Task 3 `DEC-020`, `V1_TO_V2_REPORT.md` Section 12, `ROUTE_INVENTORY.md` Quota column).

## Schema Migration Rule (IMPORTANT)
- **Do NOT run `drizzle-kit push` again.** Dev server uses `DATABASE_URL` from `frontend/.env.local` (Neon Postgres). All schema changes use `drizzle-kit generate` + `migrate` with committed SQL files.
- **Pending Neon migration:** Run `cd frontend; npx drizzle-kit migrate` with `DATABASE_URL` set to apply `frontend/drizzle/0002_quota_tables.sql`.

## Tasks Done (Day 3C)
- **Part 0 (`166e29a`):** Recorded unstaged `frontend/src/lib/auth.ts` `issuer` diff (left uncommitted pending user confirmation); verified `secrets_scan_tool_logs.txt` (no real secrets) and both backup bundles; wrote `docs/day3/DIRECT_ACCESS_AUDIT.md`; documented read-only Neon `SELECT` queries.
- **Task 1 (`e06015a`):** Added `usage_quota` + `usage_quota_global` tables + `0002_quota_tables.sql`; implemented atomic `reserveQuota`/`releaseQuota` in `frontend/src/lib/quota.ts`; enforced on `/api/verdict`, `/api/decide/analyze` (non-demo), and `/api/thoughts/analyze`; added 429/503 UI notices; added 8 quota Vitest tests (`49/49` Vitest total) + updated `.github/workflows/ci.yml`.
- **Task 2 (`69195a2`):** Expanded `docs/story/README.md` glossary (19 terms) and wrote `docs/story/DAY_03_STORY.md` (1,809 words).
- **Task 3:** Updated `DECISION_LOG.md` (`DEC-020`), `V1_TO_V2_REPORT.md` (Section 12), `ROUTE_INVENTORY.md` (`Quota (Day 3C)`), `DAY3C_LOG.md`, and `HANDOFF.md`.

## Tasks Remaining (Day 4 / Manual)
1. Confirm whether the unstaged `issuer: "https://github.com/login/oauth"` in `frontend/src/lib/auth.ts` should be committed or reverted.
2. Apply `frontend/drizzle/0002_quota_tables.sql` to Neon (`cd frontend; npx drizzle-kit migrate`).
3. Run manual two-user browser isolation test (`docs/day3/MANUAL_TWO_USER_TEST.md`).
4. Day 4: `pgvector` migration + `documents` table with Postgres RLS; Day 7: token ledger + concurrent quota test on real Postgres.
5. Push `v2-dev` to `origin` only when explicitly approved by the user.

## Exact Next Command
```powershell
cd frontend; npx drizzle-kit migrate
```
