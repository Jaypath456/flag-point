"""parse_action: what is accepted, and the error for everything else."""

import json

import pytest

from flagpoint.actions import MAX_ERROR_CHARS
from flagpoint.errors import SchemaError
from flagpoint.llm import parse_action

CALL = {"type": "tool_call", "tool": "inspect_symbol", "args": {"symbol": "a.py:f"}}
ENTRY = {"function": "a.py:f", "reason": "r", "evidence": ["x:F:a.py:f"]}
PLAN = {"status": "conclusive", "confidence": 1, "summary": "s", "gate": [ENTRY]}


def plan(**changes):
    return json.dumps({"type": "final_plan", "plan": {**PLAN, **changes}})


@pytest.mark.parametrize("raw", [
    json.dumps(CALL),
    f"```json\n{json.dumps(CALL, indent=2)}\n```",
    f"I will look at it.\n{json.dumps(CALL)}\nThen I decide.",
    'A {brace} in prose, then ' + json.dumps(CALL),
])
def test_accepts_one_object_however_it_is_dressed(raw):
    assert parse_action(raw).tool == "inspect_symbol"


def test_a_plan_with_missing_lists_gets_empty_ones():
    action = parse_action(plan())
    assert action.plan.gate[0].function == "a.py:f" and action.plan.covered == []
    assert parse_action('{"type": "tool_call", "tool": "write_file"}').args == {}


@pytest.mark.parametrize(("raw", "message"), [
    ("", "empty"),
    ("   \n", "empty"),
    ("I am done.", "found 0"),
    ('{"type": "tool_call", "tool": "x", "args": {', "found 0"),
    (json.dumps(CALL) * 2, "found 2"),
    ('{"type": "delete_everything"}', "action"),
    ('{"tool": "x"}', "discriminator"),
    ('{"type": "tool_call"}', "tool: Field required"),
    (json.dumps({**CALL, "note": "hi"}), "note: Extra inputs"),
    (json.dumps({**CALL, "args": "a.py:f"}), "args"),
    (plan(status="budget_exceeded"), "status must be"),
    (plan(confidence=1.5), "confidence"),
    (plan(confidence="0.5"), "confidence"),
    (plan(confidence=float("nan")), "confidence"),
    (plan(gate=[{**ENTRY, "evidence": []}]), "gate.0.evidence"),
    (plan(gate=[{**ENTRY, "function": "shop:F:a.py:f"}]), "gate.0.function"),
    (plan(inline_gate=[ENTRY]), "inline_gate.0.line: Field required"),
    (plan(covered=[{**ENTRY, "line": 3}]), "covered.0.line: Extra inputs"),
    ('{"a":' * 5000, "found 0"),
])
def test_says_what_is_wrong(raw, message):
    with pytest.raises(SchemaError, match=message):
        parse_action(raw)


def test_the_error_is_bounded_and_does_not_repeat_values():
    with pytest.raises(SchemaError) as error:
        parse_action(json.dumps({**CALL, "tool": "secret-value" * 50}))
    assert "secret-value" not in str(error.value)
    with pytest.raises(SchemaError) as error:
        parse_action(json.dumps({**CALL, **{f"extra_{n}": 1 for n in range(200)}}))
    assert len(str(error.value)) <= MAX_ERROR_CHARS
