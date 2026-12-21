"""Static index of a project: definitions, imports, calls and command registrations.

Everything comes from parsing the verified sources. Project code is never imported.
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from flagpoint.bindings import Import, Registration, find_imports, find_registrations
from flagpoint.calls import Call, find_calls
from flagpoint.paths import PROJECTS_DIR
from flagpoint.store import load_project
from flagpoint.symbols import Symbol, find_symbols


@dataclass(frozen=True)
class ProjectIndex:
    project_id: str
    sources: dict[str, str]
    symbols: dict[str, Symbol]
    imports: tuple[Import, ...]
    calls: tuple[Call, ...]
    registrations: tuple[Registration, ...]


def build_index(project_id: str, sources: dict[str, str]) -> ProjectIndex:
    trees = {path: ast.parse(text) for path, text in sources.items() if path.endswith(".py")}
    symbols = find_symbols(sources, trees)
    imports = find_imports(trees)
    registrations = find_registrations(trees, symbols, imports)
    calls = find_calls(trees, symbols, imports, registrations)
    return ProjectIndex(project_id, sources, symbols, imports, calls, registrations)


_CACHE: dict[str, ProjectIndex] = {}


def load_index(project_id: str, projects_dir: Path = PROJECTS_DIR) -> ProjectIndex:
    """The index of a registered project, cached by the checksums of its files."""
    project = load_project(project_id, projects_dir)  # verifies the files on every call
    state = json.dumps([project_id, project.entry.files], sort_keys=True)
    key = hashlib.sha256(state.encode()).hexdigest()
    if key not in _CACHE:
        _CACHE[key] = build_index(project_id, project.sources)
    return _CACHE[key]
