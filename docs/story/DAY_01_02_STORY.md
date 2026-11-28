# Day 1 & 2 Story — Axiom Signal

> **Audience:** CS student re-reading before an interview. Plain language, short sentences.  
> **Evidence rule:** Every claim cites a repo file or commit. Unverified items are marked **[UNVERIFIED]**.

---

## 1. What V1 Was and How a Verdict Flowed

**Before** (`backend/graph/graph_utils.py`, `v1-reference` `5ddd846`, lines 9–12)
```python
"""
Axiom v0 - LangGraph Pipeline with Memory Integration
5-node decision pipeline: Memory Context -> Signal Framing -> Reality Check -> Verdict Synthesis -> Memory Store
"""
```
V1 ran 5 linear nodes: (1) Memory Context (read Redis), (2) Signal Framing (LLM call 1), (3) Reality Check (search + optional LLM call 2), (4) Verdict Synthesis (LLM call 3), (5) Memory Store (write Redis). One verdict made **2–3 LLM calls**.

**What was wrong (evidence)**  
V1 had no cost or token telemetry in reports, so actual LLM usage per verdict was unknown (`DAY1_REPORT.md`).

**What we changed**  
No pipeline change in Day 1; we measured V1 as-is (`HEAD` keeps the same 5-node flow in `backend/graph/graph_utils.py`, lines 9–12).

**Why this way**  
Measure before refactoring; changing nodes first hides the baseline (`DAY1_EXECUTION_LOG.md`). Alternative rejected: rewriting the graph before measuring.

**How we know it works**  
`docs/day1/evidence/working_tree_at_baseline_run.patch` archives the exact code measured.

**30-second explanation**  
Axiom Signal runs a question through five steps: load memory, frame the topic, search the web, synthesize a verdict, and save memory. Steps 2–4 call the LLM (2–3 calls total). On Day 1 we left the pipeline untouched to measure its baseline cost.

**What could still go wrong**  
If Redis is offline, Memory Context and Memory Store silently no-op without alerting the caller.

---

## 2. Baseline Measurements and What They Showed

**Before**  
Cannot be shown from git: the P0.1 document claiming **$0.00015 per verdict** is not in this repo (`DAY1_REPORT.md`).

**What was wrong (evidence)**  
25 baseline runs (`backend/eval/baseline/results_20261112_024841.json`) computed via `docs/day1/scripts/per_verdict_cost.py` (`per_verdict_cost.out.txt`):
```text
n_measured: 24 (excluded: AngularJS 1.x — no token data)
tokens_per_verdict: 12,573 (prompt_avg: 7,901 | completion_avg: 4,672)
cost_per_verdict_usd: $0.001994 ($0.075/$0.30 per 1M) | ratio_vs_p0_1: 13.3x
```
The P0.1 claim came from `backend/eval/model_benchmark_results.json`, which ran single ~660-token prompts (~$0.000133/task), whereas the real pipeline uses ~12,573 tokens across 2–3 calls.

**What we changed**  
Updated `DAY1_REPORT.md`, `docs/V1_TO_V2_REPORT.md`, and `docs/DECISION_LOG.md` (`ebeca45`) with 24-case numbers and marked "~16 verdicts/day" conditional on Groq's meter.

**Why this way**  
Using `n=24` avoids dividing zero-token failures into the mean. Alternative rejected: dividing by 25, which lowered cost to $0.001914 (`docs/day3/PRETASKS_LOG.md`).

**How we know it works**  
`python docs/day1/scripts/per_verdict_cost.py` reproduces `per_verdict_cost.out.txt` deterministically.

**30-second explanation**  
The claimed $0.00015 per verdict was 13.3x too low. It came from a tiny 660-token benchmark, whereas our multi-call pipeline averages 12,573 tokens ($0.001994). We wrote a script over the 24 measured baseline runs to fix the reports.

**What could still go wrong**  
Groq's internal TPD meter may count formatting or system tokens differently than the response usage field.

---

## 3. The P0.1 Audit: Which Claims Held, Which Did Not

**Before**  
Cannot be shown from git: P0.1 was an external summary; `v1-reference` (`5ddd846`) preserved the uncommitted P0.1 code.

**What was wrong (evidence)**  
P0.1 claimed Next.js -> FastAPI -> LangGraph -> Groq returned HTTP 200, `isDemo: false`, `verdict: "explore"`, `confidence: 0.7`, null visualization fields for DuckDB, and $0.00015 cost.

**What we changed**  
Added `scripts/e2e_p01.py` (`9989c7d`) to run one non-retryable E2E check and log `docs/day2/evidence/e2e_p01.json`:
```json
"status_code": 200, "latency_sec": 13.87, "isDemo": false,
"verdict": "explore", "confidence": 0.7, "token_usage": "UNMEASURED",
"claim_comparison": {"status": "MATCH", "verdict": "MATCH", "confidence": "MATCH"}
```
Structural fields matched; cost ($0.00015) and latency comparability did not hold.

**Why this way**  
One-shot script with zero retries protects Groq daily quota (`DAY2_EXECUTION_LOG.md`). Alternative rejected: looping E2E calls in CI.

**How we know it works**  
`docs/day2/evidence/e2e_p01.json` records the live run; `docs/V1_TO_V2_REPORT.md` labels 13.87 s a single sample with tokens UNMEASURED.

**30-second explanation**  
We ran one non-retryable E2E check against P0.1. Structural fields matched: HTTP 200, `explore`, confidence 0.7, and null graph fields. However, tokens were unmeasured and Redis/Postgres were offline, so it does not prove production readiness.

**What could still go wrong**  
One sample with offline memory does not predict latency or verdict stability under load.

---

## 4. Simulated Search Removed

**Before** (`backend/tools/web_search.py`, `v1-reference`, lines ~85–110)
```python
# 3. Simulation (Fallback 2 - The "Safety Net")
if not sources:
    sources = self._simulate_search(topic)
    provider = "simulation"
```

**What was wrong (evidence)**  
When Tavily and SerpAPI keys were missing, `_simulate_search` used `random.choice` to invent fake articles and URLs (`backend/tools/web_search.py`, `v1-reference`), causing the LLM to cite fake evidence.

**What we changed** (`backend/tools/web_search.py`, `HEAD`, `98cd42c`)
```python
if not sources:
    provider = "none"
return ToolOutput(tool_name=self.name, data={"sources": sources, "provider": provider},
                  confidence=0.9 if sources else 0.0)
```

**Why this way**  
Honest empty evidence is safer than fabricated URLs (`docs/DECISION_LOG.md`). Alternative rejected: keeping simulation behind a flag, risking fake data leaks.

**How we know it works**  
`backend/tests/test_day2_hardening.py` tests `WebSearchTool` without keys and asserts `sources == []` (`docs/day2/evidence/pytest_offline_v2.txt`, 21 passed).

**30-second explanation**  
V1 had a fallback generating fake articles with `random.choice` when API keys were missing, causing fabricated citations. We deleted it so missing keys return an empty list with zero confidence.

**What could still go wrong**  
If both Tavily and SerpAPI fail in production, verdicts will have zero web evidence.

---

## 5. Groq 429 Now Returns 503 Instead of a Fake Verdict

**Before** (`backend/graph/graph_utils.py`, `v1-reference`)  
Pipeline exceptions were caught generically or fell back to low-confidence defaults without HTTP status translation (`DAY2_EXECUTION_LOG.md`).

**What was wrong (evidence)**  
A Groq 429 (rate limit) was masked instead of surfacing an error, so callers could get a degraded verdict with HTTP 200 (`docs/V1_TO_V2_REPORT.md`).

**What we changed** (`backend/graph/graph_utils.py` & `backend/app.py`, `HEAD`, `4bcd0e5`, `3513ef2`)
```python
err_msg = str(e).lower()
if "rate limit" in err_msg or "429" in err_msg or "ratelimit" in err_msg:
    raise HTTPException(status_code=503,
        detail={"error": "llm_rate_limited", "message": "Groq rate limit hit."})
```
`frontend/src/app/api/verdict/route.ts` passes backend 503/500 errors through unchanged.

**Why this way**  
Returning 503 (`Service Unavailable`) tells the browser our upstream dependency is down, unlike 429 (`Too Many Requests`) (`docs/DECISION_LOG.md`). Alternative rejected: retrying on 429, which wastes quota.

**How we know it works**  
`backend/tests/test_day2_hardening.py` mocks a 429 and asserts HTTP 503 `llm_rate_limited` (`pytest_offline_v2.txt`). Frontend Vitest coverage is **[UNVERIFIED]** (Vitest not installed).

**30-second explanation**  
Before, Groq 429 rate limits could be swallowed into a guessed verdict. Now we return HTTP 503 `llm_rate_limited`, and Next.js passes that error straight to the UI.

**What could still go wrong**  
String matching (`"429"`, `"rate limit"`) will fall back to 500 if Groq changes its error wording.

---

## 6. `/health` vs `/ready` and Fail-Fast DB

**Before** (`backend/app.py`, `v1-reference`, lines 188–189)
```python
@app.get("/health")
@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}
```
`backend/database/engine.py` (`v1-reference`) silently fell back to SQLite `user_memory.db` whenever `DATABASE_URL` was unset.

**What was wrong (evidence)**  
`/health` returned 200 even if Postgres and Redis were down, and silent SQLite fallback in production risks data loss on container restarts (`docs/V1_TO_V2_REPORT.md` marks this RISK, not observed).

**What we changed** (`backend/app.py` & `backend/database/engine.py`, `HEAD`, `aac5375`)
```python
if not database_url and APP_ENV == "production":
    raise RuntimeError("FATAL: DATABASE_URL environment variable is required in production mode.")
```
Added `/ready` and `/api/ready` in `backend/app.py` to run `SELECT 1` on DB and ping Redis, returning 503 if either fails.

**Why this way**  
Separating liveness (`/health`) from readiness (`/ready`) stops load balancers from killing slow boots while blocking traffic when DB/Redis are down (`docs/DECISION_LOG.md`). Alternative rejected: putting DB checks in `/health`.

**How we know it works**  
`backend/tests/test_day2_hardening.py` verifies production startup raises without `DATABASE_URL`, dev falls back to SQLite with a warning, and `/ready` returns 503 on failure (`pytest_offline_v2.txt`).

**30-second explanation**  
`/health` checks process liveness; `/ready` tests Postgres and Redis and returns 503 if either fails. We also added fail-fast DB config: in production without `DATABASE_URL`, startup crashes immediately instead of using ephemeral SQLite.

**What could still go wrong**  
`/ready` only runs `SELECT 1`; it does not verify schema migrations.

---

## 7. Debug and Destructive Endpoints

**Before** (`backend/app.py`, `v1-reference`, lines ~175, ~795, ~809–835)
```python
@app.get("/api/test-broadcast")
async def test_broadcast(): ...
@app.get("/api/debug/state")
async def get_debug_state(userId: str = "default"): ...
```
Destructive routes (`/api/assistant/sync`, `/api/user/memory/prune`, `/api/user/memory/clear`) also had no auth (`docs/day2/ROUTE_INVENTORY.md`).

**What was wrong (evidence)**  
Anyone could dump internal state via `/api/debug/state`, spam WebSockets via `/api/test-broadcast`, or wipe memories via `DELETE /api/user/memory/clear`.

**What we changed** (`backend/app.py`, `HEAD`, `0e41597`, `5042bee`)
```python
def verify_admin_token(request: Request):
    header_token = request.headers.get("X-Admin-Token")
    if not expected_token or header_token != expected_token:
        raise HTTPException(status_code=403, detail="Forbidden: invalid or missing X-Admin-Token")
```
Removed `/api/debug/state` and `/api/test-broadcast`; protected sync/prune/clear with `verify_admin_token`; changed `/api/memory/search` hardcoded `0.85` similarity to `null`.

**Why this way**  
`X-Admin-Token` protects internal admin routes before full user auth arrives in Day 3 (`docs/DECISION_LOG.md`). Alternative rejected: deleting sync/prune routes completely.

**How we know it works**  
`backend/tests/test_day2_hardening.py` verifies 404 on removed routes and 403/200 on `X-Admin-Token` (`pytest_offline_v2.txt`).

**30-second explanation**  
V1 exposed unauthenticated debug routes leaking state and allowing anyone to wipe memory. We deleted the debug and test-broadcast routes and locked sync, prune, and clear behind `X-Admin-Token`.

**What could still go wrong**  
A single shared `ADMIN_TOKEN` has no per-user audit trail or expiry.

---

## 8. The Fabricated-Fields Bug in `journal/page.tsx`

**Before** (`frontend/src/app/journal/page.tsx`, `v1-reference`)
```typescript
export default async function JournalsPage() {
    const journals = await getJournals();
    return <JournalList journals={journals} />;
}
```
During Day 2 (`eff0211`, `46d806c`), we mistakenly added `journals as any` and then a `.map()` fabricating `userId: '0000...0001'`, `createdAt: new Date()`, `updatedAt: new Date()`, `slug: null`, `deletedAt: null`, `isArchived: false`.

**What was wrong (evidence)**  
Caught in review: fabricating `createdAt: new Date()` made every journal look newly created on every load (`docs/day3/PRETASKS_LOG.md`).

**What we changed** (`frontend/src/app/components/journal/JournalCard.tsx` & `journal/page.tsx`, `HEAD`, `743b68a`)
```typescript
export type JournalListItem = Pick<Journal, 'id' | 'title' | 'description' | 'icon' | 'color'> & {
    thoughtCount?: number;
};
```
`journal/page.tsx` passes `await getJournals()` directly as `JournalListItem[]`.

**Why this way**  
Narrowing the UI prop type keeps TypeScript strict without inventing fake DB fields (`docs/day3/PRETASKS_LOG.md`). Alternative rejected: `as any` cast.

**How we know it works**  
`npx tsc --noEmit` in `frontend/` exited with code 0 (`docs/day3/PRETASKS_LOG.md`).

**30-second explanation**  
In Day 2 we mistakenly fabricated `createdAt` and a hardcoded `userId` in `journal/page.tsx` to satisfy `Journal`. In review we defined a narrower `JournalListItem` type with only the six real DB fields and deleted the fake mapping.

**What could still go wrong**  
If `JournalCard` later needs `createdAt`, someone must add it to `getJournals()` rather than mocking it.

---

## 9. Security Holes Found (Still OPEN Until Day 3)

**Before** (`frontend/src/app/api/verdict/route.ts`, `v1-reference` & `HEAD`, lines ~10–20)
```typescript
const isDemoHeader = request.headers.get('x-axiom-demo-mode') === 'true';
```
*(No `getServerSession` check exists in `api/verdict/route.ts`.)*

**What was wrong (evidence)**  
`docs/day2/ROUTE_INVENTORY.md` (`0133860`) found three open holes: (1) demo login accepts any email **[UNVERIFIED: exact demo login handler lines not read in this session]**; (2) `ensureUser()` in `actions.ts` falls back to a shared guest UUID (`0000...0001`); (3) `/api/verdict` has no NextAuth session check or per-user rate limit.

**What we changed**  
Documented in `ROUTE_INVENTORY.md` and added NextAuth session + rate limit to Day 3 backlog (`docs/V1_TO_V2_REPORT.md`).

**Why this way**  
Day 2 focused on backend hardening and auditing surface area before changing auth flows in Day 3 (`DAY2_EXECUTION_LOG.md`). Alternative rejected: rushing untested auth changes.

**How we know it works**  
Not yet verified — documented as open Day 3 items in `docs/day2/ROUTE_INVENTORY.md`.

**30-second explanation**  
Our audit found three open frontend gaps: an unauthenticated `/api/verdict` proxy, a shared guest UUID fallback in `ensureUser()`, and permissive demo login. All three are logged for Day 3 NextAuth enforcement.

**What could still go wrong**  
Anyone who discovers `/api/verdict` before Day 3 can trigger unlimited backend LLM calls.

---

## 10. Embedding RAM Spike and Docker Results

**Before**  
Cannot be shown from git: `v1-reference` had no memory or container benchmark (`spikes/embedding_ram/`).

**What was wrong (evidence)**  
`spikes/embedding_ram/results.json` measured `all-MiniLM-L6-v2` memory usage:
```json
"load_time_sec": 52.6395, "rss_before_mb": 35.75,
"rss_loaded_mb": 372.84, "peak_rss_mb": 434.06, "rss_increase_mb": 398.31,
"median_single_ms": 12.51
```
434 MB peak RSS leaves little headroom in 512 MB containers, and 52.6 s load time breaks serverless timeouts.

**What we changed**  
Added `spikes/hosting_fit/` (`Dockerfile`, lazy-loaded fastembed `app.py`, `5f822de`). Docker runtime metrics are **[UNVERIFIED]** in `spikes/hosting_fit/instruction.md` (raw benchmark table not read here).

**Why this way**  
Measuring RSS empirically prevents OOM crashes after deployment (`DAY1_REPORT.md`). Alternative rejected: guessing RAM from model disk size.

**How we know it works**  
`spikes/embedding_ram/results.json` stores the measured numbers; Docker hosting results are **[UNVERIFIED]** here.

**30-second explanation**  
The local embedding model spikes RAM by ~398 MB to 434 MB peak and takes 52.6 s to load, making 512 MB containers tight and ruling out serverless functions. We added a lazy-loaded `fastembed` Docker spike to test lighter hosting.

**What could still go wrong**  
Lazy loading avoids boot timeouts, but the first user request after a cold start still pays load latency.

---

## Mistakes and Corrections in This Period

1. **Wrong 93% claim:** Early `DAY1_REPORT.md` claimed 13/14 (93%) category accuracy; recomputed from `results_20261112_024841.json` (exact recomputed percentage **[UNVERIFIED]** here).
2. **Wrong division by 25:** Early cost math divided 301,742 tokens by 25 instead of 24 measured cases, hiding the pre-LLM AngularJS failure (`per_verdict_cost.py`).
3. **Fabricated `journal/page.tsx` fields:** Added fake `userId`/`createdAt` in `46d806c`, caught and fixed with `JournalListItem` in `743b68a`.
4. **Vitest claimed blocked:** `frontend/package.json` has no `test` script and Vitest is not installed, so frontend unit tests are blocked (`DAY2_EXECUTION_LOG.md`).
5. **Inventory claimed "NextAuth session":** Early `ROUTE_INVENTORY.md` assumed NextAuth protected routes; fixed in `0133860` to show guest `ensureUser()` fallback.

---

## Still UNRESOLVED

1. **Token meter mismatch:** Run 1 completed 25 verdicts (~301,742 tokens) with zero 429s; Groq's internal TPD meter is unresolved.
2. **120B limit unverified:** Official Groq `/docs/models` lists 250K TPM vs `/docs/rate-limits` 8K TPM for both 20B and 120B (`MODEL_BENCHMARK_REVIEW.md`).
3. **CI never run on GitHub:** `.github/workflows/ci.yml` passed local YAML parsing only; no GitHub Actions run exists.
4. **E2E tokens unmeasured:** `docs/day2/evidence/e2e_p01.json` has `"token_usage": "UNMEASURED"`.
5. **Redis offline during E2E:** The live E2E pass ran with Redis down and Neon unreachable, so memory was not exercised.

---

## 10 Interview Questions with Honest Answers

1. **Why was real cost 13.3x higher than P0.1 claimed?** P0.1 used a 660-token benchmark ($0.000133), while the 2–3 call pipeline averages 12,573 tokens ($0.001994, 24 cases).
2. **Difference between `/health` and `/ready`?** `/health` checks liveness (200); `/ready` checks DB `SELECT 1` and Redis ping, returning 503 on failure.
3. **Why remove simulated search?** Random fake URLs caused fabricated citations; returning `[]` is honest when keys are missing.
4. **Why map Groq 429 to HTTP 503?** 503 tells the UI our upstream LLM is unavailable instead of returning a fake verdict.
5. **What does fail-fast DB mean?** In `APP_ENV=production` without `DATABASE_URL`, `engine.py` raises `RuntimeError` instead of using ephemeral SQLite.
6. **How did you fix `journal/page.tsx`?** Replaced fabricated `createdAt`/`userId` with a `Pick<Journal, ...>` `JournalListItem` type matching `getJournals()`.
7. **What auth gaps remain for Day 3?** `/api/verdict` lacks a NextAuth session check/rate limit, and `ensureUser()` uses a shared guest UUID.
8. **What did the embedding RAM spike show?** `all-MiniLM-L6-v2` peaks at 434.06 MB RSS (+398.31 MB) and loads in 52.6 s, making 512 MB containers tight.
9. **Does the E2E pass prove production readiness?** No—one sample with `token_usage: UNMEASURED`, Redis offline, and Neon unreachable.
10. **How do you test hardening offline?** `test_day2_hardening.py` mocks Groq 429s and missing keys (21 passed in `pytest_offline_v2.txt`).
