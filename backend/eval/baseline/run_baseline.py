import os
import sys
import time
import json
import ast
import random
from datetime import datetime
from typing import Dict, Any, List, Optional

# Set up paths
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
repo_root = os.path.abspath(os.path.join(backend_dir, ".."))

if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

class UsageCallbackHandler(BaseCallbackHandler):
    """Callback handler to capture exact Groq token counts from response metadata."""
    def __init__(self):
        super().__init__()
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.has_token_data = False
        self.llm_calls = 0

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        self.llm_calls += 1
        found = False
        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            self.prompt_tokens += usage.get("prompt_tokens", 0)
            self.completion_tokens += usage.get("completion_tokens", 0)
            self.total_tokens += usage.get("total_tokens", 0)
            found = True
        if response.generations:
            for gen_list in response.generations:
                for gen in gen_list:
                    msg = getattr(gen, "message", None)
                    if msg and hasattr(msg, "response_metadata"):
                        usage = msg.response_metadata.get("token_usage")
                        if usage:
                            self.prompt_tokens += usage.get("prompt_tokens", 0)
                            self.completion_tokens += usage.get("completion_tokens", 0)
                            self.total_tokens += usage.get("total_tokens", 0)
                            found = True
        if found:
            self.has_token_data = True

def extract_canonical_cases(test_cases_path: str) -> List[Dict[str, Any]]:
    """Parse test_cases.py AST safely without executing top-level test runner."""
    with open(test_cases_path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read())
    
    cases = []
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            if getattr(node.value.func, "attr", None) == "extend":
                if node.value.args and isinstance(node.value.args[0], ast.List):
                    for elt in node.value.args[0].elts:
                        try:
                            case_dict = ast.literal_eval(elt)
                            cases.append(case_dict)
                        except Exception:
                            pass
    return cases

def run_single_case(
    app: Any,
    case: Dict[str, Any],
    pacing_delay_sec: float = 3.0,
    max_retries: int = 4
) -> Dict[str, Any]:
    """Execute a single test case through the LangGraph pipeline with 429 retry handling."""
    topic = case["topic"]
    user_profile = case["user"]
    expected = case["expected"]
    name = case["name"]
    category = case["category"]

    rate_limits_encountered = 0
    t_start = time.perf_counter()

    for attempt in range(max_retries):
        usage_cb = UsageCallbackHandler()
        try:
            # Invoke graph with usage callback
            config = {"callbacks": [usage_cb]}
            result = app.invoke({"topic": topic, "user_profile": user_profile}, config=config)
            wall_time = time.perf_counter() - t_start

            actual_verdict = result["verdict"].verdict
            passed = actual_verdict.strip().lower() == expected.strip().lower()

            tokens = {
                "prompt_tokens": usage_cb.prompt_tokens if usage_cb.has_token_data else "unavailable",
                "completion_tokens": usage_cb.completion_tokens if usage_cb.has_token_data else "unavailable",
                "total_tokens": usage_cb.total_tokens if usage_cb.has_token_data else "unavailable",
                "llm_calls": usage_cb.llm_calls
            }

            # Pacing delay between successful requests
            time.sleep(pacing_delay_sec)

            return {
                "name": name,
                "category": category,
                "topic": topic,
                "expected": expected,
                "actual": actual_verdict,
                "passed": passed,
                "wall_time_sec": round(wall_time, 3),
                "tokens": tokens,
                "rate_limits_encountered": rate_limits_encountered,
                "attempts": attempt + 1,
                "error": None,
                "verdict_details": {
                    "signal_status": getattr(result.get("signal"), "status", None),
                    "market_signal": getattr(result.get("reality_check"), "market_signal", None),
                    "hype_score": getattr(result.get("reality_check"), "hype_score", None),
                    "feasibility": getattr(result.get("reality_check"), "feasibility", None),
                    "reasoning": getattr(result.get("verdict"), "reasoning", None),
                }
            }
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "rate limit" in err_str.lower():
                rate_limits_encountered += 1
                backoff = 15.0 * (attempt + 1)
                print(f"\n[429 RATE LIMIT] {name} (Attempt {attempt+1}/{max_retries}): sleeping {backoff}s...", flush=True)
                time.sleep(backoff)
            else:
                wall_time = time.perf_counter() - t_start
                print(f"\n[ERROR] {name}: {err_str}", flush=True)
                return {
                    "name": name,
                    "category": category,
                    "topic": topic,
                    "expected": expected,
                    "actual": None,
                    "passed": False,
                    "wall_time_sec": round(wall_time, 3),
                    "tokens": {"total_tokens": "unavailable"},
                    "rate_limits_encountered": rate_limits_encountered,
                    "attempts": attempt + 1,
                    "error": err_str,
                }

    wall_time = time.perf_counter() - t_start
    return {
        "name": name,
        "category": category,
        "topic": topic,
        "expected": expected,
        "actual": None,
        "passed": False,
        "wall_time_sec": round(wall_time, 3),
        "tokens": {"total_tokens": "unavailable"},
        "rate_limits_encountered": rate_limits_encountered,
        "attempts": max_retries,
        "error": f"Exceeded max retries ({max_retries}) due to rate limits",
    }

def run_pass(app: Any, cases: List[Dict[str, Any]], pass_number: int, seed: int = 42) -> Dict[str, Any]:
    print(f"\n=======================================================", flush=True)
    print(f"🚀 STARTING PASS {pass_number} (25 Canonical Cases, Seed={seed})", flush=True)
    print(f"=======================================================\n", flush=True)

    random.seed(seed)
    t_pass_start = time.perf_counter()
    case_results = []

    for idx, case in enumerate(cases, 1):
        print(f"[{pass_number}.{idx:02d}/25] {case['name']} ({case['category']})... ", end="", flush=True)
        res = run_single_case(app, case)
        status_icon = "✅" if res["passed"] else ("⚠️" if res["actual"] else "❌")
        actual_str = res["actual"] if res["actual"] else "ERROR"
        print(f"{status_icon} (expected={res['expected']}, actual={actual_str}, time={res['wall_time_sec']}s)", flush=True)
        case_results.append(res)

    total_time = time.perf_counter() - t_pass_start
    passed_count = sum(1 for r in case_results if r["passed"])
    error_count = sum(1 for r in case_results if r["error"] is not None)
    total_429s = sum(r["rate_limits_encountered"] for r in case_results)
    
    valid_times = [r["wall_time_sec"] for r in case_results if r["actual"] is not None]
    valid_tokens = [r["tokens"]["total_tokens"] for r in case_results if isinstance(r["tokens"]["total_tokens"], int)]

    return {
        "pass_number": pass_number,
        "seed": seed,
        "total_cases": len(cases),
        "passed": passed_count,
        "failed": len(cases) - passed_count,
        "errors": error_count,
        "accuracy_pct": round((passed_count / len(cases)) * 100, 2),
        "total_wall_time_sec": round(total_time, 2),
        "mean_latency_sec": round(sum(valid_times) / len(valid_times), 2) if valid_times else 0,
        "total_tokens_consumed": sum(valid_tokens) if valid_tokens else "unavailable",
        "total_429_rate_limits": total_429s,
        "cases": case_results
    }

def main():
    test_cases_file = os.path.join(backend_dir, "test_cases.py")
    cases = extract_canonical_cases(test_cases_file)
    print(f"Loaded {len(cases)} canonical test cases from test_cases.py", flush=True)

    # Import compiled LangGraph app
    from graph.graph_utils import app as langgraph_app

    # Execute Run 1 and Run 2
    pass1 = run_pass(langgraph_app, cases, pass_number=1, seed=42)
    pass2 = run_pass(langgraph_app, cases, pass_number=2, seed=42)

    # Stability Analysis: compare Run 1 vs Run 2
    agreements = 0
    comparisons = []
    for c1, c2 in zip(pass1["cases"], pass2["cases"]):
        same_verdict = (c1["actual"] == c2["actual"]) and (c1["actual"] is not None)
        if same_verdict:
            agreements += 1
        comparisons.append({
            "name": c1["name"],
            "category": c1["category"],
            "expected": c1["expected"],
            "run1_actual": c1["actual"],
            "run2_actual": c2["actual"],
            "run1_passed": c1["passed"],
            "run2_passed": c2["passed"],
            "consistent": same_verdict
        })

    stability_pct = round((agreements / len(cases)) * 100, 2)

    full_results = {
        "metadata": {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            "search_mode": "SIMULATED SEARCH (random.seed=42)",
            "total_canonical_cases": len(cases)
        },
        "stability_summary": {
            "total_cases": len(cases),
            "verdict_agreements": agreements,
            "stability_pct": stability_pct
        },
        "run_1": pass1,
        "run_2": pass2,
        "comparisons": comparisons
    }

    # Save outputs
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(backend_dir, "eval", "baseline")
    os.makedirs(out_dir, exist_ok=True)

    json_path = os.path.join(out_dir, f"results_{ts}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(full_results, f, indent=2)
    print(f"\n[OK] Wrote baseline JSON results to: {json_path}", flush=True)

    # Generate Markdown Summary
    md_path = os.path.join(out_dir, f"results_{ts}.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# LangGraph Baseline Benchmark Results ({ts})\n\n")
        f.write(f"- **Model**: `{full_results['metadata']['model']}`\n")
        f.write(f"- **Search Mode**: `{full_results['metadata']['search_mode']}`\n")
        f.write(f"- **Verdict Stability (Run 1 vs Run 2)**: **{stability_pct}%** ({agreements}/{len(cases)} identical verdicts)\n\n")
        
        f.write("## Overall Pass Comparison\n\n")
        f.write("| Metric | Run 1 | Run 2 |\n")
        f.write("| :--- | :--- | :--- |\n")
        f.write(f"| **Passed Cases** | {pass1['passed']}/{pass1['total_cases']} ({pass1['accuracy_pct']}%) | {pass2['passed']}/{pass2['total_cases']} ({pass2['accuracy_pct']}%) |\n")
        f.write(f"| **Errors** | {pass1['errors']} | {pass2['errors']} |\n")
        f.write(f"| **Total Wall Time** | {pass1['total_wall_time_sec']}s | {pass2['total_wall_time_sec']}s |\n")
        f.write(f"| **Mean Case Latency** | {pass1['mean_latency_sec']}s | {pass2['mean_latency_sec']}s |\n")
        f.write(f"| **Total Tokens** | {pass1['total_tokens_consumed']} | {pass2['total_tokens_consumed']} |\n")
        f.write(f"| **HTTP 429 Rate Limits** | {pass1['total_429_rate_limits']} | {pass2['total_429_rate_limits']} |\n\n")

        f.write("## Per-Case Breakdown\n\n")
        f.write("| Topic Name | Category | Expected | Run 1 Actual | Run 2 Actual | Stable? |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- | :--- |\n")
        for comp in comparisons:
            s_icon = "✅" if comp["consistent"] else "❌"
            f.write(f"| {comp['name']} | {comp['category']} | `{comp['expected']}` | `{comp['run1_actual']}` | `{comp['run2_actual']}` | {s_icon} |\n")

    print(f"[OK] Wrote baseline Markdown summary to: {md_path}\n", flush=True)

if __name__ == "__main__":
    main()
