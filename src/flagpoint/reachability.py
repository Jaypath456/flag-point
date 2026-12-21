"""Call-graph checks of a plan (docs/plan.md section 8). Test files are left out."""

from __future__ import annotations

from flagpoint.callgraph import calls_to, entry_points, reachable_from
from flagpoint.calls import Call
from flagpoint.index import ProjectIndex
from flagpoint.schemas import GatePlan


def _site(call: Call) -> str:
    return f"{call.caller} at {call.path}:{call.line}"


def _bad_gate(fn: str, is_entry_point: bool) -> str:
    """Why `fn`, which is not a command handler, cannot be gated at the top."""
    if is_entry_point:  # main or the input loop
        return (f"gate {fn} would switch off the whole program. Use an inline_gate on the `if` "
                "inside it that starts the feature, or gate the feature's command handler if it "
                "has one")
    return (f"gate {fn} is not a command handler. Use an inline_gate on the caller's `if`, or "
            "mark it covered or shared")


def check_reachability(plan: GatePlan, index: ProjectIndex) -> list[str]:
    """Return what the call graph contradicts. Only conclusive plans claim anything."""
    if plan.status != "conclusive":
        return []
    gates = {e.function for e in plan.gate}
    covered = {e.function for e in plan.covered}
    branches = {(e.function, e.line) for e in plan.inline_gate}
    entries = entry_points(index)

    def outside(fn: str) -> list[Call]:
        """Calls that still happen with the feature off: not from feature code."""
        return [c for c in calls_to(index, fn)
                if c.caller not in gates | covered
                and not any((c.caller, line) in branches for line in c.branches)]

    handlers = {r.target for r in index.registrations}
    errors = [_bad_gate(fn, fn in entries) for fn in sorted(gates - handlers)]
    errors += [f"covered {fn} is also called outside the feature, by {_site(outside(fn)[0])}"
               for fn in sorted(covered) if outside(fn)]
    errors += [f"shared {e.function} has no caller outside the feature"
               for e in plan.shared if not outside(e.function)]
    leaked = {}
    for entry in entries:
        for fn in reachable_from(index, entry, gates | branches) & covered:
            leaked.setdefault(fn, entry)
    errors += [f"leak: covered {fn} can still be reached from entry point {entry} with the "
               "feature off" for fn, entry in sorted(leaked.items())]
    return errors
