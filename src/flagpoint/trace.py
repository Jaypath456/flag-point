"""One JSONL record per step in logs/<run_id>.jsonl, with secrets scrubbed.

A model step also keeps the raw reply, so a rejected plan can be read afterwards.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flagpoint.config import AgentBudget
from flagpoint.progress import format_progress

MAX_STRING_CHARS = 2000
MAX_REPLY_CHARS = 4000
MAX_ITEMS = 60
REDACTED = "[REDACTED]"
_SECRET_TEXT = re.compile(r"(?i)\bbearer\s+\S+|\bsk-[\w-]+")
_SECRET_KEY = re.compile(r"(?i)api.?key|authorization|password|secret")


class TraceWriter:
    def __init__(self, path: Path, run_id: str, mode: str, budget: AgentBudget,
                 progress: Callable[[str], None] | None = None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.run_id, self.mode, self.budget = path, run_id, mode, budget
        self.progress = progress  # optional sink for one short line per step
        self.secrets: tuple[str, ...] = ()
        self._stream = path.open("x", encoding="utf-8")

    def add_secret(self, secret: str) -> None:
        if secret:
            self.secrets += (secret,)

    def clean(self, value: Any, limit: int = MAX_STRING_CHARS) -> Any:
        if isinstance(value, str):
            for secret in self.secrets:
                value = value.replace(secret, REDACTED)
            return _SECRET_TEXT.sub(REDACTED, value)[:limit]
        if isinstance(value, dict):
            return {str(self.clean(str(k)))[:80]:
                    REDACTED if _SECRET_KEY.search(str(k)) else self.clean(v)
                    for k, v in list(value.items())[:MAX_ITEMS]}
        if isinstance(value, (list, tuple, set)):
            return [self.clean(v) for v in list(value)[:MAX_ITEMS]]
        return value

    def event(self, node: str, outcome: str, state: dict, *, latency_ms: float | None = None,
              tokens: dict | None = None, reply: str | None = None, **details: Any) -> None:
        record = self.clean(dict(
            run_id=self.run_id, mode=self.mode, node=node, outcome=outcome,
            timestamp=datetime.now(timezone.utc).isoformat(), tokens=tokens,
            latency_ms=None if latency_ms is None else round(latency_ms, 3),
            model_turns=state["model_turns"], max_model_turns=self.budget.max_model_turns,
            tool_calls=state["tool_calls"], max_tool_calls=self.budget.max_tool_calls,
            **details))
        if reply is not None:  # scrubbed like every string, with its own length limit
            record["reply"] = self.clean(reply, MAX_REPLY_CHARS)
        self._stream.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self._stream.flush()
        if self.progress is not None and (line := format_progress(record)):
            self.progress(line)

    def close(self) -> None:
        self._stream.close()
