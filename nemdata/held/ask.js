// The question box (/ask): six fixed questions, answered in the visitor's browser by ask-core.js from the
// ready-made tables under /data/ask/. The question and its settings are kept in the address after "#", so an
// answer can be shared; nothing a visitor picks is sent anywhere else. No other site is contacted.
(() => {
  "use strict";
  const A = window.AskCore;
  const $ = (id) => document.getElementById(id);
  const tidy = (s) => (window.NameCase ? window.NameCase.station(s) : s);
  const FIELDS = {
    price: ["region", "pkind", "period"],
    when: ["region", "source", "dir", "pct", "base", "pkind", "period"],
    often: ["region", "pkind", "period"],
    mix: ["region", "pkind", "period"],
    station: ["year", "sregion", "station"],
    link: ["link", "pkind", "period"],
  };
  const ALL = ["region", "source", "dir", "pct", "base", "link", "sregion", "station", "year", "pkind", "period"];
  const LINK_ORDER = ["nsw1-qld1", "n-q-mnsp1", "vic1-nsw1", "v-sa", "v-s-mnsp1", "nsw1-sa1", "t-v-mnsp1"];
  const files = new Map();
  let index = null, turn = 0;

  async function getJSON(path) {
    if (!files.has(path)) {
      files.set(path, fetch(`/data/${path}`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
    }
    return files.get(path);
  }

  function fill(sel, options, keep) {
    const want = keep !== undefined ? keep : sel.value;
    sel.replaceChildren(...options.map(([v, t]) => new Option(t, v)));
    if (options.some(([v]) => v === want)) sel.value = want;
  }

  // The months a question can cover: day files for most, price files for the average price, a link's months.
  function span(type) {
    if (type === "link") {
      const l = (index.links || {})[$("q-link").value] || {};
      return [l.first, l.last];
    }
    const r = (index.regions || {})[$("q-region").value] || {};
    const s = (type === "price" ? r.prices : r.days) || {};
    return [s.first, s.last];
  }

  function setPeriods(type, kind, value) {
    const [first, last] = span(type);
    const all = A.periods(first, last);
    if (kind) $("q-pkind").value = kind;
    const of = all.filter((p) => p.kind === $("q-pkind").value);
    fill($("q-period"), of.map((p) => [p.value, p.label]), value);
    $("f-period").hidden = $("q-pkind").value === "last12";
    return all.find((p) => p.kind === $("q-pkind").value && p.value === $("q-period").value) || of[0] || null;
  }

  async function setStations(year, region, station) {
    const f = await getJSON(`ask/stations/${year}.json`);
    const list = ((f && f.stations) || []).filter((s) => s.n > 0 && (!region || s.region === region))
      .map((s) => [s.id, tidy(s.name)]).sort((a, b) => a[1].localeCompare(b[1]));
    fill($("q-station"), list, station);
    return f;
  }

  function readHash() {
    const out = {};
    for (const part of location.hash.slice(1).split("&")) {
      const [k, v] = part.split("=");
      if (k && v !== undefined) out[decodeURIComponent(k)] = decodeURIComponent(v);
    }
    return out;
  }

  async function update(from) {
    const mine = ++turn;
    const type = $("q-type").value;
    for (const f of ALL) $(`f-${f}`).hidden = !FIELDS[type].includes(f);
    const h = from || {};
    let q = { type };
    if (type === "station") {
      if (h.year) $("q-year").value = h.year;
      if (h.sregion !== undefined) $("q-sregion").value = h.sregion;
      const f = await setStations($("q-year").value, $("q-sregion").value, h.station);
      const s = ((f && f.stations) || []).find((x) => x.id === $("q-station").value);
      q = { type, year: Number($("q-year").value), station: $("q-station").value, name: s ? tidy(s.name) : undefined };
    } else {
      if (type === "link") { if (h.link) $("q-link").value = h.link; } else if (h.region) $("q-region").value = h.region;
      const p = setPeriods(type, h.pkind, h.period);
      if (!p) { show({ ok: false, sentence: "Nothing is on hand for this yet.", rows: [] }, q); return; }
      q = { type, from: p.from, to: p.to };
      if (type === "link") q.link = $("q-link").value; else q.region = $("q-region").value;
      if (type === "when") {
        for (const k of ["source", "dir", "base"]) if (h[k]) $(`q-${k}`).value = h[k];
        if (h.pct !== undefined) $("q-pct").value = h.pct;
        const v = Math.max(0, Math.min(100, Math.round(Number($("q-pct").value) || 0)));
        Object.assign(q, { source: $("q-source").value, dir: $("q-dir").value, base: $("q-base").value, pct: v });
      }
    }
    const got = {};
    await Promise.all(A.needs(q).map(async (k) => { got[k] = await getJSON(k); }));
    if (mine !== turn) return;
    show(A.answer(q, got, index), q);
    const keep = { q: type, ...Object.fromEntries(FIELDS[type].filter((f) => f !== "pct" || type === "when").map((f) => [f, $(`q-${f}`).value])) };
    if (type !== "station" && $("q-pkind").value === "last12") delete keep.period;
    history.replaceState(null, "", "#" + Object.entries(keep).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&"));
  }

  function show(a, q) {
    $("a-sentence").textContent = a.sentence;
    $("a-rows").replaceChildren(...(a.rows || []).map(([k, v]) => {
      const tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td");
      th.scope = "row"; th.textContent = k; td.textContent = v; tr.append(th, td); return tr;
    }));
    $("a-table").hidden = !(a.rows || []).length;
    $("a-note").textContent = a.note || "";
    $("a-note").hidden = !a.note;
    const asOf = q.type === "station" ? "" : index.newest_day ? ` The newest day on hand is ${A.dayWords(index.newest_day)}.` : "";
    $("a-data").textContent = a.ok ? `From AEMO's records.${asOf} Times are NEM time (AEST, no daylight saving).` : "";
    $("a-def").textContent = a.definition || "";
    $("a-how").hidden = !a.ok;
    $("a-files").textContent = a.ok ? `Worked out from ${A.needs(q).map((k) => `/data/${k}`).join(", ")}.` : "";
    $("a-credit").textContent = a.credit || "";
    $("a-linkp").hidden = !a.link;
    if (a.link) { $("a-link").href = a.link.href; $("a-link").textContent = a.link.text; }
  }

  async function start() {
    index = await getJSON("ask/index.json");
    if (!index) throw new Error("no index");
    fill($("q-type"), Object.entries(A.TYPES));
    fill($("q-region"), Object.entries(A.REGIONS).filter(([k]) => (index.regions || {})[k]));
    fill($("q-sregion"), [["", "All regions"], ...Object.entries(A.REGION_OF).map(([id, k]) => [id, A.REGIONS[k]])]);
    fill($("q-source"), Object.entries(A.SOURCES).map(([k, [label]]) => [k, label]));
    fill($("q-link"), LINK_ORDER.filter((k) => (index.links || {})[k]).map((k) => [k, A.LINKS[k] || k]));
    fill($("q-year"), [...(index.stations || [])].sort((a, b) => b - a).map((y) => [String(y), String(y)]));
    const h = readHash();
    if (h.q && A.TYPES[h.q]) $("q-type").value = h.q;
    $("q-type").addEventListener("change", () => update());
    for (const id of ["q-region", "q-link", "q-pkind", "q-year", "q-sregion"]) $(id).addEventListener("change", () => update());
    for (const id of ["q-period", "q-source", "q-dir", "q-base", "q-station"]) $(id).addEventListener("change", () => update(id === "q-period" ? { pkind: $("q-pkind").value, period: $("q-period").value } : undefined));
    let timer = null;
    $("q-pct").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => update(), 250); });
    $("ask").addEventListener("submit", (e) => { e.preventDefault(); update(); });
    await update(h);
  }

  start().catch((e) => { $("a-sentence").textContent = "The tables couldn't be loaded. Please try again later."; console.error(e); });
})();
