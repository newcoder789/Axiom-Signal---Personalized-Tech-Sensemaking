# P0.1 Model Benchmark Evidence Review

**Source Artifact:** `backend/eval/model_benchmark_results.json` (committed under `docs/day2/evidence/model_benchmark_results.json`)  
**Date of Audit:** 2026-11-14  
**Auditor:** Forensic Engineering Review (Day 2 Task 8)

---

## 1. Benchmark Execution Summary

The benchmark recorded evaluations across two models and five synthetic evaluation tasks:
- **Evaluated Models:**
  1. `openai/gpt-oss-20b` (Groq hosted)
  2. `openai/gpt-oss-120b` (Groq hosted)
- **The 5 Evaluation Topics:**
  - `T1`: PostgreSQL 17 for new multi-tenant architecture
  - `T2`: FastAPI vs Go for async microservices
  - `T3`: Zig programming language for production services
  - `T4`: Devin AI coding agent for autonomous PR workflows
  - `T5`: Kafka vs RabbitMQ for event-driven backend

---

## 2. Comparative Data Table

| Task ID | Topic | Metric | `gpt-oss-20b` | `gpt-oss-120b` | Variance / Delta |
|:---|:---|:---|---:|---:|---:|
| **T1** | PostgreSQL 17 | Verdict / Confidence | `watchlist` (low) | `explore` (medium) | Discrepancy (freshness handling) |
| | | Latency | 8.28 s | 9.49 s | +14.6% slower |
| | | Est. Cost (USD) | $0.000118 | $0.000356 | 3.0× higher cost |
| **T2** | FastAPI vs Go | Verdict / Confidence | `explore` (medium) | `explore` (medium) | Exact match |
| | | Latency | 37.41 s | 55.29 s | +47.8% slower |
| | | Est. Cost (USD) | $0.000152 | $0.000353 | 2.3× higher cost |
| **T3** | Zig | Verdict / Confidence | `ignore` (low) | `ignore` (low) | Exact match |
| | | Latency | 37.00 s | 34.87 s | -5.8% faster |
| | | Est. Cost (USD) | $0.000133 | $0.000297 | 2.2× higher cost |
| **T4** | Devin AI | Verdict / Confidence | `ignore` (low) | `ignore` (low) | Exact match |
| | | Latency | 37.80 s | 44.70 s | +18.3% slower |
| | | Est. Cost (USD) | $0.000121 | $0.000259 | 2.1× higher cost |
| **T5** | Kafka vs RabbitMQ | Verdict / Confidence | `pursue` (high) | `explore` (medium) | Discrepancy (confidence) |
| | | Latency | 63.30 s | 62.55 s | Comparable (~63s) |
| | | Est. Cost (USD) | $0.000140 | $0.000340 | 2.4× higher cost |
| **Averages**| — | **Mean Latency** | **36.76 s** | **41.38 s** | **120B is 12.6% slower** |
| | | **Total Cost (5 tasks)**| **$0.000664** | **$0.001605** | **120B is 2.42× more expensive** |
| | | **Schema Validity** | **5 / 5 (100%)** | **5 / 5 (100%)** | Both conformed to schema |

---

## 3. Critical Forensic Inquiries

### (a) Does the data show the 120B model hitting 429 TPM errors as P0.1 claimed?
**FINDING: NOT EVIDENCED IN THIS FILE (NOT DISPROVED).**
- Every single entry for `gpt-oss-120b` records `"error": null` and `"schema_valid": true`.
- Zero 429 rate limit events, zero retry attempts, and zero HTTP headers are recorded in this file.
- While 120B has lower token limits on Groq free tiers in production documentation, **the 429 claim is not evidenced in this file** (though not disproved as an operational reality on live high-volume runs). The claim in P0.1 that 120B failed due to 429 TPM is an external narrative, not a measured artifact of this dataset.

### (b) Does it contain any quality or accuracy comparison, or only speed/tokens?
**FINDING: SPEED AND TOKENS ONLY.**
- The benchmark recorded latency, token counts, estimated costs, and structural output fields (`reasoning_len`, `action_items_count`).
- **No ground-truth labels exist** in the file. There is no classification accuracy metric, no evaluation of whether `watchlist` vs `explore` on PostgreSQL 17 is correct, and no rubric measuring hallucination, nuance, or correctness.
- The 120B model produced longer reasoning strings (mean 371 characters vs 219 characters for 20B) and more action items (average 3.6 vs 2.6), but whether this corresponds to higher sensemaking quality was never evaluated.

### (c) Is `gpt-oss-20b` actually justified by this data versus `llama-3.3-70b-versatile`?
**FINDING: quality is unvalidated (no ground truth, llama-3.3-70b untested); rate-limit headroom is a plausible but unverified reason for choosing 20B.**

- Quality: no ground-truth labels; `llama-3.3-70b-versatile` was never run in this benchmark. The file only records speed, tokens, estimated cost, and structural fields. Verdict calibration on PostgreSQL 17 (`watchlist` vs `explore`) was not ablated.
- Rate-limit headroom (plausible, unverified): a third-party source lists 8,000 tokens per minute for `gpt-oss-120b`, and the Groq docs fetched on Day 1 listed 250K TPM for `gpt-oss-20b`. One V1 verdict uses about 12.6k tokens over 2–3 calls, which could exceed 8K TPM on 120B, while the benchmark's ~660-token prompts could not.
- Official Groq docs re-fetched **2026-11-15** (this pre-task):
  - `https://console.groq.com/docs/models` — Developer Plan table lists **both** `openai/gpt-oss-120b` and `openai/gpt-oss-20b` at **250K TPM / 1K RPM**.
  - `https://console.groq.com/docs/rate-limits` — table lists **both** `openai/gpt-oss-120b` and `openai/gpt-oss-20b` at **8K TPM / 200K TPD / 30 RPM / 1K RPD**.
  - The two official pages contradict each other. They do **not** currently show 120B at 8K TPM and 20B at 250K TPM on the same page. Which table applies to this project's Groq tier is **UNVERIFIED** (org-specific limits are on the account Limits page, not fetched). Economic data in this file still only shows 20B ~2.4× cheaper and ~12.6% faster than 120B on 5 short tasks.
