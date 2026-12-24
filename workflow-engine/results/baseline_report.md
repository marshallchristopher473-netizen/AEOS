# Single agent vs. supervisor + researcher + composer

Model: `qwen2.5-1.5b-instruct`. Synthetic lesson briefs: 3, one run each per arm. Internal test only. This is too small to support a claim about teacher workload.

## Baseline and comparison

| Measure | single | multi |
|---|---:|---:|
| Tokens per task | 1,329 | 3,566 |
| Latency per task | 95.5 s | 170.7 s |
| Compute per draft | 95.5 s | 170.6 s |
| Human edit rate | not measured yet | not measured yet |
| Complete drafts | 3 of 3 | 3 of 3 |
| Passed every check | 0 of 3 | 3 of 3 |
| Passed every check without a retry | 0 of 3 | 1 of 3 |

The single agent gets one try, as the baseline requires. The multi-agent arm may retry, so its higher pass count comes from retries as well as from splitting the work. Passing the checks does not mean a draft is good; only the human edit rate speaks to that.

**Phase 2 decision:** PENDING HUMAN REVIEW: 0 of 6 drafts reviewed.

## Six metrics

| Metric | single | multi | Definition |
|---|---:|---:|---|
| Cache Hit Rate | 48.9% | 64.9% | cached prompt tokens / all prompt tokens |
| Output Density | 35.5% | 13.4% | tokens the model wrote that ended up in the artifact / all tokens processed |
| Agent Cost Multiplier | 1.00x | 1.79x | compute-seconds per artifact / single-agent compute-seconds per artifact |
| Cost Per Artifact | 95.5 s | 170.6 s | model compute-seconds per run that produced a draft (USD if a server price is set) |
| Tool Execution Ratio | 100.0% | 100.0% | tool calls that succeeded / tool calls the model asked for |
| Turns Per Hour | 37.7 | 63.3 | model calls / hour of run time, excluding time waiting at a gate |

## What each run did

| Run | Route | Stopped at |
|---|---|---|
| single, lesson_cool_roofs | single 1: fallback | `lesson_plan.teacher_approval`: retry limit reached; only optional checks failed |
| single, lesson_night_market | single 1: fallback | `lesson_plan.teacher_approval`: retry limit reached; only optional checks failed |
| single, lesson_river_gauge | single 1: fallback | `lesson_plan.teacher_approval`: retry limit reached; only optional checks failed |
| multi, lesson_cool_roofs | research 1: advance, compose 1: retry, compose 2: retry, compose 3: advance | `lesson_plan.teacher_approval`: all checks passed |
| multi, lesson_night_market | research 1: advance, compose 1: advance | `lesson_plan.teacher_approval`: all checks passed |
| multi, lesson_river_gauge | research 1: advance, compose 1: retry, compose 2: advance | `lesson_plan.teacher_approval`: all checks passed |
