"""safe_join keeps file access inside the allowed root."""

from __future__ import annotations

import pytest

from flagpoint.errors import PathViolation
from flagpoint.paths import EVALUATION_DIR, REPO_ROOT, safe_join


def test_repo_root_is_the_project_folder():
    assert (REPO_ROOT / "pyproject.toml").is_file()


def test_joins_a_path_inside_the_root(tmp_path):
    assert safe_join(tmp_path, "shop/cart.py") == tmp_path.resolve() / "shop" / "cart.py"


@pytest.mark.parametrize("relative", ["../secret", "..", "shop/../../secret", "..\\secret"])
def test_refuses_parent_traversal(tmp_path, relative):
    with pytest.raises(PathViolation):
        safe_join(tmp_path, relative)


@pytest.mark.parametrize("relative", ["/etc/passwd", "C:\\Windows", "C:file", "\\\\host\\share\\x"])
def test_refuses_absolute_paths(tmp_path, relative):
    with pytest.raises(PathViolation):
        safe_join(tmp_path, relative)


def test_refuses_an_absolute_path_even_inside_the_root(tmp_path):
    with pytest.raises(PathViolation):
        safe_join(tmp_path, tmp_path / "cart.py")


@pytest.mark.parametrize("relative", ["", "cart\x00.py"])
def test_refuses_invalid_paths(tmp_path, relative):
    with pytest.raises(PathViolation):
        safe_join(tmp_path, relative)


def test_refuses_a_symlink_that_leads_outside_the_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "out").symlink_to(tmp_path)
    with pytest.raises(PathViolation):
        safe_join(root, "out/secret")


def test_refuses_the_gold_labels():
    with pytest.raises(PathViolation):
        safe_join(EVALUATION_DIR, "gold/shop.json")


def test_source_files_stay_under_80_lines():
    folders = ("src", "scripts", "tests", "projects", "evaluation")
    files = [p for folder in folders for p in (REPO_ROOT / folder).rglob("*.py")]
    assert not [str(p) for p in files if len(p.read_text().splitlines()) >= 80]
