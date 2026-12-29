"""Build the graph: every agent and gate returns to the supervisor."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.agents import composer, critic, researcher
from src.agents.base import StageRequest
from src.gates.gate_logger import GateLogger
from src.graph.ontology import Task
from src.graph.router import recursion_backstop
from src.graph.state import WorkflowState, stage_inputs
from src.graph.supervisor import Clock, Supervisor
from src.serving.sglang_client import LLMClient

AGENTS = {"researcher": researcher.run, "composer": composer.run, "critic": critic.run}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _agent_node(name: str, task: Task, client: LLMClient) -> Callable[[WorkflowState], dict[str, Any]]:
    def node(state: WorkflowState) -> dict[str, Any]:
        stage_id = state["active_stage"]
        assert stage_id is not None
        result = AGENTS[name](
            StageRequest(
                task=task, stage=task.stage(stage_id), inputs=stage_inputs(task, stage_id, state),
                history=state["messages"], feedback=state["feedback"],
                attempt=state["attempts"].get(stage_id, 0) + 1,
            ),
            client,
        )
        return {
            "pending": {"stage": stage_id, "output": result.output, "digest": result.digest},
            "calls": [result.call], "tool_events": result.tool_events,
        }

    return node


def _gate_node(task: Task, logger: GateLogger) -> Callable[[WorkflowState], dict[str, Any]]:
    def node(state: WorkflowState) -> dict[str, Any]:
        gate = state["gate"]
        assert gate is not None
        proposed = state["outputs"].get(gate["stage"])
        # On resume LangGraph reruns this node from the top, so nothing with a
        # side effect may come before interrupt().
        result = interrupt({
            "run_id": state["run_id"], "gate": gate, "proposed": proposed,
            "output_schema": task.stage(gate["stage"]).output_schema,
            "draft": composer.render_artifact(task, state["outputs"]),
        })
        logger.record(run_id=state["run_id"], gate=gate, result=result, proposed=proposed)
        return {"gate_result": result}

    return node


def build_graph(
    task: Task, client: LLMClient, checkpointer: BaseCheckpointSaver, logger: GateLogger, clock: Clock = utc_now
) -> Any:
    """`checkpointer` has no default: a run that cannot be resumed must not start."""
    if checkpointer is None:
        raise ValueError("a checkpointer is required")
    agents = sorted({stage.agent for stage in task.stages})
    graph = StateGraph(WorkflowState)
    graph.add_node("supervisor", Supervisor(task, clock))
    graph.add_node("gate", _gate_node(task, logger))
    graph.add_edge(START, "supervisor")
    graph.add_edge("gate", "supervisor")
    for name in agents:
        graph.add_node(name, _agent_node(name, task, client))
        graph.add_edge(name, "supervisor")
    graph.add_conditional_edges("supervisor", lambda s: s["next"], [*agents, "gate", END])
    compiled = graph.compile(checkpointer=checkpointer)
    return compiled.with_config(recursion_limit=recursion_backstop(task))
