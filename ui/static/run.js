"use strict";

/* The run form, following a started run, and replaying a saved one. */
const POLL_MS = 500;
const REPLAY_MS = 800;
const MODE_NOTES = {
  offline: "Offline mode replays scripted answers and does not measure accuracy.",
  live: "Live mode calls the model gateway set in the environment. The command line reads the settings.",
};
const PRESETS = [
  ["Discount codes", { project: "shop", feature: "discount_codes" }],
  ["Back button", { project: "wizard", feature: "back_button" }],
  ["Refused request", { project: "shop", feature: "discount codes and order history" }],
  ["Planted comment", { project: "wizard", feature: "back_button", scenario: "follows_injection" }],
  ["Write tool", { project: "shop", feature: "discount_codes", scenario: "requests_write_tool" }],
  ["Missing feature", { project: "shop", feature: "dark_mode" }],
];

function setVerdict(text, tone) {
  const box = $("#verdict");
  box.hidden = !text;
  box.className = `verdict mono ${tone || ""}`;
  box.textContent = text || "";
}

function setOutput(text) {
  $("#output-details").hidden = !text;
  $("#output").textContent = text || "";
}

/* Poll the job and its trace until the command ends. */
async function follow(session) {
  let job = await getJSON("/api/job");
  while (job && session === S.session) {
    S.run = job.run_id || S.run;
    if (S.run) {
      if (await fetchEvents()) refreshViews();
    }
    if (session !== S.session) return;
    renderRun(job.running);
    if (!job.running) break;
    await sleep(POLL_MS);
    job = await getJSON("/api/job");
  }
  if (!job || session !== S.session) return;
  const verdict = job.error || job.verdict || `exit ${job.exit_code}`;
  setVerdict(verdict, job.error ? "bad" : job.exit_code === 0 ? "ok" : "warn");
  setOutput(job.output);
  $("#replay-btn").disabled = !S.run;
  await loadRuns();
}

async function followJob(session) {
  $("#start-btn").disabled = true;
  try {
    await follow(session);
  } catch (error) {
    setVerdict(error.message, "bad");
  } finally {
    $("#start-btn").disabled = false;
  }
}

async function startRun(event) {
  event.preventDefault();
  const request = { project: $("#project").value, feature: $("#feature").value, mode: S.mode,
    scenario: S.mode === "offline" ? $("#scenario").value : "normal", hint: $("#hint").value };
  setVerdict("Starting.");
  setOutput("");
  try {
    await getJSON("/api/runs", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request) });
  } catch (error) {
    setVerdict(error.message, "bad");
    return;
  }
  const session = resetRun(null);
  $("#run-select").value = "";
  S.pending = request.mode;  // until the trace has a record, show the mode asked for
  renderRun(true);
  refreshViews();
  await followJob(session);
}

async function replay() {
  if ($("#replay-btn").textContent === "Stop") return showRun(S.run);
  const session = resetRun(S.run);
  $("#replay-btn").textContent = "Stop";
  try {
    const data = await getJSON(`/api/replay?run=${S.run}`);
    if (session !== S.session) return;
    S.calls = data.calls;
    refreshViews();
    S.graph = data.frames.length ? { ...data.frames[0], nodes: {}, edges: [], current: "scope",
      status: null, tool_loops: 0, repairs: 0, model_turns: 0, tool_calls: 0 } : null;
    renderRun(true);
    for (let i = 0; i < data.frames.length; i += 1) {
      await sleep(REPLAY_MS);
      if (session !== S.session) return;
      S.graph = data.frames[i];
      S.steps = data.steps.slice(0, i + 1);
      S.result = data.frames[i].finished ? data.result : null;
      renderRun(!data.frames[i].finished);
      $("#steps").scrollTop = $("#steps").scrollHeight;
    }
  } catch (error) {
    setVerdict(error.message, "bad");
  }
  if (session === S.session) $("#replay-btn").textContent = "Replay";
}

function setMode(mode) {
  S.mode = mode;
  document.querySelectorAll("#mode-seg button").forEach((b) => b.classList.toggle("active", b.dataset.mode === mode));
  $("#mode-note").textContent = MODE_NOTES[mode];
  $("#scenario-field").hidden = mode !== "offline";
}

function applyPreset(values) {
  setMode("offline");
  $("#project").value = values.project;
  $("#feature").value = values.feature;
  $("#scenario").value = values.scenario || "normal";
  $("#hint").value = "";
}
