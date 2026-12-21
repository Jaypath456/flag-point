"""Refused arguments, unknown symbols and ambiguous names."""

import pytest

from flagpoint.index import build_index, load_index
from flagpoint.schemas import FUNCTION_ID_FORM
from flagpoint.tools import READ_TOOLS, run_tool

TWINS = """
class A:
    def go(self):
        pass


class B:
    def go(self):
        pass
"""


def test_the_allowlist_is_these_four_tools():
    assert set(READ_TOOLS) == {
        "list_entry_points", "search_code", "inspect_symbol", "find_references"}
    with pytest.raises(TypeError):
        READ_TOOLS["write_file"] = None
    with pytest.raises(KeyError):
        run_tool(load_index("shop"), "get_dependencies", {})


@pytest.mark.parametrize(("tool", "args"), [
    ("search_code", {}),
    ("search_code", {"query": "x"}),
    ("search_code", {"query": "cart", "limit": 0}),
    ("search_code", {"query": "cart", "limit": 11}),
    ("search_code", {"query": "cart", "limit": "5"}),
    ("inspect_symbol", {"symbol": 3}),
    ("inspect_symbol", {"symbol": "checkout", "project": "notes"}),
    ("find_references", {"symbol": ""}),
    ("list_entry_points", {"secret_value": "secret_value"}),
])
def test_bad_arguments_are_refused_without_echoing_them(tool, args):
    result = run_tool(load_index("shop"), tool, args)
    assert not result.ok and result.evidence == []
    assert result.error.startswith("invalid arguments")
    assert "secret_value" not in result.error and "notes" not in result.error


@pytest.mark.parametrize("tool", ["inspect_symbol", "find_references"])
def test_unknown_and_ambiguous_symbols(tool):
    unknown = run_tool(load_index("shop"), tool, {"symbol": "no_such_thing"})
    assert not unknown.ok and unknown.error.startswith("unknown symbol; expected ")
    assert FUNCTION_ID_FORM in unknown.error
    ambiguous = run_tool(build_index("x", {"a.py": TWINS}), tool, {"symbol": "go"})
    assert ambiguous.error == "ambiguous symbol; use one of: a.py:A.go, a.py:B.go"
