"use strict";

/* One block per tool call: arguments, outcome, evidence IDs and the lines behind them. */
function codeLines(lines) {
  return h("div", { class: "code" }, lines.map((line) =>
    h("div", { class: line.flagged ? "line flagged" : "line", "data-n": line.n },
      h("span", { class: "ln" }, line.n),
      h("span", { class: "src" }, line.text),
      line.flagged ? h("span", { class: "tags" }, chip("flagged", "bad")) : h("span"))));
}

function evidenceItem(item) {
  const range = item.lines.length
    ? `${item.path}:${item.lines[0].n}-${item.lines[item.lines.length - 1].n}` : "no lines found";
  return h("details", { open: item.flagged, "data-evidence": item.id, "data-path": item.path },
    h("summary", {},
      h("span", { class: item.flagged ? "eid flagged" : "eid" }, item.id), " ",
      h("span", { class: "hint mono" }, range), " ",
      item.flagged ? chip("flagged: reads like an instruction", "bad") : null),
    item.lines.length ? codeLines(item.lines) : null);
}

const CALL_TONE = { ok: "ok", reused: "", allowed: "ok", error: "warn", unavailable: "warn",
  transient_failure: "warn", not_run: "warn", invalid_arguments: "warn" };

function callBlock(call) {
  const note = call.outcome === "reused"
    ? `Repeated call: not run again${call.same_as ? `, same result as call ${call.same_as}` : ""}.`
    : !call.ran ? "Not run." : null;
  return h("div", { class: "call" },
    h("div", { class: "call-head" },
      h("span", { class: "hint mono" }, `#${call.number}`),
      h("b", { class: "mono" }, call.tool || "unknown"),
      h("span", { class: "args mono" }, JSON.stringify(call.args || {})),
      chip(call.outcome.replaceAll("_", " "), call.outcome in CALL_TONE ? CALL_TONE[call.outcome] : "bad"),
      call.ran ? h("span", { class: "hint" }, `${call.evidence.length} evidence`) : null),
    note ? h("div", { class: "hint" }, note) : null,
    call.error ? h("div", { class: "error-text" }, call.error) : null,
    call.flagged.length ? h("div", { class: "error-text" }, `Flagged lines: ${call.flagged.join(", ")}`) : null,
    call.evidence.map(evidenceItem));
}

function renderEvidence() {
  const root = $("#evidence");
  if (!S.run) root.replaceChildren(h("div", { class: "empty" }, "Pick a run first."));
  else if (!S.calls.length) root.replaceChildren(h("div", { class: "empty" }, "This run made no tool call."));
  else root.replaceChildren(...S.calls.map(callBlock));
}

/* Open the Evidence view at one ID. A line ID that no call returned by itself is found
   inside the source that holds the line. */
function openEvidence(id) {
  showTab("evidence");
  location.hash = "evidence";
  const items = [...document.querySelectorAll("#evidence details[data-evidence]")];
  // Several calls can return one ID; the entry point list shows only its `def` line.
  const length = (item) => item.querySelectorAll(".line").length;
  let target = items.filter((item) => item.dataset.evidence === id)
    .sort((a, b) => length(b) - length(a))[0];
  let line = null;
  const parts = id.match(/^[^:]+:L:(.+):(\d+)$/);
  if (!target && parts) {
    target = items.find((item) => item.dataset.path === parts[1] && item.querySelector(`[data-n="${parts[2]}"]`));
    line = target && target.querySelector(`[data-n="${parts[2]}"]`);
  }
  if (!target) return;
  target.open = true;
  document.querySelectorAll("#evidence .target").forEach((n) => n.classList.remove("target"));
  (line || target).classList.add("target");
  (line || target).scrollIntoView({ block: "center" });
}
