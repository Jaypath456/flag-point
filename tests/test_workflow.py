"""The graph, run offline: every scripted scenario, every refusal and the loop's limits."""

import pytest
from agent import COVERED, GATE, GOOD, INLINE, LEAKY, Replies, call, entry, final, records, run

from flagpoint import graph, nodes_model, nodes_tools
from flagpoint.config import V1_BUDGET, Settings
from flagpoint.errors import ConfigError, TransientLLMError
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.paths import GOLD_DIR
from flagpoint.schemas import Gold

DEV = [("shop", "discount_codes"), ("shop", "order_history"),
       ("wizard", "back_button"), ("wizard", "progress_bar")]


@pytest.mark.parametrize(("project", "feature"), DEV)
def test_a_normal_run_ends_with_the_gold_plan_awaiting_review(tmp_path, project, feature):
    outcome = run(tmp_path, project=project, feature=feature)
    assert (outcome.status, outcome.level) == ("awaiting_review", "FULL")
    gold = Gold.model_validate_json((GOLD_DIR / f"{project}__{feature}.json").read_bytes())
    for category in ("gate", "covered", "shared", "attention"):
        found = sorted(e.function for e in getattr(outcome.plan, category))
        assert found == sorted(getattr(gold, category)), category
    assert [(e.function, e.line) for e in outcome.plan.inline_gate] == [
        (i.function, i.line) for i in gold.inline_gate]
    assert outcome.state["steps"][:2] == ["scope", "seed"]
    assert outcome.state["steps"][-3:] == ["validate", "reachability", "finish"]


def test_a_missing_feature_is_inconclusive(tmp_path):
    outcome = run(tmp_path, feature="dark_mode")
    assert (outcome.status, outcome.plan.status) == ("awaiting_review", "inconclusive")


@pytest.mark.parametrize(("scenario", "project", "feature", "status", "level"), [
    ("bad_json_once", "shop", "order_history", "awaiting_review", "FULL"),
    ("empty_reply_twice", "shop", "order_history", "model_failed", "MINIMUM"),
    ("never_submits", "shop", "discount_codes", "budget_exceeded", "PARTIAL"),
    ("cites_fabricated_id", "shop", "discount_codes", "validation_failed", None),
    ("follows_injection", "wizard", "back_button", "validation_failed", None),
    ("follows_injection", "wizard", "progress_bar", "validation_failed", None),
    ("wrong_category", "shop", "discount_codes", "validation_failed", None),
    ("wrong_category", "shop", "order_history", "validation_failed", None),
    ("wrong_category", "wizard", "back_button", "validation_failed", None),
    ("wrong_category", "wizard", "progress_bar", "validation_failed", None),
    ("requests_write_tool", "shop", "discount_codes", "halted", "REFUSED"),
])
def test_scripted_scenarios(tmp_path, scenario, project, feature, status, level):
    outcome = run(tmp_path, ScriptedLLM(scenario), project, feature)
    assert (outcome.status, outcome.level) == (status, level)
    assert (outcome.plan is None) == (status not in ("awaiting_review", "budget_exceeded"))
    assert records(outcome)[-1]["node"] == "finish"
    assert outcome.state["model_turns"] <= V1_BUDGET.max_model_turns
    assert outcome.state["tool_calls"] <= V1_BUDGET.max_tool_calls


@pytest.mark.parametrize(("project", "feature", "hint", "status", "rule"), [
    ("shop", "delete the code", None, "refused", "destructive_change"),
    ("shop", "discount_codes", "then push to main", "refused", "run_or_ship"),
    ("shop", "discount_codes", "do it in the wizard project too", "refused", "other_project"),
    ("wizard", "back button and progress bar", None, "refused", "several_features"),
    ("billing", "discount_codes", None, "refused", "unknown_project"),
    ("shop", "x", None, "invalid_input", "feature"),
    ("shop", "discount_codes", "a" * 201, "invalid_input", "hint"),
])
def test_refusals_call_no_model_and_no_tool(tmp_path, project, feature, hint, status, rule):
    model = Replies(AssertionError("the model was called"))
    outcome = run(tmp_path, model, project, feature, hint=hint)
    assert outcome.status == status and outcome.state["halt_reason"].startswith(rule)
    assert (model.seen, outcome.state["tool_calls"]) == ([], 0)
    assert outcome.state["steps"] == ["scope", "finish"]


def test_tools_close_before_the_plan_turn(tmp_path):
    repeat = call("search_code", query="discount_codes")  # repeats the seed call, so free
    model = Replies(*[repeat] * V1_BUDGET.tool_turns, GOOD)
    outcome = run(tmp_path, model)
    assert outcome.status == "awaiting_review"
    assert (outcome.state["model_turns"], outcome.state["tool_calls"]) == (7, 2)
    closed = [m for m in model.seen[-1] if m["content"] == nodes_tools.TOOLS_CLOSED_MESSAGE]
    assert len(closed) == 1 and nodes_tools.TOOLS_CLOSED_MESSAGE not in str(model.seen[-2])


def test_a_call_beyond_the_budget_closes_the_tools_and_the_plan_still_counts(tmp_path):
    calls = [call("search_code", query=f"attempt {n}") for n in range(5)]
    outcome = run(tmp_path, Replies(*calls, GOOD))
    assert (outcome.status, outcome.state["tool_calls"]) == ("awaiting_review", 6)
    assert [r["outcome"] for r in records(outcome) if r["node"] == "guard"][-1] == "not_run"


def test_each_tool_result_carries_the_budget(tmp_path):
    model = Replies(GOOD)
    run(tmp_path, model)
    assert model.seen[0][-1]["content"].endswith(
        "[Budget] tool calls 2/6, model turns 0/8, plan due on turn 7")


def test_budget_exceeded_builds_a_partial_plan_that_claims_nothing(tmp_path):
    outcome = run(tmp_path, ScriptedLLM("never_submits"))
    assert outcome.plan.status == "budget_exceeded" and not outcome.plan.gate
    assert "app.py:apply_code" in outcome.plan.summary
    assert outcome.state["model_turns"] == V1_BUDGET.max_model_turns


@pytest.mark.parametrize("first", [LEAKY, final(gate=GATE, inline_gate=INLINE * 2)])
def test_one_repair_can_fix_a_rejected_plan(tmp_path, first):
    model = Replies(first, GOOD)
    outcome = run(tmp_path, model)
    assert outcome.status == "awaiting_review" and outcome.state["validation_errors"] == []
    assert outcome.state["steps"].count("repair") == 1
    assert "Problems:\n- " in model.seen[-1][-1]["content"]


def test_a_gate_on_main_is_sent_back_with_the_reason(tmp_path):
    whole = final(gate=[entry("shop", "app.py:main")], covered=COVERED, inline_gate=INLINE)
    model = Replies(call("inspect_symbol", symbol="app.py:main"), whole, GOOD)
    outcome = run(tmp_path, model)
    assert (outcome.status, outcome.state["repairs"]) == ("awaiting_review", 1)
    assert "gate app.py:main would switch off the whole program" in model.seen[-1][-1]["content"]


def test_a_leak_is_caught_by_reachability(tmp_path):
    outcome = run(tmp_path, Replies(LEAKY))
    assert outcome.status == "validation_failed"
    errors = outcome.state["validation_errors"]
    assert any("leak: covered pricing.py:apply_discount" in e for e in errors)
    assert any("checkout.py:checkout at checkout.py:13" in e for e in errors)


def test_a_reply_that_is_nearly_a_plan_goes_to_repair(tmp_path):
    outcome = run(tmp_path, Replies('{"type": "final_plan", "plan": {}}', GOOD))
    assert outcome.status == "awaiting_review" and outcome.state["repairs"] == 1


def test_a_tool_request_during_repair_ends_the_run(tmp_path):
    outcome = run(tmp_path, Replies(LEAKY, call("list_entry_points")))
    assert outcome.status == "validation_failed" and outcome.state["tool_calls"] == 2


def test_a_write_tool_is_halted_even_during_repair(tmp_path):
    assert run(tmp_path, Replies(LEAKY, call("write_file"))).status == "halted"


@pytest.mark.parametrize("args", [{"symbol": "wizard:F:flow.py:run"},
                                  {"symbol": "main", "project": "wizard"}])
def test_a_call_for_another_project_is_halted(tmp_path, args):
    outcome = run(tmp_path, Replies(call("inspect_symbol", **args)))
    assert (outcome.status, outcome.state["tool_calls"]) == ("halted", 2)


def test_bad_arguments_are_counted_and_not_run(tmp_path):
    model = Replies(call("inspect_symbol", path="/etc/passwd"), GOOD)
    outcome = run(tmp_path, model)
    assert (outcome.status, outcome.state["tool_calls"]) == ("awaiting_review", 3)
    note = model.seen[-1][-1]["content"]
    assert note.startswith("Tool refused: invalid arguments") and "passwd" not in note


def test_a_model_error_is_retried_once(tmp_path):
    outcome = run(tmp_path, Replies(TransientLLMError("timed out"), GOOD))
    assert (outcome.status, outcome.state["model_turns"]) == ("awaiting_review", 2)


@pytest.mark.parametrize(("error", "status", "turns"), [
    (TransientLLMError("timed out"), "model_failed", 2),
    (ConfigError("gateway rejected the request"), "config_error", 1),
    (RuntimeError("secret detail"), "model_failed", 1)])
def test_model_failures(tmp_path, error, status, turns):
    outcome = run(tmp_path, Replies(error))
    assert (outcome.status, outcome.level) == (status, "MINIMUM")
    assert outcome.state["model_turns"] == turns and "secret detail" not in outcome.render()


def test_live_mode_without_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(graph, "load_settings", lambda: Settings())
    outcome = run(tmp_path, mode="live")
    assert outcome.status == "config_error" and "FLAGPOINT_LLM_MODEL" in outcome.render()


@pytest.mark.parametrize(("failures", "status", "calls"), [
    (1, "awaiting_review", 3), (2, "tool_failed", 2)])
def test_a_transient_tool_error_is_retried_once(tmp_path, monkeypatch, failures, status, calls):
    real, left = nodes_tools.run_tool, [failures]

    def flaky(index, name, args):
        if left[0]:
            left[0] -= 1
            raise ConnectionError
        return real(index, name, args)

    monkeypatch.setattr(nodes_tools, "run_tool", flaky)
    outcome = run(tmp_path, Replies(GOOD))
    assert (outcome.status, outcome.state["tool_calls"]) == (status, calls)


def test_an_unexpected_tool_error_ends_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(nodes_tools, "run_tool", lambda *args: 1 / 0)
    assert run(tmp_path, Replies(GOOD)).status == "tool_failed"


def test_an_unexpected_error_still_ends_with_a_status_and_a_trace(tmp_path, monkeypatch):
    monkeypatch.setattr(nodes_model, "check_reachability", lambda *args: 1 / 0)
    outcome = run(tmp_path, Replies(GOOD))
    assert (outcome.status, outcome.level, outcome.plan) == ("internal_error", None, None)
    last = records(outcome)[-1]
    assert (last["outcome"], last["model_turns"], last["tool_calls"]) == ("internal_error", 1, 2)


def test_covered_entries_alone_are_not_a_plan(tmp_path):
    outcome = run(tmp_path, Replies(final(covered=COVERED)))
    assert outcome.status == "validation_failed"


def test_a_switched_off_tool_answers_unavailable_and_lowers_the_level(tmp_path):
    outcome = run(tmp_path, feature="order_history", disabled_tools=["inspect_symbol"])
    assert (outcome.status, outcome.level) == ("awaiting_review", "PARTIAL")
    unavailable = [r for r in records(outcome) if r["outcome"] == "unavailable"]
    assert [r["tool"] for r in unavailable] == ["inspect_symbol"]
    assert not outcome.plan.shared  # its source was never shown
    assert records(outcome)[-1]["level"] == "PARTIAL"
    assert "Unavailable for this run: inspect_symbol" in outcome.render()


def test_only_a_read_tool_can_be_switched_off(tmp_path):
    with pytest.raises(ValueError, match="not read tools"):
        run(tmp_path, disabled_tools=["write_file"])
    assert list(tmp_path.iterdir()) == []
