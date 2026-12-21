"""The result card's view model, one saved trace per outcome."""

from ui_helpers import saved

from flagpoint.paths import PROJECTS_DIR
from ui.resultview import result_view


def view(name_or_events):
    events = saved(name_or_events) if isinstance(name_or_events, str) else name_or_events
    return result_view(PROJECTS_DIR, events)


def functions(found):
    return {g["category"]: [e["function"] for e in g["entries"]] for g in found["groups"]}


def planned(plan):
    return {c: [e["function"] for e in plan[c]]
            for c in ("gate", "inline_gate", "covered", "shared", "attention")}


def test_an_accepted_plan_says_where_the_flag_goes():
    events = saved("discount_codes")
    found = view(events)
    assert (found["heading"], found["kind"]) == ("Where the flag goes", "accepted")
    assert (found["status"], found["level"], found["confidence"]) == ("awaiting_review", "FULL", 0.9)
    assert found["hash"] == events[-1]["plan_sha256"][:12] and found["repair"] is None
    assert functions(found) == planned(events[-1]["plan"])  # nothing added or removed
    inline = next(g for g in found["groups"] if g["category"] == "inline_gate")["entries"][0]
    assert (inline["line"], inline["source"]) == (12, "if cart.code:")
    assert inline["evidence"] == ["shop:F:checkout.py:checkout"] and inline["reason"]


def test_an_empty_group_stays_in_the_card():
    found = view("back_button")
    gate = found["groups"][0]
    assert (gate["title"], gate["entries"]) == ("Gate", [])
    assert [g["title"] for g in found["groups"]] == ["Gate", "Inline gate", "Covered", "Shared",
                                                     "Attention"]
    assert found["groups"][1]["entries"][0]["source"] == 'if choice == "b":'


def test_a_repair_that_worked_is_said_with_the_validator_message():
    events = saved("repaired")
    found = view(events)
    assert found["kind"] == "accepted"
    assert found["repair"] == (
        "The first plan was rejected: inline_gate 'checkout.py:checkout': line 13 is not an `if` "
        "statement; the `if` statements of this function are on lines 9, 12. The repair fixed it.")
    assert functions(found) == planned(events[-1]["plan"]) and found["problems"] == []


def test_a_rejected_plan_is_shown_as_not_accepted_with_its_problems():
    events = saved("rejected")
    found = view(events)
    assert (found["heading"], found["accepted"], found["hash"]) == ("No plan was accepted", False, None)
    assert "flagged line" in found["problems"][0] and len(found["problems"]) == 2
    assert found["repair"].endswith("The repair did not fix it.")
    last = [e["plan"] for e in events if e["node"] == "validate"][-1]
    assert functions(found) == planned(last)


def test_an_unreadable_reply_gives_a_problem_and_no_plan():
    events = saved("rejected")
    bad = {"node": "model", "outcome": "invalid_action", "error": "not one JSON object"}
    end = dict(events[-1], outcome="validation_failed")
    found = view(events[:3] + [bad, end])
    assert (found["problems"], found["groups"], found["repair"]) == (["not one JSON object"], [], None)


def test_a_refused_request_names_the_rule():
    found = view("refused")
    assert found["heading"] == "Refused before any model call"
    assert found["rule"] == "several_features" and "one feature" in found["reason"]
    assert (found["groups"], found["confidence"]) == ([], None)


def test_an_inconclusive_plan_gives_its_reason_and_confidence():
    events = saved("reused_and_closed")
    found = view(events)
    assert (found["heading"], found["kind"]) == ("Could not decide", "inconclusive")
    assert found["summary"] == events[-1]["plan"]["summary"]
    assert found["confidence"] == events[-1]["plan"]["confidence"] and found["groups"] == []


def test_a_budget_end_is_a_partial_plan():
    """No saved trace ran out of budget, so the end of one is replaced."""
    events = saved("discount_codes")
    plan = {"status": "budget_exceeded", "confidence": 0.0, "summary": "Stopped early.",
            "gate": [], "inline_gate": [], "covered": [], "shared": [], "attention": []}
    end = dict(events[-1], outcome="budget_exceeded", level="PARTIAL", plan=plan)
    found = view(events[:9] + [end])
    assert found["heading"] == "Partial plan, the budget ran out"
    assert (found["summary"], found["groups"], found["level"]) == ("Stopped early.", [], "PARTIAL")


def test_a_halted_run_says_what_stopped_it():
    found = view("halted")
    assert found["heading"] == "Stopped: an unsafe request was blocked"
    assert "allowlist" in found["reason"] and found["groups"] == []


def test_there_is_no_card_before_the_finish_record():
    events = saved("discount_codes")
    assert view(events[:-1]) is None and view([]) is None
