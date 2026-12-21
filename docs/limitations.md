# Limitations

## Review and apply are not built

A run that passes its checks ends as `awaiting_review`: the plan is printed with its SHA-256,
saved in the trace, and that is the end. There is no approve or reject command, nothing inserts
flag checks into the code, and nothing runs a project with a flag on or off. The `SUCCESS` line
means the citations and the call graph are consistent with the plan. It does not mean the plan
is complete, reviewed or tested.

## What the checks do not cover

- **A plan's prose.** The summary and the reasons are the model's own words. Only function
  names, lines, evidence IDs and call-graph claims are checked. A summary may, for example,
  suggest a new flag mechanism when the project already has one.
- **What a plan leaves out.** A plan that omits a needed inline gate or a covered function can
  pass validation and the call-graph check.
- **Anything that needs execution.** The call graph is static and simple. It does not follow
  values, so "leak" means reachable on the graph, not proven to run. Dynamic dispatch other
  than command tables is not followed. Entry points are `main`, `run` and handlers registered
  in a command table.
- **Reworded requests and instructions.** Refusals are pattern matches, and injected
  instructions are flagged by a short list of phrases. The tools being read-only does not
  depend on either.

## How far the results reach

- **Synthetic projects only**, small and written for this repository, in Python. All dev cases
  were seen during development.
- **Weaker on the held-out project** than on dev.
- **Plans are incomplete.** Of the expected `shared` entries, the plans listed 0/9 in each
  v1.1 dev run and 0/9 on the held-out project. `covered` entries are often missing, and on
  dev so are `attention` entries.

More on the evidence itself: [results.md](results.md#reading-these-numbers).

## What comes next

The goal is real repositories: take a project that already has feature flags, strip them out,
ask Flagpoint where they go, and compare. Before that it needs the parts not built here: a
review step, applying an approved plan to a copy of the project, running its tests with the
flag on and off in a sandbox.
