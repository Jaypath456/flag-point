"""Works out, by parsing only, which project definition a called name refers to."""

from __future__ import annotations

import ast

from flagpoint.symbols import DEFS

SCOPES = (*DEFS, ast.ClassDef)


def walk(node: ast.AST, branches: tuple[int, ...] = ()):
    """Yield (node, enclosing `if` lines) for one scope, skipping nested definitions."""
    yield node, branches
    for field, value in ast.iter_fields(node):
        for child in value if isinstance(value, list) else [value]:
            if field != "decorator_list" and isinstance(child, ast.AST):
                if not isinstance(child, SCOPES):
                    inside = isinstance(node, ast.If) and field == "body"
                    yield from walk(child, (*branches, node.lineno) if inside else branches)


class Scope:
    """Resolves names used inside one function, or at the top level of one file."""

    def __init__(self, node, symbols, names, modules, owner=None):
        self.symbols, self.names, self.modules, self.owner = symbols, names, modules, owner
        nodes = [n for n, _ in walk(node)]
        self.local = {n.arg for n in nodes if isinstance(n, ast.arg)}
        if isinstance(node, DEFS):
            stores = (n for n in nodes if isinstance(n, ast.Name))
            self.local |= {n.id for n in stores if isinstance(n.ctx, ast.Store)}
        self.types = {}  # variable -> class id, from `name = ClassName(...)`
        for n in nodes:
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
                made = self.resolve(n.value.func)
                if made in symbols and symbols[made].kind == "class":
                    self.types.update({t.id: made for t in n.targets if isinstance(t, ast.Name)})

    def member(self, class_id: str, name: str) -> str | None:
        target = f"{class_id}.{name}"
        return target if target in self.symbols else None

    def only_method(self, name: str) -> str | None:
        """For a receiver of unknown type: the method of that name, if exactly one class has it."""
        found = [s.id for s in self.symbols.values()
                 if s.kind == "method" and s.qualname.endswith(f".{name}")]
        return found[0] if len(found) == 1 else None

    def resolve(self, func: ast.expr) -> str | None:
        if isinstance(func, ast.Name):
            return None if func.id in self.local else self.names.get(func.id)
        if not isinstance(func, ast.Attribute):
            return None
        base, name = func.value, func.attr
        if isinstance(base, ast.Name):
            if base.id in ("self", "cls") and self.owner:
                return self.member(self.owner, name)
            if base.id in self.types:
                return self.member(self.types[base.id], name)
            if base.id in self.modules and base.id not in self.local:
                target = f"{self.modules[base.id]}:{name}"
                return target if target in self.symbols else None
            if base.id in self.names and base.id not in self.local:
                return self.member(self.names[base.id], name)
        if isinstance(base, ast.Call):
            made = self.resolve(base.func)
            return self.member(made, name) if made else None
        return None if isinstance(base, ast.Constant) else self.only_method(name)
