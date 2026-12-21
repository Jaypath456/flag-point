"""The call graph of a project's own code. Calls made by test files are left out."""

from __future__ import annotations

from flagpoint.calls import Call
from flagpoint.index import ProjectIndex
from flagpoint.paths import is_test_path

ENTRY_NAMES = ("main", "run")  # the program's start and its input loop


def function_for(index: ProjectIndex, target: str) -> str:
    """Creating an instance calls the class's __init__, when it defines one."""
    init = f"{target}.__init__"
    return init if init in index.symbols else target


def _calls(index: ProjectIndex):
    return (call for call in index.calls if not is_test_path(call.path))


def calls_to(index: ProjectIndex, fn: str) -> list[Call]:
    return [c for c in _calls(index) if function_for(index, c.target) == fn]


def callers(index: ProjectIndex, fn: str) -> set[str]:
    return {c.caller for c in calls_to(index, fn)}


def callees(index: ProjectIndex, fn: str) -> set[str]:
    return {function_for(index, c.target) for c in _calls(index) if c.caller == fn}


def entry_points(index: ProjectIndex) -> list[str]:
    """`main`, `run` and every command handler. Class methods are not entry points."""
    named = {s.id for s in index.symbols.values()
             if s.kind == "function" and s.qualname in ENTRY_NAMES}
    handlers = {r.target for r in index.registrations}
    return sorted(i for i in named | handlers if not is_test_path(index.symbols[i].path))


def reachable_from(index: ProjectIndex, entry: str, blocked: set = frozenset()) -> set[str]:
    """Functions that can run starting at `entry`, without passing anything in `blocked`.

    `blocked` holds function ids (gates) and (function id, `if` line) pairs (inline gates).
    """
    if entry in blocked:
        return set()
    seen, waiting = {entry}, [entry]
    while waiting:
        current = waiting.pop()
        for call in _calls(index):
            if call.caller != current or any((current, line) in blocked for line in call.branches):
                continue
            target = function_for(index, call.target)
            if target not in blocked and target not in seen:
                seen.add(target)
                waiting.append(target)
    return seen
