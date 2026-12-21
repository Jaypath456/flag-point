"use strict";

/* The limits listed in docs/architecture.md and the code each one points at. */
function reference(ref) {
  const where = `${ref.file}:${ref.start}${ref.end > ref.start ? `-${ref.end}` : ""}`;
  return h("details", {},
    h("summary", { class: "mono" }, where),
    ref.code.length
      ? h("div", { class: "code" }, ref.code.map((line) => h("div", { class: "line" },
        h("span", { class: "ln" }, line.n), h("span", { class: "src" }, line.text), h("span"))))
      : h("div", { class: "error-text" }, "These lines could not be read."));
}

async function loadGuardrails() {
  const root = $("#guardrails");
  try {
    const groups = await getJSON("/api/guardrails");
    root.replaceChildren(...groups.map((group) => h("div", { class: "card" },
      h("h2", {}, group.title),
      h("div", { class: "table-wrap" }, h("table", {},
        h("thead", {}, h("tr", {}, h("th", {}, "Limit"), h("th", {}, "Where"))),
        h("tbody", {}, group.limits.map((limit) => h("tr", {},
          h("td", {}, limit.limit), h("td", {}, limit.refs.map(reference))))))))));
    if (!groups.length) root.replaceChildren(h("div", { class: "card empty" }, "docs/architecture.md lists no limit."));
  } catch (error) {
    root.replaceChildren(h("div", { class: "card empty" }, error.message));
  }
}
