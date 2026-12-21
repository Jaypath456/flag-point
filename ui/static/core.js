"use strict";

/* Helpers and the state shared by the views. All text goes in as text nodes, never as HTML:
   traces hold model replies and project source. */
const $ = (selector, root = document) => root.querySelector(selector);
const SVG_NS = "http://www.w3.org/2000/svg";

const S = {
  run: null,        // id of the run shown
  steps: [],
  calls: [],
  result: null,     // the finished run in plain words, null until the finish record
  graph: null,
  pending: null,    // mode of a started run whose trace has no record yet
  mode: "offline",  // mode picked in the form
  session: 0,       // a change stops any running poll or replay
  planFor: null,    // run id the plan view was built for
  tab: "run",
};

function h(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function s(tag, attrs, text) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

async function getJSON(url, options) {
  const response = await fetch(url, { cache: "no-store", ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || response.statusText);
  return body;
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const STATUS_TONE = { awaiting_review: "ok", budget_exceeded: "warn", unfinished: "warn" };
const statusTone = (status) => STATUS_TONE[status] || "bad";
const chip = (text, tone) => h("span", { class: `chip ${tone || ""}` }, text);

function showOfflineBanner() {
  const banner = $("#offline-banner");
  const mode = (S.graph && S.graph.mode) || S.pending;
  banner.hidden = !["run", "evidence", "plan"].includes(S.tab);
  // Its space is kept when it does not apply, so that nothing below it moves.
  banner.classList.toggle("blank", mode !== "offline");
}
