"""check_projects passes on the repository and reports damaged copies."""

import importlib.util
import json
import shutil

import pytest

from flagpoint.paths import GOLD_DIR, PROJECTS_DIR, REPO_ROOT

spec = importlib.util.spec_from_file_location(
    "check_projects", REPO_ROOT / "scripts" / "check_projects.py"
)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


@pytest.fixture
def copies(tmp_path):
    shutil.copytree(PROJECTS_DIR, tmp_path / "projects")
    shutil.copytree(GOLD_DIR, tmp_path / "gold")
    return tmp_path / "projects", tmp_path / "gold"


def edit_gold(gold_dir, change):
    path = gold_dir / "shop__discount_codes.json"
    gold = json.loads(path.read_text())
    change(gold)
    path.write_text(json.dumps(gold))


def test_the_repository_is_consistent():
    assert checker.check() == []


def test_every_expected_gold_file_exists():
    assert sorted(p.stem for p in GOLD_DIR.glob("*.json")) == [
        "notes__export_csv", "notes__tags", "shop__dark_mode", "shop__discount_codes",
        "shop__order_history", "wizard__back_button", "wizard__progress_bar",
    ]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda g: g["covered"].append("pricing.py:nope"), "unknown function"),
        (lambda g: g["covered"].pop(), "is not listed"),
        (lambda g: g["covered"].append("app.py:apply_code"), "listed twice"),
        (lambda g: g["inline_gate"][0].update(line=99), "not an `if` inside"),
        (lambda g: g["inline_gate"][0].update(line=11), "not an `if` inside"),
        (lambda g: g["settings"][0].update(line=1), "is not at"),
        (lambda g: g.update(inconclusive=True), "inconclusive label"),
        (lambda g: g.update(feature="other"), "file name does not match"),
        (lambda g: g.update(gates=[]), "not a valid gold label"),
    ],
)
def test_reports_a_bad_gold_label(copies, change, message):
    edit_gold(copies[1], change)
    assert any(message in error for error in checker.check(*copies))


def test_reports_a_changed_file_until_the_manifest_is_rewritten(copies):
    projects, gold = copies
    with (projects / "shop" / "cart.py").open("a") as handle:
        handle.write("\n# edited\n")
    assert any("cart.py" in error for error in checker.check(projects, gold))
    checker.write_manifest(projects)
    assert checker.check(projects, gold) == []
