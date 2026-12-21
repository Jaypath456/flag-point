"""What each GET address answers: plain functions of the server's folders and the query."""

from __future__ import annotations

from ui import (evidence, graphview, jobs, limits, planview, projects, results, resultview,
                traces)


class NotFound(Exception):
    pass


def _trace(server, query: dict) -> list[dict]:
    path = traces.find_trace(server.logs_dir, query.get("run", ""))
    if path is None:
        raise NotFound
    return traces.read_events(path)


def options(server, query: dict) -> dict:
    entries = projects.manifest(server.projects_dir).values()
    return {"projects": [{"id": e["id"], "description": e["description"],
                          "held_out": e["held_out"]} for e in entries],
            "scenarios": jobs.SCENARIOS}


def events(server, query: dict) -> dict:
    """Steps from `offset` on, with the graph, tool calls and result of the run so far."""
    records = _trace(server, query)
    offset = query.get("offset", "0")
    if not offset.isdigit():
        raise jobs.BadRequest("offset must be a number")
    return {"run": query["run"], "offset": len(records),
            "steps": graphview.steps(records)[int(offset):],
            "graph": graphview.graph_view(records),
            "calls": evidence.tool_calls(server.projects_dir, records),
            "result": resultview.result_view(server.projects_dir, records)}


def replay(server, query: dict) -> dict:
    """One graph per step, so the page can walk through a saved run."""
    records = _trace(server, query)
    return {"run": query["run"], "steps": graphview.steps(records),
            "frames": [graphview.graph_view(records[:i + 1]) for i in range(len(records))],
            "calls": evidence.tool_calls(server.projects_dir, records),
            "result": resultview.result_view(server.projects_dir, records)}


def plan(server, query: dict) -> dict:
    return planview.plan_view(server.projects_dir, _trace(server, query))


def project_file(server, query: dict) -> dict:
    path = query.get("path", "")
    return {"path": path, "text": projects.read_file(server.projects_dir, path)}


ROUTES = {
    "/api/options": options,
    "/api/runs": lambda server, query: traces.list_runs(server.logs_dir),
    "/api/job": lambda server, query: server.runner.status(),
    "/api/events": events,
    "/api/replay": replay,
    "/api/plan": plan,
    "/api/file": project_file,
    "/api/evaluation": lambda server, query: results.latest_results(server.results_dir),
    "/api/guardrails": lambda server, query: limits.guardrails(server.root),
}
