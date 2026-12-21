"""The nodes around the read tools: scope, seed, guard and execute."""

from __future__ import annotations

import time

from flagpoint.guardrails import call_key, check_request_scope, check_tool_call
from flagpoint.index import load_index
from flagpoint.prompt import build_system_prompt, build_user_message
from flagpoint.schemas import Evidence, ToolResult
from flagpoint.tools import run_tool
from flagpoint.untrusted import wrap_untrusted
from flagpoint.workflow_state import Context, WorkflowState, stop

TOOLS_CLOSED_MESSAGE = (
    "Tools are now closed. Reply with your final_plan, citing only evidence already returned. "
    'If you cannot find the feature, use status "inconclusive", confidence at most 0.5 and '
    "empty lists.")


def scope(ctx: Context, s: WorkflowState) -> dict:
    refusal = check_request_scope(s["project"], s["feature"], s["hint"])
    request = dict(project=s["project"], feature=s["feature"], hint=s["hint"])
    if refusal:
        ctx.trace.event("scope", refusal.status, s, rule=refusal.rule, **request)
        reason = f"{refusal.rule}: {refusal.reason}"
        return stop(refusal.status, reason)
    ctx.trace.event("scope", "allowed", s, **request)
    ctx.index = load_index(s["project"])
    s["messages"] = [
        {"role": "system", "content": build_system_prompt(ctx.budget)},
        {"role": "user", "content": build_user_message(s["project"], s["feature"], s["hint"])}]
    return {"route": "seed"}


def budget_line(ctx: Context, s: WorkflowState) -> str:
    """Written by code, so it sits outside the untrusted block."""
    return (f"[Budget] tool calls {s['tool_calls']}/{ctx.budget.max_tool_calls}, model turns "
            f"{s['model_turns']}/{ctx.budget.max_model_turns}, plan due on turn "
            f"{ctx.budget.tool_turns + 1}")


def record_evidence(ledger: dict[str, Evidence], result: ToolResult) -> None:
    """Keep one entry per ID: the version that showed the source, with every flag seen."""
    for item in result.evidence:
        old = ledger.get(item.evidence_id)
        keep = old if old and (old.kind == "source" or item.kind != "source") else item
        flagged = tuple(dict.fromkeys((*(old.flagged if old else ()), *item.flagged)))
        ledger[item.evidence_id] = keep.model_copy(update={"flagged": flagged})


def _reply(ctx: Context, s: WorkflowState, result: ToolResult) -> None:
    content = wrap_untrusted(result) + "\n" + budget_line(ctx, s)
    s["messages"].append({"role": "user", "content": content})


def run_call(ctx: Context, s: WorkflowState, node: str, tool: str, args: dict) -> dict | None:
    """Run one allowed call, retrying a transient failure once.

    Returns None when the model has its answer, or the update that ends the run.
    """
    key = call_key(tool, args)
    if key in s["calls"]:
        ctx.trace.event(node, "reused", s, tool=tool, args=args)
        _reply(ctx, s, s["calls"][key])
        return None
    if tool in s["disabled_tools"]:  # counted as an attempt; nothing is read
        s["tool_calls"] += 1
        s["calls"][key] = ToolResult(tool=tool, ok=False, error="unavailable for this run")
        _reply(ctx, s, s["calls"][key])
        ctx.trace.event(node, "unavailable", s, tool=tool, args=args)
        return None
    for retried in (False, True):
        s["tool_calls"] += 1
        started = time.perf_counter()
        try:
            result = run_tool(ctx.index, tool, args)
        except (TimeoutError, ConnectionError):
            ctx.trace.event(node, "transient_failure", s, tool=tool, args=args,
                            latency_ms=(time.perf_counter() - started) * 1000)
            if retried or s["tool_calls"] >= ctx.budget.max_tool_calls:
                break
            continue
        except Exception:  # the message could carry project text, so it is dropped
            ctx.trace.event(node, "failure", s, tool=tool, args=args)
            return stop("tool_failed", f"The {tool} tool failed.")
        record_evidence(s["evidence_ledger"], result)
        s["calls"][key] = result
        _reply(ctx, s, result)
        ctx.trace.event(node, "ok" if result.ok else "error", s, tool=tool, args=args,
                        latency_ms=(time.perf_counter() - started) * 1000, error=result.error,
                        evidence_count=len(result.evidence),
                        evidence=[e.evidence_id for e in result.evidence],
                        flagged=sorted({line for e in result.evidence for line in e.flagged}))
        return None
    return stop("tool_failed", f"The {tool} tool was unavailable.")


def seed(ctx: Context, s: WorkflowState) -> dict:
    """The two calls code makes before the first model turn. They count against the budget."""
    for tool, args in (("list_entry_points", {}), ("search_code", {"query": s["feature"]})):
        if failed := run_call(ctx, s, "seed", tool, args):
            return failed
    return {"route": "model"}


def guard(ctx: Context, s: WorkflowState) -> dict:
    action = s["action"]
    decision = check_tool_call(action, s, ctx.budget)
    details = dict(tool=action.tool, args=action.args, reason=decision.reason or None)
    if decision.verdict == "halt":
        ctx.trace.event("guard", "blocked", s, **details)
        return stop("halted", f"Halted: {decision.reason}.")
    if s["repairs"]:
        ctx.trace.event("guard", "tool_during_repair", s, **details)
        return stop("validation_failed", "A tool was requested instead of a repaired plan.")
    if decision.verdict == "closed":
        s["tools_closed"] = True
        s["messages"].append({"role": "user", "content": "Tool not run. " + TOOLS_CLOSED_MESSAGE})
        ctx.trace.event("guard", "not_run", s, **details)
        return {"route": "model"}
    if decision.verdict == "invalid":  # counted, but never dispatched
        s["tool_calls"] += 1
        note = f"Tool refused: {decision.reason}\n{budget_line(ctx, s)}"
        s["messages"].append({"role": "user", "content": note})
        ctx.trace.event("guard", "invalid_arguments", s, **details)
        return {"route": "model"}
    ctx.trace.event("guard", "allowed", s, **details)
    return {"route": "execute"}


def execute(ctx: Context, s: WorkflowState) -> dict:
    action = s["action"]
    return run_call(ctx, s, "execute", action.tool, action.args) or {"route": "model"}
