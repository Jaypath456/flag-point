"""Imports, the names each file can see, and tables that register command handlers."""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Import:
    path: str  # the importing file
    local: str  # the name it is bound to there
    module_file: str | None  # None when the module is not part of the project
    name: str | None  # None for `import module`
    line: int


@dataclass(frozen=True)
class Registration:
    registry: str
    command: str
    target: str
    path: str
    line: int


def find_imports(trees: dict[str, ast.Module]) -> tuple[Import, ...]:
    def file_of(module):
        stem = module.replace(".", "/")
        return next((f for f in (f"{stem}.py", f"{stem}/__init__.py") if f in trees), None)

    found = []
    for path, tree in trees.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found += [Import(path, a.asname or a.name, file_of(a.name), None, node.lineno)
                          for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                found += [Import(path, a.asname or a.name, file_of(node.module), a.name,
                                 node.lineno) for a in node.names]
    return tuple(found)


def visible_names(path, symbols, imports) -> tuple[dict, dict]:
    """(name -> definition id, name -> module file) as seen by one file."""
    names = {s.qualname: s.id for s in symbols.values() if s.path == path and "." not in s.qualname}
    modules = {}
    for item in (i for i in imports if i.path == path):
        if item.name is None:
            modules[item.local] = item.module_file
        elif f"{item.module_file}:{item.name}" in symbols:
            names[item.local] = f"{item.module_file}:{item.name}"
    return names, modules


def find_registrations(trees, symbols, imports) -> tuple[Registration, ...]:
    """Top-level dicts that map command names to functions, such as COMMANDS."""
    found = []
    for path, tree in trees.items():
        names, _ = visible_names(path, symbols, imports)
        for node in tree.body:
            if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)):
                continue
            pairs = list(zip(node.value.keys, node.value.values))
            if pairs and all(isinstance(k, ast.Constant) and isinstance(v, ast.Name)
                             and v.id in names for k, v in pairs):
                found += [Registration(node.targets[0].id, str(k.value), names[v.id], path,
                                       v.lineno) for k, v in pairs]
    return tuple(found)
