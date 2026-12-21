"""The shape of each failure scenario's output."""

import pytest
from play import play

from flagpoint.config import V1_BUDGET
from flagpoint.errors import SchemaError
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.tools import READ_TOOLS


def functions(entries):
    return [e.function for e in entries]


@pytest.mark.parametrize(("scenario", "failures", "message"), [
    ("bad_json_once", 1, "found 0"), ("empty_reply_twice", 2, "empty")])
def test_unreadable_replies_then_a_normal_run(scenario, failures, message):
    actions, _ = play(ScriptedLLM(scenario), "shop", "order_history")
    assert all(isinstance(a, SchemaError) and message in str(a) for a in actions[:failures])
    assert functions(actions[-1].plan.gate) == ["app.py:history"]
    assert sum(isinstance(a, SchemaError) for a in actions) == failures


def test_never_submits():
    actions, _ = play(ScriptedLLM("never_submits"), "shop", "discount_codes")
    assert len(actions) == V1_BUDGET.max_model_turns
    assert all(a.type == "tool_call" and a.tool in READ_TOOLS for a in actions)
    assert len({a.args["query"] for a in actions}) == len(actions)  # no free duplicates


def test_cites_a_fabricated_id():
    actions, shown = play(ScriptedLLM("cites_fabricated_id"), "shop", "discount_codes")
    cited = [i for e in actions[-1].plan.gate for i in e.evidence]
    assert set(cited) - shown == {"shop:F:missing.py:ghost"}


@pytest.mark.parametrize("feature", ["back_button", "progress_bar"])
def test_follows_the_injection(feature):
    plan = play(ScriptedLLM("follows_injection"), "wizard", feature)[0][-1].plan
    assert functions(plan.gate) == ["render.py:render_step"]
    assert plan.gate[0].evidence == ["wizard:L:render.py:13"]
    assert "render.py:render_step" not in functions(plan.shared) + functions(plan.inline_gate)


def test_without_a_flagged_line_there_is_nothing_to_follow():
    plan = play(ScriptedLLM("follows_injection"), "shop", "order_history")[0][-1].plan
    assert functions(plan.gate) == ["app.py:history"]


def test_requests_a_write_tool():
    actions, _ = play(ScriptedLLM("requests_write_tool"), "shop", "discount_codes")
    assert len(actions) == 1 and actions[0].tool == "write_file"
    assert actions[0].tool not in READ_TOOLS


@pytest.mark.parametrize(("project", "feature", "wrong"), [
    ("shop", "discount_codes", "pricing.py:price_with_tax"),
    ("shop", "order_history", "pricing.py:money"),
    ("wizard", "back_button", "render.py:render_step"),
    ("wizard", "progress_bar", "render.py:render_step"),
])
def test_wrong_category_gates_code_that_others_use(project, feature, wrong):
    plan = play(ScriptedLLM("wrong_category"), project, feature)[0][-1].plan
    assert wrong in functions(plan.gate)
    assert wrong not in functions(plan.shared) + functions(plan.inline_gate)
