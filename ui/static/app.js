"use strict";

/* The run shown, the run list, switching views and start-up. Loaded last. */
const TABS = ["run", "evidence", "plan", "evaluation", "guardrails"];

function renderSteps() {
  const list = $("#steps");
  const open = new Set([...list.querySelectorAll("details[open]")].map((d) => d.dataset.index));
  list.replaceChildren(...S.steps.map((step) => h("li", { class: `step ${step.tone}` },
    h("details", { "data-index": step.index, open: open.has(String(step.index)) },
      h("summary", {},
        h("span", { class: "hint mono" }, step.index + 1),
        h("b", {}, step.node),
        h("span", {}, step.outcome.replaceAll("_", " ")),
        h("span", {}, step.summary)),
      h("pre", {}, JSON.stringify(step.record, null, 2))))));
  if (!S.steps.length) list.replaceChildren(h("li", { class: "empty" }, "No steps yet."));
}

function renderRun(live) {
  renderGraph(S.graph, live);
  renderResult(live);
  renderSteps();
  showOfflineBanner();
}

/* Forget the run shown and stop whatever was following it. */
function resetRun(id) {
  S.session += 1;
  Object.assign(S, { run: id, steps: [], calls: [], result: null, graph: null, pending: null, planFor: null });
  $("#replay-btn").textContent = "Replay";
  $("#replay-btn").disabled = !id;
  return S.session;
}

function refreshViews() {
  renderEvidence();
  if (S.tab === "plan") loadPlan();
}

async function fetchEvents() {
  const run = S.run, session = S.session;
  const data = await getJSON(`/api/events?run=${run}&offset=${S.steps.length}`);
  if (session !== S.session) return false;
  S.steps.push(...data.steps);
  S.graph = data.graph;
  const changed = data.steps.length > 0;
  S.calls = data.calls;
  S.result = data.result;
  return changed;
}

async function showRun(id) {
  resetRun(id || null);
  try {
    if (id) await fetchEvents();
  } catch (error) {
    setVerdict(error.message, "bad");
  }
  renderRun(false);
  refreshViews();
}

async function loadRuns() {
  const runs = await getJSON("/api/runs");
  const groups = new Map();
  for (const run of runs) {
    if (!groups.has(run.group)) groups.set(run.group, []);
    groups.get(run.group).push(run);
  }
  const ordered = [...groups].sort(([a], [b]) => (b === "local") - (a === "local"));
  const option = (run) => h("option", { value: run.id }, [run.project, run.feature, run.mode,
    run.status, run.started && `${run.started.slice(0, 19).replace("T", " ")} UTC`, run.id.slice(0, 6)]
    .filter(Boolean).join(" · "));
  $("#run-select").replaceChildren(h("option", { value: "" }, runs.length ? "choose a run" : "no saved run yet"),
    ...ordered.map(([name, list]) => h("optgroup", { label: name === "local" ? "Runs in logs/" : `Evaluation: ${name}` },
      list.map(option))));
  $("#run-select").value = S.run || "";
  return runs;
}

function showTab(name) {
  S.tab = TABS.includes(name) ? name : "run";
  for (const tab of TABS) $(`#tab-${tab}`).hidden = tab !== S.tab;
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === S.tab));
  showOfflineBanner();
  if (S.tab === "plan") loadPlan();
  if (S.tab === "evaluation") loadEvaluation();
  if (S.tab === "guardrails") loadGuardrails();
}

async function boot() {
  buildGraph();
  resetRun(null);
  renderRun(false);
  renderEvidence();
  document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => {
    location.hash = t.dataset.tab;
  }));
  document.querySelectorAll("#mode-seg button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  $("#presets").replaceChildren(...PRESETS.map(([label, values]) =>
    h("button", { type: "button", class: "preset", onclick: () => applyPreset(values) }, label)));
  $("#run-form").addEventListener("submit", startRun);
  $("#run-select").addEventListener("change", (event) => showRun(event.target.value));
  $("#replay-btn").addEventListener("click", replay);
  window.addEventListener("hashchange", () => showTab(location.hash.slice(1).split("/")[0]));

  const options = await getJSON("/api/options");
  $("#project").replaceChildren(...options.projects.map((p) =>
    h("option", { value: p.id }, `${p.id}: ${p.description}${p.held_out ? " (held out)" : ""}`)));
  $("#scenario").replaceChildren(...options.scenarios.map((name) =>
    h("option", { value: name }, name.replaceAll("_", " "))));
  applyPreset(PRESETS[0][1]);

  /* The address may name a view and a run, as in #plan/<run id>. */
  const [tab, wanted] = location.hash.slice(1).split("/");
  showTab(tab);
  const runs = await loadRuns();
  const job = await getJSON("/api/job");
  if (job && job.running) {
    S.pending = job.request.mode;
    return followJob(S.session);
  }
  const first = wanted || (runs.find((r) => r.group === "local") || runs[0] || {}).id;
  if (first) {
    await showRun(first);
    $("#run-select").value = first;
  }
}

boot().catch((error) => setVerdict(error.message, "bad"));
