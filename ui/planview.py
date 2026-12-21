"""The plan of one run, laid over the project's source lines."""

from __future__ import annotations

from pathlib import Path

from ui import projects

CATEGORIES = ("gate", "inline_gate", "covered", "shared", "attention")


def _plan_of(events: list[dict]) -> tuple[dict | None, bool, str | None]:
    """(plan, accepted, hash). A rejected run shows the last plan the model submitted."""
    finish = events[-1] if events and events[-1]["node"] == "finish" else {}
    if finish.get("plan"):
        return finish["plan"], finish["outcome"] == "awaiting_review", finish.get("plan_sha256")
    submitted = [e["plan"] for e in events if e["node"] == "validate" and e.get("plan")]
    return (submitted[-1] if submitted else None), False, None


def _entries(plan: dict, sources: dict[str, dict]) -> list[dict]:
    """One row per plan entry, with the lines it covers when the function exists."""
    rows = []
    for category in CATEGORIES:
        for entry in plan.get(category) or []:
            name = str(entry.get("function", ""))
            path, _, qualname = name.partition(":")
            symbol = sources.get(path, {}).get("functions", {}).get(qualname)
            row = {"category": category, "function": name, "reason": entry.get("reason"),
                   "evidence": entry.get("evidence") or [], "line": entry.get("line"),
                   "path": path if symbol else None,
                   "start": symbol.start if symbol else None,
                   "end": symbol.end if symbol else None}
            rows.append(row)
    return rows


def _lines(text: str, path: str, rows: list[dict]) -> list[dict]:
    """Source lines with marks. An inline gate marks its `if` line; the others mark the
    whole function. `head` is the line the label sits on."""
    lines = [{"n": n, "text": line, "mark": None, "head": []}
             for n, line in enumerate(text.splitlines(), 1)]
    for row in rows:
        if row["path"] != path:
            continue
        if row["category"] == "inline_gate":
            first = last = row["line"]
        else:
            first, last = row["start"], row["end"]
        if not isinstance(first, int) or not 1 <= first <= len(lines):
            continue
        for line in lines[first - 1:last]:
            line["mark"] = row["category"]
        lines[first - 1]["head"].append(row["category"])
    return lines


def plan_view(projects_dir: Path, events: list[dict]) -> dict:
    scope = next((e for e in events if e["node"] == "scope"), {})
    finish = events[-1] if events and events[-1]["node"] == "finish" else {}
    project = scope.get("project")
    plan, accepted, digest = _plan_of(events)
    sources = {}
    for path in projects.python_files(projects_dir, project):
        text = projects.read_source(projects_dir, project, path)
        if text is not None:
            sources[path] = {"text": text, "functions": projects.functions(path, text)}
    rows = _entries(plan, sources) if plan else []
    files = []
    for path, source in sources.items():
        lines = _lines(source["text"], path, rows)
        files.append({"path": path, "lines": lines,
                      "marked": sum(line["mark"] is not None for line in lines)})
    files.sort(key=lambda f: (not f["marked"], f["path"]))
    return {
        "project": project, "feature": scope.get("feature"), "mode": finish.get("mode")
        or scope.get("mode"), "status": finish.get("outcome") or "unfinished",
        "level": finish.get("level"), "reason": finish.get("reason"), "accepted": accepted,
        "plan_sha256": digest,
        "plan": {k: plan.get(k) for k in ("status", "confidence", "summary")} if plan else None,
        "entries": rows, "files": files if plan else [],
    }
