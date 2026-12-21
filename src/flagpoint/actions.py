"""Turns a model reply into a tool call or a final plan."""

from __future__ import annotations

import json

from pydantic import TypeAdapter, ValidationError

from flagpoint.errors import SchemaError
from flagpoint.schemas import FinalPlanAction, ModelAction, ToolCallAction

MAX_ERROR_CHARS = 600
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
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc'])) or 'action'}: {e['msg']}"
            for e in error.errors(include_input=False, include_url=False))
        raise SchemaError(f"not a valid action: {problems}"[:MAX_ERROR_CHARS]) from None
