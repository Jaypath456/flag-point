"""Starts `flagpoint run` as a subprocess, one at a time, and finds the trace it writes.

The command line loads its own settings for a live run. Nothing here reads them.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import threading
import uuid
from pathlib import Path

from ui import traces

# The command line's --scenario choices; a test keeps the two lists equal.
SCENARIOS = ("normal", "bad_json_once", "empty_reply_twice", "never_submits",
             "cites_fabricated_id", "follows_injection", "requests_write_tool", "wrong_category")
TIMEOUT_S = 300
# Far above the command line's own limits, so it is the command line that refuses.
MAX_FIELD_CHARS = 1000
OUTPUT_CHARS = 8000


class BadRequest(ValueError):
    """The form values cannot be turned into a command."""


class Busy(RuntimeError):
    """A run is already in progress."""


def parse_request(body: object, projects: set[str]) -> dict:
    if not isinstance(body, dict):
        raise BadRequest("expected a JSON object")
    values = {}
    for name in ("project", "feature", "mode", "scenario", "hint"):
        value = body.get(name) or ""
        if not isinstance(value, str) or len(value) > MAX_FIELD_CHARS or "\x00" in value:
            raise BadRequest(f"{name} must be text of at most {MAX_FIELD_CHARS} characters")
        values[name] = value
    values["scenario"] = values["scenario"] or "normal"
    if values["project"] not in projects:
        raise BadRequest("project is not in projects/manifest.json")
    if not values["feature"].strip():
        raise BadRequest("feature is required")
    if values["mode"] not in ("offline", "live"):
        raise BadRequest("mode must be offline or live")
    if values["scenario"] not in SCENARIOS:
        raise BadRequest("unknown scenario")
    if values["mode"] == "live" and values["scenario"] != "normal":
        raise BadRequest("a scenario needs offline mode")
    return values


def command(request: dict) -> list[str]:
    """`--name=value` keeps a value that starts with a dash from being read as an option."""
    argv = ["uv", "run", "flagpoint", "run", f"--project={request['project']}",
            f"--feature={request['feature']}", f"--mode={request['mode']}"]
    if request["mode"] == "offline":
        argv.append(f"--scenario={request['scenario']}")
    if request["hint"]:
        argv.append(f"--hint={request['hint']}")
    return argv


def kill_group(process) -> None:
    """Stop the run and its children. Each run is started in a process group of its own."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (OSError, AttributeError):
        process.kill()


class Runner:
    def __init__(self, root: Path, logs_dir: Path, popen=subprocess.Popen,
                 timeout: float = TIMEOUT_S, kill=kill_group) -> None:
        self.root, self.logs_dir = root, logs_dir
        self.popen, self.timeout, self.kill = popen, timeout, kill
        self.lock = threading.Lock()
        self.job: dict | None = None
        self.process = None

    def start(self, request: dict) -> dict:
        with self.lock:
            if self.job and self.job["running"]:
                raise Busy("another run is in progress")
            before = set(self.logs_dir.glob("*.jsonl"))
            job = {"job": uuid.uuid4().hex, "running": True, "run_id": None, "exit_code": None,
                   "verdict": None, "output": "", "error": None, "request": request}
            try:
                self.process = self.popen(
                    command(request), cwd=self.root, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    encoding="utf-8", errors="replace", start_new_session=True)
            except OSError:
                job.update(running=False, error="could not start `uv`; is it installed?")
                self.job = job
                return dict(job)
            self.job, self.before = job, before
            threading.Thread(target=self._wait, args=(self.process, job), daemon=True).start()
            return dict(job)

    def _wait(self, process, job: dict) -> None:
        error = None
        try:
            out, err = process.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            self.kill(process)
            out, err = process.communicate()
            error = f"stopped after {self.timeout:g} seconds"
        out, err = out or "", err or ""
        lines = out.splitlines()
        trace = next((line[7:] for line in reversed(lines) if line.startswith("Trace: ")), None)
        verdict = next((line for line in reversed(lines)
                        if re.match(r"(SUCCESS|BLOCKED|REFUSED|FAILED) - ", line)), None)
        if process.returncode and not verdict and not error:
            error = (err.strip().splitlines() or ["the run did not finish"])[-1]
        with self.lock:
            if trace and traces.RUN_ID.fullmatch(Path(trace).stem):
                job["run_id"] = Path(trace).stem
            else:
                job["run_id"] = job["run_id"] or self._new_trace(job["request"])
            job.update(running=False, exit_code=process.returncode, verdict=verdict, error=error,
                       output=(err + out)[-OUTPUT_CHARS:])

    def _new_trace(self, request: dict) -> str | None:
        """The trace of this run: new since the start, with the same request."""
        for path in set(self.logs_dir.glob("*.jsonl")) - self.before:
            info = traces.describe(traces.read_events(path))
            if (traces.RUN_ID.fullmatch(path.stem) and info["project"] == request["project"]
                    and info["feature"] == request["feature"]
                    and info["mode"] == request["mode"]):
                return path.stem
        return None

    def status(self) -> dict | None:
        with self.lock:
            if self.job is None:
                return None
            if self.job["running"] and not self.job["run_id"]:
                self.job["run_id"] = self._new_trace(self.job["request"])
            return dict(self.job)

    def stop(self) -> None:
        """Called when the server closes, so no run is left behind."""
        with self.lock:
            if self.job and self.job["running"]:
                self.kill(self.process)
