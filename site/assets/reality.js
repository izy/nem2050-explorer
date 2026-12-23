// Reality-check page: draws the page from data/reality.json (built by scripts/build_reality.py).
// Every verdict looks the same whichever way it leans; only checked results carry numbers.
"use strict";

const nf = (d) => new Intl.NumberFormat("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmt = (x, d = 1) => nf(d).format(x);
function signed(x, d = 1) {
  const r = Number(x.toFixed(d));
  if (r === 0) return fmt(0, d);
  return (r > 0 ? "+" : "−") + fmt(Math.abs(r), d);
}
function el(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v; else e.setAttribute(k, v);
  }
  if (text !== undefined) e.textContent = text;
  return e;
}
// Which way going by the record would move the cost: the same arrow style for both directions.
const ARROW = { looks_lower: "↑", looks_higher: "↓" };

function yearly(m) {
  if (m == null) return "";
  const a = Math.abs(m);
  const amt = a < 950 ? `$${fmt(a, 0)} million` : `$${fmt(a / 1000, 1)} billion`;
  return m === 0 ? "" : `, about ${amt} a year ${m < 0 ? "less" : "more"}`;
}
function nearestItem(n) {
  const li = el("li", { title: n.full_label });
  if (n.status !== "checked") {
    li.append(el("span", {}, `${n.label}: `), el("span", { class: "muted" }, "not run yet"));
    return li;
  }
  li.append(el("span", {}, `${n.label}: `), el("strong", {}, `${signed(n.change_pct, 1)}%`));
  const tail = n.on_top_of
    ? ` on top of ${n.on_top_of.label} (${signed(n.on_top_of.change_pct, 1)}%)${yearly(n.annual_change_m)}`
    : yearly(n.annual_change_m);
  if (tail) li.append(document.createTextNode(tail));
  return li;
}
function verdictLine(c) {
  const p = el("p", { class: "rc-verdict" });
  // One line: which way real-world figures would move the cost, or the verdict where there's no direction to show.
  const says = el("span", { class: "rc-badge" });
  if (c.arrow) says.append(el("span", { class: "rc-arrow-mark", "aria-hidden": "true" }, ARROW[c.verdict]), document.createTextNode(` ${c.arrow}`));
  else says.textContent = c.verdict_label;
  p.append(says);
  return p;
}
// One card per assumption: its title, number and verdict in view, everything else behind a tap.
function card(c) {
  const det = el("details", { class: "rc-card", id: `rc-${c.id}` });
  const sum = el("summary", { class: "rc-sum" });
  const h = el("h4", { class: "rc-card-h" }, `${c.heading} `);
  const sz = el("span", { class: "rc-size-wrap" });
  sz.append(el("span", { class: "rc-size" }, c.size_text));
  if (c.size.basis !== "not_measured") sz.append(el("span", { class: "rc-basis" }, ` ${c.basis_text}`));
  h.append(sz);
  sum.append(h, verdictLine(c));
  det.append(sum);
  const art = el("div", { class: "rc-body" });
  det.append(art);
  const cs = el("p", { class: "rc-line" });
  cs.append(el("span", { class: "rc-k" }, "CSIRO"), document.createTextNode(c.csiro));
  art.append(cs);
  if (c.note) {
    const p = el("p", { class: "rc-line" }, `${c.note.text} `);
    const src = el("span", { class: "rc-src" }, "Sources: ");
    c.note.sources.forEach((s, i) => src.append(i ? "; " : "", el("a", { href: s.link, rel: "noopener" }, s.name)));
    p.append(src);
    art.append(p);
  }
  const rec = el("p", { class: "rc-line" });
  rec.append(el("span", { class: "rc-k" }, "The record"), document.createTextNode(`${c.record} `));
  const src = el("span", { class: "rc-src" }, c.sources.length > 1 ? "Sources: " : "Source: ");
  c.sources.forEach((s, i) => {
    if (i) src.append(document.createTextNode("; "));
    src.append(el("a", { href: s.link, rel: "noopener" }, s.name));
  });
  rec.append(src);
  art.append(rec);
  const back = el("p", { class: "rc-back" });
  back.append(el("a", { href: `./#a-${c.id}` }, "See the results for this assumption"));
  // The workings (record costs restated in 2026 money, and the runs closest to the record) sit behind one tap.
  const work = el("details", { class: "more rc-work" });
  work.append(el("summary", {}, "Show the workings"));
  if (c.money && c.money.length) {
    // Every record cost in 2026 money beside the figure as published (CSIRO's figures are in 2026 dollars).
    const box = el("div", { class: "rc-money" });
    box.append(el("p", { class: "rc-k" }, "In 2026 money"));
    const ul = el("ul");
    c.money.forEach((m) => {
      const li = el("li");
      li.append(el("span", {}, `${m.label}: `), el("strong", {}, m.now));
      li.append(el("span", { class: "muted" }, ` (${m.then ? `${m.then}; ` : ""}${m.how})`));
      ul.append(li);
    });
    box.append(ul);
    work.append(box);
  }
  if (c.nearest.length) {
    const box = el("div", { class: "rc-near" });
    box.append(el("p", { class: "rc-k" }, "Closest to the record"));
    if (c.nearest_note) box.append(el("p", { class: "muted rc-note" }, c.nearest_note));
    const ul = el("ul");
    c.nearest.forEach((n) => ul.append(nearestItem(n)));
    box.append(ul);
    work.append(box);
  }
  if (work.children.length > 1) art.append(work);
  art.append(back);
  return det;
}
// Open the card a link points at (the front page's rows and this page's glance list link here).
function openFromHash() {
  const m = /^#rc-(\w+)$/.exec(location.hash);
  const d = m && document.getElementById(`rc-${m[1]}`);
  if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView({ block: "start" }); }
}
function glance(data) {
  const box = document.getElementById("rc-groups");
  box.textContent = "";
  const byId = Object.fromEntries(data.cards.map((c) => [c.id, c]));
  data.groups.filter((g) => g.ids.length).forEach((g) => {
    const col = el("div", { class: "rc-group" });
    col.append(el("h3", {}, `${g.title} (${g.ids.length})`));
    const ul = el("ul");
    g.ids.forEach((id) => {
      const c = byId[id];
      const li = el("li");
      const a = el("a", { href: `#rc-${id}` }, c.title);
      li.append(a, el("span", { class: "muted rc-glance-size" }, ` ${c.size_text}`));
      if (c.arrow && ARROW[c.verdict]) li.append(el("span", { class: "rc-arrow-mark", title: c.arrow, "aria-label": c.arrow }, ` ${ARROW[c.verdict]}`));
      ul.append(li);
    });
    col.append(ul);
    box.append(col);
  });
}
async function main() {
  const res = await fetch("data/reality.json", { cache: "no-cache" });
  const data = await res.json();
  document.querySelectorAll('[data-fill="base"]').forEach((n) => {
    n.textContent = `$${fmt(data.base.average_cost, 1)} per MWh, about $${fmt(data.base.annual_cost_m / 1000, 1)} billion a year`;
  });
  glance(data);
  const box = document.getElementById("rc-cards");
  box.textContent = "";
  const byId = Object.fromEntries(data.cards.map((c) => [c.id, c]));
  data.sections.forEach((sec) => {
    if (!sec.ids.length) return;
    const part = el("div", { class: "rc-section", id: `rc-sec-${sec.key}` });
    part.append(el("h3", {}, sec.title), el("p", { class: "muted rc-sec-note" }, sec.note));
    sec.ids.forEach((id) => part.append(card(byId[id])));
    box.append(part);
  });
  openFromHash();
  window.addEventListener("hashchange", openFromHash);
}
main().catch(() => {
  const box = document.getElementById("rc-cards");
  if (box) box.append(el("p", { class: "notice" }, "The data didn't load. Please try again."));
});
