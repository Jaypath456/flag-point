"""Data contracts: the project manifest, the gold labels and tool results."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Contract(BaseModel):
    """Unknown keys are errors, so a misspelled field cannot be silently ignored."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ManifestEntry(Contract):
    """One registered project. `files` maps each file's relative path to its SHA-256."""

    id: str
    path: str
    description: str
    held_out: bool
    files: dict[str, str]


class Manifest(Contract):
    projects: list[ManifestEntry]


class InlineGate(Contract):
    function: str
    line: int  # the `if` statement that starts the feature-only branch


class Setting(Contract):
    """A module-level value used by the feature. Not a function, so not scored as one."""

    path: str
    name: str
    line: int


class Gold(Contract):
    """The expected plan for one feature. Every function is in exactly one category."""

    project: str
    feature: str
    inconclusive: bool
    gate: list[str]
    inline_gate: list[InlineGate]
    covered: list[str]
    shared: list[str]
    attention: list[str]
    settings: list[Setting]
    unrelated: list[str]


class Evidence(Contract):
    """One citable piece of a project. `text` is project content and is untrusted."""

    evidence_id: str
    kind: Literal["source", "signature", "call_site"]
    path: str
    start: int
    end: int
    text: str  # each line prefixed with its line number
    note: str = ""
    matched: tuple[str, ...] = ()  # line IDs that contain a search term
    flagged: tuple[str, ...] = ()  # IDs of lines that read like instructions


class ToolResult(Contract):
    tool: str
    ok: bool
    evidence: list[Evidence] = []
    total_matched: int = 0
    truncated: bool = False
    error: str | None = None
