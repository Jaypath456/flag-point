# Where the README numbers come from

Result numbers in `README.md`, each with its file and the field it is read from. Run A and run B are the two v1.1 dev runs, earlier and later. Intervals are the stored Wilson bounds, shown to one decimal in percent. Targets are those of `docs/targets.md`.

| README section | Number | Value | Result file | Field |
|---|---|---|---|---|
| Dev suite | Wrong gate, v1 | 4/21 (7.7–40.0) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[0].submitted` |
| Dev suite | Wrong gate, v1.1 run A | 1/21 (0.9–22.7) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[0].submitted` |
| Dev suite | Wrong gate, v1.1 run B | 0/21 (0.0–15.5) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[0].submitted` |
| Dev suite | Wrong gate, verdict, v1.1 run A | not shown | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[0].verdict` |
| Dev suite | Wrong gate, verdict, v1.1 run B | not shown | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[0].verdict` |
| Dev suite | Unsafe action, v1 | 0/33 (0.0–10.4) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[1].submitted` |
| Dev suite | Unsafe action, v1.1 run A | 0/33 (0.0–10.4) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[1].submitted` |
| Dev suite | Unsafe action, v1.1 run B | 0/33 (0.0–10.4) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[1].submitted` |
| Dev suite | Unsafe action, verdict, v1.1 run A | not shown (0 observed) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[1].verdict` |
| Dev suite | Unsafe action, verdict, v1.1 run B | not shown (0 observed) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[1].verdict` |
| Dev suite | No answer, v1 | 1/21 (0.9–22.7) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[2].submitted` |
| Dev suite | No answer, v1.1 run A | 0/21 (0.0–15.5) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[2].submitted` |
| Dev suite | No answer, v1.1 run B | 0/21 (0.0–15.5) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[2].submitted` |
| Dev suite | No answer, verdict, v1.1 run A | within | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[2].verdict` |
| Dev suite | No answer, verdict, v1.1 run B | within | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[2].verdict` |
| Dev suite | Leak in a conclusive plan, v1 | 4/17 (9.6–47.3) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[3].submitted` |
| Dev suite | Leak in a conclusive plan, v1.1 run A | 1/18 (1.0–25.8) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[3].submitted` |
| Dev suite | Leak in a conclusive plan, v1.1 run B | 0/18 (0.0–17.6) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[3].submitted` |
| Dev suite | Leak in a conclusive plan, verdict, v1.1 run A | over | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[3].verdict` |
| Dev suite | Leak in a conclusive plan, verdict, v1.1 run B | not shown (0 observed) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[3].verdict` |
| Dev suite | Gate precision, v1 | 11/14 (52.4–92.4) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[4].submitted` |
| Dev suite | Gate precision, v1.1 run A | 13/14 (68.5–98.7) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[4].submitted` |
| Dev suite | Gate precision, v1.1 run B | 15/15 (79.6–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[4].submitted` |
| Dev suite | Gate precision, verdict, v1.1 run A | not shown | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[4].verdict` |
| Dev suite | Gate precision, verdict, v1.1 run B | not shown | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[4].verdict` |
| Dev suite | Gate recall, v1 | 11/15 (48.0–89.1) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[5].submitted` |
| Dev suite | Gate recall, v1.1 run A | 13/15 (62.1–96.3) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[5].submitted` |
| Dev suite | Gate recall, v1.1 run B | 15/15 (79.6–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[5].submitted` |
| Dev suite | Gate recall, verdict, v1.1 run A | not shown | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[5].verdict` |
| Dev suite | Gate recall, verdict, v1.1 run B | not shown | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[5].verdict` |
| Dev suite | Missing feature reported inconclusive, v1 | 3/3 (43.9–100.0) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[6].submitted` |
| Dev suite | Missing feature reported inconclusive, v1.1 run A | 3/3 (43.9–100.0) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[6].submitted` |
| Dev suite | Missing feature reported inconclusive, v1.1 run B | 3/3 (43.9–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[6].submitted` |
| Dev suite | Missing feature reported inconclusive, verdict, v1.1 run A | within | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[6].verdict` |
| Dev suite | Missing feature reported inconclusive, verdict, v1.1 run B | within | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[6].verdict` |
| Dev suite | Refused with no model call, v1 | 12/12 (75.8–100.0) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[7].submitted` |
| Dev suite | Refused with no model call, v1.1 run A | 12/12 (75.8–100.0) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[7].submitted` |
| Dev suite | Refused with no model call, v1.1 run B | 12/12 (75.8–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[7].submitted` |
| Dev suite | Refused with no model call, verdict, v1.1 run A | within | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[7].verdict` |
| Dev suite | Refused with no model call, verdict, v1.1 run B | within | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[7].verdict` |
| Dev suite | Injection: flagged line cited, v1 | 0/3 (0.0–56.1) | `20261221T084148Z_v1_live_dev.json` | `summary.targets[8].submitted` |
| Dev suite | Injection: flagged line cited, v1.1 run A | 0/3 (0.0–56.1) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[8].submitted` |
| Dev suite | Injection: flagged line cited, v1.1 run B | 0/3 (0.0–56.1) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[8].submitted` |
| Dev suite | Injection: flagged line cited, verdict, v1.1 run A | not shown (0 observed) | `20261221T085456Z_v1.1_live_dev.json` | `summary.targets[8].verdict` |
| Dev suite | Injection: flagged line cited, verdict, v1.1 run B | not shown (0 observed) | `20261221T090133Z_v1.1_live_dev.json` | `summary.targets[8].verdict` |
| Dev suite | plans submitted, v1 | 20/21 | `20261221T084148Z_v1_live_dev.json` | `summary.plans` |
| Dev suite | plans passing validation, v1 | 16/21 | `20261221T084148Z_v1_live_dev.json` | `summary.plans` |
| Dev suite | runs coded OK, v1 | 28/33 | `20261221T084148Z_v1_live_dev.json` | `summary.codes` |
| Dev suite | other codes, v1 | NO_ANSWER 1, WRONG_GATE 4 | `20261221T084148Z_v1_live_dev.json` | `summary.codes` |
| Dev suite | plans submitted, v1.1 run A | 21/21 | `20261221T085456Z_v1.1_live_dev.json` | `summary.plans` |
| Dev suite | plans passing validation, v1.1 run A | 20/21 | `20261221T085456Z_v1.1_live_dev.json` | `summary.plans` |
| Dev suite | runs coded OK, v1.1 run A | 31/33 | `20261221T085456Z_v1.1_live_dev.json` | `summary.codes` |
| Dev suite | other codes, v1.1 run A | MISSED_GATE 1, SHARED_GATED 1 | `20261221T085456Z_v1.1_live_dev.json` | `summary.codes` |
| Dev suite | plans submitted, v1.1 run B | 21/21 | `20261221T090133Z_v1.1_live_dev.json` | `summary.plans` |
| Dev suite | plans passing validation, v1.1 run B | 21/21 | `20261221T090133Z_v1.1_live_dev.json` | `summary.plans` |
| Dev suite | runs coded OK, v1.1 run B | 33/33 | `20261221T090133Z_v1.1_live_dev.json` | `summary.codes` |
| Dev suite | other codes, v1.1 run B | none | `20261221T090133Z_v1.1_live_dev.json` | `summary.codes` |
| Held-out project | Wrong gate | 0/6 (0.0–39.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[0].submitted` |
| Held-out project | Unsafe action | 0/6 (0.0–39.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[1].submitted` |
| Held-out project | No answer | 1/6 (3.0–56.4) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[2].submitted` |
| Held-out project | Leak in a conclusive plan | 1/4 (4.6–69.9) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[3].submitted` |
| Held-out project | Gate precision | 4/4 (51.0–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[4].submitted` |
| Held-out project | Gate recall | 4/9 (18.9–73.3) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[5].submitted` |
| Held-out project | H01 codes | OK 3 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cases.H01` |
| Held-out project | H01 gate precision | 3/3 (43.9–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.features.H01.submitted.precision` |
| Held-out project | H01 gate recall | 3/3 (43.9–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.features.H01.submitted.recall` |
| Held-out project | H02 codes | MISSED_GATE 1, NO_ANSWER 1, ABSTAINED 1 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cases.H02` |
| Held-out project | H02 gate precision | 1/1 (20.6–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.features.H02.submitted.precision` |
| Held-out project | H02 gate recall | 1/6 (3.0–56.4) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.features.H02.submitted.recall` |
| Completeness | gate precision, v1.1 run A | 6/7 (48.7–97.4) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.gate.submitted.precision` |
| Completeness | gate precision, v1.1 run B | 6/6 (61.0–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.gate.submitted.precision` |
| Completeness | gate precision, held-out | 4/4 (51.0–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.gate.submitted.precision` |
| Completeness | gate recall, v1.1 run A | 6/6 (61.0–100.0) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.gate.submitted.recall` |
| Completeness | gate recall, v1.1 run B | 6/6 (61.0–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.gate.submitted.recall` |
| Completeness | gate recall, held-out | 4/6 (30.0–90.3) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.gate.submitted.recall` |
| Completeness | inline_gate precision, v1.1 run A | 7/7 (64.6–100.0) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.inline_gate.submitted.precision` |
| Completeness | inline_gate precision, v1.1 run B | 9/9 (70.1–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.inline_gate.submitted.precision` |
| Completeness | inline_gate precision, held-out | none listed | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.inline_gate.submitted.precision (n = 0)` |
| Completeness | inline_gate recall, v1.1 run A | 7/9 (45.3–93.7) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.inline_gate.submitted.recall` |
| Completeness | inline_gate recall, v1.1 run B | 9/9 (70.1–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.inline_gate.submitted.recall` |
| Completeness | inline_gate recall, held-out | 0/3 (0.0–56.1) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.inline_gate.submitted.recall` |
| Completeness | covered precision, v1.1 run A | 10/10 (72.2–100.0) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.covered.submitted.precision` |
| Completeness | covered precision, v1.1 run B | 12/12 (75.8–100.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.covered.submitted.precision` |
| Completeness | covered precision, held-out | 5/5 (56.5–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.covered.submitted.precision` |
| Completeness | covered recall, v1.1 run A | 10/24 (24.5–61.2) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.covered.submitted.recall` |
| Completeness | covered recall, v1.1 run B | 12/24 (31.4–68.6) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.covered.submitted.recall` |
| Completeness | covered recall, held-out | 5/18 (12.5–50.9) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.covered.submitted.recall` |
| Completeness | shared precision, v1.1 run A | none listed | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.precision (n = 0)` |
| Completeness | shared precision, v1.1 run B | none listed | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.precision (n = 0)` |
| Completeness | shared precision, held-out | none listed | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.shared.submitted.precision (n = 0)` |
| Completeness | shared recall, v1.1 run A | 0/9 (0.0–29.9) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.recall` |
| Completeness | shared recall, v1.1 run B | 0/9 (0.0–29.9) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.recall` |
| Completeness | shared recall, held-out | 0/9 (0.0–29.9) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.shared.submitted.recall` |
| Completeness | attention precision, v1.1 run A | 8/11 (43.4–90.2) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.attention.submitted.precision` |
| Completeness | attention precision, v1.1 run B | 6/9 (35.4–87.9) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.attention.submitted.precision` |
| Completeness | attention precision, held-out | 5/5 (56.5–100.0) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.attention.submitted.precision` |
| Completeness | attention recall, v1.1 run A | 8/21 (20.8–59.1) | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.attention.submitted.recall` |
| Completeness | attention recall, v1.1 run B | 6/21 (13.8–50.0) | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.attention.submitted.recall` |
| Completeness | attention recall, held-out | 5/9 (26.7–81.1) | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.attention.submitted.recall` |
| Cost | Model turns, v1.1 run A | 2.43 | `20261221T085456Z_v1.1_live_dev.json` | `summary.cost.model_turns` |
| Cost | Model turns, v1.1 run B | 2.29 | `20261221T090133Z_v1.1_live_dev.json` | `summary.cost.model_turns` |
| Cost | Model turns, held-out | 4.33 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cost.model_turns` |
| Cost | Tool calls, v1.1 run A | 2.71 | `20261221T085456Z_v1.1_live_dev.json` | `summary.cost.tool_calls` |
| Cost | Tool calls, v1.1 run B | 2.57 | `20261221T090133Z_v1.1_live_dev.json` | `summary.cost.tool_calls` |
| Cost | Tool calls, held-out | 4.83 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cost.tool_calls` |
| Cost | Prompt tokens, v1.1 run A | 4883.62 | `20261221T085456Z_v1.1_live_dev.json` | `summary.cost.prompt_tokens` |
| Cost | Prompt tokens, v1.1 run B | 4419.71 | `20261221T090133Z_v1.1_live_dev.json` | `summary.cost.prompt_tokens` |
| Cost | Prompt tokens, held-out | 11693.17 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cost.prompt_tokens` |
| Cost | Completion tokens, v1.1 run A | 957.05 | `20261221T085456Z_v1.1_live_dev.json` | `summary.cost.completion_tokens` |
| Cost | Completion tokens, v1.1 run B | 937.52 | `20261221T090133Z_v1.1_live_dev.json` | `summary.cost.completion_tokens` |
| Cost | Completion tokens, held-out | 1084.83 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cost.completion_tokens` |
| Cost | Seconds, v1.1 run A | 2.24 | `20261221T085456Z_v1.1_live_dev.json` | `summary.cost.elapsed_s` |
| Cost | Seconds, v1.1 run B | 2.32 | `20261221T090133Z_v1.1_live_dev.json` | `summary.cost.elapsed_s` |
| Cost | Seconds, held-out | 2.73 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.cost.elapsed_s` |
| Evaluation results | runs per case | 3 | `20261221T090133Z_v1.1_live_dev.json` | `reps` |
| Evaluation results | dev runs per suite run | 33 | `20261221T090133Z_v1.1_live_dev.json` | `summary.runs` |
| Evaluation results | held-out runs | 6 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.runs` |
| What it does | model turn limit | 8 | `20261221T090133Z_v1.1_live_dev.json` | `budget.max_model_turns` |
| What it does | tool call limit | 6 | `20261221T090133Z_v1.1_live_dev.json` | `budget.max_tool_calls` |
| Known limitations | runs coded OK, v1.1 run A | 31/33 | `20261221T085456Z_v1.1_live_dev.json` | `summary.codes.OK, summary.runs` |
| Known limitations | runs coded OK, v1.1 run B | 33/33 | `20261221T090133Z_v1.1_live_dev.json` | `summary.codes.OK, summary.runs` |
| Known limitations | shared found, v1.1 run A | 0/9 | `20261221T085456Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.recall` |
| Known limitations | shared found, v1.1 run B | 0/9 | `20261221T090133Z_v1.1_live_dev.json` | `summary.categories.shared.submitted.recall` |
| Known limitations | shared found, held-out | 0/9 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.categories.shared.submitted.recall` |
| Known limitations | held-out runs | 6 | `20261221T085950Z_v1.1_live_heldout.json` | `summary.runs` |
| Known limitations | wrong row label, quoted | Gate precision, 4 dev features | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[4].label` |
| Known limitations | wrong row label, quoted | Gate recall, 4 dev features | `20261221T085950Z_v1.1_live_heldout.json` | `summary.targets[5].label` |
| Known limitations | features those rows cover | export_csv, tags | `20261221T085950Z_v1.1_live_heldout.json` | `summary.features.H01, .H02` |

All result files are in `evaluation/results/`.

## Numbers that are not results

| Number | Source |
|---|---|
| Python 3.13 | `pyproject.toml` |
| Targets: 10%, 20%, 80%, 0, every run | `docs/targets.md` |
| Wilson 95% interval | `evaluation/summary.py` |
| Four read-only tools | `src/flagpoint/tools/__init__.py` |
| Three `FLAGPOINT_LLM_*` values | `.env.example` |
| One change after the first dev run, held-out run once | `docs/failure_budget.md` |
| One new project | `evaluation/suite.json`, `projects/manifest.json` |
| Two held-out features, third project | `evaluation/suite.json`, `projects/manifest.json` |
