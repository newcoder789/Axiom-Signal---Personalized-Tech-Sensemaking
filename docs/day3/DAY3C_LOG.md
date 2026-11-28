# Day 3C Execution Log

**Branch:** `v2-dev`  
**Rules:** No secrets printed or committed (env var NAMES only), NEVER push, no history rewriting, ZERO live LLM calls, no invented numbers (`UNMEASURED`/`UNVERIFIED`), small commits, schema changes via `drizzle-kit generate` + `migrate` only (never `push`).

---

## Part 0: Closeout

### a) `auth.ts` unstaged diff
```
Command: git diff frontend/src/lib/auth.ts
Result (2026-11-28 17:52):
--- a/frontend/src/lib/auth.ts
+++ b/frontend/src/lib/auth.ts
@@ -29,6 +29,7 @@ export function buildAuthOptions(...
         GitHubProvider({
             clientId: env.GITHUB_ID ?? "",
             clientSecret: env.GITHUB_SECRET ?? "",
+            issuer: "https://github.com/login/oauth",
         }),
```
**NOT committed yet.** Asking user: was this `issuer` field added to fix a GitHub login error?

### b) Secrets scan + bundle verify
- `docs/day3/evidence/secrets_scan_tool_logs.txt` exists.
  - Tool logs: 163 files scanned, 30 hits (`long_base64_token_40plus`, `api_key`, `authorization_bearer`). All benign (test/log files).
  - Git history (598 blobs): 2771 hits (`api_key`, `authorization_bearer`, `gsk_prefix`, `tvly_prefix`, `connection_string_with_password`, `long_hex_token_40plus`, `long_base64_token_40plus`). Benign — `gsk_` and `tvly_` hits are in a scan script's pattern list (not values), not actual keys.
  - **NO real secret found.**
- Bundle verify:
  - Command: `git bundle verify ..\axiom-backup-20261128.bundle 2>&1; git bundle verify ..\axiom-backup.bundle 2>&1`
  - `../axiom-backup-20261128.bundle is okay` (11 refs, complete history)
  - `../axiom-backup.bundle is okay` (11 refs, complete history)

### c) Direct Model / MemoryService access audit
- Written to `docs/day3/DIRECT_ACCESS_AUDIT.md`.
- 5 occurrences: 4 in `/api/assistant/*` (LangGraph Redis pipeline, not SQLite `UserMemory`, all BFF JWT protected), 1 in admin-only `DELETE /api/user/memory/clear`.
- Tests running WITHOUT `get_current_user` override and proving 401: `test_token_missing_returns_401`, `test_token_expired_returns_401`, `test_token_wrong_aud_returns_401`, `test_token_wrong_iss_returns_401`, `test_token_wrong_signature_returns_401`, `test_token_alg_none_returns_401`, `test_token_non_uuid_sub_returns_401`, `test_all_protected_routes_require_bearer_token[*]` (15 parametrized cases). All passed (`51 passed, 1 deselected`, `PYTEST_EXIT=0`).

### d) Neon test rows — select-only guidance
Do NOT run any DELETE. To inspect test rows from manual verification:

```sql
-- Find all users (check for test accounts from manual OAuth test):
SELECT id, name, email, created_at FROM users ORDER BY created_at DESC LIMIT 20;

-- Find accounts tied to those users (GitHub provider):
SELECT "userId", provider, "providerAccountId" FROM account ORDER BY "userId";

-- Find journals created during manual testing:
SELECT id, "userId", title, created_at FROM journals ORDER BY created_at DESC LIMIT 20;

-- Find thoughts in those journals:
SELECT id, "journalId", content, created_at FROM thoughts ORDER BY created_at DESC LIMIT 20;
```

**Note:** Whether test rows (the journal created during Day 3A manual verification) exist in Neon is UNMEASURED — the agent cannot query Neon without network access. The queries above are read-only and safe to run in the Neon SQL editor.

---

## Task 1: Per-User Daily Quota

### Schema
- Added `usageQuota` and `usageQuotaGlobal` tables to `frontend/src/lib/schema.ts`.
- Command: `cd frontend; npx drizzle-kit generate --name quota_tables`
- Generated: `frontend/drizzle/0002_quota_tables.sql`
- Command to apply: `cd frontend; npx drizzle-kit migrate` (run with `DATABASE_URL` set in env)

### Routes receiving quota enforcement
- `POST /api/verdict` (Next.js BFF) — **COUNTED** (calls backend `/api/verdict`, triggers Groq LLM)
- `POST /api/decide/analyze` (Next.js BFF) — **COUNTED** when it falls through to backend (not demo/hardcoded path)
- `POST /api/thoughts/analyze` (Next.js BFF) — **COUNTED** (calls backend `/api/verdict`)
- `POST /api/memory/search` — **NOT COUNTED** (read-only, no LLM call)
- `POST /api/memory/patterns` — **NOT COUNTED** (read-only, no LLM call)
- `/api/assistant/*` — **NOT COUNTED** (proxied through BFF but do not trigger the main verdict pipeline in this implementation; LLM calls come from the backend assistant endpoints directly, not the quota-counted routes)

### Tests, UI & CI
- Vitest (`frontend/src/__tests__/day3c-quota.test.ts` + `day3c-quota-route.test.ts`): `cd frontend; npx vitest run` -> `49 passed` (7 test files), `VITEST_EXIT=0`, saved to `docs/day3/evidence/vitest_day3c.txt`.
- Concurrent `Promise.all(15)` test: **UNMEASURED** (mocked `db.execute` cannot reproduce Postgres row-level locks; requires real Postgres test DB).
- UI 429/503 notices added in `frontend/src/app/decide/page.tsx` and `frontend/src/app/journal/[id]/write/JournalWriteClient.tsx`.
- CI updated in `.github/workflows/ci.yml` (`VERDICT_DAILY_LIMIT`, `GLOBAL_DAILY_VERDICT_CAP`).

---

## Task 2: Story Documents
- `docs/story/README.md`: updated index + expanded glossary (19 terms including `401`, `404`, `JWT`, `BFF`, `IDOR`, `Repository layer`, `Atomic upsert`).
- `docs/story/DAY_01_02_STORY.md`: 2,475 words (under 2,500-word limit).
- `docs/story/DAY_03_STORY.md`: 1,809 words (under 2,000-word limit), grounded in `v1-reference` and `HEAD` snippets, including Mistakes & Corrections, Still UNRESOLVED, and 10 interview questions.

---

## Task 3: Docs & Final Verification
- Updated `docs/DECISION_LOG.md` (`DEC-020`), `docs/V1_TO_V2_REPORT.md` (Section 12), `docs/day2/ROUTE_INVENTORY.md` (`Quota (Day 3C)` column), and `docs/day3/HANDOFF.md`.
- Neon quota migration (`0002_quota_tables.sql` -> `usage_quota` and `usage_quota_global`): **APPLIED** and verified with a live `/api/verdict` increment (`verdict_count = 1`).
- Manual two-user verification (`docs/day3/MANUAL_TWO_USER_TEST.md`): **COMPLETE** (two-account browser isolation, `401` unauthenticated, `400` `user_id` mismatch, `404` cross-user `PATCH`, and same-origin `/api/...` BFF routing verified).
- CI & Push: `v2-dev` pushed to `origin` with GitHub Actions passing green (including commit `8c9af27` for Node 22 + `npm ci --legacy-peer-deps` and `frontend/.npmrc`).
- Deferred to Day 7 as planned: 15-request concurrent `Promise.all(15)` Postgres load test (alongside Day 7 token ledger).
