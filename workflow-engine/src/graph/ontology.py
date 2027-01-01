"""Load and validate task ontologies.

A bad ontology fails here, at load time, never halfway through a run.
"""

from __future__ import annotations

from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any, Literal

import yaml
from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.gates.gate_schema import GateConfig, NoGate

ONTOLOGY_DIR = Path(__file__).resolve().parents[2] / "ontology"

CheckOp = Literal[
    "all_in_source", "all_in_input", "unique", "excludes_terms", "sum_equals_input", "equals"
]
# Settings each check needs. A missing one is a load error, not a silent pass.
_CHECK_NEEDS: dict[str, tuple[str, ...]] = {
    "all_in_source": ("path",),
    "all_in_input": ("path", "input"),
    "unique": ("path",),
    "excludes_terms": ("terms",),
    "sum_equals_input": ("path", "input"),
    "equals": ("path", "value"),
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Tool(_Strict):
    name: str
    description: str


class Check(_Strict):
    id: str
    op: CheckOp
    message: str
    required: bool
    weight: float = Field(gt=0)
    path: str | None = None
    input: str | None = None
    value: Any = None
    terms: tuple[str, ...] | None = None
    tolerance: float = 0
    feedback_path: str | None = None

    @model_validator(mode="after")
    def _has_settings(self) -> Check:
        missing = [name for name in _CHECK_NEEDS[self.op] if getattr(self, name) is None]
        if missing:
            raise ValueError(f"check {self.id!r} ({self.op}) is missing {missing}")
        return self


class CompletionPredicate(_Strict):
    checks: tuple[Check, ...] = Field(min_length=1)


class Loop(_Strict):
    """All three loop guards are mandatory. recursion_limit is only a backstop."""

    max_iterations: int = Field(ge=0, le=5)
    confidence_threshold: float = Field(ge=0, le=1)
    repeat_limit: int = Field(ge=2, le=5)
    back_to: str | None = None


class ToolCall(_Strict):
    """Run `tool` once for each value the model wrote at `path`."""

    tool: str
    path: str


class Stage(_Strict):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    agent: Literal["researcher", "composer", "critic"]
    depends_on: tuple[str, ...]
    instructions: tuple[str, ...] = Field(min_length=1)
    max_tokens: int = Field(ge=16, le=4000)
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    tool_calls: tuple[ToolCall, ...] = ()
    completion_predicate: CompletionPredicate
    loop: Loop
    gate: GateConfig | NoGate = Field(discriminator="type")


class ArtifactField(_Strict):
    heading: str | None
    field: str


class Task(_Strict):
    task_id: str
    version: str
    title: str
    tools: tuple[Tool, ...]
    brief_schema: dict[str, Any]
    stages: tuple[Stage, ...] = Field(min_length=1)
    escalation_gate: GateConfig
    artifact: tuple[ArtifactField, ...] = Field(min_length=1)

    def stage(self, stage_id: str) -> Stage:
        for stage in self.stages:
            if stage.id == stage_id:
                return stage
        raise KeyError(stage_id)

    def order(self) -> tuple[str, ...]:
        """Stages in dependency order. Raises if the forward graph has a cycle."""
        return tuple(TopologicalSorter({s.id: s.depends_on for s in self.stages}).static_order())

    def upstream(self, stage_id: str) -> set[str]:
        found: set[str] = set()
        queue = list(self.stage(stage_id).depends_on)
        while queue:
            current = queue.pop()
            if current not in found:
                found.add(current)
                queue.extend(self.stage(current).depends_on)
        return found

    @model_validator(mode="after")
    def _is_consistent(self) -> Task:
        ids = [s.id for s in self.stages]
        if len(set(ids)) != len(ids):
            raise ValueError("stage ids must be unique")
        if set(ids) & {"brief", "source"}:
            raise ValueError("'brief' and 'source' are reserved input names")
        for stage in self.stages:
            unknown = set(stage.depends_on) - set(ids)
            if unknown:
                raise ValueError(f"stage {stage.id!r} depends on unknown stages {sorted(unknown)}")
        try:
            self.order()
        except CycleError as exc:
            raise ValueError(f"stage graph has a cycle: {exc.args[1]}") from exc

        tools = {t.name for t in self.tools}
        fields: list[str] = []
        for stage in self.stages:
            Draft202012Validator.check_schema(stage.input_schema)
            Draft202012Validator.check_schema(stage.output_schema)
            inputs = set(stage.input_schema.get("properties", {})) - {"brief", "source"}
            if inputs != set(stage.depends_on):
                raise ValueError(f"stage {stage.id!r}: input_schema and depends_on disagree")
            if stage.loop.back_to is not None and stage.loop.back_to not in self.upstream(stage.id):
                raise ValueError(f"stage {stage.id!r}: loop.back_to must name an earlier stage")
            if not {c.tool for c in stage.tool_calls} <= tools:
                raise ValueError(f"stage {stage.id!r} calls a tool the task does not declare")
            fields.extend(stage.output_schema["properties"])
        Draft202012Validator.check_schema(self.brief_schema)
        if len(set(fields)) != len(fields):
            raise ValueError("output field names must be unique across stages")
        missing = {a.field for a in self.artifact} - set(fields)
        if missing:
            raise ValueError(f"artifact names unknown fields {sorted(missing)}")
        return self


def single_agent_task(task: Task) -> Task:
    """The Phase 1 baseline: the same rules merged into one stage, one model call, one gate."""
    checks = [c for s in task.stages for c in s.completion_predicate.checks]
    if any(c.input and not c.input.startswith("brief.") for c in checks) or any(
        s.loop.back_to for s in task.stages
    ):
        raise ValueError(f"task {task.task_id!r} has checks between stages and cannot be merged")
    last = task.stage(task.order()[-1])
    stage = Stage(
        id="single", agent="composer", depends_on=(),
        instructions=tuple(i for s in task.stages for i in s.instructions),
        max_tokens=sum(s.max_tokens for s in task.stages),
        input_schema={"type": "object", "required": ["brief", "source"],
                      "properties": {"brief": {"type": "object"}, "source": {"type": "string", "minLength": 1}}},
        output_schema={
            "type": "object", "additionalProperties": False,
            "required": [f for s in task.stages for f in s.output_schema["required"]],
            "properties": {k: v for s in task.stages for k, v in s.output_schema["properties"].items()},
        },
        tool_calls=tuple(c for s in task.stages for c in s.tool_calls),
        completion_predicate=CompletionPredicate(checks=tuple(checks)),
        loop=Loop(max_iterations=0, confidence_threshold=last.loop.confidence_threshold, repeat_limit=2),
        gate=last.gate,
    )
    # Rebuilt through validation: model_copy would skip the consistency checks.
    return Task(**{**{name: getattr(task, name) for name in Task.model_fields}, "stages": (stage,)})


def parse_task(data: dict[str, Any]) -> Task:
    return Task.model_validate(data)


def load_task(task_id: str, directory: Path = ONTOLOGY_DIR) -> Task:
    if not task_id.replace("_", "").isalnum():
        raise ValueError("invalid task id")
    path = directory / f"task_{task_id}.yaml"
    task = parse_task(yaml.safe_load(path.read_text(encoding="utf-8")))
    if task.task_id != task_id:
        raise ValueError(f"{path.name} declares task_id {task.task_id!r}")
    return task
