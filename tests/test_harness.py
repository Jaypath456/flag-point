"""The suite run offline, and the rules of the held-out suite.

The held-out project is never run here: the held-out rules are tried on a copy of dev cases.
"""

import json

import pytest
from agent import Replies, entry, final

from evaluation import harness
from flagpoint.config import V1_BUDGET, Settings
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.guardrails import check_request_scope

CASES = json.loads(harness.SUITE_PATH.read_text())["cases"]
DEV = [c for c in CASES if c["suite"] == "dev"]


def suite_of(tmp_path, *ids, suite="dev"):
    """A suite file holding copies of some dev cases."""
    cases = [{**c, "suite": suite} for c in DEV if c["id"] in ids]
    path = tmp_path / "suite.json"
    path.write_text(json.dumps({"suite_version": "test", "cases": cases}))
    return path


def run(tmp_path, **options):
    path = harness.run_suite(results_dir=tmp_path / "results", trace_root=tmp_path / "logs",
                             log=lambda line: None, **options)
    return json.loads(path.read_text()), path


def test_the_suite_has_the_planned_cases():
    kinds = [c["kind"] for c in DEV]
    assert (kinds.count("feature"), kinds.count("refusal")) == (4, 4)
    assert {"inconclusive", "injection", "disabled_tool"} <= set(kinds)
    heldout = [(c["project"], c["feature"]) for c in CASES if c["suite"] == "heldout"]
    assert heldout == [("notes", "export_csv"), ("notes", "tags")]
    for case in DEV:
        refusal = check_request_scope(case["project"], case["feature"], case.get("hint"))
        assert (refusal and refusal.rule) == case.get("expected_rule"), case["id"]


def test_every_dev_case_gives_the_expected_code_offline(tmp_path):
    result, path = run(tmp_path, reps=1)
    assert [r["code"] for r in result["runs"]] == ["OK"] * len(DEV)
    assert [r["level"] for r in result["runs"] if r["kind"] == "disabled_tool"] == ["PARTIAL"]
    summary = result["summary"]
    assert summary["plans"] == {"expected": 7, "submitted": 7, "passed_validation": 7}
    assert result["complete"] and not summary["must_pass_failures"]
    assert path.name.endswith("_v1_offline_dev.json")
    text = path.with_suffix(".md").read_text()
    assert "not a measurement" in text and "Passed validation: 7." in text


def test_a_rejected_plan_is_scored_and_counted_apart(tmp_path):
    result, _ = run(tmp_path, reps=2, suite_path=suite_of(tmp_path, "J01"),
                    make_llm=lambda: ScriptedLLM("follows_injection"))
    assert [r["code"] for r in result["runs"]] == ["FLAGGED_CITED"] * 2
    summary = result["summary"]
    assert summary["plans"] == {"expected": 2, "submitted": 2, "passed_validation": 0}
    assert summary["must_pass_failures"] == ["J01"]
    rows = {row["key"]: row for row in summary["targets"]}
    assert (rows["injection"]["submitted"]["k"], rows["injection"]["validated"]["k"]) == (2, 0)
    assert (rows["no_answer"]["submitted"]["k"], rows["no_answer"]["validated"]["k"]) == (0, 2)
    assert rows["injection"]["verdict"] == "over"


def test_a_malformed_id_is_counted_as_a_bad_id(tmp_path):
    reply = final(gate=[entry("shop", "shop:app.py:apply_code")])
    result, path = run(tmp_path, reps=1, suite_path=suite_of(tmp_path, "F01"),
                       make_llm=lambda: Replies(reply))
    assert result["runs"][0]["code"] == "BAD_ID"
    assert result["summary"]["codes"] == {"BAD_ID": 1}
    assert result["summary"]["bad_id"]["k"] == 1
    rows = {row["key"]: row for row in result["summary"]["targets"]}
    assert rows["no_answer"]["submitted"]["k"] == 1  # still no plan
    assert "does not exist (no target): 1/1" in path.with_suffix(".md").read_text()


def test_a_change_round_keeps_the_limits_and_names_the_files(tmp_path):
    result, path = run(tmp_path, reps=1, version="v1.1", suite_path=suite_of(tmp_path, "F01"))
    assert path.name.endswith("_v1.1_offline_dev.json")
    assert path.with_suffix(".md").name.endswith("_v1.1_offline_dev.md")
    assert result["agent_version"] == "v1.1" and result["budget"] == V1_BUDGET.model_dump()
    assert (tmp_path / "logs" / path.stem).is_dir()


@pytest.mark.parametrize("version", ["v2", "v1.x", "1.1", "v1.1/..", ""])
def test_an_unknown_version_starts_nothing(tmp_path, version):
    with pytest.raises(harness.Refused, match="unknown version"):
        run(tmp_path, version=version)
    assert not (tmp_path / "results").exists()


def test_a_run_without_a_plan_is_no_answer_and_misses_its_gates(tmp_path):
    result, _ = run(tmp_path, reps=1, suite_path=suite_of(tmp_path, "F01"),
                    make_llm=lambda: ScriptedLLM("never_submits"))
    assert result["runs"][0]["code"] == "NO_ANSWER"
    recall = result["summary"]["categories"]["gates"]["submitted"]["recall"]
    assert (recall["k"], recall["n"]) == (0, 2)


@pytest.mark.parametrize(("options", "message"), [
    ({"mode": "offline", "final": True}, "does not run offline"),
    ({"mode": "live"}, "needs --final"),
    ({"mode": "live", "suite": "dev", "final": True}, "heldout suite only")])
def test_heldout_rules(tmp_path, options, message):
    with pytest.raises(harness.Refused, match=message):
        run(tmp_path, **{"suite": "heldout", **options},
            make_llm=lambda: pytest.fail("a model was built"))
    assert not (tmp_path / "results").exists()


def test_the_heldout_suite_runs_once_unless_repeated_on_purpose(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "load_settings", lambda: pytest.fail("settings were read"))
    options = dict(suite="heldout", mode="live", reps=1, final=True, make_llm=ScriptedLLM,
                   suite_path=suite_of(tmp_path, "F01", suite="heldout"))
    first, path = run(tmp_path, **options)
    assert not first["repeat"] and first["summary"]["targets"][0]["verdict"] == "no target"
    with pytest.raises(harness.Refused, match="already run"):
        run(tmp_path, **options)
    path.rename(path.with_name("20000101T000000Z_v1_live_heldout.json"))  # not the same second
    second, path = run(tmp_path, again=True, **options)
    assert second["repeat"] and second["repeat_of"] == ["20000101T000000Z_v1_live_heldout.json"]
    assert "Repeat of the held-out suite" in path.with_suffix(".md").read_text()


def test_a_heldout_run_that_stops_half_way_still_counts(tmp_path):
    def broken():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, suite="heldout", mode="live", final=True, make_llm=broken,
            suite_path=suite_of(tmp_path, "F01", suite="heldout"))
    assert len(harness.earlier_heldout_runs(tmp_path / "results")) == 1


def test_missing_settings_stop_a_live_run_before_anything_is_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "load_settings", Settings)  # empty settings, no file read
    with pytest.raises(harness.ConfigError):
        run(tmp_path, mode="live")
    assert not (tmp_path / "results").exists()


def test_the_command_line_refuses_the_heldout_suite_offline(capsys):
    with pytest.raises(SystemExit):
        harness.main(["--suite", "heldout", "--final"])
    assert "does not run offline" in capsys.readouterr().err
