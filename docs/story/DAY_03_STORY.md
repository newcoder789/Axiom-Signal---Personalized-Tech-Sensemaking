# Day 3 Story — Security Hardening, Identity, BFF & Quota

> **Audience:** CS student who built this, re-reading before an interview.  
> **Scope:** Day 3A (real login, no guest), Day 3B (BFF JWT, IDOR, repository layer), Day 3C (daily verdict quota).  
> **Word budget:** Under 2,000 words. Every snippet is from `v1-reference` or `HEAD`.

---

## 1. Real Login & Removing the Guest Fallback (Day 3A)

### Before
```ts
// v1-reference: frontend/src/lib/auth.ts:12-30
CredentialsProvider({
  name: "Demo Login",
  async authorize(credentials) {
    if (!credentials?.email) return null;
    const existingUser = await db.query.users.findFirst({
      where: eq(users.email, credentials.email)
    });
    if (existingUser) return { id: existingUser.id, ... };
  }
})
```
```ts
// v1-reference: frontend/src/lib/actions.ts:21-33
export async function ensureUser() {
  const session = await getServerSession(authOptions);
  if (session?.user?.id) return session.user.id;
  let userId = '00000000-0000-0000-0000-000000000001';
```

### What was wrong (evidence)
1. **Anyone could log in as anyone:** typing any email created or returned that user with zero password check.
2. **Shared guest account:** unauthenticated requests fell back to UUID `00000000-0000-0000-0000-000000000001`, mixing all anonymous users' journals together.
3. **Open API routes:** `docs/day2/ROUTE_INVENTORY.md` showed Next.js routes (`/api/verdict`, `/api/thoughts`, `/api/journals`, `/api/decide/save`, `/api/thoughts/[id]`) had no session check.

### What we changed
```ts
// HEAD: frontend/src/lib/auth.ts (buildAuthOptions)
GitHubProvider({
  clientId: env.GITHUB_ID ?? "",
  clientSecret: env.GITHUB_SECRET ?? "",
})
// Demo Login only registered when DEMO_LOGIN_ENABLED==="true" && NODE_ENV!=="production"
```
```ts
// HEAD: frontend/src/lib/actions.ts (ensureUser)
export async function ensureUser(): Promise<string> {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) throw new AuthError(401, 'unauthenticated');
  return session.user.id;
}
```
- Keyed identity by `(provider, providerAccountId)` instead of email, and made `users.email` nullable (`frontend/drizzle/0001_nullable_user_email.sql`).
- Added `requireApiUserId()` + `handleApiAuthError()` to all protected Next.js routes (`401 {"error":"unauthenticated"}`).
- Added `frontend/src/middleware.ts` returning HTTP `307` to `/api/auth/signin` for 7 protected pages while keeping `/` and `/api/auth/*` public.

### Why this way
- Keying by `(provider, providerAccountId)` instead of email avoids account takeover if a GitHub user has no public email or changes their email (`DEC-011`, `DEC-014`).
- Returning `401` instead of guest fallback ensures zero silent data mixing (`DEC-012`).

### How we know it works
- Automated: `frontend/src/__tests__/auth.test.ts`, `auth-build-options.test.ts`, `auth-routes-and-jwt.test.ts`, `middleware.test.ts` (all pass).
- Live/DB: `docs/day3/MANUAL_AUTH_TEST.md` verified GitHub OAuth login in Neon (`users` & `account` rows created, guest UUID count = `0`, unauthenticated `/journal` redirects).

### 30-second explanation
"In V1, Demo Login accepted any email with no password check, and unauthenticated requests fell back to a single hardcoded guest UUID. We replaced that with GitHub OAuth keyed by `(provider, providerAccountId)`, made `email` nullable, removed the guest fallback so `ensureUser()` throws 401, and added Next.js middleware returning 307 on protected pages."

### What could still go wrong
- If `DEMO_LOGIN_ENABLED=true` is accidentally set in a staging environment where `NODE_ENV !== "production"`, Demo Login re-enables.

---

## 2. BFF HS256 JWT & Closing Direct Browser-to-FastAPI Calls (Day 3B)

### Before
```ts
// v1-reference: frontend/src/lib/memory.ts:3-5
import { API_BASE_URL } from './config';
const BACKEND_URL = API_BASE_URL; // http://localhost:8000 in browser
```
```python
# v1-reference: backend/app.py:48-55
origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
allow_origins=origins if frontend_url != "*" else ["*"]
```

### What was wrong (evidence)
- Browser components called FastAPI on port `8000` directly via `NEXT_PUBLIC_API_URL`, bypassing NextAuth.
- FastAPI had no user authentication on `/api/verdict`, `/api/memory/*`, `/api/journal`, `/api/thoughts/*`, or `/ws`, and trusted client-supplied `user_id` / `user_profile`.

### What we changed
```ts
// HEAD: frontend/src/lib/backendToken.ts
return await new SignJWT({})
  .setProtectedHeader({ alg: "HS256" })
  .setSubject(userId)
  .setIssuer("axiom-web")
  .setAudience("axiom-api")
  .setExpirationTime("60s")
  .sign(secret);
```
```python
# HEAD: backend/auth.py (get_current_user)
payload = jwt.decode(
  token, secret, algorithms=["HS256"],
  audience="axiom-api", issuer="axiom-web",
  options={"require": ["exp", "iss", "aud", "sub"]},
)
```
- Removed `NEXT_PUBLIC_API_URL` / `localhost:8000` from browser code (`config.ts`, `memory.ts`, `axiom.ts`).
- Added BFF routes `/api/memory/search` and `/api/memory/patterns` and attached `Authorization: Bearer` in `/api/verdict` and `/api/thoughts/analyze`.
- Protected FastAPI user endpoints with `Depends(get_current_user)` + `assert_matching_user_id` (`400` if body/query `user_id` mismatches token `sub`).
- Defaulted `CORS_ALLOWED_ORIGINS` to empty and closed `/ws` + `/ws/notifications` with `1008` without a valid token.

### Why this way
- Minting a 60-second HS256 JWT in the BFF avoids decrypting NextAuth JWE session cookies inside Python (`DEC-015`).

### How we know it works
- `backend/tests/test_day3b_security.py` (token matrix: valid, missing, expired, wrong `aud`/`iss`, wrong signature, `alg=none`, non-UUID `sub`, `user_id` mismatch `400`, WS `1008`, parametrized `401` over 15 protected routes).
- `frontend/src/__tests__/day3b-bff-and-idor.test.ts` verifies `/api/verdict` attaches a valid HS256 token and strips client `user_id`.

### 30-second explanation
"Previously the browser called FastAPI directly with no user auth. We put all backend calls behind Next.js BFF routes that verify the user's session, mint a 60-second HS256 JWT with `iss=axiom-web` and `aud=axiom-api`, and forward it to FastAPI. FastAPI rejects missing, expired, or `alg=none` tokens with 401 and closes unauthenticated WebSockets with 1008."

### What could still go wrong
- `BACKEND_JWT_SECRET` must be identical and at least 32 characters in both `frontend/.env.local` and `backend/.env`.

---

## 3. IDOR Ownership Checks & Single Repository Layer (Day 3B)

### Before
```ts
// v1-reference: frontend/src/app/api/thoughts/[id]/route.ts (PATCH)
// Updated thoughts row by id alone — no join on journals.userId
```
```python
# v1-reference: backend/app.py
# Routes queried SQLModel UserMemory / MemoryService directly without a unified layer
```

### What was wrong (evidence)
- `docs/day3/OWNERSHIP_AUDIT.md` found IDOR gaps in `getThoughtById`, `updateThought`, `getThoughtsByJournal`, `searchThoughts`, `submitFeedback`, `POST /api/decide/save`, and `PATCH /api/thoughts/[id]`.
- Any signed-in user could pass another user's thought/journal ID.

### What we changed
- Scoped every Drizzle thought query via `innerJoin(journals, eq(thoughts.journalId, journals.id))` + `eq(journals.userId, userId)` and returned HTTP `404` on non-owned resources (`DEC-017`).
- Consolidated FastAPI per-user persistence into `backend/repository.py` where every function requires `user_id` (`DEC-016`).

### Why this way
- Returning `404` instead of `403` prevents leaking whether a target ID exists (`DEC-017`).
- A single `repository.py` module makes ownership auditing one place instead of every route (`DEC-016`).

### How we know it works
- `frontend/src/__tests__/day3b-bff-and-idor.test.ts` (4 IDOR tests: read, update, feedback, save-into-B's-journal all return `404`).
- `backend/tests/test_day3b_security.py::test_repository_two_user_isolation` (SQLite in-memory two-user read/update/delete/search isolation) + `test_app_py_does_not_touch_per_user_models_directly`.
- **Two-user browser test:** `docs/day3/MANUAL_TWO_USER_TEST.md` — **MANUAL PENDING** (not yet run by user).

### 30-second explanation
"We audited every database operation and found that several thought and feedback endpoints only filtered by `thoughtId`, allowing IDOR across users. We added `journals.userId` ownership joins returning 404 to hide existence, and moved FastAPI per-user queries into a single `repository.py` module."

### What could still go wrong
- Assistant endpoints (`/api/assistant/summarize`, `/extract-actions`, `/contradictions`) still use `axiom.memory_manager.get_user_profile_summary(profile)` (Redis LangGraph profile store), documented in `docs/day3/DIRECT_ACCESS_AUDIT.md`.

---

## 4. Per-User & Global Daily Verdict Quota (Day 3C)

### Before
- `POST /api/verdict`, `POST /api/decide/analyze`, and `POST /api/thoughts/analyze` had no per-user or global daily rate limit.

### What was wrong (evidence)
- One authenticated user could exhaust the shared Groq free-tier budget (`200,000` TPD) for everyone.

### What we changed
```ts
// HEAD: frontend/src/lib/quota.ts
INSERT INTO usage_quota (user_id, day, verdict_count)
VALUES (${userId}, ${day}, 1)
ON CONFLICT (user_id, day) DO UPDATE
  SET verdict_count = usage_quota.verdict_count + 1
  WHERE usage_quota.verdict_count < ${VERDICT_DAILY_LIMIT}
RETURNING verdict_count
```
- Added `usage_quota` and `usage_quota_global` tables (`frontend/drizzle/0002_quota_tables.sql`).
- Enforced before calling FastAPI on `/api/verdict`, `/api/decide/analyze` (non-demo path), and `/api/thoughts/analyze`.
- Returns `429 {"error":"daily_quota_exceeded"}` + `Retry-After` (user limit, default `10` TARGET) or `503 {"error":"service_budget_exhausted"}` (global cap, default `40` TARGET).
- Calls `releaseQuota()` if FastAPI returns `500`/`503` or errors so failed runs cost no quota.
- Added user-facing notices in `decide/page.tsx` and `JournalWriteClient.tsx`.

### Why this way
- Atomic Postgres upsert avoids race conditions and works across stateless Next.js serverless instances without needing Redis (`DEC-020`).

### How we know it works
- `frontend/src/__tests__/day3c-quota.test.ts` (5 unit tests) and `day3c-quota-route.test.ts` (3 HTTP/release tests) pass offline (`49/49` Vitest total).
- Concurrent `Promise.all(15)` test is **UNMEASURED** (mocked `db.execute` cannot reproduce Postgres row locks).

### 30-second explanation
"To protect the shared Groq budget, we added `usage_quota` and `usage_quota_global` tables in Postgres and reserve a slot with an atomic `INSERT ... ON CONFLICT DO UPDATE ... WHERE verdict_count < limit RETURNING` before calling FastAPI. Over-limit users get 429, global exhaustion returns 503, and backend 500/503 failures decrement the counter so failed runs are free."

### What could still go wrong
- The default limits (`10` user, `40` global) are TARGET assumptions, not measured against Groq's meter, and count requests rather than tokens until Day 7's token ledger.

---

## Mistakes and Corrections (From Project Logs)
1. **Wrong 93% reduction claim (Day 1 -> Day 2):** Early summary misread baseline savings; corrected in `docs/V1_TO_V2_REPORT.md` using measured data.
2. **Per-verdict division by 25 instead of 24:** Run 1 had 25 runs but only 24 MEASURED token samples; recomputed in commit `ebeca45` (`12,573` tokens, `$0.001994`/verdict).
3. **Fabricated fields in `journal/page.tsx`:** Early UI stubbed `reasoningGraph`/`memory_matches`; caught in P0.1 audit and replaced with `null` pass-through.
4. **Wrongly claimed Vitest blocked:** Early Day 3A log said Vitest was blocked; resolved by installing `vite` devDependency (`3c9bf9f`).
5. **Inventory claiming "NextAuth session":** `ROUTE_INVENTORY.md` had stale auth notes; corrected with `file:line` audit (`0133860`) and `v2 Auth` column (`2b48fa1`).
6. **`POST /api/decide/save` & `/feedback` returned `400` before `401`:** Zod body parsing ran before `requireApiUserId()`, returning `400` on empty unauthenticated bodies; fixed by moving `requireApiUserId()` first (`bf56471`).

## Still UNRESOLVED
- **Groq TPD token meter mismatch:** 25 verdicts consumed `301,742` counted tokens yet did not trigger a `429` against a `200,000` TPD limit.
- **120B model limit unverified** in live runs.
- **CI never run on GitHub Actions** (only local `pytest`, `vitest`, and `tsc` verified).
- **E2E live tokens UNMEASURED** (`scripts/e2e_p01.py` single sample measured `13.87s` latency only).
- **Redis offline** during local verification (memory retrieval operated in fallback mode).
- **Two-account browser isolation** (`MANUAL_TWO_USER_TEST.md`) **MANUAL PENDING**.
- **Concurrent quota `Promise.all(15)`** **UNMEASURED** without a real Postgres test DB.

## 10 Interview Questions With Honest Answers
1. **Why not decrypt NextAuth's session cookie in FastAPI?** NextAuth uses JWE (encrypted cookies) with its own key-derivation; minting a 60s HS256 JWT in the BFF (`backendToken.ts`) decouples Python from NextAuth internals.
2. **Why `provider + providerAccountId` instead of `email`?** GitHub users can omit public email or change it; `(provider, providerAccountId)` is immutable per OAuth account.
3. **Why return `404` instead of `403` on IDOR?** `403` confirms the resource ID exists; `404` hides existence from unauthorized callers.
4. **How did you fix the `400` before `401` bug?** Moved `requireApiUserId()` above Zod `parse()` in `/api/decide/save` and `/api/thoughts/[id]/feedback`.
5. **Why atomic `INSERT ... ON CONFLICT DO UPDATE ... WHERE` for quota instead of `SELECT` then `UPDATE`?** Read-then-write has a race condition under concurrent requests; Postgres row-level locking on `ON CONFLICT` serializes increments atomically.
6. **Why Postgres for quota instead of an in-memory map?** Next.js serverless routes run across separate instances; in-memory counters reset per cold start and aren't shared.
7. **Why release quota on backend `500`/`503`?** A failed upstream run didn't deliver a verdict and shouldn't penalize the user's daily budget.
8. **What happens if `BACKEND_JWT_SECRET` is weak or missing?** `backendToken.ts` and `backend/auth.py` both refuse secrets under 32 characters and fail closed (`401`/error).
9. **Are your quota numbers (`10`/`40`) empirically derived?** No — they are TARGET assumptions documented in code comments until Day 7's token ledger measures real token burn.
10. **What is still unverified?** Two-user browser test, concurrent Postgres `Promise.all(15)` quota lock, Redis-backed memory in live E2E, and GitHub Actions CI execution.
