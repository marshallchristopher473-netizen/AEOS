"""Routing rules. Pure functions: no model call, no clock, no I/O.

The ontology's completion_predicate decides whether to advance, retry, fall
back or escalate. The model never chooses the route.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Literal

from src.graph.ontology import Check, Stage, Task

Action = Literal["advance", "retry", "fallback", "escalate"]


@dataclass(frozen=True)
class Evaluation:
    passed: bool
    required_ok: bool
    confidence: float  # weighted share of checks that passed; not a model's self-rating
    failed: tuple[str, ...]
    feedback: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str


def resolve(data: Any, path: str) -> list[Any]:
    """Read `a.b[*].c` from nested data. Returns every match as a list."""
    found = [data]
    for part in path.split("."):
        many = part.endswith("[*]")
        key = part[:-3] if many else part
        found = [item[key] for item in found if isinstance(item, dict) and key in item]
        if many:
            found = [child for item in found if isinstance(item, list) for child in item]
    return found


_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def normalize(text: str) -> str:
    """Ignore line breaks and curly quotes. Wording and case must still match."""
    return re.sub(r"\s+", " ", text.translate(_QUOTES)).strip()


def _strings(data: Any) -> list[str]:
    if isinstance(data, str):
        return [data]
    if isinstance(data, dict):
        return [s for value in data.values() for s in _strings(value)]
    if isinstance(data, list):
        return [s for value in data for s in _strings(value)]
    return []


def _holds(check: Check, output: dict[str, Any], context: dict[str, Any]) -> bool:
    if check.op == "excludes_terms":
        text = " ".join(_strings(output)).lower()
        return not any(re.search(rf"\b{re.escape(t.lower())}\b", text) for t in check.terms or ())
    values = resolve(output, check.path or "")
    if check.op == "equals":
        return values == [check.value]
    if not values:
        return False  # nothing to check is a failure, never a pass
    if check.op == "all_in_source":
        source = normalize(context["source"])
        return all(normalize(v) and normalize(v) in source for v in values)
    if check.op == "unique":
        return len({normalize(str(v)).lower() for v in values}) == len(values)
    allowed = resolve(context, check.input or "")
    if check.op == "all_in_input":
        return all(v in allowed for v in values)
    if check.op == "sum_equals_input":
        return len(allowed) == 1 and abs(sum(values) - allowed[0]) <= check.tolerance
    raise AssertionError(f"unhandled check {check.op}")


def evaluate(stage: Stage, output: dict[str, Any] | None, context: dict[str, Any]) -> Evaluation:
    """Apply a stage's completion_predicate. `output` is None when it was unusable."""
    checks = stage.completion_predicate.checks
    if output is None:
        return Evaluation(False, False, 0.0, ("valid_output",),
                          ("The last output was cut off or did not match the schema.",))
    failed = [c for c in checks if not _holds(c, output, context)]
    feedback: list[str] = []
    for check in failed:
        feedback.append(check.message)
        if check.feedback_path:
            feedback.extend(str(v) for v in resolve(output, check.feedback_path))
    total = sum(c.weight for c in checks)
    return Evaluation(
        passed=not failed,
        required_ok=not any(c.required for c in failed),
        confidence=(total - sum(c.weight for c in failed)) / total,
        failed=tuple(c.id for c in failed),
        feedback=tuple(feedback),
    )


def digest(output: Any) -> str:
    return hashlib.sha256(json.dumps(output, sort_keys=True).encode()).hexdigest()[:16]


def decide(stage: Stage, evaluation: Evaluation, attempts: int, digests: list[str]) -> Decision:
    """`attempts` and `digests` include the output that was just evaluated."""
    if evaluation.passed:
        return Decision("advance", "all checks passed")
    repeated = digests.count(digests[-1]) >= stage.loop.repeat_limit
    if not repeated and attempts <= stage.loop.max_iterations:
        return Decision("retry", "failed: " + ", ".join(evaluation.failed))
    stopped = "dead loop: same output repeated" if repeated else "retry limit reached"
    if evaluation.required_ok and evaluation.confidence >= stage.loop.confidence_threshold:
        return Decision("fallback", f"{stopped}; only optional checks failed")
    return Decision("escalate", f"{stopped}; failed: " + ", ".join(evaluation.failed))


def next_stage(task: Task, completed: dict[str, str]) -> str | None:
    """First stage, in dependency order, whose dependencies are all complete."""
    for stage_id in task.order():
        if stage_id not in completed and set(task.stage(stage_id).depends_on) <= set(completed):
            return stage_id
    return None


def reset_from(task: Task, stage_id: str) -> set[str]:
    """The stage and everything built on it: what a loop back must redo."""
    return {stage_id} | {s.id for s in task.stages if stage_id in task.upstream(s.id)}


def recursion_backstop(task: Task) -> int:
    """Upper bound on graph steps if every guard were used to its limit."""
    attempts = sum(s.loop.max_iterations + 1 for s in task.stages)
    outer = 1 + sum(s.loop.max_iterations for s in task.stages if s.loop.back_to)
    gates = 2 * 2 * len(task.stages)  # stage gate and escalation gate, two levels each
    return 2 * (attempts * outer + gates) + 5
