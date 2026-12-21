"""The limits listed in docs/architecture.md, each with the code it points at."""

from __future__ import annotations

import re
from pathlib import Path

from flagpoint.errors import PathViolation
from flagpoint.paths import safe_join

HEADING = "## Where each limit lives"
REFERENCE = re.compile(r"\[`([\w./-]+\.py):(\d+)(?:-(\d+))?`\]")
CODE_FOLDERS = ("src/", "evaluation/")


def _code(root: Path, path: str, start: int, end: int) -> list[dict]:
    """The referenced lines. Only .py files of the two code folders are opened."""
    if not path.startswith(CODE_FOLDERS):
        return []
    try:
        lines = safe_join(root, path).read_text(encoding="utf-8").splitlines()
    except (OSError, PathViolation):
        return []
    return [{"n": n, "text": lines[n - 1]} for n in range(start, min(end, len(lines)) + 1)]


def guardrails(root: Path) -> list[dict]:
    """[{title, limits: [{limit, refs: [{file, start, end, code}]}]}] in document order."""
    try:
        text = safe_join(root, "docs/architecture.md").read_text(encoding="utf-8")
    except (OSError, PathViolation):
        return []
    section = text.partition(HEADING)[2].split("\n## ")[0]
    groups: list[dict] = []
    for line in section.splitlines():
        if line.startswith("### "):
            groups.append({"title": line[4:].strip(), "limits": []})
        elif line.startswith("|") and groups:
            limit, _, where = line.strip().strip("|").partition("|")
            refs = []
            for path, first, last in REFERENCE.findall(where):
                start, end = int(first), int(last or first)
                refs.append({"file": path, "start": start, "end": end,
                             "code": _code(root, path, start, end)})
            if refs:
                groups[-1]["limits"].append({"limit": limit.strip().replace("`", ""),
                                             "refs": refs})
    return groups
