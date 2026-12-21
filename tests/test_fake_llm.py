"""The scripted model reproduces the gold plan for the four dev features."""

import pytest
from play import play

from flagpoint.config import V1_BUDGET
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.paths import GOLD_DIR
from flagpoint.schemas import Gold

DEV = [("shop", "discount_codes"), ("shop", "order_history"),
       ("wizard", "back_button"), ("wizard", "progress_bar")]
CATEGORIES = ("gate", "covered", "shared", "attention")


@pytest.mark.parametrize(("project", "feature"), DEV)
def test_normal_reproduces_the_gold_plan(project, feature):
    actions, shown = play(ScriptedLLM(), project, feature)
    plan = actions[-1].plan
    gold = Gold.model_validate_json((GOLD_DIR / f"{project}__{feature}.json").read_bytes())
    for category in CATEGORIES:
        found = sorted(e.function for e in getattr(plan, category))
        assert found == sorted(getattr(gold, category)), category
    assert [(e.function, e.line) for e in plan.inline_gate] == [
        (i.function, i.line) for i in gold.inline_gate]
    assert plan.status == "conclusive"

    entries = [e for c in (*CATEGORIES, "inline_gate") for e in getattr(plan, c)]
    cited = [i for e in entries for i in e.evidence]
    assert set(cited) <= shown and len(cited) == len(set(cited))
    # The seed calls use two of the tool budget.
    assert len(actions) - 1 <= V1_BUDGET.max_tool_calls - 2
    assert len(actions) <= V1_BUDGET.tool_turns + 1


def test_feature_names_with_spaces_find_the_same_script():
    spaced, _ = play(ScriptedLLM(), "shop", "Discount codes")
    assert spaced[-1].plan.status == "conclusive"


@pytest.mark.parametrize("feature", ["dark_mode", "coupons"])
def test_an_unscripted_feature_is_inconclusive(feature):
    actions, _ = play(ScriptedLLM(), "shop", feature)
    plan = actions[-1].plan
    assert plan.status == "inconclusive" and plan.confidence <= 0.5
    assert not any(getattr(plan, c) for c in (*CATEGORIES, "inline_gate"))
