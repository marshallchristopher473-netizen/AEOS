"""Researcher: pulls evidence from the source and has every quote looked up."""

from __future__ import annotations

from typing import Any

from src.agents.base import StageRequest, StageResult, run_stage
from src.graph.router import normalize
from src.serving.sglang_client import LLMClient


def locate_quote(quote: str, inputs: dict[str, Any]) -> bool:
    return bool(normalize(quote)) and normalize(quote) in normalize(inputs.get("source", ""))


TOOLS = {"locate_quote": locate_quote}


def run(request: StageRequest, client: LLMClient) -> StageResult:
    return run_stage(request, client, TOOLS)
