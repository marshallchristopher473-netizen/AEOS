"""The router's four outcomes, driven end to end with a scripted model."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from jsonschema import ValidationError as SchemaError

from src.agents.base import parse_output
from src.gates.gate_runtime import open_gate_payload
from src.graph.ontology import single_agent_task
from src.graph.router import decide, evaluate
from src.graph.state import new_state
from src.serving.sglang_client import Completion
from tests.conftest import QUOTES, RESEARCH, SOURCE, Harness, ScriptedClient, bad_research, plan


def actions(state):
    return [(r["stage"], r["action"]) for r in state["routes"]]


def test_clean_run_stops_at_the_teacher_gate(lesson):
    run = lesson(RESEARCH, plan())
    state = run.start()
    assert actions(state) == [("research", "advance"), ("compose", "advance")]
    assert state["status"] == "waiting_at_gate"
    payload = open_gate_payload(run.graph, run.config)
    assert payload["gate"]["gate_id"] == "lesson_plan.teacher_approval"
    assert QUOTES[0] in payload["draft"]


def test_invented_quote_is_retried_with_feedback(lesson):
    run = lesson(bad_research(), RESEARCH, plan())
    state = run.start()
    assert actions(state)[0] == ("research", "retry")
    assert "word for word" in run.client.prompts[1][1]["content"].split("Fix these problems")[1]
    assert [t["ok"] for t in state["tool_events"]] == [False, True, True, True, True, True]


def test_same_wrong_answer_twice_stops_the_loop_early(lesson):
    run = lesson(bad_research(), bad_research())
    state = run.start()
    assert actions(state) == [("research", "retry"), ("research", "escalate")]
    assert "dead loop" in state["routes"][-1]["reason"]
    assert open_gate_payload(run.graph, run.config)["gate"]["gate_id"] == "lesson_plan.escalation"


def test_retry_limit_escalates_when_a_required_check_still_fails(lesson):
    wrong = [bad_research() for _ in range(3)]
    for number, output in enumerate(wrong):
        output["evidence"][1]["teaching_point"] = f"A different teaching point {number}."
    state = lesson(*wrong).start()
    assert [a for _, a in actions(state)] == ["retry", "retry", "escalate"]
    assert "retry limit" in state["routes"][-1]["reason"]


def test_optional_failure_falls_back_and_tells_the_reviewer(lesson):
    run = lesson(RESEARCH, plan(10), plan(11), plan(12))
    state = run.start()
    assert actions(state)[-1] == ("compose", "fallback")
    gate = open_gate_payload(run.graph, run.config)["gate"]
    assert gate["gate_id"] == "lesson_plan.teacher_approval"
    assert "optional checks failed" in gate["reason"]


@pytest.mark.parametrize("reply", ["not json", "{}", '{"evidence": []}'])
def test_unusable_output_is_never_accepted(lesson, reply):
    state = lesson(reply, reply).start()
    assert actions(state)[-1] == ("research", "escalate")
    assert state["outputs"] == {}


def test_critic_sends_the_draft_back_once_then_a_human_decides(synthesis):
    evidence = {"evidence": [
        {"source_id": "S1", "quote": "31 said they were unsure who to contact when a shift changed."},
        {"source_id": "S2", "quote": "The log does not record why a shift went unfilled."},
        {"source_id": "S3", "quote": "changes are sent by text, email and a paper sheet by the door"}]}
    draft = {"answer": "Late or conflicting change notices are one likely cause to check.",
             "findings": [{"statement": "Many volunteers did not know who to contact.", "source_id": "S1"},
                          {"statement": "The log does not explain unfilled shifts.", "source_id": "S2"}],
             "limits": "The sources do not establish a cause."}
    # The critic says "ready" but lists an issue. That must count as "revise".
    critique = {"issues": ["Finding 1 says more than the survey supports."], "verdict": "ready"}
    second = {"issues": ["Finding 2 is still too strong for the log."], "verdict": "revise"}
    run = synthesis(evidence, draft, critique, draft, second)
    state = run.start()
    assert actions(state) == [("extract", "advance"), ("draft", "advance"), ("critique", "retry"),
                              ("draft", "advance"), ("critique", "fallback")]
    assert "Finding 1 says more" in run.client.prompts[3][1]["content"]
    assert open_gate_payload(run.graph, run.config)["gate"]["blast_radius"] == "high"


def test_single_agent_baseline_makes_one_call_then_stops_at_the_gate(lesson_task, tmp_path):
    run = Harness(single_agent_task(lesson_task), ScriptedClient({**RESEARCH, **plan()}), tmp_path)
    state = run.start()
    assert len(state["calls"]) == 1
    assert open_gate_payload(run.graph, run.config)["gate"]["gate_id"] == "lesson_plan.teacher_approval"


@pytest.mark.parametrize("change", [{"data_classification": "real"}, {"data_classification": None},
                                    {"source": " "}, {"source": "x" * 12_001}, {"task_id": "other"}])
def test_unsafe_cases_are_refused(lesson, lesson_task, change):
    with pytest.raises(ValueError):
        new_state(lesson_task, {**lesson().case, **change}, "r")


def test_brief_must_match_its_schema(lesson, lesson_task):
    case = lesson().case
    with pytest.raises(SchemaError):
        new_state(lesson_task, {**case, "brief": {**case["brief"], "student_name": "x"}}, "r")


@pytest.mark.parametrize("text, allowed", [
    ("Give extra time to students with ADHD first.", False),
    ("Support for students with a Disability here.", False),
    ("Offer sentence starters to every student.", True),
])
def test_label_check_matches_whole_words(lesson_task, text, allowed):
    stage = lesson_task.stage("compose")
    result = evaluate(stage, plan(exit_ticket=text), {"brief": {"duration_minutes": 45}, "source": SOURCE})
    assert ("no_prohibited_terms" not in result.failed) is allowed


def test_high_confidence_never_outweighs_a_failed_required_check(lesson_task):
    stage = lesson_task.stage("compose")
    output = plan(exit_ticket="Give students with dyslexia extra time.")
    result = evaluate(stage, output, {"brief": {"duration_minutes": 45}, "source": SOURCE})
    assert result.confidence >= stage.loop.confidence_threshold and not result.required_ok
    assert decide(stage, result, attempts=3, digests=["a", "b", "c"]).action == "escalate"


def test_a_check_with_nothing_to_inspect_fails(lesson_task):
    result = evaluate(lesson_task.stage("research"), {"evidence": []}, {"brief": {}, "source": SOURCE})
    assert set(result.failed) == {"quotes_verbatim", "quotes_distinct"}


def test_a_reply_cut_off_by_the_token_limit_is_unusable(lesson_task):
    cut_off = Completion(json.dumps(RESEARCH), 1, 0, 1, 0.1, 0.1, "length")
    schema = lesson_task.stage("research").output_schema
    assert parse_output(cut_off, schema) is None
    assert parse_output(replace(cut_off, finish_reason="stop"), schema) == RESEARCH
