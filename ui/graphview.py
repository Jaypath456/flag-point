"""The workflow graph and step list of one run, built from its trace records."""

from __future__ import annotations

BAD = {"refused", "invalid_input", "blocked", "invalid", "failure", "tool_during_repair",
       "unexpected_failure", "configuration_failure"}
WARN = {"transient_failure", "invalid_action", "tools_closed", "invalid_arguments", "not_run",
        "unavailable", "error"}
FINISH_TONES = {"awaiting_review": "ok", "budget_exceeded": "warn"}
RANK = {"ok": 0, "warn": 1, "bad": 2}


def tone(event: dict) -> str:
    """ok, warn or bad."""
    node, outcome = event["node"], event["outcome"]
    if node == "finish":
        return FINISH_TONES.get(outcome, "bad")
    return "bad" if outcome in BAD else "warn" if outcome in WARN else "ok"


def visits(events: list[dict]) -> list[list[str]]:
    """[node, tone] for each stay in a node, keeping the worst tone seen during it."""
    found: list[list[str]] = []
    for event in events:
        node, level = event["node"], tone(event)
        if found and found[-1][0] == node:
            if RANK[level] > RANK[found[-1][1]]:
                found[-1][1] = level
            continue
        # The model node can end a run without writing a record of its own.
        if (node == "finish" and event["outcome"] in ("budget_exceeded", "config_error")
                and found and found[-1][0] in ("seed", "guard", "execute")):
            found.append(["model", "warn"])
        found.append([node, level])
    return found


def current_node(events: list[dict]) -> str | None:
    """The node that runs after the last record. A record is written when a step ends, so
    while the model is replying the last record still belongs to the step before it."""
    if not events:
        return "scope"
    node, outcome = events[-1]["node"], events[-1]["outcome"]
    if node == "finish":
        return None
    if node == "scope":
        return "seed" if outcome == "allowed" else "finish"
    if node == "seed":
        return "model" if events[-1].get("tool_calls", 0) >= 2 else "seed"
    if node == "guard":
        return {"allowed": "execute", "blocked": "finish",
                "tool_during_repair": "finish"}.get(outcome, "model")
    if node == "execute":
        return {"transient_failure": "execute", "failure": "finish"}.get(outcome, "model")
    if node == "validate":
        return "reachability" if outcome == "valid" else "validate"
    if node == "reachability":
        return "finish" if outcome == "valid" else "reachability"
    return "model"  # model and repair


def graph_view(events: list[dict]) -> dict:
    found = visits(events)
    nodes, edges = {}, {}
    for position, (node, level) in enumerate(found):
        nodes[node] = level
        if position:
            edges[found[position - 1][0], node] = level
    last = events[-1] if events else {}
    finished = last.get("node") == "finish"
    return {
        "nodes": nodes,
        "edges": [[a, b, level] for (a, b), level in edges.items()],
        "current": current_node(events),
        "finished": finished,
        "tool_loops": sum(node == "execute" for node, _ in found),
        "repairs": sum(e["node"] == "repair" for e in events),
        "model_turns": last.get("model_turns", 0),
        "max_model_turns": last.get("max_model_turns", 8),
        "tool_calls": last.get("tool_calls", 0),
        "max_tool_calls": last.get("max_tool_calls", 6),
        "mode": last.get("mode"),
        "status": last.get("outcome") if finished else None,
        "level": last.get("level") if finished else None,
        "reason": last.get("reason") if finished else None,
    }


def _summary(event: dict) -> str:
    """One line of plain text about a step."""
    if event.get("tool"):
        args = event.get("args") or {}
        text = f"{event['tool']} " + " ".join(f"{k}={v}" for k, v in args.items())
    elif event["node"] == "scope":
        text = f"{event.get('project')} / {event.get('feature')}"
    else:
        text = ""
    extra = event.get("rule") or event.get("reason") or event.get("error")
    if event.get("errors"):
        extra = "; ".join(event["errors"])
    return f"{text.strip()} — {extra}" if text.strip() and extra else text.strip() or extra or ""


def steps(events: list[dict]) -> list[dict]:
    return [{"index": i, "node": e["node"], "outcome": e["outcome"], "tone": tone(e),
             "summary": _summary(e), "record": e} for i, e in enumerate(events)]
