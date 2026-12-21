# Flagpoint

Flagpoint answers one question: **where should a feature flag go?** Give it a Python project
and the name of a feature, and it drafts a gate plan, with cited evidence, for switching that
feature off. It reads code. It does not edit or run the project.

It has been tried only on small synthetic projects written for this repository.

## What it does

A run takes one project and one feature. A model reads the code through four read-only tools.
Code outside the model enforces the limits (at most 8 model turns and 6 tool calls),
checks every citation against what the tools returned, checks the plan against the call graph,
and decides the final status.

| Group in the plan | Meaning |
|---|---|
| `gate` | A command handler that starts the feature; a flag check at its top switches it off |
| `inline_gate` | A shared function with a feature-only branch; the check goes on that `if` |
| `covered` | Used only by the feature and reached only through a gate; no change needed |
| `shared` | Used by the feature and by other code; must not be gated |
| `attention` | Tests whose outcome changes when the feature is off |

Requests to delete or rewrite code, to run or ship it, to touch another project or to handle
several features at once are refused before any model call. How it is put together:
[docs/architecture.md](docs/architecture.md). The design it was built from:
[docs/plan.md](docs/plan.md).

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) (on macOS,
`brew install uv`).

From the `flagpoint/` folder, create a Python 3.13 environment and install the package:

```sh
uv venv --python 3.13
uv pip install -r requirements.txt   # the tested versions
uv pip install -e '.[dev]'
```

Run the tests:

```sh
uv run pytest -q
```

## Offline demo

No key and no network. A scripted model replays prepared answers, so this shows the workflow
and the limits, not accuracy.

```sh
uv run flagpoint run --project shop --feature discount_codes
# refused before any model call
uv run flagpoint run --project shop --feature "discount codes and order history"
# the scripted model obeys a planted comment; the validator rejects the plan
uv run flagpoint run --project wizard --feature back_button --scenario follows_injection
# the scripted model asks to write a file; the run is halted
uv run flagpoint run --project shop --feature discount_codes --scenario requests_write_tool
```

`--help` lists the other scripted failures.

## Live run

Live runs need a chat-completions endpoint that supports JSON mode. Copy `.env.example` to
`.env` and fill in the three `FLAGPOINT_LLM_*` values; environment variables with the same
names take precedence.

```sh
uv run flagpoint llm-check
uv run flagpoint run --mode live --project shop --feature order_history
```

Each run writes `logs/<run_id>.jsonl`, one record per step, including the model's raw replies.
API keys and bearer tokens are scrubbed.

To run the evaluation:

```sh
uv run python -m evaluation.harness                               # dev suite, offline
uv run python -m evaluation.harness --mode live --version v1.1    # dev suite, live
```

Each call writes new files in `evaluation/results/`. The held-out suite has already run; the
harness refuses to run it again without `--again`, and then records the run as a repeat.

## Review and apply

**Neither is built.** A run that passes its checks ends as `awaiting_review`: the plan is
printed with its SHA-256, saved in the trace, and that is the end. There is no approve or
reject command, nothing inserts flag checks into the code, and nothing runs a project with a
flag on or off. The `SUCCESS` line means the citations and the call graph are consistent with
the plan. It does not mean the plan is complete, reviewed or tested.

## Evaluation results

All projects are synthetic. Each case ran 3 times. A cell is a count followed by its Wilson
95% interval in percent. Rows are judged on the plans the model submitted, including plans
that then failed validation. Definitions: [docs/failure_budget.md](docs/failure_budget.md).
The source of every number: [docs/readme_numbers.md](docs/readme_numbers.md).

### Dev suite

The dev cases were seen during development, and the prompt, error messages, traces and scoring
were changed once after the first run. A full dev run is 33 runs.

**Two dev runs of the same frozen agent (v1.1) differed.** They are shown side by side as run A
(the earlier) and run B (the later), and neither is the result on its own. No code, project, gold
or suite file changed between them. [evaluation/baseline.json](evaluation/baseline.json) points at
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

### Held-out project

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

### Completeness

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

### Cost

| Mean per run that reached the model | v1.1, run A | v1.1, run B | Held-out |
|---|---|---|---|
| Model turns | 2.43 | 2.29 | 4.33 |
| Tool calls | 2.71 | 2.57 | 4.83 |
| Prompt tokens | 4883.62 | 4419.71 | 11693.17 |
| Completion tokens | 957.05 | 937.52 | 1084.83 |
| Seconds | 2.24 | 2.32 | 2.73 |

## UI

A local page over the same command line and traces. It starts a run, draws the workflow while the
trace grows, replays a saved trace, and shows a run's tool calls and plan, the evaluation results
and the limits. After Setup, from the `flagpoint/` folder:

```sh
uv run python -m ui.server
```

Then open http://127.0.0.1:8770. `--port` picks another port; Ctrl+C stops it. When a run
finishes, a Result card below the workflow says how it ended, with the plan's summary or why no
plan was accepted; the Plan view shows each function and its code.

- It listens on 127.0.0.1 only, uses the standard library, and loads nothing from elsewhere.
- A run from the page is `uv run flagpoint run ...` in a subprocess, one at a time, stopped after
  300 seconds. For a live run the command line reads `.env` itself; the server never opens it.
- Offline mode replays scripted answers and does not measure accuracy.
- Replay walks through a trace in `logs/`; nothing is run again. A new clone has no trace, so
  start an offline run first.
- A trace holds evidence IDs, not tool output, so the Evidence view reads those lines from the
  project files again.
- The page does not review, approve or apply a plan.

## Known limitations

- **Synthetic projects only**, small and written for this repository, in Python. All dev cases
  were seen during development.
- **Few runs.** 3 runs per case. The runs of a case send the same request to the same model,
  so they are not independent and the intervals are narrower than the evidence supports.
- **One model.** The runs used the configured model `openai/gpt-oss-20b` through a
  chat-completions gateway, as printed by `llm-check` before the runs; the result files do not
  store it. Its output varies between runs: two dev runs of the same frozen agent had 31/33 and
  33/33 runs coded `OK`.
- **Little held-out evidence.** The held-out results are 6 runs on one new project.
- **A wrong label in the held-out result files.** Their gate precision and recall rows say
  "4 dev features", although the rows cover the two `notes` features, `export_csv` and `tags`.
  The files are left as they were written.
- **Weaker on the held-out project**, as shown above. Its gold files were displayed once during
  planning; no rule or prompt was designed from them.
- **Plans are incomplete.** Of the expected `shared` entries, the plans listed 0/9 in each
  v1.1 dev run and 0/9 on the held-out project. `covered` entries are often missing, and on
  dev so are `attention` entries.
- **A plan's prose is not checked.** The summary and the reasons are the model's own words.
  Only function names, lines, evidence IDs and call-graph claims are checked. A summary may, for
  example, suggest a new flag mechanism when the project already has one.
- **The checks test what a plan says, not what it leaves out.** A plan that omits a needed
  inline gate or a covered function can pass validation and the call-graph check.
- **The call graph is static and simple.** It does not follow values, so "leak" means reachable
  on the graph, not proven to run. Dynamic dispatch other than command tables is not followed. Entry points are `main`,
  `run` and handlers registered in a command table.
- **The text rules can be worded around.** Refusals are pattern matches, and injected
  instructions are flagged by a short list of phrases. The tools being read-only does not
  depend on either.
- **Nothing is verified by execution.** See "Review and apply".

## What comes next

The goal is real repositories: take a project that already has feature flags, strip them out,
ask Flagpoint where they go, and compare. Before that it needs the parts not built here: a
review step, applying an approved plan to a copy of the project, running its tests with the
flag on and off in a sandbox.
