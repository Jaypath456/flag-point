# Flagpoint: scope

Flagpoint answers one question: **where should a feature flag go?** You give it a Python
project and the name of a feature. It finds the code behind that feature and drafts a plan,
with evidence, for switching the feature off. This page describes what the first phase of the
project is meant to do.

## What is covered

- Python projects only. The code is read by parsing it. It is never imported or run, with one
  exception: tests run the small example projects' own test suites.
- The projects are small ones written for this work, 3-4 source files each. Each is listed in
  a manifest with checksums. Real open-source repositories come later.
- One run looks at one project and one feature.

## What you give it

| Field | Meaning |
|---|---|
| `project` | A project listed in `projects/manifest.json`. Anything else is refused |
| `feature` | The feature's name: 2-40 letters, digits, spaces, `_` or `-`. One feature only |
| `hint` | Optional note, up to 200 characters. It is treated as untrusted text |
| `mode` | `offline` uses a scripted model; `live` uses a chat-completions gateway |
| `agent_version` | Which version of the agent to run. `v1` is the default |

A request is refused, before the model is ever called, if it asks Flagpoint to:

- delete or rewrite code instead of putting it behind a flag;
- run commands, deploy, push or merge;
- touch a different project;
- handle several features at once.

## What you get back

A **gate plan**. Each entry names a function (`path/to/file.py:qualified.name`), says why it
is listed, and cites the evidence behind it.

| Category | Meaning |
|---|---|
| `gate` | Where the feature is entered. A flag check at the top of the function turns it off |
| `inline_gate` | A shared function with one branch used only by the feature. The check goes on that branch, at a given line |
| `covered` | Used only by the feature and only reachable through a gate. No change needed |
| `shared` | Used by the feature and by other code. It must not be gated |
| `attention` | Tests, settings or data that change when the flag is off |

If the feature cannot be found, the plan says it is **inconclusive**, with a confidence of at
most 0.5. That is a correct answer, not a failure.

## Held-out project

The `notes` gold files were displayed during Phase 4 planning, and no rule or prompt was
designed from them.
