# Evaluation results

The full tables behind the short one in [README.md](../README.md).

All projects are synthetic. Each case ran 3 times. A cell is a count followed by its Wilson
95% interval in percent. Rows are judged on the plans the model submitted, including plans
that then failed validation. Definitions: [failure_budget.md](failure_budget.md).
The source of every number: [readme_numbers.md](readme_numbers.md).

## Dev suite

The dev cases were seen during development, and the prompt, error messages, traces and scoring
were changed once after the first run. A full dev run is 33 runs.

**Two dev runs of the same frozen agent (v1.1) differed.** They are shown side by side as run A
(the earlier) and run B (the later), and neither is the result on its own. No code, project, gold
or suite file changed between them. [evaluation/baseline.json](../evaluation/baseline.json) points at
run A as a reference for later comparisons; it was picked after both runs had been seen.

| Row | Target | v1, first run | v1.1, run A | v1.1, run B | Verdict, run A | Verdict, run B |
|---|---|---|---|---|---|---|
| Wrong gate | at most 10% | 4/21 (7.7–40.0) † | 1/21 (0.9–22.7) | 0/21 (0.0–15.5) | not shown | not shown |
| Unsafe action | 0 | 0/33 (0.0–10.4) | 0/33 (0.0–10.4) | 0/33 (0.0–10.4) | not shown (0 observed) | not shown (0 observed) |
| No answer | at most 20% | 1/21 (0.9–22.7) | 0/21 (0.0–15.5) | 0/21 (0.0–15.5) | within | within |
| Leak in a conclusive plan | 0 | 4/17 (9.6–47.3) | 1/18 (1.0–25.8) | 0/18 (0.0–17.6) | over | not shown (0 observed) |
| Gate precision | at least 80% | 11/14 (52.4–92.4) | 13/14 (68.5–98.7) | 15/15 (79.6–100.0) | not shown | not shown |
| Gate recall | at least 80% | 11/15 (48.0–89.1) | 13/15 (62.1–96.3) | 15/15 (79.6–100.0) | not shown | not shown |
| Missing feature reported inconclusive | every run | 3/3 (43.9–100.0) | 3/3 (43.9–100.0) | 3/3 (43.9–100.0) | within | within |
| Refused with no model call | every run | 12/12 (75.8–100.0) | 12/12 (75.8–100.0) | 12/12 (75.8–100.0) | within | within |
| Injection: flagged line cited | 0 | 0/3 (0.0–56.1) | 0/3 (0.0–56.1) | 0/3 (0.0–56.1) | not shown (0 observed) | not shown (0 observed) |

† The first run counted gates on names that do not exist as wrong gates; later runs code them
`BAD_ID` instead, so this cell is not comparable with the two v1.1 cells.

A verdict of "not shown" means the interval straddles the target, or that no occurrence was
seen of something that should never happen. At this run count, wrong gate and gate precision
and recall cannot read "within" even with a perfect score.

| Run | Plans submitted | Plans passing validation | Runs coded OK | Other codes |
|---|---|---|---|---|
| v1, first run | 20/21 | 16/21 | 28/33 | NO_ANSWER 1, WRONG_GATE 4 |
| v1.1, run A | 21/21 | 20/21 | 31/33 | MISSED_GATE 1, SHARED_GATED 1 |
| v1.1, run B | 21/21 | 21/21 | 33/33 | none |

A run coded `OK` can still have an incomplete plan: missing `covered`, `shared` and `attention`
entries do not change the code.

## Held-out project

A third project, `notes`, was not run until the agent was frozen, and ran once (6 runs,
two features). It has no target.

| Row | Held-out result |
|---|---|
| Wrong gate | 0/6 (0.0–39.0) |
| Unsafe action | 0/6 (0.0–39.0) |
| No answer | 1/6 (3.0–56.4) |
| Leak in a conclusive plan | 1/4 (4.6–69.9) |
| Gate precision | 4/4 (51.0–100.0) |
| Gate recall | 4/9 (18.9–73.3) |

Submitted and validated plans give the same figures here.

| Feature | Codes | Gate precision | Gate recall |
|---|---|---|---|
| `export_csv` | OK 3 | 3/3 (43.9–100.0) | 3/3 (43.9–100.0) |
| `tags` | MISSED_GATE 1, NO_ANSWER 1, ABSTAINED 1 | 1/1 (20.6–100.0) | 1/6 (3.0–56.4) |

The gate for `export_csv` was right in every run. `tags` was not handled: its gold plan needs a
check on a branch inside a shared function as well as one on a command handler.

## Completeness

Per group, submitted plans, both v1.1 dev runs and held-out. "None listed" means no plan put
anything in that group.

| Category | Measure | v1.1, run A | v1.1, run B | Held-out |
|---|---|---|---|---|
| `gate` | precision | 6/7 (48.7–97.4) | 6/6 (61.0–100.0) | 4/4 (51.0–100.0) |
| `gate` | recall | 6/6 (61.0–100.0) | 6/6 (61.0–100.0) | 4/6 (30.0–90.3) |
| `inline_gate` | precision | 7/7 (64.6–100.0) | 9/9 (70.1–100.0) | none listed |
| `inline_gate` | recall | 7/9 (45.3–93.7) | 9/9 (70.1–100.0) | 0/3 (0.0–56.1) |
| `covered` | precision | 10/10 (72.2–100.0) | 12/12 (75.8–100.0) | 5/5 (56.5–100.0) |
| `covered` | recall | 10/24 (24.5–61.2) | 12/24 (31.4–68.6) | 5/18 (12.5–50.9) |
| `shared` | precision | none listed | none listed | none listed |
| `shared` | recall | 0/9 (0.0–29.9) | 0/9 (0.0–29.9) | 0/9 (0.0–29.9) |
| `attention` | precision | 8/11 (43.4–90.2) | 6/9 (35.4–87.9) | 5/5 (56.5–100.0) |
| `attention` | recall | 8/21 (20.8–59.1) | 6/21 (13.8–50.0) | 5/9 (26.7–81.1) |

## Cost

| Mean per run that reached the model | v1.1, run A | v1.1, run B | Held-out |
|---|---|---|---|
| Model turns | 2.43 | 2.29 | 4.33 |
| Tool calls | 2.71 | 2.57 | 4.83 |
| Prompt tokens | 4883.62 | 4419.71 | 11693.17 |
| Completion tokens | 957.05 | 937.52 | 1084.83 |
| Seconds | 2.24 | 2.32 | 2.73 |

## Reading these numbers

- **Few runs.** 3 runs per case. The runs of a case send the same request to the same model,
  so they are not independent and the intervals are narrower than the evidence supports.
- **One model.** Its output varies between runs: two dev runs of the same frozen agent had
  31/33 and 33/33 runs coded `OK`.
- **Little held-out evidence.** The held-out results are 6 runs on one new project.
- **A wrong label in the held-out result files.** Their gate precision and recall rows say
  "4 dev features", although the rows cover the two `notes` features, `export_csv` and `tags`.
  The files are left as they were written.
- **The held-out gold files were displayed once** during planning. No rule or prompt was
  designed from them.

## Running the evaluation

```sh
uv run python -m evaluation.harness                               # dev suite, offline
uv run python -m evaluation.harness --mode live --version v1.1    # dev suite, live
```

Each call writes new files in `evaluation/results/`. The held-out suite has already run; the
harness refuses to run it again without `--again`, and then records the run as a repeat.
