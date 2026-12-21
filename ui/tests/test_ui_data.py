"""The run list, the evaluation files and the guardrail list."""

import re

from ui_helpers import SAVED, store

from flagpoint.paths import EVALUATION_DIR, REPO_ROOT
from ui import limits, results, traces

DEV_A = "20261221T085456Z_v1.1_live_dev.json"
DEV_B = "20261221T090133Z_v1.1_live_dev.json"
HELDOUT = "20261221T085950Z_v1.1_live_heldout.json"
OLDER = ("20261221T083903Z_v1_offline_dev.json", "20261221T084148Z_v1_live_dev.json")


def test_runs_come_from_logs_and_evaluation_folders(tmp_path):
    local = store(tmp_path, "discount_codes")
    other = store(tmp_path, "refused", "eval/some_run")
    (tmp_path / "notes.jsonl").write_text("{}\n")  # not a run id
    found = {r["id"]: r for r in traces.list_runs(tmp_path)}
    assert set(found) == {local, other}
    assert (found[local]["group"], found[local]["status"]) == ("local", "awaiting_review")
    assert (found[other]["group"], found[other]["status"]) == ("some_run", "refused")


def test_a_half_written_line_is_left_for_the_next_read(tmp_path):
    path = tmp_path / "trace.jsonl"
    full = (SAVED / "refused.jsonl").read_text().splitlines()
    path.write_text(full[0] + "\n" + full[1][:30])
    assert [e["node"] for e in traces.read_events(path)] == ["scope"]


def test_a_link_out_of_logs_is_not_read(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    (tmp_path / "outside.jsonl").write_text((SAVED / "refused.jsonl").read_text())
    (logs / f"{'a' * 32}.jsonl").symlink_to(tmp_path / "outside.jsonl")
    assert traces.find_trace(logs, "a" * 32) is None and traces.list_runs(logs) == []
    assert traces.find_trace(logs, "../outside") is None


def test_the_two_latest_dev_runs_and_the_held_out_run(tmp_path):
    for name in (DEV_A, DEV_B, HELDOUT, *OLDER):
        (tmp_path / name).write_bytes((EVALUATION_DIR / "results" / name).read_bytes())
    (tmp_path / "broken.json").write_text("{")
    found = results.latest_results(tmp_path)
    assert [f["name"] for f in found["dev"]] == [DEV_A, DEV_B]
    assert [f["name"] for f in found["heldout"]] == [HELDOUT]
    labels = {r["key"]: r["label"] for r in found["heldout"][0]["summary"]["targets"]}
    assert labels["gate_recall"] == "Gate recall"
    assert found["dev"][0]["cases"]["R01"] == {"kind": "refusal", "project": "shop",
                                               "feature": "delete the code"}
    first = found["dev"][0]["summary"]["targets"][0]["submitted"]
    assert (first["k"], first["n"], first["wilson95"]) == (1, 21, [0.0085, 0.2267])


def test_offline_results_are_used_only_when_there_is_no_live_one(tmp_path):
    (tmp_path / OLDER[0]).write_bytes((EVALUATION_DIR / "results" / OLDER[0]).read_bytes())
    found = results.latest_results(tmp_path)
    assert [f["mode"] for f in found["dev"]] == ["offline"] and found["heldout"] == []


def test_every_listed_limit_points_at_lines_that_exist():
    groups = limits.guardrails(REPO_ROOT)
    assert [g["title"] for g in groups][0] == "Request scope, before any model call"
    refs = [ref for g in groups for limit in g["limits"] for ref in limit["refs"]]
    section = (REPO_ROOT / "docs" / "architecture.md").read_text().partition(limits.HEADING)[2]
    assert len(refs) == len(re.findall(r"\[`[^`]+`\]", section.split("\n## ")[0]))
    for ref in refs:
        assert len(ref["code"]) == ref["end"] - ref["start"] + 1, ref["file"]


def test_only_code_folders_are_opened_for_a_limit(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "secret.py").write_text("x = 1\n")
    (tmp_path / "docs" / "architecture.md").write_text(
        f"{limits.HEADING}\n### A\n| one | [`secret.py:1`](x) |\n| two | [`src/../secret.py:1`](x) |\n")
    assert [r["code"] for l in limits.guardrails(tmp_path)[0]["limits"] for r in l["refs"]] == [[], []]
