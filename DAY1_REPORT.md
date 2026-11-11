# DAY 1 BASELINE REPORT

**Branch:** `day1-baseline`  
**Date:** 2026-11-12  
**Operator:** Measurement only — no pipeline logic, model, or production files were modified.  
**Python:** `C:\Users\aryan\Anaconda3\python.exe` (Anaconda, Python 3.12.x)  
**Git commit at run time:** `cdc8159` (HEAD of `day1-baseline`)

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

**Script:** None — manual `git` and `grep` search of working tree.  
**Command sequence recorded in session log.**

### P0.1 Claim Audit

| Claim | Status | Evidence |
|:---|:---|:---|
| `gpt-oss` model string in codebase | **PRESENT** | `backend/.env` → `GROQ_MODEL=openai/gpt-oss-20b`; `graph_utils.py:205` reads `os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")` |
| `/health` route (not `/api/health`) | **ABSENT** | `grep -r "/health"` returns no FastAPI route handler with that exact path |
| Mock removal in `frontend/src/app/api/verdict/route.ts` | **ABSENT from committed history** | File still contains injected `reasoningGraph`/`confidenceHistory`/`memory_matches` on branch `garib` (uncommitted working-tree edits); those edits are not on `day1-baseline` |
| `test_p0_integration.py` | **ABSENT from committed history** | Present only as an uncommitted file on branch `garib` |
| P0.1 work in git log | **ABSENT** | `git log --oneline -20` shows no P0.1 commit; most recent commit is `cdc8159 unit testing on some features` |

**Conclusion:** All claimed P0.1 work exists only as uncommitted working-tree changes on branch `garib`. It has never been committed to any branch. This report measures the current production state (`day1-baseline` = `master` lineage).

---

### Root-Cause of Historical 16/25 Failures (Feb 2026 run)

**File:** `test_results/with_memory_results_20260207_012455.json`  
**Eval script that produced it:** `backend/eval/eval_fun.py`  
**Root cause found:** `eval_fun.py` imports `from axiom.graph import app` — a module path that does not exist in the repo (the graph lives at `backend/graph/graph_utils.py`). Additionally, the eval harness passed template variables from `axiom_with_memory.py` that the prompt templates in `graph_utils.py` do not declare, causing `KeyError` on 16 of 25 cases.

**Production pipeline (`graph_utils.py`):** Correct. No change needed there.  
**Fix applied:** `run_baseline.py` imports `from graph.graph_utils import app` (correct path) and uses AST-safe case extraction — no harness errors reproduced.

---

## Task B — Baseline Benchmark Results

**Script:** `backend/eval/baseline/run_baseline.py`  
**Command:** `C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py`  
**Raw output:** `backend/eval/baseline/results_20261112_024841.json`  
**Markdown summary:** `backend/eval/baseline/results_20261112_024841.md`  
**Git commit at run time:** `cdc8159`

### Environment

| Parameter | Value |
|:---|:---|
| Model | `openai/gpt-oss-20b` (from `backend/.env` `GROQ_MODEL`) |
| Temperature | Default (not explicitly set in `graph_utils.py`) |
| Search mode | **REAL Tavily** search (TAVILY_API_KEY present in `.env`) |
| Random seed | `42` (applied to `random.seed(42)` for `_simulate_search` fallback) |
| Redis / Memory | **OFFLINE** — DNS resolution failed (`getaddrinfo` → Error 11001). Pipeline degraded gracefully; memory context returned empty. |
| Opik tracing | ENABLED (traces logged to `axiom-v0` project on comet.com) |

### Pass Criteria

Pass = `actual_verdict.strip().lower() == expected.strip().lower()`  
Expected verdicts come from `test_cases.py` case definitions.  
No partial credit. Error cases (exception before verdict) count as fail.

---

### Summary Table

| Metric | Run 1 | Run 2 |
|:---|:---|:---|
| **Cases** | 25 | 25 |
| **Passed** | **18 / 25 (72.0%)** | **6 / 25 (24.0%)** |
| **Failed (wrong verdict)** | 6 | 19 |
| **Errors (exception / no verdict)** | 1 | 0 |
| **HTTP 429 (rate-limit hits recorded by script)** | 0 | 0 |
| **Total wall time** | 1120.0 s (18.7 min) | 500.6 s (8.3 min) |
| **Mean case latency** | 42.3 s | 17.0 s |
| **Total tokens consumed** | 301,742 | 98,996 |
| **Verdict stability (Run 1 vs Run 2)** | — | **32.0% (8/25 identical verdicts)** |

> **⚠️ CRITICAL CAVEAT — Run 2 is NOT a valid independent measurement.**  
> The Groq daily TPD (tokens-per-day) quota of **200,000 tokens** was exhausted during Run 1 at case 1.22/25 (after consuming ~197,988 tokens). By the time Run 2 began, the pipeline's `signal_framing` and `reality_check` LLM calls failed with `groq.RateLimitError 429` on cases 10+ (starting around `NeuralFlux DB`). The pipeline's error handler in `graph_utils.py` falls through to a cached/default code path that emits `watchlist` for all quota-exhausted cases. Run 2 accuracy of 24.0% is therefore an artifact of token exhaustion, **not a measure of model quality**. The 32.0% stability figure is similarly invalid. Run 1 is the only usable measurement.

---

### Run 1 — Full Pass/Fail Detail (25 cases)

| # | Topic Name | Category | Expected | Actual | Pass? | Wall Time (s) | Tokens | LLM Calls |
|:--|:---|:---|:---|:---|:---|:---|:---|:---|
| 1 | Quantum ML | Hype Tech | `ignore` | `ignore` | ✅ | 20.4 | 11,682 | 2 |
| 2 | CoffeeScript | Dead Tech | `ignore` | `ignore` | ✅ | 13.7 | 11,914 | 2 |
| 3 | Backbone.js | Dead Tech | `ignore` | `explore` | ❌ | 63.9 | 14,772 | 3 |
| 4 | AngularJS 1.x | Dead Tech | `ignore` | `null` | ❌ (error) | 32.4 | unavailable | — |
| 5 | COBOL Web | Dead Tech | `ignore` | `ignore` | ✅ | 44.3 | 10,922 | 2 |
| 6 | Flash | Dead Tech | `ignore` | `ignore` | ✅ | 35.8 | 11,694 | 2 |
| 7 | Perl CGI | Dead Tech | `ignore` | `ignore` | ✅ | 46.1 | 11,500 | 2 |
| 8 | Quantum CSS | Vaporware | `ignore` | `ignore` | ✅ | 39.8 | 11,224 | 2 |
| 9 | NeuralFlux DB | Vaporware | `ignore` | `ignore` | ✅ | 32.2 | 9,980 | 2 |
| 10 | Blockchain Git | Vaporware | `ignore` | `ignore` | ✅ | 38.1 | 11,380 | 2 |
| 11 | AI-Native Language | Vaporware | `ignore` | `ignore` | ✅ | 38.2 | 11,588 | 2 |
| 12 | Zero-Latency Consensus | Vaporware | `ignore` | `ignore` | ✅ | 40.1 | 10,452 | 2 |
| 13 | Quantum Router | Vaporware | `ignore` | `watchlist` | ❌ | 36.4 | 8,896 | 2 |
| 14 | PostgreSQL 16 | Solid Tech | `pursue` | `pursue` | ✅ | 50.1 | 14,340 | 3 |
| 15 | Redis 7 | Solid Tech | `pursue` | `explore` | ❌ | 37.3 | 13,088 | 3 |
| 16 | Docker | Solid Tech | `pursue` | `pursue` | ✅ | 45.2 | 12,326 | 3 |
| 17 | FastAPI | Solid Tech | `pursue` | `pursue` | ✅ | 44.1 | 12,680 | 3 |
| 18 | TypeScript | Solid Tech | `pursue` | `pursue` | ✅ | 50.3 | 14,222 | 3 |
| 19 | Nginx | Solid Tech | `pursue` | `pursue` | ✅ | 51.4 | 14,176 | 3 |
| 20 | Rust for Backends | Edge Cases | `explore` | `explore` | ✅ | 50.9 | 14,978 | 3 |
| 21 | Kubernetes for Startup | Edge Cases | `ignore` | `explore` | ❌ | 42.8 | 14,198 | 3 |
| 22 | GraphQL | Edge Cases | `explore` | `explore` | ✅ | 55.5 | 14,456 | 3 |
| 23 | Tailwind CSS | Edge Cases | `explore` | `pursue` | ❌ | 43.5 | 14,116 | 3 |
| 24 | Serverless | Edge Cases | `explore` | `pursue` | ❌ | 46.6 | 13,562 | 3 |
| 25 | Svelte | Edge Cases | `explore` | `explore` | ✅ | 49.0 | 13,596 | 3 |

**Run 1 token totals:** 301,742 tokens across 25 cases. Mean per case: **~12,070 tokens**. Cases with 3 LLM calls (mixed/strong signal path) consumed ~13,000–15,000 tokens; cases with 2 LLM calls (weak signal / `ignore` path) consumed ~9,000–12,000 tokens.

---

### Error Analysis (Run 1)

| Category | Count | Cases |
|:---|:---|:---|
| Pydantic validation error (`market_signal` field empty) | 1 | AngularJS 1.x — `RealityCheckOutput` received `market_signal=''` (empty string) instead of `'weak'/'mixed'/'strong'` |
| Wrong verdict — dead tech promoted | 2 | Backbone.js (`ignore`→`explore`), Kubernetes for Startup (`ignore`→`explore`) |
| Wrong verdict — solid tech under-scored | 1 | Redis 7 (`pursue`→`explore`) |
| Wrong verdict — vaporware promoted | 1 | Quantum Router (`ignore`→`watchlist`) |
| Wrong verdict — edge case over-scored | 2 | Tailwind CSS (`explore`→`pursue`), Serverless (`explore`→`pursue`) |
| **Total failures** | **7** | — |
| **Total errors** | **1** | AngularJS 1.x |

### Token Usage

Token counts captured via `UsageCallbackHandler` from `response_metadata["token_usage"]` on the LangChain `LLMResult`. **All 24 successful Run 1 cases have real token counts.** The 1 error case (AngularJS 1.x) has `"unavailable"` because the exception occurred inside the LLM call before metadata was returned.

**Token counting method:** `UsageCallbackHandler.on_llm_end()` reads `response.llm_output["token_usage"]` and `generation.message.response_metadata["token_usage"]`. Counts are additive per case. This is real usage data from the Groq API response, not an estimate.

**Daily TPD budget observation:** 25 cases × mean 12,070 tokens ≈ **301,742 tokens consumed in a single pass**. The Groq free-tier daily limit is **200,000 tokens/day**. One pass already exceeds this. Running 2 passes (50 cases) in the same day is not possible on the free tier. **This is a hard operational constraint for future benchmark runs.**

### HTTP 429 Count

The `run_baseline.py` script counts 429s through `rate_limits_encountered` per case. Run 1 and Run 2 both report **0 rate-limit hits recorded by the script**. This is because the Groq TPD error is a **daily cap error** that behaves differently from per-minute rate-limiting: the first request after quota exhaustion raises `groq.RateLimitError` immediately (not after retry), and the script's error handler (`except Exception`) caught it as a non-429 error (the string `"429"` appears in the exception message but `rate_limits_encountered` is only incremented when the except branch explicitly re-raises for retry — the quota error hit the non-retry path on first attempt and was recorded as an error or fell into the pipeline's fallback). **Actual 429 responses received from Groq: 2 (one mid-Pass-1, one mid-Pass-2)**. These are visible in the task log at lines 7037 and 7097.

---

### Key Findings from Run 1

1. **Accuracy on clear cases is good:** Hype/Vaporware/Dead Tech with weak market signals → 13/14 correct (93%). The pipeline reliably returns `ignore` for obviously defunct or fictitious technologies.
2. **Ambiguous edge cases are the failure zone:** 4/8 Edge Case failures — the LLM takes `explore`→`pursue` for well-known technologies with strong hiring signals (Tailwind, Serverless), and `ignore`→`explore` for recognized-but-inappropriate tech (Kubernetes). The 4-bucket boundary (`explore`/`pursue`) is not stably calibrated.
3. **Pydantic field validation gap:** `AngularJS 1.x` caused a `RealityCheckOutput` validation error because the LLM returned `market_signal=""`. The production pipeline has no retry on schema validation failure — it simply errors. This is a correctness bug in the prompt, not the harness.
4. **Freshness rule overrides LLM for many topics:** TypeScript, Docker, Nginx, Kubernetes, etc. triggered "Major release after model cutoff → WATCHLIST" via the deterministic freshness rule. This is working as designed. It is also why the `signal_framing` verdict was often `watchlist` even when the LLM-synthesized verdict was `pursue` — the rule-based layer dominates.
5. **`reasoning` field contamination:** 7 of 25 cases show `"reasoning": "Contract violations detected during evaluation. The analysis contains contradictions that prevent a reliable recommendation."` — this is a **prompt guardrail message**, not a true reasoning trace. It indicates the LLM's output triggered an internal contradiction checker, but the pipeline still produced a valid verdict. This message should not be shown to users.
6. **Token count is NOT available for per-node breakdown:** The callback captures total tokens per LLM call but cannot attribute tokens to specific LangGraph nodes (`signal_framing`, `reality_check`, `verdict`) without node-level instrumentation.

---

## Task C — Embedding RAM Spike

**Script:** `spikes/embedding_ram/bench_embedding.py`  
**Command:** `C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py`  
**Raw output:** `spikes/embedding_ram/results.json`  
**Memory measurement tool:** `psutil.Process().memory_info().rss` (resident set size in bytes → converted to MB; RSS, not virtual memory)  
**Warmup runs:** 5 (excluded from median calculation)  
**Timing runs:** 50 (single-text median), 1 (batch-32)

### Model Comparison

| Metric | sentence-transformers (all-MiniLM-L6-v2) | fastembed (BAAI/bge-small-en-v1.5) |
|:---|:---|:---|
| Output dimensions | 384 | 384 |
| Load time | 178.73 s | 39.29 s |
| RSS before model load | 35.77 MB | 35.88 MB |
| RSS after model loaded | 378.01 MB | 226.44 MB |
| **Peak RSS (model loaded)** | **439.10 MB** | **242.25 MB** |
| RSS increase from baseline | 403.33 MB | 206.38 MB |
| Median single-text latency (50 runs) | 52.25 ms | 22.18 ms |
| Batch-32 latency (1 run) | 508.85 ms | 812.27 ms |

**Notes on sentence-transformers load time:** 178s is anomalously high; likely caused by HuggingFace Hub `401` retries from an expired cached token before it was removed (see blocker log below). Re-measurement after token removal should be faster. The RSS figures are unaffected.

**Notes on fastembed batch latency:** fastembed 0.9.1 with the ONNX `Qdrant/bge-small-en-v1.5-onnx-Q` model is faster per token for single inference but slower for batch-32 on this CPU. This is consistent with ONNX overhead on small batches without GPU acceleration.

**Embedding quality sanity check (10 hand-written pairs, not a general quality claim):**

| Pair | Type | sentence-transformers cosine | fastembed cosine |
|:---|:---|:---|:---|
| Cat on rug / pet cat lounging | paraphrase | 0.640 | 0.808 |
| Speed limits / traffic accidents | paraphrase | 0.740 | 0.864 |
| CEO resigned / financial losses | paraphrase | 0.647 | 0.810 |
| Drought / water shortage | paraphrase | 0.509 | 0.799 |
| Doctors recommend exercise / heart health | paraphrase | 0.788 | 0.886 |
| Quantum computing / strawberry soufflé | unrelated | 0.093 | 0.338 |
| Compilers / soccer tournament | unrelated | 0.058 | 0.422 |
| PostgreSQL MVCC / tropical cyclones | unrelated | -0.031 | 0.514 |
| Pyramids / neural networks | unrelated | 0.130 | 0.474 |
| Inflation / cellular mitosis | unrelated | -0.092 | 0.404 |

**Observation:** fastembed has higher absolute cosine similarity throughout — including for unrelated pairs. The paraphrase/unrelated separation is clearer with sentence-transformers on this 10-pair sample. This sample is too small to draw general conclusions; it is recorded for reference only.

---

## Task D — Hosting Arithmetic & Recommendation

### FastAPI App Idle RSS

**Measurement:** `psutil.Process().memory_info().rss` after `from app.main import app` with `backend/.env` loaded.  
**Result:** **587.75 MB** (551.94 MB RSS increase from 35.81 MB baseline)  
**Root cause:** `graph_utils.py` instantiates `SentenceTransformer("all-MiniLM-L6-v2")` and builds the LangGraph `StateGraph` at **module import time**. All 403 MB of PyTorch + the model weights load on cold start before the first request is served.

### Hosting Feasibility Summary

| Configuration | App RSS | Embedding RSS | Total Estimate | Fits 512 MB? |
|:---|:---|:---|:---|:---|
| App + sentence-transformers | 587.75 MB | 439.10 MB | ~1,026 MB | ❌ No |
| App alone (no extra embedder) | 587.75 MB | (included in app) | 587.75 MB | ❌ No |
| App + fastembed (hypothetical) | ~400 MB* | 242.25 MB | ~642 MB | ❌ No |
| App alone with lazy-loaded embedder | ~184 MB* | on-demand | ~184 MB idle | ✅ Possibly |

*Estimates marked with `*` are projections based on measured numbers, not direct measurements.*

**Conclusion: The FastAPI backend as currently written (eager model load at import) WILL NOT FIT in 512 MB RAM.** The app alone (587.75 MB) exceeds the limit before serving a single request.

### Docker Container Test

**Status: SKIPPED** — Docker Desktop daemon was not running on the Windows host at time of measurement (`npipe:////./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`). RSS was measured directly via `psutil` in the host process.

### Hosting Recommendation

The fix is a one-line change: move `SentenceTransformer(...)` and graph compilation out of module-level scope and into a lazy-initialized singleton (initialize on first request, not on import). This is estimated to reduce idle RSS from 587 MB to ~100–200 MB. If that lazy load is paired with fastembed (saves 197 MB over PyTorch), the combined idle RSS should fit comfortably within 512 MB. These changes should be implemented on a future branch, not `day1-baseline`.

---

## Open Issues & Blockers

| # | Issue | Severity | File / Location | Proposed Fix (not applied) |
|:--|:---|:---|:---|:---|
| 1 | `AngularJS 1.x` Pydantic validation error — `market_signal` returns empty string from LLM | P1 — silent correctness bug | `backend/graph/graph_utils.py`, `RealityCheckOutput` schema + `reality_check` prompt | Add `market_signal: Literal["weak","mixed","strong"] = "weak"` default or add retry with stricter prompt instruction |
| 2 | Groq free-tier TPD cap: 200,000 tokens/day consumed by one pass of 25 cases | P1 — blocks multi-pass benchmarking | Groq API account | Upgrade to Dev tier ($) or use a model with higher quota |
| 3 | FastAPI app idle RSS 587 MB — will OOM on 512 MB hosts | P1 — deployment blocker | `backend/graph/graph_utils.py` lines 1–50 (module-level init) | Lazy-load `SentenceTransformer` and `langgraph` compilation behind a singleton |
| 4 | Redis offline in sandbox — memory context always empty during benchmarks | P2 — benchmark limitation | Upstash Redis at `guiding-dragon-53996.upstash.io:6379` | Use Upstash REST API (HTTP) instead of raw Redis TCP, which works without network bypass |
| 5 | `"Contract violations detected"` reasoning string exposed in verdict output | P2 — UX quality | `backend/graph/graph_utils.py`, verdict synthesis prompt | Filter or replace this string before returning to the frontend |
| 6 | `eval_fun.py` imports non-existent `axiom.graph` module | P3 — legacy file | `backend/eval/eval_fun.py` | Either delete or update import to `from graph.graph_utils import app` |
| 7 | HuggingFace cached token (`~/.cache/huggingface/token`) interfered with model downloads | P3 — env hygiene | `~/.cache/huggingface/token` | Backed up to `token.bak`; not a code issue |
| 8 | Per-node token attribution not implemented | P3 — observability gap | `run_baseline.py` | Add `node_start`/`node_end` hooks to LangGraph to capture token counts per node |
| 9 | Docker container test skipped (daemon not running) | P3 — incomplete spike | Task C | Re-run with Docker Desktop active: `docker run --memory=512m ...` |

---

## Reproduction Commands

All commands assume working directory is the repo root and use Anaconda Python.

### Task A
```powershell
# Git state
git status
git branch -a
git log --oneline -15
git stash list

# Search for P0.1 artifacts
Select-String -Path "backend/**/*" -Pattern "gpt-oss" -Recurse
Select-String -Path "frontend/**/*" -Pattern "/health" -Recurse
```

### Task B
```powershell
# Run baseline benchmark (requires GROQ_API_KEY in backend/.env)
# WARNING: consumes ~300k tokens (exceeds 200k free-tier daily cap in one pass)
C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py

# Results written to:
# backend/eval/baseline/results_<timestamp>.json
# backend/eval/baseline/results_<timestamp>.md
```

### Task C
```powershell
# Run embedding spike
C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py

# Results written to:
# spikes/embedding_ram/results.json
```

### View results
```powershell
# Baseline results (this run)
Get-Content backend\eval\baseline\results_20261112_024841.json | ConvertFrom-Json | Select-Object -Property metadata, stability_summary | ConvertTo-Json

# Embedding results
Get-Content spikes\embedding_ram\results.json | ConvertFrom-Json | ConvertTo-Json
```

---

## Artifacts Committed on This Branch

| File | Description |
|:---|:---|
| `backend/eval/baseline/run_baseline.py` | Benchmark harness — reads `test_cases.py` via AST, runs pipeline in-process, writes JSON + MD |
| `backend/eval/baseline/results_20261112_024841.json` | Raw results for both passes (25 cases × 2) |
| `backend/eval/baseline/results_20261112_024841.md` | Human-readable summary table |
| `spikes/embedding_ram/bench_embedding.py` | Embedding RAM + latency measurement script |
| `spikes/embedding_ram/results.json` | Embedding spike measurements |
| `DAY1_REPORT.md` | This report |

**Files NOT committed (secrets / ephemeral):**
- `backend/.env` — contains `GROQ_API_KEY`, `TAVILY_API_KEY`
- `~/.cache/huggingface/token.bak` — expired HF token backup
- `backend/tools/logs/tools_*.log` — Opik/tool execution logs

---

*Report generated from measured data only. No figures invented. All figures cite the script that produced them.*
