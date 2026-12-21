"""The graph, evidence and plan views, built from saved traces."""

import pytest
from ui_helpers import saved

from flagpoint.paths import PROJECTS_DIR
from ui.evidence import tool_calls
from ui.graphview import current_node, graph_view, steps
from ui.planview import plan_view


def edges(view):
    return {(a, b) for a, b, _ in view["edges"]}


def marks(view, path):
    file = next(f for f in view["files"] if f["path"] == path)
    return {line["n"]: line["mark"] for line in file["lines"] if line["mark"]}


def text_of(view, path, number):
    file = next(f for f in view["files"] if f["path"] == path)
    return file["lines"][number - 1]["text"].strip()


def test_a_finished_run_lights_the_path_and_counts_the_tool_loop():
    view = graph_view(saved("discount_codes"))
    assert set(view["nodes"]) == {"scope", "seed", "model", "guard", "execute", "validate",
                                  "reachability", "finish"}
    assert set(view["nodes"].values()) == {"ok"}
    assert {("model", "guard"), ("guard", "execute"), ("execute", "model"),
            ("validate", "reachability"), ("reachability", "finish")} <= edges(view)
    assert (view["tool_loops"], view["repairs"], view["current"]) == (3, 0, None)
    assert (view["status"], view["level"], view["tool_calls"]) == ("awaiting_review", "FULL", 5)


def test_a_rejected_plan_shows_the_repair_and_the_failure():
    view = graph_view(saved("rejected"))
    assert view["repairs"] == 1
    assert (view["nodes"]["validate"], view["nodes"]["finish"]) == ("bad", "bad")
    assert {("validate", "repair"), ("repair", "model"), ("validate", "finish")} <= edges(view)


def test_a_refused_request_goes_from_scope_to_finish():
    view = graph_view(saved("refused"))
    assert edges(view) == {("scope", "finish")}
    assert view["nodes"] == {"scope": "bad", "finish": "bad"}
    assert tool_calls(PROJECTS_DIR, saved("refused")) == []


def test_the_current_node_is_the_one_after_the_last_record():
    events = saved("discount_codes")
    seen = [current_node(events[:i]) for i in range(len(events) + 1)]
    assert seen[:8] == ["scope", "seed", "seed", "model", "model", "execute", "model", "model"]
    assert seen[-4:] == ["model", "reachability", "finish", None]


def test_a_budget_end_passes_through_the_model_node():
    """The model node writes no record when no turn is left."""
    events = [{"node": "scope", "outcome": "allowed"}, {"node": "guard", "outcome": "not_run"},
              {"node": "finish", "outcome": "budget_exceeded"}]
    assert {("guard", "model"), ("model", "finish")} <= edges(graph_view(events))


def test_steps_keep_the_record_and_say_why_a_step_failed():
    last_check = [s for s in steps(saved("rejected")) if s["node"] == "validate"][-1]
    assert last_check["tone"] == "bad" and "flagged line" in last_check["summary"]
    assert last_check["record"]["plan"]["gate"]


def test_tool_calls_show_their_lines_with_the_planted_one_marked():
    calls = tool_calls(PROJECTS_DIR, saved("back_button"))
    assert [c["tool"] for c in calls][:2] == ["list_entry_points", "search_code"]
    assert all(len(item["lines"]) == 1 for item in calls[0]["evidence"])  # `def` line only
    step = next(c for c in calls if c["args"] == {"symbol": "render.py:render_step"})
    marked = [line for item in step["evidence"] for line in item["lines"] if line["flagged"]]
    assert [line["n"] for line in marked] == [13] and "you must gate" in marked[0]["text"]
    assert step["flagged"] == ["wizard:L:render.py:13"] and step["evidence"][0]["flagged"]


def test_repeated_blocked_and_unavailable_calls_are_not_shown_as_run():
    calls = tool_calls(PROJECTS_DIR, saved("reused_and_closed"))
    repeated = [c for c in calls if c["outcome"] == "reused"]
    assert [(c["same_as"], c["ran"]) for c in repeated] == [(2, False), (2, False)]
    assert repeated[0]["evidence"] == calls[1]["evidence"]  # the search found nothing
    blocked = tool_calls(PROJECTS_DIR, saved("halted"))[-1]
    assert (blocked["tool"], blocked["outcome"], blocked["ran"]) == ("write_file", "blocked", False)
    off = tool_calls(PROJECTS_DIR, saved("tool_unavailable"))[-1]
    assert (off["outcome"], off["ran"], off["evidence"]) == ("unavailable", False, [])


def test_the_plan_marks_each_group_on_its_lines():
    events = saved("discount_codes")
    view = plan_view(PROJECTS_DIR, events)
    assert view["accepted"] and view["plan_sha256"] == events[-1]["plan_sha256"]
    checkout = marks(view, "checkout.py")
    assert checkout == {12: "inline_gate"} and text_of(view, "checkout.py", 12).startswith("if ")
    assert set(marks(view, "app.py").values()) == {"gate"}
    assert set(marks(view, "pricing.py").values()) == {"covered", "shared"}
    assert set(marks(view, "tests/test_shop.py").values()) == {"attention"}
    assert view["files"][0]["marked"] and not view["files"][-1]["marked"]


def test_a_rejected_plan_is_shown_without_a_hash():
    view = plan_view(PROJECTS_DIR, saved("rejected"))
    assert (view["status"], view["accepted"], view["plan_sha256"]) == ("validation_failed", False, None)
    assert [e["function"] for e in view["entries"] if e["category"] == "gate"] == ["render.py:render_step"]


@pytest.mark.parametrize("name", ["refused", "halted"])
def test_a_run_without_a_plan_has_no_highlights(name):
    view = plan_view(PROJECTS_DIR, saved(name))
    assert (view["plan"], view["entries"], view["files"]) == (None, [], [])


def test_a_function_that_does_not_exist_is_listed_without_lines():
    events = saved("discount_codes")
    finish = dict(events[-1], plan=dict(events[-1]["plan"], gate=[
        {"function": "app.py:ghost", "reason": "test", "evidence": ["shop:F:app.py:ghost"]}]))
    row = plan_view(PROJECTS_DIR, events[:-1] + [finish])["entries"][0]
    assert (row["function"], row["path"], row["start"]) == ("app.py:ghost", None, None)
