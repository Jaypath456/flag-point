"""Read-only access to registered projects through the manifest."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from flagpoint.errors import ChecksumMismatch, UnknownProject
from flagpoint.paths import PROJECTS_DIR, safe_join
from flagpoint.schemas import Manifest, ManifestEntry

MANIFEST_NAME = "manifest.json"
IGNORED = {"__pycache__", ".pytest_cache", ".DS_Store"}


@dataclass(frozen=True)
class Project:
    entry: ManifestEntry
    root: Path
    sources: dict[str, str]  # relative path -> verified text


def load_manifest(projects_dir: Path = PROJECTS_DIR) -> Manifest:
    return Manifest.model_validate_json(safe_join(projects_dir, MANIFEST_NAME).read_bytes())


def read_files(root: Path) -> dict[str, bytes]:
    """Every file of a project, keyed by relative path. Caches are skipped."""
    found = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_file() and not IGNORED.intersection(relative.parts):
            found[relative.as_posix()] = safe_join(root, relative).read_bytes()
    return found


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_project(project_id: str, projects_dir: Path = PROJECTS_DIR) -> Project:
    """Return a registered project, verified: no file changed, added or missing."""
    entries = load_manifest(projects_dir).projects
    entry = next((e for e in entries if e.id == project_id), None)
    if entry is None:
        raise UnknownProject(f"project not registered: {project_id!r}")

    root = safe_join(projects_dir, entry.path)
    files = read_files(root)
    actual = {name: sha256(data) for name, data in files.items()}
    if actual != entry.files:
        names = actual.keys() | entry.files.keys()
        differing = sorted(n for n in names if actual.get(n) != entry.files.get(n))
        raise ChecksumMismatch(f"{project_id}: files differ from the manifest: {differing}")
    # The text returned is decoded from the same bytes that were hashed.
    sources = {name: data.decode("utf-8") for name, data in files.items()}
    return Project(entry=entry, root=root, sources=sources)
