"""Composer: writes the draft, and renders finished fields as readable Markdown."""

from __future__ import annotations

from typing import Any

from src.agents.base import StageRequest, StageResult, run_stage
from src.agents.researcher import TOOLS
from src.graph.ontology import Task
from src.serving.sglang_client import LLMClient


def run(request: StageRequest, client: LLMClient) -> StageResult:
    return run_stage(request, client, TOOLS)


def _label(key: str) -> str:
    return key.replace("_", " ").capitalize()


def _lines(value: Any) -> list[str]:
    if not isinstance(value, list):
        return [str(value)]
    if not value:
        return ["None."]
    lines: list[str] = []
    for number, item in enumerate(value, start=1):
        if isinstance(item, dict):
            (_, head), *rest = item.items()
            lines.append(f"{number}. {head}")
            lines.extend(f"   - {_label(k)}: {v}" for k, v in rest)
        else:
            lines.append(f"{number}. {item}")
    return lines


def render_artifact(task: Task, outputs: dict[str, dict[str, Any]]) -> str:
    """Fields a stopped run never produced are left out, not invented."""
    fields = {k: v for output in outputs.values() for k, v in output.items()}
    blocks = []
    for part in task.artifact:
        if part.field in fields:
            body = "\n".join(_lines(fields[part.field]))
            blocks.append(f"# {body}" if part.heading is None else f"## {part.heading}\n\n{body}")
    return "\n\n".join(blocks) + "\n"
