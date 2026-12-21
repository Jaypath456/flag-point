"""The model's two possible replies, and the gate plan (docs/plan.md section 3)."""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator

from flagpoint.schemas.base import Contract

FunctionId = Annotated[str, Field(pattern=r"^[\w/-]+\.py:\w+(\.\w+)*$", max_length=200)]
# The pattern in words, for the prompt and for every message that rejects an ID.
FUNCTION_ID_FORM = ("the path relative to the project root, a colon, then the function name "
                    "(Class.method for a method), never the project name, such as "
                    "handlers.py:save_item")
EvidenceIds = Annotated[list[str], Field(min_length=1, max_length=10)]


class Entry(Contract):
    function: FunctionId
    reason: str = Field(min_length=1, max_length=300)
    evidence: EvidenceIds


class InlineEntry(Entry):
    line: int = Field(ge=1)  # the `if` statement the flag check goes on


class GatePlan(Contract):
    # "budget_exceeded" is only for a partial plan built by code.
    status: Literal["conclusive", "inconclusive", "budget_exceeded"]
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str = Field(min_length=1, max_length=600)
    gate: list[Entry] = []
    inline_gate: list[InlineEntry] = []
    covered: list[Entry] = []
    shared: list[Entry] = []
    attention: list[Entry] = []


def plan_sha256(plan: GatePlan) -> str:
    """SHA-256 of the plan's canonical JSON (sorted keys, compact separators)."""
    canonical = json.dumps(plan.model_dump(mode="json"), sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ToolCallAction(Contract):
    type: Literal["tool_call"]
    tool: str = Field(min_length=1, max_length=64)
    args: dict[str, Any] = {}


class FinalPlanAction(Contract):
    type: Literal["final_plan"]
    plan: GatePlan

    @field_validator("plan")
    @classmethod
    def _status_the_model_may_use(cls, plan: GatePlan) -> GatePlan:
        if plan.status == "budget_exceeded":
            raise ValueError('status must be "conclusive" or "inconclusive"')
        return plan


ModelAction = Annotated[ToolCallAction | FinalPlanAction, Field(discriminator="type")]
