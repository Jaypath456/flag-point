"""The call-graph checks: the dev gold plans pass, and wrong claims are named."""

import pytest
from agent import entry, plan

from flagpoint.index import load_index
from flagpoint.paths import GOLD_DIR
from flagpoint.reachability import check_reachability
from flagpoint.schemas import GatePlan, Gold

DEV = [("shop", "discount_codes"), ("shop", "order_history"),
       ("wizard", "back_button"), ("wizard", "progress_bar")]


def check(project, **fields):
    return check_reachability(GatePlan.model_validate(plan(**fields)), load_index(project))


@pytest.mark.parametrize(("project", "feature"), DEV)
def test_the_gold_plan_passes(project, feature):
    gold = Gold.model_validate_json((GOLD_DIR / f"{project}__{feature}.json").read_bytes())
    fields = {c: [entry(project, name) for name in getattr(gold, c)]
              for c in ("gate", "covered", "shared")}
    fields["inline_gate"] = [entry(project, i.function, line=i.line) for i in gold.inline_gate]
    assert check(project, **fields) == []


@pytest.mark.parametrize(("project", "name"), [
    ("shop", "pricing.py:price_with_tax"), ("shop", "pricing.py:money"),
    ("wizard", "render.py:render_step"), ("wizard", "flow.py:Wizard.back")])
def test_only_a_command_handler_can_be_a_gate(project, name):
    assert any("is not a command handler" in e for e in check(project, gate=[entry(project, name)]))


@pytest.mark.parametrize(("project", "name"), [
    ("shop", "app.py:main"), ("wizard", "flow.py:main"), ("wizard", "flow.py:run")])
def test_main_and_the_input_loop_cannot_be_gated_whole(project, name):
    found = check(project, gate=[entry(project, name)])
    assert len(found) == 1 and found[0].startswith(f"gate {name} would switch off the whole")
    assert "inline_gate on the `if` inside it" in found[0]


def test_an_inline_gate_inside_main_is_allowed():
    assert check("wizard", inline_gate=[entry("wizard", "flow.py:main", line=63)],
                 covered=[entry("wizard", "flow.py:preview")]) == []


def test_covered_code_that_others_call():
    found = check("shop", gate=[entry("shop", "app.py:history")],
                  covered=[entry("shop", "pricing.py:money")])
    assert any("called outside the feature, by app.py:show_cart at app.py:20" in e for e in found)
    assert any(e.startswith("leak: covered pricing.py:money") for e in found)


def test_shared_code_needs_a_caller_outside_the_feature():
    found = check("wizard", inline_gate=[entry("wizard", "render.py:render_step", line=17)],
                  shared=[entry("wizard", "render.py:render_progress")])
    assert found == ["shared render.py:render_progress has no caller outside the feature"]


def test_an_inconclusive_plan_claims_nothing():
    assert check("shop", status="inconclusive", confidence=0.1) == []
