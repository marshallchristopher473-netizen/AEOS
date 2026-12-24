"""The six metrics, computed only from recorded runs.

The names come from the project brief, which did not define them. The
definitions used here are in DEFINITIONS and are printed with every table.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

DEFINITIONS = {
    "Cache Hit Rate": "cached prompt tokens / all prompt tokens",
    "Output Density": "tokens the model wrote that ended up in the artifact / all tokens processed",
    "Agent Cost Multiplier": "compute-seconds per artifact / single-agent compute-seconds per artifact",
    "Cost Per Artifact": "model compute-seconds per run that produced a draft (USD if a server price is set)",
    "Tool Execution Ratio": "tool calls that succeeded / tool calls the model asked for",
    "Turns Per Hour": "model calls / hour of run time, excluding time waiting at a gate",
}


@dataclass(frozen=True)
class Metrics:
    runs: int
    artifacts: int
    cache_hit_rate: float | None
    output_density: float | None
    compute_s_per_artifact: float | None
    tokens_per_task: float
    latency_s_per_task: float
    tool_execution_ratio: float | None
    turns_per_hour: float | None


def _ratio(top: float, bottom: float) -> float | None:
    return top / bottom if bottom else None


def _kept_tokens(run: dict[str, Any]) -> int:
    """Only the last valid output of each stage reaches the artifact."""
    last = {c["stage"]: c["completion_tokens"] for c in run["calls"] if c["valid_output"]}
    return sum(tokens for stage, tokens in last.items() if stage in run["artifact_stages"])


def summarize(runs: Sequence[dict[str, Any]]) -> Metrics:
    if not runs:
        raise ValueError("no runs to summarize")
    calls = [c for r in runs for c in r["calls"]]
    tools = [t for r in runs for t in r["tool_events"]]
    prompt = sum(c["prompt_tokens"] for c in calls)
    total = prompt + sum(c["completion_tokens"] for c in calls)
    artifacts = sum(1 for r in runs if r["has_full_draft"])
    wall = sum(r["wall_s"] for r in runs)
    return Metrics(
        runs=len(runs), artifacts=artifacts,
        cache_hit_rate=_ratio(sum(c["cached_tokens"] for c in calls), prompt),
        output_density=_ratio(sum(_kept_tokens(r) for r in runs if r["has_full_draft"]), total),
        # Failed runs still cost compute, so they count in the numerator.
        compute_s_per_artifact=_ratio(sum(c["latency_s"] for c in calls), artifacts),
        tokens_per_task=total / len(runs), latency_s_per_task=wall / len(runs),
        tool_execution_ratio=_ratio(sum(t["ok"] for t in tools), len(tools)),
        turns_per_hour=_ratio(len(calls) * 3600, wall),
    )


def edit_rate(original: str, edited: str) -> float:
    """Word-level edit distance / words in the longer text. 0 = untouched, 1 = replaced."""
    a, b = original.split(), edited.split()
    if not a and not b:
        return 0.0
    row = list(range(len(b) + 1))
    for i, word in enumerate(a, start=1):
        previous, row[0] = row[0], i
        for j, other in enumerate(b, start=1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (word != other))
    return row[-1] / max(len(a), len(b))


def phase2_verdict(
    single_cost: float | None, multi_cost: float | None,
    single_edits: Sequence[float], multi_edits: Sequence[float], pairs: int,
) -> str:
    """The brief's rule: roll back if edit rate does not drop AND cost rises."""
    if single_cost is None or multi_cost is None:
        return "NOT DECIDABLE: at least one arm produced no complete draft."
    if len(single_edits) < pairs or len(multi_edits) < pairs:
        done = len(single_edits) + len(multi_edits)
        return f"PENDING HUMAN REVIEW: {done} of {2 * pairs} drafts reviewed."
    dropped = sum(multi_edits) / pairs < sum(single_edits) / pairs
    if not dropped and multi_cost > single_cost:
        return "ROLL BACK: edit rate did not drop and cost rose."
    return "KEEP FOR NOW: the roll-back condition was not met."


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def _num(value: float | None, unit: str = "") -> str:
    return "n/a" if value is None else f"{value:,.1f}{unit}"


def six_metric_table(
    arms: dict[str, Metrics], baseline: str | None = "single", usd_per_hour: float | None = None
) -> str:
    base = arms[baseline].compute_s_per_artifact if baseline in arms else None

    def cost(m: Metrics) -> str:
        seconds = m.compute_s_per_artifact
        dollars = "" if usd_per_hour is None or seconds is None else f" (${seconds / 3600 * usd_per_hour:.4f})"
        return _num(seconds, " s") + dollars

    def multiplier(m: Metrics) -> str:
        return "n/a" if not base or m.compute_s_per_artifact is None else f"{m.compute_s_per_artifact / base:.2f}x"

    rows: Iterable[tuple[str, list[str]]] = [
        ("Cache Hit Rate", [_pct(m.cache_hit_rate) for m in arms.values()]),
        ("Output Density", [_pct(m.output_density) for m in arms.values()]),
        ("Agent Cost Multiplier", [multiplier(m) for m in arms.values()]),
        ("Cost Per Artifact", [cost(m) for m in arms.values()]),
        ("Tool Execution Ratio", [_pct(m.tool_execution_ratio) for m in arms.values()]),
        ("Turns Per Hour", [_num(m.turns_per_hour) for m in arms.values()]),
    ]
    lines = ["| Metric | " + " | ".join(arms) + " | Definition |", "|---|" + "---:|" * len(arms) + "---|"]
    lines += [f"| {name} | " + " | ".join(cells) + f" | {DEFINITIONS[name]} |" for name, cells in rows]
    return "\n".join(lines)
