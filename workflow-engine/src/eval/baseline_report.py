"""Run both arms, prepare a blind review packet, and write the report.

    python -m src.eval.baseline_report run --arm single
    python -m src.eval.baseline_report run --arm multi
    python -m src.eval.baseline_report packet
    python -m src.eval.baseline_report report
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import time
import uuid
from pathlib import Path
from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver

from src.agents.composer import render_artifact
from src.eval.metrics import edit_rate, phase2_verdict, six_metric_table, summarize
from src.gates.gate_logger import GateLogger
from src.gates.gate_runtime import open_gate_payload
from src.graph.nodes import build_graph
from src.graph.ontology import load_task, single_agent_task
from src.graph.state import new_state
from src.serving.sglang_client import SGLangClient

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
RUNS = RESULTS / "runs"
REVIEW = RESULTS / "review"
KEY = REVIEW / "originals" / "key.json"
LESSON_CASES = ("lesson_cool_roofs", "lesson_night_market", "lesson_river_gauge")
HEADER = (
    "Reviewed: no\nMinutes spent: \n\n"
    "<!-- Edit the text below until you would use it. Then change the first line to\n"
    "Reviewed: yes. If you would change nothing, change only that line. -->\n\n---\n\n"
)


def load_case(case_id: str) -> dict[str, Any]:
    return json.loads((ROOT / "fixtures" / f"{case_id}.json").read_text(encoding="utf-8"))


def run_case(arm: str, case: dict[str, Any], client: SGLangClient, saver: Any) -> dict[str, Any]:
    """Run one case up to its human gate and record what happened."""
    task = load_task(case["task_id"])
    if arm == "single":
        task = single_agent_task(task)
    run_id = f"{arm}-{case['id']}-{uuid.uuid4().hex[:8]}"
    logger = GateLogger(Path(os.environ.get("GATE_LOG_PATH", RESULTS / "gate_events.jsonl")))
    graph = build_graph(task, client, saver, logger)
    config = {"configurable": {"thread_id": run_id}}
    started = time.perf_counter()
    state = graph.invoke(new_state(task, case, run_id), config)
    wall = time.perf_counter() - started
    gate = open_gate_payload(graph, config)
    artifact_fields = {part.field for part in task.artifact}
    stages = [s.id for s in task.stages if artifact_fields & set(s.output_schema["properties"])]
    return {
        "run_id": run_id, "arm": arm, "case_id": case["id"], "task_id": task.task_id,
        "ontology_version": task.version, "model": client.model, "status": state["status"],
        "gate": gate["gate"]["gate_id"] if gate else None, "gate_reason": gate["gate"]["reason"] if gate else None,
        "wall_s": wall, "calls": state["calls"], "tool_events": state["tool_events"], "routes": state["routes"],
        "artifact_stages": stages, "has_full_draft": all(s in state["outputs"] for s in stages),
        "draft": render_artifact(task, state["outputs"]),
    }


def command_run(arm: str, cases: list[str]) -> None:
    RUNS.mkdir(parents=True, exist_ok=True)
    client = SGLangClient.from_env()
    with PostgresSaver.from_conn_string(os.environ["POSTGRES_URL"]) as saver:
        saver.setup()
        client.complete([{"role": "user", "content": "warm up"}], schema=None, max_tokens=4)
        client.flush_cache()  # each arm starts cold, then keeps its cache across cases
        for case_id in cases:
            record = run_case(arm, load_case(case_id), client, saver)
            # One current record per arm and case: a rerun replaces the old one.
            (RUNS / f"{arm}--{case_id}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
            steps = " > ".join(f"{r['stage']}:{r['action']}" for r in record["routes"])
            print(f"{record['run_id']}  {record['wall_s']:.1f}s  {record['status']}  gate={record['gate']}  {steps}", flush=True)


def load_runs(cases: tuple[str, ...]) -> dict[str, list[dict[str, Any]]]:
    arms: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(RUNS.glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["case_id"] in cases:
            arms.setdefault(run["arm"], []).append(run)
    return arms


def command_packet() -> None:
    if any(is_reviewed(p.read_text(encoding="utf-8")) for p in REVIEW.glob("draft-*.md")):
        raise SystemExit("Refusing to replace the packet: at least one draft has been reviewed.")
    arms = load_runs(LESSON_CASES)
    if {a: len(r) for a, r in arms.items()} != {"single": len(LESSON_CASES), "multi": len(LESSON_CASES)}:
        raise SystemExit("Run both arms first.")
    # Keep each lesson's two drafts together; shuffle which arm comes first.
    rng, ordered = random.SystemRandom(), []
    for case_id in LESSON_CASES:
        pair = [next(r for r in arms[arm] if r["case_id"] == case_id) for arm in ("single", "multi")]
        rng.shuffle(pair)
        ordered.extend(pair)
    KEY.parent.mkdir(parents=True, exist_ok=True)
    key = {}
    for number, run in enumerate(ordered, start=1):
        name = f"draft-{number:02d}.md"
        source = load_case(run["case_id"])
        brief = "\n".join(f"- {k.replace('_', ' ').capitalize()}: {v}" for k, v in source["brief"].items())
        (REVIEW / "originals" / name).write_text(run["draft"], encoding="utf-8")
        (REVIEW / name).write_text(HEADER + run["draft"], encoding="utf-8")
        (REVIEW / f"brief-{(number + 1) // 2}.md").write_text(
            f"# Brief for drafts {2 * ((number + 1) // 2) - 1:02d} and {2 * ((number + 1) // 2):02d}\n\n{brief}\n\n"
            f"## Passage\n\n{source['source']}\n", encoding="utf-8")
        key[name] = {"arm": run["arm"], "case_id": run["case_id"], "run_id": run["run_id"]}
    KEY.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(key)} unlabelled drafts to {REVIEW}")


def is_reviewed(text: str) -> bool:
    return re.match(r"\s*reviewed:\s*yes\b", text, re.IGNORECASE) is not None


def review_scores() -> dict[str, list[float]]:
    scores: dict[str, list[float]] = {"single": [], "multi": []}
    if KEY.exists():
        for name, entry in json.loads(KEY.read_text(encoding="utf-8")).items():
            text = (REVIEW / name).read_text(encoding="utf-8")
            if is_reviewed(text):
                body = text.split("\n---\n", 1)[1]
                scores[entry["arm"]].append(edit_rate((REVIEW / "originals" / name).read_text(encoding="utf-8"), body))
    return scores


def build_report() -> str:
    arms = load_runs(LESSON_CASES)
    if "single" not in arms:
        raise SystemExit("No single-agent runs found.")
    metrics = {arm: summarize(arms[arm]) for arm in ("single", "multi") if arm in arms}
    scores = review_scores()

    def row(label: str, cells: list[str]) -> str:
        return f"| {label} | " + " | ".join(cells) + " |"

    def edits(arm: str) -> str:
        done = scores[arm]
        return f"{sum(done) / len(done):.1%} ({len(done)} of {len(arms[arm])} reviewed)" if done else "not measured yet"

    price = os.environ.get("COST_USD_PER_HOUR") or None
    lines = [
        "# Single agent vs. supervisor + researcher + composer", "",
        f"Model: `{arms['single'][0]['model']}`. Synthetic lesson briefs: {len(LESSON_CASES)}, one run each per arm. "
        "Internal test only. This is too small to support a claim about teacher workload.", "",
        "## Baseline and comparison", "",
        row("Measure", list(metrics)), "|---|" + "---:|" * len(metrics),
        row("Tokens per task", [f"{m.tokens_per_task:,.0f}" for m in metrics.values()]),
        row("Latency per task", [f"{m.latency_s_per_task:.1f} s" for m in metrics.values()]),
        row("Compute per draft", ["n/a" if m.compute_s_per_artifact is None else f"{m.compute_s_per_artifact:.1f} s"
                                  for m in metrics.values()]),
        row("Human edit rate", [edits(arm) for arm in metrics]),
        row("Complete drafts", [f"{m.artifacts} of {m.runs}" for m in metrics.values()]),
        row("Passed every check", [f"{sum(all(x['action'] in ('advance', 'retry') for x in r['routes']) for r in arms[a])} of {len(arms[a])}"
                                   for a in metrics]),
        row("Passed every check without a retry", [f"{sum(all(x['action'] == 'advance' for x in r['routes']) for r in arms[a])} of {len(arms[a])}"
                                                   for a in metrics]), "",
        "The single agent gets one try, as the baseline requires. The multi-agent arm may retry, so its higher "
        "pass count comes from retries as well as from splitting the work. Passing the checks does not mean a "
        "draft is good; only the human edit rate speaks to that.", "",
    ]
    if "multi" in metrics:
        verdict = phase2_verdict(metrics["single"].compute_s_per_artifact, metrics["multi"].compute_s_per_artifact,
                                 scores["single"], scores["multi"], len(LESSON_CASES))
        lines += [f"**Phase 2 decision:** {verdict}", ""]
    lines += ["## Six metrics", "", six_metric_table(metrics, usd_per_hour=float(price) if price else None), "",
              "## What each run did", "", "| Run | Route | Stopped at |", "|---|---|---|"]
    for arm in metrics:
        for run in arms[arm]:
            steps = ", ".join(f"{r['stage']} {r['attempt']}: {r['action']}" for r in run["routes"])
            lines.append(f"| {arm}, {run['case_id']} | {steps} | `{run['gate']}`: {run['gate_reason']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--arm", choices=("single", "multi"), required=True)
    run.add_argument("--case", action="append", dest="cases")
    commands.add_parser("packet")
    commands.add_parser("report")
    args = parser.parse_args()
    if args.command == "run":
        command_run(args.arm, args.cases or list(LESSON_CASES))
    elif args.command == "packet":
        command_packet()
    else:
        text = build_report()
        (RESULTS / "baseline_report.md").write_text(text, encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
