# Axiom Signal — Project Story Index

> **Audience:** CS student who built this, re-reading before an interview.  
> **Purpose:** Understand every change well enough to explain it out loud.  
> **Rule:** Every claim here is backed by a file in this repo.  

---

## Documents in this folder

| File | What it covers |
|---|---|
| [DAY_01_02_STORY.md](./DAY_01_02_STORY.md) | End-to-end narrative of Day 1 (measure) and Day 2 (fix): what V1 was, what was wrong, what we changed, and what is still open. |
| [DAY_03_STORY.md](./DAY_03_STORY.md) | Day 3 (3A + 3B + 3C) security hardening: who can log in, who can access whose data, quota. |

---

## Glossary — terms used in the story

**429 (Too Many Requests)** — an HTTP status code that an API (here: Groq's LLM API) sends when you have used up your quota. The number "429" is just the official code for "slow down." Compare with 503.

**503 (Service Unavailable)** — an HTTP status code that a *server you control* sends to its caller to say "I cannot fulfil this right now." In Day 2 we changed the backend to return 503 when it received a 429 from Groq, so the frontend could tell the difference between "our server is broken" and "the LLM quota is gone." In Day 3C we also return 503 when the global daily cap is reached (`service_budget_exhausted`).

**401 (Unauthorized)** — an HTTP status code meaning "you must be signed in." If you are not logged in and try to call a protected API route, Axiom returns `{"error":"unauthenticated"}` with status 401.

**404 (Not Found)** — normally "that page doesn't exist." In Axiom we also use it for IDOR: if you try to read or edit someone else's journal entry, you get 404, not 403, so you can't even tell whether that resource exists.

**Liveness** — a check that answers "is the process still running?" A liveness endpoint (`/health`) just returns 200 OK if the server process is alive. It does *not* check databases or external services.

**Readiness** — a check that answers "is the server ready to handle real requests?" A readiness endpoint (`/ready`) checks all dependencies (database connection, Redis connection) and returns 503 if any are down. Kubernetes and load balancers use this to decide whether to send traffic.

**Fail-fast** — a design rule: "if a required dependency is missing, crash immediately on startup instead of running in a broken state." Applied here to the database: in `production` mode the backend refuses to start if `DATABASE_URL` is not set.

**LangGraph** — a Python library that lets you define an AI pipeline as a *graph* of nodes. Each node is a function; the graph determines what order they run in. Axiom Signal's pipeline is a 5-node LangGraph graph.

**JWE (JSON Web Encryption)** — a standard for *encrypting* a session token. NextAuth uses JWE by default for its session cookies: the cookie is encrypted, not just signed, so its contents cannot be read without the secret key.

**JWT (JSON Web Token)** — a standard for *signing* a token so the recipient can verify it was not tampered with, but anyone can *read* the payload. In Day 3B we mint short-lived (60 s) HS256 JWTs in Next.js and verify them in FastAPI. This is different from JWE: our BFF tokens are not encrypted, only signed.

**BFF (Backend For Frontend)** — a Next.js server-side API route that acts as a middleman. The browser talks only to the BFF (same origin). The BFF mints a short-lived token and forwards the request to the FastAPI backend. This keeps the FastAPI backend off the public internet.

**IDOR (Insecure Direct Object Reference)** — a vulnerability where a user can access or modify another user's data by guessing or changing an ID in the URL/body. Example: `GET /api/thoughts/42` returned the thought with id=42 regardless of who owned it. Fixed in Day 3B by adding `JOIN journals ON journals.id = thoughts.journal_id WHERE journals.user_id = :current_user`.

**Repository layer** — a single module (`backend/repository.py`) that holds all per-user database queries. Every FastAPI route handler calls the repository; no route touches the DB directly. This makes ownership enforcement one place to audit.

**RRF (Reciprocal Rank Fusion)** — an algorithm for merging multiple ranked lists into one. If you search for "DuckDB" in both a semantic (meaning-based) index and a keyword index, RRF combines the two rank lists into a single ranked result. Used in memory search.

**TPM (Tokens Per Minute)** — a rate-limit unit on the Groq API. One token ≈ one word. Groq measures how many tokens you send in 60 seconds and rejects requests that exceed the limit with a 429.

**TPD (Tokens Per Day)** — the daily version of the same limit. The project calls this "UNRESOLVED" because it ran 25 verdicts without a 429 even though the arithmetic suggested the daily limit might be hit.

**Demo mode** — a flag (`x-axiom-demo-mode: true` request header) that tells the Next.js verdict route to return a hardcoded fake result without calling the backend at all. Used for the marketing landing page so it never touches the LLM quota.

**Drizzle ORM** — a TypeScript library that generates SQL queries from TypeScript types. The Next.js frontend uses Drizzle to talk to the Neon (hosted Postgres) database. It is *not* Prisma (an earlier report incorrectly said Prisma; fixed in Day 2).

**Atomic upsert** — `INSERT ... ON CONFLICT DO UPDATE ... WHERE count < limit RETURNING`. Postgres executes this as a single operation under a row-level lock, so two concurrent requests cannot both "see" `count = 9` and both succeed when the limit is 10. The `WHERE` clause means that if the row already exists and the count is at the limit, the UPDATE is skipped, the RETURNING clause returns no rows, and the application knows the limit was hit.
