"""parse_action: what is accepted, and the error for everything else."""

import json

import pytest

from flagpoint.actions import MAX_ERROR_CHARS
from flagpoint.errors import SchemaError
from flagpoint.llm import parse_action
from flagpoint.schemas import FUNCTION_ID_FORM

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


def error_for(raw):
    with pytest.raises(SchemaError) as error:
        parse_action(raw)
    return error.value


def test_a_malformed_function_id_is_shown_with_the_form_in_words():
    error = error_for(plan(gate=[{**ENTRY, "function": "shop:app.py:history"}]))
    text = str(error)
    assert "gate.0.function: 'shop:app.py:history' is not a function ID" in text
    assert text.endswith(f"A function ID is {FUNCTION_ID_FORM}")
    assert "pattern" not in text and "\\w" not in text and error.bad_id


def test_other_errors_show_the_value_and_are_not_bad_ids():
    error = error_for(plan(confidence=1.5))
    assert "less than or equal to 1, got 1.5" in str(error) and not error.bad_id
    missing = str(error_for(plan(inline_gate=[ENTRY])))
    assert missing.endswith("inline_gate.0.line: Field required")  # there is no value to show


def test_the_error_is_bounded_and_each_value_is_clipped_and_escaped():
    text = str(error_for(json.dumps({**CALL, "tool": "\n" + "v" * 500})))
    assert "\n" not in text and "\\n" in text and "v" * 81 not in text
    many = [{**ENTRY, "function": f"shop:{'x' * 190}{n}"} for n in range(60)]
    text = str(error_for(plan(gate=many)))
    assert len(text) <= MAX_ERROR_CHARS and text.endswith(FUNCTION_ID_FORM)
    extra = json.dumps({**CALL, **{f"extra_{n}": 1 for n in range(200)}})
    assert len(str(error_for(extra))) <= MAX_ERROR_CHARS
