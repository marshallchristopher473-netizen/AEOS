# Workflow engine (experiment)

Runs a document task as a fixed sequence of stages, checks each stage against written rules,
and stops at a human gate before anything counts as finished.

**Status: internal prototype. Synthetic data only.** The engine refuses any case not marked
`data_classification: synthetic`. It is not connected to the AEOS app. Nothing here shows that
it saves anyone time.

## How it works

```
             ┌──────────── supervisor ◀───────────┐
             │ (rules only, no model call)        │
   ┌─────────┼───────────┬──────────┐             │
   ▼         ▼           ▼          ▼             │
researcher composer    critic   human gate ───────┘
   └─────────┴───────────┴──▶ always back to supervisor
```

After each stage the supervisor reads that stage's `completion_predicate` from the YAML in
`ontology/` and picks one outcome:

| Outcome | When |
|---|---|
| advance | Every check passed |
| retry | A check failed, tries remain, and the output changed since last time |
| fallback | Tries are used up, but only optional checks failed. The reviewer is told which |
| escalate | A required check still fails. A person must correct the stage or reject the run |

The stage graph has no cycles. Retries are separate loop settings, each with a maximum count, a
confidence threshold and a repeated-output detector. "Confidence" is the weighted share of checks
that passed, not the model's opinion of itself.

A gate that nobody answers expires. No timeout ever approves work: it holds the draft, passes it
once to a named owner, or blocks the run. **Something must call `sweep_expired` on a schedule.**
No scheduler is included; until one runs, an expired gate stays unreleased.

## Run it

Needs Docker, Python 3.11+ and a downloaded copy of the model. Results so far use
`Qwen/Qwen2.5-1.5B-Instruct` at revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (Apache-2.0, 3 GB).

```bash
cd workflow-engine
python3 -m venv .venv && .venv/bin/pip install "httpx<1" "jsonschema<5" langgraph==1.3.6 \
  langgraph-checkpoint-postgres==3.3.0 "psycopg[binary]" "pydantic<3" "PyYAML<7" "pytest<10"
cp .env.example .env          # then set MODEL_DIR
set -a; . ./.env; set +a
docker compose up -d
```

| Command | What it does |
|---|---|
| `.venv/bin/python -m pytest` | All tests. Those needing SGLang or Postgres skip if the variable is unset |
| `REQUIRE_SERVICES=1 .venv/bin/python -m pytest` | Same, but a missing service is a failure |
| `.venv/bin/python -m pytest -s tests/test_prefix_cache.py` | Phase 0: prints cache timings |
| `.venv/bin/python -m src.eval.baseline_report run --arm single` | Phase 1 runs (`--arm multi` for Phase 2) |
| `.venv/bin/python -m src.eval.baseline_report packet` | Unlabelled drafts for a person to edit |
| `.venv/bin/python -m src.eval.baseline_report report` | Comparison and six-metric tables |

## Reviewing the drafts

Results are in `results/baseline_report.md`. The Phase 2 decision waits for a person:

1. Read `results/review/brief-1.md`, then edit `draft-01.md` and `draft-02.md` until you would use them.
2. Change the first line of each to `Reviewed: yes`. Do the same for briefs 2 and 3.
3. Run the `report` command. Don't open `results/review/originals/` first: it says which arm wrote which draft.

## Choices worth checking

- **The supervisor makes no model call.** The rules already determine the next step, so a model
  there would add cost and a way to skip a gate. The six-message window limits the history given
  to agents.
- **The baseline comes from the same YAML**, with its stages merged into one model call. Only the
  decomposition differs between the two arms.
- **The brief did not define the six metrics.** The definitions used are in
  `src/eval/metrics.py` and printed with each table.
- **Cost is compute-seconds.** Dollars appear only if `COST_USD_PER_HOUR` is set.
- **Gate log entries contain the reviewed text.** Change that before any non-synthetic use.
