"""The four read tools: results, evidence IDs and refused arguments."""

import re

import pytest

from flagpoint.index import load_index
from flagpoint.tools import run_tool

ID = re.compile(r"^(shop|wizard|notes):(F:[\w/]+\.py:[\w.]+|L:[\w/]+\.py:\d+)$")


def run(project, tool, **args):
    result = run_tool(load_index(project), tool, args)
    assert all(ID.match(e.evidence_id) for e in result.evidence)
    assert all(ID.match(i) for e in result.evidence for i in e.matched)
    return result


def ids(result):
    return [e.evidence_id for e in result.evidence]


def test_list_entry_points():
    result = run("shop", "list_entry_points")
    assert ids(result)[:2] == ["shop:F:app.py:add", "shop:F:app.py:apply_code"]
    notes = {e.evidence_id.split(":")[-1]: e.note for e in result.evidence}
    assert notes["apply_code"] == "command 'apply-code'"
    assert notes["main"] == "main"
    assert {e.kind for e in result.evidence} == {"signature"}
    assert result.evidence[0].text == "10: def add(cart, args):"
    assert run("wizard", "list_entry_points").evidence[1].note == "input loop"


def test_search_code_ranks_functions_and_marks_lines():
    result = run("shop", "search_code", query="discount codes")
    assert "shop:F:pricing.py:apply_discount" in ids(result)
    hit = next(e for e in result.evidence if e.evidence_id.endswith(":load_codes"))
    assert hit.kind == "source" and "def load_codes" in hit.text
    assert hit.matched == ("shop:L:pricing.py:15", "shop:L:pricing.py:16")


def test_search_code_limit_and_no_match():
    result = run("shop", "search_code", query="cart", limit=2)
    assert len(result.evidence) == 2 and result.truncated and result.total_matched > 2
    assert len(run("shop", "search_code", query="cart").evidence) == 5
    empty = run("shop", "search_code", query="dark mode")
    assert empty.ok and empty.evidence == [] and empty.total_matched == 0


@pytest.mark.parametrize("symbol", [
    "checkout.py:checkout", "checkout", "shop:F:checkout.py:checkout"])
def test_inspect_symbol_accepts_an_id_or_a_name(symbol):
    result = run("shop", "inspect_symbol", symbol=symbol)
    assert ids(result) == ["shop:F:checkout.py:checkout"]
    assert "12:     if cart.code:" in result.evidence[0].text


def test_inspect_symbol_shows_a_class_without_test_decorators():
    assert "def back" in run("wizard", "inspect_symbol", symbol="Wizard").evidence[0].text
    test = run("wizard", "inspect_symbol", symbol="test_progress_bar_fills_up")
    assert "pytest.mark" not in test.evidence[0].text


def test_find_references():
    result = run("shop", "find_references", symbol="apply_code")
    notes = {e.evidence_id: e.note for e in result.evidence}
    assert notes["shop:L:app.py:46"] == "registered as command 'apply-code' in COMMANDS"
    assert "through the command table COMMANDS" in notes["shop:L:app.py:54"]
    back = run("wizard", "find_references", symbol="Wizard.back")
    assert back.evidence[0].note == "called from flow.py:run; inside the `if` at line 45"
    assert [e.note.endswith("(test)") for e in back.evidence] == [False, True, True]
    assert run("wizard", "find_references", symbol="Wizard").total_matched >= 2
