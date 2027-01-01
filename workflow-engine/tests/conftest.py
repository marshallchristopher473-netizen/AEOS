from __future__ import annotations

import copy
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from src.eval.baseline_report import load_case
from src.gates.gate_logger import GateLogger
from src.graph.nodes import build_graph
from src.graph.ontology import load_task
from src.graph.state import new_state
from src.serving.sglang_client import Completion

SOURCE = load_case("lesson_cool_roofs")["source"]
QUOTES = [
    "Dark surfaces absorb most of the sunlight that hits them and turn it into heat.",
    "Instead of absorbing most of the sunlight, it reflects much of it back toward the sky.",
    "Coatings also get dirty and must be cleaned or replaced.",
]
RESEARCH = {"evidence": [{"quote": q, "teaching_point": "Students can cite this line."} for q in QUOTES]}
PLAN = {
    "title": "Cool Roofs and Evidence",
    "objective": "Support a claim with evidence from the passage.",
    "activities": [
        {"name": n, "minutes": 15, "teacher_does": "Models the thinking aloud.", "students_do": "Annotate the passage in pairs."}
        for n in ("Launch", "Close reading", "Writing")
    ],
    "discussion_questions": [f"What does paragraph {n} say about heat?" for n in (1, 2, 3)],
    "supports": ["Offer sentence starters to everyone.", "Read the passage aloud once first."],
    "exit_ticket": "Write one claim and one quote that supports it.",
}


def bad_research() -> dict[str, Any]:
    output = copy.deepcopy(RESEARCH)
    output["evidence"][0]["quote"] = "Cool roofs cut bills by eighty percent."
    return output


def plan(minutes: int = 15, **changes: Any) -> dict[str, Any]:
    output = {**copy.deepcopy(PLAN), **changes}
    output["activities"][0]["minutes"] = minutes
    return output


class ScriptedClient:
    """Deterministic stand-in for the model. Replies are used in order."""

    model = "scripted"

    def __init__(self, *replies: Any) -> None:
        self.replies = list(replies)
        self.prompts: list[list[dict[str, str]]] = []

    def complete(self, messages, *, schema, max_tokens, seed=0) -> Completion:
        self.prompts.append(messages)
        reply = self.replies.pop(0)
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return Completion(text, 100, 40, 50, 0.1, 1.0, "stop")


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class Harness:
    def __init__(self, task, client, tmp_path, saver=None, run_id="run-1", case_id=None) -> None:
        self.task, self.client, self.clock = task, client, FakeClock()
        self.log = tmp_path / "gates.jsonl"
        self.graph = build_graph(task, client, saver or InMemorySaver(), GateLogger(self.log), self.clock)
        self.run_id, self.config = run_id, {"configurable": {"thread_id": run_id}}
        self.case = load_case(case_id or {"lesson_plan": "lesson_cool_roofs", "evidence_synthesis": "synthesis_pantry"}[task.task_id])

    def start(self) -> dict[str, Any]:
        return self.graph.invoke(new_state(self.task, self.case, self.run_id), self.config)

    def events(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []


@pytest.fixture
def lesson_task():
    return load_task("lesson_plan")


@pytest.fixture
def lesson(lesson_task, tmp_path):
    return lambda *replies, **kw: Harness(lesson_task, ScriptedClient(*replies), tmp_path, **kw)


@pytest.fixture
def synthesis(tmp_path):
    return lambda *replies, **kw: Harness(load_task("evidence_synthesis"), ScriptedClient(*replies), tmp_path, **kw)


def need(variable: str) -> str:
    """Skip when a service is not configured, or fail if the run says it is required."""
    value = os.environ.get(variable)
    if value:
        return value
    if os.environ.get("REQUIRE_SERVICES") == "1":
        pytest.fail(f"{variable} is not set and REQUIRE_SERVICES=1")
    pytest.skip(f"{variable} is not set")
