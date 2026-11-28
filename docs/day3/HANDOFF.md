# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** `8c9af27` (plus this Day 3 completion doc update)  
**Date:** 2026-11-28

## Status
- **Day 3A:** **COMPLETE** (GitHub OAuth sign-in, Neon `users`/`account` rows verified, journal creation, sign-out + `/journal` redirect verified, `../axiom-backup.bundle` created & verified).
- **Day 3B:** **COMPLETE** (BFF HS256 JWT, `backend/auth.py`, IDOR 404 ownership checks, `backend/repository.py`, middleware 307; `docs/day3/MANUAL_TWO_USER_TEST.md` **COMPLETE** — two-account browser isolation, `401` unauthenticated, `400` `user_id` mismatch, `404` cross-user `PATCH`, and same-origin `/api/...` BFF routing verified).
- **Day 3C:** **COMPLETE** (Part 0 closeout + `DIRECT_ACCESS_AUDIT.md`; Task 1 per-user/global daily quota `usage_quota` + `usage_quota_global` with `0002_quota_tables.sql` **APPLIED** to Neon and verified with live `/api/verdict` increment `verdict_count = 1`; Task 2 `DAY_03_STORY.md` + glossary; Task 3 `DEC-020`, `V1_TO_V2_REPORT.md` Section 12, `ROUTE_INVENTORY.md` Quota column; CI passing green on `origin/v2-dev` including `8c9af27` for Node 22 + `--legacy-peer-deps`).

## Schema Migration Rule (IMPORTANT)
- **Do NOT run `drizzle-kit push` again.** Dev server uses `DATABASE_URL` from `frontend/.env.local` (Neon Postgres). All schema changes use `drizzle-kit generate` + `migrate` with committed SQL files.
- **Neon `0002_quota_tables.sql` status:** **APPLIED** (`usage_quota` and `usage_quota_global` created in Neon and verified with live `/api/verdict` increment `verdict_count = 1`).

## Tasks Done (Day 3C)
- **Part 0 (`166e29a`):** Recorded unstaged `frontend/src/lib/auth.ts` `issuer` diff (left uncommitted pending user confirmation); verified `secrets_scan_tool_logs.txt` (no real secrets) and both backup bundles; wrote `docs/day3/DIRECT_ACCESS_AUDIT.md`; documented read-only Neon `SELECT` queries.
- **Task 1 (`e06015a`, `a63504a`):** Added `usage_quota` + `usage_quota_global` tables + `0002_quota_tables.sql` (applied to Neon, live `/api/verdict` verified `verdict_count = 1`); implemented atomic `reserveQuota`/`releaseQuota` in `frontend/src/lib/quota.ts`; enforced on `/api/verdict`, `/api/decide/analyze` (non-demo), and `/api/thoughts/analyze`; added 429/503 UI notices; added 8 quota Vitest tests (`49/49` Vitest total) + updated `.github/workflows/ci.yml`.
- **Task 2 (`69195a2`):** Expanded `docs/story/README.md` glossary (19 terms) and wrote `docs/story/DAY_03_STORY.md` (1,809 words).
- **Task 3 (`4625a27`):** Updated `DECISION_LOG.md` (`DEC-020`), `V1_TO_V2_REPORT.md` (Section 12), `ROUTE_INVENTORY.md` (`Quota (Day 3C)`), `DAY3C_LOG.md`, and `HANDOFF.md`.
- **CI & Manual Verification (`8c9af27`):** Updated `.github/workflows/ci.yml` to Node 22 + `npm ci --legacy-peer-deps` and added `frontend/.npmrc`; `v2-dev` pushed to `origin` with GitHub Actions passing green. Completed `docs/day3/MANUAL_TWO_USER_TEST.md` (two-account browser isolation, `401` unauthenticated, `400` `user_id` mismatch, `404` cross-user `PATCH`, and same-origin `/api/...` BFF routing).

## Tasks Remaining (Day 4 / Day 7)
1. Confirm whether the unstaged `issuer: "https://github.com/login/oauth"` in `frontend/src/lib/auth.ts` should be committed or reverted.
2. Day 4: `pgvector` migration + `documents` table with Postgres RLS.
3. Day 7: Token ledger + 15-request concurrent `Promise.all(15)` Postgres quota load test.

## Exact Next Command
```powershell
git status --short; git log --oneline -6
```
