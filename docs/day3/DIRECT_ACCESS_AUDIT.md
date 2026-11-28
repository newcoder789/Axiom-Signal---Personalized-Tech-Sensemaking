# Direct Model / MemoryService Access Audit

**Date:** 2026-11-28  
**Scope:** Every handler in `backend/app.py` that touches a per-user model or `MemoryService` directly instead of `backend/repository.py`.

---

## Findings

| File:Line | Symbol Accessed | Handler / Route | Admin-only? | Action |
|:---|:---|:---|:---:|:---|
| `app.py:167-171` | `axiom_instance.memory_manager` | `get_axiom()` startup — wires `AxiomNotificationEngine`; not a user request handler | N/A — startup wiring | Acceptable; not a per-user query |
| `app.py:488,493` | `axiom.memory_manager.get_user_profile_summary(profile)` | `POST /api/assistant/summarize` | No (BFF JWT required) | Uses Redis-based profile store (LangGraph memory pipeline), not `UserMemory` SQLite table. `repository.py` covers SQLite `UserMemory` only. This call uses a different memory abstraction. **Acceptable interim state.** |
| `app.py:542,546` | `axiom.memory_manager.get_user_profile_summary(profile)` | `POST /api/assistant/extract-actions` | No (BFF JWT required) | Same as above — LangGraph Redis memory pipeline. **Acceptable interim state.** |
| `app.py:605,609` | `axiom.memory_manager.get_user_profile_summary(profile)` | `POST /api/assistant/contradictions` | No (BFF JWT required) | Same as above. **Acceptable interim state.** |
| `app.py:902-908` | `from memory.memory_service import MemoryService` / `MemoryService().clear_all_memories(userId)` | `DELETE /api/user/memory/clear` | **Yes** (`verify_admin_token` required) | Admin-only nuclear reset. `repository.py` exposes `clear_all_memories` as well, but admin routes pre-date the Day 3B refactor. **Acceptable; not user-facing.** |

## Summary

- **5 occurrences** across 4 handlers.
- **4 occurrences** (`/api/assistant/summarize`, `/api/assistant/extract-actions`, `/api/assistant/contradictions`) use `axiom.memory_manager.get_user_profile_summary()` — a **different memory abstraction** (Redis-backed LangGraph profile summary, not the SQLite `UserMemory` table covered by `repository.py`). All 3 routes are gated by `Depends(get_current_user)`.
- **1 occurrence** (`DELETE /api/user/memory/clear`) uses `MemoryService` directly but is **admin-only** (guarded by `verify_admin_token`).
- **None** of these bypass `repository.py` for per-user data operations accessible to ordinary users.

## Tests Running WITHOUT `get_current_user` Override

The following test groups in `test_day3b_security.py` exercise the FastAPI test client **without** the `get_current_user` dependency override and explicitly prove `401`:

| Test Name | Route(s) Probed | Expected Result |
|:---|:---|:---|
| `test_token_missing_returns_401` | `GET /api/thoughts/latest` (no header) | `401` |
| `test_token_expired_returns_401` | `GET /api/thoughts/latest` (expired token) | `401` |
| `test_token_wrong_aud_returns_401` | `GET /api/thoughts/latest` (wrong audience) | `401` |
| `test_token_wrong_iss_returns_401` | `GET /api/thoughts/latest` (wrong issuer) | `401` |
| `test_token_wrong_signature_returns_401` | `GET /api/thoughts/latest` (wrong secret) | `401` |
| `test_token_alg_none_returns_401` | `GET /api/thoughts/latest` (alg=none) | `401` |
| `test_token_non_uuid_sub_returns_401` | `GET /api/thoughts/latest` (non-UUID sub) | `401` |
| `test_all_protected_routes_require_bearer_token[*]` | All 15 protected FastAPI routes (parametrized) | `401` each |

All 8 test names above pass with `PYTEST_EXIT=0` (run `2026-11-28`, `51 passed`).
