// Draws the page from data/site.json (built by scripts/build_site.py). No libraries, no tracking.
"use strict";

const NS = "http://www.w3.org/2000/svg";
const MIX_VAR = {
  Coal: "--mix-coal", Gas: "--mix-gas", Hydrogen: "--mix-hydrogen", Nuclear: "--mix-nuclear",
  Hydro: "--mix-hydro", Wind: "--mix-wind", Solar: "--mix-solar",
};
// Label ink on each fill: dark on the light hues, white on the dark ones.
const MIX_INK = { Coal: "#191919", Gas: "#191919", Hydrogen: "#fff", Nuclear: "#191919", Hydro: "#fff", Wind: "#fff", Solar: "#191919" };
const CONF = {
  published: "CSIRO's figure", reproduced: "We get the same", checked: "Double-checked",
  being_checked: "Being checked", estimate: "Estimate", not_tested: "Not tested yet",
};

const nf = (d) => new Intl.NumberFormat("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmt = (x, d = 1) => nf(d).format(x);
const signed = (x, d = 1) => {
  const r = Number(x.toFixed(d));
  if (r === 0) return fmt(0, d);
  return (r > 0 ? "+" : "−") + fmt(Math.abs(r), d);
};

function el(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v; else e.setAttribute(k, v);
  }
  if (text !== undefined) e.textContent = text;
  return e;
}
function svg(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
function badge(level) {
  return el("span", { class: `badge badge-${level}` }, CONF[level]);
}
function fill(name, value) {
  document.querySelectorAll(`[data-fill="${name}"]`).forEach((n) => {
    if (value instanceof Node) { n.textContent = ""; n.append(value.cloneNode(true)); }
    else n.textContent = value;
  });
}
function cssVar(name) {
  return getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(name).trim();
}

// Tooltip shared by every chart.
const tip = {
  node: null,
  show(evt, lines) {
    const t = this.node;
    t.textContent = "";
    lines.forEach((l, i) => { const p = el(i === 0 ? "strong" : "div", {}, l); t.append(p); });
    t.hidden = false;
    const pad = 14;
    const r = t.getBoundingClientRect();
    let x = evt.clientX + pad, y = evt.clientY + pad;
    if (x + r.width > window.innerWidth - 8) x = evt.clientX - r.width - pad;
    if (y + r.height > window.innerHeight - 8) y = evt.clientY - r.height - pad;
    t.style.left = `${x}px`; t.style.top = `${y}px`;
  },
  hide() { this.node.hidden = true; },
};
function hover(target, lines) {
  target.addEventListener("mousemove", (e) => tip.show(e, lines()));
  target.addEventListener("mouseleave", () => tip.hide());
  target.addEventListener("focus", (e) => {
    const r = target.getBoundingClientRect();
    tip.show({ clientX: r.left + r.width / 2, clientY: r.top }, lines());
  });
  target.addEventListener("blur", () => tip.hide());
}

function tableView(summary, head, rows, numericFrom = 1) {
  const d = el("details", { class: "table-view" });
  d.append(el("summary", {}, summary));
  const t = el("table");
  const tr = el("tr");
  head.forEach((h, i) => tr.append(el("th", i >= numericFrom ? { class: "num", scope: "col" } : { scope: "col" }, h)));
  const th = el("thead");
  th.append(tr);
  t.append(th);
  const tb = el("tbody");
  rows.forEach((r) => {
    const row = el("tr");
    r.forEach((c, i) => row.append(el("td", i >= numericFrom ? { class: "num" } : {}, c)));
    tb.append(row);
  });
  t.append(tb);
  d.append(t);
  return d;
}

// 1. Generation mix: one 100% bar.
function drawMix(fig, data) {
  const groups = data.mix_groups.map((g) => g.name);
  const mix = data.base.mix_gwh;
  const total = groups.reduce((s, g) => s + mix[g], 0);
  const W = width(fig), H = 56, gap = 2;
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Generation mix: " + groups.filter((g) => mix[g] > 0).map((g) => `${g} ${fmt(mix[g] / total * 100, 0)}%`).join(", ") });
  let x = 0;
  const shown = groups.filter((g) => mix[g] > 0);
  shown.forEach((g, i) => {
    const w = mix[g] / total * W;
    const share = mix[g] / total * 100;
    const segW = Math.max(0, w - (i < shown.length - 1 ? gap : 0));
    const r = svg("rect", { x, y: 0, width: segW, height: H, rx: 4, fill: cssVar(MIX_VAR[g]), tabindex: 0, class: "focus-ring" });
    hover(r, () => [g, `${fmt(share, 1)}% of generation`, `${fmt(mix[g] / 1000, 1)} TWh a year`]);
    s.append(r);
    if (segW > 8 * (g.length + 5)) {
      s.append(svg("text", { x: x + 10, y: H / 2 + 5, "font-weight": 600, style: `fill:${MIX_INK[g]};pointer-events:none` }, `${g} ${fmt(share, 0)}%`));
    }
    x += w;
  });
  fig.append(s);
  const lg = el("ul", { class: "legend" });
  groups.forEach((g) => {
    const li = el("li");
    li.append(el("span", { class: "swatch", style: `background:var(${MIX_VAR[g]})` }));
    li.append(document.createTextNode(mix[g] > 0 ? `${g} ${fmt(mix[g] / total * 100, 0)}%` : `${g}: none`));
    lg.append(li);
  });
  fig.append(lg);
  const notes = data.mix_groups.filter((g) => g.note).map((g) => `${g.name}: ${g.note}.`).join(" ");
  if (notes) fig.append(el("p", { class: "caption" }, notes + " Nuclear is not allowed in these runs."));
  const gb = data.generation_basis;
  if (gb && Math.round(gb.renewable_pct_of_generation) !== gb.target_renewable_pct) {
    fig.append(el("p", { class: "caption", id: "mix-basis" },
      `Why ${fmt(gb.renewable_pct_of_generation, 0)}% and not ${gb.target_renewable_pct}%? The ${gb.target_renewable_pct}% target is measured ` +
      "against the electricity customers use, plus network losses. The bar shows everything the power stations and " +
      `wind and solar farms produce (${fmt(gb.generation_twh, 0)} TWh), which is more: it counts all the wind and ` +
      "solar output available, including power spilled when it isn't needed, and power lost charging and discharging storage. " +
      `Measured that way, renewables make ${fmt(gb.renewable_pct_of_generation, 0)}% and fossil fuels ${fmt(gb.fossil_pct_of_generation, 0)}%.`));
  }
  fig.append(tableView("Show as a table", ["Source", "TWh a year", "Share"],
    groups.map((g) => [g, fmt(mix[g] / 1000, 1), `${fmt(mix[g] / total * 100, 1)}%`])));
}

// 2. Effects: one diverging bar per tested case.
function drawEffects(fig, data) {
  const rows = [];
  data.assumptions.forEach((a) => a.cases.forEach((c) => {
    if (c.confidence === "checked") rows.push({ a, c });
  }));
  if (!rows.length) {
    fig.append(el("p", { class: "muted" }, "No results yet. Each result appears here once it has been double-checked; the first are being checked now."));
    const cap = document.getElementById("effects-caption");
    if (cap) cap.hidden = true;
    return;
  }
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.c.change_pct)));
  const ext = Math.max(2, Math.ceil(maxAbs * 1.25));
  const W = width(fig);
  const narrow = W < 600;
  const labelW = narrow ? 0 : Math.round(W * 0.34), rowH = narrow ? 76 : 54, top = 26, bottom = 30;
  const H = top + rows.length * rowH + bottom;
  const x0 = narrow ? 44 : labelW + 20, x1 = W - 56;
  const sx = (v) => x0 + (v + ext) / (2 * ext) * (x1 - x0);
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Change in average 2050 cost: " + rows.map((r) => `${r.a.title}, ${r.c.label}: ${signed(r.c.change_pct, 2)}%`).join("; ") });
  // grid and ticks
  const step = ext <= 2 ? 0.5 : ext <= 6 ? 1 : ext <= 12 ? 2 : 5;
  const tickStep = narrow && step < 1 ? 1 : step;
  for (let v = -ext; v <= ext + 1e-9; v += tickStep) {
    const x = sx(v);
    const cls = Math.abs(v) < 1e-9 ? "zero" : "gridline";
    if (narrow) {
      // Gridlines only beside the bars, so they don't cross the labels above them.
      rows.forEach((_, i) => s.append(svg("line", { x1: x, x2: x, y1: top + i * rowH + 42, y2: top + i * rowH + 66, class: cls })));
      s.append(svg("line", { x1: x, x2: x, y1: H - bottom - 4, y2: H - bottom + 4, class: cls }));
    } else {
      s.append(svg("line", { x1: x, x2: x, y1: top - 6, y2: H - bottom + 4, class: cls }));
    }
    const g = svg("g", { class: "tick" });
    g.append(svg("text", { x, y: H - bottom + 20, "text-anchor": "middle" }, `${signed(v, tickStep < 1 ? 1 : 0)}%`));
    s.append(g);
  }
  s.append(svg("text", { x: sx(-ext / 2), y: 14, "text-anchor": "middle", class: "secondary" }, "← cheaper"));
  s.append(svg("text", { x: sx(ext / 2), y: 14, "text-anchor": "middle", class: "secondary" }, "dearer →"));
  rows.forEach((r, i) => {
    const y = top + i * rowH;
    const cy = narrow ? y + 54 : y + rowH / 2;
    if (narrow) {
      s.append(svg("text", { x: 0, y: y + 16, "font-weight": 600, class: "halo" }, r.a.title));
      s.append(svg("text", { x: 0, y: y + 33, class: "secondary halo" }, r.c.short || r.c.label));
    } else {
      s.append(svg("text", { x: 0, y: cy - 4, "font-weight": 600 }, clip(r.a.title, Math.floor(labelW / 7.5))));
      s.append(svg("text", { x: 0, y: cy + 14, class: "secondary" }, clip(r.c.short || r.c.label, Math.floor(labelW / 6.6))));
    }
    const v = r.c.change_pct;
    const xa = sx(Math.min(0, v)), xb = sx(Math.max(0, v));
    const barH = 18;
    const rounded = Number(v.toFixed(2));
    if (rounded === 0) {
      s.append(svg("circle", { cx: sx(0), cy, r: 5, fill: cssVar("--neutral") }));
    } else {
      s.append(svg("rect", { x: xa, y: cy - barH / 2, width: Math.max(2, xb - xa), height: barH, rx: 4,
        fill: cssVar(v < 0 ? "--down" : "--up") }));
    }
    const label = rounded === 0 ? "no change" : `${signed(v, 2)}%`;
    const lx = v < 0 ? xa - 8 : (rounded === 0 ? sx(0) + 12 : xb + 8);
    s.append(svg("text", { x: lx, y: cy + 5, "text-anchor": v < 0 ? "end" : "start", "font-weight": 600, class: "halo" }, label));
    const hit = svg("rect", { x: 0, y, width: W, height: rowH, class: "hit focus-ring", tabindex: 0 });
    hover(hit, () => [r.a.title, r.c.label,
      `${signed(r.c.change_pct, 2)}%, or ${money(r.c.change_per_mwh)} per MWh`,
      `About $${fmt(r.c.average_cost_from_published, 1)} per MWh instead of $${fmt(data.base.average_cost, 1)}`,
      CONF[r.c.confidence]]);
    s.append(hit);
  });
  fig.append(s);
  fig.append(tableView("Show as a table", ["Assumption", "Change tested", "Change in cost", "Per MWh", "Confidence"],
    rows.map((r) => [r.a.title, r.c.label, `${signed(r.c.change_pct, 2)}%`, money(r.c.change_per_mwh), CONF[r.c.confidence]]), 2));
}
function money(x) {
  const r = Number(x.toFixed(2));
  return r === 0 ? "$0.00" : (r > 0 ? "+$" : "\u2212$") + fmt(Math.abs(r), 2);
}
function lowerFirst(s) { return /^[A-Z](?=[a-z ])/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s; }
function width(fig) { return Math.max(300, Math.round(fig.getBoundingClientRect().width || 640)); }
function clip(s, n) { return s.length > n ? s.slice(0, n - 1) + "…" : s; }

function mixShares(m) {
  const t = Object.values(m).reduce((a, b) => a + b, 0);
  const out = {};
  for (const [k, v] of Object.entries(m)) out[k] = v / t * 100;
  return out;
}

// 2b. One block per tested assumption, then the untested list.
function drawLists(data) {
  const tested = document.getElementById("tested-list");
  const untested = document.getElementById("untested-list");
  data.assumptions.forEach((a) => {
    if (a.tested === 0) {
      const li = el("li");
      const head = el("strong", {}, a.title + " ");
      head.append(badge(a.being_checked ? "being_checked" : "not_tested"));
      li.append(head);
      li.append(el("span", { class: "muted" }, `CSIRO: ${a.csiro} To test: ${a.cases.map((c) => lowerFirst(c.label)).join("; ")}.`));
      untested.append(li);
      return;
    }
    const box = el("article", { class: "assumption", id: `a-${a.id}` });
    const h = el("h3", {}, a.title);
    box.append(h);
    const dl = el("dl");
    dl.append(el("dt", {}, "CSIRO's choice"), el("dd", {}, a.csiro));
    if (a.why_it_matters) dl.append(el("dt", {}, "Why it matters"), el("dd", {}, a.why_it_matters));
    box.append(dl);
    const ul = el("ul", { class: "cases" });
    a.cases.forEach((c) => {
      const li = el("li");
      const left = el("div");
      left.append(document.createTextNode(c.label + " "));
      left.append(badge(c.confidence));
      li.append(left);
      if (c.confidence !== "checked") {
        li.append(el("span", { class: "val muted" }, "—"));
      } else {
        const r = Number(c.change_pct.toFixed(2));
        li.append(el("span", { class: "val" }, r === 0 ? "no change" : `${signed(c.change_pct, 2)}%`));
        const b = mixShares(c.base_mix_gwh), n = mixShares(c.mix_gwh);
        const moves = Object.keys(n).map((k) => [k, n[k] - b[k]]).filter(([, d]) => Math.abs(d) >= 0.5)
          .sort((p, q) => Math.abs(q[1]) - Math.abs(p[1]));
        const said = moves.slice(0, 3).filter(([k]) => Math.round(b[k]) !== Math.round(n[k]));
        const mixText = said.length
          ? said.map(([k], i) => `${i ? lowerFirst(k) : k}${i ? "" : "'s share of the electricity made"} ${n[k] > b[k] ? "rises" : "falls"} from ${fmt(b[k], 0)}% to ${fmt(n[k], 0)}%`).join(", ") + "."
          : "The mix of sources barely changes.";
        const meta = el("div", { class: "meta" });
        const em = (c.emissions_mt != null && c.base_emissions_mt != null && Math.abs(c.emissions_mt - c.base_emissions_mt) >= 0.5)
          ? ` Emissions ${c.emissions_mt > c.base_emissions_mt ? "rise" : "fall"} from ${fmt(c.base_emissions_mt, 1)} to ${fmt(c.emissions_mt, 1)} million tonnes a year.` : "";
        meta.append(document.createTextNode(
          `${c.note ? c.note + " " : ""}${r === 0 ? "" : `About $${fmt(c.average_cost_from_published, 1)} per MWh instead of $${fmt(data.base.average_cost, 1)}. `}${mixText}${em}`));
        li.append(meta);
      }
      ul.append(li);
    });
    box.append(ul);
    tested.append(box);
  });
}

// 3. Cost against renewable share.
function drawCurve(fig, data) {
  const pts = data.curve.points;
  const sc = data.scenarios;
  const W = width(fig), H = W < 600 ? 280 : 340, L = 48, R = 16, T = 20, B = 46;
  const ys = sc.map((s) => s.average_cost).concat(pts.map((p) => p[1]));
  const yMin = Math.floor((Math.min(...ys) - 4) / 10) * 10, yMax = Math.ceil((Math.max(...ys) + 2) / 10) * 10;
  const sx = (v) => L + v / 100 * (W - L - R);
  const sy = (v) => T + (yMax - v) / (yMax - yMin) * (H - T - B);
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Average 2050 cost by renewable share: " + sc.map((p) => `${p.renewable_share}%: ${fmt(p.average_cost, 1)}`).join(", ") });
  for (let v = yMin; v <= yMax; v += 10) {
    s.append(svg("line", { x1: L, x2: W - R, y1: sy(v), y2: sy(v), class: "gridline" }));
    const g = svg("g", { class: "tick" });
    g.append(svg("text", { x: L - 8, y: sy(v) + 4, "text-anchor": "end" }, fmt(v, 0)));
    s.append(g);
  }
  for (let v = 0; v <= 100; v += W < 600 ? 20 : 10) {
    const g = svg("g", { class: "tick" });
    g.append(svg("text", { x: sx(v), y: H - B + 20, "text-anchor": "middle" }, `${v}%`));
    s.append(g);
  }
  s.append(svg("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, class: "axis" }));
  s.append(svg("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle", class: "secondary" }, "Share of generation from renewables"));
  s.append(svg("text", { x: 0, y: 12, class: "secondary" }, "$ per MWh"));
  const d = pts.map((p, i) => `${i ? "L" : "M"}${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join("");
  s.append(svg("path", { d, fill: "none", stroke: cssVar("--text-secondary"), "stroke-width": 2, "stroke-dasharray": "5 4" }));
  const base = data.base;
  sc.forEach((p) => {
    const isBase = p.id === base.id;
    s.append(svg("circle", { cx: sx(p.renewable_share), cy: sy(p.average_cost), r: isBase ? 7 : 5,
      fill: isBase ? cssVar("--accent") : cssVar("--surface-1"), stroke: cssVar("--accent"), "stroke-width": 2 }));
  });
  const bx = sx(base.renewable_share), by = sy(base.average_cost);
  s.append(svg("text", { x: bx, y: by + 26, "text-anchor": "middle", "font-weight": 600 }, `${base.renewable_share}%: $${fmt(base.average_cost, 1)}, lowest`));
  // hover: nearest whole per cent
  const cross = svg("line", { y1: T, y2: H - B, class: "axis", visibility: "hidden" });
  s.append(cross);
  const hit = svg("rect", { x: L, y: T, width: W - L - R, height: H - T - B, class: "hit" });
  const pub = Object.fromEntries(sc.map((p) => [p.renewable_share, p]));
  const acc = data.curve.accuracy;
  hit.addEventListener("mousemove", (e) => {
    const box = s.getBoundingClientRect();
    const vx = (e.clientX - box.left) / box.width * W;
    const share = Math.round((vx - L) / (W - L - R) * 100);
    const p = pts.find((q) => q[0] === share);
    if (!p) { tip.hide(); cross.setAttribute("visibility", "hidden"); return; }
    cross.setAttribute("x1", sx(share)); cross.setAttribute("x2", sx(share)); cross.setAttribute("visibility", "visible");
    if (pub[share]) {
      tip.show(e, [`${share}% renewable`, `$${fmt(pub[share].average_cost, 1)} per MWh`, "CSIRO's figure"]);
    } else {
      tip.show(e, [`${share}% renewable`, `About $${fmt(p[1], 1)} per MWh`,
        `Our estimate between CSIRO's mixes, usually within ${fmt(acc.mean_pct, 1)}%`]);
    }
  });
  hit.addEventListener("mouseleave", () => { tip.hide(); cross.setAttribute("visibility", "hidden"); });
  s.append(hit);
  fig.append(s);
  const lg = el("ul", { class: "legend" });
  const l1 = el("li"); l1.append(el("span", { class: "swatch", style: "background:var(--accent);border-radius:50%" }), document.createTextNode("CSIRO's figures"));
  const l2 = el("li"); l2.append(el("span", { class: "swatch", style: "background:none;border-top:2px dashed var(--text-secondary);border-radius:0;height:0;width:18px" }), document.createTextNode("Our estimate in between"));
  lg.append(l1, l2);
  fig.append(lg);
  fig.append(tableView("Show as a table", ["Mix", "Renewable share", "$ per MWh", "Total, $ billion a year", "Emissions, million tonnes a year"],
    sc.map((p) => [mixName(p), `${p.renewable_share}%`, fmt(p.average_cost, 1), fmt(p.annual_cost_m / 1000, 1), fmt(p.emissions_mt, 1)])));
  document.getElementById("curve-caption").textContent =
    `Average 2050 cost, $ per MWh in today's dollars. Dots: CSIRO's thirteen mixes (GenCost 2026-27 draft). ` +
    `Dashed line: our estimate in between, usually within ${fmt(acc.mean_pct, 1)}% of the real figure and ${fmt(acc.max_pct, 1)}% at worst when we tested it.`;
}
function mixName(p) {
  if (p.id === "Even") return "Even mix";
  return p.id.startsWith("Fossil") ? `Fossil ${p.id.slice(6)}%` : `Renewable ${p.id.slice(3)}%`;
}

function render(data) {
  const site = data.site;
  fill("base-label", data.base.label);
  fill("base-cost", `$${fmt(data.base.average_cost, 1)}`);
  fill("base-annual", `$${fmt(data.base.annual_cost_m / 1000, 1)} billion`);
  fill("base-why", data.base.why + " " + data.base.reproduced.statement);
  const br = document.createDocumentFragment();
  br.append(badge("published"), document.createTextNode(" "), badge("reproduced"));
  document.querySelectorAll('[data-fill="base-confidence"]').forEach((n) => { n.textContent = ""; n.append(br.cloneNode(true)); });
  if (site.notice) { const n = document.getElementById("notice"); n.textContent = site.notice; n.hidden = false; }
  document.getElementById("site-title").textContent = site.title;
  document.getElementById("site-title-note").textContent = site.title_note ? `(${site.title_note})` : "";
  document.getElementById("repo-link").href = site.repository;
  drawLists(data);
  drawCharts(data);
  let lastW = window.innerWidth, timer = 0;
  window.addEventListener("resize", () => {
    if (window.innerWidth === lastW) return;
    lastW = window.innerWidth;
    clearTimeout(timer);
    timer = setTimeout(() => drawCharts(data), 150);
  });
}
function drawCharts(data) {
  const figs = [["mix-chart", drawMix], ["effects-chart", drawEffects], ["curve-chart", drawCurve]];
  figs.forEach(([id, draw]) => {
    const f = document.getElementById(id);
    const open = [...f.querySelectorAll("details")].map((d) => d.open);
    f.textContent = "";
    draw(f, data);
    f.querySelectorAll("details").forEach((d, i) => { d.open = !!open[i]; });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  tip.node = document.getElementById("tooltip");
  fetch("data/site.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
    .then(render)
    .catch((e) => {
      const m = el("p", { class: "notice" }, `The results could not be loaded (${e.message}). Try reloading the page.`);
      document.querySelector("main").prepend(m);
    });
});
