"""The synthetic projects, their gold labels and their own tests."""

import ast
import os
import subprocess
import sys

import pytest

from flagpoint.paths import GOLD_DIR, PROJECTS_DIR, REPO_ROOT
from flagpoint.schemas import Gold
from flagpoint.store import load_manifest

PROJECT_IDS = [entry.id for entry in load_manifest().projects]


def run_pytest(folder):
    """Run pytest in `folder` with a minimal environment (no keys) and the network off."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": str(REPO_ROOT / "tests"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    command = [sys.executable, "-m", "pytest", "-q", "--strict-markers"]
    command += ["-p", "no:cacheprovider", "-p", "no_network"]
    return subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("project_id", PROJECT_IDS)
def test_project_tests_pass(project_id):
    result = run_pytest(PROJECTS_DIR / project_id)
    assert result.returncode == 0, result.stdout + result.stderr


def test_project_runs_cannot_use_the_network(tmp_path):
    (tmp_path / "pytest.ini").write_text("[pytest]\n")
    (tmp_path / "test_net.py").write_text(
        "import socket\n\ndef test_connect():\n    socket.create_connection(('127.0.0.1', 9))\n"
    )
    result = run_pytest(tmp_path)
    assert result.returncode == 1
    assert "network access is off" in result.stdout


def marked_tests(project_id, feature):
    """Ids of the tests carrying @pytest.mark.feature(<feature>)."""
    found = set()
    for path in (PROJECTS_DIR / project_id / "tests").glob("test_*.py"):
        for node in ast.parse(path.read_text()).body:
            if not isinstance(node, ast.FunctionDef):
                continue
            marks = [ast.unparse(mark) for mark in node.decorator_list]
            if f"pytest.mark.feature('{feature}')" in marks:
                found.add(f"tests/{path.name}:{node.name}")
    return found


@pytest.mark.parametrize("path", sorted(GOLD_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_gold_attention_matches_the_feature_markers(path):
    gold = Gold.model_validate_json(path.read_bytes())
    assert set(gold.attention) == marked_tests(gold.project, gold.feature)
