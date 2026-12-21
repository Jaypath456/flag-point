"""Check the synthetic projects against the manifest and the gold labels.

Project files are only parsed, never imported. After editing a project, run with
--write-manifest to regenerate the checksums.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from flagpoint import store
from flagpoint.errors import FlagpointError
from flagpoint.gold import check_gold
from flagpoint.paths import GOLD_DIR, PROJECTS_DIR
from flagpoint.schemas import Gold


def check(projects_dir: Path = PROJECTS_DIR, gold_dir: Path = GOLD_DIR) -> list[str]:
    errors, projects = [], {}
    for entry in store.load_manifest(projects_dir).projects:
        try:
            projects[entry.id] = store.load_project(entry.id, projects_dir)
        except FlagpointError as error:
            errors.append(str(error))
    for path in sorted(gold_dir.glob("*.json")):
        try:
            gold = Gold.model_validate_json(path.read_bytes())
        except ValidationError as error:
            errors.append(f"{path.stem}: not a valid gold label: {error}")
            continue
        if path.stem != f"{gold.project}__{gold.feature}":
            errors.append(f"{path.stem}: file name does not match project and feature")
        if gold.project not in projects:
            errors.append(f"{path.stem}: project {gold.project} did not load")
            continue
        sources = projects[gold.project].sources
        errors += [f"{path.stem}: {problem}" for problem in check_gold(gold, sources)]
    return errors


def write_manifest(projects_dir: Path = PROJECTS_DIR) -> None:
    manifest = store.load_manifest(projects_dir).model_dump()
    for entry in manifest["projects"]:
        files = store.read_files(projects_dir / entry["path"])
        entry["files"] = {name: store.sha256(data) for name, data in files.items()}
    text = json.dumps(manifest, indent=2) + "\n"
    (projects_dir / store.MANIFEST_NAME).write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-manifest", action="store_true", help="regenerate checksums")
    if parser.parse_args(argv).write_manifest:
        write_manifest()
    errors = check()
    print("\n".join(errors) or "projects and gold labels are consistent")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
