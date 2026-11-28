# Manual Two-User & BFF Security Test Guide — Day 3B

**Branch:** `v2-dev`  
**Status:** MANUAL / PENDING (automated offline pytest & vitest checks passed; run this in a real browser + curl to verify end-to-end).

---

## Prerequisites

1. Ensure `BACKEND_JWT_SECRET` (at least 32 random characters, identical in both files) is set in:
   - `frontend/.env.local`
   - `backend/.env`
2. Start both servers in separate terminals:
   ```powershell
   # Terminal 1 — FastAPI backend
   cd backend
   uvicorn app:app --reload --port 8000

   # Terminal 2 — Next.js frontend
   cd frontend
   npm run dev
   ```

---

## 1. Direct FastAPI Call Without a Token (Expect `401`)

Run from PowerShell or bash:
```bash
curl -i http://localhost:8000/api/thoughts/latest
curl -i -X POST http://localhost:8000/api/verdict \
  -H "Content-Type: application/json" \
  -d '{"topic":"DuckDB","content":""}'
```
**Expected:** Both return `HTTP/1.1 401 Unauthorized`.

--- 

## 2. Token for User A Asking for User B's Data (Expect `400` or `404`)

Mint a short-lived HS256 token for `USER_A` (`11111111-1111-4111-8111-111111111111`) using `BACKEND_JWT_SECRET`, then pass `USER_B` (`22222222-2222-4222-8222-222222222222`) in the query or body:
```bash
# Query user_id mismatch -> expect HTTP 400
  curl -i -H "Authorization: Bearer <TOKEN_FOR_USER_A>" \
    "http://localhost:8000/api/thoughts/latest?user_id=22222222-2222-4222-8222-222222222222"

# Body user_id mismatch -> expect HTTP 400
curl -i -X POST http://localhost:8000/api/journal \
  -H "Authorization: Bearer <TOKEN_FOR_USER_A>" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"22222222-2222-4222-8222-222222222222","content":"Cross-user write"}'
```
**Expected:** Both return `HTTP/1.1 400 Bad Request` (`Supplied user_id does not match authenticated token`).

---

## 3. Two-User Browser Isolation (Manual)

1. In your main browser window, sign in with **GitHub Account 1** at `http://localhost:3000/api/auth/signin`.
2. Go to `/journal`, create a journal `"Account 1 Private Journal"`, and add a thought/decision. Note its URL `/journal/<id>`.
3. Open a **Private/Incognito** window and sign in with **GitHub Account 2**.
4. Confirm:
   - `"Account 1 Private Journal"` does **not** appear on `/journal` for Account 2.
   - Navigating directly to `/journal/<account-1-id>` or calling `PATCH /api/thoughts/<account-1-thought-id>` as Account 2 returns **404** (never 403, never Account 1's data).
   - Browser DevTools **Network** tab shows **zero** requests to `http://localhost:8000` (all calls go to same-origin `/api/...` BFF routes).
