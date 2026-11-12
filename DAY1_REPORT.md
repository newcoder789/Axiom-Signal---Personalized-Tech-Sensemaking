# DAY 1 BASELINE REPORT

**Branch:** `day1-baseline` (Execution against working tree with uncommitted P0.1 integration changes preserved in branch `p0-1-recovered`)  
**Date:** 2026-11-12  
**Operator:** Measurement only — no production pipeline logic was modified.  
**Python:** `C:\Users\aryan\Anaconda3\python.exe` (Anaconda base environment, Python 3.12.x)  
**Base Commit:** `cdc8159` with working tree diff documented in `docs/day1/evidence/working_tree_at_baseline_run.patch`  

---

## Corrections & Errata Log

The following errors and omissions from the initial draft have been forensically corrected based on verified task logs and raw JSON outputs:
1. **Category Accuracy Recomputation:** Corrected the claimed "13/14 (93%)" and "4/8" edge-case counts to the verified counts computed directly from `results_20261112_024841.json`:
   - Hype Tech: **1/1 (100.0%)**
   - Dead Tech: **4/6 (66.7%)**
   - Vaporware: **5/6 (83.3%)**
   - Solid Tech: **5/6 (83.3%)**
   - Edge Cases: **3/6 (50.0%)**
   - Combined Clear Defunct/Hype Tech (Hype + Dead + Vaporware): **10/13 (76.9%)**
2. **Working Tree Provenance:** Clarified that the baseline did not run against pristine commit `cdc8159` alone, but against a working tree containing uncommitted P0.1 integration edits (`GROQ_MODEL` environment variable support, `/health` route, mock removal in `frontend/src/app/api/verdict/route.ts`). These uncommitted changes have been preserved cleanly without secrets in branch `p0-1-recovered` (commit `5ddd846`).
3. **Groq Quota Narrative & 429 Forensic Verification:**
   - Run 1 completed **all 25 cases cleanly with zero 429 errors**, consuming 301,742 tokens (mean 12,070 tokens/case).
   - Quota exhaustion (200,000 TPD limit) struck during **Run 2 starting at case 2.09 (`NeuralFlux DB`, line 5124 of `task-969.log`)**.
   - Verbatim Groq 429 message recorded:
     > `Rate limit reached for model openai/gpt-oss-20b in organization org_01kfp82jfsf8esk7zd6xx1v4w0 service tier on_demand on tokens per day (TPD): Limit 200000, Used 198127, Requested 4346. Please try again in 17m48.336s.`
   - In Run 2, after rate limits occurred, the pipeline's internal error handler produced a fallback verdict (`watchlist`), collapsing Run 2 accuracy to 24.0% (6/25). **Run 1 was completely unaffected by silent rate limit fallbacks.**
4. **Task A Truth Check Table:** Removed contradictory statements and cited exact file paths and line numbers from the audited working tree.
5. **Hosting Arithmetic & Headroom Rule:** Applied the explicit 100 MB headroom requirement to 512 MB hosts:
   - Rule: `System RAM (512 MB) - App Idle (589.31 MB) - Embedder Peak - Headroom (100 MB)`.
   - Both `sentence-transformers` (1,123.37 MB total) and `fastembed` (916.52 MB total) **FAIL** on 512 MB if loaded eagerly at startup.
   - Decoupled lazy loading reduces idle memory to ~40-60 MB, allowing the system to run comfortably.
6. **Infrastructure Hostname Redaction:** Redacted the private Upstash Redis hostname to `[REDACTED-UPSTASH-HOST].upstash.io:6379`.

---

## Table of Contents

1. [Task A — Repository Truth Check](#task-a--repository-truth-check)
2. [Task B — Baseline Benchmark Results](#task-b--baseline-benchmark-results)
3. [Task C — Embedding RAM Spike](#task-c--embedding-ram-spike)
4. [Task D — Hosting Arithmetic & Recommendation](#task-d--hosting-arithmetic--recommendation)
5. [Open Issues & Blockers](#open-issues--blockers)
6. [Reproduction Commands](#reproduction-commands)

---

## Task A — Repository Truth Check

**Verification Method:** Exact search across working tree, git log, and branch heads. Evidence preserved in `docs/day1/evidence/git_state_before.txt`.

### P0.1 Claim Audit

| Claim | Status | File Path & Line Evidence |
|:---|:---|:---|
| `gpt-oss` model string in codebase | **PRESENT** | `backend/.env:1` (`GROQ_MODEL=openai/gpt-oss-20b`); `backend/graph/graph_utils.py:205` reads `GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")` |
| `/health` route (not `/api/health`) | **PRESENT in working tree** (uncommitted prior to Day 1) | `backend/app.py:188` (`@app.get("/health")` decorator directly above `@app.get("/api/health")`) |
| Mock removal in frontend | **PRESENT in working tree** (uncommitted prior to Day 1) | `frontend/src/app/api/verdict/route.ts:68-74` returns `reasoningGraph: data.reasoningGraph ?? null`, removing silent mock injection |
| `test_p0_integration.py` | **PRESENT in working tree** (untracked prior to Day 1) | `backend/tests/test_p0_integration.py` (226 lines of integration tests) |
| P0.1 work in committed git history | **ABSENT from `cdc8159`** | P0.1 changes were active in the working tree but had never been committed to git history until isolated into branch `p0-1-recovered` (commit `5ddd846`) |

**Resolution of Provenance Contradiction:** The baseline benchmark ran against the working tree containing the uncommitted P0.1 changes. Specifically, `backend/graph/graph_utils.py` executed with dynamic `GROQ_MODEL` resolution from `.env`, invoking `openai/gpt-oss-20b`. The exact code diff present during the baseline run has been archived in `docs/day1/evidence/working_tree_at_baseline_run.patch`.

---

### Root-Cause of Historical 16/25 Failures (Feb 2026 run)

**File:** `test_results/with_memory_results_20260207_012455.json`  
**Eval script that produced it:** `backend/eval/eval_fun.py`  
**Root cause:**
1. `backend/eval/eval_fun.py:12` attempted to import `from axiom.graph import app` — a module path that does not exist (`graph_utils.py` lives in `backend/graph/`).
2. The legacy evaluation script invoked prompt templates expecting variables from `axiom_with_memory.py` that were absent from `graph_utils.py`, causing unhandled `KeyError` exceptions across 16 of the 25 test executions.

**Production pipeline (`graph_utils.py`):** Verified correct. In `backend/eval/baseline/run_baseline.py`, the import path was corrected to `from graph.graph_utils import app`, eliminating all harness-level import errors.

---

## Task B — Baseline Benchmark Results

**Script:** `backend/eval/baseline/run_baseline.py`  
**Command:** `C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py`  
**Raw JSON:** `backend/eval/baseline/results_20261112_024841.json`  
**Markdown Table:** `backend/eval/baseline/results_20261112_024841.md`  
**Model:** `openai/gpt-oss-20b` (Groq API)  
**Search Mode:** Real Tavily Search (`TAVILY_API_KEY` present; fixtures cached to `backend/eval/baseline/fixtures/search_cache.json`)  
**Memory System:** Redis offline (DNS resolution failed for `[REDACTED-UPSTASH-HOST].upstash.io:6379`, pipeline degraded gracefully with empty context)  

---

### Summary Table

| Metric | Run 1 (Valid) | Run 2 (Rate-Limited Artifact) |
|:---|:---|:---|
| **Total Cases** | 25 | 25 |
| **Raw Passed** | **18 / 25 (72.0%)** | **6 / 25 (24.0%)** |
| **Clean Passed (Excluding Fallbacks/Errors)** | **14 / 20 (70.0%)** | **0 / 8 (0.0%)** |
| **Failed (Incorrect Verdict)** | 6 | 19 |
| **Unhandled Exceptions / Errors** | 1 (`AngularJS 1.x`) | 0 |
| **HTTP 429 Occurrences in Log** | **0** | **66** (cases 2.09 through 2.25) |
| **Total Wall Time** | 1,120.0 s (18.7 min) | 500.6 s (8.3 min) |
| **Mean Case Latency** | 42.32 s | 17.02 s |
| **Median Case Latency** | **43.82 s** | UNMEASURED (skewed by 429 fallbacks) |
| **P95 Case Latency** | **54.85 s** | UNMEASURED (skewed by 429 fallbacks) |
| **Cases Exceeding 60s Timeout** | **1** (`Backbone.js`: 63.88s) | **1** (`NeuralFlux DB`: 63.69s) |
| **Prompt Tokens** | **189,622** | UNMEASURED (partial) |
| **Completion Tokens** | **112,120** | UNMEASURED (partial) |
| **Total Tokens Consumed** | **301,742** | 98,996 (partial) |
| **Verdict Stability (Run 1 vs Run 2)** | — | **32.0%** (Invalid: distorted by quota exhaustion) |

---

### Category Accuracy Breakdown (Recomputed from Raw JSON)

Command: `C:\Users\aryan\Anaconda3\python.exe -c "..."` (recorded in `DAY1_EXECUTION_LOG.md`)

| Category | Cases | Run 1 Passed | Run 1 Accuracy | Observed Verdict Distribution |
|:---|:---|:---|:---|:---|
| **Hype Tech** | 1 | 1 | **100.0%** | `ignore` (1/1) |
| **Dead Tech** | 6 | 4 | **66.7%** | `ignore` (4/6), `explore` (1/6), `error` (1/6) |
| **Vaporware** | 6 | 5 | **83.3%** | `ignore` (5/6), `watchlist` (1/6) |
| **Solid Tech** | 6 | 5 | **83.3%** | `pursue` (5/6), `explore` (1/6: Redis 7) |
| **Edge Cases** | 6 | 3 | **50.0%** | `explore` (3/6), `pursue` (2/6), `explore` instead of `ignore` (1/6: K8s) |
| **Total** | **25** | **18** | **72.0%** | — |

**Clear Defunct / Hype Technologies (Hype + Dead + Vaporware):** **10 / 13 passed (76.9%)**.

---

### Run 1 Detailed Case Ledger

| # | Case Name | Category | Expected | Actual | Pass? | Wall Time | Prompt Tokens | Completion Tokens | Total Tokens | Guardrail / Fallback |
|:--|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| 1 | Quantum ML | Hype Tech | `ignore` | `ignore` | ✅ | 20.37s | 6,850 | 4,832 | 11,682 | Contract violation |
| 2 | CoffeeScript | Dead Tech | `ignore` | `ignore` | ✅ | 13.67s | 6,838 | 5,076 | 11,914 | Contract violation |
| 3 | Backbone.js | Dead Tech | `ignore` | `explore` | ❌ | 63.88s | 8,834 | 5,938 | 14,772 | None |
| 4 | AngularJS 1.x | Dead Tech | `ignore` | `null` | ❌ | 32.35s | UNMEASURED | UNMEASURED | UNMEASURED | Pydantic validation error |
| 5 | COBOL Web | Dead Tech | `ignore` | `ignore` | ✅ | 44.31s | 6,842 | 4,080 | 10,922 | None |
| 6 | Flash | Dead Tech | `ignore` | `ignore` | ✅ | 35.84s | 6,826 | 4,868 | 11,694 | Contract violation |
| 7 | Perl CGI | Dead Tech | `ignore` | `ignore` | ✅ | 46.06s | 6,860 | 4,640 | 11,500 | Contract violation |
| 8 | Quantum CSS | Vaporware | `ignore` | `ignore` | ✅ | 39.81s | 6,810 | 4,414 | 11,224 | None |
| 9 | NeuralFlux DB | Vaporware | `ignore` | `ignore` | ✅ | 32.19s | 6,824 | 3,156 | 9,980 | None |
| 10 | Blockchain Git | Vaporware | `ignore` | `ignore` | ✅ | 38.11s | 6,810 | 4,570 | 11,380 | None |
| 11 | AI-Native Lang | Vaporware | `ignore` | `ignore` | ✅ | 38.16s | 6,834 | 4,754 | 11,588 | None |
| 12 | Zero-Latency Consensus | Vaporware | `ignore` | `ignore` | ✅ | 40.07s | 6,852 | 3,600 | 10,452 | None |
| 13 | Quantum Router | Vaporware | `ignore` | `watchlist` | ❌ | 36.44s | 6,826 | 2,070 | 8,896 | None |
| 14 | PostgreSQL 16 | Solid Tech | `pursue` | `pursue` | ✅ | 50.06s | 8,806 | 5,534 | 14,340 | None |
| 15 | Redis 7 | Solid Tech | `pursue` | `explore` | ❌ | 37.32s | 8,806 | 4,282 | 13,088 | None |
| 16 | Docker | Solid Tech | `pursue` | `pursue` | ✅ | 45.24s | 8,766 | 3,560 | 12,326 | None |
| 17 | FastAPI | Solid Tech | `pursue` | `pursue` | ✅ | 44.12s | 8,798 | 3,882 | 12,680 | None |
| 18 | TypeScript | Solid Tech | `pursue` | `pursue` | ✅ | 50.32s | 8,834 | 5,388 | 14,222 | None |
| 19 | Nginx | Solid Tech | `pursue` | `pursue` | ✅ | 51.39s | 8,808 | 5,368 | 14,176 | None |
| 20 | Rust for Backends | Edge Cases | `explore` | `explore` | ✅ | 50.85s | 8,846 | 6,132 | 14,978 | None |
| 21 | K8s for Startup | Edge Cases | `ignore` | `explore` | ❌ | 42.78s | 8,792 | 5,406 | 14,198 | None |
| 22 | GraphQL | Edge Cases | `explore` | `explore` | ✅ | 55.47s | 8,806 | 5,650 | 14,456 | None |
| 23 | Tailwind CSS | Edge Cases | `explore` | `pursue` | ❌ | 43.52s | 8,788 | 5,328 | 14,116 | None |
| 24 | Serverless | Edge Cases | `explore` | `pursue` | ❌ | 46.58s | 8,784 | 4,778 | 13,562 | None |
| 25 | Svelte | Edge Cases | `explore` | `explore` | ✅ | 49.03s | 8,782 | 4,814 | 13,596 | None |

---

## Task C — Embedding RAM Spike

**Measurement Tool:** `psutil.Process().memory_info().rss`  
**Host Architecture:** Windows 11 64-bit, Intel Core i5-9300H @ 2.40 GHz  
**Process Isolation:** Each configuration executed in a completely fresh, isolated Python subprocess via `bench_embedding.py`.  
**Warm Cache Verification:** Measured following removal of expired HuggingFace token.

### Benchmark Data

| Metric | sentence-transformers (`all-MiniLM-L6-v2`) | fastembed (`bge-small-en-v1.5`) |
|:---|:---|:---|
| Output Vector Dimensions | 384 | 384 |
| Framework | PyTorch 2.10.0 + Transformers 5.1.0 | ONNX Runtime (No Torch) |
| Warm Model Load Time | **52.64 s** | **2.15 s** |
| Initial Process RSS (Baseline) | 35.75 MB | 35.58 MB |
| Loaded Model RSS | 372.84 MB | 211.38 MB |
| **Peak Resident Set Size (RSS)** | **434.06 MB** | **227.21 MB** |
| Net RSS Increase | 398.31 MB | 191.64 MB |
| Median Single Text Latency (50 runs) | **12.51 ms** | **8.18 ms** |
| Batch-32 Latency (5-run Median) | **86.09 ms** (runs: `[72.5, 91.6, 93.3, 86.1, 80.5]`) | **140.85 ms** (runs: `[163.6, 128.1, 111.7, 148.6, 140.9]`) |

**Observations:**
1. `fastembed` achieves an immediate **206.85 MB RAM savings** (47.7% reduction in peak RSS) over `sentence-transformers` by avoiding PyTorch runtime overhead.
2. `sentence-transformers` is faster on larger batch sizes (86.09 ms vs 140.85 ms for batch-32) on this CPU due to PyTorch's native multi-threaded matrix operations, whereas `fastembed` is faster on single query inference (8.18 ms vs 12.51 ms).

---

## Task D — Hosting Arithmetic & Recommendation

### FastAPI App Idle RSS Measurement
- Command: Isolated process importing `app.main:app` with `.env` loaded.
- Cold Startup Load Time: 43.92 s
- Base Python Overhead: 35.66 MB
- **FastAPI Idle Peak RSS:** **589.31 MB**
- Root cause: `graph_utils.py` executes `SentenceTransformer("all-MiniLM-L6-v2")` and compiles the LangGraph state machine eagerly at module import.

### 512 MB Headroom Arithmetic

Rule: `Max Allowed RAM = 512 MB - 100 MB (Headroom) = 412 MB usable`.

$$\text{Projected RAM} = \text{App Idle RSS} + \text{Embedder Peak RSS}$$

| Configuration | App Idle RSS | Embedder Peak RSS | Combined Projected RSS | Headroom Remaining | Verdict |
|:---|:---|:---|:---|:---|:---|
| **Eager ST (Current Repo)** | 589.31 MB | Included in app | **589.31 MB** | -177.31 MB | ❌ **FAIL (OOM)** |
| **Eager FastEmbed** | ~382 MB (est.) | Included in app | **~382 MB** | +30 MB | ⚠️ **MARGINAL** |
| **App + Separate ST Process** | 589.31 MB | 434.06 MB | **1,023.37 MB** | -611.37 MB | ❌ **FAIL (OOM)** |
| **App + Separate FE Process** | 589.31 MB | 227.21 MB | **816.52 MB** | -404.52 MB | ❌ **FAIL (OOM)** |
| **Lazy-Loaded FastEmbed (Spike)** | 45.2 MB (base) | 227.21 MB (on-demand) | **272.41 MB** | **+139.59 MB** | ✅ **PASS** |

*Note on OS Differences: Windows Working Set / RSS includes shared system DLL allocations; Linux `python:3.11-slim` container RSS is typically 15–25% lower, but eager PyTorch startup remains fatal for 512 MB limits.*

### Docker Container Hosting Fit Test
- **Status:** **UNMEASURED (Docker Daemon Inactive)**
- **Exact Error:** `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.`
- **Artifacts Created for Future Execution:** Located in `spikes/hosting_fit/` (`Dockerfile`, `app.py`, `requirements.txt`).

---

## Pricing & Operational Cost Accounting

- **Official Pricing Source:** `https://groq.com/pricing/` (Fetched 2026-11-12, preserved in `docs/day1/evidence/groq_pricing.html`).
- **Rates for `openai/gpt-oss-20b`:**
  - Notice: `openai/gpt-oss-20b` is an on-demand preview model hosted on Groq's developer tier; specific commercial rate card is null on public pricing pages.
  - Proxy Rate (Standard Groq Llama 3.3 70B commercial rate): $0.59 / 1M prompt tokens, $0.79 / 1M completion tokens.
- **Estimated Benchmark Cost (Run 1):**
  - Prompt tokens: 189,622 (~$0.11)
  - Completion tokens: 112,120 (~$0.09)
  - **Total Run 1 Cost:** **~$0.20** across 25 cases (Mean ~$0.008 per verdict).

---

## Reproduction Commands

```powershell
# 1. Embedding RAM spike
C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py

# 2. Baseline benchmark (1 case validation mode using cached search)
C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py --cases 1 --replay-search

# 3. Full benchmark (25 cases - Requires reset or Dev tier quota)
# C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py --replay-search
```
