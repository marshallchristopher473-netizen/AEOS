"""Graph state. Everything here is saved by the checkpointer after each step.

Only the supervisor writes routing fields. Agents write `pending` and append to
the logs. That single-writer rule is why plain overwrites are safe.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from jsonschema import Draft202012Validator
from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages

from src.graph.ontology import Task


class WorkflowState(TypedDict):
    run_id: str
    task_id: str
    brief: dict[str, Any]
    source: str
    messages: Annotated[list[AnyMessage], add_messages]

    # Written by the supervisor
    next: str
    active_stage: str | None
    outputs: dict[str, dict[str, Any]]
    completed: dict[str, str]  # stage id -> "passed" | "degraded" | "human"
    attempts: dict[str, int]
    digests: dict[str, list[str]]
    feedback: list[str]
    gate: dict[str, Any] | None
    status: str

    # Written by agents and gates
    pending: dict[str, Any] | None
    gate_result: dict[str, Any] | None

    # Append-only logs
    routes: Annotated[list[dict[str, Any]], operator.add]
    calls: Annotated[list[dict[str, Any]], operator.add]
    tool_events: Annotated[list[dict[str, Any]], operator.add]


def new_state(task: Task, case: dict[str, Any], run_id: str) -> WorkflowState:
    """Validate a case and build the starting state. Synthetic data only."""
    if case.get("data_classification") != "synthetic":
        raise ValueError("only cases marked data_classification: synthetic are accepted")
    if case.get("task_id") != task.task_id:
        raise ValueError(f"case is for task {case.get('task_id')!r}, not {task.task_id!r}")
    Draft202012Validator(task.brief_schema).validate(case["brief"])
    if not isinstance(case.get("source"), str) or not case["source"].strip():
        raise ValueError("case needs a non-empty source")
    if len(case["source"]) > 12_000:
        raise ValueError("source is longer than 12,000 characters")
    return WorkflowState(
        run_id=run_id, task_id=task.task_id, brief=case["brief"], source=case["source"],
        messages=[HumanMessage(f"New {task.task_id} request.")],
        next="", active_stage=None, outputs={}, completed={}, attempts={}, digests={},
        feedback=[], gate=None, status="running", pending=None, gate_result=None,
        routes=[], calls=[], tool_events=[],
    )


def stage_inputs(task: Task, stage_id: str, state: WorkflowState) -> dict[str, Any]:
    """Assemble exactly the inputs a stage declares, and validate them."""
    stage = task.stage(stage_id)
    available = {"brief": state["brief"], "source": state["source"], **state["outputs"]}
    inputs = {name: available[name] for name in stage.input_schema["properties"]}
    Draft202012Validator(stage.input_schema).validate(inputs)
    return inputs
