"use strict";

/* One block per tool call: arguments, outcome, evidence IDs and the lines behind them. */
function codeLines(lines) {
  return h("div", { class: "code" }, lines.map((line) =>
    h("div", { class: line.flagged ? "line flagged" : "line" },
      h("span", { class: "ln" }, line.n),
      h("span", { class: "src" }, line.text),
      line.flagged ? h("span", { class: "tags" }, chip("flagged", "bad")) : h("span"))));
}

function evidenceItem(item) {
  const range = item.lines.length
    ? `${item.path}:${item.lines[0].n}-${item.lines[item.lines.length - 1].n}` : "no lines found";
  return h("details", { open: item.flagged },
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
