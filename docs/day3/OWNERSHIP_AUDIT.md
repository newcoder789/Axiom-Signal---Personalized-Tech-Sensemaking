# Ownership (IDOR) Audit — Day 3B

**Branch:** `v2-dev`  
**Rule:** Every query and mutation on user-owned tables (`journals`, `thoughts`, `feedback`, `feedbackAdjustments`) must be scoped to the authenticated `userId`. Because `thoughts` has no `user_id` column, ownership **must** join through `journals.userId`. Non-owned or missing resources return **404** (not 403).

| Location | Operation | How Ownership Was Enforced (Before) | Audit Status | Fix Applied |
|:---|:---|:---|:---:|:---|
| `actions.ts` `getJournal` | Read journal by id | `and(eq(journals.id, id), eq(journals.userId, userId))` | **OK** | Unchanged |
| `actions.ts` `getJournals` | List user journals | `eq(journals.userId, userId)` | **OK** | Unchanged |
| `actions.ts` `getJournalBySlug` | Read journal by slug | `and(eq(journals.slug, slug), eq(journals.userId, userId))` | **OK** | Unchanged |
| `actions.ts` `getActiveDecisions` | List active decisions | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` | **OK** | Unchanged |
| `actions.ts` `getRecentThoughts` | List recent thoughts | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` | **OK** | Unchanged |
| `actions.ts` `searchRelatedThoughts` | Search thoughts | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` | **OK** | Unchanged |
| `actions.ts` `getDashboardStats` | Dashboard stats | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` | **OK** | Unchanged |
| `actions.ts` `createThought` | Insert thought (with `journalId`) | None when `data.journalId` was supplied | **MISSING** | Verify `journals.id = journalId AND journals.userId = userId`; throw `Journal not found` (404 in `/api/decide/save`) |
| `actions.ts` `getThoughtById` | Read thought by id | `eq(thoughts.id, id)` only (no journal join) | **MISSING** | `innerJoin(journals, ...)` + `and(eq(thoughts.id, id), eq(journals.userId, userId))` |
| `actions.ts` `getThoughtEvolution` | Walk thought parent chain | Called unguarded `getThoughtById` + `eq(thoughts.id, parentId)` | **MISSING** | Uses owner-scoped `getThoughtById` + `innerJoin(journals, ...)` on parent walk |
| `actions.ts` `getThoughtsByJournal` | List thoughts in journal | `eq(thoughts.journalId, journalId)` only | **MISSING** | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` |
| `actions.ts` `updateThought` | Update thought by id | `where(eq(thoughts.id, id))` only | **MISSING** | Verifies ownership via `getThoughtById(id)` first; throws `Thought not found` |
| `actions.ts` `searchThoughts` | Filtered thought search | No `journals` join or `userId` filter | **MISSING** | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` |
| `actions.ts` `getThoughtHistory` | List thought versions | `or(eq(thoughts.id, thoughtId), eq(thoughts.parentId, thoughtId))` only | **MISSING** | `innerJoin(journals, ...)` + `eq(journals.userId, userId)` |
| `actions.ts` `updateThoughtFeedback` | Update thought feedback JSON | `where(eq(thoughts.id, thoughtId))` only | **MISSING** | Verifies ownership via `getThoughtById(thoughtId)` first |
| `actions/feedback.ts` `submitFeedback` | Insert feedback + update thought | `where(eq(thoughts.id, thoughtId))` without owner check | **MISSING** | Inside transaction, joins `journals` on `journals.userId = userId`; throws `Thought not found` (404) |
| `api/thoughts/[id]/route.ts` `PATCH` | Update thought by id | `requireApiUserId()` only; updated any `thoughts.id` | **MISSING** | Verifies `thoughts.id = id AND journals.userId = userId`; returns **404** if not owned |
| `api/feedback/route.ts` `GET` / `POST` | In-memory feedback | Scoped by `userId` from `requireApiUserId()` | **OK** | Unchanged |
| `api/journals/route.ts`, `api/journal/route.ts` | List/create journals | Delegates to `getJournals()` / `createJournal()` (`userId` filtered) | **OK** | Unchanged |
| `backend/app.py` per-user routes | `UserMemory` / `UserPreference` / `AgentInteraction` | Previously accepted `user_id` from query/body (`"default"`) and called `MemoryService` directly | **MISSING** | All routes use `Depends(get_current_user)` and delegate to `backend/repository.py` (requires `user_id`); cross-user reads/updates return **404** |
