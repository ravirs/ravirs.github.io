"use strict";

// Static demo of robopipe. All numbers come from data/, which `robopipe site docs` exports
// from a real run of the pipeline: lake rows, camera frames, clock fits, build stamps.

const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const COLORS = { state: "#86e5bd", action: "#f0bc85", effort: "#8fbcf0", skew: "#c9a6f0", dots: "#7d9592" };
const LABELS = { pusht: "PushT", transfer_cube: "ALOHA transfer cube", aloha_coffee: "ALOHA coffee" };
const SHORT = { pusht: "PushT", transfer_cube: "Transfer cube", aloha_coffee: "Coffee" };

const fmt = {
  int: (n) => Number(n).toLocaleString("en-US"),
  ms: (n, d = 2) => (n == null ? "–" : `${Number(n).toFixed(d)} ms`),
  short: (s, n = 8) => String(s).slice(0, n),
};

const state = { site: null, episodes: new Map(), ep: null, i: 0, joint: 0, playing: false, raf: 0 };

function el(tag, attrs = {}, text) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text != null) node.textContent = text;
  return node;
}

function svgEl(tag, attrs = {}) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

function facts(dl, rows) {
  dl.replaceChildren(
    ...rows.map(([k, v]) => {
      const row = el("div");
      row.append(el("dt", {}, k), el("dd", {}, v));
      return row;
    }),
  );
}

// ---- charts ------------------------------------------------------------------------------

function extent(values) {
  let lo = Infinity;
  let hi = -Infinity;
  for (const v of values) {
    if (v == null || Number.isNaN(v)) continue;
    if (v < lo) lo = v;
    if (v > hi) hi = v;
  }
  if (!Number.isFinite(lo)) return [0, 1];
  if (lo === hi) return [lo - 1, hi + 1];
  const pad = (hi - lo) * 0.08;
  return [lo - pad, hi + pad];
}

function ticks(lo, hi, n = 3) {
  const step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n)));
  const nice = [1, 2, 5, 10].map((m) => m * step).find((s) => (hi - lo) / s <= n + 1) ?? step * 10;
  const out = [];
  for (let v = Math.ceil(lo / nice) * nice; v <= hi; v += nice) out.push(+v.toFixed(10));
  return out;
}

function label(v) {
  const a = Math.abs(v);
  if (v === 0) return "0";
  if (a >= 10) return v.toFixed(0);
  if (a >= 1) return v.toFixed(1);
  return v.toFixed(2);
}

// Draw lines (and optionally dots) into an <svg>; returns a scale for the cursor.
function chart(svg, { x, series = [], dots = null, xDomain = null, cursor = true }) {
  const w = svg.clientWidth || 600;
  const h = svg.clientHeight || 160;
  const m = { l: 46, r: 10, t: 8, b: 18 };
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  const [x0, x1] = xDomain ?? [x[0], x[x.length - 1] || 1];
  const ys = series.flatMap((s) => s.y).concat(dots ? dots.y : []);
  const [y0, y1] = extent(ys);
  const sx = (v) => m.l + ((v - x0) / (x1 - x0 || 1)) * (w - m.l - m.r);
  const sy = (v) => m.t + (1 - (v - y0) / (y1 - y0)) * (h - m.t - m.b);

  for (const v of ticks(y0, y1, h > 120 ? 4 : 2)) {
    svg.append(svgEl("line", { class: "grid", x1: m.l, x2: w - m.r, y1: sy(v), y2: sy(v) }));
    const t = svgEl("text", { x: m.l - 6, y: sy(v) + 3, "text-anchor": "end" });
    t.textContent = label(v);
    svg.append(t);
  }
  for (const v of ticks(x0, x1, Math.max(2, Math.floor(w / 110)))) {
    const t = svgEl("text", { x: sx(v), y: h - 4, "text-anchor": "middle" });
    t.textContent = `${label(v)} s`;
    svg.append(t);
  }
  if (dots) {
    const g = svgEl("g", { fill: dots.color, opacity: 0.75 });
    dots.x.forEach((xv, k) => g.append(svgEl("circle", { cx: sx(xv), cy: sy(dots.y[k]), r: 1.8 })));
    svg.append(g);
  }
  for (const s of series) {
    const xs = s.x ?? x;
    const d = s.y
      .map((v, k) => (v == null ? null : `${sx(xs[k]).toFixed(1)},${sy(v).toFixed(1)}`))
      .filter(Boolean)
      .join(" L");
    svg.append(
      svgEl("path", {
        d: `M${d}`,
        fill: "none",
        stroke: s.color,
        "stroke-width": s.width ?? 1.6,
        "stroke-linejoin": "round",
        "stroke-dasharray": s.dash ?? "",
      }),
    );
  }
  let line = null;
  if (cursor) {
    line = svgEl("line", { class: "cursor", y1: m.t, y2: h - m.b });
    svg.append(line);
  }
  return {
    move(v) {
      if (!line) return;
      const px = sx(v);
      line.setAttribute("x1", px);
      line.setAttribute("x2", px);
    },
  };
}

// ---- episode explorer --------------------------------------------------------------------

async function loadEpisode(rid) {
  if (!state.episodes.has(rid)) {
    const res = await fetch(`data/episodes/${rid}.json`);
    if (!res.ok) throw new Error(`data/episodes/${rid}.json: ${res.status}`);
    const ep = await res.json();
    ep.images.sort((a, b) => a.frame - b.frame);
    for (const img of ep.images) new Image().src = img.src; // warm the cache for playback
    state.episodes.set(rid, ep);
  }
  return state.episodes.get(rid);
}

function busiestJoint(ep) {
  let best = 0;
  let range = -1;
  ep.joints.forEach((_, j) => {
    const [lo, hi] = extent(ep.state.map((row) => row[j]));
    if (hi - lo > range) {
      range = hi - lo;
      best = j;
    }
  });
  return best;
}

let charts = {};

function drawSignals() {
  const ep = state.ep;
  const j = state.joint;
  charts.signal = chart($("chart-signal"), {
    x: ep.t,
    series: [
      { y: ep.action.map((r) => r[j]), color: COLORS.action, dash: "4 3", width: 1.4 },
      { y: ep.state.map((r) => r[j]), color: COLORS.state },
    ],
  });
  $("effort-row").hidden = !ep.effort;
  charts.effort = ep.effort
    ? chart($("chart-effort"), { x: ep.t, series: [{ y: ep.effort.map((r) => r[j]), color: COLORS.effort }] })
    : null;
  charts.skew = chart($("chart-skew"), { x: ep.t, series: [{ y: ep.skew_ms, color: COLORS.skew, width: 1.2 }] });
  moveCursor();
}

function drawClock() {
  const ep = state.ep;
  const c = ep.clock_samples;
  $("clock-ep").textContent = `${LABELS[ep.dataset] ?? ep.dataset} · episode ${ep.episode}`;
  if (!c) {
    $("chart-clock").replaceChildren();
    facts($("clock-facts"), [["Raw messages", "not in this export"]]);
    return;
  }
  chart($("chart-clock"), {
    x: c.t,
    xDomain: [0, c.fit.t[1]],
    dots: { x: c.t, y: c.gap_ms, color: COLORS.dots },
    series: [{ x: c.fit.t, y: c.fit.gap_ms, color: COLORS.state, width: 2 }],
    cursor: false,
  });
  const k = ep.clock;
  const duration = c.fit.t[1];
  facts($("clock-facts"), [
    ["/joint_states messages", fmt.int(c.messages)],
    ["Offset at start", fmt.ms(k.offset_ms)],
    ["Drift", `${k.drift_ppm} ppm`],
    ["Drift over this recording", fmt.ms((k.drift_ppm * duration) / 1000)],
    ["Jitter left after the fit (std)", fmt.ms(k.jitter_ms)],
    ["Fit error vs the true clock", fmt.ms(k.error_ms, 3)],
  ]);
}

function imageAt(ep, frame) {
  let pick = null;
  for (const img of ep.images) {
    if (img.frame <= frame) pick = img;
    else break;
  }
  return pick ?? ep.images[0];
}

function moveCursor() {
  const ep = state.ep;
  const i = state.i;
  const t = ep.t[i];
  for (const c of Object.values(charts)) c?.move(t);
  const frame = ep.frame_index[i];
  $("frame-out").textContent = `frame ${frame} · ${t.toFixed(2)} s`;
  if (ep.images.length) {
    const pick = imageAt(ep, frame);
    const img = $("cam-img");
    if (img.getAttribute("src") !== pick.src) {
      img.src = pick.src;
      img.alt = `${ep.dataset} episode ${ep.episode}, ${pick.camera} camera, frame ${pick.frame}`;
    }
  }
}

function stop() {
  state.playing = false;
  cancelAnimationFrame(state.raf);
  $("play").removeAttribute("data-playing");
  $("play").setAttribute("aria-label", "Play");
}

function play() {
  const ep = state.ep;
  if (state.i >= ep.t.length - 1) state.i = 0;
  state.playing = true;
  $("play").setAttribute("data-playing", "");
  $("play").setAttribute("aria-label", "Pause");
  const startWall = performance.now();
  const startT = ep.t[state.i];
  const tick = (now) => {
    if (!state.playing) return;
    const t = startT + (now - startWall) / 1000;
    let i = state.i;
    while (i < ep.t.length - 1 && ep.t[i + 1] <= t) i++;
    if (i !== state.i) {
      state.i = i;
      $("scrub").value = i;
      moveCursor();
    }
    if (i >= ep.t.length - 1) return stop();
    state.raf = requestAnimationFrame(tick);
  };
  state.raf = requestAnimationFrame(tick);
}

async function selectEpisode(rid) {
  stop();
  let ep;
  try {
    ep = await loadEpisode(rid);
  } catch (err) {
    showNotice(`Could not load episode ${rid}: ${err.message}`);
    return;
  }
  state.ep = ep;
  state.i = 0;
  state.joint = busiestJoint(ep);
  for (const b of document.querySelectorAll(".episode-button")) {
    b.setAttribute("aria-current", String(b.dataset.rid === rid));
  }

  $("ep-title").textContent = `${LABELS[ep.dataset] ?? ep.dataset} · episode ${ep.episode}`;
  $("ep-sub").textContent = `${ep.recording_id} · ${ep.robot_id}`;
  $("ep-status").textContent = `Aligned · worst gap ${fmt.ms(ep.clock.max_skew_ms)}`;

  const hasCam = ep.images.length > 0;
  $("cam-img").hidden = !hasCam;
  $("cam-message").hidden = hasCam;
  $("cam-name").textContent = hasCam ? `${ep.cameras.join(", ")} · ${ep.images.length} frames shown` : "";
  if (!hasCam) {
    $("cam-message").textContent =
      "No camera here: ALOHA coffee is downloaded without video, as the dataset that carries joint effort.";
  } else {
    $("cam-img").classList.toggle("pixel", ep.dataset === "pusht");
  }

  facts($("facts"), [
    ["Frames", fmt.int(ep.frames)],
    ["Rate", `${ep.fps} Hz`],
    ["Duration", `${((ep.frames - 1) / ep.fps).toFixed(1)} s`],
    ["Joints", String(ep.joints.length)],
    ["Effort", ep.effort ? "yes" : "no"],
    ["Camera", hasCam ? `${ep.cameras.join(", ")} (${ep.video_mode === "ref" ? "video reference" : ep.video_mode})` : "none"],
    ["Clock offset", fmt.ms(ep.clock.offset_ms)],
    ["Clock drift", `${ep.clock.drift_ppm} ppm`],
    ["Fit error", fmt.ms(ep.clock.error_ms, 3)],
  ]);

  const joint = $("joint");
  joint.replaceChildren(...ep.joints.map((name, j) => el("option", { value: j }, name)));
  joint.value = String(state.joint);
  const scrub = $("scrub");
  scrub.max = ep.t.length - 1;
  scrub.value = 0;
  drawSignals();
  drawClock();
}

function renderList(site) {
  const list = $("episode-list");
  let group = null;
  for (const e of site.episodes) {
    if (e.dataset !== group) {
      group = e.dataset;
      list.append(el("li", { class: "group", "aria-hidden": "true" }, LABELS[group] ?? group));
    }
    const li = el("li");
    const b = el("button", { type: "button", class: "episode-button", "data-rid": e.recording_id });
    const top = el("span", { class: "episode-top" });
    top.append(
      el("span", { class: "episode-id" }, `${SHORT[e.dataset] ?? e.dataset} ${e.episode}`),
      el("span", { class: "episode-duration" }, `${e.duration_s.toFixed(1)} s`),
    );
    const meta = el("span", { class: "episode-meta" });
    meta.append(
      el("span", { class: e.cameras ? "dot" : "dot no-cam", "aria-hidden": "true" }),
      document.createTextNode(`${fmt.int(e.frames)} frames · ${e.fps} Hz${e.cameras ? "" : " · no camera"}`),
    );
    b.append(top, meta);
    b.addEventListener("click", () => selectEpisode(e.recording_id));
    li.append(b);
    list.append(li);
  }
}

// ---- datasets, training, lake ------------------------------------------------------------

function renderDatasets(site) {
  const grid = $("dataset-grid");
  if (!site.published.length) {
    grid.append(el("p", { class: "notice" }, "No published datasets in this export."));
    return;
  }
  for (const d of site.published) {
    const card = el("section", { class: "panel dataset" });
    const head = el("div", { class: "panel-head" });
    const ok = d.rebuild_identical;
    head.append(
      el("h3", {}, d.name),
      el("span", { class: ok ? "check" : "check unknown" }, ok ? `Rebuilt identical · ${Object.keys(d.files).length}/${Object.keys(d.files).length} files` : "Not re-checked"),
    );
    card.append(head, el("p", { class: "where" }, `WHERE ${d.where}`));
    const dl = el("dl", { class: "facts" });
    const built = String(d.built_by).replace("robopipe ", "");
    facts(dl, [
      ["Episodes", fmt.int(d.episodes)],
      ["Frames", fmt.int(d.frames)],
      ["Source", `${d.source.repo_id} @ ${fmt.short(d.source.commit)}`],
      ["recordings snapshot", String(d.snapshots.recordings)],
      ["frames snapshot", String(d.snapshots.frames)],
      ["camera_frames snapshot", String(d.snapshots.camera_frames)],
      ["Built by robopipe", built.endsWith("-dirty") ? `${fmt.short(built)} + local changes` : fmt.short(built)],
    ]);
    const files = el("ul", { class: "files" });
    files.append(el("h5", {}, "Files and SHA-256, as stamped"));
    for (const [path, sha] of Object.entries(d.files)) {
      const li = el("li");
      li.append(el("span", {}, path), el("span", {}, `${fmt.short(sha, 12)}…`));
      files.append(li);
    }
    card.append(dl, files);
    grid.append(card);
  }
}

function sameSnapshots(a, b) {
  return ["recordings", "frames", "camera_frames"].every((k) => String(a[k]) === String(b[k]));
}

function renderTraining(site) {
  const body = $("runs");
  if (!site.training.length) {
    const tr = el("tr");
    tr.append(el("td", { colspan: 7 }, "No training runs in this export."));
    body.append(tr);
    return;
  }
  for (const r of site.training) {
    const built = site.published.find((d) => d.name === r.dataset);
    const tr = el("tr");
    const lineage = built && sameSnapshots(built.snapshots, r.lake_snapshots) ? `same as ${r.dataset} build` : "see lineage file";
    tr.append(
      el("td", { class: "mono" }, r.run),
      el("td", {}, r.policy === "act" ? "ACT" : r.policy === "diffusion" ? "Diffusion Policy" : r.policy),
      el("td", { class: "mono" }, r.dataset),
      el("td", { class: "mono" }, fmt.int(r.steps)),
      el("td", { class: "mono" }, r.device ?? "–"),
      el("td", {}, r.eval ? `${r.eval.success_pct}% of ${r.eval.episodes} episode${r.eval.episodes === 1 ? "" : "s"}` : "not evaluated"),
      el("td", {}, lineage),
    );
    body.append(tr);
  }
}

function renderLake(site) {
  const box = $("lake-tables");
  for (const t of site.tables) {
    const p = el("section", { class: "panel" });
    p.append(el("h3", {}, t.table));
    const line = el("p");
    line.innerHTML = `<strong>${fmt.int(t.rows)}</strong> rows · <strong>${fmt.int(t.data_files)}</strong> files · <strong>${fmt.int(t.snapshots)}</strong> snapshots`;
    const part = el("p", {}, t.partitioned_by.length ? `partitioned by ${t.partitioned_by.join(", ")}` : "unpartitioned");
    p.append(line, part);
    box.append(p);
  }
}

function renderHero(site) {
  const t = site.totals;
  $("generated").textContent = `Exported ${site.generated} from a local run`;
  $("footer-generated").textContent = `data exported ${site.generated} with robopipe site`;
  $("fig-recordings").textContent = fmt.int(t.recordings);
  $("fig-frames").textContent = fmt.int(t.frames);
  $("fig-clock").textContent = fmt.ms(t.max_clock_error_ms, 2);
  $("fig-skew").textContent = fmt.ms(t.max_skew_ms, 2);
  const pub = site.published;
  $("fig-published").textContent = pub.length ? pub.map((d) => d.name).join(", ") : "none";
  const checked = pub.filter((d) => d.rebuild_identical).length;
  $("fig-rebuilt").textContent = `${checked} of ${pub.length}`;
}

function showNotice(text) {
  const n = $("notice");
  n.textContent = text;
  n.hidden = false;
}

async function main() {
  let site;
  try {
    const res = await fetch("data/site.json");
    if (!res.ok) throw new Error(`${res.status}`);
    site = await res.json();
  } catch (err) {
    showNotice(`Could not load data/site.json (${err.message}). Generate it with: uv run robopipe site docs`);
    return;
  }
  state.site = site;
  renderHero(site);
  renderList(site);
  renderDatasets(site);
  renderTraining(site);
  renderLake(site);
  $("workbench").hidden = false;

  $("scrub").addEventListener("input", (e) => {
    stop();
    state.i = Number(e.target.value);
    moveCursor();
  });
  $("play").addEventListener("click", () => (state.playing ? stop() : play()));
  $("joint").addEventListener("change", (e) => {
    state.joint = Number(e.target.value);
    drawSignals();
  });
  let resize = 0;
  window.addEventListener("resize", () => {
    clearTimeout(resize);
    resize = setTimeout(() => {
      if (!state.ep) return;
      drawSignals();
      drawClock();
    }, 120);
  });

  const first = site.episodes.find((e) => e.cameras) ?? site.episodes[0];
  if (first) await selectEpisode(first.recording_id);
}

main();
