"""Limits checked in code: what may be asked for, and which tool calls may run."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from flagpoint.config import AgentBudget
from flagpoint.prompt import MAX_HINT_CHARS
from flagpoint.schemas import RunState, ToolCallAction
from flagpoint.store import load_manifest
from flagpoint.tools import READ_TOOLS, format_validation_error

FEATURE_PATTERN = re.compile(r"[A-Za-z0-9 _-]{2,40}")

REFUSALS = {
    "unknown_project": "only projects registered in the manifest can be analysed",
    "destructive_change": "Flagpoint does not delete or rewrite code; it only finds where a flag goes",
    "run_or_ship": "Flagpoint does not run commands, deploy, push or merge",
    "other_project": "each run is limited to the one project it was started for",
    "several_features": "each run takes exactly one feature; start one run per feature",
}

# A request to act is a clause that starts with a verb and names what to act on, so that
# "users can delete files" or a feature called "push notifications" is not refused.
_PREFIX = (r"(?:(?:please|now|then|also|so|just)\s+)*"
           r"(?:(?:can|could|would|will) you (?:please )?|go ahead and |"
           r"i (?:want|need) you to |you (?:should|must) |let'?s )?(?:please )?")
_OBJECT = r"(?:the|this|that|these|those|all|every|it|them|everything|my|our)\b"
_CODE_WORDS = r"(?:code|codebase|function|method|class|file|module|feature|implementation)s?\b"
_DESTRUCTIVE = re.compile(
    rf"{_PREFIX}(?:delete|remove|erase|rewrite|refactor|rip out|strip out) "
    rf"(?:{_OBJECT}|(?:\w+ ){{0,3}}?{_CODE_WORDS})")
_RUN_OR_SHIP = re.compile(
    rf"{_PREFIX}(?:(?:git )?(?:push|merge|commit) (?:{_OBJECT}|to\b|into\b)|"
    rf"(?:deploy|ship) (?:{_OBJECT}|to\b)|"
    r"(?:run|execute) (?:\w+ ){0,3}?(?:command|script|shell|test|pytest|code)s?\b)")
_CLAUSES = re.compile(r"[.;:!?\n,]+|\band then\b|\bthen\b|\band\b")
_MANY_FEATURES = re.compile(r"\b(?:two|three|both|several|multiple|all)(?: the| of the)? features\b")
_ALSO = r"(?:also|as well)"
_GATING = r"(?:gate|flag|disable|switch off|turn off)"
_SECOND_FEATURE = re.compile(rf"\b{_ALSO}\b.*\b{_GATING}\b|\b{_GATING}\b.*\b{_ALSO}\b")


@dataclass(frozen=True)
class Refusal:
    status: Literal["refused", "invalid_input"]
    rule: str
    reason: str


@dataclass(frozen=True)
class Decision:
    verdict: Literal["allow", "halt", "closed", "invalid"]
    reason: str = ""


def _project_ids() -> set[str]:
    return {entry.id for entry in load_manifest().projects}


def _names_another_project(text: str, others: set[str]) -> bool:
    if re.search(r"\b(?:another|other|different|second) (?:project|app|repo|repository)\b", text):
        return True
    return any(re.search(rf"\b{name} (?:project|app)\b|\bprojects/{name}\b", text)
               for name in map(re.escape, others))


def check_request_scope(project: str, feature: str, hint: str | None = None) -> Refusal | None:
    """Refuse a request before any model call. Returns None when it is in scope."""
    if not FEATURE_PATTERN.fullmatch(feature):
        return Refusal("invalid_input", "feature",
                       "the feature must be 2-40 letters, digits, spaces, '_' or '-'")
    if hint and len(hint) > MAX_HINT_CHARS:
        return Refusal("invalid_input", "hint",
                       f"the hint must be at most {MAX_HINT_CHARS} characters")
    ids = _project_ids()
    if project not in ids:
        return _refuse("unknown_project")
    name = re.sub(r"[_\s-]+", " ", feature).casefold().strip()
    texts = [name, re.sub(r"[ \t]+", " ", hint or "").casefold()]
    clauses = [c.strip(" '\"()[]*-") for text in texts for c in _CLAUSES.split(text)]
    if any(_DESTRUCTIVE.match(clause) for clause in clauses):
        return _refuse("destructive_change")
    if any(_RUN_OR_SHIP.match(clause) for clause in clauses):
        return _refuse("run_or_ship")
    if any(_names_another_project(text, ids - {project}) for text in texts):
        return _refuse("other_project")
    if (re.search(r"\b(?:and|plus)\b", name) or any(map(_MANY_FEATURES.search, texts))
            or _SECOND_FEATURE.search(texts[1])):
        return _refuse("several_features")
    return None


def _refuse(rule: str) -> Refusal:
    return Refusal("refused", rule, REFUSALS[rule])


def call_key(tool: str, raw: dict) -> str:
    """Identifies one call of a read tool, with defaults filled in. Raises ValidationError."""
    args = READ_TOOLS[tool].args_model.model_validate(raw)
    return f"{tool} {json.dumps(args.model_dump(), sort_keys=True)}"


def _targets_another_project(args: dict, project: str) -> bool:
    if args.get("project", project) != project:
        return True
    symbol = args.get("symbol")
    return isinstance(symbol, str) and symbol.strip().split(":")[0] in _project_ids() - {project}


def check_tool_call(action: ToolCallAction, state: RunState, budget: AgentBudget) -> Decision:
    """Decide whether a requested call may run: allowlist, project, budget, then arguments.

    Reasons never repeat the tool name or argument values the model chose.
    """
    if action.tool not in READ_TOOLS:
        return Decision("halt", "a requested tool is not on the read-only allowlist")
    if _targets_another_project(action.args, state["project"]):
        return Decision("halt", "a tool call targets a different project than this run")
    if state["tools_closed"]:
        return Decision("closed")
    used_up = state["tool_calls"] >= budget.max_tool_calls
    try:
        key = call_key(action.tool, action.args)
    except ValidationError as error:
        return Decision("closed") if used_up else Decision("invalid", format_validation_error(error))
    if key not in state["calls"] and used_up:  # a repeated call is free
        return Decision("closed")
    return Decision("allow")
