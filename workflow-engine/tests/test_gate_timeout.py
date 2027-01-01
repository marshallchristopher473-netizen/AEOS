"""No gate hangs, and no timeout ever releases work."""

from __future__ import annotations

import pytest
from jsonschema import ValidationError as SchemaError
from langgraph.checkpoint.postgres import PostgresSaver

from src.gates.gate_logger import GateLogger
from src.gates.gate_runtime import NoOpenGate, open_gate_payload, submit_decision, sweep_expired
from src.graph.nodes import build_graph
from tests.conftest import RESEARCH, bad_research, need, plan

WEEK = 604_800
TWO_DAYS = 172_800
EVIDENCE = {"evidence": [
    {"source_id": "S2", "quote": "The log does not record why a shift went unfilled."},
    {"source_id": "S1", "quote": "Most volunteers said they enjoyed the work itself."},
    {"source_id": "S3", "quote": "the three often disagree"}]}
DRAFT = {"answer": "Check first whether change notices reach volunteers in time.",
         "findings": [{"statement": "The log gives no reason for gaps.", "source_id": "S2"},
                      {"statement": "Volunteers enjoy the work itself.", "source_id": "S1"}],
         "limits": "The sources do not establish a cause."}
READY = {"issues": [], "verdict": "ready"}


def test_safe_default_holds_the_draft(lesson):
    run = lesson(RESEARCH, plan())
    run.start()
    run.clock.advance(WEEK - 1)
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {}
    run.clock.advance(1)
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {"run-1": "held_as_draft"}
    assert open_gate_payload(run.graph, run.config) is None
    [event] = run.events()
    assert (event["decision"], event["actor"], event["timeout_behavior"]) == ("timeout", "system", "safe_default")
    assert event["wait_seconds"] == WEEK


def test_block_stops_the_run(lesson):
    run = lesson(bad_research(), bad_research())
    run.start()
    run.clock.advance(TWO_DAYS)
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {"run-1": "blocked"}


def test_escalation_reaches_a_named_owner_then_blocks(synthesis):
    run = synthesis(EVIDENCE, DRAFT, READY)
    run.start()
    run.clock.advance(TWO_DAYS)
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {"run-1": "waiting_at_gate"}
    gate = open_gate_payload(run.graph, run.config)["gate"]
    assert (gate["level"], gate["assigned_to"]) == (1, "engagement_owner")
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {}  # the owner gets a full new window
    run.clock.advance(TWO_DAYS)
    assert sweep_expired(run.graph, ["run-1"], run.clock()) == {"run-1": "blocked"}
    assert [e["level"] for e in run.events()] == [0, 1]
    assert len({e["event_id"] for e in run.events()}) == 2


def test_escalated_owner_can_still_approve(synthesis):
    run = synthesis(EVIDENCE, DRAFT, READY)
    run.start()
    run.clock.advance(TWO_DAYS)
    sweep_expired(run.graph, ["run-1"], run.clock())
    assert submit_decision(run.graph, run.config, decision="approve", actor="owner", now=run.clock())["status"] == "completed"


def test_late_approval_is_a_timeout_not_an_approval(lesson):
    run = lesson(RESEARCH, plan())
    run.start()
    run.clock.advance(WEEK)
    state = submit_decision(run.graph, run.config, decision="approve", actor="teacher", now=run.clock())
    assert state["status"] == "held_as_draft"
    assert run.events()[0]["decision"] == "timeout"


def test_edit_is_logged_with_its_diff(lesson):
    run = lesson(RESEARCH, plan())
    run.start()
    edited = plan(title="A better title")
    state = submit_decision(run.graph, run.config, decision="edit", actor="teacher", now=run.clock(), edited_output=edited)
    assert state["status"] == "completed" and state["outputs"]["compose"] == edited
    [event] = run.events()
    assert event["gate_id"] == "lesson_plan.teacher_approval" and event["decision"] == "edit"
    assert '+  "title": "A better title"' in event["diff"]


def test_reject_ends_the_run(lesson):
    run = lesson(RESEARCH, plan())
    run.start()
    assert submit_decision(run.graph, run.config, decision="reject", actor="t", now=run.clock())["status"] == "rejected"
    with pytest.raises(NoOpenGate):
        submit_decision(run.graph, run.config, decision="approve", actor="t", now=run.clock())


@pytest.mark.parametrize("kwargs, error", [
    ({"decision": "edit"}, ValueError),
    ({"decision": "edit", "edited_output": {"title": "only"}}, SchemaError),
    ({"decision": "timeout"}, ValueError),
    ({"decision": "approve", "edited_output": plan()}, ValueError),
])
def test_invalid_decision_leaves_the_gate_open(lesson, kwargs, error):
    run = lesson(RESEARCH, plan())
    run.start()
    with pytest.raises(error):
        submit_decision(run.graph, run.config, actor="t", now=run.clock(), **kwargs)
    assert open_gate_payload(run.graph, run.config) is not None
    assert run.events() == []


def test_failed_stage_cannot_simply_be_approved(lesson):
    run = lesson(bad_research(), bad_research(), plan())
    run.start()
    with pytest.raises(ValueError, match="edit it or reject"):
        submit_decision(run.graph, run.config, decision="approve", actor="t", now=run.clock())
    state = submit_decision(run.graph, run.config, decision="edit", actor="t", now=run.clock(), edited_output=RESEARCH)
    assert state["completed"] == {"research": "human"}
    assert state["gate"]["gate_id"] == "lesson_plan.teacher_approval"


def test_deadline_survives_a_restart_on_postgres(lesson, lesson_task, tmp_path):
    url = need("POSTGRES_URL")
    run_id = f"restart-{tmp_path.name}-{tmp_path.stat().st_ino}"
    with PostgresSaver.from_conn_string(url) as saver:
        saver.setup()
        first = lesson(RESEARCH, plan(), saver=saver, run_id=run_id)
        first.start()
        deadline = open_gate_payload(first.graph, first.config)["gate"]["deadline"]
    # New connection, new graph object: nothing carried over in memory.
    with PostgresSaver.from_conn_string(url) as saver:
        clock = first.clock
        clock.advance(WEEK)
        graph = build_graph(lesson_task, None, saver, GateLogger(first.log), clock)
        assert open_gate_payload(graph, first.config)["gate"]["deadline"] == deadline
        assert sweep_expired(graph, [run_id], clock()) == {run_id: "held_as_draft"}
        saver.delete_thread(run_id)
