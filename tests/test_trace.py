"""One record per step, with counters, and no secrets."""

import json

from agent import GOOD, Replies, records, run

from flagpoint.config import V1_BUDGET
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.progress import format_progress
from flagpoint.trace import TraceWriter


def test_a_run_writes_one_record_per_step(tmp_path):
    outcome = run(tmp_path, Replies(GOOD))
    found = records(outcome)
    assert [r["node"] for r in found] == [
        "scope", "seed", "seed", "model", "validate", "reachability", "finish"]
    assert all({"outcome", "tokens", "latency_ms", "model_turns", "tool_calls"} <= set(r)
               for r in found)
    assert found[-1]["level"] == "FULL" and len(found[-1]["plan_sha256"]) == 64
    assert outcome.trace_path.name == f"{outcome.state['run_id']}.jsonl"


def test_a_rejected_plan_stays_in_the_trace_for_scoring(tmp_path):
    outcome = run(tmp_path, ScriptedLLM("follows_injection"), "wizard", "back_button")
    submitted = [r["plan"] for r in records(outcome) if r["node"] == "validate"]
    assert outcome.plan is None and len(submitted) == 2
    assert submitted[-1]["gate"][0]["evidence"] == ["wizard:L:render.py:13"]


def test_secrets_are_scrubbed_and_strings_clipped(tmp_path):
    lines = []
    trace = TraceWriter(tmp_path / "t.jsonl", "run", "live", V1_BUDGET, lines.append)
    trace.add_secret("gateway-key-123")
    trace.event("model", "replied", {"model_turns": 1, "tool_calls": 0},
                error="Bearer abc.def and gateway-key-123 and sk-live99",
                headers={"Authorization": "x"}, long="a" * 5000)
    trace.close()
    text = (tmp_path / "t.jsonl").read_text()
    for secret in ("gateway-key-123", "abc.def", "sk-live99", '"x"'):
        assert secret not in text
    assert "a" * 2000 in text and "a" * 2001 not in text
    assert lines == ["[model 1/8] replied"]


def test_progress_never_shows_project_text():
    record = {"node": "seed", "outcome": "ok", "tool": "search_code", "args": {"query": "q"},
              "evidence_count": 3, "flagged": ["x:L:a.py:1"], "model_turns": 0,
              "max_model_turns": 8, "tool_calls": 2, "max_tool_calls": 6}
    assert format_progress(record) == "[tool 2/6] search_code query='q': ok, 3 evidence"


def test_each_model_step_keeps_its_raw_reply(tmp_path):
    unreadable = 'Here: {"type": "final_plan", "plan": {}}'
    found = [r for r in records(run(tmp_path, Replies(unreadable, GOOD))) if r["node"] == "model"]
    assert [r["reply"] for r in found if r["outcome"] == "replied"] == [unreadable, GOOD]


def test_a_stored_reply_is_scrubbed_and_has_its_own_limit(tmp_path):
    trace = TraceWriter(tmp_path / "t.jsonl", "run", "live", V1_BUDGET)
    trace.add_secret("gateway-key-123")
    trace.event("model", "replied", {"model_turns": 1, "tool_calls": 0},
                reply="gateway-key-123 sk-live99 " + "a" * 5000)
    trace.close()
    reply = json.loads((tmp_path / "t.jsonl").read_text())["reply"]
    assert "gateway-key-123" not in reply and "sk-live99" not in reply and len(reply) == 4000
