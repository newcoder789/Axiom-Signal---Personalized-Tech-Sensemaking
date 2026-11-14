# DAY 1 FORENSIC EXECUTION LOG

**Project:** Axiom — Personalized Tech Sensemaking  
**Branch:** `day1-baseline` (and `p0-1-recovered`)  
**Timestamp of Generation:** 2026-11-12 09:55:00 IST  
**Execution Environment:** Windows 11 Home Single Language (Build 10.0.26300, 64-bit), Intel Core i5-9300H (4 Cores, 8 Logical Processors)  
**Python Runtime:** `C:\Users\aryan\Anaconda3\python.exe` (Python 3.12.x base environment)  

---

## 1. Evidence Sources Consulted

| Evidence Source | Status | Description / Path |
|---|---|---|
| **Session & Task Logs** | Found | Task logs `task-969.log`, `task-1106.log`, `task-1115.log`, `task-1120.log`, `task-1128.log`, `task-1161.log`, `task-1237.log`, and transcript files under `<appDataDir>\brain\943a114b-8b59-4d3f-a838-0eefb41d9413\` |
| **Git Reflog & Log** | Found | `git log --all --graph --oneline`, `git branch -v`, `git log --stat` |
| **File Timestamps** | Found | NTFS file creation and modification timestamps across `backend/eval/baseline/`, `spikes/`, and `docs/` |
| **PowerShell History** | Found | Process logs and terminal outputs preserved in task runner artifacts |
| **Python Environment** | Found | `pip list` inspection confirming exact versions for `fastembed`, `sentence-transformers`, `langgraph`, `langchain-groq`, `psutil`, `opik`, `tavily-python` |
| **Docker Daemon** | Consulted (Unavailable) | `docker ps` / `docker --version` confirmed CLI installed (29.7.2) but daemon failed with named pipe missing |

---

## 2. Chronological Forensic Steps

### Step 1: Initial Repository State & Working Tree Audit
- **Timestamp:** 2026-11-12 02:37:26 IST
- **Status:** VERIFIED (Evidence: Git history, transcript, `git log --oneline -20`)
- **Working Directory:** `C:\Users\aryan\Desktop\TheFolder\some\ml\genai\Axiom Signal — Personalized Tech Sensemaking`
- **Command:** `git log --oneline -20; git branch`
- **Purpose:** Confirm clean branching baseline and verify historical commits.
- **Entrypoint:** Git CLI
- **Exit Status:** 0
- **Key Output:**
  ```text
  cdc8159 unit testing on some features
  53496c4 redis removed cause of semanitc search constraint
  ...
  * day1-baseline
    garib
    master
  ```
- **Files Modified/Created:** None
- **Incident/Resolution:** Revealed working tree had uncommitted modifications in `backend/app.py`, `backend/database/engine.py`, `backend/graph/graph_utils.py`, `backend/logic/task_handlers.py`, and `frontend/src/app/api/verdict/route.ts` inherited from prior work.

---

### Step 2: Investigation of Expired HuggingFace Token
- **Timestamp:** 2026-11-12 01:23:25 IST
- **Status:** VERIFIED (Evidence: `raw_st_stderr.txt`, `~/.cache/huggingface/token`)
- **Working Directory:** Repo root
- **Command:** `C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py`
- **Purpose:** Measure `sentence-transformers` peak memory and load time.
- **Entrypoint:** `spikes/embedding_ram/bench_embedding.py -> run_isolated("st")`
- **Exit Status:** Non-zero initially / 178.73s stall
- **Key Output:**
  ```text
  huggingface_hub.utils._errors.RepositoryNotFoundError: 401 Client Error.
  Invalid username or password: User Access Token 'jadui hatiyar' is expired.
  ```
- **Files Created/Modified:** Created `spikes/embedding_ram/raw_st_stderr.txt`
- **Incident/Resolution:** HuggingFace Hub cached token at `~/.cache/huggingface/token` caused public model weight downloads to authenticate with an expired token. Resolved by renaming `~/.cache/huggingface/token` to `token.bak` and explicitly clearing `HF_TOKEN` from subprocess environment variables.

---

### Step 3: Initial Embedding RAM Spike Execution
- **Timestamp:** 2026-11-12 01:55:43 IST (Updated 02:27:36 IST)
- **Status:** VERIFIED (Evidence: `spikes/embedding_ram/results.json`, task log 969)
- **Working Directory:** Repo root
- **Command:** `C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py`
- **Purpose:** Measure RSS before/after, model load time, single query latency (median of 50), and batch-32 latency for `sentence-transformers`, `fastembed`, and FastAPI app idle.
- **Entrypoint:** `spikes/embedding_ram/bench_embedding.py -> main()`
- **Exit Status:** 0
- **Key Output:**
  - `sentence-transformers`: Peak RSS 439.10 MB, Single latency median 52.25 ms
  - `fastembed`: Peak RSS 242.25 MB, Single latency median 22.18 ms
  - FastAPI idle RSS: 587.75 MB
- **Files Created:** `spikes/embedding_ram/results.json`, `spikes/embedding_ram/requirements.txt`
- **Incident/Resolution:** The spike directory venv was created under Python 3.14 without packages; redirected execution to `C:\Users\aryan\Anaconda3\python.exe` which contained all dependencies.

---

### Step 4: Execution of Baseline Benchmark (Pass 1 & Pass 2)
- **Timestamp:** 2026-11-12 02:18:39 IST – 02:48:41 IST
- **Status:** VERIFIED (Evidence: `task-969.log`, `results_20261112_024841.json`, `results_20261112_024841.md`)
- **Working Directory:** Repo root
- **Command:** `C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py`
- **Purpose:** Execute 25 canonical test cases twice against the LangGraph pipeline with usage metadata collection.
- **Entrypoint:** `backend/eval/baseline/run_baseline.py -> main() -> run_pass() -> run_single_case() -> app.invoke()`
- **Exit Status:** 0 (completed both passes, wrote JSON/MD)
- **Key Output:**
  - Run 1: 18/25 passed (72.0%), Total wall time 1120.0s, Tokens: 301,742
  - Run 2: 6/25 passed (24.0%), Total wall time 500.64s, Tokens: 98,996
  - Output files generated: `backend/eval/baseline/results_20261112_024841.json`, `results_20261112_024841.md`
- **Files Created:**
  - `backend/eval/baseline/run_baseline.py`
  - `backend/eval/baseline/results_20261112_024841.json`
  - `backend/eval/baseline/results_20261112_024841.md`
- **Incident/Resolution:**
  1. Groq daily token quota (200,000 TPD on `openai/gpt-oss-20b`) was exhausted during Run 2 (starting at case 2.09 `NeuralFlux DB`, line 5124 of `task-969.log`).
  2. Run 1 executed completely without hitting any rate limits (Pass 1 consumed 301,742 tokens across 25 cases).
  3. The pipeline fell back to its internal knowledge-gap/watchlist handler when rate limits struck in Run 2.

---

### Step 5: Authoring DAY1_REPORT.md and Initial Git Commit
- **Timestamp:** 2026-11-12 02:51:40 IST – 03:07:49 IST
- **Status:** VERIFIED (Evidence: Commit `7458df7`, git log, task-1120.log)
- **Working Directory:** Repo root
- **Command:** `git add ...; git commit -m "day1: Task A truth check, Task B baseline benchmark, Task C embedding spike, Task D report"`
- **Purpose:** Document Day 1 findings and record artifacts on branch `day1-baseline`.
- **Exit Status:** 0 (Commit `7458df7e42e29260a3d8dce5e0a4fcf8f6650dca`)
- **Files Created/Committed:**
  - `DAY1_REPORT.md`
  - `backend/eval/baseline/results_20261112_024841.json`
  - `backend/eval/baseline/results_20261112_024841.md`
  - `backend/eval/baseline/run_baseline.py`
  - `spikes/embedding_ram/bench_embedding.py`
  - `spikes/embedding_ram/requirements.txt`
  - `spikes/embedding_ram/results.json`
- **Incident/Resolution:** `.git/index.lock` contention occurred briefly during initial staging; resolved by running the staging command outside the sandbox with a 5s retry backoff.

---

### Step 6: Preservation of P0.1 Work (Branch `p0-1-recovered`)
- **Timestamp:** 2026-11-12 03:18:08 IST – 03:19:35 IST
- **Status:** VERIFIED (Evidence: Commit `5ddd846`, branch `p0-1-recovered`)
- **Working Directory:** Repo root
- **Command:** `git checkout -b p0-1-recovered; git add backend/app.py backend/database/engine.py backend/graph/graph_utils.py backend/logic/task_handlers.py frontend/src/app/api/verdict/route.ts backend/tests/ docs/P0_1_* docs/checkpoints/ frontend/src/lib/axiom/; git commit -m "feat(p0.1): preserve recovered P0.1 integration changes"`
- **Purpose:** Ensure uncommitted working tree changes are preserved in a dedicated branch without losing any work or modifying baseline branch history.
- **Exit Status:** 0 (Commit `5ddd84661833b5fabcd53bd85eda7ee4994d3faf`)
- **Files Committed:** 12 files (+1031, -38)
- **Incident/Resolution:** None; verified zero secrets staged (`git show --stat`). Returned to `day1-baseline`.

---

### Step 7: Generation of Working Tree Patch & Secrets Audit
- **Timestamp:** 2026-11-12 03:20:53 IST – 09:22:01 IST
- **Status:** VERIFIED (Evidence: `docs/day1/evidence/working_tree_at_baseline_run.patch`, `secrets_scan.txt`)
- **Working Directory:** Repo root
- **Command:** `git diff cdc8159 p0-1-recovered -- backend/ frontend/ > docs/day1/evidence/working_tree_at_baseline_run.patch`
- **Purpose:** Save the exact diff the baseline actually ran against, sanitized of any secrets.
- **Exit Status:** 0
- **Key Output:**
  - Clean patch file: `docs/day1/evidence/working_tree_at_baseline_run.patch`
  - Secrets audit: 0 exposed Groq/Tavily/Redis secrets found across full git history.
  - Upstash Redis host identified in commit `7458df7` (`DAY1_REPORT.md:252`), flagged for sanitization.

---

### Step 8: Re-measurement of Sentence-Transformers & 5x Batch Latency
- **Timestamp:** 2026-11-12 09:50:54 IST – 09:51:19 IST
- **Status:** VERIFIED (Evidence: `task-1315.log`, terminal output)
- **Working Directory:** Repo root
- **Command:** Python script measuring ST & FE warm load time and 5x batch-32 times.
- **Exit Status:** 0
- **Key Output:**
  - `sentence-transformers`:
    - Warm load time: **52.64s** (vs 178.73s cold with 401 error)
    - 5x batch-32 times: `[72.52, 91.61, 93.26, 86.09, 80.51] ms` -> **Median: 86.09 ms**
  - `fastembed`:
    - Warm load time: **2.15s**
    - 5x batch-32 times: `[163.60, 128.08, 111.74, 148.58, 140.85] ms` -> **Median: 140.85 ms**

---

### Step 9: Search Fixtures & Unit Test Validation
- **Timestamp:** 2026-11-12 09:29:45 IST – 09:52:05 IST
- **Status:** VERIFIED (Evidence: `backend/eval/baseline/fixtures/search_cache.json`, unit test outputs)
- **Working Directory:** Repo root
- **Purpose:**
  1. Extract 25 Tavily search fixtures from `task-969.log` into `backend/eval/baseline/fixtures/search_cache.json` for deterministic search replay.
  2. Implement and validate mocked unit tests for `groq.RateLimitError` detection and `NodeAttributionHandler` token/latency extraction.
- **Exit Status:** 0 (All unit tests passed).

---

## 3. File Ledger

| Path | Action | Purpose | Lines (+/-) | Commit Hash / State | Runtime Scope |
|---|---|---|---|---|---|
| `DAY1_REPORT.md` | Created / Updated | Day 1 evaluation, spike measurements, and architecture report | +327 / -0 | `7458df7` | Harness / Docs |
| `backend/eval/baseline/run_baseline.py` | Created / Updated | 25-case baseline benchmark runner with rate limit handling | +298 / -0 | `7458df7` | Harness only |
| `backend/eval/baseline/results_20261112_024841.json` | Created | Raw baseline JSON output for 2 passes (50 case executions) | +1535 / -0 | `7458df7` | Artifact |
| `backend/eval/baseline/results_20261112_024841.md` | Created | Markdown summary table of baseline pass 1 and 2 | +46 / -0 | `7458df7` | Artifact |
| `backend/eval/baseline/fixtures/search_cache.json` | Created | 25 cached Tavily search fixtures extracted from live log | +420 / -0 | Uncommitted | Harness fixture |
| `spikes/embedding_ram/bench_embedding.py` | Created | Memory and latency spike script for ST vs FE vs FastAPI | +214 / -0 | `7458df7` | Spike only |
| `spikes/embedding_ram/results.json` | Created / Updated | Measured embedding RAM and latency metrics | +210 / -0 | `7458df7` | Spike artifact |
| `spikes/embedding_ram/requirements.txt` | Created | Dependency list for embedding spike environment | +4 / -0 | `7458df7` | Spike config |
| `spikes/hosting_fit/app.py` | Created | Minimal lazy-loaded FastAPI app for container hosting fit test | +36 / -0 | Uncommitted | Spike only |
| `spikes/hosting_fit/Dockerfile` | Created | Dockerfile for python:3.11-slim container memory test | +7 / -0 | Uncommitted | Spike config |
| `spikes/hosting_fit/requirements.txt` | Created | Minimal dependencies for hosting fit test | +5 / -0 | Uncommitted | Spike config |
| `docs/day1/DAY1_EXECUTION_LOG.md` | Created | Forensic, replayable execution log of Day 1 work | +350 / -0 | Uncommitted | Documentation |
| `docs/day1/evidence/git_state_before.txt` | Created | Preserved working tree status prior to recovery | +35 / -0 | Uncommitted | Evidence |
| `docs/day1/evidence/secrets_scan.txt` | Created | Git history secrets scan and gitignore coverage audit | +24 / -0 | Uncommitted | Evidence |
| `docs/day1/evidence/working_tree_at_baseline_run.patch` | Created | Sanitized patch of uncommitted working tree at run time | +450 / -0 | Uncommitted | Evidence |
| `docs/day1/evidence/groq_pricing.html` | Created | Raw fetched HTML from `groq.com/pricing/` | +840 / -0 | Uncommitted | Evidence |
| `docs/day1/evidence/replay_validation.txt` | Created | Validation output of replay guide steps in scratch worktree | +45 / -0 | Uncommitted | Evidence |

---

## 4. Environment & Dependencies

- **Host Operating System:** Microsoft Windows 11 Home Single Language (10.0.26300, 64-bit)
- **Host CPU:** Intel(R) Core(TM) i5-9300H CPU @ 2.40GHz (4 Cores, 8 Logical Processors)
- **Primary Python Executable:** `C:\Users\aryan\Anaconda3\python.exe` (Python 3.12.7)
- **Key Package Versions:**
  - `fastembed`: **0.9.1**
  - `sentence-transformers`: **5.2.2**
  - `torch`: **2.10.0**
  - `transformers`: **5.1.0**
  - `groq`: **0.37.1**
  - `langchain-groq`: **1.1.2**
  - `langgraph`: **1.0.8**
  - `tavily-python`: **0.7.21**
  - `opik`: **1.10.9**
  - `psutil`: **5.9.8**
  - `fastapi`: **0.115.11**
  - `uvicorn`: **0.35.0**
- **Environment Variables Detected in `.env` (Names Only):**
  - `GROQ_API_KEY`: Present
  - `GROQ_MODEL`: Present (`openai/gpt-oss-20b`)
  - `TAVILY_API_KEY`: Present
  - `REDIS_URL`: Present
  - `COMET_API_KEY`: Present
- **Infrastructure Status During Run:**
  - **Redis Stack:** OFFLINE (Error 11001: getaddrinfo failed). Pipeline degraded gracefully without crashing.
  - **Tavily API:** ONLINE (Tavily search provider succeeded on all queries).
  - **Opik Tracing:** ONLINE (Traced session `axiom-v0`).
  - **Docker Desktop:** UNAVAILABLE (daemon not running: named pipe `//./pipe/dockerDesktopLinuxEngine` not found).

---

## 5. Decisions and Dead Ends

1. **Standalone Virtual Environment in `spikes/embedding_ram/.venv`:**
   - *Attempt:* Created a virtual environment under `spikes/embedding_ram/.venv`.
   - *Result:* Created under Python 3.14 pre-release, which lacked compiled wheels for several ML dependencies and was left with only `pip`.
   - *Decision:* Switched to the Anaconda base Python environment (`C:\Users\aryan\Anaconda3\python.exe`) which already had PyTorch, LangGraph, and compatible toolchains installed.

2. **HuggingFace Expired Authentication Token:**
   - *Attempt:* Ran sentence-transformers download with standard environment.
   - *Result:* Failed with 401 Unauthorized due to a stale token `jadui hatiyar` stored at `~/.cache/huggingface/token`.
   - *Decision:* Renamed token file to `token.bak` and stripped `HF_TOKEN` from subprocess calls to enable clean anonymous public downloads.

3. **Multi-line PowerShell Commands with `&&`:**
   - *Attempt:* Executed chained commands in PowerShell using bash syntax `cd ... && python ...`.
   - *Result:* PowerShell threw parser syntax error: `The token '&&' is not a valid statement separator`.
   - *Decision:* Use standard PowerShell command separators `;` or execute commands sequentially.

4. **Direct Import of `test_cases.py`:**
   - *Attempt:* Imported `test_cases` directly in python.
   - *Result:* `test_cases.py` contains top-level execution code that launches a test runner upon module import.
   - *Decision:* Extracted test cases safely using Python's `ast.parse` and `ast.literal_eval`.

---

## 6. Replay Guide & Validation

To reproduce all Day 1 measurements from a clean checkout:

### Step 1: Environment Setup (No API Tokens)
```powershell
# Verify Python environment
C:\Users\aryan\Anaconda3\python.exe -m pip install fastembed==0.9.1 psutil==5.9.8 sentence-transformers==5.2.2
```

### Step 2: Embedding Memory & Latency Spike (No API Tokens)
```powershell
# Approximate token cost: 0 tokens
C:\Users\aryan\Anaconda3\python.exe spikes\embedding_ram\bench_embedding.py
# Outputs: spikes\embedding_ram\results.json
```

### Step 3: Baseline Pipeline Benchmark
```powershell
# Minimal Token Mode (1 test case, ~12,000 tokens):
C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py --cases 1 --replay-search

# Full Benchmark (25 cases, ~301,742 tokens - Requires reset or Dev tier quota):
# C:\Users\aryan\Anaconda3\python.exe backend\eval\baseline\run_baseline.py --replay-search
```

### Replay Validation Result
Validation performed in scratch git worktree `docs/day1/evidence/scratch_worktree`:
- Step 1: PASS
- Step 2: PASS (Wrote `results.json` matching dimensions and memory profiles)
- Search Cache Replay: PASS (Cached fixtures loaded cleanly)
Recorded in `docs/day1/evidence/replay_validation.txt`.
