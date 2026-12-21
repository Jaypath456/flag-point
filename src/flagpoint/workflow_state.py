"""What one run carries from node to node, and what the nodes share."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from flagpoint.config import AgentBudget
from flagpoint.index import ProjectIndex
from flagpoint.schemas import FinalPlanAction, RunState, ToolCallAction, ToolResult
from flagpoint.trace import TraceWriter


class Model(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> str: ...


class WorkflowState(RunState):
    action: ToolCallAction | FinalPlanAction | None
    route: str  # the next node, always set by code
    calls: dict[str, ToolResult]  # finished tool calls, so a repeat is not run again
    model_retry: int
    repairs: int
    empty_replies: int  # consecutive empty model replies
    tools_closed: bool
    disabled_tools: list[str]  # read tools switched off for this run


@dataclass
class Context:
    budget: AgentBudget
    trace: TraceWriter
    connect: Callable[[], Model]  # called once, before the first model turn
    index: ProjectIndex | None = None  # loaded once the project is accepted
    llm: Model | None = None
    latest: WorkflowState | None = None  # kept for the record if a node raises


def stop(status: str, reason: str) -> dict[str, Any]:
    """End the run here with `status`."""
    return {"status": status, "halt_reason": reason, "route": "finish"}
