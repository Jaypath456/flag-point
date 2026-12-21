"""Service levels (docs/plan.md section 10) and the printed result of a run."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from flagpoint.schemas import GatePlan, plan_sha256

# Statuses not listed (invalid_input, validation_failed, internal_error) have no level:
# they are input or engineering errors, not degraded service.
SERVICE_LEVELS = {
    "awaiting_review": "FULL", "budget_exceeded": "PARTIAL", "model_failed": "MINIMUM",
    "tool_failed": "MINIMUM", "config_error": "MINIMUM", "refused": "REFUSED",
    "halted": "REFUSED",
}


def service_level(status: str, disabled_tools: list[str] = []) -> str | None:
    """A plan drafted while a read tool was switched off is PARTIAL, not FULL."""
    if status == "awaiting_review" and disabled_tools:
        return "PARTIAL"
    return SERVICE_LEVELS.get(status)


def _plan_lines(plan: GatePlan) -> list[str]:
    lines = [f"Plan (not reviewed): {plan.status}, confidence {plan.confidence:g}",
             f"Summary: {plan.summary}"]
    for category in ("gate", "inline_gate", "covered", "shared", "attention"):
        for entry in getattr(plan, category):
            at = f" line {entry.line}" if category == "inline_gate" else ""
            lines.append(f"  {category:<12}{entry.function}{at}  [{', '.join(entry.evidence)}]")
    return [*lines, f"Plan SHA-256: {plan_sha256(plan)}"]


@dataclass(frozen=True)
class Outcome:
    state: dict[str, Any]
    trace_path: Path

    @property
    def status(self) -> str:
        return self.state["status"]

    @property
    def level(self) -> str | None:
        return service_level(self.status, self.state["disabled_tools"])

    @property
    def plan(self) -> GatePlan | None:
        """Only an accepted or a code-built partial plan is ever exposed."""
        return self.state["draft"]

    def render(self) -> str:
        lines = [f"Status: {self.status}"]
        if self.level:
            lines.append(f"Service level: {self.level}")
        if self.state["halt_reason"]:
            lines.append(self.state["halt_reason"])
        if self.state["disabled_tools"]:
            lines.append(f"Unavailable for this run: {', '.join(self.state['disabled_tools'])}")
        if self.status == "validation_failed":
            lines += [f"  - {error}" for error in self.state["validation_errors"]]
        if self.plan:
            lines += _plan_lines(self.plan)
        lines += [f"Used: {self.state['model_turns']} model turns, "
                  f"{self.state['tool_calls']} tool calls", f"Trace: {self.trace_path}"]
        return "\n".join(lines)
