# UI

A local page over the same command line and traces. It starts a run, draws the workflow while
the trace grows, replays a saved trace, and shows a run's tool calls and plan, the evaluation
results and the limits. After setup, from the `flagpoint/` folder:

```sh
uv run python -m ui.server
```

Then open http://127.0.0.1:8770. `--port` picks another port; Ctrl+C stops it. When a run
finishes, a Result card below the workflow says how it ended, with the plan's summary or why no
plan was accepted; the Plan view shows each function and its code.

- It listens on 127.0.0.1 only, uses the standard library, and loads nothing from elsewhere.
- A run from the page is `uv run flagpoint run ...` in a subprocess, one at a time, stopped
  after 300 seconds. For a live run the command line reads `.env` itself; the server never
  opens it.
- Offline mode replays scripted answers and does not measure accuracy.
- Replay walks through a trace in `logs/`; nothing is run again. A new clone has no trace, so
  start an offline run first.
- A trace holds evidence IDs, not tool output, so the Evidence view reads those lines from the
  project files again.
- The page does not review, approve or apply a plan.
