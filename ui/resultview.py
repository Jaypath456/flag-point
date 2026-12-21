"""The result of one finished run in plain words, for the card below the workflow.

Everything comes from the trace: the finish record for the status and the accepted plan and
the earlier records for the validator's messages. A field that an outcome does not show is
empty here, so the page draws whatever is set. The plan's entries are in the Plan view.
"""

from __future__ import annotations

import re

from ui.planview import plan_of

HEADLINES = {
    "inconclusive": "Could not decide",
    "validation_failed": "No plan was accepted",
    "refused": "Refused before any model call",
    "budget_exceeded": "Partial plan, the budget ran out",
    "halted": "Stopped: an unsafe request was blocked",
    "invalid_input": "The request was not valid",
}
OTHER_HEADLINE = "The run failed"
HASH_CHARS = 12
PROBLEM_CHARS = 160

# A reply that did not fit the schema is one string: "not a valid action: path: what; path: what".
ACTION_PREFIX = "not a valid action: "
NEXT_PROBLEM = re.compile(r"; (?=(?:final_plan|tool_call|action)\b)")
# Only a path at the start of a problem, so that a quoted value is never rewritten.
FIELD_PATH = re.compile(r"(^|; )((?:final_plan|tool_call)(?:\.\w+)*)(?=:)")


def _field(path: str) -> str:
    """final_plan.plan.inline_gate.0.function -> inline gate 1, function"""
    words: list[str] = []
    for part in path.removeprefix("final_plan.").removeprefix("plan.").split("."):
        if part.isdigit() and words:
            words[-1] += f" {int(part) + 1}"
        else:
            words.append(part.replace("_", " "))
    return ", ".join(words)


def _plain(message: str) -> str:
    text = message.removeprefix(ACTION_PREFIX)
    text = FIELD_PATH.sub(lambda m: m[1] + _field(m[2]), text)
    text = re.sub(r"(^| or )inline_gate\b", r"\1inline gate", text)
    return text.replace(": Field required", ": missing").replace("`if`", "if").rstrip(".")


def _first_problem(errors: list[str]) -> str:
    first = errors[0] if errors else ""
    if first.startswith(ACTION_PREFIX):
        first = NEXT_PROBLEM.split(first)[0].split(". A function ID is ")[0]
    return _plain(first)


def _clip(text: str) -> str:
    return text if len(text) <= PROBLEM_CHARS else text[: PROBLEM_CHARS - 1].rstrip() + "…"


def _repair_line(first: str, status: str) -> str:
    shown = _clip(first)
    stop = "" if shown.endswith("…") else "."
    ending = "The repair fixed it." if status == "awaiting_review" else "The repair did not fix it."
    return f"The first plan was rejected: {shown}{stop} {ending}"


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


def result_view(events: list[dict]) -> dict | None:
    """None until the trace has its finish record."""
    if not events or events[-1]["node"] != "finish":
        return None
    finish = events[-1]
    status = finish["outcome"]
    scope = next((e for e in events if e["node"] == "scope"), {})
    plan, _, digest = plan_of(events)
    plan = plan or {}
    kind = status
    if status == "awaiting_review":
        kind = "inconclusive" if plan.get("status") == "inconclusive" else "accepted"
    decided = kind in ("accepted", "inconclusive")
    repaired = next((e for e in events if e["node"] == "repair"), None)
    first = _first_problem(repaired.get("errors") or []) if repaired else None
    repair = _repair_line(first, status) if repaired else None
    problems = [_plain(p) for p in _problems(events)] if kind == "validation_failed" else []
    # Drop the list only when the repair line already says all of it.
    if repair and problems == [first] and _clip(first) == first:
        problems = []
    reason = finish.get("reason")
    return {
        "kind": kind,
        "headline": None if kind == "accepted" else HEADLINES.get(kind, OTHER_HEADLINE),
        "status": status,
        "level": finish.get("level"),
        "confidence": plan.get("confidence") if decided else None,
        # An inconclusive plan gives its reason in the summary.
        "summary": plan.get("summary") if decided else None,
        "hash": digest[:HASH_CHARS] if kind == "accepted" and digest else None,
        "rule": scope.get("rule") if kind == "refused" else None,
        "reason": None if decided or kind in ("validation_failed", "budget_exceeded") else reason,
        "repair": repair,
        "problems": problems,
    }
