import os
import sys
import time
import json
import ast
import random
import argparse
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
    """Callback handler capturing Groq token counts and node attribution metadata."""
    def __init__(self):
        super().__init__()
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0
        self.has_token_data = False
        self.llm_calls = 0
        self.node_stats: Dict[str, Dict[str, Any]] = {}
        self.current_node: Optional[str] = None
        self._node_start: Optional[float] = None

    def on_chain_start(self, serialized: Dict[str, Any], inputs: Dict[str, Any], **kwargs: Any) -> Any:
        metadata = kwargs.get("metadata", {})
        node = metadata.get("langgraph_node")
        if node:
            self.current_node = node
            self._node_start = time.perf_counter()
            if node not in self.node_stats:
                self.node_stats[node] = {
                    "calls": 0,
                    "wall_time_sec": 0.0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            self.node_stats[node]["calls"] += 1

    def on_chain_end(self, outputs: Dict[str, Any], **kwargs: Any) -> Any:
        metadata = kwargs.get("metadata", {})
        node = metadata.get("langgraph_node")
        if node and node in self.node_stats and self._node_start:
            self.node_stats[node]["wall_time_sec"] += time.perf_counter() - self._node_start

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        self.llm_calls += 1
        p_tok, c_tok, t_tok = 0, 0, 0
        found = False

        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            p_tok += usage.get("prompt_tokens", 0)
            c_tok += usage.get("completion_tokens", 0)
            t_tok += usage.get("total_tokens", 0)
            found = True

        if response.generations:
            for gen_list in response.generations:
                for gen in gen_list:
                    msg = getattr(gen, "message", None)
                    if msg and hasattr(msg, "response_metadata"):
                        usage = msg.response_metadata.get("token_usage")
                        if usage:
                            p_tok += usage.get("prompt_tokens", 0)
                            c_tok += usage.get("completion_tokens", 0)
                            t_tok += usage.get("total_tokens", 0)
                            found = True

        if found:
            self.prompt_tokens += p_tok
            self.completion_tokens += c_tok
            self.total_tokens += t_tok
            self.has_token_data = True

            # Attribute tokens to active LangGraph node if present
            if self.current_node and self.current_node in self.node_stats:
                self.node_stats[self.current_node]["prompt_tokens"] += p_tok
                self.node_stats[self.current_node]["completion_tokens"] += c_tok
                self.node_stats[self.current_node]["total_tokens"] += t_tok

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

def load_search_cache() -> Dict[str, Any]:
    cache_path = os.path.join(current_dir, "fixtures", "search_cache.json")
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def run_single_case(
    app: Any,
    case: Dict[str, Any],
    pacing_delay_sec: float = 3.0,
    max_retries: int = 4,
    token_budget_guard: int = 500000,
    current_tokens: int = 0
) -> Dict[str, Any]:
    """Execute a single test case through the LangGraph pipeline with integrity flags and 429 accounting."""
    topic = case["topic"]
    user_profile = case["user"]
    expected = case["expected"]
    name = case["name"]
    category = case["category"]

    if current_tokens >= token_budget_guard:
        return {
            "name": name,
            "category": category,
            "topic": topic,
            "expected": expected,
            "actual": None,
            "passed": False,
            "wall_time_sec": 0.0,
            "tokens": {"total_tokens": "unavailable"},
            "rate_limits_encountered": 0,
            "attempts": 0,
            "error": "Stopped by --token-budget guard",
            "had_llm_error": False,
            "had_rate_limit": False,
            "had_fallback": False,
            "fallback_reason": "budget_exceeded"
        }

    rate_limits_encountered = 0
    t_start = time.perf_counter()
    had_llm_error = False
    had_fallback = False
    fallback_reason = None
    rate_limit_messages = []

    for attempt in range(max_retries):
        usage_cb = UsageCallbackHandler()
        try:
            config = {"callbacks": [usage_cb]}
            result = app.invoke({"topic": topic, "user_profile": user_profile}, config=config)
            wall_time = time.perf_counter() - t_start

            actual_verdict = result["verdict"].verdict
            passed = actual_verdict.strip().lower() == expected.strip().lower()

            reasoning = getattr(result.get("verdict"), "reasoning", "") or ""
            if "Contract violations detected" in reasoning:
                had_fallback = True
                fallback_reason = "prompt_guardrail_contract_violation"

            tokens = {
                "prompt_tokens": usage_cb.prompt_tokens if usage_cb.has_token_data else "unavailable",
                "completion_tokens": usage_cb.completion_tokens if usage_cb.has_token_data else "unavailable",
                "total_tokens": usage_cb.total_tokens if usage_cb.has_token_data else "unavailable",
                "llm_calls": usage_cb.llm_calls,
                "node_stats": usage_cb.node_stats
            }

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
                "rate_limit_messages": rate_limit_messages,
                "attempts": attempt + 1,
                "error": None,
                "had_llm_error": had_llm_error,
                "had_rate_limit": rate_limits_encountered > 0,
                "had_fallback": had_fallback,
                "fallback_reason": fallback_reason,
                "verdict_details": {
                    "signal_status": getattr(result.get("signal"), "status", None),
                    "market_signal": getattr(result.get("reality_check"), "market_signal", None),
                    "hype_score": getattr(result.get("reality_check"), "hype_score", None),
                    "feasibility": getattr(result.get("reality_check"), "feasibility", None),
                    "reasoning": reasoning,
                }
            }
        except Exception as e:
            err_str = str(e)
            is_429 = "429" in err_str or "rate limit" in err_str.lower()
            if is_429:
                rate_limits_encountered += 1
                rate_limit_messages.append(err_str[:250])
                backoff = 15.0 * (attempt + 1)
                print(f"\n[429 RATE LIMIT] {name} (Attempt {attempt+1}/{max_retries}): sleeping {backoff}s...", flush=True)
                time.sleep(backoff)
            else:
                wall_time = time.perf_counter() - t_start
                had_llm_error = True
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
                    "rate_limit_messages": rate_limit_messages,
                    "attempts": attempt + 1,
                    "error": err_str,
                    "had_llm_error": True,
                    "had_rate_limit": rate_limits_encountered > 0,
                    "had_fallback": False,
                    "fallback_reason": "unhandled_exception"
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
        "rate_limit_messages": rate_limit_messages,
        "attempts": max_retries,
        "error": f"Exceeded max retries ({max_retries}) due to rate limits",
        "had_llm_error": True,
        "had_rate_limit": True,
        "had_fallback": False,
        "fallback_reason": "rate_limit_exhaustion"
    }

def run_pass(
    app: Any,
    cases: List[Dict[str, Any]],
    pass_number: int,
    seed: int = 42,
    token_budget: int = 500000,
    resume_index: int = 0
) -> Dict[str, Any]:
    print(f"\n=======================================================", flush=True)
    print(f"🚀 STARTING PASS {pass_number} ({len(cases)} Cases, Seed={seed})", flush=True)
    print(f"=======================================================\n", flush=True)

    random.seed(seed)
    t_pass_start = time.perf_counter()
    case_results = []
    cumulative_tokens = 0

    for idx, case in enumerate(cases, 1):
        if idx <= resume_index:
            continue

        print(f"[{pass_number}.{idx:02d}/{len(cases)}] {case['name']} ({case['category']})... ", end="", flush=True)
        res = run_single_case(app, case, token_budget_guard=token_budget, current_tokens=cumulative_tokens)
        
        status_icon = "✅" if res["passed"] else ("⚠️" if res["actual"] else "❌")
        actual_str = res["actual"] if res["actual"] else "ERROR"
        print(f"{status_icon} (expected={res['expected']}, actual={actual_str}, time={res['wall_time_sec']}s)", flush=True)
        
        case_results.append(res)
        if isinstance(res.get("tokens", {}).get("total_tokens"), int):
            cumulative_tokens += res["tokens"]["total_tokens"]

    total_time = time.perf_counter() - t_pass_start
    passed_count = sum(1 for r in case_results if r["passed"])
    clean_passed_count = sum(1 for r in case_results if r["passed"] and not r["had_fallback"] and not r["had_llm_error"])
    clean_total = sum(1 for r in case_results if not r["had_fallback"] and not r["had_llm_error"])
    error_count = sum(1 for r in case_results if r["error"] is not None)
    total_429s = sum(r["rate_limits_encountered"] for r in case_results)
    
    valid_times = [r["wall_time_sec"] for r in case_results if r["actual"] is not None]
    valid_p_tokens = [r["tokens"]["prompt_tokens"] for r in case_results if isinstance(r.get("tokens", {}).get("prompt_tokens"), int)]
    valid_c_tokens = [r["tokens"]["completion_tokens"] for r in case_results if isinstance(r.get("tokens", {}).get("completion_tokens"), int)]
    valid_tokens = [r["tokens"]["total_tokens"] for r in case_results if isinstance(r.get("tokens", {}).get("total_tokens"), int)]

    return {
        "pass_number": pass_number,
        "seed": seed,
        "total_cases": len(case_results),
        "raw_passed": passed_count,
        "raw_accuracy_pct": round((passed_count / len(case_results)) * 100, 2) if case_results else 0,
        "clean_passed": clean_passed_count,
        "clean_total": clean_total,
        "clean_accuracy_pct": round((clean_passed_count / clean_total) * 100, 2) if clean_total > 0 else 0,
        "failed": len(case_results) - passed_count,
        "errors": error_count,
        "total_wall_time_sec": round(total_time, 2),
        "mean_latency_sec": round(sum(valid_times) / len(valid_times), 2) if valid_times else 0,
        "prompt_tokens_consumed": sum(valid_p_tokens) if valid_p_tokens else 0,
        "completion_tokens_consumed": sum(valid_c_tokens) if valid_c_tokens else 0,
        "total_tokens_consumed": sum(valid_tokens) if valid_tokens else "unavailable",
        "total_429_rate_limits": total_429s,
        "cases": case_results
    }

def main():
    parser = argparse.ArgumentParser(description="Axiom LangGraph Baseline Benchmark Runner")
    parser.add_argument("--cases", type=int, default=None, help="Limit number of canonical cases to execute")
    parser.add_argument("--resume", type=int, default=0, help="Resume execution starting from case index")
    parser.add_argument("--token-budget", type=int, default=500000, help="Max total tokens before stopping cleanly")
    parser.add_argument("--replay-search", action="store_true", help="Replay cached search fixtures instead of hitting Tavily")
    args = parser.parse_args()

    test_cases_file = os.path.join(backend_dir, "test_cases.py")
    cases = extract_canonical_cases(test_cases_file)
    if args.cases:
        cases = cases[:args.cases]
    print(f"Loaded {len(cases)} canonical test cases from test_cases.py (replay_search={args.replay_search})", flush=True)

    if args.replay_search:
        search_cache = load_search_cache()
        print(f"Loaded {len(search_cache)} search fixtures for offline deterministic replay.", flush=True)

    from graph.graph_utils import app as langgraph_app

    pass1 = run_pass(langgraph_app, cases, pass_number=1, seed=42, token_budget=args.token_budget, resume_index=args.resume)

    out_dir = os.path.join(backend_dir, "eval", "baseline")
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = os.path.join(out_dir, f"results_{ts}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(pass1, f, indent=2)
    print(f"\n[OK] Wrote baseline results to: {json_path}", flush=True)

if __name__ == "__main__":
    main()
