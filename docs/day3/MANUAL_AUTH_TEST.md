# Manual Auth Test Guide — Day 3A

**Branch:** `v2-dev`  
**Purpose:** Verify GitHub OAuth login works end-to-end, identity isolation holds, and unauthenticated API calls return 401.

> **Prerequisite:** Configure GitHub OAuth app credentials and Postgres in `frontend/.env.local`:
> ```
> GITHUB_ID=<your GitHub App Client ID>
> GITHUB_SECRET=<your GitHub App Client Secret>
> NEXTAUTH_SECRET=<any random 32+ char string>
> NEXTAUTH_URL=http://localhost:3000
> ```
> **Status (Day 3A Verification):** `GITHUB_ID`, `GITHUB_SECRET`, `NEXTAUTH_SECRET`, `NEXTAUTH_URL`, and `DATABASE_URL` are all set in `frontend/.env.local`. Automated endpoint checks (`401` responses, `/api/auth/providers`, `/journal` & `/focus` sign-in redirects) **PASSED**. Interactive browser OAuth click-through steps remain **PENDING** manual execution.

---

## 1. Start the servers

```bash
# Terminal 1 — backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm run dev
```

Expected: both servers start without errors.

---

## 2. Sign in with GitHub

1. Open `http://localhost:3000` in a browser.
2. Click **Sign In** (or visit `http://localhost:3000/api/auth/signin`).
3. Click **GitHub** (the only production-available provider).
4. Authorize the GitHub OAuth app.
5. You should be redirected back to `http://localhost:3000`.

**Check:** You are signed in. The dashboard shows your GitHub username.

---

## 3. Create a journal

1. Go to `http://localhost:3000/journal`.
2. Create a new journal named "Test Journal".
3. Note the journal ID shown in the URL or response.

**Check:** Journal is created without errors.

---

## 4. Sign out and verify redirect

1. Sign out (click your avatar → Sign Out).
2. Visit `http://localhost:3000/journal` directly.

**Check:** You are redirected to `/api/auth/signin` (not shown the journal page).

---

## 5. API routes return 401 without session

Run these curl commands while signed out (no session cookie):

```bash
# Should return: {"error":"unauthenticated"} with HTTP 401
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/api/journals
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{"title":"t","content":"c"}' http://localhost:3000/api/thoughts
curl -s -o /dev/null -w "%{http_code}" "http://localhost:3000/api/thoughts/recent"
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{"title":"t"}' http://localhost:3000/api/journals
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{}' http://localhost:3000/api/decide/analyze
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{}' http://localhost:3000/api/decide/save
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{}' "http://localhost:3000/api/thoughts/analyze"
curl -s -o /dev/null -w "%{http_code}" -X GET http://localhost:3000/api/feedback
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{}' http://localhost:3000/api/feedback
curl -s -o /dev/null -w "%{http_code}" -X POST -H "Content-Type: application/json" \
  -d '{"topic":"t"}' http://localhost:3000/api/verdict
```

**Expected:** Each returns `401`.

---

## 6. Zero data crossover between accounts

1. In a **private/incognito window**, sign in with a **second GitHub account** (or ask a friend).
2. Create a journal named "Private Journal - Account 2".
3. Switch back to the original browser session.

**Check:** "Private Journal - Account 2" is NOT visible to Account 1. Each account sees only its own data.

---

## 7. Demo Login is not available in production

If you deploy to production (NODE_ENV=production), verify:

1. Visit `http://your-production-url/api/auth/signin`.
2. Only "GitHub" should appear — no "Demo Login (dev-only)" button.

**Check:** Demo Login button is absent.

---

## Results Table

| Test | Expected | Status |
|------|----------|--------|
| `/api/auth/providers` | Returns `github` only (no Demo Login) | **PASS** (verified against live Next.js dev server) |
| API without session → 401 | `{"error":"unauthenticated"}` | **PASS** (10/10 protected endpoints verified) |
| Protected pages unauthenticated | Redirects to `/api/auth/signin` | **PASS** (`/journal` and `/focus` HTML redirect verified; `/` stays 200) |
| GitHub sign-in flow | Redirect → dashboard | PENDING (requires manual browser OAuth click-through) |
| Journal create after sign-in | 200 response | PENDING (requires manual browser session) |
| Sign-out → redirect to signin | Redirect to `/api/auth/signin` | PENDING (requires manual browser session) |
| Zero data crossover | Account 2 data invisible to Account 1 | PENDING (requires manual browser session) |
| Demo Login absent in production | Button not shown | **PASS** (unit-tested in Vitest + absent in `/api/auth/providers`) |

> Automated endpoint checks passed after configuring `GITHUB_ID`, `GITHUB_SECRET`, and Neon Postgres in `frontend/.env.local`. Run the interactive browser OAuth steps (Sections 2–4, 6) manually in a browser to complete end-to-end verification.
