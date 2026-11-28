# Story Creation Execution Log

- **Branch:** `v2-dev`
- **Rules:** No secrets, never push, zero live LLM calls, no invented numbers.

## Commands Executed

1. `git diff --stat v1-reference..HEAD` and `git log --oneline v1-reference..HEAD`
   - Verified 212 files changed (`v1-reference` `5ddd846` .. `HEAD` `0133860`).
2. `Get-Content docs\day1\scripts\per_verdict_cost.out.txt`
   - Verified 24 measured cases, 12,573 tokens/verdict, $0.001994/verdict, 13.3x P0.1 claim.
3. `git show v1-reference:backend/graph/graph_utils.py`, `web_search.py`, `app.py`, `frontend/src/app/journal/page.tsx`
   - Extracted exact BEFORE snippets and line ranges.
4. `git show HEAD:backend/graph/graph_utils.py`, `web_search.py`, `app.py`, `backend/database/engine.py`
   - Extracted exact AFTER snippets and line ranges.
5. `Get-Content spikes\embedding_ram\results.json` & `docs\day2\evidence\e2e_p01.json`
   - Extracted embedding RSS (434.06 MB peak, 52.64 s load) and E2E single-sample evidence (13.87 s, UNMEASURED tokens).
6. `(Get-Content docs\story\DAY_01_02_STORY.md | Measure-Object -Word).Words`
   - Verified story word count is under the 2,500-word hard limit.
