"""list_entry_points: `main`, the input loop and the command handlers."""

from __future__ import annotations

from flagpoint.callgraph import entry_points
from flagpoint.index import ProjectIndex
from flagpoint.schemas import Contract, ToolResult
from flagpoint.tools.common import evidence, function_id

TOOL_NAME = "list_entry_points"
DESCRIPTION = (
    "List where the program can be entered: main, the input loop and each command handler. "
    "Takes no arguments. Returns each one's `def` line only, not its source."
)


class ListEntryPointsArgs(Contract):
    pass


def _role(index: ProjectIndex, target: str) -> str:
    commands = [f"command '{r.command}'" for r in index.registrations if r.target == target]
    if commands:
        return ", ".join(commands)
    return "main" if index.symbols[target].qualname == "main" else "input loop"


def list_entry_points(index: ProjectIndex, args: ListEntryPointsArgs) -> ToolResult:
    items = []
    for target in entry_points(index):
        symbol = index.symbols[target]
        items.append(evidence(index, function_id(index, symbol), "signature", symbol.path,
                              symbol.start, symbol.start, note=_role(index, target)))
    return ToolResult(tool=TOOL_NAME, ok=True, evidence=items, total_matched=len(items))
