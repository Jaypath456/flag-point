"""The read-only tools. READ_TOOLS is the allowlist: nothing else can be run by name."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from pydantic import BaseModel, ValidationError

from flagpoint.index import ProjectIndex
from flagpoint.schemas import ToolResult
from flagpoint.tools import entry_points, inspect, references, search

MAX_ERROR_CHARS = 300


@dataclass(frozen=True)
class ToolSpec:
    func: Callable[..., ToolResult]
    args_model: type[BaseModel]
    description: str


READ_TOOLS: Mapping[str, ToolSpec] = MappingProxyType({
    module.TOOL_NAME: ToolSpec(getattr(module, module.TOOL_NAME), model, module.DESCRIPTION)
    for module, model in (
        (entry_points, entry_points.ListEntryPointsArgs),
        (search, search.SearchCodeArgs),
        (inspect, inspect.InspectSymbolArgs),
        (references, references.FindReferencesArgs),
    )
})


def tool_catalog() -> str:
    """One line per tool for the system prompt: name, arguments and description."""
    lines = []
    for name, spec in READ_TOOLS.items():
        args = ", ".join(field if info.is_required() else f"{field}={info.default}"
                         for field, info in spec.args_model.model_fields.items())
        lines.append(f"- {name}({args}): {spec.description}")
    return "\n".join(lines)


def format_validation_error(error: ValidationError) -> str:
    """Error text for the model. Never echoes argument values or unexpected argument names."""
    parts = []
    for item in error.errors(include_input=False, include_url=False):
        if item["type"] == "extra_forbidden":
            parts.append("unexpected argument (not in the tool schema)")
        else:
            parts.append(f"{'.'.join(map(str, item['loc'])) or 'args'}: {item['msg']}")
    return ("invalid arguments: " + "; ".join(parts))[:MAX_ERROR_CHARS]


def run_tool(index: ProjectIndex, name: str, raw: dict) -> ToolResult:
    """Validate `raw` and run one allowlisted tool on the run's project.

    The project comes from the caller, never from the arguments. Raises KeyError for a
    name that is not in READ_TOOLS.
    """
    spec = READ_TOOLS[name]
    try:
        args = spec.args_model.model_validate(raw)
    except ValidationError as error:
        return ToolResult(tool=name, ok=False, error=format_validation_error(error))
    return spec.func(index, args)
