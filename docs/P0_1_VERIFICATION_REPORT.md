# P0.1 Verification Report

**Branch verified:** `p0-1-recovered` (commit `5ddd846`)  
**Worktree path:** `../axiom-p01-verify` (removed after verification)  
**Verification date:** 2026-11-14  
**Operator:** Forensic closeout — read-only inspection + offline test execution only. No production pipeline logic was modified.

---

## 1. Test Suite — `backend/tests/test_p0_integration.py`

### Tests Collected (6 total)

| # | Test Name | Category | Needs Live Groq? |
|:--|:---|:---|:---|
| 1 | `test_backend_health` | Liveness check | No (HTTP GET only) |
| 2 | `test_invalid_verdict_input_missing_topic` | Input validation | No (422 path, no LLM call) |
| 3 | `test_valid_verdict_schema_mocked` | Mocked unit test | No (`patch("app.get_axiom")`) |
| 4 | `test_backend_failure_handling` | Error propagation | No (`patch("app.get_axiom")`) |
| 5 | `test_missing_credentials_handling` | Credential error path | No (`patch("app.get_axiom")`) |
| 6 | `test_live_verdict_execution` | Live end-to-end | **Yes** (marked `@pytest.mark.live`) |

### Offline Run Results

**Command:**
```powershell
$env:GROQ_API_KEY="gsk_dummy_mock_key_for_offline_tests"
C:\Users\aryan\Anaconda3\python.exe -m pytest -p no:opik `
  ../axiom-p01-verify/backend/tests/test_p0_integration.py `
  -k "not test_live_verdict_execution" -v
```

**Result:** `5 passed, 1 deselected, 18 warnings in 34.97s`

| Test | Result | Notes |
|:---|:---|:---|
| `test_backend_health` | ✅ PASS | `/health` returns `{"status": "healthy", "timestamp": "..."}` |
| `test_invalid_verdict_input_missing_topic` | ✅ PASS | POST without `topic` → HTTP 422 Unprocessable Entity |
| `test_valid_verdict_schema_mocked` | ✅ PASS | Mocked `get_axiom()`, verified authentic schema: no `isDemo` injection |
| `test_backend_failure_handling` | ✅ PASS | RuntimeError in pipeline → HTTP 500 with `"Verdict generation failed"` detail |
| `test_missing_credentials_handling` | ✅ PASS | ValueError with `"GROQ_API_KEY is not set"` → HTTP 500 with that detail |
| `test_live_verdict_execution` | ⏭️ SKIPPED | Requires real `GROQ_API_KEY`; daily Groq quota exhausted |

**Deselection note:** The opik plugin (Comet ML tracing) crashes pytest on Anaconda Python 3.12.7 because `opik.plugins.pytest.summary` references `pytest.TestReport` which was removed in newer pytest. Workaround: `-p no:opik`. This is a test-runner environment issue — not a production code defect.

---

## 2. `/health` Endpoint — Liveness vs Readiness

**File:** `backend/app.py` lines 188–196  

```python
@app.get("/health")
@app.get("/api/health")
async def health_check():
    """Lightweight health check for Render to prevent OOM during startup."""
    from datetime import datetime
    return {
        "status": "healthy",
        "timestamp": str(datetime.now())
    }
```

**Finding:** The `/health` endpoint is a **pure liveness probe** — it returns `200 OK` immediately without checking:
- Database connectivity (SQLite/Postgres)
- LLM client initialization
- Redis/memory system availability
- LangGraph compilation state

**Implication:** A container or cloud host (e.g. Render) using `/health` as a readiness check will mark the service "ready" before the database tables are created (`startup_event` runs asynchronously) and before Groq client validation. If the service receives traffic during the startup window, real verdict calls could fail while `/health` reports healthy.

**Risk level:** LOW for Render (startup_event completes in ~1-2s before the first user request reaches the container), but MEDIUM for Kubernetes readinessProbe configurations where the probe fires faster than startup. No change to production logic recommended — documented here for future reference.

---

## 3. Database Fallback — `backend/database/engine.py`

**File:** `backend/database/engine.py` (29 lines total)

```python
database_url = os.getenv("DATABASE_URL")

if not database_url:
    sqlite_file_name = "user_memory.db"
    database_url = f"sqlite:///{sqlite_file_name}"
    connect_args = {"check_same_thread": False}
else:
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    connect_args = {}

engine = create_engine(database_url, echo=True, connect_args=connect_args)

def create_db_and_tables():
    from .models import UserMemory, AgentInteraction, DetectedPattern
    try:
        SQLModel.metadata.create_all(engine)
    except Exception as e:
        print(f'[WARN] Database initialization fallback: {e}')
```

**Analysis of data loss risk:**

| Scenario | Behavior | Data Loss Risk |
|:---|:---|:---|
| `DATABASE_URL` not set | Falls back to `sqlite:///user_memory.db` (relative path, local disk) | **Low** in dev; **High** on ephemeral cloud containers (Render, Fly.io) where disk is not persistent — SQLite file is wiped on redeploy |
| `DATABASE_URL` set but unreachable | `create_engine()` succeeds (lazy connect), but first query raises `OperationalError` | **High** — verdict calls that touch DB will fail silently if callers don't re-raise; `[WARN]` log is printed but startup proceeds normally |
| `create_all()` raises exception | Caught, logged as `[WARN]`, execution continues | **High** — tables do not exist; all subsequent writes fail at DB layer, not at application layer |

**Key finding:** The `except Exception` around `create_all()` is a **silent swallow**. If Postgres `DATABASE_URL` is set but unreachable at startup, the app starts cleanly, verdict results are computed, but write operations fail silently per-request. The user gets a verdict result but it is never persisted to memory — no error surfaces in the API response.

**Recommended fix (not applied — out of scope for harness-only closeout):** Separate `engine` construction (which is lazy) from connection validation (which is not). Add a startup connectivity probe:

```python
# Suggested future fix only - NOT applied
try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
except Exception as e:
    logger.critical(f"[FATAL] Database unreachable at startup: {e}")
    # Either raise to crash fast, or set a circuit-breaker flag
```

---

## 4. Frontend Mock Removal — `frontend/src/app/api/verdict/route.ts`

**File:** `frontend/src/app/api/verdict/route.ts` lines 66–86

**P0.1 Requirement:** Real-mode responses must not silently inject synthetic mock data (`reasoningGraph`, `confidenceHistory`, `memory_matches`) when the backend returns `null` or omits these fields.

**Verified code (lines 66–86):**
```typescript
// P0.1 REQUIREMENT: Do NOT silently inject mock reasoningGraph, confidenceHistory, or memory_matches
// Real-mode responses must contain only authentic backend outputs.
return NextResponse.json({
    ...data,
    reasoningGraph: data.reasoningGraph ?? null,
    confidenceHistory: data.confidenceHistory ?? null,
    memory_matches: data.memory_matches ?? null,
    isDemo: false
});
```

**Finding:** ✅ VERIFIED. The `?? null` pattern passes backend values through unchanged when present, and explicitly sets them to `null` (not to mock objects) when absent. `isDemo: false` is set explicitly on all real-mode responses.

**Demo mode isolation:** Demo mode is gated by:
1. `DEMO_MODE = !effectiveBackendUrl || effectiveBackendUrl === "demo"` — environment-variable guard
2. `request.headers.get("x-axiom-demo-mode") === "true"` — explicit caller opt-in header

Demo responses return `{ ...verdict, isDemo: true }` (line 30). Real-mode responses never inject synthetic graphs or memory matches. ✅

---

## 5. Deprecation Warnings Observed (Non-Blocking)

| Warning | Location | Severity |
|:---|:---|:---|
| `on_event` is deprecated; use lifespan event handlers | `backend/app.py:92` | LOW — works in FastAPI ≥0.100; will break in future major version |
| `datetime.utcnow()` deprecated | `backend/logic/agent_evolution.py:13` | LOW — scheduled removal in Python 3.14 |
| `json_encoders` deprecated (Pydantic V2) | Various model files | LOW — still functional, removed in Pydantic V3 |

None of these affect Day 1 baseline results or P0.1 verification.

---

## 6. Summary

| P0.1 Claim | Verified? | Evidence |
|:---|:---|:---|
| `gpt-oss-20b` model in codebase | ✅ Yes | `backend/.env:1`, `backend/graph/graph_utils.py:205` |
| `/health` endpoint present | ✅ Yes | `backend/app.py:188-196` — liveness only (no readiness checks) |
| Mock removal in frontend | ✅ Yes | `frontend/.../route.ts:66-74` — `?? null` pattern verified |
| `test_p0_integration.py` runs (offline) | ✅ Yes | 5/5 offline tests PASS |
| DB fallback risk (silent swallow) | ⚠️ Risk identified | `backend/database/engine.py:22-25` — exception suppressed at `create_all()` |
