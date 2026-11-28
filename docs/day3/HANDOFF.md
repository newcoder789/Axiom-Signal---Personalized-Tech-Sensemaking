# Day 3 Handoff

**Branch:** `v2-dev`  
**Last Commit:** `74b5fd9` (Task 5 doc commit pending immediately after this update)  
**Date:** 2026-11-28

## Status
- **Day 3A:** **COMPLETE** (GitHub OAuth sign-in, Neon `users`/`account` rows verified, journal creation, sign-out + `/journal` redirect verified, `../axiom-backup.bundle` created & verified, 12/12 Vitest + 10/10 API `401` checks passed).
- **Day 3B:** **COMPLETE** (offline automated checks green: `tsc --noEmit` exit `0`, Vitest `41/41`, Pytest `51 passed, 1 deselected`; two-account browser isolation remains **MANUAL PENDING** in `docs/day3/MANUAL_TWO_USER_TEST.md`).

## Schema Migration Rule (IMPORTANT)
- **Do NOT run `drizzle-kit push` again.** Dev server uses `DATABASE_URL` from `frontend/.env.local` (Neon Postgres). From now on, all schema changes must use `drizzle-kit generate` plus `migrate` with migration SQL files committed.

## Tasks Done (Day 3B)
- **Part 0 Housekeeping (`bf56471`):** Verified `secrets_scan_tool_logs.txt` and git bundles; moved dev scripts to `scripts/dev/`; fixed `tsconfig.json` for clean `tsc --noEmit` (exit `0`); added `frontend/src/middleware.ts` (`307` redirect on 7 protected pages); added 15 Vitest route/identity tests + 9 middleware tests.
- **Task 2 (`29415cd`):** Added `frontend/src/lib/backendToken.ts` (60s HS256 BFF JWT via `jose`) and `backend/auth.py` (`PyJWT`); protected FastAPI user endpoints with `Depends(get_current_user)` + `assert_matching_user_id`; defaulted `CORS_ALLOWED_ORIGINS` to empty; closed `/ws` + `/ws/notifications` with `1008`; proxied `/api/memory/search` and `/api/memory/patterns` through Next.js BFF; removed client `NEXT_PUBLIC_API_URL` / `localhost:8000` calls.
- **Task 3 (`9fb266c`):** Created `docs/day3/OWNERSHIP_AUDIT.md`, `backend/repository.py`, and enforced `journals.userId` ownership across Drizzle actions and Next.js routes returning `404` on non-owned resources.
- **Task 4 (`74b5fd9`):** Added `backend/tests/test_day3b_security.py`, `frontend/src/__tests__/day3b-bff-and-idor.test.ts`, updated `test_day2_hardening.py` / `test_p0_integration.py` auth overrides, and updated `.github/workflows/ci.yml`.
- **Task 5:** Updated `DECISION_LOG.md` (`DEC-015`..`DEC-019`), `V1_TO_V2_REPORT.md` (Section 11), `ROUTE_INVENTORY.md` (`v2 Auth`), `MANUAL_TWO_USER_TEST.md`, `DAY3B_LOG.md`, and `HANDOFF.md`.

## Tasks Remaining (Day 3C / Next)
1. Run manual two-user browser isolation test (`docs/day3/MANUAL_TWO_USER_TEST.md`).
2. Add per-user rate limiting on `/api/verdict` (Day 3C).
3. Plan & execute `pgvector` migration + Day 4 `documents` table with Postgres RLS.
4. Push `v2-dev` to `origin` only when explicitly approved by the user.

## Exact Next Command
```powershell
git status --short; git log --oneline -8
```
