"use strict";

/* Result files of evaluation/results. Every number is shown as the file stores it. */
const percent = (x) => (x * 100).toFixed(1);

function rateText(rate) {
  if (!rate || !rate.n) return "none";
  return `${rate.k}/${rate.n} (${percent(rate.wilson95[0])}–${percent(rate.wilson95[1])}%)`;
}

function intervalBar(rate, limit) {
  if (!rate || !rate.n) return null;
  const at = (className, left, width) => {
    const node = h("span", { class: className });
    node.style.left = `${left * 100}%`;
    if (width !== undefined) node.style.width = `${width * 100}%`;
    return node;
  };
  const [low, high] = rate.wilson95;
  return h("div", { class: "ci" }, h("span", { class: "axis" }), at("range", low, high - low),
    at("pt", rate.rate), limit ? at("limit", limit) : null);
}

function targetText(row) {
  if (row.kind === "at_most") return `at most ${row.limit * 100}%`;
  if (row.kind === "at_least") return `at least ${row.limit * 100}%`;
  return row.kind === "zero" ? "0" : "every run";
}

const verdictChip = (text) => chip(text, text === "within" ? "ok" : text === "over" ? "bad" : "warn");

function table(headings, rows) {
  return h("div", { class: "table-wrap" }, h("table", {},
    h("thead", {}, h("tr", {}, headings.map((t) => h("th", {}, t)))),
    h("tbody", {}, rows.map((cells) => h("tr", {}, cells.map((c) => h("td", {}, c)))))));
}

const unique = (lists) => [...new Set(lists.flat())];
const countsText = (codes) => Object.entries(codes || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none";

function rowTable(files, names, heldout) {
  const keys = unique(files.map((f) => f.summary.targets.map((r) => r.key)));
  return table(["Row", "Target", ...names], keys.map((key) => {
    const found = files.map((f) => f.summary.targets.find((r) => r.key === key));
    const first = found.find(Boolean);
    return [first.label, heldout ? "no target" : targetText(first), ...found.map((row) => row && [
      h("div", {}, rateText(row.submitted), " ", heldout ? null : verdictChip(row.verdict)),
      intervalBar(row.submitted, ["at_most", "at_least"].includes(row.kind) && !heldout ? row.limit : null),
      h("div", { class: "sub-value" }, `passed validation: ${rateText(row.validated)}`)])];
  }));
}

function categoryTable(files, names) {
  const categories = unique(files.map((f) => Object.keys(f.summary.categories)));
  return table(["Group", "Measure", ...names], categories.flatMap((category) =>
    ["precision", "recall"].map((measure) => [category, measure, ...files.map((f) =>
      rateText(f.summary.categories[category]?.submitted[measure]))])));
}

function caseTable(files, names) {
  const ids = unique(files.map((f) => Object.keys(f.summary.cases)));
  return table(["Case", "Kind", "Project / feature", ...names], ids.map((id) => {
    const found = files.map((f) => f.cases[id]).find(Boolean) || {};
    return [id, (found.kind || "").replaceAll("_", " "), `${found.project} / ${found.feature}`, ...files.map((f) => [
      h("div", {}, countsText(f.summary.cases[id])),
      f.summary.features[id] ? h("div", { class: "sub-value" },
        `gates: precision ${rateText(f.summary.features[id].submitted.precision)}, recall ${rateText(f.summary.features[id].submitted.recall)}`) : null])];
  }));
}

function runSection(title, note, files, heldout) {
  if (!files.length) return h("div", { class: "card" }, h("h2", {}, title), h("div", { class: "empty" }, "No result file."));
  const names = files.map((f, i) => files.length > 1 ? `Run ${"AB"[i]}` : "Result");
  const offline = files.some((f) => f.mode === "offline");
  const summaryRows = [
    ["File", (f) => h("span", { class: "mono" }, f.name)],
    ["Agent, mode", (f) => `${f.agent_version}, ${f.mode}`],
    ["Suite", (f) => `${f.suite} ${f.suite_version}, ${f.reps} per case${f.repeat ? ", repeat" : ""}${f.complete ? "" : ", incomplete"}`],
    ["Runs", (f) => f.summary.runs],
    ["Plans expected / submitted / passed", (f) => `${f.summary.plans.expected} / ${f.summary.plans.submitted} / ${f.summary.plans.passed_validation}`],
    ["Failure codes", (f) => countsText(f.summary.codes)],
    ["Must-pass failures", (f) => f.summary.must_pass_failures.join(", ") || "none"],
    ["Mean model turns, tool calls", (f) => `${f.summary.cost.model_turns}, ${f.summary.cost.tool_calls}`],
    ["Mean tokens, prompt / completion", (f) => `${f.summary.cost.prompt_tokens ?? "-"} / ${f.summary.cost.completion_tokens ?? "-"}`],
    ["Mean seconds", (f) => f.summary.cost.elapsed_s],
  ];
  return h("div", { class: "card" },
    h("div", { class: "card-head" }, h("h2", {}, title), h("span", { class: "hint" }, note)),
    offline ? h("div", { class: "offline-banner" }, "Offline mode replays scripted answers and does not measure accuracy.") : null,
    table(["", ...names], summaryRows.map(([label, value]) => [label, ...files.map(value)])),
    h("h3", {}, "Rows, on submitted plans, with Wilson 95% intervals"), rowTable(files, names, heldout),
    h("h3", {}, "Codes by case"), caseTable(files, names),
    h("h3", {}, "Precision and recall by group, submitted plans"), categoryTable(files, names));
}

async function loadEvaluation() {
  const root = $("#evaluation");
  try {
    const data = await getJSON("/api/evaluation");
    const pair = data.dev.length > 1
      ? "The two latest runs of the same agent on the same cases, earlier first. Neither is the result on its own." : "";
    root.replaceChildren(
      runSection("Dev suite", pair, data.dev, false),
      runSection("Held-out project", "Kept apart from the dev suite. It has no target.", data.heldout, true));
  } catch (error) {
    root.replaceChildren(h("div", { class: "card empty" }, error.message));
  }
}
