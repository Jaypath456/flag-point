"""Saved traces, and a stand-in for the `flagpoint run` subprocess."""

import json
import subprocess
import threading
from pathlib import Path

from flagpoint.paths import PROJECTS_DIR, REPO_ROOT
from ui.traces import read_events

SAVED = Path(__file__).resolve().parent / "traces"


def saved(name):
    return read_events(SAVED / f"{name}.jsonl")


def store(logs_dir, name, folder=""):
    """Copy a saved trace to logs/<folder>/<run_id>.jsonl and return the run id."""
    run_id = saved(name)[0]["run_id"]
    target = logs_dir / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{run_id}.jsonl").write_bytes((SAVED / f"{name}.jsonl").read_bytes())
    return run_id


class FakeRun:
    """What Popen returns. It writes a saved trace when started, then waits to be released."""

    pid = 0

    def __init__(self, logs_dir, name, returncode=0, hang=False):
        self.logs_dir, self.name, self.returncode, self.hang = logs_dir, name, returncode, hang
        self.release, self.killed, self.argv, self.options = threading.Event(), False, None, None

    def __call__(self, argv, **options):  # stands in for subprocess.Popen
        self.argv, self.options = argv, options
        self.run_id = store(self.logs_dir, self.name)
        return self

    def communicate(self, timeout=None):
        if self.hang and not self.killed:
            raise subprocess.TimeoutExpired(self.argv, timeout)
        if not self.hang:
            assert self.release.wait(10), "the test never released the run"
        trace = self.logs_dir / f"{self.run_id}.jsonl"
        return (f"Mode: offline\nSUCCESS - the plan passed every check\nTrace: {trace}\n"
                if not self.killed else ""), "[scope] allowed\n"

    def kill_it(self, process):
        self.killed, self.returncode = True, -9


def make_root(tmp_path):
    """A small copy of the repository folders that the server reads."""
    root = tmp_path / "root"
    for source in PROJECTS_DIR.rglob("*"):
        if source.is_file() and "__pycache__" not in source.parts and ".pytest_cache" not in source.parts:
            target = root / "projects" / source.relative_to(PROJECTS_DIR)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
    (root / "logs").mkdir()
    (root / "evaluation" / "results").mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "docs" / "architecture.md").write_bytes((REPO_ROOT / "docs" / "architecture.md").read_bytes())
    return root


def manifest_ids():
    return {p["id"] for p in json.loads((PROJECTS_DIR / "manifest.json").read_text())["projects"]}
