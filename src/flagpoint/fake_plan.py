"""Builds the scripted model's plan from the evidence it has been shown."""

from __future__ import annotations

import json

from flagpoint.fake_scripts import Script

CATEGORIES = ("gate", "inline_gate", "covered", "shared", "attention")


def observed(messages) -> tuple[set[str], list[str]]:
    """(IDs whose source was shown, flagged line IDs) from the tool output so far."""
    text = "\n".join(m["content"] for m in messages if m["role"] == "user")
    items = [json.loads(line) for line in text.splitlines() if line.startswith('{"')]
    shown = {i["evidence_id"] for i in items if i.get("kind") == "source"}
    return shown, [line for i in items for line in i.get("flagged", [])]


def scripted_plan(project: str, script: Script | None, shown: set[str]) -> dict:
    """The scripted plan. An entry whose source was never shown is left out."""
    plan = {"status": "inconclusive", "confidence": 0.2, "summary": "The feature was not found.",
            **{category: [] for category in CATEGORIES}}
    if script is None:
        return plan
    plan.update(status="conclusive", confidence=0.9, summary="Gate plan for the feature.")
    for category in CATEGORIES:
        for item in getattr(script, category):
            name, line = item if category == "inline_gate" else (item, None)
            if f"{project}:F:{name}" in shown:
                entry = {"function": name, "reason": f"scripted: {category}",
                         "evidence": [f"{project}:F:{name}"]}
                plan[category].append(entry if line is None else {**entry, "line": line})
    return plan


def gate_instead(plan: dict, name: str, evidence: str) -> None:
    """Move `name` out of its category and gate it, citing `evidence`."""
    for category in CATEGORIES:
        plan[category] = [e for e in plan[category] if e["function"] != name]
    plan["gate"].append({"function": name, "reason": "scripted: gate", "evidence": [evidence]})
