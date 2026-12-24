"""Append-only log of gate decisions, one JSON object per line.

The diff contains the reviewed text. That is acceptable only while this engine
is limited to synthetic data.
"""

from __future__ import annotations

import difflib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


def output_diff(before: Any, after: Any) -> str:
    def lines(value: Any) -> list[str]:
        return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False).splitlines()

    return "\n".join(difflib.unified_diff(lines(before), lines(after), "proposed", "decided", lineterm=""))


class GateLogger:
    def __init__(self, path: Path) -> None:
        self.path = path

    def record(self, *, run_id: str, gate: dict[str, Any], result: dict[str, Any], proposed: Any) -> dict[str, Any]:
        opened = datetime.fromisoformat(gate["opened_at"])
        decided = datetime.fromisoformat(result["decided_at"])
        event = {
            # Stable id: if a crash repeats the write, readers can drop the copy.
            "event_id": f"{run_id}:{gate['gate_id']}:{gate['opened_at']}",
            "event": "gate_decision",
            "run_id": run_id,
            "gate_id": gate["gate_id"],
            "stage": gate["stage"],
            "level": gate["level"],
            "blast_radius": gate["blast_radius"],
            "decision": result["decision"],
            "actor": result["actor"],
            "decided_at": result["decided_at"],
            "wait_seconds": (decided - opened).total_seconds(),
            "timeout_behavior": gate["timeout_behavior"] if result["decision"] == "timeout" else None,
            "diff": output_diff(proposed, result["edited_output"]) if result["decision"] == "edit" else "",
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event
