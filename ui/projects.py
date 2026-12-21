"""Read-only access to files under projects/, and where each function starts and ends."""

from __future__ import annotations

import ast
import json
from pathlib import Path

from flagpoint.errors import PathViolation
from flagpoint.paths import safe_join
from flagpoint.symbols import Symbol, find_symbols

IGNORED = {"__pycache__"}


def manifest(projects_dir: Path) -> dict[str, dict]:
    """Project id -> its manifest entry."""
    data = json.loads(safe_join(projects_dir, "manifest.json").read_text(encoding="utf-8"))
    return {entry["id"]: entry for entry in data["projects"]}


def read_file(projects_dir: Path, relative: str) -> str:
    """The text of one file under projects/. Raises PathViolation or FileNotFoundError.

    safe_join refuses absolute paths, `..` and links that lead outside. Hidden files are
    refused as well, so a settings file placed under projects/ is still never served.
    """
    path = safe_join(projects_dir, relative)
    inside = path.relative_to(projects_dir.resolve())
    if any(part.startswith(".") for part in inside.parts):
        raise PathViolation(f"hidden files are not served: {relative!r}")
    if not path.is_file():
        raise FileNotFoundError(relative)
    return path.read_text(encoding="utf-8")


def python_files(projects_dir: Path, project: str) -> list[str]:
    """The registered .py files of one project, relative to its root."""
    entry = manifest(projects_dir).get(project)
    if entry is None:
        return []
    return sorted(name for name in entry["files"]
                  if name.endswith(".py") and not IGNORED.intersection(name.split("/")))


def read_source(projects_dir: Path, project: str, path: str) -> str | None:
    """One file of a registered project, or None when it cannot be read."""
    entry = manifest(projects_dir).get(project)
    if entry is None:
        return None
    try:
        return read_file(projects_dir / entry["path"], path)
    except (OSError, ValueError, PathViolation):
        return None


def functions(path: str, text: str) -> dict[str, Symbol]:
    """Qualified name -> symbol for one file, parsed the way the agent parses it."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {}
    return {s.qualname: s for s in find_symbols({path: text}, {path: tree}).values()}
