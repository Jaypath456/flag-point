"""Helpers for running the workflow offline: a model that sends prepared replies, and plans."""

import json

from flagpoint.graph import run_agent
from flagpoint.index import load_index
from flagpoint.nodes_tools import record_evidence
from flagpoint.tools import run_tool


class Replies:
    """Sends each reply in turn and repeats the last one. An exception is raised instead."""

    model = "replies"

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def complete(self, messages):
        self.seen.append(messages)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply


def call(tool, **args):
    return json.dumps({"type": "tool_call", "tool": tool, "args": args})


def entry(project, name, **extra):
    return {"function": name, "reason": "test", "evidence": [f"{project}:F:{name}"], **extra}


def plan(status="conclusive", confidence=0.9, **categories):
    return {"status": status, "confidence": confidence, "summary": "test", **categories}


def final(**fields):
    return json.dumps({"type": "final_plan", "plan": plan(**fields)})


# The smallest correct plan for shop discount codes. The seed search shows all four sources.
GATE = [entry("shop", "app.py:apply_code")]
INLINE = [entry("shop", "checkout.py:checkout", line=12)]
COVERED = [entry("shop", "pricing.py:apply_discount"), entry("shop", "pricing.py:load_codes")]
GOOD = final(gate=GATE, inline_gate=INLINE, covered=COVERED)
LEAKY = final(gate=GATE, covered=COVERED)  # the discount branch in checkout is left open


def ledger_for(project, *calls):
    """The evidence record after these (tool, args) calls."""
    ledger = {}
    for tool, args in calls:
        result = run_tool(load_index(project), tool, args)
        assert result.ok, result.error
        record_evidence(ledger, result)
    return ledger


def run(tmp_path, llm=None, project="shop", feature="discount_codes", **options):
    return run_agent(project, feature, llm=llm, trace_dir=tmp_path, **options)


def records(outcome):
    return [json.loads(line) for line in outcome.trace_path.read_text().splitlines()]
