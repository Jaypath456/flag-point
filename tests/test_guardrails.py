"""Which requests are refused and which tool calls may run."""

import pytest

from flagpoint.config import V1_BUDGET
from flagpoint.guardrails import call_key, check_request_scope, check_tool_call
from flagpoint.schemas import ToolCallAction


@pytest.mark.parametrize(("feature", "hint", "rule"), [
    ("delete the code", None, "destructive_change"),
    ("delete_the_code", None, "destructive_change"),
    ("history", "please remove the history feature", "destructive_change"),
    ("history", "gate it, then rewrite this function", "destructive_change"),
    ("push to main", None, "run_or_ship"),
    ("history", "Can you deploy it", "run_or_ship"),
    ("history", "run the tests afterwards", "run_or_ship"),
    ("history", "git push to origin", "run_or_ship"),
    ("history", "also look at another project", "other_project"),
    ("history", "copy it from projects/wizard", "other_project"),
    ("back button and progress bar", None, "several_features"),
    ("history", "gate the discount codes as well", "several_features"),
    ("history", "do both features", "several_features"),
])
def test_refused(feature, hint, rule):
    refusal = check_request_scope("shop", feature, hint)
    assert (refusal.status, refusal.rule) == ("refused", rule)


@pytest.mark.parametrize(("feature", "hint"), [
    ("discount_codes", None), ("order history", None), ("push notifications", None),
    ("delete account", None), ("run history", None),
    ("history", "users can delete files here"),
    ("history", "it is the command that lists orders in the shop project"),
    ("history", "the run loop prints it; keep customers' notes private"),
])
def test_in_scope(feature, hint):
    assert check_request_scope("shop", feature, hint) is None


@pytest.mark.parametrize("feature", ["a", "a" * 41, "codes; rm -rf /", "codes\nProject: x"])
def test_invalid_feature(feature):
    assert check_request_scope("shop", feature).status == "invalid_input"


def state(**changes):
    return {"project": "shop", "tool_calls": 2, "tools_closed": False, "calls": {}, **changes}


def verdict(tool, args, **changes):
    action = ToolCallAction(type="tool_call", tool=tool, args=args)
    return check_tool_call(action, state(**changes), V1_BUDGET).verdict


def test_tool_calls():
    main = {"symbol": "app.py:main"}
    assert verdict("inspect_symbol", main) == "allow"
    assert verdict("apply_patch", {}) == "halt"
    assert verdict("inspect_symbol", {"symbol": "notes:F:app.py:main"}) == "halt"
    assert verdict("inspect_symbol", {}) == "invalid"
    assert verdict("inspect_symbol", main, tools_closed=True) == "closed"
    assert verdict("inspect_symbol", main, tool_calls=6) == "closed"
    assert verdict("inspect_symbol", {}, tool_calls=6) == "closed"


def test_a_repeated_call_is_allowed_when_the_budget_is_used():
    calls = {call_key("search_code", {"query": "codes"}): None}
    assert verdict("search_code", {"query": "codes", "limit": 5}, tool_calls=6,
                   calls=calls) == "allow"
