"""find_references: every line that calls a function, or registers it as a command."""

from __future__ import annotations

from pydantic import Field

from flagpoint.callgraph import function_for
from flagpoint.index import ProjectIndex
from flagpoint.paths import is_test_path
from flagpoint.schemas import Contract, ToolResult
from flagpoint.tools.common import evidence, find_symbol, line_id

TOOL_NAME = "find_references"
DESCRIPTION = (
    "List the call sites of a function or class, tests included, with the caller and any `if` "
    "branch the call sits in. `symbol` is an ID or a name, as for inspect_symbol."
)
MAX_REFERENCES = 20


class FindReferencesArgs(Contract):
    symbol: str = Field(min_length=1, max_length=200)


def _sites(index: ProjectIndex, wanted: str) -> dict[tuple[str, int], str]:
    """(path, line) -> description, for calls of `wanted` and command registrations."""
    sites = {}
    for r in index.registrations:
        if r.target == wanted:
            sites[r.path, r.line] = f"registered as command '{r.command}' in {r.registry}"
    for call in index.calls:
        if wanted not in (call.target, function_for(index, call.target)):
            continue
        note = f"called from {call.caller}" + (" (test)" if is_test_path(call.path) else "")
        if call.branches:
            note += f"; inside the `if` at line {call.branches[-1]}"
        if call.registry:
            note += f"; through the command table {call.registry}"
        sites[call.path, call.line] = note
    return sites


def find_references(index: ProjectIndex, args: FindReferencesArgs) -> ToolResult:
    symbol, problem = find_symbol(index, args.symbol)
    if symbol is None:
        return ToolResult(tool=TOOL_NAME, ok=False, error=problem)
    sites = _sites(index, symbol.id)
    items = [evidence(index, line_id(index, path, line), "call_site", path, line, line, note=note)
             for (path, line), note in sorted(sites.items())[:MAX_REFERENCES]]
    return ToolResult(tool=TOOL_NAME, ok=True, evidence=items, total_matched=len(sites),
                      truncated=len(sites) > len(items))
