"""The forward stage graph has no cycles, and agents only ever return to the supervisor."""

from __future__ import annotations

import copy

import pytest
import yaml
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import ValidationError

from src.gates.gate_logger import GateLogger
from src.graph.nodes import build_graph
from src.graph.ontology import ONTOLOGY_DIR, load_task, parse_task, single_agent_task

TASKS = sorted(p.stem.removeprefix("task_") for p in ONTOLOGY_DIR.glob("task_*.yaml"))


def raw(task_id: str) -> dict:
    return yaml.safe_load((ONTOLOGY_DIR / f"task_{task_id}.yaml").read_text())


def test_both_tasks_are_present():
    assert TASKS == ["evidence_synthesis", "lesson_plan"]


@pytest.mark.parametrize("task_id", TASKS)
def test_stage_graph_is_acyclic(task_id):
    task = load_task(task_id)
    order = task.order()
    assert sorted(order) == sorted(s.id for s in task.stages)
    for stage in task.stages:
        assert all(order.index(d) < order.index(stage.id) for d in stage.depends_on)


def test_a_cycle_is_rejected_at_load():
    data = raw("lesson_plan")
    data["stages"][0]["depends_on"] = ["compose"]
    data["stages"][0]["input_schema"]["properties"]["compose"] = {"type": "object"}
    with pytest.raises(ValidationError, match="cycle"):
        parse_task(data)


@pytest.mark.parametrize("task_id", TASKS)
def test_agents_never_call_each_other(task_id, tmp_path):
    task = load_task(task_id)
    graph = build_graph(task, None, InMemorySaver(), GateLogger(tmp_path / "g.jsonl")).get_graph()
    for name in {s.agent for s in task.stages} | {"gate"}:
        assert {e.target for e in graph.edges if e.source == name} == {"supervisor"}
        assert {e.source for e in graph.edges if e.target == name} == {"supervisor"}


@pytest.mark.parametrize("guard", ["max_iterations", "confidence_threshold", "repeat_limit"])
def test_every_loop_guard_is_mandatory(guard):
    data = raw("lesson_plan")
    del data["stages"][0]["loop"][guard]
    with pytest.raises(ValidationError, match=guard):
        parse_task(data)


@pytest.mark.parametrize(
    "field",
    ["blast_radius", "failure_mode", "rollback_plan", "precedent", "timeout_behavior", "timeout_seconds"],
)
def test_every_gate_field_is_mandatory(field):
    data = raw("lesson_plan")
    del data["stages"][1]["gate"][field]
    with pytest.raises(ValidationError, match=field):
        parse_task(data)


def test_a_loop_may_only_go_back_to_an_earlier_stage():
    data = raw("lesson_plan")
    data["stages"][0]["loop"]["back_to"] = "compose"
    with pytest.raises(ValidationError, match="back_to"):
        parse_task(data)


def test_a_check_with_a_missing_setting_is_rejected():
    data = copy.deepcopy(raw("lesson_plan"))
    del data["stages"][0]["completion_predicate"]["checks"][0]["path"]
    with pytest.raises(ValidationError, match="quotes_verbatim"):
        parse_task(data)


def test_baseline_merges_every_rule_into_one_stage(lesson_task):
    single = single_agent_task(lesson_task).stages[0]
    checks = [c.id for s in lesson_task.stages for c in s.completion_predicate.checks]
    assert [c.id for c in single.completion_predicate.checks] == checks
    assert set(single.output_schema["properties"]) == {a.field for a in lesson_task.artifact}
    assert single.gate == lesson_task.stage("compose").gate


def test_checkpointer_is_required(lesson_task, tmp_path):
    with pytest.raises(ValueError, match="checkpointer"):
        build_graph(lesson_task, None, None, GateLogger(tmp_path / "g.jsonl"))
