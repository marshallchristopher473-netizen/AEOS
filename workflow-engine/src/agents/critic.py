"""Critic: compares a draft with its evidence. It reports; it does not rewrite."""

from __future__ import annotations

from dataclasses import replace

from src.agents.base import StageRequest, StageResult, run_stage
from src.agents.researcher import TOOLS
from src.graph.router import digest
from src.serving.sglang_client import LLMClient


def run(request: StageRequest, client: LLMClient) -> StageResult:
    result = run_stage(request, client, TOOLS)
    output = result.output
    # A critic that lists problems cannot also wave the draft through.
    if output and output.get("issues") and output.get("verdict") == "ready":
        output = {**output, "verdict": "revise"}
        return replace(result, output=output, digest=digest(output))
    return result
