# ROUTE INVENTORY & ARCHITECTURAL SURFACE AUDIT

**Date:** 2026-11-14  
**Scope:** Day 2 Task 1 — Comprehensive inventory of all FastAPI endpoints, Next.js API routes, mock/fake behaviors, and client-to-backend surface boundaries.

---

## 1. FastAPI Route Inventory (`backend/app.py`)

| Method | Path | Handler Name | Line | Reads/Writes DB? | Destructive? | Auth Today? | v2 Auth (Day 3B) | Decision | Rationale |
|:---|:---|:---|:---:|:---:|:---:|:---:|:---|:---:|:---|
| `WEBSOCKET` | `/ws` | `websocket_endpoint` | 73 | No (in-memory WS) | No | None | **BFF JWT (`?token=` / Bearer; `1008` if missing)** | **KEEP** | Real-time event propagation; auth enforced in Day 3B. |
| `WEBSOCKET` | `/ws/notifications` | `websocket_endpoint` | 74 | No (in-memory WS) | No | None | **BFF JWT (`?token=` / Bearer; `1008` if missing)** | **KEEP** | Alias for `/ws`. |
| `GET` | `/` | `read_root` | 165 | No | No | None | **Public** | **KEEP** | Service metadata and endpoint discovery. |
| `GET` | `/api/test-broadcast` | `test_broadcast` | 175 | No | No | None | **Removed (404)** | **REMOVE** | Debug test endpoint broadcasting synthetic notifications. |
| `GET` | `/health` | `health_check` | 188 | No | No | None | **Public** | **KEEP** | Lightweight liveness probe (no I/O, fast 200 OK). |
| `GET` | `/api/health` | `health_check` | 189 | No | No | None | **Public** | **KEEP** | Legacy alias for `/health`. |
| `POST` | `/api/verdict` | `get_verdict` | 198 | Reads & Writes (SQLite/Redis) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Core decision pipeline entry point. |
| `POST` | `/api/memory/search` | `search_memory` | 329 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Memory search for client typing. |
| `POST` | `/api/memory/patterns` | `get_patterns` | 385 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Pattern extraction for user profile. |
| `POST` | `/api/assistant/summarize` | `assistant_summarize` | 421 | Reads (Redis) + LLM call | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Profile summarization. |
| `POST` | `/api/assistant/extract-actions` | `assistant_extract_actions` | 474 | Reads (Redis) + LLM call | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Next steps extractor. |
| `POST` | `/api/assistant/contradictions` | `assistant_find_contradictions` | 541 | Reads (Redis) + LLM call | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Tension / contradiction detector. |
| `GET` | `/api/assistant/memory/search` | `search_memories_endpoint` | 597 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Direct journal search. |
| `POST` | `/api/journal` | `create_journal_entry` | 616 | Writes (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Journal entry ingestion. |
| `PATCH` | `/api/thoughts/{memory_id}` | `update_thought_endpoint` | 647 | Writes (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Updates thought entry. |
| `GET` | `/api/thoughts/latest` | `get_latest_thought` | 668 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Latest thought retrieval. |
| `POST` | `/api/assistant/sync` | `trigger_data_sync` | 680 | Reads/Writes (Postgres -> SQLite) | Potential (sync overwrites) | None | **Admin Token (`X-Admin-Token`)** | **PROTECT** | Manual Postgres bridge sync trigger. |
| `GET` | `/api/thoughts/{memory_id}` | `get_thought_by_id` | 688 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Single thought lookup. |
| `POST` | `/api/agent/analyze` | `manual_pattern_analysis` | 703 | Reads/Writes (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Manual pattern detector trigger. |
| `GET` | `/api/user/preferences` | `get_user_preferences_endpoint` | 712 | Reads (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Retrieves user settings. |
| `POST` | `/api/user/preferences` | `update_user_preferences_endpoint` | 719 | Writes (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Updates user settings. |
| `POST` | `/api/agent/interaction/feedback` | `record_interaction_feedback` | 726 | Writes (Repository) | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | User feedback recorder. |
| `POST` | `/api/agent/task` | `execute_agent_task` | 754 | Reads/Writes DB & Memory | No | None | **BFF JWT (`Depends(get_current_user)`)** | **KEEP** | Agent task execution handler. |
| `GET` | `/api/debug/state` | `get_debug_state` | 795 | Reads Memory & Evolution state | No | None | **Removed (404)** | **REMOVE** | Leaks internal state without auth. |
| `POST` | `/api/user/memory/prune` | `prune_memories` | 809 | Writes (Deletes SQLite entries) | **Yes (Deletes old memories)** | None | **Admin Token (`X-Admin-Token`)** | **PROTECT** | Destructive prune endpoint; requires admin token. |
| `POST` | `/api/agent/strategy/override` | `override_strategy` | 817 | Writes (In-memory agent strategy) | Potential (overrides logic) | None | **Admin Token (`X-Admin-Token`)** | **PROTECT** | Alters global runtime behavior. |
| `DELETE` | `/api/user/memory/clear` | `clear_memories` | 835 | Writes (Drops all SQLite tables / rows) | **CRITICAL DESTRUCTIVE** | None | **Admin Token (`X-Admin-Token`)** | **PROTECT** | Nuclear memory wipe; requires strict admin token. |

---

## 2. Next.js Route Inventory (`frontend/src/app/api`)

| Method | Route Path | File Location | Line | Calls FastAPI? | Auth Today? | v2 Auth (Day 3B) | Quota (Day 3C) | Decision | Rationale |
|:---|:---|:---|:---:|:---:|:---:|:---|:---|:---:|:---|
| `POST` | `/api/auth/[...nextauth]` | `frontend/src/app/api/auth/[...nextauth]/route.ts` | 1 | No | NextAuth handler | **Public (NextAuth)** | None | **KEEP** | NextAuth session handler. |
| `POST` | `/api/decide/analyze` | `frontend/src/app/api/decide/analyze/route.ts` | 3 | Yes (non-demo path) | none in route | **`requireApiUserId()` (401)** | **COUNTED** (non-demo path) | **KEEP** | UI decide analyze BFF route. |
| `POST` | `/api/decide/save` | `frontend/src/app/api/decide/save/route.ts` | 4 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401) + ownership (404)** | None (DB write) | **KEEP** | Saves decision to Postgres. |
| `POST` | `/api/feedback` | `frontend/src/app/api/feedback/route.ts` | 18 | No (in-memory `feedbackStore`, not Drizzle) | none in route | **`requireApiUserId()` (401)** | None | **KEEP** | Stores feedback. |
| `GET` | `/api/health` | `frontend/src/app/api/health/route.ts` | 4 | No | None | **Public** | None | **KEEP** | Frontend liveness check. |
| `GET`, `POST` | `/api/journal` | `frontend/src/app/api/journal/route.ts` | 5,23 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401)** | None (DB CRUD) | **KEEP** | Journal CRUD. |
| `GET` | `/api/journals` | `frontend/src/app/api/journals/route.ts` | 8 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401)** | None (DB read) | **KEEP** | Journal listings. |
| `POST` | `/api/memory/search` | `frontend/src/app/api/memory/search/route.ts` | 1 | Yes (`BACKEND_URL/api/memory/search`) | (Added Day 3B) | **`requireApiUserId()` (401) + BFF JWT** | Not counted (read-only) | **KEEP** | Proxies memory search from browser. |
| `POST` | `/api/memory/patterns` | `frontend/src/app/api/memory/patterns/route.ts` | 1 | Yes (`BACKEND_URL/api/memory/patterns`) | (Added Day 3B) | **`requireApiUserId()` (401) + BFF JWT** | Not counted (read-only) | **KEEP** | Proxies pattern extraction from browser. |
| `POST` | `/api/thoughts` | `frontend/src/app/api/thoughts/route.ts` | 26 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401) + ownership (404)** | None (DB write) | **KEEP** | Thought capture. |
| `POST` | `/api/thoughts/analyze` | `frontend/src/app/api/thoughts/analyze/route.ts` | 20 | Yes (`BACKEND_URL/api/verdict`, `route.ts:31`) | none in route | **`requireApiUserId()` (401) + BFF JWT** | **COUNTED** | **KEEP** | Proxies analysis. |
| `GET` | `/api/thoughts/recent` | `frontend/src/app/api/thoughts/recent/route.ts` | 8 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401)** | None (DB read) | **KEEP** | Fetches recent thoughts. |
| `GET`, `PATCH`, `DELETE`| `/api/thoughts/[id]` | `frontend/src/app/api/thoughts/[id]/route.ts` | 6 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401) + ownership (404)** | None (DB CRUD) | **KEEP** | Individual thought CRUD. |
| `POST` | `/api/thoughts/[id]/feedback` | `frontend/src/app/api/thoughts/[id]/feedback/route.ts` | 23 | No (Direct Neon/Drizzle DB) | none in route | **`requireApiUserId()` (401) + ownership (404)** | None (DB write) | **KEEP** | Thought feedback. |
| `POST` | `/api/verdict` | `frontend/src/app/api/verdict/route.ts` | 7 | Yes (`effectiveBackendUrl/api/verdict`) | none in route | **`requireApiUserId()` (401) + BFF JWT** | **COUNTED** (non-demo) | **KEEP** | Primary verdict BFF proxy route. |

---

## 3. Mock and Fabricated Behavior Inventory

Total audited occurrences across codebase: **171 hits**. Key findings grouped by impact:

| File & Line | Context / Code Snippet | Affects Real Responses? | Severity | Action & Decision |
|:---|:---|:---:|:---:|:---|
| `backend/tools/web_search.py:106-150` | `_simulate_search()` generates fake URLs and articles using `random.choice(["Medium", "Hacker News", ...])` when Tavily and SerpAPI keys are absent. | **YES (CRITICAL)** | HIGH | **REMOVE IMMEDIATELY (Task 2)**. Replace with explicit deterministic empty result `{"results": [], "search_available": False, "reason": "no_search_api_key"}`. |
| `backend/app.py:360` | `search_memory` endpoint returns `"similarity": 0.85 # Mock for now` for decision matches. | **YES** | MEDIUM | **KEEP/LABEL**. Note as uncomputed similarity in V1 report; calculate or set null. |
| `backend/app.py:412-435` | Assistant endpoints fall back to `DEMO_USER_PROFILE` if custom profile has no recent decisions. | **YES** | MEDIUM | **KEEP (INTERIM)**. Fallback for demo stability; document in report. |
| `frontend/src/app/api/verdict/route.ts:25-31` | Explicit demo mode (`DEMO_MODE` or `x-axiom-demo-mode: true`) returns synthetic `getDemoVerdict()`. | **NO** (Gated by header/env; returns `isDemo: true`) | LOW | **KEEP**. Explicitly labeled as demo mode. |
| `frontend/src/app/api/verdict/route.ts:66-74` | Passes `reasoningGraph: data.reasoningGraph ?? null` (P0.1 mock removal confirmed). | **NO** | CLEAN | **KEEP**. Verified authentic pass-through. |
| `backend/integration/app_connector.py:90` | `print(f"[DATE] Scheduled follow-up for {item} (mocked)")` | **NO** (Stub event listener) | LOW | **KEEP**. Stub log. |
| `backend/tests/test_p0_integration.py` | Unit test suite using `unittest.mock.MagicMock` to isolate FastAPI test execution. | **NO** (Test runner only) | CLEAN | **KEEP**. Legitimate unit test isolation. |

---

## 4. Browser-to-FastAPI Direct Calls (Bypass BFF)

Audited client-side code directly contacting FastAPI (`http://localhost:8000` via `NEXT_PUBLIC_API_URL` or `API_BASE_URL`):

1. **`frontend/src/lib/memory.ts:5-64`**
   - Direct call: `fetch(`${BACKEND_URL}/api/memory/search`)`
   - Direct call: `fetch(`${BACKEND_URL}/api/memory/patterns`)`
   - **Invoked from client components:**
     - `frontend/src/app/components/journal/MemoryEnhancedJournal.tsx:4, 30`
     - `frontend/src/components/journal/MemoryEnhancedJournal.tsx:4, 34`
   - **Vulnerability / Problem:** The browser invokes FastAPI on port 8000 directly without passing through NextAuth or Next.js route handlers. If FastAPI is deployed behind a private VPC or requires CORS, client requests fail.
   - **Day 2 Decision:** **INVENTORY ONLY**. Do not refactor today (BFF consolidation is scheduled for Day 3). Documented as architectural gap.

2. **`frontend/src/lib/axiom.ts:49`**
   - Direct call: `fetch(`${BACKEND_URL}/api/verdict`)`
   - Utility function `generateVerdict` in `axiom.ts`. Currently most UI forms call `/api/verdict` (Next.js route), but this helper exists.
   - **Day 2 Decision:** **INVENTORY ONLY**.
