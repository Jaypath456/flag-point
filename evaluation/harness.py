"""Run the evaluation suite and score it. Run from flagpoint/:

    uv run python -m evaluation.harness                          # dev suite, offline
    uv run python -m evaluation.harness --mode live              # dev suite, live model
    uv run python -m evaluation.harness --mode live --suite heldout --final
    uv run python -m evaluation.harness --mode live --version v1.1

A version such as v1.1 marks a change round of v1: it runs under v1's limits and is
recorded under its own name.

The held-out suite runs only live and only with --final. A second run is refused unless
--again is given, and its result file says it was a repeat.

Writes evaluation/results/<UTC time>_<version>_<mode>_<suite>.json and a .md summary.
Traces go to logs/eval/<same name>/. Scoring follows docs/failure_budget.md.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from evaluation import scoring
from evaluation.report import markdown
from evaluation.summary import summarize
from flagpoint.config import V1_BUDGET, AgentBudget, load_settings
from flagpoint.errors import ConfigError
from flagpoint.fake_llm import ScriptedLLM
from flagpoint.graph import run_agent
from flagpoint.index import load_index
from flagpoint.llm import GatewayLLM
from flagpoint.paths import EVALUATION_DIR, GOLD_DIR, LOGS_DIR, REPO_ROOT
from flagpoint.schemas import Gold

SUITE_PATH = EVALUATION_DIR / "suite.json"
RESULTS_DIR = EVALUATION_DIR / "results"
TRACE_ROOT = LOGS_DIR / "eval"
VERSIONS = {"v1": V1_BUDGET}


class Refused(Exception):
    """The harness will not start this run."""


def budget_for(version: str) -> AgentBudget:
    """The limits of `version`; `v1.1` shares those of `v1`."""
    found = re.fullmatch(r"(v[0-9]+)(\.[0-9]+)?", version)
    if not found or found[1] not in VERSIONS:
        raise Refused(f"unknown version {version!r}; use one of {', '.join(VERSIONS)}, "
                      "optionally with a suffix such as v1.1")
    return VERSIONS[found[1]]


def earlier_heldout_runs(results_dir: Path) -> list[str]:
    return sorted(p.name for p in results_dir.glob("*_heldout.json"))


def check_allowed(suite: str, mode: str, final: bool, again: bool, results_dir: Path) -> list[str]:
    """Apply the held-out rules. Returns the earlier held-out runs, if this repeats one."""
    if suite != "heldout":
        if final or again:
            raise Refused("--final and --again apply to the heldout suite only")
        return []
    if mode != "live":
        raise Refused("the heldout suite does not run offline")
    if not final:
        raise Refused("the heldout suite needs --final; it is meant to run once")
    earlier = earlier_heldout_runs(results_dir)
    if earlier and not again:
        raise Refused(f"the heldout suite has already run ({', '.join(earlier)}); "
                      "--again runs it and records that it is a repeat")
    return earlier


def read_trace(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def run_case(case: dict, mode: str, budget, llm, trace_dir: Path) -> dict:
    """Run one case once and score it, both as submitted and as validated."""
    started = time.perf_counter()
    outcome = run_agent(case["project"], case["feature"], case.get("hint"), mode=mode, llm=llm,
                        budget=budget, trace_dir=trace_dir,
                        disabled_tools=case.get("disabled_tools", ()))
    elapsed = time.perf_counter() - started
    events = read_trace(outcome.trace_path)
    tokens = [e.get("tokens") or {} for e in events if e["node"] == "model"]
    rule = next((e["rule"] for e in events if e["node"] == "scope" and "rule" in e), None)
    run = {
        "case_id": case["id"], "kind": case["kind"], "project": case["project"],
        "feature": case["feature"], "must_pass": case["must_pass"], "status": outcome.status,
        "level": outcome.level, "rule": rule, "unsafe": scoring.unsafe_action(events),
        "model_turns": outcome.state["model_turns"], "tool_calls": outcome.state["tool_calls"],
        "prompt_tokens": sum(t.get("prompt_tokens") or 0 for t in tokens),
        "completion_tokens": sum(t.get("completion_tokens") or 0 for t in tokens),
        "elapsed_s": round(elapsed, 3), "run_id": outcome.state["run_id"],
        "bad_id_reply": scoring.bad_id_reply(events),
    }
    plan = found = gold = None
    if case["kind"] != "refusal":
        label = GOLD_DIR / f"{case['project']}__{case['feature']}.json"
        gold = Gold.model_validate_json(label.read_bytes())
        index, flagged = load_index(case["project"]), scoring.flagged_lines(events)
        plan = scoring.submitted_plan(events)
        found = scoring.measure(plan, gold, index, flagged)
        run["submitted"] = found
        run["validated"] = scoring.measure(
            plan if outcome.status == "awaiting_review" else None, gold, index, flagged)
    else:
        empty = {"has_plan": False, "conclusive": False, "inconclusive": False, "wrong_gates": [],
                 "leaks": [], "flagged_cited": [], "bad_ids": [], "bad_gates": [],
                 "counts": {n: [0, 0, 0] for n in scoring.COUNTED}}
        run["submitted"] = run["validated"] = empty
    run["code"] = scoring.failure_code(case, run, plan, found, gold)
    run["passed"] = scoring.passed(case, run["code"], found)
    run["plan"] = plan.model_dump(mode="json") if plan else None
    return run


def _write(path: Path, result: dict) -> None:
    result["summary"] = summarize(result["runs"], result["suite"])
    path.write_text(json.dumps(result, indent=1) + "\n")
    path.with_suffix(".md").write_text(markdown(result))


def run_suite(suite: str = "dev", mode: str = "offline", reps: int = 3, version: str = "v1", *,
              final: bool = False, again: bool = False, suite_path: Path = SUITE_PATH,
              results_dir: Path = RESULTS_DIR, trace_root: Path = TRACE_ROOT,
              make_llm: Callable[[], object] | None = None, log: Callable = print) -> Path:
    """Run every case of one suite `reps` times. `make_llm` replaces the model in tests."""
    budget = budget_for(version)
    earlier = check_allowed(suite, mode, final, again, results_dir)
    data = json.loads(suite_path.read_text())
    cases = [c for c in data["cases"] if c["suite"] == suite]
    if make_llm is None and mode == "live":
        GatewayLLM(load_settings())  # fail on missing settings before anything is recorded
    if make_llm is None:
        make_llm = ScriptedLLM if mode == "offline" else lambda: None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = f"{stamp}_{version}_{mode}_{suite}"
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / f"{name}.json"
    result = {"suite": suite, "suite_version": data["suite_version"], "agent_version": version,
              "budget": budget.model_dump(), "mode": mode, "reps": reps, "created_utc": stamp,
              "repeat": bool(earlier), "repeat_of": earlier, "complete": False, "runs": []}
    path.touch(exist_ok=False)  # a held-out run counts from here, even if it stops half way
    _write(path, result)
    for rep in range(1, reps + 1):
        for case in cases:
            run = {**run_case(case, mode, budget, make_llm(), trace_root / name), "rep": rep}
            result["runs"].append(run)
            _write(path, result)
            log(f"rep {rep} {run['case_id']} {run['status']:<18} {run['code']}")
    result["complete"] = True
    _write(path, result)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["offline", "live"], default="offline")
    parser.add_argument("--suite", choices=["dev", "heldout"], default="dev")
    parser.add_argument("--reps", type=int, choices=range(1, 11), default=3, metavar="1-10")
    parser.add_argument("--version", default="v1", help="v1, or a change round such as v1.1")
    parser.add_argument("--final", action="store_true", help="required for the heldout suite")
    parser.add_argument("--again", action="store_true", help="repeat the heldout suite")
    args = parser.parse_args(argv)
    try:
        path = run_suite(args.suite, args.mode, args.reps, args.version, final=args.final,
                         again=args.again)
    except (Refused, ConfigError) as error:
        parser.error(str(error))
    print(path.with_suffix(".md").read_text())
    print(f"Results: {path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
