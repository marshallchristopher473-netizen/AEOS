"""Supervisor: the only node that decides what runs next.

It applies the router's rules to saved state and makes no model call, so
routing costs zero tokens and cannot be talked into skipping a check or gate.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.graph import END

from src.gates.gate_schema import GateConfig, open_gate, timeout_outcome
from src.graph.ontology import Task
from src.graph.router import decide, evaluate, next_stage, reset_from
from src.graph.state import WorkflowState

Clock = Callable[[], datetime]


class Supervisor:
    def __init__(self, task: Task, clock: Clock) -> None:
        self.task = task
        self.clock = clock

    def __call__(self, state: WorkflowState) -> dict[str, Any]:
        if state["gate_result"] is not None:
            return self._after_gate(state)
        if state["pending"] is not None:
            return self._after_stage(state)
        return self._continue(state["completed"])

    def _continue(self, completed: dict[str, str], **updates: Any) -> dict[str, Any]:
        base = {"completed": completed, "pending": None, "gate": None, "gate_result": None, "feedback": []}
        stage_id = next_stage(self.task, completed)
        if stage_id is None:
            return {**base, **updates, "next": END, "active_stage": None, "status": "completed"}
        return {**base, **updates, "next": self.task.stage(stage_id).agent, "active_stage": stage_id}

    @staticmethod
    def _stop(status: str) -> dict[str, Any]:
        return {"next": END, "status": status, "active_stage": None, "pending": None,
                "gate": None, "gate_result": None}

    def _open(self, config: GateConfig, **details: Any) -> dict[str, Any]:
        gate = open_gate(config, now=self.clock(), **details)
        return {"next": "gate", "gate": gate, "pending": None, "gate_result": None, "status": "waiting_at_gate"}

    def _after_stage(self, state: WorkflowState) -> dict[str, Any]:
        pending = state["pending"]
        assert pending is not None
        stage = self.task.stage(pending["stage"])
        output = pending["output"]
        attempts = {**state["attempts"], stage.id: state["attempts"].get(stage.id, 0) + 1}
        digests = {**state["digests"], stage.id: [*state["digests"].get(stage.id, []), pending["digest"]]}
        outputs = dict(state["outputs"])

        context = {"brief": state["brief"], "source": state["source"], **outputs}
        result = evaluate(stage, output, context)
        decision = decide(stage, result, attempts[stage.id], digests[stage.id])
        route = {
            "stage": stage.id, "attempt": attempts[stage.id], "action": decision.action,
            "reason": decision.reason, "confidence": round(result.confidence, 3),
        }
        note = f"[supervisor] {stage.id} attempt {route['attempt']}: {decision.action} ({decision.reason})"
        updates: dict[str, Any] = {
            "attempts": attempts, "digests": digests, "routes": [route], "messages": [AIMessage(note)],
        }

        if decision.action == "retry":
            target = stage.loop.back_to or stage.id
            redo = reset_from(self.task, target)
            for stage_id in redo - {stage.id}:
                # The outer loop is bounded by this stage's own counter, which is kept.
                attempts.pop(stage_id, None)
                digests.pop(stage_id, None)
            return {
                **updates, "outputs": {k: v for k, v in outputs.items() if k not in redo},
                "completed": {k: v for k, v in state["completed"].items() if k not in redo},
                "feedback": list(result.feedback), "pending": None,
                "next": self.task.stage(target).agent, "active_stage": target,
            }

        if output is not None:
            outputs[stage.id] = output
        updates["outputs"] = outputs
        if decision.action == "escalate":
            return {**updates, **self._open(self.task.escalation_gate, stage=stage.id, kind="escalation",
                                            reason=decision.reason)}
        if stage.gate.type == "human":
            return {**updates, **self._open(stage.gate, stage=stage.id, kind="stage", reason=decision.reason)}
        grade = "passed" if decision.action == "advance" else "degraded"
        return self._continue({**state["completed"], stage.id: grade}, **updates)

    def _after_gate(self, state: WorkflowState) -> dict[str, Any]:
        gate, result = state["gate"], state["gate_result"]
        assert gate is not None and result is not None
        if result["decision"] == "timeout":
            outcome = timeout_outcome(gate)
            if outcome != "reopen":
                return self._stop(outcome)
            config = self.task.escalation_gate if gate["kind"] == "escalation" else self.task.stage(gate["stage"]).gate
            assert isinstance(config, GateConfig)
            return self._open(config, stage=gate["stage"], kind=gate["kind"],
                              reason="the first reviewer did not answer in time", level=gate["level"] + 1)
        if result["decision"] == "reject":
            return self._stop("rejected")
        outputs = dict(state["outputs"])
        if result["decision"] == "edit":
            outputs[gate["stage"]] = result["edited_output"]
        return self._continue({**state["completed"], gate["stage"]: "human"}, outputs=outputs)
