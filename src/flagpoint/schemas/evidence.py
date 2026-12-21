"""What the read tools return."""

from __future__ import annotations

from typing import Literal

from flagpoint.schemas.base import Contract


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
