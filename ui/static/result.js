"use strict";

/* The card below the workflow: how a run ended. The plan's entries are in the Plan view. */
function resultParts(result) {
  const review = result.hash ? h("p", { class: "hint" }, "Not reviewed by a person · plan hash ",
    h("span", { class: "mono" }, result.hash)) : null;
  return [
    h("h2", {}, "Result"),
    h("div", { class: "result-meta" },
      chip(result.status, statusTone(result.status)),
      result.level ? chip(`level ${result.level}`, result.level === "FULL" ? "ok" : "warn") : null,
      result.confidence === null ? null : h("span", {}, `confidence ${result.confidence}`)),
    result.headline ? h("p", { class: "headline" }, result.headline) : null,
    result.rule ? h("p", {}, "Rule: ", h("b", { class: "mono" }, result.rule)) : null,
    result.reason ? h("p", {}, result.reason) : null,
    result.problems.length ? h("ul", {}, result.problems.map((p) => h("li", {}, p))) : null,
    result.summary ? h("div", { class: "summary" },
      h("div", { class: "hint" }, "Summary written by the model; not checked by code"),
      h("p", {}, result.summary)) : null,
    review,
    result.repair ? h("p", { class: "repair-line" }, result.repair) : null,
    result.kind === "accepted" ? h("p", {}, h("button", { type: "button", class: "link",
      onclick: () => { location.hash = "plan"; } }, "Open the plan table and code view")) : null,
  ].filter(Boolean);
}

/* live: whether a run or a replay is still going. */
function renderResult(live) {
  const card = $("#result");
  const result = S.result;
  card.hidden = !result && !live;
  // Polling calls this again and again; rebuild only when the content changes.
  const key = result ? JSON.stringify(result) : String(Boolean(live));
  if (card.dataset.shown === key) return;
  card.dataset.shown = key;
  if (result) card.replaceChildren(...resultParts(result));
  else card.replaceChildren(...(live ? [h("p", { class: "hint" }, "Run in progress")] : []));
}
