"use strict";

/* The card above the workflow: what a finished run found, as the plan states it. */
const NOT_ACCEPTED = "Not accepted. This is the last plan the model submitted.";

function resultEntry(category, entry) {
  return h("div", { class: `entry mark-${category}` },
    h("div", {}, h("b", { class: "mono" }, entry.function),
      category === "inline_gate" ? h("span", { class: "hint" }, `  line ${entry.line}`) : null),
    category === "inline_gate"
      ? h("div", { class: "code" }, entry.source ?? "This line is not in the project file.") : null,
    h("div", {}, entry.reason),
    h("div", { class: "ids" }, entry.evidence.map((id) =>
      h("button", { type: "button", class: "chip", onclick: () => openEvidence(id) }, id))));
}

function resultGroup(group) {
  return h("div", { class: "group" },
    h("div", { class: "group-head" },
      h("span", { class: `chip cat ${group.category}` }, group.title),
      h("span", { class: "hint" }, group.explanation)),
    group.entries.length
      ? group.entries.map((entry) => resultEntry(group.category, entry))
      : h("p", { class: "hint" }, "None listed"));
}

function resultBody(result) {
  const confidence = result.confidence === null ? null : `confidence ${result.confidence}`;
  const meta = h("div", { class: "result-meta" },
    chip(result.status, statusTone(result.status)),
    result.level ? chip(`level ${result.level}`, result.level === "FULL" ? "ok" : "warn") : null,
    confidence && ["accepted", "inconclusive"].includes(result.kind) ? h("span", {}, confidence) : null);
  const review = result.status === "awaiting_review"
    ? h("p", { class: "hint" }, "Not reviewed by a person",
      result.hash ? [" · plan hash ", h("span", { class: "mono" }, result.hash)] : null) : null;

  if (result.kind === "refused") {
    return [meta, h("p", {}, "Rule: ", h("b", { class: "mono" }, result.rule)), h("p", {}, result.reason)];
  }
  if (result.status === "awaiting_review") return [meta, h("p", {}, result.summary), review];
  if (result.kind === "validation_failed") {
    return [meta, h("p", {}, result.reason),
      result.problems.length ? [h("div", {}, "Problems:"), h("ul", {}, result.problems.map((p) => h("li", {}, p)))] : null,
      result.groups.length
        ? [h("p", { class: "not-accepted" }, `${NOT_ACCEPTED} Its ${confidence}.`), h("p", {}, result.summary)]
        : h("p", {}, "No reply could be read as a plan.")];
  }
  if (result.kind === "budget_exceeded") return [meta, h("p", {}, result.summary)];
  return [meta, h("p", {}, result.reason)];
}

function renderResult() {
  const card = $("#result");
  const result = S.result;
  card.hidden = !result;
  if (!result) {
    card.replaceChildren();
    delete card.dataset.shown;
    return;
  }
  // Polling calls this again and again; rebuild only when the result changes.
  const key = JSON.stringify(result);
  if (card.dataset.shown === key) return;
  card.dataset.shown = key;
  const entries = result.groups.some((group) => group.entries.length);
  const parts = [
    h("h2", {}, result.heading),
    resultBody(result),
    result.repair ? h("p", { class: "repair-line" }, result.repair) : null,
    result.groups.map(resultGroup),
    entries ? h("p", {}, h("button", { type: "button", class: "link",
      onclick: () => { location.hash = "plan"; } }, "Open the code view")) : null,
  ];
  card.replaceChildren();
  for (const part of parts.flat(Infinity)) if (part) card.append(part);
}
