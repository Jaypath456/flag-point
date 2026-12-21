"""Shared by the read tools: evidence IDs, numbered source and symbol lookup."""

from __future__ import annotations

from flagpoint.untrusted import is_instruction
from flagpoint.index import ProjectIndex
from flagpoint.schemas import FUNCTION_ID_FORM, Evidence
from flagpoint.symbols import Symbol

MAX_SOURCE_LINES = 80
MAX_LINE_CHARS = 200
MAX_CANDIDATES = 5


def function_id(index: ProjectIndex, symbol: Symbol) -> str:
    return f"{index.project_id}:F:{symbol.id}"


def line_id(index: ProjectIndex, path: str, line: int) -> str:
    return f"{index.project_id}:L:{path}:{line}"


def evidence(index, evidence_id, kind, path, start, end, note="", matched=()) -> Evidence:
    """Evidence for lines `start` to `end`, with instruction-like lines flagged."""
    lines = index.sources[path].splitlines()[start - 1 : min(end, start - 1 + MAX_SOURCE_LINES)]
    flagged = [line_id(index, path, n) for n, text in enumerate(lines, start) if is_instruction(text)]
    if is_instruction(note):
        flagged.append(evidence_id)
    text = "\n".join(f"{n}: {line[:MAX_LINE_CHARS]}" for n, line in enumerate(lines, start))
    return Evidence(evidence_id=evidence_id, kind=kind, path=path, start=start, end=end,
                    text=text, note=note, matched=tuple(matched), flagged=tuple(flagged))


def find_symbol(index: ProjectIndex, wanted: str) -> tuple[Symbol | None, str | None]:
    """(symbol, None), or (None, why). Takes an ID, a qualified name or a unique short name."""
    wanted = wanted.strip().removeprefix(f"{index.project_id}:F:")
    if wanted in index.symbols:
        return index.symbols[wanted], None
    found = [s for s in index.symbols.values() if s.qualname == wanted]
    found = found or [s for s in index.symbols.values() if s.qualname.split(".")[-1] == wanted]
    if len(found) == 1:
        return found[0], None
    if not found:
        return None, f"unknown symbol; expected {FUNCTION_ID_FORM}, or a unique short name"
    names = ", ".join(sorted(s.id for s in found)[:MAX_CANDIDATES])
    return None, f"ambiguous symbol; use one of: {names}"
