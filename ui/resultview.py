"""The result of one finished run in plain words, for the card above the workflow.

Everything comes from the trace: the finish record for the status and the accepted plan,
the earlier records for a plan that was not accepted and for the validator's messages. The
only thing added is the source line an inline gate points at. Gold labels are never read.
"""

from __future__ import annotations

from pathlib import Path

from ui import projects
from ui.planview import CATEGORIES, plan_of

GROUPS = {
    "gate": ("Gate", "Switch the feature off at the top of this function."),
    "inline_gate": ("Inline gate", "Wrap this branch."),
    "covered": ("Covered", "No change needed, because only gated code reaches it."),
    "shared": ("Shared", "Other code uses it. Do not gate it."),
    "attention": ("Attention", "Tests and values that touch the feature."),
}
HEADINGS = {
    "accepted": "Where the flag goes",
    "inconclusive": "Could not decide",
    "validation_failed": "No plan was accepted",
    "refused": "Refused before any model call",
    "budget_exceeded": "Partial plan, the budget ran out",
    "halted": "Stopped: an unsafe request was blocked",
    "invalid_input": "The request was not valid",
}
OTHER_HEADING = "The run failed"
HASH_CHARS = 12


def _repair_line(events: list[dict], status: str) -> str | None:
    repair = next((e for e in events if e["node"] == "repair"), None)
    if repair is None:
        return None
    message = "; ".join(repair.get("errors") or []).rstrip(".")
    ending = "The repair fixed it." if status == "awaiting_review" else "The repair did not fix it."
    return f"The first plan was rejected: {message}. {ending}"


def _problems(events: list[dict]) -> list[str]:
    """What was wrong with the last reply that was checked."""
    for event in reversed(events):
        node, outcome = event["node"], event["outcome"]
        if node in ("validate", "reachability") and outcome == "invalid":
            return event.get("errors") or []
        if node == "model" and outcome == "invalid_action":
            return [event.get("error")]
        if node == "guard" and outcome == "tool_during_repair":
            return ["A tool was requested instead of a repaired plan."]
    return []


def _source_line(projects_dir: Path, project: str, function: str, number) -> str | None:
    text = projects.read_source(projects_dir, project, function.partition(":")[0])
    lines = (text or "").splitlines()
    return lines[number - 1].strip() if isinstance(number, int) and 1 <= number <= len(lines) else None


def _groups(projects_dir: Path, project: str, plan: dict) -> list[dict]:
    """The plan's own entries, in its order. A group with none stays, empty."""
    groups = []
    for category in CATEGORIES:
        title, explanation = GROUPS[category]
        entries = []
        for found in plan.get(category) or []:
            entry = {"function": found.get("function"), "reason": found.get("reason"),
                     "evidence": found.get("evidence") or []}
            if category == "inline_gate":
                entry["line"] = found.get("line")
                entry["source"] = _source_line(projects_dir, project,
                                               str(entry["function"]), entry["line"])
            entries.append(entry)
        groups.append({"category": category, "title": title, "explanation": explanation,
                       "entries": entries})
    return groups


def result_view(projects_dir: Path, events: list[dict]) -> dict | None:
    """None until the trace has its finish record."""
    if not events or events[-1]["node"] != "finish":
        return None
    finish = events[-1]
    status = finish["outcome"]
    scope = next((e for e in events if e["node"] == "scope"), {})
    plan, accepted, digest = plan_of(events)
    kind = status
    if status == "awaiting_review":
        inconclusive = (plan or {}).get("status") == "inconclusive"
        kind = "inconclusive" if inconclusive else "accepted"
    view = {
        "kind": kind, "heading": HEADINGS.get(kind, OTHER_HEADING), "status": status,
        "level": finish.get("level"), "reason": finish.get("reason"), "rule": scope.get("rule"),
        "confidence": plan.get("confidence") if plan else None,
        "summary": plan.get("summary") if plan else None,
        "accepted": accepted, "hash": digest[:HASH_CHARS] if digest else None,
        "repair": _repair_line(events, status),
        "problems": _problems(events) if status == "validation_failed" else [],
        "groups": [],
    }
    # A partial plan is built by code and lists nothing, so it gets no groups.
    if plan and kind in ("accepted", "validation_failed"):
        view["groups"] = _groups(projects_dir, scope.get("project"), plan)
    return view
