"""Answer or expire a paused gate.

LangGraph pauses forever by design, so expiry needs something to run it:
call `sweep_expired` on a schedule. If the sweep never runs, the work stays
unreleased. A late answer is refused and treated as a timeout.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from jsonschema import Draft202012Validator
from langgraph.types import Command

from src.gates.gate_schema import GateDecision, HumanDecision


class NoOpenGate(RuntimeError):
    """The run is not waiting at a gate."""


def open_gate_payload(graph: Any, config: dict[str, Any]) -> dict[str, Any] | None:
    interrupts = graph.get_state(config).interrupts
    return interrupts[0].value if interrupts else None


def _expired(payload: dict[str, Any], now: datetime) -> bool:
    return now >= datetime.fromisoformat(payload["gate"]["deadline"])


def _resume(graph: Any, config: dict[str, Any], decision: GateDecision) -> dict[str, Any]:
    return graph.invoke(Command(resume=decision.model_dump(mode="json")), config)


def submit_decision(
    graph: Any, config: dict[str, Any], *, decision: HumanDecision, actor: str,
    now: datetime, edited_output: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a human decision, then resume. Invalid input leaves the gate open."""
    payload = open_gate_payload(graph, config)
    if payload is None:
        raise NoOpenGate("this run is not waiting for a decision")
    if _expired(payload, now):
        return _resume(graph, config, GateDecision(decision="timeout", actor="system", decided_at=now))
    if decision not in ("approve", "edit", "reject"):
        raise ValueError(f"not a human decision: {decision!r}")
    if decision == "approve" and payload["gate"]["kind"] == "escalation":
        raise ValueError("an escalated stage failed its checks: edit it or reject the run")
    if edited_output is not None:
        Draft202012Validator(payload["output_schema"]).validate(edited_output)
    parsed = GateDecision(decision=decision, actor=actor, decided_at=now, edited_output=edited_output)
    return _resume(graph, config, parsed)


def sweep_expired(graph: Any, run_ids: Iterable[str], now: datetime) -> dict[str, str]:
    """Resolve every expired gate. Returns run id -> resulting status."""
    resolved: dict[str, str] = {}
    for run_id in run_ids:
        config = {"configurable": {"thread_id": run_id}}
        payload = open_gate_payload(graph, config)
        if payload is not None and _expired(payload, now):
            decision = GateDecision(decision="timeout", actor="system", decided_at=now)
            resolved[run_id] = _resume(graph, config, decision)["status"]
    return resolved
