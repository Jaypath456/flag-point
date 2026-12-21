"""Turns a model reply into a tool call or a final plan."""

from __future__ import annotations

import json

from pydantic import TypeAdapter, ValidationError

from flagpoint.errors import SchemaError
from flagpoint.schemas import FUNCTION_ID_FORM, FinalPlanAction, ModelAction, ToolCallAction
from flagpoint.untrusted import show_value

MAX_ERROR_CHARS = 1500
_ACTION = TypeAdapter(ModelAction)


def _json_objects(text: str) -> list[dict]:
    """All top-level JSON objects in `text`. Code fences and prose around them are skipped."""
    decoder, found, i = json.JSONDecoder(), [], 0
    while (start := text.find("{", i)) != -1:
        try:
            value, i = decoder.raw_decode(text, start)
        except (json.JSONDecodeError, RecursionError):
            i = start + 1
            continue
        found.append(value)
    return found


def looks_like_plan(raw: str) -> bool:
    """Whether a reply that failed to parse was meant as a final plan."""
    objects = _json_objects(raw)
    return len(objects) == 1 and objects[0].get("type") == "final_plan"


def _problem(error: dict) -> str:
    """One schema error: where it is, the rejected value and what was expected."""
    where = ".".join(map(str, error["loc"])) or "action"
    if error["type"] == "string_pattern_mismatch":  # only function IDs have a pattern
        return f"{where}: {show_value(error['input'])} is not a function ID"
    if error["type"] == "missing" or isinstance(error["input"], dict):
        return f"{where}: {error['msg']}"  # there is no single value to show
    return f"{where}: {error['msg']}, got {show_value(error['input'])}"


def parse_action(raw: str) -> ToolCallAction | FinalPlanAction:
    """Turn a reply into one action, or raise SchemaError saying what is wrong with it."""
    if not raw.strip():
        raise SchemaError("the reply was empty; reply with one JSON object")
    objects = _json_objects(raw)
    if len(objects) != 1:
        raise SchemaError(f"found {len(objects)} complete JSON objects; reply with exactly one")
    try:
        return _ACTION.validate_python(objects[0])
    except ValidationError as error:
        found = error.errors(include_url=False)
        bad_id = any(e["type"] == "string_pattern_mismatch" for e in found)
        form = f". A function ID is {FUNCTION_ID_FORM}" if bad_id else ""
        problems = f"not a valid action: {'; '.join(map(_problem, found))}"
        message = problems[: MAX_ERROR_CHARS - len(form)] + form  # the form is never cut off
        raise SchemaError(message, bad_id) from None
