"""Finds, lists and reads the JSONL traces under logs/."""

from __future__ import annotations

import json
import re
from pathlib import Path

from flagpoint.errors import PathViolation
from flagpoint.paths import safe_join

RUN_ID = re.compile(r"[0-9a-f]{32}")
MAX_LISTED = 300


def read_events(path: Path) -> list[dict]:
    """Every complete record of one trace. A line still being written is left for later."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    events = []
    for line in text.split("\n")[:-1]:  # the part after the last newline is incomplete
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and "node" in record and "outcome" in record:
            events.append(record)
    return events


def _files(logs_dir: Path) -> list[Path]:
    """Traces of command-line runs and of evaluation runs."""
    found = [*logs_dir.glob("*.jsonl"), *logs_dir.glob("eval/*/*.jsonl")]
    return [p for p in found if RUN_ID.fullmatch(p.stem)]


def _inside(logs_dir: Path, path: Path) -> Path | None:
    """The resolved file, or None when a link would lead outside logs/."""
    try:
        return safe_join(logs_dir, path.relative_to(logs_dir).as_posix())
    except PathViolation:
        return None


def find_trace(logs_dir: Path, run_id: str) -> Path | None:
    if not RUN_ID.fullmatch(run_id):
        return None
    for path in _files(logs_dir):
        if path.stem == run_id:
            return _inside(logs_dir, path)
    return None


def describe(events: list[dict]) -> dict:
    """What a run list shows. Fields a trace lacks are None."""
    first = next((e for e in events if e["node"] == "scope"), {})
    last = events[-1] if events else {}
    return {"project": first.get("project"), "feature": first.get("feature"),
            "mode": last.get("mode"), "started": events[0].get("timestamp") if events else None,
            "status": last.get("outcome") if last.get("node") == "finish" else "unfinished"}


def list_runs(logs_dir: Path) -> list[dict]:
    """Newest first. `group` is "local" or the name of the evaluation run."""
    runs = []
    for path in _files(logs_dir):
        safe = _inside(logs_dir, path)
        events = read_events(safe) if safe else []
        if not events:
            continue
        group = "local" if path.parent == logs_dir else path.parent.name
        runs.append({"id": path.stem, "group": group, **describe(events)})
    runs.sort(key=lambda r: r["started"] or "", reverse=True)
    return runs[:MAX_LISTED]
