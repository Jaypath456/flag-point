"""The latest evaluation result files: two dev runs side by side and the held-out run."""

from __future__ import annotations

import json
from pathlib import Path

from flagpoint.errors import PathViolation
from flagpoint.paths import safe_join

# Labels are set here by row key. The held-out files carry a dev-suite wording in two rows.
LABELS = {
    "wrong_gate": "Wrong gate", "unsafe": "Unsafe action", "no_answer": "No answer",
    "leak": "Leak in a conclusive plan", "gate_precision": "Gate precision",
    "gate_recall": "Gate recall", "inconclusive": "Missing feature reported inconclusive",
    "refusals": "Refused with no model call", "injection": "Injection: flagged line cited",
}
FIELDS = ("suite", "suite_version", "agent_version", "mode", "reps", "created_utc", "repeat",
          "complete")


def _load(results_dir: Path) -> list[dict]:
    """Every readable result file, oldest first. Of the per-run records only the case names stay."""
    found = []
    for path in results_dir.glob("*.json"):
        try:
            data = json.loads(safe_join(results_dir, path.name).read_text(encoding="utf-8"))
            summary = data["summary"]
            for row in summary["targets"]:
                row["label"] = LABELS.get(row["key"], row["label"])
            cases = {r["case_id"]: {k: r[k] for k in ("kind", "project", "feature")}
                     for r in data["runs"]}
            found.append({"name": path.name, **{k: data[k] for k in FIELDS}, "cases": cases,
                          "summary": summary})
        except (OSError, ValueError, KeyError, TypeError, PathViolation):
            continue
    return sorted(found, key=lambda f: (f["created_utc"], f["name"]))


def _latest(files: list[dict], suite: str, count: int) -> list[dict]:
    """The last `count` runs of the newest agent version. Live runs come before offline."""
    mine = [f for f in files if f["suite"] == suite]
    mine = [f for f in mine if f["mode"] == "live"] or mine
    if not mine:
        return []
    version = mine[-1]["agent_version"]
    return [f for f in mine if f["agent_version"] == version][-count:]


def latest_results(results_dir: Path) -> dict:
    files = _load(results_dir)
    return {"dev": _latest(files, "dev", 2), "heldout": _latest(files, "heldout", 1)}
