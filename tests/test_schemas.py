"""The plan hash, the approval record and the run state."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from flagpoint.schemas import ApprovalRecord, Entry, GatePlan, RunState, plan_sha256

ENTRY = Entry(function="a.py:f", reason="r", evidence=["x:F:a.py:f"])
PLAN = GatePlan(status="conclusive", confidence=0.5, summary="s", gate=[ENTRY])
WHEN = datetime(2026, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=2)))


def approval(**changes):
    values = {"run_id": "r1", "decision": "approve", "plan_sha256": plan_sha256(PLAN),
              "reviewer": "sam", "decided_at": WHEN}
    return ApprovalRecord(**{**values, **changes})


def test_the_plan_hash_follows_the_content():
    same = GatePlan(summary="s", confidence=0.5, status="conclusive", gate=[ENTRY])
    assert plan_sha256(same) == plan_sha256(PLAN)
    assert plan_sha256(PLAN.model_copy(update={"confidence": 0.6})) != plan_sha256(PLAN)
    assert plan_sha256(PLAN.model_copy(update={"gate": []})) != plan_sha256(PLAN)
    assert len(plan_sha256(PLAN)) == 64


def test_contracts_are_frozen_and_reject_unknown_keys():
    with pytest.raises(ValidationError):
        PLAN.status = "inconclusive"
    with pytest.raises(ValidationError):
        GatePlan(status="conclusive", confidence=0.5, summary="s", extra=1)


def test_approval_times_are_kept_in_utc():
    assert approval().decided_at.hour == 10


@pytest.mark.parametrize("changes", [
    {"decision": "maybe"}, {"reviewer": ""}, {"plan_sha256": "abc"},
    {"decided_at": datetime(2026, 1, 1)}, {"decision": "reject"},
    {"decision": "reject", "reason": "  "},
])
def test_bad_approvals_are_refused(changes):
    with pytest.raises(ValidationError):
        approval(**changes)


def test_a_rejection_with_a_reason_is_accepted():
    assert approval(decision="reject", reason="gates shared code").decision == "reject"


def test_the_run_state_keys():
    assert {"run_id", "project", "feature", "messages", "evidence_ledger", "model_turns",
            "tool_calls", "draft", "status", "approval"} <= set(RunState.__annotations__)
