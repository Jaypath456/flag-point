"""One short status line per step, built from trace fields that are safe to show.

Model text and project source are never included.
"""

from __future__ import annotations

from typing import Any

MAX_ARG_CHARS = 60


def _args(args: Any) -> str:
    if not isinstance(args, dict):
        return ""
    return " ".join(f"{name}={str(value)[:MAX_ARG_CHARS]!r}" for name, value in args.items())


def format_progress(record: dict[str, Any]) -> str | None:
    """The line for one cleaned trace record, or None to stay quiet."""
    node, outcome = record["node"], record["outcome"]
    model = f"{record['model_turns']}/{record['max_model_turns']}"
    tool = f"{record['tool_calls']}/{record['max_tool_calls']}"
    if outcome == "tools_closed":
        return f"[model {model}] tools closed; plan due now"
    if node == "scope":
        return "[scope] allowed" if outcome == "allowed" else f"[scope] {outcome}: {record['rule']}"
    if node in ("seed", "execute"):
        found = f", {record['evidence_count']} evidence" if "evidence_count" in record else ""
        return f"[tool {tool}] {record['tool']} {_args(record.get('args'))}: {outcome}{found}"
    if node == "model":
        return f"[model {model}] {outcome.replace('_', ' ')}"
    if node == "guard" and outcome != "allowed":
        return f"[guard] {outcome.replace('_', ' ')}"
    if node in ("validate", "reachability"):
        errors = "; ".join(record.get("errors") or [])
        return f"[{node}] {outcome}" + (f": {errors}" if errors else "")
    if node == "repair":
        return "[repair] requested; no tools"
    if node == "finish":
        return f"[done] status={outcome} model={model} tools={tool}"
    return None
