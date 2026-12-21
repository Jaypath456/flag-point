"""The AST index of the three projects."""

import shutil

import pytest

from expected_index import EXPECTED

from flagpoint.errors import ChecksumMismatch
from flagpoint.index import build_index, load_index
from flagpoint.paths import PROJECTS_DIR, is_test_path

@pytest.mark.parametrize("project", EXPECTED)
def test_every_definition_is_indexed(project):
    found = {i for i, s in load_index(project).symbols.items() if not is_test_path(s.path)}
    assert found == {f"{p}:{n}" for p, names in EXPECTED[project].items() for n in names.split()}


@pytest.mark.parametrize("project", EXPECTED)
def test_line_ranges_start_at_the_definition(project):
    index = load_index(project)
    for symbol in index.symbols.values():
        lines = index.sources[symbol.path].splitlines()
        assert lines[symbol.start - 1].lstrip().startswith(("def ", "class "))
        assert symbol.start <= symbol.end <= len(lines)
        assert lines[symbol.end - 1].strip()


def test_kinds_lines_and_leading_comment():
    symbols = load_index("wizard").symbols
    assert symbols["flow.py:Wizard"].kind == "class"
    assert symbols["flow.py:Wizard.back"].kind == "method"
    assert symbols["flow.py:run"].kind == "function"
    valid = symbols["steps.py:is_valid"]
    assert (valid.comment_start, valid.start, valid.end) == (19, 20, 25)
    checkout = load_index("shop").symbols["checkout.py:checkout"]
    assert (checkout.comment_start, checkout.start, checkout.end) == (8, 8, 19)


def test_imports_and_command_registrations():
    index = load_index("shop")
    imports = {(i.local, i.module_file, i.name) for i in index.imports if i.path == "checkout.py"}
    assert imports == {(n, "pricing.py", n)
                       for n in ("apply_discount", "money", "price_with_tax")}
    assert {r.command: r.target for r in index.registrations} == {
        "add": "app.py:add", "cart": "app.py:show_cart", "apply-code": "app.py:apply_code",
        "checkout": "app.py:buy", "history": "app.py:history",
    }
    external = [i for i in load_index("notes").imports if i.local == "csv"]
    assert [i.module_file for i in external] == [None]


def test_indexing_never_runs_the_code():
    index = build_index("x", {"boom.py": "raise SystemExit('ran')\ndef f():\n    pass\n"})
    assert "boom.py:f" in index.symbols


def test_cached_per_checksum_and_still_verified(tmp_path):
    shutil.copytree(PROJECTS_DIR, tmp_path / "projects")
    first = load_index("shop", tmp_path / "projects")
    assert load_index("shop", tmp_path / "projects") is first
    assert load_index("shop") is first  # same checksums, same index
    (tmp_path / "projects" / "shop" / "cart.py").write_text("")
    with pytest.raises(ChecksumMismatch):
        load_index("shop", tmp_path / "projects")
