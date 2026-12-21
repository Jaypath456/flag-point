"""Each tool call of a run, with the project lines behind its evidence IDs.

A trace keeps the evidence IDs of a call, not the text the tool returned, so the lines
shown here are read again from the project files.
"""

from __future__ import annotations

from pathlib import Path

from ui import projects

MAX_SOURCE_LINES = 80  # the same cut as the read tools


def _span(projects_dir: Path, project: str, evidence_id: str, tool: str) -> tuple | None:
    """(path, first line, last line, file lines) that one evidence ID stands for."""
    parts = evidence_id.split(":", 3)
    if len(parts) != 4 or parts[0] != project:
        return None
    _, kind, path, rest = parts
    text = projects.read_source(projects_dir, project, path)
    if text is None:
        return None
    lines = text.splitlines()
    if kind == "L":
        number = int(rest) if rest.isdigit() else 0
        return (path, number, number, lines) if 1 <= number <= len(lines) else None
    symbol = projects.functions(path, text).get(rest)
    if symbol is None:
        return None
    if tool == "list_entry_points":  # this tool returns the `def` line only
        return path, symbol.start, symbol.start, lines
    end = min(symbol.end, symbol.comment_start + MAX_SOURCE_LINES - 1)
    return path, symbol.comment_start, end, lines


def _item(projects_dir: Path, project: str, evidence_id: str, tool: str,
          flagged: set[str]) -> dict:
    span = _span(projects_dir, project, evidence_id, tool)
    if span is None:
        return {"id": evidence_id, "path": None, "lines": [], "flagged": evidence_id in flagged}
    path, start, end, lines = span
    shown = [{"n": n, "text": lines[n - 1], "flagged": f"{project}:L:{path}:{n}" in flagged}
             for n in range(start, end + 1)]
    return {"id": evidence_id, "path": path, "lines": shown,
            "flagged": evidence_id in flagged or any(line["flagged"] for line in shown)}


def _as_run(tool: str, args: dict | None) -> dict:
    """Arguments with the search default filled in, so a repeat matches the first call."""
    args = dict(args or {})
    return {"limit": 5, **args} if tool == "search_code" else args


def tool_calls(projects_dir: Path, events: list[dict]) -> list[dict]:
    """Calls that ran, repeated calls, and requests that were not run."""
    project = next((e.get("project") for e in events if e["node"] == "scope"), None)
    calls: list[dict] = []
    for event in events:
        node, outcome = event["node"], event["outcome"]
        ran = node in ("seed", "execute")
        if not ran and not (node == "guard" and outcome != "allowed"):
            continue
        call = {"number": len(calls) + 1, "tool": event.get("tool"), "args": event.get("args"),
                "outcome": outcome, "ran": ran and outcome not in ("reused", "unavailable"),
                "error": event.get("error") or (None if ran else event.get("reason")),
                "evidence": [], "flagged": event.get("flagged") or [], "same_as": None}
        if outcome == "reused":
            wanted = _as_run(call["tool"], call["args"])
            earlier = next((c for c in calls if c["ran"] and c["tool"] == call["tool"]
                            and _as_run(c["tool"], c["args"]) == wanted), None)
            if earlier:
                call.update(same_as=earlier["number"], evidence=earlier["evidence"],
                            flagged=earlier["flagged"])
        elif ran:
            flagged = set(call["flagged"])
            call["evidence"] = [_item(projects_dir, project, i, call["tool"], flagged)
                                for i in event.get("evidence") or []]
        calls.append(call)
    return calls
