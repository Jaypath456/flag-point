"""Every call site in a project, with the `if` branches it sits in."""

from __future__ import annotations

import ast
from dataclasses import dataclass

from flagpoint.bindings import visible_names
from flagpoint.resolve import Scope, walk
from flagpoint.symbols import DEFS


@dataclass(frozen=True)
class Call:
    caller: str  # a function id, or "path.py:<module>"
    target: str  # the id of a function or class
    path: str
    line: int
    branches: tuple[int, ...]  # lines of the `if` statements whose body holds the call
    registry: str | None = None  # set when the call goes through a command table


def _looked_up(node: ast.AST) -> str | None:
    """The table name in `TABLE[key]` or `TABLE.get(key)`."""
    if isinstance(node, ast.Subscript):
        base = node.value
    elif isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "get":
        base = node.func.value
    else:
        return None
    return base.id if isinstance(base, ast.Name) else None


def find_calls(trees, symbols, imports, registrations) -> tuple[Call, ...]:
    found = []
    functions = {(s.path, s.start): s for s in symbols.values() if s.kind != "class"}
    for path, tree in trees.items():
        names, modules = visible_names(path, symbols, imports)
        for node in [tree, *(n for n in ast.walk(tree) if isinstance(n, DEFS))]:
            symbol = functions.get((path, getattr(node, "lineno", 0)))
            caller = symbol.id if symbol else f"{path}:<module>"
            method = symbol and symbol.kind == "method"
            owner = symbol.id.rsplit(".", 1)[0] if method else None
            scope = Scope(node, symbols, names, modules, owner)
            for child, branches in walk(node):
                if isinstance(child, ast.Call) and (target := scope.resolve(child.func)):
                    found.append(Call(caller, target, path, child.lineno, branches))
                table = _looked_up(child)
                # A lookup in a command table can reach any handler registered in it.
                found += [Call(caller, r.target, path, child.lineno, branches, table)
                          for r in registrations if r.path == path and r.registry == table]
    return tuple(found)
