"""Recompute Run 1 per-verdict token/cost figures from the 24 MEASURED cases.

Excludes AngularJS 1.x (tokens unavailable). List price for openai/gpt-oss-20b:
$0.075 / 1M prompt, $0.30 / 1M completion.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
LEDGER = REPO_ROOT / "backend" / "eval" / "baseline" / "results_20261112_024841.json"

P0_1_CLAIM_USD = 0.00015
BENCH_20B_PER_TASK_AVG_USD = 0.000133  # T3 gpt-oss-20b est_cost_usd in model_benchmark_results.json
PROMPT_USD_PER_TOKEN = 0.075 / 1_000_000
COMPLETION_USD_PER_TOKEN = 0.30 / 1_000_000


def is_measured(tokens: object) -> bool:
    if not isinstance(tokens, dict):
        return False
    p, c, t = tokens.get("prompt_tokens"), tokens.get("completion_tokens"), tokens.get("total_tokens")
    return isinstance(p, int) and isinstance(c, int) and isinstance(t, int)


def main() -> None:
    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    cases = data["run_1"]["cases"]
    measured = []
    excluded = []
    for case in cases:
        name = case.get("name", "?")
        tokens = case.get("tokens")
        if is_measured(tokens):
            measured.append((name, tokens))
        else:
            excluded.append({"name": name, "tokens": tokens})

    n = len(measured)
    sum_prompt = sum(t["prompt_tokens"] for _, t in measured)
    sum_completion = sum(t["completion_tokens"] for _, t in measured)
    sum_total = sum(t["total_tokens"] for _, t in measured)
    prompt_avg = sum_prompt / n
    completion_avg = sum_completion / n
    tokens_per_verdict = sum_total / n
    cost_total = sum_prompt * PROMPT_USD_PER_TOKEN + sum_completion * COMPLETION_USD_PER_TOKEN
    cost_per_verdict = cost_total / n
    ratio_p01 = cost_per_verdict / P0_1_CLAIM_USD
    ratio_bench = cost_per_verdict / BENCH_20B_PER_TASK_AVG_USD

    report = {
        "source": str(LEDGER.as_posix()),
        "n_run1_cases": len(cases),
        "n_measured": n,
        "excluded": excluded,
        "sum_prompt_tokens": sum_prompt,
        "sum_completion_tokens": sum_completion,
        "sum_total_tokens": sum_total,
        "tokens_per_verdict": tokens_per_verdict,
        "tokens_per_verdict_rounded": round(tokens_per_verdict),
        "prompt_avg": prompt_avg,
        "prompt_avg_rounded": round(prompt_avg),
        "completion_avg": completion_avg,
        "completion_avg_rounded": round(completion_avg),
        "list_price_prompt_per_1m_usd": 0.075,
        "list_price_completion_per_1m_usd": 0.30,
        "cost_total_usd": cost_total,
        "cost_per_verdict_usd": cost_per_verdict,
        "cost_per_verdict_usd_6dp": round(cost_per_verdict, 6),
        "p0_1_claim_usd": P0_1_CLAIM_USD,
        "ratio_vs_p0_1_claim": ratio_p01,
        "ratio_vs_p0_1_claim_1dp": round(ratio_p01, 1),
        "benchmark_20b_per_task_avg_usd": BENCH_20B_PER_TASK_AVG_USD,
        "ratio_vs_benchmark_20b_avg": ratio_bench,
        "ratio_vs_benchmark_20b_avg_about": round(ratio_bench),
    }

    out_dir = Path(__file__).resolve().parent
    json_path = out_dir / "per_verdict_cost.out.json"
    txt_path = out_dir / "per_verdict_cost.out.txt"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        "Run 1 per-verdict cost (MEASURED cases only)",
        f"source: {LEDGER}",
        f"n_run1_cases: {len(cases)}",
        f"n_measured: {n}",
        f"excluded: {', '.join(e['name'] for e in excluded)} (tokens unavailable)",
        f"sum_prompt_tokens: {sum_prompt}",
        f"sum_completion_tokens: {sum_completion}",
        f"sum_total_tokens: {sum_total}",
        f"tokens_per_verdict: {tokens_per_verdict:.6f}  -> {round(tokens_per_verdict):,}",
        f"prompt_avg: {prompt_avg:.6f}  -> {round(prompt_avg):,}",
        f"completion_avg: {completion_avg:.6f}  -> {round(completion_avg):,}",
        f"list_price: $0.075 / $0.30 per 1M (prompt/completion)",
        f"cost_total_usd: {cost_total:.10f}",
        f"cost_per_verdict_usd: {cost_per_verdict:.10f}  -> ${round(cost_per_verdict, 6):.6f}",
        f"ratio_vs_p0_1_claim ($0.00015): {ratio_p01:.6f}  -> {round(ratio_p01, 1)}x the P0.1 claim",
        f"ratio_vs_benchmark_20b_avg ($0.000133): {ratio_bench:.6f}  -> about {round(ratio_bench)}x the benchmark's own 20B average",
    ]
    text = "\n".join(lines) + "\n"
    txt_path.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
