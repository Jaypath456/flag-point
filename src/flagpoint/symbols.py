"""The functions, methods and classes defined in a project."""

from __future__ import annotations

import ast
from dataclasses import dataclass

DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True)
class Symbol:
    id: str  # "path.py:qualified.name"
    path: str
    qualname: str
    kind: str  # "function", "method" or "class"
    start: int  # the `def` or `class` line
    end: int
    comment_start: int  # first line of the comment block directly above, else `start`


def definitions(node: ast.AST, prefix: str = "", in_class: bool = False):
    """Yield (qualified name, kind, node) for every function, method and class."""
    for child in ast.iter_child_nodes(node):
        is_class = isinstance(child, ast.ClassDef)
        if is_class or isinstance(child, DEFS):
            kind = "class" if is_class else "method" if in_class else "function"
            yield f"{prefix}{child.name}", kind, child
            yield from definitions(child, f"{prefix}{child.name}.", is_class)
        else:
            yield from definitions(child, prefix, in_class)


def find_symbols(sources: dict[str, str], trees: dict[str, ast.Module]) -> dict[str, Symbol]:
    symbols = {}
    for path, tree in trees.items():
        lines = sources[path].splitlines()
        for qualname, kind, node in definitions(tree):
            first = node.lineno
            while first > 1 and lines[first - 2].lstrip().startswith("#"):
                first -= 1
            key = f"{path}:{qualname}"
            symbols[key] = Symbol(key, path, qualname, kind, node.lineno, node.end_lineno, first)
    return symbols
