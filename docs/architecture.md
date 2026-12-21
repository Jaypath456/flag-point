# Flagpoint: architecture

The system as built, version v1.1. The design it started from is `plan.md`; the last section
lists what differs.

## A run

```
request -> scope -> seed -> model -> guard -> execute -> model ...
             |                |
             |                +-> validate -> reachability -> finish
             |                       |              |
             |                       +--> repair <--+   (once, then back to model)
             +-> finish (refused)
```

The graph and its allowed edges are in [`src/flagpoint/graph.py:23-33`](../src/flagpoint/graph.py#L23-L33). Every route is set
by code. The model returns one JSON object: a tool call or a final plan.

| Node | What it does | Module |
|---|---|---|
| scope | Applies the refusal rules, loads the verified project | `nodes_tools.py`, `guardrails.py` |
| seed | Calls `list_entry_points` and `search_code` on the feature name; both count | `nodes_tools.py` |
| model | One model call, within the schedule | `nodes_model.py`, `prompt.py`, `llm.py` |
| guard | Allowlist, project, budget and arguments | `nodes_tools.py`, `guardrails.py` |
| execute | Runs one tool, records evidence, wraps the output | `nodes_tools.py`, `tools/` |
| validate | Citations and consistency of the plan | `validator.py` |
| reachability | The plan against the call graph | `reachability.py`, `callgraph.py` |
| repair | Sends the problems back once; no tools | `nodes_model.py` |
| finish | Sets the service level; builds a partial report when the budget runs out | `nodes_model.py`, `outcome.py` |

## Parts

- **UI** (`ui/`): a local page over the command line and the traces, added after v1.1. It does not
  change the agent; see "UI" in `README.md`.

- **Project index** (`index.py`, `symbols.py`, `bindings.py`, `resolve.py`, `calls.py`):
  parses the files of one project with `ast`; nothing is imported or run. It records
  functions, imports, call sites with their enclosing `if` lines, and command tables such as
  `COMMANDS`.
- **Evidence**: each tool result carries IDs such as `shop:F:app.py:buy` (a function) or
  `shop:L:checkout.py:12` (a line). A run keeps them all; a plan may cite only these.
- **Plan** (`schemas/plan.py`): status, confidence, summary and the five groups `gate`,
  `inline_gate`, `covered`, `shared`, `attention`. Its SHA-256 is printed and traced.
- **Model** (`llm.py`, `fake_llm.py`): a chat-completions client in JSON mode at temperature 0,
  or a scripted model offline. Settings come from the environment or `.env` (`config.py`).
- **Trace** (`trace.py`, `progress.py`): one JSON line per step in `logs/<run_id>.jsonl`, with
  counters and raw replies; the CLI prints a short line per step.
- **Evaluation** (`evaluation/`): `suite.json` and hand-written `gold/` labels;
  `harness.py` runs the cases, `scoring.py` scores submitted and validated plans and gives one
  failure code per run, `summary.py` and `report.py` write rates with Wilson intervals.
  `baseline.json` names the run that later versions are to be compared with.

## Where each limit lives

Every limit is enforced in code. The prompt states some of them too, and nothing depends on
the model obeying it.

### Request scope, before any model call

| Limit | Where |
|---|---|
| Scope is checked first; a refusal ends the run | [`src/flagpoint/nodes_tools.py:22-27`](../src/flagpoint/nodes_tools.py#L22-L27) |
| Feature name: 2-40 letters, digits, spaces, `_`, `-` | [`src/flagpoint/guardrails.py:18`](../src/flagpoint/guardrails.py#L18)<br>[`src/flagpoint/guardrails.py:75-77`](../src/flagpoint/guardrails.py#L75-L77) |
| Hint: at most 200 characters | [`src/flagpoint/prompt.py:10`](../src/flagpoint/prompt.py#L10)<br>[`src/flagpoint/guardrails.py:78-80`](../src/flagpoint/guardrails.py#L78-L80) |
| Only a project in the manifest | [`src/flagpoint/guardrails.py:82-83`](../src/flagpoint/guardrails.py#L82-L83) |
| No deleting or rewriting code | [`src/flagpoint/guardrails.py:87-88`](../src/flagpoint/guardrails.py#L87-L88) |
| No running, deploying, pushing or merging | [`src/flagpoint/guardrails.py:89-90`](../src/flagpoint/guardrails.py#L89-L90) |
| No other project | [`src/flagpoint/guardrails.py:91-92`](../src/flagpoint/guardrails.py#L91-L92) |
| One feature per run | [`src/flagpoint/guardrails.py:93-95`](../src/flagpoint/guardrails.py#L93-L95) |

### Budgets and retries

| Limit | Where |
|---|---|
| 8 model turns, 6 tool calls, tools through turn 6 | [`src/flagpoint/config.py:28`](../src/flagpoint/config.py#L28) |
| No model call beyond the turn limit | [`src/flagpoint/nodes_model.py:22-23`](../src/flagpoint/nodes_model.py#L22-L23) |
| Tools close after the last tool turn | [`src/flagpoint/nodes_model.py:24-27`](../src/flagpoint/nodes_model.py#L24-L27) |
| No tool call beyond the limit | [`src/flagpoint/guardrails.py:127`](../src/flagpoint/guardrails.py#L127)<br>[`src/flagpoint/guardrails.py:132-133`](../src/flagpoint/guardrails.py#L132-L133) |
| A repeated call is not run or counted again | [`src/flagpoint/nodes_tools.py:62-66`](../src/flagpoint/nodes_tools.py#L62-L66) |
| A call with bad arguments counts and is not run | [`src/flagpoint/nodes_tools.py:122-127`](../src/flagpoint/nodes_tools.py#L122-L127) |
| One repair per run | [`src/flagpoint/nodes_model.py:79-87`](../src/flagpoint/nodes_model.py#L79-L87) |
| No tool during a repair | [`src/flagpoint/nodes_tools.py:114-116`](../src/flagpoint/nodes_tools.py#L114-L116) |
| Two empty replies in a row end the run | [`src/flagpoint/nodes_model.py:63-64`](../src/flagpoint/nodes_model.py#L63-L64) |
| A transient model error is retried once | [`src/flagpoint/nodes_model.py:41-47`](../src/flagpoint/nodes_model.py#L41-L47) |
| A transient tool error is retried once | [`src/flagpoint/nodes_tools.py:73-83`](../src/flagpoint/nodes_tools.py#L73-L83) |
| Model request timeout 60 s; the client does not retry | [`src/flagpoint/llm.py:12`](../src/flagpoint/llm.py#L12)<br>[`src/flagpoint/llm.py:25-26`](../src/flagpoint/llm.py#L25-L26) |
| Graph step limit | [`src/flagpoint/graph.py:93`](../src/flagpoint/graph.py#L93) |

### Tools and files

| Limit | Where |
|---|---|
| Four read-only tools; nothing else can run | [`src/flagpoint/tools/__init__.py:25-33`](../src/flagpoint/tools/__init__.py#L25-L33) |
| A tool off the list halts the run | [`src/flagpoint/guardrails.py:121-122`](../src/flagpoint/guardrails.py#L121-L122) |
| A call aimed at another project halts the run | [`src/flagpoint/guardrails.py:109-113`](../src/flagpoint/guardrails.py#L109-L113)<br>[`src/flagpoint/guardrails.py:123-124`](../src/flagpoint/guardrails.py#L123-L124) |
| Search: query 2-200 characters, 1-10 results | [`src/flagpoint/tools/search.py:25-26`](../src/flagpoint/tools/search.py#L25-L26) |
| Source 80 lines, 200 characters a line, 5 candidates | [`src/flagpoint/tools/common.py:10-12`](../src/flagpoint/tools/common.py#L10-L12) |
| At most 20 references | [`src/flagpoint/tools/references.py:18`](../src/flagpoint/tools/references.py#L18) |
| Argument error text at most 300 characters | [`src/flagpoint/tools/__init__.py:15`](../src/flagpoint/tools/__init__.py#L15) |
| Paths stay inside their root; gold labels are unreadable | [`src/flagpoint/paths.py:17-40`](../src/flagpoint/paths.py#L17-L40) |
| Project files must match their checksums | [`src/flagpoint/store.py:50-55`](../src/flagpoint/store.py#L50-L55) |

### Untrusted text and model output

| Limit | Where |
|---|---|
| Instruction-like phrases | [`src/flagpoint/untrusted.py:14-21`](../src/flagpoint/untrusted.py#L14-L21) |
| Tool output is wrapped and flagged lines are marked | [`src/flagpoint/untrusted.py:52-66`](../src/flagpoint/untrusted.py#L52-L66) |
| A flagged line cannot be cited | [`src/flagpoint/validator.py:75-76`](../src/flagpoint/validator.py#L75-L76) |
| The hint is clipped and kept in its own block | [`src/flagpoint/prompt.py:61-62`](../src/flagpoint/prompt.py#L61-L62) |
| Reply schema: ID form, list and string lengths | [`src/flagpoint/schemas/plan.py:13`](../src/flagpoint/schemas/plan.py#L13)<br>[`src/flagpoint/schemas/plan.py:18`](../src/flagpoint/schemas/plan.py#L18)<br>[`src/flagpoint/schemas/plan.py:31-40`](../src/flagpoint/schemas/plan.py#L31-L40) |
| The model cannot claim `budget_exceeded` | [`src/flagpoint/schemas/plan.py:60-65`](../src/flagpoint/schemas/plan.py#L60-L65) |
| Echoed values 80 characters, parse errors 1500 | [`src/flagpoint/untrusted.py:28`](../src/flagpoint/untrusted.py#L28)<br>[`src/flagpoint/actions.py:13`](../src/flagpoint/actions.py#L13) |
| Repair message lists at most 40 IDs | [`src/flagpoint/nodes_model.py:16`](../src/flagpoint/nodes_model.py#L16) |
| Traces: 2000 characters a string, 4000 a reply, 60 items | [`src/flagpoint/trace.py:18-20`](../src/flagpoint/trace.py#L18-L20) |
| Secrets scrubbed from traces and replies | [`src/flagpoint/trace.py:39-50`](../src/flagpoint/trace.py#L39-L50)<br>[`src/flagpoint/llm.py:56`](../src/flagpoint/llm.py#L56) |

### Plan checks

| Limit | Where |
|---|---|
| Only returned evidence, cited once | [`src/flagpoint/validator.py:69-77`](../src/flagpoint/validator.py#L69-L77) |
| Only functions that exist | [`src/flagpoint/validator.py:86-90`](../src/flagpoint/validator.py#L86-L90) |
| A gate or inline gate cites its source | [`src/flagpoint/validator.py:93-97`](../src/flagpoint/validator.py#L93-L97) |
| An inline gate names an `if` line inside its function | [`src/flagpoint/validator.py:98-106`](../src/flagpoint/validator.py#L98-L106) |
| One group per function | [`src/flagpoint/validator.py:107-108`](../src/flagpoint/validator.py#L107-L108) |
| A conclusive plan has a gate | [`src/flagpoint/validator.py:109-110`](../src/flagpoint/validator.py#L109-L110) |
| An inconclusive plan: empty, confidence at most 0.5 | [`src/flagpoint/validator.py:16`](../src/flagpoint/validator.py#L16)<br>[`src/flagpoint/validator.py:111-117`](../src/flagpoint/validator.py#L111-L117) |
| Gates only on command handlers | [`src/flagpoint/reachability.py:40-41`](../src/flagpoint/reachability.py#L40-L41) |
| `covered` has no caller outside the feature; `shared` has one | [`src/flagpoint/reachability.py:42-45`](../src/flagpoint/reachability.py#L42-L45) |
| No `covered` function reachable with the gates on | [`src/flagpoint/reachability.py:46-51`](../src/flagpoint/reachability.py#L46-L51) |
| Entry points: `main`, `run`, command handlers | [`src/flagpoint/callgraph.py:34-39`](../src/flagpoint/callgraph.py#L34-L39) |

### Evaluation

| Limit | Where |
|---|---|
| Held-out suite: live, `--final`, once unless `--again` | [`evaluation/harness.py:63-77`](../evaluation/harness.py#L63-L77) |
| A held-out run counts even if it stops half way | [`evaluation/harness.py:151`](../evaluation/harness.py#L151) |
| Version must be `v1` or `v1.<n>` | [`evaluation/harness.py:50-56`](../evaluation/harness.py#L50-L56) |
| 1-10 repetitions | [`evaluation/harness.py:169`](../evaluation/harness.py#L169) |
| Failure scenarios run offline only | [`src/flagpoint/cli.py:91-92`](../src/flagpoint/cli.py#L91-L92) |

## Not built, and other differences from `plan.md`

- No human review, apply or sandbox, and so none of the statuses that follow them.
  A run that passes ends at `awaiting_review`. `ApprovalRecord` in `schemas/run.py` is defined
  and unused, and the SQLite checkpoint package in `requirements.txt` is not used.
- No `sandbox_eval.py`, `compare.py` or `gate.py`. Nothing reads `baseline.json` yet.
- The nodes are split into `nodes_tools.py` and `nodes_model.py`, the schemas are a package,
  and traces of evaluation runs are in `logs/eval/`, not `evaluation/traces/`.
- A failed validation skips reachability; both share the one repair.
- The run state always records the agent version as `v1`. A version such as `v1.1` is recorded
  by the harness in its result file.
