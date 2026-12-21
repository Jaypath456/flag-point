"use strict";

/* The plan of the run shown, over the project's source. */
const CATEGORY_NAMES = { gate: "gate", inline_gate: "inline gate", covered: "covered",
  shared: "shared", attention: "attention" };
const LEGEND = {
  gate: "flag check at the top of the function",
  inline_gate: "flag check on this if line",
  covered: "reached only through a gate",
  shared: "used elsewhere too, must not be gated",
  attention: "test whose outcome changes with the flag off",
};

const categoryChip = (category) => h("span", { class: `chip cat ${category}` }, CATEGORY_NAMES[category]);

function lineId(path, number) {
  return `line-${path.replace(/[^\w]/g, "-")}-${number}`;
}

function jumpTo(path, number) {
  const line = document.getElementById(lineId(path, number));
  if (!line) return;
  line.closest("details").open = true;
  document.querySelectorAll(".line.target").forEach((n) => n.classList.remove("target"));
  line.classList.add("target");
  line.scrollIntoView({ block: "center" });
}

function planHead(data) {
  const plan = data.plan;
  const warning = !plan ? "This run has no plan."
    : data.status === "budget_exceeded" ? "Partial report built by code when the budget ran out. It claims nothing about any function."
    : !data.accepted ? "This is the last plan the model submitted. It was not accepted." : null;
  return h("div", { class: "card" },
    h("div", { class: "card-head" },
      h("h2", {}, `${data.project || "?"} / ${data.feature || "?"}`),
      h("div", {}, chip(data.status, statusTone(data.status)), " ",
        data.level ? chip(`level ${data.level}`, data.level === "FULL" ? "ok" : "warn") : null)),
    warning ? h("p", { class: "error-text" }, warning) : null,
    h("dl", { class: "kv" },
      h("dt", {}, "Plan SHA-256"),
      h("dd", { class: "mono" }, data.plan_sha256 || "none: no plan was accepted or built"),
      data.reason ? [h("dt", {}, "Reason"), h("dd", {}, data.reason)] : null,
      plan ? [h("dt", {}, "Plan"), h("dd", {}, `${plan.status}, confidence ${plan.confidence}`),
        h("dt", {}, "Summary"), h("dd", {}, plan.summary)] : null),
    plan ? h("div", { class: "plan-legend" }, Object.entries(LEGEND).map(([category, text]) =>
      [categoryChip(category), h("span", { class: "hint" }, text)])) : null,
    data.accepted ? h("p", { class: "hint" }, "Checked by code, not reviewed by a person.") : null);
}

function entryTable(entries) {
  if (!entries.length) return h("div", { class: "card empty" }, "The plan lists no function.");
  return h("div", { class: "card table-wrap" }, h("table", {},
    h("thead", {}, h("tr", {}, ["Group", "Function", "Reason", "Evidence"].map((t) => h("th", {}, t)))),
    h("tbody", {}, entries.map((entry) => {
      const line = entry.category === "inline_gate" ? entry.line : entry.start;
      const label = entry.category === "inline_gate" ? `${entry.function} line ${entry.line}` : entry.function;
      return h("tr", {},
        h("td", {}, categoryChip(entry.category)),
        h("td", {}, entry.path
          ? h("button", { class: "link", type: "button", onclick: () => jumpTo(entry.path, line) }, label)
          : [h("span", { class: "mono" }, label), h("div", { class: "error-text" }, "not found in the project")]),
        h("td", {}, entry.reason),
        h("td", { class: "eid" }, entry.evidence.map((id) => h("div", {}, id))));
    }))));
}

function fileBlock(file) {
  return h("details", { class: "card file", open: file.marked > 0 },
    h("summary", {}, `${file.path}  (${file.marked ? `${file.marked} highlighted lines` : "nothing highlighted"})`),
    h("div", { class: "code" }, file.lines.map((line) =>
      h("div", { id: lineId(file.path, line.n), class: line.mark ? `line mark mark-${line.mark}` : "line" },
        h("span", { class: "ln" }, line.n),
        h("span", { class: "src" }, line.text),
        h("span", { class: "tags" }, line.head.map(categoryChip))))));
}

async function loadPlan() {
  const root = $("#plan");
  const run = S.run;
  if (!run) {
    root.replaceChildren(h("div", { class: "card empty" }, "Pick a run first."));
    return;
  }
  if (S.planFor === run) return;
  root.replaceChildren(h("div", { class: "card empty" }, "Loading."));
  try {
    const data = await getJSON(`/api/plan?run=${run}`);
    if (run !== S.run) return;
    S.planFor = data.status === "unfinished" ? null : run;
    root.replaceChildren(h("div", { class: "ev-grid" },
      planHead(data), data.plan ? entryTable(data.entries) : null, data.files.map(fileBlock)));
  } catch (error) {
    root.replaceChildren(h("div", { class: "card empty" }, error.message));
  }
}
