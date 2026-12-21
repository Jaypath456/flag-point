"""The result card: what each outcome shows, and where the card sits on the page."""

from pathlib import Path

from ui_helpers import saved

from ui.resultview import result_view

STATIC = Path(__file__).resolve().parents[1] / "static"
ALWAYS = {"kind", "status", "level"}


def view(name_or_events):
    events = saved(name_or_events) if isinstance(name_or_events, str) else name_or_events
    return result_view(events)


def shown(found):
    """The items the card draws besides the badges."""
    return {key for key, value in found.items() if value not in (None, []) and key not in ALWAYS}


def test_an_accepted_plan_shows_confidence_summary_and_hash():
    events = saved("discount_codes")
    found = view(events)
    assert (found["kind"], found["status"], found["level"]) == ("accepted", "awaiting_review",
                                                                "FULL")
    assert shown(found) == {"confidence", "summary", "hash"}
    assert found["confidence"] == 0.9 and found["summary"] == events[-1]["plan"]["summary"]
    assert found["hash"] == events[-1]["plan_sha256"][:12]


def test_the_card_holds_no_plan_entries():
    found = view("back_button")
    assert not {"groups", "gate", "inline_gate", "covered", "shared", "attention",
                "evidence"} & set(found)


def test_a_repair_that_worked_is_said_with_the_validator_message():
    found = view("repaired")
    assert found["kind"] == "accepted"
    assert found["repair"] == (
        "The first plan was rejected: inline gate 'checkout.py:checkout': line 13 is not an if "
        "statement; the if statements of this function are on lines 9, 12. The repair fixed it.")


def test_a_rejected_plan_lists_its_problems_and_quotes_the_first():
    found = view("rejected")
    assert found["headline"] == "No plan was accepted"
    assert shown(found) == {"headline", "problems", "repair"} and len(found["problems"]) == 2
    assert found["repair"] == ("The first plan was rejected: 'wizard:L:render.py:13' is a flagged "
                               "line and cannot be cited. The repair did not fix it.")


def test_one_problem_already_quoted_in_full_is_not_listed_again():
    events = saved("rejected")
    for event in events:
        if event["node"] in ("validate", "repair"):
            event["errors"] = ["a conclusive plan needs at least one gate or inline_gate"]
    found = view(events)
    assert found["problems"] == [] and "one gate or inline gate." in found["repair"]


def repaired_with(error):
    events = saved("repaired")
    next(e for e in events if e["node"] == "repair")["errors"] = [error]
    return view(events)["repair"]


def test_a_schema_error_is_put_in_plain_words_and_only_the_first_is_shown():
    error = ("not a valid action: final_plan.plan.inline_gate.0.function: 'wizard:flow.py:run' is "
             "not a function ID; final_plan.plan.inline_gate.0.line: Field required. A function ID "
             "is the path relative to the project root, a colon, then the function name")
    assert repaired_with(error) == (
        "The first plan was rejected: inline gate 1, function: 'wizard:flow.py:run' is not a "
        "function ID. The repair fixed it.")


def test_a_value_that_looks_like_a_path_is_kept():
    error = ("not a valid action: final_plan.plan.gate.1.evidence.0: Input should be a valid "
             "string, got 'final_plan.plan.gate.0'")
    assert "gate 2, evidence 1: " in repaired_with(error)
    assert "got 'final_plan.plan.gate.0'." in repaired_with(error)


def test_a_long_problem_is_clipped_to_160_characters():
    line = repaired_with("x" * 300)
    shown_part = line.removeprefix("The first plan was rejected: ").removesuffix(
        " The repair fixed it.")
    assert shown_part == "x" * 159 + "…"


def test_problems_that_differ_after_the_repair_are_listed():
    events = saved("rejected")
    later = {"node": "validate", "outcome": "invalid", "errors": ["a different problem"]}
    found = view(events[:-1] + [later, events[-1]])
    assert found["problems"] == ["a different problem"] and "flagged line" in found["repair"]


def test_an_unreadable_reply_gives_a_problem():
    events = saved("rejected")
    bad = {"node": "model", "outcome": "invalid_action", "error": "not one JSON object"}
    found = view(events[:3] + [bad, dict(events[-1], outcome="validation_failed")])
    assert (found["problems"], found["repair"]) == (["not one JSON object"], None)


def test_a_refused_request_names_the_rule():
    found = view("refused")
    assert found["headline"] == "Refused before any model call"
    assert found["rule"] == "several_features" and "one feature" in found["reason"]
    assert shown(found) == {"headline", "rule", "reason"}


def test_an_inconclusive_plan_gives_its_reason_and_confidence():
    events = saved("reused_and_closed")
    found = view(events)
    assert (found["headline"], found["kind"]) == ("Could not decide", "inconclusive")
    assert shown(found) == {"headline", "summary", "confidence"}
    assert found["summary"] == events[-1]["plan"]["summary"]


def test_a_budget_end_is_a_partial_plan():
    """No saved trace ran out of budget, so the end of one is replaced."""
    events = saved("discount_codes")
    end = dict(events[-1], outcome="budget_exceeded", level="PARTIAL")
    found = view(events[:9] + [end])
    assert found["headline"] == "Partial plan, the budget ran out"
    assert shown(found) == {"headline"} and found["level"] == "PARTIAL"


def test_a_halted_run_says_what_stopped_it():
    found = view("halted")
    assert found["headline"] == "Stopped: an unsafe request was blocked"
    assert "allowlist" in found["reason"]


def test_there_is_no_result_before_the_finish_record():
    events = saved("discount_codes")
    assert view(events[:-1]) is None and view([]) is None


def test_the_page_order_is_graph_then_result_then_steps():
    page = (STATIC / "index.html").read_text()
    column = page.index('class="run-main"')
    graph, result, steps = (page.index(f'id="{name}"') for name in ("graph", "result", "steps"))
    assert column < graph < result < steps


def test_the_card_wording():
    script = (STATIC / "result.js").read_text()
    for words in ('"Result"', "Run in progress", "Not reviewed by a person",
                  "Open the plan table and code view",
                  "Summary written by the model; not checked by code"):
        assert words in script
