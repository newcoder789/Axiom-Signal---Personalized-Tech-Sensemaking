# ROUTE INVENTORY & ARCHITECTURAL SURFACE AUDIT

**Date:** 2026-11-14  
**Scope:** Day 2 Task 1 — Comprehensive inventory of all FastAPI endpoints, Next.js API routes, mock/fake behaviors, and client-to-backend surface boundaries.

---

## 1. FastAPI Route Inventory (`backend/app.py`)

| Method | Path | Handler Name | Line | Reads/Writes DB? | Destructive? | Auth Today? | Decision | Rationale |
|:---|:---|:---|:---:|:---:|:---:|:---:|:---:|:---|
| `WEBSOCKET` | `/ws` | `websocket_endpoint` | 73 | No (in-memory WS) | No | None | **KEEP** | Real-time event propagation; auth deferred to Day 3. |
| `WEBSOCKET` | `/ws/notifications` | `websocket_endpoint` | 74 | No (in-memory WS) | No | None | **KEEP** | Alias for `/ws`. |
| `GET` | `/` | `read_root` | 165 | No | No | None | **KEEP** | Service metadata and endpoint discovery. |
| `GET` | `/api/test-broadcast` | `test_broadcast` | 175 | No | No | None | **REMOVE** | Debug test endpoint broadcasting synthetic notifications. |
| `GET` | `/health` | `health_check` | 188 | No | No | None | **KEEP** | Lightweight liveness probe (no I/O, fast 200 OK). |
| `GET` | `/api/health` | `health_check` | 189 | No | No | None | **KEEP** | Legacy alias for `/health`. |
| `POST` | `/api/verdict` | `get_verdict` | 198 | Reads & Writes (SQLite/Redis) | No | None | **KEEP** | Core decision pipeline entry point. |
| `POST` | `/api/memory/search` | `search_memory` | 329 | Reads (Redis Vector) | No | None | **KEEP** | Memory search for client typing. |
| `POST` | `/api/memory/patterns` | `get_patterns` | 385 | Reads (Redis Vector) | No | None | **KEEP** | Pattern extraction for user profile. |
| `POST` | `/api/assistant/summarize` | `assistant_summarize` | 421 | Reads (Redis) + LLM call | No | None | **KEEP** | Profile summarization. |
| `POST` | `/api/assistant/extract-actions` | `assistant_extract_actions` | 474 | Reads (Redis) + LLM call | No | None | **KEEP** | Next steps extractor. |
| `POST` | `/api/assistant/contradictions` | `assistant_find_contradictions` | 541 | Reads (Redis) + LLM call | No | None | **KEEP** | Tension / contradiction detector. |
| `GET` | `/api/assistant/memory/search` | `search_memories_endpoint` | 597 | Reads (SQLite `UserMemory`) | No | None | **KEEP** | Direct journal search. |
| `POST` | `/api/journal` | `create_journal_entry` | 616 | Writes (SQLite `UserMemory`) | No | None | **KEEP** | Journal entry ingestion. |
| `PATCH` | `/api/thoughts/{memory_id}` | `update_thought_endpoint` | 647 | Writes (SQLite `UserMemory`) | No | None | **KEEP** | Updates thought entry. |
| `GET` | `/api/thoughts/latest` | `get_latest_thought` | 668 | Reads (SQLite `UserMemory`) | No | None | **KEEP** | Latest thought retrieval. |
| `POST` | `/api/assistant/sync` | `trigger_data_sync` | 680 | Reads/Writes (Postgres -> SQLite) | Potential (sync overwrites) | None | **PROTECT** | Manual Postgres bridge sync trigger. |
| `GET` | `/api/thoughts/{memory_id}` | `get_thought_by_id` | 688 | Reads (SQLite `UserMemory`) | No | None | **KEEP** | Single thought lookup. |
| `POST` | `/api/agent/analyze` | `manual_pattern_analysis` | 703 | Reads/Writes (SQLite `DetectedPattern`) | No | None | **KEEP** | Manual pattern detector trigger. |
| `GET` | `/api/user/preferences` | `get_user_preferences_endpoint` | 712 | Reads (SQLite `UserMemory`) | No | None | **KEEP** | Retrieves user settings. |
| `POST` | `/api/user/preferences` | `update_user_preferences_endpoint` | 719 | Writes (SQLite `UserMemory`) | No | None | **KEEP** | Updates user settings. |
| `POST` | `/api/agent/interaction/feedback` | `record_interaction_feedback` | 726 | Writes (SQLite `AgentInteraction`) | No | None | **KEEP** | User feedback recorder. |
| `POST` | `/api/agent/task` | `execute_agent_task` | 754 | Reads/Writes DB & Memory | No | None | **KEEP** | Agent task execution handler. |
| `GET` | `/api/debug/state` | `get_debug_state` | 795 | Reads Memory & Evolution state | No | None | **REMOVE** | Leaks internal state without auth. |
| `POST` | `/api/user/memory/prune` | `prune_memories` | 809 | Writes (Deletes SQLite entries) | **Yes (Deletes old memories)** | None | **PROTECT** | Destructive prune endpoint; requires admin token. |
| `POST` | `/api/agent/strategy/override` | `override_strategy` | 817 | Writes (In-memory agent strategy) | Potential (overrides logic) | None | **PROTECT** | Alters global runtime behavior. |
| `DELETE` | `/api/user/memory/clear` | `clear_memories` | 835 | Writes (Drops all SQLite tables / rows) | **CRITICAL DESTRUCTIVE** | None | **PROTECT** | Nuclear memory wipe; requires strict admin token. |

---

## 2. Next.js Route Inventory (`frontend/src/app/api`)

| Method | Route Path | File Location | Line | Calls FastAPI? | Auth? | Decision | Rationale |
|:---|:---|:---|:---:|:---:|:---:|:---:|:---|
| `POST` | `/api/auth/[...nextauth]` | `frontend/src/app/api/auth/[...nextauth]/route.ts` | 1 | No | NextAuth handler | **KEEP** | NextAuth session handler. |
| `POST` | `/api/decide/analyze` | `frontend/src/app/api/decide/analyze/route.ts` | 3 | No (hardcoded demo JSON; grep found no `BACKEND_URL` call in this file) | none in route (no `getServerSession`; does not call `ensureUser`) | **KEEP** | UI decide analyze BFF route. |
| `POST` | `/api/decide/save` | `frontend/src/app/api/decide/save/route.ts` | 4 | No (Direct Neon/Drizzle DB) | none in route; actions.ts ensureUser() falls back to guest user (`route.ts:2,28` -> `actions.ts:182` / `ensureUser` `actions.ts:21-32`) | **KEEP** | Saves decision to Postgres. |
| `POST` | `/api/feedback` | `frontend/src/app/api/feedback/route.ts` | 18 | No (in-memory `feedbackStore`, not Drizzle) | none in route; `x-user-id` header or `"demo-user"` (`route.ts:21,54`) — does not call `ensureUser` | **KEEP** | Stores feedback. |
| `GET` | `/api/health` | `frontend/src/app/api/health/route.ts` | 4 | No | None | **KEEP** | Frontend liveness check. |
| `GET`, `POST` | `/api/journal` | `frontend/src/app/api/journal/route.ts` | 5,23 | No (Direct Neon/Drizzle DB) | none in route; actions.ts ensureUser() falls back to guest user (`route.ts:2,7,34` -> `getJournals` `actions.ts:110` / `createJournal` `actions.ts:62` / `ensureUser` `actions.ts:21-32`) | **KEEP** | Journal CRUD. |
| `GET` | `/api/journals` | `frontend/src/app/api/journals/route.ts` | 8 | No (Direct Neon/Drizzle DB) | none in route; actions.ts ensureUser() falls back to guest user (`route.ts:2,10,35` -> `actions.ts:110,62` / `ensureUser` `actions.ts:21-32`) | **KEEP** | Journal listings. |
| `GET`, `POST` | `/api/thoughts` | `frontend/src/app/api/thoughts/route.ts` | 26 | No (Direct Neon/Drizzle DB) | none in route; actions.ts ensureUser() falls back to guest user (`route.ts:2,31` -> `createThought` `actions.ts:182` / `ensureUser` `actions.ts:21-32`). File implements POST only (no GET handler). | **KEEP** | Thought capture. |
| `POST` | `/api/thoughts/analyze` | `frontend/src/app/api/thoughts/analyze/route.ts` | 20 | Yes (`BACKEND_URL/api/verdict`, `route.ts:31`) | none in route (no session check; no `ensureUser`) | **KEEP** | Proxies analysis. |
| `GET` | `/api/thoughts/recent` | `frontend/src/app/api/thoughts/recent/route.ts` | 8 | No (Direct Neon/Drizzle DB) | none in route; actions.ts ensureUser() falls back to guest user (`route.ts:2,13` -> `getRecentThoughts` `actions.ts:451` / `ensureUser` `actions.ts:21-32`) | **KEEP** | Fetches recent thoughts. |
| `GET`, `PUT`, `DELETE`| `/api/thoughts/[id]` | `frontend/src/app/api/thoughts/[id]/route.ts` | 6 | No (Direct Neon/Drizzle DB) | none in route (PATCH updates by id with no session and no `ensureUser`; `route.ts:14-26`) | **KEEP** | Individual thought CRUD. |
| `POST` | `/api/thoughts/[id]/feedback` | `frontend/src/app/api/thoughts/[id]/feedback/route.ts` | 23 | No (Direct Neon/Drizzle DB) | none in route; `lib/actions/feedback.ts` `ensureUser()` falls back to guest user (`route.ts:2,59` `submitFeedback` -> `feedback.ts:12-18,22`) | **KEEP** | Thought feedback. |
| `POST` | `/api/verdict` | `frontend/src/app/api/verdict/route.ts` | 7 | Yes (`effectiveBackendUrl/api/verdict`) | none in route (optional demo header `x-axiom-demo-mode`; no session check) | **KEEP** | Primary verdict BFF proxy route. |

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
