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
  published: "CSIRO's figure", reproduced: "We get the same", checked: "Checked",
  being_checked: "Being checked", estimate: "Estimate", not_tested: "Not tested",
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
  const sc = el("div", { class: "table-scroll" });
  sc.append(t);
  d.append(sc);
  return d;
}


function money(x, d = 1) {
  const r = Number(x.toFixed(d));
  return r === 0 ? "$0" : (r > 0 ? "+$" : "\u2212$") + fmt(Math.abs(r), d);
}
function lowerFirst(s) { return /^[A-Z](?=[a-z ])/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s; }
function width(fig) { return Math.max(300, Math.round(fig.getBoundingClientRect().width || 640)); }
function clip(s, n) { return s.length > n ? s.slice(0, n - 1) + "\u2026" : s; }
function shares(m, groups) {
  const t = groups.reduce((a, g) => a + (m[g] || 0), 0);
  return Object.fromEntries(groups.map((g) => [g, (m[g] || 0) / t * 100]));
}
function mixName(p) {
  if (p.id === "Even") return "Even mix";
  return p.id.startsWith("Fossil") ? `Fossil ${p.id.slice(6)}%` : `Renewable ${p.id.slice(3)}%`;
}

// One stacked 100% bar of a generation mix, drawn into an svg at (x, y, w, h). Labels inside wide segments.
function mixBar(s, mix, groups, x, y, w, h, opts = {}) {
  const sh = shares(mix, groups);
  const shown = groups.filter((g) => sh[g] > 0);
  let cx = x;
  shown.forEach((g, i) => {
    const sw = sh[g] / 100 * w;
    const segW = Math.max(0, sw - (i < shown.length - 1 ? 2 : 0));
    const r = svg("rect", { x: cx, y, width: segW, height: h, rx: Math.min(4, h / 3), fill: cssVar(MIX_VAR[g]) });
    if (opts.hover !== false) hover(r, () => [g, `${fmt(sh[g], 0)}% of the electricity made${opts.name ? ` (${opts.name})` : ""}`]);
    s.append(r);
    if (opts.labels && segW > 8 * (g.length + 5)) {
      s.append(svg("text", { x: cx + 10, y: y + h / 2 + 5, "font-weight": 600, style: `fill:${MIX_INK[g]};pointer-events:none` }, `${g} ${fmt(sh[g], 0)}%`));
    }
    cx += sw;
  });
}
function legend(groups, mix) {
  const lg = el("ul", { class: "legend" });
  const sh = mix ? shares(mix, groups) : null;
  groups.forEach((g) => {
    if (sh && sh[g] === 0) return;
    const li = el("li");
    li.append(el("span", { class: "swatch", style: `background:var(${MIX_VAR[g]})` }));
    li.append(document.createTextNode(sh ? `${g} ${fmt(sh[g], 0)}%` : g));
    lg.append(li);
  });
  return lg;
}

// 1. The starting point's mix: one 100% bar, with the detail under "More about these numbers".
function drawMix(fig, data) {
  const groups = data.mix_groups.map((g) => g.name);
  const mix = data.base.mix_gwh;
  const W = width(fig), H = 48;
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Where the electricity comes from in 2050" });
  mixBar(s, mix, groups, 0, 0, W, H, { labels: true });
  fig.append(s);
  fig.append(legend(groups, mix));
  const more = document.getElementById("mix-more");
  more.textContent = "";
  const gb = data.generation_basis;
  if (gb && Math.round(gb.renewable_pct_of_generation) !== gb.target_renewable_pct) {
    more.append(el("p", { id: "mix-basis" },
      `Why ${fmt(gb.renewable_pct_of_generation, 0)}% and not ${gb.target_renewable_pct}%? The target counts what customers use; ` +
      "the bar counts everything made, including spare wind and solar output and power lost in storage."));
  }
  const notes = data.mix_groups.filter((g) => g.note).map((g) => `${g.name}: ${g.note}.`).join(" ");
  more.append(el("p", {}, `${notes} Nuclear is not part of these runs.`));
  const total = groups.reduce((a, g) => a + mix[g], 0);
  more.append(tableView("Show as a table", ["Source", "TWh a year", "Share"],
    groups.map((g) => [g, fmt(mix[g] / 1000, 1), `${fmt(mix[g] / total * 100, 1)}%`])));
}

// A case's effect in $/MWh: from CSIRO's answer, or, for a case measured on top of another (each nuclear
// assumption on top of the first plants being built), from that case.
function effect(c, base) {
  return c.effect_per_mwh != null ? c.effect_per_mwh : c.average_cost_from_published - base;
}
// How a case measured from another names its reference: nuclear cases sit on top of the first plants;
// C14's forecasts are measured from AEMO's final central forecast.
function refWords(c) {
  return c.on_top_of.kind === "demand" ? `, from ${c.on_top_of.short}` : ", with the first nuclear plants built";
}
function caseName(c) {
  return c.on_top_of ? `${c.short || c.label}${refWords(c)}` : (c.short || c.label);
}
// 2. All assumptions in one chart. A checked result is a bar from the starting cost; the rest say why
// there is no bar yet. Each row jumps to its card.
function effectRows(data) {
  const rows = data.assumptions.map((a) => {
    const checked = a.cases.filter((c) => c.confidence === "checked");
    const status = checked.length ? "checked" : (a.being_checked ? "being_checked" : "not_tested");
    const size = checked.length ? Math.max(...checked.map((c) => Math.abs(effect(c, data.base.average_cost)))) : -1;
    return { a, checked, status, size };
  });
  const rank = { checked: 0, being_checked: 1, not_tested: 2 };
  return rows.sort((p, q) => rank[p.status] - rank[q.status] || q.size - p.size);
}
// How many results there are so far, in one plain line.
function progress(rows) {
  const n = rows.reduce((t, r) => t + r.checked.length, 0);
  const m = rows.filter((r) => r.checked.length).length;
  const waiting = rows.reduce((t, r) => t + (r.a.being_checked || 0), 0);
  const of = m === rows.length ? `${m} assumptions` : `${m} of the ${rows.length} assumptions`;
  const text = waiting ? `${n} results across ${of}; ${waiting} more ${waiting === 1 ? "is" : "are"} being checked.`
    : `${n} results across ${of}, all checked.`;
  return el("p", { class: "progress-line" }, text);
}

// The real-world verdict for an assumption, from the reality-check page's data: the same neutral
// badge as that page, whichever way it leans, linked to its card there.
const RW_ARROW = { looks_lower: "\u2191", looks_higher: "\u2193" };
function realWorld(data, id) {
  const rw = data.reality;
  if (!rw) return null;
  const card = rw.cards.find((c) => c.id === id);
  const group = rw.groups.find((g) => g.ids.includes(id));
  return card && group ? { card, group } : null;
}
function bodyVerdict(v, id) {
  const p = el("p", { class: "rw-body" });
  // One line: which way real-world figures would move the cost, or the verdict where there's no direction to show.
  const says = el("span", { class: "rc-badge" });
  if (v.card.arrow) says.append(el("span", { class: "rc-arrow-mark", "aria-hidden": "true" }, RW_ARROW[v.card.verdict]), document.createTextNode(` ${v.card.arrow}`));
  else says.textContent = v.card.verdict_label;
  p.append(el("span", { class: "rw-k" }, "Against the real world"), says);
  p.append(el("a", { href: `reality-check.html#rc-${id}` }, "See the record"));
  return p;
}

// 2b. One ranked chart: a row per assumption, ordered as the reality-check page ranks them (how far going
// by what has actually happened moves the cost), the detail behind a tap. Each row draws two things on one
// scale, in per cent of CSIRO's cost: the real-world bar (coloured), and every setting we tested (grey).
// Results that aren't like for like (flagged in the content file) are drawn hatched, named on the bar,
// and left out of the grey range.
const BASIS_TAG = { record_range: "in line", gencost_range: "a forecast" };
function pctText(v) {
  const r = Number(v.toFixed(1));
  return r === 0 ? "no change" : `${r > 0 ? "+" : "\u2212"}${fmt(Math.abs(r), 1)}%`;
}
function rankOrder(data) {
  const rw = data.reality;
  const byId = Object.fromEntries(data.assumptions.map((a) => [a.id, a]));
  if (!rw) return [{ key: "main", ids: effectRows(data).map((r) => r.a.id) }];
  const seen = new Set();
  const secs = rw.sections.map((sec) => ({ key: sec.key, title: sec.title, note: sec.note, ids: sec.ids.filter((i) => byId[i] && !seen.has(i) && seen.add(i)) }));
  const rest = data.assumptions.map((a) => a.id).filter((i) => !seen.has(i));
  if (rest.length) secs.push({ key: "rest", title: "", ids: rest });
  return secs.filter((sec) => sec.ids.length);
}
function testRange(r, base) {
  const like = r.checked.filter((c) => !c.flag).map((c) => c.change_pct);
  const unlike = r.checked.filter((c) => c.flag).map((c) => c.change_pct);
  return { lo: Math.min(0, ...like), hi: Math.max(0, ...like), unlike };
}
function drawCards(data) {
  const box = document.getElementById("cards");
  box.textContent = "";
  const groups = data.mix_groups.map((g) => g.name);
  const rows = Object.fromEntries(effectRows(data).map((r) => [r.a.id, r]));
  const base = data.base.average_cost;
  const narrow = window.innerWidth < 600;
  box.dataset.narrow = narrow ? "1" : "0";
  // One scale for every row: wide enough for the largest real-world bar and the largest like-for-like test,
  // capped so the main story's bars stay readable; a grey range past the cap ends in an arrow and its number.
  const rwCards = data.reality ? Object.fromEntries(data.reality.cards.map((c) => [c.id, c])) : {};
  const vals = [];
  Object.values(rows).forEach((r) => {
    const t = testRange(r, base);
    vals.push(Math.abs(t.lo), Math.abs(t.hi), ...t.unlike.map(Math.abs));
    const c = rwCards[r.a.id];
    if (c && c.size.low_pct != null) vals.push(Math.abs(c.size.low_pct), Math.abs(c.size.high_pct));
  });
  const ext = Math.min(22, Math.max(4, ...vals)) * 1.04;
  const pos = (v) => (Math.max(-ext, Math.min(ext, v)) + ext) / (2 * ext) * 100;
  box.before(progress(Object.values(rows)));
  const head = el("div", { class: "rrow rhead", "aria-hidden": "true" });
  const ht = el("span", { class: "rtrack" });
  ht.append(el("span", { class: "dir left" }, "\u2190 cheaper"), el("span", { class: "dir mid" }, `$${fmt(base, 1)}`), el("span", { class: "dir right" }, "dearer \u2192"));
  head.append(ht);
  box.append(head);
  const tableRows = [];
  rankOrder(data).forEach((sec) => {
    if (sec.key !== "main" && sec.title) {
      const gh = el("div", { class: "rgroup" });
      gh.append(el("p", { class: "rgroup-h" }, sec.title));
      if (sec.note && sec.key !== "small") gh.append(el("p", { class: "rgroup-note" }, sec.note));
      box.append(gh);
    }
    sec.ids.forEach((id) => {
      const r = rows[id];
      const a = r.a;
      const rc = rwCards[id];
      const card = el("details", { class: "card rcard", id: `a-${a.id}` });
      const sum = el("summary", { class: "rrow" });
      const line = el("span", { class: "rline" });
      line.append(el("span", { class: "card-title" }, a.short_title || a.title));
      const val = el("span", { class: "rval" });
      if (rc) {
        val.append(document.createTextNode(rc.size_text === "not yet compared" ? "not yet compared" : rc.size_text));
        if (BASIS_TAG[rc.size.basis] && rc.size_text !== "no change" && rc.size.low_pct != null) val.append(el("span", { class: "rtag" }, ` ${BASIS_TAG[rc.size.basis]}`));
      } else if (!r.checked.length) {
        val.append(document.createTextNode(CONF[r.status].toLowerCase()));
      }
      line.append(val);
      sum.append(line);
      const track = el("span", { class: "rtrack" });
      const t = testRange(r, base);
      const bar = (lo, hi, cls) => {
        const b = el("span", { class: cls });
        b.style.left = `${pos(lo)}%`;
        b.style.width = `${Math.max(0.6, pos(hi) - pos(lo))}%`;
        track.append(b);
        return b;
      };
      if (r.checked.length) {
        bar(t.lo, t.hi, "rtests");
        [[t.lo, "left"], [t.hi, "right"]].forEach(([v, side]) => {
          if (Math.abs(v) <= ext) return;
          const lab = el("span", { class: `rclip ${side}` }, `${side === "left" ? "\u2190 " : ""}${pctText(v)}${side === "right" ? " \u2192" : ""}`);
          track.append(lab);
        });
        if (t.unlike.length) {
          const ulo = Math.min(...t.unlike), uhi = Math.max(...t.unlike);
          const from = ulo < t.lo ? ulo : t.hi, to = ulo < t.lo ? t.lo : uhi;
          const nb = bar(from, to, "rnlfl");
          nb.append(el("span", { class: "rnlfl-t" }, "not like for like"));
        }
      }
      if (rc && rc.size.low_pct != null) {
        rwPieces(rc).forEach((pc) => bar(pc.a, pc.b, `rrw ${pc.side}${pc.pale ? " pale" : ""}`));
      }
      sum.append(track);
      card.append(sum);
      const outer = el("div", { class: "card-body" });
      const sceneBox = el("div", { class: "scene-box" });
      const body = el("div", { class: "card-text" });
      outer.append(sceneBox, body);
      card.addEventListener("toggle", () => { if (card.open && typeof drawScene === "function") drawScene(a.id, sceneBox); });
      body.append(el("p", { class: "card-head" }, a.title));
      body.append(el("p", {}, `CSIRO: ${a.csiro}`));
      if (a.note) {  // something a visitor needs before the results, with its sources
        const p = el("p", {}, `${a.note.text} (`);
        a.note.sources.forEach((s, i) => p.append(i ? "; " : "", el("a", { href: s.link, rel: "noopener" }, s.name)));
        p.append(")");
        body.append(p);
      }
      const rw = realWorld(data, a.id);
      if (rw) body.append(bodyVerdict(rw, a.id));
      r.checked.forEach((c) => body.append(caseResult(c, groups, a.lead, base)));
      const more = el("details", { class: "more" });
      more.append(el("summary", {}, "More"));
      if (a.detail) more.append(el("p", {}, a.detail));
      if (a.why_it_matters) more.append(el("p", {}, a.why_it_matters));
      const ul = el("ul", { class: "cases" });
      a.cases.forEach((c) => {
        const li = el("li", {}, c.label + " ");
        li.append(badge(c.confidence));
        // A case without a result says why, under its line.
        if (c.confidence !== "checked" && c.note) li.append(el("span", { class: "case-why" }, c.note));
        ul.append(li);
      });
      more.append(ul);
      body.append(more);
      card.append(outer);
      box.append(card);
      tableRows.push([a.short_title || a.title, rc ? rc.size_text : "", r.checked.length ? (pctText(t.lo) === pctText(t.hi) ? pctText(t.lo) : `${pctText(t.lo)} to ${pctText(t.hi)}`) : CONF[r.status].toLowerCase(),
        t.unlike.length ? t.unlike.map(pctText).join(", ") : ""]);
    });
  });
  box.append(el("p", { class: "tnote" }, "Bars are in per cent of CSIRO's cost."
    + (data.reality && data.reality.cards.some((c) => (c.size.about_ends || []).length) ? " A dashed end is an estimate until a run backs it." : "")));
  box.append(tableView("Show as a table", ["Assumption", "Going by what has happened", "Our tests, lowest to highest", "Not like for like"], tableRows));
}
function fitLabels(box) {
  box.querySelectorAll(".track .tval").forEach((lab) => {
    const z = Number(lab.dataset.zero), up = lab.classList.contains("up");
    // Back to the bar's own end first, then flip if it runs past the edge at this width.
    if (lab.dataset.home) { lab.setAttribute("style", lab.dataset.home); } else { lab.dataset.home = lab.getAttribute("style"); }
    const tr = lab.parentElement.getBoundingClientRect(), b = lab.getBoundingClientRect();
    if (up && b.right > tr.right + 1) {
      lab.style.left = ""; lab.style.right = `calc(${100 - z}% + 6px)`;
    } else if (!up && b.left < tr.left - 1) {
      lab.style.right = ""; lab.style.left = `calc(${z}% + 6px)`;
    }
  });
}
// One tested case: its result, how the mix moves, what it was meant to do beside what it changed,
// and which test and model versions produced it.
const EXPECT = { up: "cost goes up", down: "cost goes down", either: "cost could go either way" };
function caseResult(c, groups, lead, base) {
  const box = el("div", { class: "case" });
  const p = el("p", { class: "result" });
  const m = c.annual_change_m != null ? Math.abs(c.annual_change_m) : null;
  const yr = m == null ? "" : Math.round(m) === 0 ? ", with no change to speak of in the annual cost"
    : `, about $${m < 950 ? `${fmt(m, 0)} million` : `${fmt(m / 1000, 1)} billion`} a year ${c.annual_change_m < 0 ? "less" : "more"}`;
  if (lead === "per_mwh") {
    // Cost per MWh first, and the change against what the case is measured from (C14).
    p.append(el("strong", {}, `$${fmt(c.average_cost_from_published, 1)} per MWh`));
    const t = c.on_top_of;
    const against = t
      ? `${signed(c.change_pct_vs_reference, 1)}% from ${t.label}, $${fmt(t.average_cost_from_published, 1)}`
      : `${signed(c.change_pct, 1)}% from CSIRO's $${fmt(base, 1)}`;
    p.append(document.createTextNode(` (${against}): ${c.label}${yr}.`));
    box.append(p);
    if (c.note) box.append(el("p", { class: "case-note" }, c.note));
    return caseDetails(box, c, groups);
  }
  if (c.flag) box.append(el("p", { class: "flag" }, "Not like for like"));
  const nil = Number(c.change_pct.toFixed(1)) === 0;
  p.append(el("strong", {}, nil ? "No change" : `${signed(c.change_pct, 1)}%`));
  if (c.on_top_of) {
    const t = c.on_top_of;
    p.append(document.createTextNode(` ${c.label}, on top of ${t.label} (${signed(t.change_pct, 1)}%): ` +
      `$${fmt(c.average_cost_from_published, 1)} per MWh in all, against $${fmt(t.average_cost_from_published, 1)} from ${t.label} alone${yr}.`));
  } else {
    p.append(document.createTextNode(` ${c.short || c.label}: $${fmt(c.average_cost_from_published, 1)} per MWh${nil ? "" : yr}`));
  }
  box.append(p);
  // A hand-written note on what the result does and doesn't mean sits right under it.
  if (c.note) box.append(el("p", { class: "case-note" }, c.note));
  return caseDetails(box, c, groups);
}
// The rest of a case's result: the mix, what it was meant to do beside what it changed, and versions.
function caseDetails(box, c, groups) {
  // Mix: only shifts bigger than the gap two solvers can show on the same case are stated.
  const moves = c.mix_moves || [];
  if (moves.length) {
    const words = moves.slice(0, 3).map(([g], i) =>
      `${i ? g.toLowerCase() : g} ${fmt(c.base_mix_share_pct[g], 0)}% \u2192 ${fmt(c.mix_share_pct[g], 0)}%`).filter((w, i) => {
      const [g] = moves[i];
      return Math.round(c.base_mix_share_pct[g]) !== Math.round(c.mix_share_pct[g]);
    });
    box.append(el("p", { class: "mixline" }, words.length ? `Share of electricity: ${words.join(", ")}.` : "The mix barely moves."));
    if (words.length) {
      const W = 360, L = 72, bh = 12;
      const s = svg("svg", { viewBox: `0 -4 ${W} ${bh * 2 + 14}`, class: "minimix", role: "img", "aria-label": "Mix before and after" });
      s.append(svg("text", { x: 0, y: bh - 1, class: "mm-label" }, c.on_top_of ? "Before" : "CSIRO"), svg("text", { x: 0, y: bh * 2 + 5, class: "mm-label" }, "Changed"));
      mixBar(s, c.base_mix_share_pct, groups, L, 0, W - L, bh, { name: "before" });
      mixBar(s, c.mix_share_pct, groups, L, bh + 6, W - L, bh, { name: "after" });
      box.append(s);
    }
  } else if (c.mix_share_pct) {
    box.append(el("p", { class: "mixline" }, "The mix barely moves."));
  }
  // The test's intent, in plain words, stays in view; what changed inside the model and which test and
  // model versions produced the result sit behind "Technical details", closed by default.
  if (c.intent) {
    const p2 = el("p", { class: "intent" });
    // A card measured on top of another case says which way its own change can push the cost there.
    const expected = c.on_top_of && c.expected_on_top
      ? `Expected, on top of ${c.on_top_of.short || c.on_top_of.label}: ${EXPECT[c.expected_on_top]}.`
      : `Expected: ${EXPECT[c.intent.expected_cost]}.`;
    p2.append(el("span", { class: "ir-h" }, "Meant to "), document.createTextNode(`${c.intent.label} `),
      el("span", { class: "muted" }, expected));
    box.append(p2);
  }
  if (c.change_record || c.trace) {
    const tech = el("details", { class: "more tech" });
    tech.append(el("summary", {}, "Technical details"));
    if (c.change_record) {
      tech.append(el("p", { class: "ir-h" }, "What changed in the model"));
      const ul = el("ul");
      c.change_record.items.forEach((i) => ul.append(el("li", {}, i.text)));
      tech.append(ul);
      if (c.change_record.model_plain && c.change_record.model_plain.length) {
        tech.append(el("p", { class: "ir-h" }, "From the built model"));
        const ml = el("ul");
        c.change_record.model_plain.forEach((t) => ml.append(el("li", {}, t)));
        tech.append(ml);
      }
      if (c.change_record.structural) tech.append(el("p", { class: "muted" }, "A change to how the model is built, not only to its numbers."));
    }
    if (c.trace) {
      const t = c.trace;
      const bits = [`Test ${t.test_id}`];
      const short = (v) => (/^[0-9a-f]{12,}$/.test(v) ? v.slice(0, 7) : v);
      if (t.test_file_version) bits.push(`test file ${short(t.test_file_version)}`);
      if (t.model_version) bits.push(`model ${short(t.model_version)}`);
      tech.append(el("p", { class: "trace" }, bits.join(" \u00b7 ")));
    }
    box.append(tech);
  }
  return box;
}

// 0. The answer, at the top: CSIRO's figure, the figure with what has actually happened swapped in, and the
// two biggest single swings from the reality check's ranking.
function swingText(c) {
  const lo = c.size.low_pct, hi = c.size.high_pct;
  const name = lowerFirst(c.title);
  if (lo >= 0 && hi > 0) return `${name}, up to ${fmt(Math.abs(hi), 1)}% dearer`;
  if (hi <= 0 && lo < 0) return `${name}, up to ${fmt(Math.abs(lo), 1)}% cheaper`;
  return `${name}, ${pctText(lo)} to ${pctText(hi)}`;
}
function drawCombined(data) {
  const cm = data.site.what_matters && data.site.what_matters.combined;
  const v = document.getElementById("answer-rw-v"), unit = document.getElementById("answer-rw-unit");
  if (!cm || !v) return;
  const res = data.combined || { status: "being_worked_out" };
  v.textContent = "";
  const why = document.getElementById("combined-why");
  if (res.status === "worked_out") {
    v.append(el("strong", {}, `$${fmt(res.average_cost, 1)}`));
    unit.textContent = `${cm.where}.${res.middle ? ` ${res.middle}` : ""}`;  // the middle year's: once its run has passed
    why.textContent = res.why;
    why.hidden = false;
  } else {
    v.append(document.createTextNode(cm.pending));
    why.hidden = true;
  }
  document.getElementById("combined-what").textContent = res.what || "";
  const ul = document.getElementById("combined-inc");
  ul.textContent = "";
  cm.included.forEach((t) => ul.append(el("li", {}, t)));
  const w = document.getElementById("combined-weather");
  w.textContent = res.weather || "";
  w.hidden = !res.weather;
  const rw = data.reality;
  const sw = document.getElementById("answer-swings");
  if (rw && sw) {
    const main = rw.sections.find((x) => x.key === "main");
    const byId = Object.fromEntries(rw.cards.map((c) => [c.id, c]));
    const top = (main ? main.ids : []).map((i) => byId[i]).filter((c) => c && c.size.low_pct != null).slice(0, 2);
    if (top.length) {
      sw.textContent = "";
      sw.append(el("span", { class: "answer-k" }, "Biggest swings from real-world figures, without nuclear"), document.createTextNode(` ${top.map(swingText).join("; ")}.`));
      sw.hidden = false;
    }
  }
}
// One bar per assumption, from CSIRO's cost (0) to the furthest effect, as a share of the 70% grid's cost.
// An end that is a slider estimate (labelled "about" on the reality page) is drawn dashed.
function rwPieces(c) {
  const lo = c.size.low_pct, hi = c.size.high_pct, est = c.size.about_ends || [];
  const pub = [];
  if (!est.includes("low")) pub.push(lo);
  if (!est.includes("high")) pub.push(hi);
  const fmin = Math.min(0, lo, hi), fmax = Math.max(0, lo, hi);
  const smin = Math.min(0, ...pub), smax = Math.max(0, ...pub);
  const cuts = [...new Set([fmin, smin, 0, smax, fmax])].sort((a, b) => a - b);
  const out = [];
  for (let k = 0; k + 1 < cuts.length; k++) {
    const a = cuts[k], b = cuts[k + 1];
    if (b - a <= 0) continue;
    out.push({ a, b, side: b <= 0 ? "down" : "up", pale: a < smin || b > smax });
  }
  return out;
}

// Open the assumption a link points at.
function openFromHash() {
  const m = /^#a-(\w+)$/.exec(location.hash);
  const d = m && document.getElementById(`a-${m[1]}`);
  if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView({ block: "start" }); }
}

// 3a. Cost against renewable share.
function drawCurve(fig, data) {
  const pts = data.curve.points;
  const sc = data.scenarios;
  const W = width(fig), H = Math.round(Math.min(340, Math.max(240, W * 0.62))), L = 54, R = 22, T = 34, B = 46;
  const ys = sc.map((s) => s.average_cost).concat(pts.map((p) => p[1]));
  const yMin = Math.floor((Math.min(...ys) - 4) / 10) * 10, yMax = Math.ceil((Math.max(...ys) + 2) / 10) * 10;
  const sx = (v) => L + v / 100 * (W - L - R);
  const sy = (v) => T + (yMax - v) / (yMax - yMin) * (H - T - B);
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": "Average 2050 cost by renewable share: " + sc.map((p) => `${p.renewable_share}%: ${fmt(p.average_cost, 1)}`).join(", ") });
  for (let v = yMin; v <= yMax; v += 10) {
    s.append(svg("line", { x1: L, x2: W - R, y1: sy(v), y2: sy(v), class: "gridline" }));
    const g = svg("g", { class: "tick" });
    g.append(svg("text", { x: L - 8, y: sy(v) + 4, "text-anchor": "end" }, `$${fmt(v, 0)}`));
    s.append(g);
  }
  for (let v = 0; v <= 100; v += W < 520 ? 25 : 10) {
    const g = svg("g", { class: "tick" });
    g.append(svg("text", { x: sx(v), y: H - B + 20, "text-anchor": "middle" }, `${v}%`));
    s.append(g);
  }
  s.append(svg("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, class: "axis" }));
  s.append(svg("text", { x: (L + W - R) / 2, y: H - 4, "text-anchor": "middle", class: "secondary" }, "Renewable share"));
  s.append(svg("text", { x: 0, y: 15, class: "secondary" }, "Cost per MWh"));
  const d = pts.map((p, i) => `${i ? "L" : "M"}${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join("");
  s.append(svg("path", { d, fill: "none", stroke: cssVar("--text-secondary"), "stroke-width": 2, "stroke-dasharray": "5 4" }));
  const base = data.base;
  sc.forEach((p) => {
    const isBase = p.id === base.id;
    s.append(svg("circle", { cx: sx(p.renewable_share), cy: sy(p.average_cost), r: isBase ? 7 : 5,
      fill: isBase ? cssVar("--brand") : cssVar("--surface-1"), stroke: isBase ? cssVar("--brand") : cssVar("--accent"), "stroke-width": 2 }));
  });
  s.append(svg("text", { x: sx(base.renewable_share), y: sy(base.average_cost) + 24, "text-anchor": "middle", "font-weight": 600 },
    `${base.renewable_share}%: $${fmt(base.average_cost, 1)}`));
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
    tip.show(e, pub[share]
      ? [`${share}% renewable`, `$${fmt(pub[share].average_cost, 1)} per MWh`, "CSIRO's figure"]
      : [`${share}% renewable`, `About $${fmt(p[1], 1)} per MWh`, "Estimate"]);
  });
  hit.addEventListener("mouseleave", () => { tip.hide(); cross.setAttribute("visibility", "hidden"); });
  s.append(hit);
  fig.append(s);
  const lg = el("ul", { class: "legend" });
  const l1 = el("li"); l1.append(el("span", { class: "swatch", style: "background:var(--accent);border-radius:50%" }), document.createTextNode("CSIRO's figures"));
  const l2 = el("li"); l2.append(el("span", { class: "swatch", style: "background:none;border-top:2px dashed var(--text-secondary);border-radius:0;height:0;width:18px" }), document.createTextNode("Our estimate in between"));
  lg.append(l1, l2);
  fig.append(lg);
  document.getElementById("curve-caption").textContent =
    `Left: average 2050 cost of each of CSIRO's thirteen mixes, in 2026 dollars. The dashed line is our estimate in between, ` +
    `usually within ${fmt(acc.mean_pct, 1)}% (${fmt(acc.max_pct, 1)}% at worst when we tested it).`;
}

// 3b. Small mix bars: where each of CSIRO's mixes gets its electricity.
function drawMixes(fig, data) {
  const groups = data.mix_groups.map((g) => g.name);
  const sc = data.scenarios;
  const W = width(fig), labelW = 42, costW = 56, rowH = 20, gap = 4, T = 22;
  const H = T + sc.length * (rowH + gap);
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Generation mix of each of CSIRO's thirteen mixes" });
  s.append(svg("text", { x: 0, y: 15, class: "secondary" }, "Renewable"));
  s.append(svg("text", { x: W, y: 15, class: "secondary", "text-anchor": "end" }, "Cost"));
  sc.forEach((p, i) => {
    const y = T + i * (rowH + gap), isBase = p.id === data.base.id;
    s.append(svg("text", { x: 0, y: y + rowH / 2 + 4, "font-weight": isBase ? 600 : 400, class: isBase ? "" : "secondary" }, `${p.renewable_share}%`));
    mixBar(s, p.mix_gwh, groups, labelW, y, W - labelW - costW, rowH, { name: mixName(p) });
    s.append(svg("text", { x: W, y: y + rowH / 2 + 4, "text-anchor": "end", "font-weight": isBase ? 600 : 400, class: isBase ? "" : "secondary" }, `$${fmt(p.average_cost, 0)}`));
    if (isBase) s.append(svg("rect", { x: labelW - 3, y: y - 2, width: W - labelW - costW + 6, height: rowH + 4, fill: "none", stroke: cssVar("--brand"), "stroke-width": 1.5, rx: 4 }));
  });
  fig.append(s);
  fig.append(legend(groups));
  fig.append(tableView("Show as a table", ["Mix", "$ per MWh", "Total, $ billion a year", "Emissions, million tonnes"].concat(groups),
    sc.map((p) => { const sh = shares(p.mix_gwh, groups); return [mixName(p), fmt(p.average_cost, 1), fmt(p.annual_cost_m / 1000, 1), fmt(p.emissions_mt, 1)].concat(groups.map((g) => `${fmt(sh[g], 0)}%`)); })));
}

function render(data) {
  const site = data.site;
  fill("base-label", data.base.label);
  fill("base-cost", `$${fmt(data.base.average_cost, 1)}`);
  fill("base-annual", `$${fmt(data.base.annual_cost_m / 1000, 1)} billion`);
  fill("base-cents", `${fmt(data.base.average_cost / 10, 1)} cents`);  // $ per MWh / 10 = cents per kWh
  fill("base-why", data.base.why + " " + data.base.reproduced.statement);
  fill("ren97-cost", `$${fmt(data.scenarios.find((s) => s.id === "Ren97").average_cost, 1)}`);
  const br = document.createDocumentFragment();
  br.append(badge("published"), document.createTextNode(" "), badge("reproduced"));
  document.querySelectorAll('[data-fill="base-confidence"]').forEach((n) => { n.textContent = ""; n.append(br.cloneNode(true)); });
  // The key lists a level only while some assumption is at it.
  const level = (a) => ((a.cases || []).some((c) => c.confidence === "checked") ? "checked" : a.being_checked ? "being_checked" : "not_tested");
  for (const li of document.querySelectorAll("li[data-level]")) li.hidden = !data.assumptions.some((a) => level(a) === li.dataset.level || (li.dataset.level === "being_checked" && a.being_checked));
  if (site.notice) { const n = document.getElementById("notice"); n.textContent = site.notice; n.hidden = false; }
  // The name in the shared header is written by scripts/shared_chrome.py; nothing to fill in here.
  document.getElementById("repo-link").href = site.repository;
  document.querySelectorAll(".repo-link").forEach((a) => { a.href = site.repository; });
  drawCombined(data);
  drawCards(data);
  drawCharts(data);
  openFromHash();
  // Arriving from another page at a section (such as the menu's About link): the browser
  // jumped there before the results were drawn above it, so go there again now that they are.
  const target = location.hash.length > 1 && !location.hash.startsWith("#a-") && document.getElementById(location.hash.slice(1));
  if (target) target.scrollIntoView({ block: "start", behavior: "instant" });
  window.addEventListener("hashchange", openFromHash);
  let lastW = window.innerWidth, timer = 0;
  window.addEventListener("resize", () => {
    if (window.innerWidth === lastW) return;
    lastW = window.innerWidth;
    clearTimeout(timer);
    timer = setTimeout(() => {
      drawCharts(data);
      const cards = document.getElementById("cards");
      if ((window.innerWidth < 600 ? "1" : "0") !== cards.dataset.narrow) {
        const open = [...cards.querySelectorAll("details.card[open]")].map((d) => d.id);
        document.querySelectorAll(".progress-line").forEach((n) => n.remove());
        drawCards(data);
        open.forEach((id) => { const d = document.getElementById(id); if (d) d.open = true; });
      }
      fitLabels(cards);
    }, 150);
  });
  // Show the jump bar once the header has scrolled away.
  const jump = document.getElementById("jump"), header = document.getElementById("top");
  if (jump && header && "IntersectionObserver" in window) {
    new IntersectionObserver(([e]) => jump.classList.toggle("shown", !e.isIntersecting), { threshold: 0 }).observe(header);
  } else if (jump) jump.classList.add("shown");
}
function drawCharts(data) {
  const figs = [["mix-chart", drawMix], ["curve-chart", drawCurve], ["mixes-chart", drawMixes]];
  figs.forEach(([id, draw]) => {
    const f = document.getElementById(id);
    if (!f) return;
    // A chart inside a closed fold is drawn when it opens, at the width it then has.
    const fold = f.closest("details");
    if (fold && !fold.open) {
      if (!fold.dataset.drawOnOpen) {
        fold.dataset.drawOnOpen = "1";
        fold.addEventListener("toggle", () => { if (fold.open) drawCharts(data); });
      }
      return;
    }
    const open = [...f.querySelectorAll("details")].map((d) => d.open);
    f.textContent = "";
    draw(f, data);
    f.querySelectorAll("details").forEach((d, i) => { d.open = !!open[i]; });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  tip.node = document.getElementById("tooltip");
  const reality = fetch("data/reality.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  fetch("data/site.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
    .then((data) => reality.then((rw) => { data.reality = rw; render(data); }))
    .catch((e) => {
      const m = el("p", { class: "notice" }, `The results could not be loaded (${e.message}). Try reloading the page.`);
      document.querySelector("main").prepend(m);
    });
});
