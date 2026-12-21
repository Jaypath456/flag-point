"""inspect_symbol: the source of one function or class, with line numbers."""

from __future__ import annotations

from pydantic import Field

from flagpoint.index import ProjectIndex
from flagpoint.schemas import Contract, ToolResult
from flagpoint.tools.common import MAX_SOURCE_LINES, evidence, find_symbol, function_id

TOOL_NAME = "inspect_symbol"
DESCRIPTION = (
    "Show one function, method or class with line numbers, including the comment above it. "
    "`symbol` is an ID such as pricing.py:apply_discount, or a name such as Wizard.back."
)


class InspectSymbolArgs(Contract):
    symbol: str = Field(min_length=1, max_length=200)


def inspect_symbol(index: ProjectIndex, args: InspectSymbolArgs) -> ToolResult:
    symbol, problem = find_symbol(index, args.symbol)
    if symbol is None:
        return ToolResult(tool=TOOL_NAME, ok=False, error=problem)
    item = evidence(index, function_id(index, symbol), "source", symbol.path,
                    symbol.comment_start, symbol.end)
    return ToolResult(tool=TOOL_NAME, ok=True, evidence=[item], total_matched=1,
                      truncated=symbol.end - symbol.comment_start + 1 > MAX_SOURCE_LINES)
