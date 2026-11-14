# Day 3 Pre-Tasks HANDOFF

**Branch:** `v2-dev`  
**Last commit (pending B/C/E):** working tree has staged cost recompute; previous HEAD `743b68a`

## Done

- A: VERIFIED already on `743b68a`; `npx tsc --noEmit` exit 0.
- B/C/E: script + docs staged (24 MEASURED: 12,573 tokens; $0.001994; 13.3× P0.1; about 15× $0.000133; 13.87 s labeled single sample).

## Remaining

- D MODEL_BENCHMARK_REVIEW; F task_handlers (diff empty vs v1-reference); G untrack logs/.vscode + secrets scan; H ROUTE_INVENTORY; finish pytest + tsc; clean status.

## Exact next command

`git commit` for B/C/E, then continue D.

## Open questions

- Official Groq models vs rate-limits pages disagree on TPM (250K vs 8K) for both 20B and 120B; which table applies to this org is UNVERIFIED.
