// "Wholesale prices": reads the build's status, index and region-month price files from /data/
// and draws a year of one region's daily prices: the plain average of the day's 5-minute prices, the
// price weighted by demand over the 7 days to each day, and the price weighted by demand for the quarter
// so far. Nothing happens on hover: a "Day" slider and two buttons move a dashed line, and a table under
// the chart gives that day's figures in $/MWh and cents a kWh. A banner shows when the newest day is more
// than 3 days old. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const LINES = [["avg", "Plain average of the day's 5-minute prices", "#a7b0b6", "avg"],
    ["week", "Weighted by demand, 7 days to each day", "#f5b841", "week"],
    ["quarter", "Weighted by demand, quarter so far", "#338ced", "quarter"]];
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const cache = new Map();
  let index = null, region = "nsw", end = null, rows = null, sel = 0, moveLine = () => {};

  const fmtDate = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const fmtShort = (iso) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const num = (v, dp = 0) => (v == null ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const fmtTiny = (iso) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  // Cents a kWh from the $/MWh figure as shown (to the cent), so the two never round apart.
  const cents = (v) => {
    if (v == null) return "–";
    const c = Math.round(Math.round(Math.abs(v) * 100) / 10) / 100;
    return `${v < 0 && c > 0 ? "−" : ""}${c.toLocaleString("en-AU", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };
  const addDays = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  // A date typed into the address: kept only if it reads as one, and then written the usual way.
  const asDay = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(Date.parse(s + "T00:00:00Z")) ? addDays(s, 0) : null);
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
  const daysBetween = (a, b) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 864e5);
  const quarterStart = (iso) => `${iso.slice(0, 4)}-${String(Math.floor((Number(iso.slice(5, 7)) - 1) / 3) * 3 + 1).padStart(2, "0")}-01`;
  const monthsBetween = (a, b) => {
    const out = [];
    let y = Number(a.slice(0, 4)), m = Number(a.slice(5, 7));
    while (`${y}-${String(m).padStart(2, "0")}` <= b.slice(0, 7)) {
      out.push(`${y}-${String(m).padStart(2, "0")}`);
      if (++m > 12) { m = 1; y += 1; }
    }
    return out;
  };

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  // A CSV file from a header row and rows of values (a missing value stays empty), offered as a download
  // from the link with the given id. Made in the page from the figures already loaded.
  let csvUrl = null;
  function offerCsv(id, name, head, rows) {
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const text = [head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
    if (csvUrl) URL.revokeObjectURL(csvUrl);
    csvUrl = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    const a = document.getElementById(id);
    a.href = csvUrl;
    a.download = name;
  }

  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const r = await fetch(path);
    if (r.status === 404) { cache.set(path, null); return null; }
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    const j = await r.json();
    cache.set(path, j);
    return j;
  }

  // Round tick marks that include zero: the smallest step of 1, 2, 2.5 or 5 times a power of ten that needs
  // no more than `most` intervals from the step at or below the lowest value to the step above the highest.
  function ticks(lo, hi, most) {
    lo = Math.min(0, lo); hi = Math.max(hi, lo + 1e-9);
    for (let p = Math.pow(10, Math.floor(Math.log10(Math.max((hi - lo) / most, 1e-9)))); ; p *= 10) {
      for (const m of [1, 2, 2.5, 5]) {
        const step = m * p, bottom = Math.floor(lo / step + 1e-9) * step, top = (Math.floor(hi / step + 1e-9) + 1) * step;
        if (Math.round((top - bottom) / step) <= most) {
          const out = [];
          for (let t = bottom; t <= top + step / 2; t += step) out.push(Math.abs(t) < step / 1e6 ? 0 : Math.round(t * 1e6) / 1e6);
          return out;
        }
      }
    }
  }

  // Every day from a quarter before the window to its end, with the month files' figures.
  async function load(r, from, to) {
    const span = index.prices[r] || {};
    const months = monthsBetween(from, to).filter((m) => span.first && m >= span.first && m <= span.last && !(span.missing || []).includes(m));
    const files = await Promise.all(months.map((m) => getJSON(`/data/price/${r}/${m}.json`)));
    const by = new Map();
    files.forEach((f) => {
      if (!f) return;
      for (let i = 0; i < f.days; i += 1) {
        const d = addDays(f.first_day, i);
        by.set(d, { avg: f.avg5[i], hi: f.max5[i], lo: f.min5[i], w: f.weighted[i], e: f.energy[i] });
      }
    });
    return by;
  }

  // The 7-day and quarter-so-far figures: total of price times energy over total energy, complete days
  // only, from running totals so a year of days takes one pass.
  function compute(by, from, start, stop) {
    const days = [];
    for (let d = from; d <= stop; d = addDays(d, 1)) days.push(d);
    const pe = [0], e = [0], n = [0];
    for (const d of days) {
      const v = by.get(d);
      const ok = v && v.w != null && v.e;
      pe.push(pe[pe.length - 1] + (ok ? v.w * v.e : 0));
      e.push(e[e.length - 1] + (ok ? v.e : 0));
      n.push(n[n.length - 1] + (ok ? 1 : 0));
    }
    const at = new Map(days.map((d, i) => [d, i]));
    const out = [];
    days.forEach((d, i) => {
      if (d < start) return;
      const day = by.get(d) || {};
      const w0 = Math.max(0, i - 6), q0 = at.get(quarterStart(d)) ?? 0;
      const wn = n[i + 1] - n[w0], qn = n[i + 1] - n[q0];
      // pending: prices in, but not yet AEMO's native demand, so no weighted price for the day yet.
      out.push({ d, avg: day.avg ?? null, hi: day.hi ?? null, lo: day.lo ?? null, pending: day.avg != null && !(day.w != null && day.e),
        week: wn === 7 ? (pe[i + 1] - pe[w0]) / (e[i + 1] - e[w0]) : null, weekN: wn,
        quarter: qn ? (pe[i + 1] - pe[q0]) / (e[i + 1] - e[q0]) : null, quarterN: qn, quarterAll: i + 1 - q0 });
    });
    return out;
  }

  function draw() {
    const svg = $("chart");
    svg.textContent = "";
    const W = Math.max(320, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 360 : 420;
    const L = small ? 52 : 64, R = 12, T = 34, B = H - 36;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const n = rows.length;
    const x = (i) => L + (i * (W - L - R)) / Math.max(1, n - 1);
    const vals = rows.flatMap((r) => [r.avg, r.week, r.quarter]).filter((v) => v != null);
    if (!vals.length) { el("text", { x: L, y: T + 20, class: "tick" }, svg).textContent = "No complete days in this period."; return; }
    // Round ticks with zero marked; the year runs to the round step above its highest figure.
    const yt = ticks(Math.min(0, ...vals), Math.max(...vals, 1), 8), lo = yt[0], hi = yt[yt.length - 1];
    const y = (v) => B - ((v - lo) * (B - T)) / (hi - lo || 1);
    for (const t of yt) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: T - 16, class: "axis" }, svg).textContent = "Price, $/MWh";
    // A tick at the start of each month; labels every month on a wide screen, every quarter on a phone.
    rows.forEach((r, i) => {
      if (r.d.slice(8) !== "01") return;
      const m = Number(r.d.slice(5, 7));
      el("line", { x1: x(i), x2: x(i), y1: B, y2: B + 6, class: "grid" }, svg);
      if (small && (m - 1) % 3) return;
      const label = m === 1 ? r.d.slice(0, 4) : new Intl.DateTimeFormat("en-AU", { month: "short", timeZone: "UTC" }).format(new Date(r.d + "T00:00:00Z"));
      el("text", { x: x(i), y: B + 22, class: "tick", "text-anchor": "middle" }, svg).textContent = label;
    });
    for (const [k, , colour] of LINES) {
      let d = "", pen = false;
      rows.forEach((r, i) => {
        const v = r[k];
        if (v == null) { pen = false; return; }
        d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
        pen = true;
      });
      el("path", { d, class: `pline pline-${k}`, stroke: colour }, svg);
    }
    const pick = el("line", { x1: 0, x2: 0, y1: T - 6, y2: B, class: "pickline" }, svg);
    moveLine = (i) => { pick.setAttribute("x1", x(i).toFixed(1)); pick.setAttribute("x2", x(i).toFixed(1)); };
    moveLine(sel);
  }

  // The chosen day's figures: a row each, in $/MWh and cents a kWh.
  function table() {
    const v = rows[sel];
    $("price-day").textContent = fmtDate(v.d);
    $("price-region").textContent = REGIONS[region];
    const body = $("price-rows");
    body.textContent = "";
    for (const [label, val] of [["Plain average of the day's 5-minute prices", v.avg], ["Highest 5-minute price", v.hi],
      ["Lowest 5-minute price", v.lo], ["Weighted by demand, 7 days to this day", v.week], ["Weighted by demand, quarter so far", v.quarter]]) {
      const tr = document.createElement("tr"), th = document.createElement("th"), a = document.createElement("td"), b = document.createElement("td");
      th.scope = "row"; th.textContent = label;
      const wait = val == null && v.pending && label.startsWith("Weighted");
      a.className = "num mw"; a.textContent = wait ? "pending" : money(val);
      b.className = "num"; b.textContent = wait ? "" : cents(val);
      tr.append(th, a, b);
      body.appendChild(tr);
    }
    const notes = [];
    if (v.avg == null) notes.push("This day's figures aren't complete.");
    else if (v.pending) notes.push("This day's weighted price is pending: AEMO's demand figures for it come a day or two after the prices, so the weighted figures leave it out until then.");
    else if (v.week == null) notes.push("The 7-day figure needs all 7 days to be complete.");
    if (v.quarter != null && v.quarterN < v.quarterAll) notes.push(`The quarter's figure uses the ${v.quarterN} of its ${v.quarterAll} days so far with complete figures.`);
    $("price-note").textContent = notes.join(" ");
    $("price-note").hidden = !notes.length;
    // "How to read this chart", its last step: the chosen day's three lines in words.
    if (window.howto) {
      const at = (val) => (val == null ? "not drawn (figures not complete)" : `at ${money(val)}`);
      window.howto("price-howto-now", v.avg == null ? `${fmtDate(v.d)}: this day's figures aren't complete, so it has no points.`
        : `On ${fmtDate(v.d)}, the grey line is ${at(v.avg)}, the gold line ${at(v.week)} and the blue line ${at(v.quarter)} per MWh; `
          + `that day's 5-minute prices ran from ${money(v.lo)} to ${money(v.hi)}.`);
    }
  }

  function select(i) {
    sel = Math.max(0, Math.min(rows.length - 1, Math.round(i)));
    $("price-t").value = String(sel);
    $("price-t").setAttribute("aria-valuetext", fmtDate(rows[sel].d));
    moveLine(sel);
    table();
  }
  // The day with the highest plain average, and the newest day with figures.
  const highest = () => rows.reduce((b, r, i) => (r.avg != null && (b < 0 || r.avg > rows[b].avg) ? i : b), -1);
  const latest = () => { let i = rows.length - 1; while (i > 0 && rows[i].avg == null) i -= 1; return i; };

  function describe() {
    const last = [...rows].reverse().find((r) => r.week != null);
    const name = REGIONS[region];
    $("window").textContent = `${fmtTiny(rows[0].d)} – ${fmtTiny(rows[rows.length - 1].d)}`;
    if (!last) { $("headline").textContent = `No complete days for ${name} in this period.`; return; }
    const part = last.quarterN < last.quarterAll ? `, from the ${last.quarterN} of its ${last.quarterAll} days with complete figures` : "";
    $("headline").textContent = `In ${name}, the wholesale price over the 7 days to ${fmtDate(last.d)} was ${money(last.week)} per MWh `
      + `(${cents(last.week)} cents a kWh), counting busier times more; for the quarter so far (from ${fmtShort(quarterStart(last.d))}${part}) `
      + `it was ${money(last.quarter)}.`;
    const done = rows.filter((r) => r.avg != null);
    const avg = done.reduce((a, r) => a + r.avg, 0) / (done.length || 1);
    const peak = done.reduce((b, r) => (r.avg > b.avg ? r : b), done[0] || {});
    $("chart-summary").textContent = `${name}, ${fmtShort(rows[0].d)} to ${fmtShort(rows[rows.length - 1].d)}. Across the ${num(done.length)} complete days, the day's plain average `
      + `of 5-minute prices was ${money(avg)}/MWh on average; the highest day was ${peak.d ? fmtDate(peak.d) : "–"} at ${money(peak.avg)}/MWh.`;
    const span = index.prices[region];
    $("earlier").disabled = !span.first || addDays(rows[0].d, -1).slice(0, 7) < span.first;
    $("later").disabled = rows[rows.length - 1].d >= lastDay(region);
    const months = monthsBetween(rows[0].d, rows[rows.length - 1].d);
    $("download").href = `/data/price/${region}/${months[months.length - 1]}.json`;
    $("download").textContent = `the month file for ${months[months.length - 1]}`;
    const r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);
    offerCsv("price-csv", `nem-prices-${region}-${rows[0].d}-to-${rows[rows.length - 1].d}.csv`,
      ["day", "plain average of the day's 5-minute prices $/MWh", "highest 5-minute price $/MWh", "lowest 5-minute price $/MWh",
        "weighted by demand, 7 days to this day $/MWh", "weighted by demand, quarter so far $/MWh"],
      rows.map((r) => [r.d, r2(r.avg), r2(r.hi), r2(r.lo), r2(r.week), r2(r.quarter)]));
  }

  const lastKnown = new Map();
  function lastDay(r) { return lastKnown.get(r) || `${(index.prices[r] || {}).last}-28`; }

  async function show(r, stop) {
    region = r;
    for (const b of $("regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    const span = index.prices[region];
    if (!span || !span.last) { $("headline").textContent = `No prices for ${REGIONS[region]} yet.`; return; }
    if (!lastKnown.has(r)) {
      const f = await getJSON(`/data/price/${r}/${span.last}.json`);
      let li = f ? f.days - 1 : -1;
      while (li >= 0 && f.avg5[li] == null) li -= 1;  // the newest day with prices; its weighted price may still be pending
      lastKnown.set(r, li >= 0 ? addDays(f.first_day, li) : `${span.last}-01`);
    }
    // A year asked for that ends before the prices begin shows the first year instead, with a note.
    const first = `${span.first}-01`;
    let asked = asDay(stop), note = "";
    if (asked && asked < first) {
      asked = addDays(first, 364);
      note = `Prices for ${REGIONS[region]} here begin on ${fmtDate(first)}.`;
    }
    $("datenote").textContent = note;
    $("datenote").hidden = !note;
    end = asked && asked <= lastDay(r) ? asked : lastDay(r);
    const start = addDays(end, -364);
    history.replaceState(null, "", `#${region}/${end}`);
    const from = quarterStart(addDays(start, -6));
    const by = await load(region, from, end);
    rows = compute(by, from, start, end);
    $("price-t").max = String(rows.length - 1);
    describe();
    sel = latest();
    draw();
    select(sel);
  }

  async function start() {
    for (const [, label, , cls] of LINES) {
      const li = document.createElement("li"), sw = document.createElement("span");
      sw.className = `ln ln-${cls}`;
      li.append(sw, label);
      $("legend").appendChild(li);
    }
    for (const [k, name] of Object.entries(REGIONS)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = k.toUpperCase(); b.title = name;
      b.onclick = () => show(k, end);
      $("regions").appendChild(b);
    }
    const [status, idx] = await Promise.all([getJSON("/data/status.json"), getJSON("/data/index.json")]);
    index = idx;
    if (!index.prices) throw new Error("no prices in the index yet");
    const newest = status.newest_day || status.latest_day;
    const age = newest ? daysBetween(newest, marketToday()) : null;
    if (age === null || age > 3) {
      const b = $("stale");
      b.hidden = false;
      b.textContent = newest
        ? `The newest day here is ${fmtDate(newest)}, ${age} days ago. The daily update may have stopped, so these figures are not current.`
        : "No complete day is available yet.";
    }
    $("price-t").addEventListener("input", () => select(Number($("price-t").value)));
    $("price-high").addEventListener("click", () => { const i = highest(); if (i >= 0) select(i); });
    $("price-latest").addEventListener("click", () => select(latest()));
    $("earlier").onclick = () => show(region, addDays(end, -365));
    $("later").onclick = () => show(region, addDays(end, 365));
    const [r, dd] = (location.hash.slice(1) || "").split("/");
    await show(REGIONS[r] ? r : "nsw", dd);
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => rows && draw(), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
