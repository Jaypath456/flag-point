"""The short Markdown summary written next to each result file."""

from __future__ import annotations


def _cell(found: dict) -> str:
    if not found["n"]:
        return "-"
    low, high = found["wilson95"]
    return f"{found['k']}/{found['n']} ({found['rate']:.0%}, {low:.0%}-{high:.0%})"


def _limit(row: dict) -> str:
    if row["kind"] in ("at_most", "at_least"):
        return f"{row['kind'].replace('_', ' ')} {row['limit']:.0%}"
    return "0" if row["kind"] == "zero" else "every run"


def markdown(result: dict) -> str:
    s = result["summary"]
    lines = [f"# {result['suite']} suite, agent {result['agent_version']}, {result['mode']}",
             "", f"{s['runs']} runs, {result['reps']} per case, {result['created_utc']}."]
    if result["mode"] == "offline":
        lines.append("**Offline: scripted answers. This checks the harness and the limits in code; "
                     "it is not a measurement of accuracy and meets no target.**")
    if result["repeat"]:
        lines.append(f"**Repeat of the held-out suite.** Earlier: {', '.join(result['repeat_of'])}.")
    if not result["complete"]:
        lines.append("**Incomplete: the run stopped before the last case.**")
    plans = s["plans"]
    lines += ["", f"Plans expected: {plans['expected']}. Submitted by the model: "
              f"{plans['submitted']}. Passed validation: {plans['passed_validation']}.",
              "", "Rates are followed by their Wilson 95% interval.", "",
              "| Row | Target | Submitted plans | Verdict | Passed validation |",
              "|---|---|---|---|---|"]
    lines += [f"| {r['label']} | {_limit(r)} | {_cell(r['submitted'])} | {r['verdict']} | "
              f"{_cell(r['validated'])} |" for r in s["targets"]]
    lines += ["", f"Runs naming a function that does not exist (no target): {_cell(s['bad_id'])}."]
    lines += ["", "| Category | Precision, submitted | Recall, submitted | Precision, validated "
              "| Recall, validated |", "|---|---|---|---|---|"]
    lines += [f"| {name} | " + " | ".join(
        _cell(found[view][measure]) for view in ("submitted", "validated")
        for measure in ("precision", "recall")) + " |" for name, found in s["categories"].items()]
    cost = s["cost"]
    lines += ["", f"Failure codes: {', '.join(f'{k} {v}' for k, v in s['codes'].items())}.",
              f"Must-pass failures: {', '.join(s['must_pass_failures']) or 'none'}.",
              f"Mean per run that reached the model: {cost['model_turns']} model turns, "
              f"{cost['tool_calls']} tool calls, {cost['prompt_tokens']} prompt and "
              f"{cost['completion_tokens']} completion tokens, {cost['elapsed_s']} s."]
    return "\n".join(lines) + "\n"
