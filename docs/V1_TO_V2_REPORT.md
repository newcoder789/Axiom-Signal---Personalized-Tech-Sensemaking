# V1 TO V2 ARCHITECTURAL TRANSITION REPORT

**Status:** DRAFT (Day 2 Interim — E2E Status: PENDING live execution)  
**Base Commit (V1 Reference):** `v1-reference` (`5ddd846`)  
**Development Branch:** `v2-dev`  
**Date:** 2026-11-14  

---

## 1. What V1 Is: System Architecture & Implementation

Axiom V1 is an automated technology evaluation engine designed to ingest developer context and a target technical topic, query real-time market/freshness signals, evaluate trade-offs against historical memory, and emit an opinionated verdict (`pursue`, `explore`, `watchlist`, `ignore`).

### V1 Runtime Architecture Diagram

```mermaid
flowchart TD
    Client["Browser / Next.js Client"] -->|HTTP POST /api/verdict| NextBFF["Next.js Route Handler (BFF)"]
    Client -.->|Direct fetch /api/memory/*| FastAPIServer["FastAPI Server (:8000)"]
    
    NextBFF -->|HTTP POST /api/verdict| FastAPIServer
    
    subgraph BackendEngine ["FastAPI Application & Pipeline"]
        FastAPIServer --> AxiomPower["AxiomWithPower Wrapper"]
        AxiomPower --> LangGraphApp["LangGraph State Machine"]
        
        subgraph PipelineNodes ["Sequential Graph Execution"]
            N0["Node 0: Load Memory Context"] --> N1["Node 1: Signal Framing (LLM Call 1)"]
            N1 --> N2["Node 2: Reality Check (LLM Call 2)"]
            N2 --> N3["Node 3: Verdict Synthesis (LLM Call 3)"]
            N3 --> N4["Node 4: Memory Store"]
        end
        
        LangGraphApp --> PipelineNodes
        N2 -.->|Direct Execution| Tools["Tool Orchestrator"]
    end
    
    subgraph StorageSystems ["Multi-Store Persistence (V1)"]
        Tools -->|Query Web| TavilyAPI["Tavily Search API"]
        N0 <-->|Redis Vector Search| RedisDB["Upstash Redis (LTM/STM)"]
        N4 -->|Store Vectors| RedisDB
        FastAPIServer <-->|SQLModel ORM| SQLiteDB["Local SQLite (user_memory.db)"]
        DataBridge["Data Bridge Worker (2 min loop)"] <-->|Sync 50 rows| SQLiteDB
        DataBridge <-->|Remote Postgres| NeonDB["Neon Postgres (Primary Web DB)"]
    end
    
    PipelineNodes -->|API Calls (Groq SDK)| GroqAPI["Groq Cloud (openai/gpt-oss-20b)"]
```

### Node Attribution & LLM Execution Model
Across a single verdict execution, V1 makes **2 to 3 sequential LLM calls**:
1. **Node 0 (`memory_context_node`):** Queries Redis Vector Search for similar user traits, patterns, and past decisions. (0 LLM calls).
2. **Node 1 (`signal_framing_node`):** Executes `SIGNAL_FRAMING_PROMPT` on Groq to categorize the topic into technical domain and assess clarity. (1 LLM call).
3. **Node 2 (`reality_check_node`):** Synchronously runs the `ToolOrchestrator` (Freshness Checker, Market Signal, Friction Estimator, Web Search) and executes `REALITY_CHECK_PROMPT` on Groq to score feasibility, market signal, and hype. (1 LLM call).
4. **Node 3 (`verdict_node`):** Evaluates deterministic contract rules (e.g. freshness outdated -> watchlist). If rules trigger, short-circuits with 0 additional LLM calls; if mixed signals exist, invokes `VERDICT_PROMPT_WITH_MEMORY` on Groq. (0 to 1 LLM calls).
5. **Node 4 (`memory_store_node`):** Persists verdict and state embeddings to Redis. (0 LLM calls).

**Total Tokens per Verdict:** Mean **12,573 tokens** (Run 1 consumed 301,742 tokens over 24 MEASURED cases; AngularJS 1.x has none).

---

## 2. V1 Measured Empirical Facts (Day 1 Evidence)

All metrics below are derived directly from saved Day 1 output files:

| Metric | Measured Value | Evidence Source |
|:---|---:|:---|
| **Baseline Pass Rate (Raw)** | **18 / 25 (72.0%)** | `backend/eval/baseline/results_20261112_024841.json` |
| **Baseline Pass Rate (Clean)** | **14 / 20 (70.0%)** | `DAY1_REPORT.md:L96` |
| **Hype Tech Accuracy** | **1 / 1 (100.0%)** | `DAY1_REPORT.md:L118` |
| **Dead Tech Accuracy** | **4 / 6 (66.7%)** | `DAY1_REPORT.md:L119` |
| **Vaporware Accuracy** | **5 / 6 (83.3%)** | `DAY1_REPORT.md:L120` |
| **Solid Tech Accuracy** | **5 / 6 (83.3%)** | `DAY1_REPORT.md:L121` |
| **Edge Cases Accuracy** | **3 / 6 (50.0%)** | `DAY1_REPORT.md:L122` |
| **Prompt Tokens (Run 1 Total)** | **189,622 tokens** | `results_20261112_024841.json` |
| **Completion Tokens (Run 1 Total)**| **112,120 tokens** | `results_20261112_024841.json` |
| **Total Tokens Consumed (Run 1)**| **301,742 tokens** | `results_20261112_024841.json` |
| **Tokens per Verdict (Mean)** | **12,573 tokens** | Computed (`301,742 / 24` MEASURED; `docs/day1/scripts/per_verdict_cost.py`) |
| **Median Case Latency** | **43.82 s** | `DAY1_REPORT.md:L102` |
| **P95 Case Latency** | **54.85 s** | `DAY1_REPORT.md:L103` |
| **Cases Exceeding 60s Timeout** | **1 case** (`Backbone.js`: 63.88s) | `DAY1_REPORT.md:L104` |
| **Measured Cost per Verdict** | **$0.001994** | `docs/day1/scripts/per_verdict_cost.py` ($0.047858 / 24 MEASURED) |
| **P0.1 Claimed Cost per Verdict** | $0.00015 | P0.1 verification docs (**13.3× the P0.1 claim**) |
| **FastAPI Idle Peak RSS (Windows)**| **589.31 MB** | `spikes/embedding_ram/results.json` |
| **Embedding Peak RSS (`sentence-transformers`)** | **434.06 MB** (Load: 52.64s) | `spikes/embedding_ram/results.json` |
| **Embedding Peak RSS (`fastembed`)** | **227.21 MB** (Load: 2.15s) | `spikes/embedding_ram/results.json` |
| **Docker Fit Peak RAM (`0.1 vCPU`)** | **249.4 MiB / 512 MiB** (p50: 998.74ms) | `docs/commands.md` |
| **Docker Fit Peak RAM (`1.0 vCPU`)** | **250.4 MiB / 512 MiB** (p50: 94.00ms) | `DAY1_REPORT.md:L220-224` |
| **P0.1 Offline Test Suite** | **5 / 5 PASS** (1 deselected live) | `docs/P0_1_VERIFICATION_REPORT.md` |
| **P0.1 End-to-End Live Claim** | **PENDING (Task 7)** | `docs/day2/evidence/e2e_p01.json` |

---

## 3. V1 Problems & Deficiencies

| Problem / Defect | Evidence (File:Line / Metric) | Severity | Status After Day 2 | Planned Fix & Day |
|:---|:---|:---:|:---:|:---|
| **Eager Model Load at Import** | `backend/graph/graph_utils.py:19` imports PyTorch / `SentenceTransformer` at top-level; 589 MB idle RAM. | HIGH | OPEN | Day 4: Lazy-load ONNX `fastembed`. |
| **2-3 Sequential LLM Calls per Verdict** | `graph_utils.py:441, 673, 1010` (mean 12,573 tokens/verdict over 24 MEASURED; 43.8s latency). | HIGH | OPEN | Day 4: Collapse into 1 structured LLM call with pre-retrieved context. |
| **Guardrail Text Leaking into Reasoning** | `graph_utils.py:1047, 1051` appends `[Confidence dampened...]` directly to user reasoning string. | MEDIUM | OPEN | Day 4: Move internal guardrail telemetry to metadata ledger. |
| **No Schema Retry on Output Failure** | Case 1.04 `AngularJS 1.x` failed completely due to Pydantic validation error. | MEDIUM | OPEN | Day 4: Structured tool calling / schema repair retry loop. |
| **Fallback Verdict Masking 429s** | In Run 2 case 2.09+, 429 exceptions were caught and emitted as synthetic `watchlist` verdicts. | CRITICAL | **FIXED** (Task 3) | Propagated as HTTP 503 `llm_rate_limited` with `retry_after_seconds`. |
| **Open Destructive Endpoints** | `backend/app.py:835` `/api/user/memory/clear` had no authentication. | HIGH | **FIXED** (Task 4) | Interim `X-Admin-Token` protection added; 404 when disabled. |
| **Simulated Search Fallback** | `backend/tools/web_search.py:106-150` generated fake URLs via `random.choice`. | CRITICAL | **FIXED** (Task 2) | Removed simulation; returns deterministic empty state. |
| **Duplicated & Fragile Stores** | SQLite (`user_memory.db`) + Redis (Vectors) + Neon Postgres synced via 2-min timer loop (`data_bridge.py`). | HIGH | OPEN | Day 3: Consolidate into single Postgres instance (`pgvector` + FTS). |
| **Memory Keyed by Free-Text Hash** | `backend/graph/graph_utils.py:233` hashes `user_profile` string; minor typo breaks memory identity. | MEDIUM | OPEN | Day 3: Relational user ID from session. |
| **Browser Bypassing BFF** | `frontend/src/lib/memory.ts:43, 64` calls `localhost:8000` directly from browser components. | MEDIUM | OPEN | Day 3: Route all client calls through Next.js BFF route handlers. |
| **No Operational Readiness Check** | `/health` returned 200 OK without verifying DB or LLM credentials. | MEDIUM | **FIXED** (Task 5) | Added `/ready` endpoint with DB probe and config verification. |
| **Silent SQLite Fallback in Production** | `backend/database/engine.py:25` swallowed DB errors; fell back silently to ephemeral SQLite. | HIGH | **FIXED** (Task 5) | Introduced `APP_ENV=production` fail-fast validation. |
| **Broken Legacy Eval Harness** | `backend/eval/eval_fun.py` failed 16/25 cases due to invalid imports. | LOW | **FIXED** (Day 1) | Replaced by `backend/eval/baseline/run_baseline.py`. |
| **TPD Token Meter Divergence** | Run 1 consumed 301,742 tokens with 0 rate limits; Run 2 tripped at 198,127 tokens. | MEDIUM | **UNRESOLVED** | Documented limitation: Groq rolling 24-hr window behavior. |

> [!NOTE]
> **TPD meter vs counted tokens: UNRESOLVED** (counted 301,742 in Run 1 with no 429; Groq reported 198,127 used at Run 2 case 9). The rolling-window explanation in DAY1_REPORT.md does not reconcile with those numbers; marked as **explanation not verified**.

---

## 4. V2 Target Architecture

```mermaid
flowchart TD
    Client["Browser Client"] -->|HTTPS + Session Cookie| NextBFF["Next.js Route Handlers (BFF)"]
    
    subgraph SecurityBoundary ["Security & Auth Gateway"]
        NextBFF -->|Mint Short-Lived JWT / HMAC| Gateway["API Gateway / Auth Middleware"]
        Gateway --> FastAPIV2["FastAPI Server (V2)"]
    end
    
    subgraph SingleStore ["Unified Storage Engine (Postgres)"]
        FastAPIV2 <-->|pgvector + pg_trgm| PostgresMaster["Single Postgres Database"]
        PostgresMaster --> Vectors["Embeddings (pgvector)"]
        PostgresMaster --> FTS["Full-Text Search (tsvector)"]
        PostgresMaster --> Relational["Relational Decisions & Feedback"]
    end
    
    subgraph PipelineV2 ["Streamlined Single-Call Pipeline"]
        FastAPIV2 --> DetermGate["Deterministic Rule Gate (Code Only)"]
        DetermGate --> HybridRetrieval["Hybrid RRF Retrieval (ONNX FastEmbed)"]
        HybridRetrieval --> UnifiedLLM["Single Structured LLM Call (Groq / Llama 3.3)"]
        UnifiedLLM --> CostLedger["Cost & Token Ledger Telemetry"]
    end
```

### Key V2 Components (Status: PLANNED)
1. **Single Database (Postgres with `pgvector` + FTS):** Drop local SQLite and Redis. Unify relational tables, full-text keyword indices, and embedding vectors into a single Postgres database (`PLANNED`).
2. **Hybrid Retrieval with Reciprocal Rank Fusion (RRF):** Combine keyword search (`tsvector`) and semantic similarity (`pgvector`) using RRF (`PLANNED`).
3. **BFF Authentication:** Next.js route handlers mint a short-lived internal JWT token verified by FastAPI (`PLANNED`).
4. **Local ONNX Embeddings (`fastembed`):** Lazy-loaded ONNX runtime replacing PyTorch `sentence-transformers` (`PLANNED`).
5. **Single Structured LLM Call:** Eliminate sequential 3-call chain. Use code-based rule gates for pre-checks and 1 structured LLM call for synthesis (`PLANNED`).
6. **Continuous Ingestion:** Scheduled background worker for tech RSS feeds (`PLANNED`).

---

## 5. Architectural Component Lifecycle: What Stays / Changes / Drops

| Component | V1 Implementation | V2 Plan | Action | Linked Decision |
|:---|:---|:---|:---:|:---:|
| **Embedding Runtime** | PyTorch `sentence-transformers` (434 MB) | ONNX Runtime `fastembed` (227 MB) | **CHANGES** | DEC-001 |
| **Model Selection** | `openai/gpt-oss-20b` (on-demand dev) | Evaluate `llama-3.3-70b-versatile` | **CHANGES** | DEC-002 |
| **Storage Architecture**| SQLite + Upstash Redis + Neon Postgres | Unified Postgres (`pgvector` + FTS) | **DROPS / UNIFIES** | DEC-003 |
| **Web Search Fallback**| `_simulate_search` (random URLs) | Deterministic empty state | **DROPPED** | DEC-004 |
| **Rate Limit Handling**| Masked as `watchlist` verdict | HTTP 503 `llm_rate_limited` | **CHANGED** | DEC-005 |
| **Admin Endpoints** | Public open endpoints | `X-Admin-Token` -> Session Auth | **CHANGED** | DEC-006 |
| **Liveness & Readiness**| Monolithic `/health` | Split `/health` & `/ready` | **CHANGED** | DEC-007 |
| **Database Failover** | Silent SQLite fallback in prod | Fail-fast in production | **CHANGED** | DEC-008 |
| **Pipeline Chain** | 3 sequential LLM invocations | 1 structured LLM invocation | **CHANGES** | Roadmap Day 4 |
| **Client Routing** | Direct browser-to-FastAPI calls | All traffic through Next.js BFF | **DROPPED** | Roadmap Day 3 |

---

## 6. Performance & Operational Metrics

| Metric | V1 Measured | V2 TARGET | Reasoning for Target |
|:---|---:|---:|:---|
| **LLM Calls per Verdict** | 2 to 3 sequential calls | **1 call** | Eliminates intermediate node roundtrips and token re-ingestion. |
| **Tokens per Verdict** | 12,573 tokens | **< 3,500 tokens** | Pre-filtering and single structured output prompt. |
| **Cost per Verdict** | $0.001994 | **< $0.000600** | Proportional to 70% token reduction at standard rates. |
| **P95 Latency** | 54.85 s | **< 8.00 s** | Removing 2 network hops and PyTorch cold-start overhead. |
| **FastAPI Idle RSS** | 589.31 MB | **< 280.00 MB** | Removing PyTorch from backend memory space. |
| **Storage Engines** | 3 (SQLite, Redis, Postgres) | **1 (Postgres)** | Replaces multiple synchronization loops and reduces split-brain data risks. |

---

## 7. Roadmap & Milestone Acceptance

| Phase | Objective | Status | Acceptance Proof |
|:---|:---|:---:|:---|
| **Day 1** | Baseline Truth & Hardware Constraints | **DONE** | `DAY1_REPORT.md` + 25-case baseline results. |
| **Day 2** | Honesty, Hardening & Test Infrastructure | **DONE** | 21/21 offline tests passing, CI workflow, audit reports. |
| **Day 3** | Unified Storage & BFF Security | **IN PROGRESS** | Day 3A: GitHub OAuth added, guest UUID fallback removed, all API routes protected (code-level). Browser test PENDING (GITHUB_ID/SECRET not yet in dev env). Day 3B: Postgres migration + pgvector TBD. |
| **Day 4** | Pipeline Redesign (1-Call Synthesis) | NOT STARTED | Single LLM invocation graph with < 3,500 tokens/case. |
| **Day 5** | Continuous Ingestion & Polishing | NOT STARTED | Automated feed worker, UI confidence dials, final eval. |

---

## 8. P0.1 End-to-End Live Claim Verification

On Day 1, P0.1 claimed that `Next.js -> FastAPI -> LangGraph -> Groq -> Next.js` executed end-to-end and returned HTTP 200, `isDemo: false`, `verdict: "explore"`, `confidence: 0.7`, and `null` visualization fields for the prompt:
> *"Should I adopt DuckDB for in-memory analytics in our Python backend?"*

On Day 2 (Task 7), this claim was verified live using `scripts/e2e_p01.py` with zero retries under strict quota controls. The request succeeded in **13.87 seconds**. That latency is a **single sample**, tokens were **UNMEASURED**, and it is **not comparable** to the Run 1 baseline median (**43.82 s**, n=25). Evidence is recorded in [e2e_p01.json](file:///c:/Users/aryan/Desktop/TheFolder/some/ml/genai/Axiom%20Signal%20%E2%80%94%20Personalized%20Tech%20Sensemaking/docs/day2/evidence/e2e_p01.json).

> [!IMPORTANT]
> **Live Verification Scope:** This E2E test represents **one single sample** executed while the remote Neon Postgres database was unreachable (`/ready` database check failed) and Redis was offline. Consequently, the memory retrieval and storage nodes operated in fallback mode (empty context) and were **not exercised** during this test run.

| Field | P0.1 Claim | Day 2 Live Measured | Match? | Notes |
|:---|:---|:---|:---:|:---|
| **HTTP Status** | `200` | `200` | **MATCH** | Returned successfully |
| **`isDemo`** | `false` | `false` | **MATCH** | Live backend output |
| **`verdict`** | `"explore"` | `"explore"` | **MATCH** | Matches claim exactly |
| **`confidence`** | `0.7` | `0.7` | **MATCH** | Matches claim exactly |
| **`reasoningGraph`** | `null` | `null` | **MATCH** | Visualization field is null |
| **`confidenceHistory`** | `null` | `null` | **MATCH** | Visualization field is null |
| **`memory_matches`** | `null` | `null` | **MATCH** | Visualization field is null |
| **Model** | `openai/gpt-oss-20b` | `openai/gpt-oss-20b` | **MATCH** | Configured model in backend `.env` |
| **Latency** | Unmeasured | `13.87s` | **MEASURED (single sample; tokens UNMEASURED; not comparable to baseline median 43.82 s)** | Recorded in `e2e_p01.json` |

---

## 9. Honest Limitations & Open Questions

1. **P0.1 Cost Claim Origin vs Pipeline Reality:** The claimed cost of ~$0.00015/verdict originated in `model_benchmark_results.json` where single-call tasks were evaluated with small prompts:
   - For example, Task T1 recorded `est_input_tokens: 661`, `est_output_tokens: 229`. At list rates ($0.075/1M prompt, $0.30/1M completion):
     $$\text{Cost} = (661 \times 0.000000075) + (229 \times 0.00000030) = 0.0000496 + 0.0000687 \approx \$0.000118$$
   - In the actual Axiom V1 pipeline, however, 2 to 3 sequential LangGraph calls were executed per verdict. Over the 24 MEASURED cases: prompt average **7,901**, completion average **4,672**, **12,573 tokens/verdict**. Empirical cost **$0.001994/verdict** — **13.3× the P0.1 claim** of $0.00015, and **about 15× the benchmark's own 20B average** ($0.000133).
2. **Multi-Store Degradation Risks:** In local and containerized setups:
   - **Ephemeral SQLite Risk (RISK, not observed):** In containerized deployments without persistent volume mounts, restarts risk data loss if relying on local SQLite fallback.
   - **Neon Latency Risk (RISK, not observed):** Intermittent network disconnects or remote pooler timeouts risk stalling blocking synchronous DB queries.
3. **Single-User Evaluation Dataset:** The 25 evaluation cases are self-curated and lack external consensus validation.
4. **Groq Free-Tier Fragility:** 200,000 TPD would be about 16 verdicts/day if Groq's meter matched our counted tokens; Run 1 completed 25 verdicts without a 429, so this is unresolved.
5. **Unresolved TPD Token Accounting:** The discrepancy between harness-counted tokens (301,742) and Groq's daily meter limit remains empirically unresolved.
6. **Next.js Verdict Public Route:** The Next.js `/api/verdict` route is currently public (no session verification or per-user rate limit). Hardening this with a required NextAuth session and per-user rate limiting is scheduled for Day 3.

---

## 10. Day 3A Security Changes (2026-11-28)

**Security findings that were OPEN at end of Day 2 (all three are now ADDRESSED at the code level; browser-verified results are PENDING):**

| Finding | V1 / Day 2 State | Day 3A Action | Status |
|:---|:---|:---|:---:|
| **Demo Login accepts any email** | `CredentialsProvider` created a user for any typed email, no password check. Anyone could log in as anyone by typing their email. | GitHub OAuth added (`DEC-011`). Demo Login now only registered when `DEMO_LOGIN_ENABLED=true` AND `NODE_ENV !== "production"` (`DEC-013`). | **FIXED** (Day 3A COMPLETE — `/api/auth/providers` + browser GitHub OAuth verified) |
| **Shared guest UUID fallback** | `ensureUser()` fell back to `00000000-0000-0000-0000-000000000001` for all unauthenticated requests. All users shared one account. | `ensureUser()` now throws `AuthError(401)`. API routes return `{"error":"unauthenticated"}`. Guest UUID removed from `actions.ts` and `actions/feedback.ts`. (`DEC-012`) | **CODE DONE** — Vitest confirmed |
| **No session check on API routes** | `/api/journals`, `/api/thoughts`, `/api/decide/analyze`, `/api/decide/save`, `/api/verdict`, `/api/feedback`, and others had no authentication at the route level. | All API routes now call `requireApiUserId()` or `handleApiAuthError()`. Returns HTTP 401 with `{"error":"unauthenticated"}` when session is absent. | **CODE DONE** — Vitest confirmed |

**Day 3A Status:** **COMPLETE** (GitHub OAuth sign-in, Neon `users`/`account` rows, journal creation, sign-out redirect, `0001_nullable_user_email.sql`, guest UUID count = `0`, and `401` API checks all verified).

**Still OPEN for Day 3B:**
- Two-account browser isolation check (tracked in `docs/day3/MANUAL_TWO_USER_TEST.md`)
- BFF HS256 JWT (`frontend/src/lib/backendToken.ts` + `backend/auth.py`), IDOR ownership audit, `backend/repository.py`, and `/api/verdict` per-user rate limiting.

---

## 11. Day 3B Security Changes (2026-11-28)

| Finding | V1 / Day 3A State | Day 3B Action | Status |
|:---|:---|:---|:---:|
| **Direct browser-to-FastAPI calls** | `memory.ts`, `axiom.ts`, and `config.ts` called `NEXT_PUBLIC_API_URL` / `localhost:8000` directly from the browser without auth. | Removed client `NEXT_PUBLIC_API_URL` / `API_BASE_URL` calls; routed `/api/memory/search`, `/api/memory/patterns`, and `/api/verdict` through Next.js BFF routes (`DEC-015`). | **FIXED (TESTED)** — `day3b-bff-and-idor.test.ts` + `tsc --noEmit` |
| **Unauthenticated FastAPI routes & permissive CORS** | FastAPI routes had no user auth and CORS allowed hardcoded origins. | Added `backend/auth.py` (`Depends(get_current_user)` verifying 60s HS256 BFF JWT via `PyJWT`) + `assert_matching_user_id`; defaulted `CORS_ALLOWED_ORIGINS` to empty. | **FIXED (TESTED)** — `test_day3b_security.py` (token matrix + parametrized 401 over all protected routes) |
| **Unauthenticated WebSockets (`/ws`, `/ws/notifications`)** | WS endpoints accepted any connection without auth. | Reject connections without a valid BFF JWT using close code `1008` (`DEC-018`). | **FIXED (TESTED)** — `test_websocket_without_token_closes_1008` |
| **IDOR gaps in Drizzle actions & Next.js API routes** | `getThoughtById`, `updateThought`, `getThoughtsByJournal`, `searchThoughts`, `submitFeedback`, and `/api/thoughts/[id]` did not verify `journals.userId` ownership. | Audited in `docs/day3/OWNERSHIP_AUDIT.md`; added owner-scoped joins/checks returning `404` on non-owned resources (`DEC-017`). | **FIXED (TESTED)** — `day3b-bff-and-idor.test.ts` |
| **Scattered FastAPI per-user DB queries** | `app.py` queried per-user memory/models directly. | Consolidated per-user persistence into `backend/repository.py` requiring `user_id` (`DEC-016`). | **FIXED (TESTED)** — `test_repository_two_user_isolation` + static `app.py` check |
| **Unauthenticated protected Next.js pages** | Protected pages lacked edge/middleware redirect. | Added `frontend/src/middleware.ts` returning HTTP `307` to `/api/auth/signin` for 7 protected pages while keeping `/` and `/api/auth/*` public. | **FIXED (TESTED)** — `middleware.test.ts` |
| **Two-user browser isolation** | Single GitHub account tested in Day 3A. | Documented manual two-account browser & curl verification steps in `docs/day3/MANUAL_TWO_USER_TEST.md`. | **MANUAL PENDING** — awaiting user run |

---

## 12. Day 3C Quota & Closeout Changes (2026-11-28)

| Finding | V1 / Day 3B State | Day 3C Action | Status |
|:---|:---|:---|:---:|
| **Public / unthrottled verdict routes** | `/api/verdict`, `/api/decide/analyze`, and `/api/thoughts/analyze` had no per-user or global daily rate limit against the shared Groq budget. | Added atomic Postgres `usage_quota` and `usage_quota_global` tables (`0002_quota_tables.sql`) + `reserveQuota()`/`releaseQuota()` (`DEC-020`). Default limits `VERDICT_DAILY_LIMIT=10` and `GLOBAL_DAILY_VERDICT_CAP=40` are **TARGET** assumptions, not measured limits. Returns `429 daily_quota_exceeded` / `503 service_budget_exhausted` and releases slot on backend `500`/`503`. | **FIXED (MOCKED)** — 8 new Vitest tests pass (`49/49` total); concurrent `Promise.all(15)` **UNMEASURED** |
| **Direct model/MemoryService audit** | `backend/app.py` retained 5 non-repository calls. | Documented in `docs/day3/DIRECT_ACCESS_AUDIT.md` (4 assistant Redis profile calls + 1 admin-only clear). | **AUDITED** |

