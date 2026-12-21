"""Checks a gold label against the source of its project, by parsing only."""

from __future__ import annotations

import ast

from flagpoint.schemas import Gold

DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


def functions(sources: dict[str, str]) -> dict[str, ast.AST]:
    """Every function and method, keyed "path.py:qualified.name"."""
    found = {}

    def visit(path, node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, DEFS):
                found[f"{path}:{prefix}{child.name}"] = child
            named = isinstance(child, (*DEFS, ast.ClassDef))
            visit(path, child, f"{prefix}{child.name}." if named else prefix)

    for path, text in sources.items():
        if path.endswith(".py"):
            visit(path, ast.parse(text), "")
    return found


def check_gold(gold: Gold, sources: dict[str, str]) -> list[str]:
    """Return every problem found; an empty list means the label is consistent."""
    found = functions(sources)
    plan = [*gold.gate, *(item.function for item in gold.inline_gate), *gold.covered, *gold.shared]
    listed = [*plan, *gold.attention, *gold.unrelated]
    errors = [f"unknown function {f}" for f in listed if f not in found]
    errors += [f"{f} is listed twice" for f in sorted(set(listed)) if listed.count(f) > 1]
    errors += [f"{f} is not listed" for f in found if f not in listed]
    for item in gold.inline_gate:
        node = found.get(item.function)
        if node and item.line not in [n.lineno for n in ast.walk(node) if isinstance(n, ast.If)]:
            errors.append(f"line {item.line} is not an `if` inside {item.function}")
    for item in gold.settings:
        lines = sources.get(item.path, "").splitlines()
        if not (0 < item.line <= len(lines) and item.name in lines[item.line - 1]):
            errors.append(f"{item.name} is not at {item.path}:{item.line}")
    if gold.inconclusive == bool(plan):
        errors.append("an inconclusive label has no plan entries; a conclusive one has some")
    return errors
