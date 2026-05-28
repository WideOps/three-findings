"""
The audit trail.

In the talk, the lesson from the third production fire was: a correct answer
you can't audit is operationally worse than a slightly wrong answer you can.
So the reasoning trace is a first-class citizen here, not an afterthought.

Every tool call records a step: what it did, the query (if any), whether it
succeeded, and a short note. Findings carry their trace when posted to Slack,
so a human can see exactly how the agent reached its conclusion — including
the queries that failed and were retried.

This implementation is process-local and in-memory, which is fine for a single
agent run. For production (many agents, long-lived), persist steps to BigQuery
or Cloud Logging keyed by a run_id. See ARCHITECTURE.md.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from typing import Literal, Optional

StepStatus = Literal["success", "retry", "failed"]


@dataclass
class Step:
    n: int
    action: str
    status: StepStatus
    note: str = ""
    query: Optional[str] = None
    ts: float = field(default_factory=time.time)


@dataclass
class Trace:
    steps: list[Step] = field(default_factory=list)

    def record(
        self,
        action: str,
        status: StepStatus = "success",
        note: str = "",
        query: Optional[str] = None,
    ) -> Step:
        step = Step(n=len(self.steps) + 1, action=action, status=status, note=note, query=query)
        self.steps.append(step)
        return step

    def as_markdown(self) -> str:
        """Render the trace the way it appears under a finding."""
        icon = {"success": "✅", "retry": "⚠️", "failed": "❌"}
        lines = []
        for s in self.steps:
            line = f"{s.n}. {icon[s.status]} {s.action}"
            if s.note:
                line += f" — {s.note}"
            lines.append(line)
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {"steps": [asdict(s) for s in self.steps]}


# A single process-local trace for the scaffold's single agent run.
_TRACE = Trace()


def get_trace() -> Trace:
    return _TRACE


def reset_trace() -> None:
    global _TRACE
    _TRACE = Trace()
