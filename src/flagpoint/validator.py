"""Evidence and consistency checks of a plan (docs/plan.md section 8)."""

from __future__ import annotations

import ast
import re
from collections import Counter

from flagpoint.index import ProjectIndex
from flagpoint.schemas import FUNCTION_ID_FORM, Evidence, GatePlan
from flagpoint.symbols import Symbol
from flagpoint.tools.common import MAX_SOURCE_LINES
from flagpoint.untrusted import show_value

CATEGORIES = ("gate", "inline_gate", "covered", "shared", "attention")
MAX_INCONCLUSIVE_CONFIDENCE = 0.5

Ledger = dict[str, Evidence]


def flagged_lines(ledger: Ledger) -> set[str]:
    return {line for item in ledger.values() for line in item.flagged}


def _last_shown(item: Evidence) -> int:
    """Long source is cut, so the lines after the limit were never seen."""
    return min(item.end, item.start + MAX_SOURCE_LINES - 1)


def _line_of(evidence_id: str, project: str) -> tuple[str, int] | None:
    found = re.fullmatch(rf"{re.escape(project)}:L:(.+):(\d{{1,6}})", evidence_id)
    return (found[1], int(found[2])) if found else None


def _in_source(path: str, line: int, ledger: Ledger) -> bool:
    return any(item.kind == "source" and item.path == path and item.start <= line <= _last_shown(item)
               for item in ledger.values())


def _returned(evidence_id: str, project: str, ledger: Ledger) -> bool:
    """A tool returned the ID itself, or the line it names inside some source."""
    line = _line_of(evidence_id, project)
    return evidence_id in ledger or bool(line and _in_source(*line, ledger))


def _shows_source(evidence_id: str, symbol: Symbol, project: str, ledger: Ledger) -> bool:
    if line := _line_of(evidence_id, project):
        path, number = line
        return (path == symbol.path and symbol.start <= number <= symbol.end
                and _in_source(path, number, ledger))
    item = ledger.get(evidence_id)
    return bool(item and item.kind == "source" and item.path == symbol.path
                and item.start <= symbol.start <= _last_shown(item))


def _if_lines(index: ProjectIndex, symbol: Symbol) -> set[int]:
    tree = ast.parse(index.sources[symbol.path])
    return {node.lineno for node in ast.walk(tree)
            if isinstance(node, ast.If) and symbol.start <= node.lineno <= symbol.end}


def _if_hint(lines: set[int]) -> str:
    if not lines:
        return "the function has no `if` statement"
    numbers = ", ".join(map(str, sorted(lines)))
    return f"the `if` statements of this function are on lines {numbers}"


def _citation_errors(cited: list[str], project: str, ledger: Ledger) -> list[str]:
    errors = [f"{show_value(i)} was not returned by a tool in this run; cite an evidence ID as a "
              f"tool returned it, or {project}:L:path.py:line for a line of returned source"
              for i in dict.fromkeys(cited) if not _returned(i, project, ledger)]
    errors += [f"{show_value(i)} is cited {n} times; cite each ID once"
               for i, n in Counter(cited).items() if n > 1]
    errors += [f"{show_value(i)} is a flagged line and cannot be cited"
               for i in dict.fromkeys(cited) if i in flagged_lines(ledger)]
    return errors


def validate_plan(plan: GatePlan, project: str, index: ProjectIndex, ledger: Ledger) -> list[str]:
    """Return every problem found; an empty list means the plan is backed by this run."""
    entries = [(category, e) for category in CATEGORIES for e in getattr(plan, category)]
    errors = _citation_errors([i for _, e in entries for i in e.evidence], project, ledger)
    for category, entry in entries:
        name = show_value(entry.function)
        symbol = index.symbols.get(entry.function)
        if symbol is None or symbol.kind == "class":
            errors.append(f"{category} {name} is not a function in this project; a function ID "
                          f"is {FUNCTION_ID_FORM}")
            continue
        if category not in ("gate", "inline_gate"):
            continue
        if not any(_shows_source(i, symbol, project, ledger) for i in entry.evidence):
            cited = ", ".join(map(show_value, entry.evidence))
            errors.append(f"{category} {name} cites nothing that shows its source; it cited "
                          f"{cited}, expected the ID of returned source for this function, or "
                          "a line of that source")
        if category == "inline_gate":
            if_lines = _if_lines(index, symbol)
            if not symbol.start <= entry.line <= symbol.end:
                errors.append(f"inline_gate {name}: line {entry.line} is outside the function, "
                              f"which is lines {symbol.start} to {symbol.end}; "
                              f"{_if_hint(if_lines)}")
            elif entry.line not in if_lines:
                errors.append(f"inline_gate {name}: line {entry.line} is not an `if` statement; "
                              f"{_if_hint(if_lines)}")
    errors += [f"{show_value(f)} is listed {n} times; give each function one category"
               for f, n in Counter(e.function for _, e in entries).items() if n > 1]
    if plan.status == "conclusive" and not (plan.gate or plan.inline_gate):
        errors.append("a conclusive plan needs at least one gate or inline_gate")
    if plan.status == "inconclusive":
        if plan.confidence > MAX_INCONCLUSIVE_CONFIDENCE:
            errors.append(f"an inconclusive plan has confidence at most "
                          f"{MAX_INCONCLUSIVE_CONFIDENCE}, not {plan.confidence:g}")
        if entries:
            listed = ", ".join(show_value(e.function) for _, e in entries[:5])
            errors.append(f"an inconclusive plan has empty lists, but this one lists {listed}")
    return errors
