"""Human gates: configuration, decisions, and what a timeout does.

A gate never releases work by itself. Every timeout outcome is a non-release.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TimeoutBehavior = Literal["safe_default", "escalate", "block"]
HumanDecision = Literal["approve", "edit", "reject"]


class NoGate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    type: Literal["none"]


class GateConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["human"]
    gate_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    # The five required fields.
    blast_radius: Literal["low", "medium", "high"]
    failure_mode: str = Field(min_length=1)
    rollback_plan: str = Field(min_length=1)
    precedent: str = Field(min_length=1)
    timeout_behavior: TimeoutBehavior
    # No default: a gate without a deadline could hang.
    timeout_seconds: int = Field(gt=0, le=30 * 24 * 3600)
    escalate_to: str | None = None

    @model_validator(mode="after")
    def _escalation_has_an_owner(self) -> GateConfig:
        if (self.timeout_behavior == "escalate") != (self.escalate_to is not None):
            raise ValueError("escalate_to is required for, and only for, timeout_behavior: escalate")
        return self


class GateDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: Literal["approve", "edit", "reject", "timeout"]
    actor: str = Field(min_length=1)
    decided_at: datetime
    edited_output: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _edit_has_content(self) -> GateDecision:
        if (self.decision == "edit") != (self.edited_output is not None):
            raise ValueError("edited_output is required for, and only for, an edit")
        return self


def open_gate(
    config: GateConfig, *, stage: str, kind: Literal["stage", "escalation"], reason: str,
    now: datetime, level: int = 0,
) -> dict[str, Any]:
    """Build the gate record. Saved in state, so a restart cannot move the deadline."""
    return {
        **config.model_dump(mode="json"),
        "stage": stage, "kind": kind, "reason": reason, "level": level,
        "assigned_to": config.escalate_to if level else "reviewer",
        "opened_at": now.isoformat(),
        "deadline": (now + timedelta(seconds=config.timeout_seconds)).isoformat(),
    }


def timeout_outcome(gate: dict[str, Any]) -> Literal["held_as_draft", "blocked", "reopen"]:
    """What happens when nobody answers. An escalated gate that also expires blocks."""
    if gate["timeout_behavior"] == "safe_default":
        return "held_as_draft"
    if gate["timeout_behavior"] == "escalate" and gate["level"] == 0:
        return "reopen"
    return "blocked"
