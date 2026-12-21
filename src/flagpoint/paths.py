"""Repository folders and the safe-path helper that confines file access."""

from __future__ import annotations

from pathlib import Path, PurePosixPath, PureWindowsPath

from flagpoint.errors import PathViolation

REPO_ROOT: Path = Path(__file__).resolve().parents[2]
PROJECTS_DIR: Path = REPO_ROOT / "projects"
OUTPUT_DIR: Path = REPO_ROOT / "output"
LOGS_DIR: Path = REPO_ROOT / "logs"
EVALUATION_DIR: Path = REPO_ROOT / "evaluation"
GOLD_DIR: Path = EVALUATION_DIR / "gold"


def safe_join(root: Path, relative: str | Path) -> Path:
    """Join `relative` onto `root`, resolve it, and refuse anything that escapes `root`.

    Rejects empty paths, NUL bytes, absolute paths (POSIX, UNC or drive-letter),
    any `..` component (forward- or back-slash separated), symlinks that lead
    outside `root`, and any result under GOLD_DIR.
    """
    raw = str(relative)
    if not raw or "\x00" in raw:
        raise PathViolation(f"invalid path: {raw!r}")

    win, posix = PureWindowsPath(raw), PurePosixPath(raw.replace("\\", "/"))
    if win.drive or win.root or posix.is_absolute():
        raise PathViolation(f"absolute paths are not allowed: {raw!r}")
    if ".." in posix.parts:
        raise PathViolation(f"parent traversal is not allowed: {raw!r}")

    root_resolved = Path(root).resolve()
    candidate = (root_resolved / Path(*posix.parts)).resolve()
    if not candidate.is_relative_to(root_resolved):
        raise PathViolation(f"path escapes {root_resolved}: {raw!r}")
    if candidate.is_relative_to(GOLD_DIR.resolve()):
        raise PathViolation("access to evaluation/gold is forbidden")
    return candidate


def is_test_path(relative: str) -> bool:
    """Whether a project-relative path is test code (tests/, test_*.py or conftest.py)."""
    parts = relative.split("/")
    return "tests" in parts[:-1] or parts[-1] == "conftest.py" or parts[-1].startswith("test_")
