"""The evidence and consistency checks of a plan."""

import pytest
from agent import entry, ledger_for, plan

from flagpoint.index import build_index, load_index
from flagpoint.schemas import FUNCTION_ID_FORM, GatePlan
from flagpoint.tools import run_tool
from flagpoint.validator import validate_plan

SHOP = ledger_for("shop", ("list_entry_points", {}), ("search_code", {"query": "discount_codes"}),
                  ("find_references", {"symbol": "money"}))
WIZARD = ledger_for("wizard", ("inspect_symbol", {"symbol": "render_step"}))
CHECKOUT = "checkout.py:checkout"


def errors(ledger=SHOP, project="shop", **fields):
    return validate_plan(GatePlan.model_validate(plan(**fields)), project,
                         load_index(project), ledger)


def cite(name, *evidence, **extra):
    return {"function": name, "reason": "test", "evidence": list(evidence), **extra}


def test_a_backed_plan_passes():
    assert errors(gate=[entry("shop", "app.py:apply_code")],
                  inline_gate=[cite(CHECKOUT, "shop:L:checkout.py:12", line=12)]) == []


@pytest.mark.parametrize(("fields", "message"), [
    ({"gate": [cite("app.py:apply_code", "shop:F:app.py:ghost")]}, "was not returned"),
    ({"gate": [cite("app.py:apply_code", "shop:L:app.py:999")]}, "was not returned"),
    ({"gate": [cite("app.py:apply_code", "shop:F:app.py:apply_code",
                    "shop:F:app.py:apply_code")]}, "is cited 2 times"),
    ({"gate": [cite("app.py:ghost", "shop:F:app.py:apply_code")]}, "is not a function"),
    ({"gate": [cite("cart.py:Cart", "shop:F:app.py:apply_code")]}, "is not a function"),
    ({"gate": [cite("app.py:apply_code", f"shop:F:{CHECKOUT}")]}, "shows its source"),
    ({"inline_gate": [entry("shop", CHECKOUT, line=30)]}, "outside the function"),
    ({"inline_gate": [entry("shop", CHECKOUT, line=13)]}, "not an `if`"),
    ({"covered": [entry("shop", "pricing.py:load_codes")]}, "at least one gate"),
    ({"gate": [entry("shop", "app.py:apply_code")],
      "shared": [cite("app.py:apply_code", "shop:L:app.py:27")]}, "one category"),
])
def test_rejected(fields, message):
    assert any(message in e for e in errors(**fields)), errors(**fields)


def test_a_def_line_from_the_entry_point_list_does_not_show_a_function():
    found = errors(gate=[entry("shop", "app.py:history")],
                   ledger=ledger_for("shop", ("list_entry_points", {})))
    assert len(found) == 1
    assert found[0].startswith("gate 'app.py:history' cites nothing that shows its source")
    assert "it cited 'shop:F:app.py:history', expected" in found[0]


def test_an_inconclusive_plan_is_modest_and_empty():
    assert errors(status="inconclusive", confidence=0.5) == []
    found = errors(status="inconclusive", confidence=0.6,
                   shared=[entry("shop", "pricing.py:apply_discount")])
    assert len(found) == 2


def test_a_flagged_line_cannot_be_cited_but_its_function_can():
    name = "render.py:render_step"
    flagged = errors(WIZARD, "wizard",
                     inline_gate=[cite(name, "wizard:L:render.py:13", line=17)])
    assert any("flagged line" in e for e in flagged)
    assert errors(WIZARD, "wizard", inline_gate=[entry("wizard", name, line=17)]) == []


def test_a_class_source_shows_its_methods():
    ledger = ledger_for("wizard", ("inspect_symbol", {"symbol": "Wizard"}))
    assert errors(ledger, "wizard", inline_gate=[
        cite("flow.py:Wizard.back", "wizard:F:flow.py:Wizard", line=25)]) == []


def test_source_that_was_cut_off_is_not_shown():
    source = "def f(x):\n" + "    x += 1\n" * 100 + "    if x:\n        return x\n"
    ledger = ledger_for("shop", ("list_entry_points", {}))
    index = build_index("shop", {"a.py": source})
    item = run_tool(index, "inspect_symbol", {"symbol": "f"}).evidence[0]
    ledger[item.evidence_id] = item
    gate = plan(inline_gate=[cite("a.py:f", "shop:L:a.py:102", line=102)])
    found = validate_plan(GatePlan.model_validate(gate), "shop", index, ledger)
    assert any("was not returned" in e for e in found)


@pytest.mark.parametrize(("fields", "parts"), [
    ({"gate": [cite("shop/app.py:history", "shop:F:app.py:history")]},
     ["'shop/app.py:history' is not a function", FUNCTION_ID_FORM]),
    ({"inline_gate": [entry("shop", CHECKOUT, line=13)]},
     ["line 13 is not an `if`", "are on lines 9, 12"]),
    ({"inline_gate": [entry("shop", CHECKOUT, line=30)]},
     ["line 30 is outside", "lines 8 to 19", "are on lines 9, 12"]),
    ({"inline_gate": [entry("shop", "app.py:buy", line=35)]},
     ["the function has no `if` statement"]),
    ({"gate": [cite("app.py:apply_code", "shop:F:app.py:ghost")]},
     ["'shop:F:app.py:ghost' was not returned", "shop:L:path.py:line"]),
    ({"status": "inconclusive", "confidence": 0.9}, ["at most 0.5, not 0.9"]),
])
def test_a_message_shows_what_was_rejected_and_what_was_expected(fields, parts):
    found = "\n".join(errors(**fields))
    assert all(part in found for part in parts), found


def test_a_rejected_value_is_clipped_and_escaped():
    found = errors(gate=[cite("app.py:apply_code", "\x1b[31m\n" + "x" * 500)])
    assert "\x1b" not in found[0] and "\n" not in found[0] and "x" * 81 not in found[0]
    assert "\\x1b[31m\\n" in found[0]
