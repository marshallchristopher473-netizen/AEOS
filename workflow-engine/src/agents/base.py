"""Shared stage runner. An agent does its stage and returns; it never picks what runs next."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from jsonschema import Draft202012Validator
from langchain_core.messages import AnyMessage

from src.graph.ontology import Stage, Task
from src.graph.router import digest, resolve
from src.serving.prompt_builder import stage_prompt
from src.serving.sglang_client import Completion, LLMClient

ToolFn = Callable[[str, dict[str, Any]], bool]


@dataclass(frozen=True)
class StageRequest:
    task: Task
    stage: Stage
    inputs: dict[str, Any]
    history: Sequence[AnyMessage]
    feedback: Sequence[str]
    attempt: int


@dataclass(frozen=True)
class StageResult:
    output: dict[str, Any] | None  # None when the reply was cut off or broke the schema
    digest: str
    call: dict[str, Any]
    tool_events: list[dict[str, Any]] = field(default_factory=list)


def parse_output(completion: Completion, schema: dict[str, Any]) -> dict[str, Any] | None:
    if completion.finish_reason != "stop":
        return None
    try:
        output = json.loads(completion.text)
    except json.JSONDecodeError:
        return None
    return output if Draft202012Validator(schema).is_valid(output) else None


def run_stage(request: StageRequest, client: LLMClient, tools: dict[str, ToolFn]) -> StageResult:
    stage = request.stage
    messages = stage_prompt(request.task, stage, request.inputs, request.history, request.feedback)
    completion = client.complete(messages, schema=stage.output_schema, max_tokens=stage.max_tokens)
    output = parse_output(completion, stage.output_schema)
    events = [
        {"tool": call.tool, "stage": stage.id, "ok": tools[call.tool](value, request.inputs)}
        for call in stage.tool_calls
        for value in resolve(output or {}, call.path)
    ]
    return StageResult(
        output=output,
        digest=digest(output if output is not None else completion.text),
        call={"stage": stage.id, "agent": stage.agent, "attempt": request.attempt,
              "valid_output": output is not None, **completion.usage()},
        tool_events=events,
    )
