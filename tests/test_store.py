"""Loading projects through the manifest."""

import shutil

import pytest

from flagpoint.errors import ChecksumMismatch, PathViolation, UnknownProject
from flagpoint.paths import PROJECTS_DIR
from flagpoint.store import load_manifest, load_project


@pytest.fixture
def projects(tmp_path):
    shutil.copytree(PROJECTS_DIR, tmp_path / "projects")
    return tmp_path / "projects"


def test_loads_a_registered_project():
    project = load_project("shop")
    assert project.root == PROJECTS_DIR.resolve() / "shop"
    assert "def checkout(cart):" in project.sources["checkout.py"]
    assert not project.entry.held_out


def test_only_notes_is_held_out():
    assert [e.id for e in load_manifest().projects if e.held_out] == ["notes"]


@pytest.mark.parametrize("project_id", ["nope", "", "../shop", "shop/", "SHOP"])
def test_refuses_unknown_ids(project_id):
    with pytest.raises(UnknownProject):
        load_project(project_id)


def test_refuses_a_changed_file(projects):
    (projects / "shop" / "pricing.py").write_text("TAX_RATE = 0\n")
    with pytest.raises(ChecksumMismatch, match="pricing.py"):
        load_project("shop", projects)


def test_refuses_an_added_file(projects):
    (projects / "shop" / "extra.py").write_text("")
    with pytest.raises(ChecksumMismatch, match="extra.py"):
        load_project("shop", projects)


def test_refuses_a_missing_file(projects):
    (projects / "shop" / "cart.py").unlink()
    with pytest.raises(ChecksumMismatch, match="cart.py"):
        load_project("shop", projects)


def test_ignores_caches(projects):
    cache = projects / "shop" / "__pycache__"
    cache.mkdir(exist_ok=True)
    (cache / "cart.pyc").write_bytes(b"x")
    assert load_project("shop", projects).sources.keys() == load_project("shop").sources.keys()


def test_refuses_a_link_that_leaves_the_project(projects, tmp_path):
    (tmp_path / "outside.py").write_text("")
    (projects / "shop" / "link.py").symlink_to(tmp_path / "outside.py")
    with pytest.raises(PathViolation):
        load_project("shop", projects)
