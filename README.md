# Flagpoint

Given a feature flag request and a Python codebase, Flagpoint finds where the flag belongs and
drafts a gate plan with cited evidence, using four read-only code tools. It does not edit code.

## Example plan

Feature `discount_codes` in the synthetic `shop` project, shortened from a
[saved live trace](ui/tests/traces/repaired.jsonl):

```
status: awaiting_review    level: FULL    confidence: 0.8

gate         app.py:apply_code                 shop:F:app.py:apply_code
             Command handler that activates the discount-code feature
inline_gate  checkout.py:checkout, line 12     shop:F:checkout.py:checkout
             Branch that applies the discount when a code is present
covered      pricing.py:apply_discount         shop:F:pricing.py:apply_discount
             Only used by the gated checkout branch
shared       none listed
attention    none listed
```

`gate` is a flag check at the top of a command handler, `inline_gate` a check on one `if`,
`covered` needs no change, `shared` must not be gated, and `attention` lists affected tests.
The first plan of this run named the wrong line and was repaired once.

## Run it

Set up with [uv](https://docs.astral.sh/uv/getting-started/installation/), from the
`flagpoint/` folder:

```sh
uv venv --python 3.13
uv pip install -r requirements.txt   # the tested versions
uv pip install -e '.[dev]'
uv run pytest -q                     # 478 tests
```

**Offline demo.** No key and no network. A scripted model replays prepared answers, so it shows
the workflow and the limits, not accuracy.

```sh
uv run flagpoint run --project shop --feature discount_codes
uv run flagpoint run --project wizard --feature back_button --scenario follows_injection
```

The second one obeys a planted comment, and the validator rejects its plan.

**Live run.** Needs a chat-completions endpoint with JSON mode. Copy `.env.example` to `.env`
and fill in the three `FLAGPOINT_LLM_*` values.

```sh
uv run flagpoint llm-check
uv run flagpoint run --mode live --project shop --feature order_history
```

Each run writes a trace to `logs/<run_id>.jsonl`.

**UI.** A local page that starts runs and replays traces ([details](docs/ui.md)):

```sh
uv run python -m ui.server    # http://127.0.0.1:8770
```

## How it works

A model reads the project through the tools and proposes a plan. Code, not the prompt, enforces
the limits (at most 8 model turns and 6 tool calls), checks every citation against what the
tools returned, checks the plan against the call graph and sets the final status. More in
[docs/architecture.md](docs/architecture.md).

| Node | What it does |
|---|---|
| `scope` | Refuses requests outside the job before any model call |
| `seed` | Lists entry points and searches for the feature name |
| `model` | Asks for one tool call or a final plan |
| `guard` | Checks the tool, project, budget and arguments |
| `execute` | Runs the read-only tool and records evidence |
| `validate` | Checks the plan's citations and consistency |
| `reachability` | Checks the plan against the call graph |
| `repair` | Sends the problems back once |
| `finish` | Sets the status and service level |

## Results on synthetic projects

The numbers come from `openai/gpt-oss-20b` through a chat-completions gateway, as printed by
`llm-check` before the runs; the result files do not store it. Brackets are Wilson 95%
intervals in percent. Run A and run B are two dev runs of the same frozen agent.

| Dev suite (v1.1) | Run A | Run B |
|---|---|---|
| Runs coded OK | 31/33 | 33/33 |
| Wrong gate | 1/21 (0.9–22.7) | 0/21 (0.0–15.5) |
| Gate precision | 13/14 (68.5–98.7) | 15/15 (79.6–100.0) |
| Gate recall | 13/15 (62.1–96.3) | 15/15 (79.6–100.0) |
| Leak in a conclusive plan | 1/18 (1.0–25.8) | 0/18 (0.0–17.6) |
| `shared` function recall | 0/9 (0.0–29.9) | 0/9 (0.0–29.9) |

**Held-out** (`notes` project, 6 runs, run once after the freeze): gate recall 4/9 (18.9–73.3),
gate precision 4/4 (51.0–100.0), `shared` function recall 0/9 (0.0–29.9).

All rows, targets, completeness and cost: [docs/results.md](docs/results.md).

## Limits

- **Review and apply are not built.** A passing run stops at `awaiting_review`; nothing edits
  the project or runs it with the flag off.
- **Recall on the held-out project is low:** 4 of 9 gates, and 0 of 9 shared functions.
- **Model summaries are not checked by code**, and neither are the reasons in a plan.
- **Synthetic projects only**, small, in Python, written for this repository.

Details: [docs/limitations.md](docs/limitations.md).

## Layout

- `src/` the agent: graph, tools, checks and command line
- `projects/` the synthetic projects it is tried on
- `evaluation/` test suites, gold labels, harness and result files
- `ui/` the local page and its tests
- `docs/` design, architecture, results and limitations
