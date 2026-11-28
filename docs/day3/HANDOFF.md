# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** (Day 3A closeout; Day 3B in progress)  
**Date:** 2026-11-28

## Status
- **Day 3A:** **COMPLETE** (GitHub OAuth sign-in, Neon `users`/`account` rows verified, journal creation, sign-out + `/journal` redirect verified, `../axiom-backup.bundle` created & verified, 12/12 Vitest + 10/10 API `401` checks passed).
- **Day 3B:** **IN PROGRESS** (Part 0 Housekeeping -> Task 2 BFF JWT -> Task 3 IDOR & `repository.py` -> Task 4 Tests -> Task 5 Docs).

## Schema Migration Rule (IMPORTANT)
- **Do NOT run `drizzle-kit push` again.** Dev server uses `DATABASE_URL` from `frontend/.env.local` (Neon Postgres). From now on, all schema changes must use `drizzle-kit generate` plus `migrate` with migration SQL files committed.

## Tasks Remaining (Day 3B)
- Part 0 Housekeeping (secrets scan check, bundle verify, `scripts/dev/`, `tsconfig.json` clean `tsc --noEmit`, Vitest mapping, `frontend/middleware.ts`).
- Task 2: BFF HS256 JWT (`frontend/src/lib/backendToken.ts`), `backend/auth.py`, apply to FastAPI routes, proxy routes, remove client `NEXT_PUBLIC_API_URL`, CORS empty default, `/ws` 1008.
- Task 3: `docs/day3/OWNERSHIP_AUDIT.md`, fix IDOR (404), `backend/repository.py` + static test.
- Task 4: Offline pytest & vitest + `.github/workflows/ci.yml`.
- Task 5: `docs/day3/MANUAL_TWO_USER_TEST.md`, `DECISION_LOG.md`, `V1_TO_V2_REPORT.md`, `ROUTE_INVENTORY.md`.
