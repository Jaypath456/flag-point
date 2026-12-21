"use strict";

/* The workflow of docs/plan.md section 4 as an SVG. */
const NODES = {
  scope: [90, 250, "Scope"], seed: [260, 250, "Seed"], model: [440, 250, "Model"],
  guard: [560, 100, "Guard"], execute: [780, 100, "Execute"], validate: [650, 250, "Validate"],
  reachability: [840, 250, "Reachability"], repair: [650, 400, "Repair"], finish: [1040, 250, "Finish"],
};

/* [from, to, path, hidden until taken] */
const EDGES = [
  ["scope", "seed", "M160,250 H186"],
  ["seed", "model", "M330,250 H366"],
  ["model", "guard", "M440,222 C440,140 450,100 486,100"],
  ["guard", "execute", "M630,100 H706"],
  ["execute", "model", "M780,128 C780,190 560,180 500,221"],
  ["model", "validate", "M510,250 H576"],
  ["validate", "reachability", "M720,250 H766"],
  ["reachability", "finish", "M910,250 H966"],
  ["validate", "repair", "M650,278 V368"],
  ["reachability", "repair", "M840,278 C840,350 790,398 724,400"],
  ["repair", "model", "M580,400 C500,400 440,355 440,282"],
  ["scope", "finish", "M90,278 V470 H1040 V282"],
  ["guard", "model", "M548,128 C548,165 520,200 476,221", true],
  ["guard", "finish", "M590,72 C700,20 1040,20 1040,218", true],
  ["execute", "finish", "M850,100 C970,100 1040,150 1040,218", true],
  ["seed", "finish", "M260,222 V36 H1040 V218", true],
  ["model", "repair", "M470,278 C490,340 530,375 576,390", true],
  ["model", "finish", "M486,278 C560,350 900,350 1005,282", true],
  ["validate", "finish", "M690,222 C760,170 940,170 1005,218", true],
];

const graph = { nodes: {}, edges: {}, loop: null };

function buildGraph() {
  const root = $("#graph");
  const defs = s("defs");
  for (const tone of ["dim", "ok", "warn", "bad"]) {
    const marker = s("marker", { id: `arrow-${tone}`, viewBox: "0 0 10 10", refX: 8, refY: 5,
      markerWidth: 6, markerHeight: 6, orient: "auto" });
    marker.append(s("path", { d: "M0,0 L10,5 L0,10 z", class: `g-arrow ${tone}` }));
    defs.append(marker);
  }
  root.replaceChildren(defs);
  for (const [from, to, d, hidden] of EDGES) {
    const path = s("path", { d, "data-edge": `${from}>${to}` });
    root.append(path);
    graph.edges[`${from}>${to}`] = { path, hidden };
  }
  for (const [name, [x, y, label]] of Object.entries(NODES)) {
    const group = s("g", { class: "g-node", "data-node": name });
    const box = { x: x - 70, y: y - 28, width: 140, height: 56, rx: 10 };
    const sub = s("text", { x, y: y + 13, class: "sub" });
    const title = s("text", { x, y }, label);
    group.append(s("rect", { ...box, class: "halo" }), s("rect", { ...box, class: "box" }), title, sub);
    root.append(group);
    graph.nodes[name] = { group, title, sub, y };
  }
  graph.loop = s("text", { x: 668, y: 152, class: "g-count" });
  root.append(graph.loop);
}

function renderMeter(id, used, max) {
  const meter = $(id);
  $(".mono", meter).textContent = `${used}/${max}`;
  meter.classList.toggle("full", used >= max);
  $(".cells", meter).replaceChildren(...Array.from({ length: max }, (_, i) =>
    h("span", { class: i < used ? "cell on" : "cell" })));
}

/* view: the graph from the server, or null. live: whether the current node pulses. */
function renderGraph(view, live) {
  const nodes = (view && view.nodes) || {};
  const lit = {};
  for (const [from, to, tone] of (view && view.edges) || []) lit[`${from}>${to}`] = tone;
  for (const [key, edge] of Object.entries(graph.edges)) {
    const tone = lit[key];
    edge.path.setAttribute("class", `g-edge${edge.hidden && !tone ? " dyn" : ""}${tone ? ` lit ${tone}` : ""}`);
    edge.path.setAttribute("marker-end", edge.hidden && !tone ? "" : `url(#arrow-${tone || "dim"})`);
  }
  const current = live ? (view ? view.current : "scope") : null;
  for (const [name, node] of Object.entries(graph.nodes)) {
    node.group.setAttribute("class", `g-node ${nodes[name] || ""}${name === current ? " active" : ""}`);
    const count = name === "repair" && view && view.repairs ? `×${view.repairs}` : "";
    node.sub.textContent = count;
    node.title.setAttribute("y", count ? node.y - 9 : node.y);
  }
  graph.loop.textContent = `tool loop ×${view ? view.tool_loops : 0}`;
  renderMeter("#meter-model", view ? view.model_turns : 0, view ? view.max_model_turns : 8);
  renderMeter("#meter-tool", view ? view.tool_calls : 0, view ? view.max_tool_calls : 6);
  const status = [];
  if (view && view.status) status.push(view.status, view.level && `level ${view.level}`, view.reason);
  else if (live) status.push("running");
  else if (view) status.push("the trace ends before the run finished");
  const line = $("#graph-status");
  line.textContent = line.title = status.filter(Boolean).join(" · ");
}
