"""The nodes around the model: model, validate, reachability, repair and finish."""

from __future__ import annotations

import time

from flagpoint.actions import looks_like_plan, parse_action
from flagpoint.errors import ConfigError, SchemaError, TransientLLMError
from flagpoint.nodes_tools import TOOLS_CLOSED_MESSAGE
from flagpoint.outcome import service_level
from flagpoint.reachability import check_reachability
from flagpoint.schemas import FinalPlanAction, GatePlan, plan_sha256
from flagpoint.validator import flagged_lines, validate_plan
from flagpoint.workflow_state import Context, WorkflowState, stop

MAX_REPAIR_IDS = 40
MAX_SUMMARY_CHARS = 600


def model(ctx: Context, s: WorkflowState) -> dict:
    """One model call. The schedule is enforced here, not only asked for in the prompt."""
    if s["model_turns"] >= ctx.budget.max_model_turns:
        return stop("budget_exceeded", "No model turns are left.")
    if not (s["tools_closed"] or s["repairs"]) and s["model_turns"] >= ctx.budget.tool_turns:
        s["tools_closed"] = True
        s["messages"].append({"role": "user", "content": TOOLS_CLOSED_MESSAGE})
        ctx.trace.event("model", "tools_closed", s)
    try:
        ctx.llm = ctx.llm or ctx.connect()
    except ConfigError as error:
        return stop("config_error", str(error))
    s["model_turns"] += 1
    started = time.perf_counter()

    def record(outcome: str, **details) -> None:
        ctx.trace.event("model", outcome, s, latency_ms=(time.perf_counter() - started) * 1000,
                        **details)

    try:
        raw = ctx.llm.complete(list(s["messages"]))
    except TransientLLMError as error:
        record("transient_failure", error=str(error))
        if s["model_retry"]:
            return stop("model_failed", "The model was unavailable after one retry.")
        if s["model_turns"] >= ctx.budget.max_model_turns:
            return stop("budget_exceeded", "No model turns are left for a retry.")
        return {"model_retry": 1, "route": "model"}
    except ConfigError as error:
        record("configuration_failure", error=str(error))
        return stop("config_error", str(error))
    except Exception:  # the message could quote the key, so it is dropped
        record("unexpected_failure")
        return stop("model_failed", "Unexpected model failure.")
    record("replied", tokens=getattr(ctx.llm, "last_usage", None), reply_chars=len(raw), reply=raw)
    s["model_retry"] = 0
    return _read_reply(ctx, s, raw)


def _read_reply(ctx: Context, s: WorkflowState, raw: str) -> dict:
    s["empty_replies"] = 0 if raw.strip() else s["empty_replies"] + 1
    if raw.strip():
        s["messages"].append({"role": "assistant", "content": raw})
    if s["empty_replies"] >= 2:
        return stop("model_failed", "The model returned an empty reply twice in a row.")
    try:
        action = parse_action(raw)
    except SchemaError as error:
        ctx.trace.event("model", "invalid_action", s, error=str(error), bad_id=error.bad_id)
        if s["repairs"]:
            return stop("validation_failed", "The repair was not a readable plan.")
        if looks_like_plan(raw):
            return _reject(ctx, s, [str(error)])
        s["messages"].append({"role": "user", "content": f"Invalid action: {error}"})
        return {"route": "model"}
    target = "validate" if isinstance(action, FinalPlanAction) else "guard"
    return {"action": action, "route": target}


def _reject(ctx: Context, s: WorkflowState, errors: list[str]) -> dict:
    """One repair per run, shared by every check."""
    if s["repairs"]:
        update = stop("validation_failed", "The plan was still invalid after one repair.")
    elif s["model_turns"] >= ctx.budget.max_model_turns:
        update = stop("budget_exceeded", "No model turns are left for a repair.")
    else:
        update = {"route": "repair"}
    return {**update, "validation_errors": errors}


def validate(ctx: Context, s: WorkflowState) -> dict:
    plan = s["action"].plan
    errors = validate_plan(plan, s["project"], ctx.index, s["evidence_ledger"])
    ctx.trace.event("validate", "invalid" if errors else "valid", s, errors=errors,
                    plan=plan.model_dump(mode="json"))
    return _reject(ctx, s, errors) if errors else {"route": "reachability"}


def reachability(ctx: Context, s: WorkflowState) -> dict:
    plan = s["action"].plan
    errors = check_reachability(plan, ctx.index)
    ctx.trace.event("reachability", "invalid" if errors else "valid", s, errors=errors)
    if errors:
        return _reject(ctx, s, errors)
    return {"draft": plan, "status": "awaiting_review", "validation_errors": [], "route": "finish"}


def repair_message(s: WorkflowState) -> str:
    flagged = flagged_lines(s["evidence_ledger"])
    ids = [i for i in s["evidence_ledger"] if i not in flagged]
    shown = ", ".join(ids[:MAX_REPAIR_IDS])
    problems = "\n".join(f"- {error}" for error in s["validation_errors"])
    return ("Your plan was rejected. Repair it once: reply with a final_plan only. Tools cannot "
            f"be called now.\nProblems:\n{problems}\nEvidence IDs you can cite (and any line "
            f"inside returned source): {shown}")


def repair(ctx: Context, s: WorkflowState) -> dict:
    s["messages"].append({"role": "user", "content": repair_message(s)})
    ctx.trace.event("repair", "requested", s, errors=s["validation_errors"])
    return {"repairs": 1, "model_retry": 0, "route": "model"}


def partial_plan(s: WorkflowState) -> GatePlan:
    """Built by code when the budget runs out. It claims nothing about any function."""
    seen = sorted({e.evidence_id.split(":", 2)[2] for e in s["evidence_ledger"].values()
                   if e.kind == "source"})
    summary = (f"Stopped before a plan was accepted: {s['halt_reason']} "
               f"Source inspected: {', '.join(seen) or 'none'}.")
    return GatePlan(status="budget_exceeded", confidence=0.0, summary=summary[:MAX_SUMMARY_CHARS])


def finish(ctx: Context, s: WorkflowState) -> dict:
    draft = partial_plan(s) if s["status"] == "budget_exceeded" else s["draft"]
    ctx.trace.event("finish", s["status"], s, level=service_level(s["status"], s["disabled_tools"]),
                    reason=s["halt_reason"], disabled_tools=s["disabled_tools"], evidence_count=len(s["evidence_ledger"]),
                    plan=draft.model_dump(mode="json") if draft else None,
                    plan_sha256=plan_sha256(draft) if draft else None)
    return {"draft": draft, "route": "end"}
