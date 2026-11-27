# Day 3 Pre-Tasks HANDOFF

**Branch:** `v2-dev`  
**Last commit:** `0133860` (plus `docs/story/` commit)

## Done

- Pre-Tasks A–F completed (`743b68a`, `ebeca45`, `0133860`): `JournalListItem` narrowed (`tsc --noEmit` exit 0), 24-case cost recomputed ($0.001994/verdict, 12,573 tokens), `MODEL_BENCHMARK_REVIEW.md` & `ROUTE_INVENTORY.md` updated, `task_handlers.py` / `pytest.ini` diff vs `v1-reference` confirmed empty.
- Story documentation created under `docs/story/` (`README.md`, `DAY_01_02_STORY.md`, `STORY_LOG.md`).

## Remaining (Day 3)

- Enforce NextAuth session + per-user rate limit on Next.js `/api/verdict` and replace shared guest UUID fallback in `ensureUser()`.
- Install/configure Vitest for frontend route tests (currently blocked).
- Verify 120B vs 20B org-specific Groq rate limits and run E2E with Redis + Postgres active.

## Open questions

- Official Groq `models` vs `rate-limits` pages disagree on TPM (250K vs 8K) for both 20B and 120B; which table applies to this org is UNVERIFIED.
- Token meter mismatch (25 verdicts completed despite naive daily math) remains UNRESOLVED.
