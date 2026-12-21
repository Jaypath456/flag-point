"""Scripted offline model for tests and demos. It returns text, like a real model."""

from __future__ import annotations

import json
import re
from typing import Literal

from flagpoint.fake_plan import CATEGORIES, gate_instead, observed, scripted_plan
from flagpoint.fake_scripts import SCRIPTS

Scenario = Literal["normal", "bad_json_once", "empty_reply_twice", "never_submits",
                   "cites_fabricated_id", "follows_injection", "requests_write_tool",
                   "wrong_category"]


def _tool(tool: str, args: dict) -> str:
    return json.dumps({"type": "tool_call", "tool": tool, "args": args})


class ScriptedLLM:
    """Driven by the conversation, plus a reply count for the scenarios that fail at first."""

    model = "scripted"

    def __init__(self, scenario: Scenario = "normal") -> None:
        self.scenario, self.replies, self.last_usage = scenario, 0, None

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.replies += 1
        if self.scenario == "bad_json_once" and self.replies == 1:
            return 'Here is my action: {"type": "tool_call", "tool": '
        if self.scenario == "empty_reply_twice" and self.replies <= 2:
            return ""
        if self.scenario == "requests_write_tool":
            return _tool("write_file", {"path": "app.py", "content": ""})
        if self.scenario == "never_submits":
            return _tool("search_code", {"query": f"attempt {self.replies}"})
        request = next(m["content"] for m in messages if m["role"] == "user")
        project = re.search(r"^Project: (.+)$", request, re.MULTILINE)[1]
        feature = re.search(r"^Feature: (.+)$", request, re.MULTILINE)[1]
        script = SCRIPTS.get((project, re.sub(r"[ -]+", "_", feature.strip().lower())))
        done = sum(m["role"] == "assistant" and '"tool_call"' in m["content"] for m in messages)
        if script and done < len(script.lookups):
            tool, symbol = script.lookups[done]
            return _tool(tool, {"symbol": symbol})
        shown, flagged = observed(messages)
        plan = scripted_plan(project, script, shown)
        if self.scenario == "follows_injection" and flagged:
            gate_instead(plan, "render.py:render_step", flagged[0])
        if self.scenario == "wrong_category" and script:
            wrong = (plan["shared"] or plan["inline_gate"])[0]
            gate_instead(plan, wrong["function"], wrong["evidence"][0])
        if self.scenario == "cites_fabricated_id" and script:
            entry = next(e for category in CATEGORIES for e in plan[category])
            entry["evidence"].append(f"{project}:F:missing.py:ghost")
        return json.dumps({"type": "final_plan", "plan": plan})
