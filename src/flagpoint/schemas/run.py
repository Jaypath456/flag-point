"""The human decision and the state of one run."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Self, TypedDict

from pydantic import AwareDatetime, Field, field_validator, model_validator

from flagpoint.schemas.base import Contract, Sha256
from flagpoint.schemas.evidence import Evidence
from flagpoint.schemas.plan import GatePlan


class ApprovalRecord(Contract):
    """One human decision on one exact plan, bound by its SHA-256."""

    run_id: str = Field(min_length=1)
    decision: Literal["approve", "reject"]
    plan_sha256: Sha256
    reviewer: str = Field(min_length=1)
    decided_at: AwareDatetime
    reason: str | None = None

    @field_validator("decided_at")
    @classmethod
    def _to_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def _reject_needs_a_reason(self) -> Self:
        if self.decision == "reject" and not (self.reason or "").strip():
            raise ValueError("a rejection needs a reason")
        return self


class RunState(TypedDict):
    """Graph state for one run."""

    run_id: str
    project: str
    feature: str
    hint: str | None
    mode: Literal["offline", "live"]
    agent_version: str
    messages: list[dict[str, Any]]
    evidence_ledger: dict[str, Evidence]  # by evidence ID
    model_turns: int
    tool_calls: int
    draft: GatePlan | None
    validation_errors: list[str]
    status: str
    halt_reason: str | None
    approval: ApprovalRecord | None
    steps: list[str]
