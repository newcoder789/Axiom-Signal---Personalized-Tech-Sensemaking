#!/usr/bin/env python3
"""
E2E P0.1 Claim Verification Script (Quota-Safe)
Sends exactly ONE POST request through the Next.js verdict route:
Topic: "Should I adopt DuckDB for in-memory analytics in our Python backend?"
Never loops. Never retries on 429.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error

P01_TOPIC = "Should I adopt DuckDB for in-memory analytics in our Python backend?"
P01_CONTENT = "We process medium-sized datasets (10-50GB) and need fast local aggregations without managing external database clusters."

P01_CLAIM = {
    "status": 200,
    "isDemo": False,
    "verdict": "explore",
    "confidence": 0.7,
    "reasoningGraph": None,
    "confidenceHistory": None,
    "memory_matches": None
}

# Official rates for openai/gpt-oss-20b recorded in DAY1_REPORT.md
PROMPT_RATE_PER_1M = 0.075
COMPLETION_RATE_PER_1M = 0.30

def parse_retry_after(err_str: str):
    """Parse retry-after duration from error message string."""
    min_match = re.search(r"(\d+(?:\.\d+)?)m", err_str)
    sec_match = re.search(r"(\d+(?:\.\d+)?)s", err_str)
    
    total_sec = 0.0
    found = False
    if min_match:
        total_sec += float(min_match.group(1)) * 60.0
        found = True
    if sec_match:
        total_sec += float(sec_match.group(1))
        found = True
    return round(total_sec, 2) if found else None

def main():
    parser = argparse.ArgumentParser(description="One-shot P0.1 E2E claim runner")
    parser.add_argument("--base-url", default="http://localhost:3000", help="Next.js frontend base URL")
    args = parser.parse_args()

    url = f"{args.base_url.rstrip('/')}/api/verdict"
    payload = {
        "topic": P01_TOPIC,
        "additional_notes": P01_CONTENT,
        "user_profile": "Backend developer, 3 years experience, focused on high-performance data microservices",
        "experience_level": "intermediate",
        "risk_tolerance": "medium",
        "current_status": "evaluating alternatives"
    }

    req_data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=req_data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Axiom-E2E-Verifier/1.0"
        }
    )

    print(f"\n{'='*70}")
    print(f"[E2E RUNNER] Sending exactly ONE non-demo request to: {url}")
    print(f"  Topic: {P01_TOPIC}")
    print(f"{'='*70}\n")

    os.makedirs("docs/day2/evidence", exist_ok=True)
    t0 = time.perf_counter()

    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            latency_sec = round(time.perf_counter() - t0, 2)
            status_code = resp.status
            body = resp.read().decode("utf-8")
            data = json.loads(body)

            # Extract ratelimit headers if present
            headers = dict(resp.headers)
            ratelimit_headers = {k: v for k, v in headers.items() if "ratelimit" in k.lower()}

            # Extract token details if available
            est_tokens = data.get("tokens") or "UNMEASURED"
            model_used = data.get("model", "openai/gpt-oss-20b")

            # Field-by-field comparison
            comparison = {
                "status": "MATCH" if status_code == P01_CLAIM["status"] else "MISMATCH",
                "isDemo": "MATCH" if data.get("isDemo") is False else "MISMATCH",
                "verdict": "MATCH" if data.get("verdict") == P01_CLAIM["verdict"] else "MISMATCH",
                "confidence": "MATCH" if abs(float(data.get("confidence", 0)) - P01_CLAIM["confidence"]) <= 0.15 else "MISMATCH",
                "reasoningGraph_null": "MATCH" if data.get("reasoningGraph") is None else "MISMATCH",
                "confidenceHistory_null": "MATCH" if data.get("confidenceHistory") is None else "MISMATCH",
                "memory_matches_null": "MATCH" if data.get("memory_matches") is None else "MISMATCH"
            }

            result_evidence = {
                "status_code": status_code,
                "latency_sec": latency_sec,
                "isDemo": data.get("isDemo"),
                "verdict": data.get("verdict"),
                "confidence": data.get("confidence"),
                "reasoning": data.get("reasoning", "")[:300] + ("..." if len(data.get("reasoning", "")) > 300 else ""),
                "actionItems": data.get("actionItems"),
                "visualization_fields": {
                    "reasoningGraph": data.get("reasoningGraph"),
                    "confidenceHistory": data.get("confidenceHistory"),
                    "memory_matches": data.get("memory_matches")
                },
                "ratelimit_headers": ratelimit_headers,
                "model": model_used,
                "token_usage": est_tokens,
                "cost_usd_est": "UNMEASURED (tokens not exposed in response body)" if est_tokens == "UNMEASURED" else None,
                "claim_comparison": comparison
            }

            out_path = "docs/day2/evidence/e2e_p01.json"
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result_evidence, f, indent=2)

            print(f"✅ SUCCESS: E2E request completed in {latency_sec}s with status {status_code}")
            print(f"  Verdict: {data.get('verdict')} (confidence: {data.get('confidence')})")
            print(f"  Saved evidence to: {out_path}")
            sys.exit(0)

    except urllib.error.HTTPError as e:
        latency_sec = round(time.perf_counter() - t0, 2)
        err_body = e.read().decode("utf-8", errors="replace")
        
        parsed_err = None
        try:
            parsed_err = json.loads(err_body)
        except Exception:
            pass

        err_detail = parsed_err.get("detail", err_body) if parsed_err else err_body
        retry_seconds = None
        if parsed_err and "retry_after_seconds" in parsed_err and parsed_err["retry_after_seconds"] is not None:
            retry_seconds = parsed_err["retry_after_seconds"]
        else:
            retry_seconds = parse_retry_after(str(err_detail))

        ratelimit_headers = {k: v for k, v in dict(e.headers).items() if "ratelimit" in k.lower()}

        attempt_data = {
            "status_code": e.code,
            "latency_sec": latency_sec,
            "error_summary": parsed_err.get("error", "HTTPError") if parsed_err else "HTTPError",
            "error_detail": err_detail,
            "parsed_retry_after_seconds": retry_seconds,
            "ratelimit_headers": ratelimit_headers,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }

        out_path = "docs/day2/evidence/e2e_p01_attempt.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(attempt_data, f, indent=2)

        print(f"\n🚨 HTTP {e.code} ENCOUNTERED ({attempt_data['error_summary']}):")
        print(f"  Detail: {err_detail[:250]}")
        print(f"  Parsed retry-after: {retry_seconds} seconds")
        print(f"  Wrote attempt evidence to: {out_path}")
        sys.exit(1)

    except Exception as e:
        latency_sec = round(time.perf_counter() - t0, 2)
        attempt_data = {
            "status_code": "CONNECTION_FAILED",
            "latency_sec": latency_sec,
            "error_detail": str(e),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }
        out_path = "docs/day2/evidence/e2e_p01_attempt.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(attempt_data, f, indent=2)
        print(f"❌ Connection/Client error: {e}")
        sys.exit(2)

if __name__ == "__main__":
    main()
