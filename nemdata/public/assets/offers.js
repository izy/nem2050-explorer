// "How power is offered": megawatts offered to generate in each price range, from /data/bids/stats/
// (series.json for every month, and the chosen month's file). Through the day (each hour, on average over
// the month), month by month, and by company. Shaded by price on the bid page's blue ramp. Nothing happens
// on hover: a slider picks the hour, the month buttons pick the month, and tables give the figures.
// Headlines talk about fuels and regions, never a company; it says what was offered, never why. No other
// site is contacted.
(() => {
  const REGIONS = { all: "the NEM", NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  const TABS = [["all", "All"], ["NSW1", "NSW"], ["QLD1", "QLD"], ["SA1", "SA"], ["TAS1", "TAS"], ["VIC1", "VIC"]];
  const FUELS = [["all", "All fuels"], ["coal", "Coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["other", "Other"], ["battery", "Batteries"],
    ["wind", "Wind"], ["solar", "Solar farms"]];
  const FUEL = Object.fromEntries(FUELS);
  const NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  const cache = new Map();
  let series = null, month = null, doc = null, region = "all", fuel = "all", hour = 18, sortKey = null, sortDir = 1;

  const num = (v, dp = 0) => (v == null || !Number.isFinite(v) ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const fmtMonth = (m) => new Intl.DateTimeFormat("en-AU", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${m}-01T00:00:00Z`));
  // "In November 2026", or for the month still in progress exactly what its figures cover: "So far in
  // December 2026 (1 December to 4 am on 19 December)". `to` is when the month's last interval on hand
  // ends (NEM time), as the month's file gives it; a file without it is a finished month.
  const inMonth = (m, to) => {
    const start = new Date(`${m}-01T00:00:00Z`), end = to ? new Date(`${to}:00Z`) : null, next = new Date(start);
    next.setUTCMonth(next.getUTCMonth() + 1);
    if (!end || isNaN(end) || end >= next) return `In ${fmtMonth(m)}`;
    const mon = (d) => new Intl.DateTimeFormat("en-AU", { month: "long", timeZone: "UTC" }).format(d);
    const h = end.getUTCHours(), mi = end.getUTCMinutes();
    if (!h && !mi) {
      const last = new Date(end - 864e5);
      return `So far in ${fmtMonth(m)} (1 to ${last.getUTCDate()} ${mon(last)})`;
    }
    const clock = `${h % 12 || 12}${mi ? `:${String(mi).padStart(2, "0")}` : ""} ${h < 12 ? "am" : "pm"}`;
    return `So far in ${fmtMonth(m)} (1 ${mon(start)} to ${clock} on ${end.getUTCDate()} ${mon(end)})`;
  };
  const shortMonth = (m) => new Intl.DateTimeFormat("en-AU", { month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(`${m}-01T00:00:00Z`));
  const hourLabel = (h) => `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;
  const sum = (a) => a.reduce((x, v) => x + (v || 0), 0);
  const add = (a, b) => a.map((v, k) => v + (b[k] || 0));

  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    const j = await r.json();
    cache.set(path, j);
    return j;
  }

  // MW in each range for a month of the series, for the region and fuel chosen (all fuels added up).
  function monthMw(m) {
    const reg = (series.series[m] || {})[region] || {};
    const cells = fuel === "all" ? Object.values(reg) : [reg[fuel]].filter(Boolean);
    return cells.reduce((acc, c) => add(acc, c.offered_mw), series.ranges.map(() => 0));
  }
  // MW in each range for each hour of the chosen month.
  function hourMw() {
    const reg = (doc.offered_by_hour || {})[region] || {};
    const cells = fuel === "all" ? Object.values(reg) : [reg[fuel]].filter(Boolean);
    return Array.from({ length: 24 }, (_, h) => cells.reduce((acc, c) => add(acc, c[h]), series.ranges.map(() => 0)));
  }

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
  }
  // Round ticks that include zero (as on the other charts): at most `most` steps, the top a step above the highest.
  function ticks(hi, most) {
    hi = Math.max(hi, 1e-9);
    for (let p = Math.pow(10, Math.floor(Math.log10(hi / most))); ; p *= 10) {
      for (const m of [1, 2, 2.5, 5]) {
        const step = m * p, top = (Math.floor(hi / step + 1e-9) + 1) * step;
        if (Math.round(top / step) <= most) return Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
      }
    }
  }

  // Stacked bars, one per column of `cols` (each a list of MW by range); `mark` is the column marked.
  function bars(svg, cols, labels, mark, blank = () => false) {
    svg.textContent = "";
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 260 : 300, L = small ? 62 : 66, R = 10, T = 26, B = H - 34;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const n = cols.length, bw = (W - L - R) / n;
    const yt = ticks(Math.max(1, ...cols.map(sum)), 5), top = yt[yt.length - 1];
    const y = (v) => B - (v * (B - T)) / top;
    el("text", { x: 0, y: T - 12, class: "axis" }, svg).textContent = "MW on offer";
    for (const t of yt) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    cols.forEach((c, i) => {
      const x = L + i * bw;
      if (blank(i)) {
        el("rect", { x: x.toFixed(1), y: T, width: Math.max(1, bw).toFixed(1), height: B - T, class: "gapband" }, svg);
        return;
      }
      let base = 0;
      c.forEach((mw, k) => {
        if (mw <= 0) return;
        el("rect", { x: (x + (bw > 4 ? 0.5 : 0)).toFixed(1), y: y(base + mw).toFixed(1), width: Math.max(0.6, bw - (bw > 4 ? 1 : 0)).toFixed(1),
          height: Math.max(0.3, y(base) - y(base + mw)).toFixed(1), class: `r${k}` }, svg);
        base += mw;
      });
    });
    labels.forEach(([i, text]) => {
      el("text", { x: (L + (i + 0.5) * bw).toFixed(1), y: B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = text;
    });
    if (mark != null) {
      const xm = L + (mark + 0.5) * bw;
      el("line", { x1: xm.toFixed(1), x2: xm.toFixed(1), y1: T - 6, y2: B, class: "pickline" }, svg);
    }
  }

  function rowsInto(body, mw) {
    body.textContent = "";
    const total = sum(mw);
    series.ranges.forEach((label, k) => {
      const tr = document.createElement("tr"), th = document.createElement("th"), sw = document.createElement("span");
      if (mw[k] < 0.5) tr.className = "zero";
      th.scope = "row"; sw.className = `sw r${k}`;
      th.append(sw, label);
      const a = document.createElement("td"), b = document.createElement("td");
      a.className = "num mw"; a.textContent = num(mw[k]);
      b.className = "num"; b.textContent = total > 0 ? `${num((100 * mw[k]) / total)}%` : "–";
      tr.append(th, a, b);
      body.appendChild(tr);
    });
    const tr = document.createElement("tr"), th = document.createElement("th"), a = document.createElement("td"), b = document.createElement("td");
    th.scope = "row"; th.textContent = "Total"; a.className = "num mw"; a.textContent = num(total); b.className = "num"; b.textContent = total > 0 ? "100%" : "–";
    tr.append(th, a, b);
    body.appendChild(tr);
  }

  function drawHours() {
    const cols = hourMw();
    bars($("hours-chart"), cols, (window.innerWidth < 600 ? [0, 6, 12, 18] : [0, 3, 6, 9, 12, 15, 18, 21]).map((h) => [h, hourLabel(h)]), hour);
    $("hour-caption").textContent = `${hourLabel(hour)} to ${hourLabel((hour + 1) % 24)}, ${fmtMonth(month)}`;
    $("hour-t").value = String(hour);
    $("hour-t").setAttribute("aria-valuetext", `${hourLabel(hour)} to ${hourLabel((hour + 1) % 24)}`);
    rowsInto($("hour-rows"), cols[hour]);
    const neg = cols.map((c) => c[0]), low = cols.map((c) => c[1]), tot = cols.map(sum);
    const range = (a) => `${num(Math.min(...a))} to ${num(Math.max(...a))} MW`;
    $("hours-summary").textContent = `${FUEL[fuel]}, ${REGIONS[region]}, ${fmtMonth(month)}: on average ${range(tot)} on offer through the day, `
      + `${range(neg)} of it below $0 and ${range(low)} at $0 to $50 per MWh.`;
  }

  function drawMonths() {
    const ms = series.months, gap = (series.gap || []).length ? series.gap : null;
    $("months-note").textContent = series.gap_note || series.rebuilt_note || "";
    // Every month from the first to the last on hand; any still missing from AEMO's archive are left blank.
    const all = [];
    let [y, m] = ms[0].split("-").map(Number);
    while (`${y}-${String(m).padStart(2, "0")}` <= ms[ms.length - 1]) {
      all.push(`${y}-${String(m).padStart(2, "0")}`);
      [y, m] = m === 12 ? [y + 1, 1] : [y, m + 1];
    }
    const cols = all.map((k) => (series.series[k] ? monthMw(k) : series.ranges.map(() => 0)));
    const years = all.map((k, i) => [i, k]).filter(([, k]) => k.endsWith("-01")).filter((_, j, a) => a.length <= 8 || j % Math.ceil(a.length / 8) === 0)
      .map(([i, k]) => [i, k.slice(0, 4)]);
    bars($("months-chart"), cols, years, all.indexOf(month), (i) => Boolean(gap && all[i] >= gap[0] && all[i] <= gap[1]));
    $("month-caption").textContent = `${fmtMonth(month)}, on average over the month`;
    rowsInto($("month-rows"), monthMw(month));
    $("months-summary").textContent = `${FUEL[fuel]}, ${REGIONS[region]}: megawatts on offer by price range for each month from ${fmtMonth(ms[0])} to ${fmtMonth(ms[ms.length - 1])}, `
      + (gap ? "with March 2021 to July 2024 left blank." : "March 2021 to July 2024 rebuilt from AEMO's record of every bid and rebid.");
  }

  // By company: the units in the region and fuel chosen, added up by the company AEMO lists for them.
  function companies() {
    const by = new Map();
    for (const u of doc.units) {
      if ((region !== "all" && u.region !== region) || (fuel !== "all" && u.fuel !== fuel)) continue;
      const k = u.company || "–";
      const c = by.get(k) || { company: k, units: 0, mw: series.ranges.map(() => 0) };
      c.units += 1;
      c.mw = add(c.mw, u.offered_mw);
      by.set(k, c);
    }
    return [...by.values()].filter((c) => sum(c.mw) >= 0.05).map((c) => ({ ...c, total: sum(c.mw), below0: sum(c.mw) ? (100 * c.mw[0]) / sum(c.mw) : null }));
  }
  function table() {
    const cols = [["company", "Company", (c) => c.company, "text"], ["units", "Units", (c) => c.units, "num"],
      ...series.ranges.map((label, k) => [`r${k}`, `${label}, MW`, (c) => c.mw[k], "mw"]),
      ["total", "Total on offer, MW", (c) => c.total, "mw"], ["below0", "Share below $0, %", (c) => c.below0, "pct"]];
    if (!sortKey || !cols.some(([k]) => k === sortKey)) { sortKey = "company"; sortDir = 1; }
    const [, , get, kind] = cols.find(([k]) => k === sortKey);
    const rows = companies().sort((a, b) => {
      const x = get(a), y = get(b);
      if (x == null || y == null) return x == null ? 1 : -1;
      return (kind === "text" ? String(x).localeCompare(String(y)) : x - y) * sortDir;
    });
    const head = $("table-head"), body = $("table-body");
    head.textContent = ""; body.textContent = "";
    const tr = document.createElement("tr");
    for (const [k, label, , kd] of cols) {
      const th = document.createElement("th"), b = document.createElement("button");
      th.scope = "col";
      if (kd !== "text") th.className = "num";
      if (k === sortKey) th.setAttribute("aria-sort", sortDir > 0 ? "ascending" : "descending");
      b.type = "button"; b.className = "sortbtn"; b.textContent = label + (k === sortKey ? (sortDir > 0 ? " ▲" : " ▼") : "");
      b.addEventListener("click", () => { sortDir = k === sortKey ? -sortDir : (kd === "text" ? 1 : -1); sortKey = k; table(); });
      th.appendChild(b);
      tr.appendChild(th);
    }
    head.appendChild(tr);
    for (const r of rows) {
      const row = document.createElement("tr");
      cols.forEach(([, , g, kd], j) => {
        const cell = document.createElement(j === 0 ? "th" : "td");
        if (j === 0) cell.scope = "row";
        if (kd !== "text") cell.className = "num";
        const v = g(r);
        cell.textContent = kd === "text" ? v : kd === "pct" ? num(v, 0) : kd === "mw" ? num(v, 1) : num(v);
        row.appendChild(cell);
      });
      body.appendChild(row);
    }
    $("company-title").textContent = `By company, ${fmtMonth(month)}`;
    $("table-caption").textContent = `Megawatts on offer by company, ${FUEL[fuel].toLowerCase()}, ${REGIONS[region]}, ${fmtMonth(month)}`;
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const text = [cols.map(([, l]) => l), ...rows.map((r) => cols.map(([, , g]) => g(r)))].map((l) => l.map(cell).join(",")).join("\r\n") + "\r\n";
    const a = $("table-csv");
    if (a.dataset.url) URL.revokeObjectURL(a.dataset.url);
    a.dataset.url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    a.href = a.dataset.url;
    a.download = `nem-offers-by-company-${region === "all" ? "nem" : region.toLowerCase().replace(/1$/, "")}${fuel === "all" ? "" : `-${fuel}`}-${month}.csv`;
  }

  // The headline: the month's megawatts on offer for the region and fuel, and how much below $0, at $0 to $50
  // and at $300 or more. Fuels and regions only, never a company.
  const share = (v, total) => { const x = (100 * v) / total; return x > 0 && x < 0.5 ? "under 1%" : `${num(x)}%`; };
  function describe() {
    const mw = monthMw(month), total = sum(mw);
    const who = { all: "units", coal: "coal units", gas: "gas units", hydro: "hydro units", other: "units of other fuels", battery: "batteries",
      wind: "wind farms", solar: "solar farms" }[fuel];
    $("headline").textContent = total < 0.5 ? `No ${who} in ${REGIONS[region]} had megawatts on offer to generate in ${fmtMonth(month)}.`
      : `${inMonth(month, doc && doc.offers_to)}, ${who} in ${REGIONS[region]} had on average ${num(total)} MW on offer to generate: ${share(mw[0], total)} `
        + `of it below $0, ${share(mw[1], total)} at $0 to $50 per MWh (5 cents a kWh) and ${share(mw[4] + mw[5] + mw[6], total)} at $300 or more.`;
  }

  function render() {
    for (const b of $("regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    history.replaceState(null, "", `#${month}/${region}/${fuel}`);
    describe();
    drawHours();
    drawMonths();
    table();
  }

  async function load(m) {
    month = series.months.includes(m) ? m : series.months[series.months.length - 1];
    doc = await getJSON(`/data/bids/stats/${month}.json`);
    const i = series.months.indexOf(month);
    $("month").textContent = fmtMonth(month);
    $("prev").disabled = i <= 0;
    $("next").disabled = i >= series.months.length - 1;
    $("download-month").href = `/data/bids/stats/${month}.json`;
    render();
  }

  async function start() {
    for (const [k, label] of TABS) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = label; b.title = k === "all" ? "All regions" : REGIONS[k];
      b.addEventListener("click", () => { region = k; render(); });
      $("regions").appendChild(b);
    }
    for (const [k, label] of FUELS) {
      const o = document.createElement("option");
      o.value = k; o.textContent = label;
      $("fuel").appendChild(o);
    }
    $("fuel").addEventListener("change", () => { fuel = $("fuel").value; render(); });
    $("hour-t").addEventListener("input", () => { hour = Number($("hour-t").value); drawHours(); });
    $("hour-most").addEventListener("click", () => { const c = hourMw().map(sum); hour = c.indexOf(Math.max(...c)); drawHours(); });
    series = await getJSON("/data/bids/stats/series.json");
    if (!series.months || !series.months.length) { $("headline").textContent = "No figures are on hand yet."; return; }
    const key = $("key");
    series.ranges.forEach((label, k) => {
      const li = document.createElement("li"), sw = document.createElement("span");
      sw.className = `sw r${k}`; li.append(sw, label); key.appendChild(li);
    });
    $("prev").addEventListener("click", () => load(series.months[series.months.indexOf(month) - 1]));
    $("next").addEventListener("click", () => load(series.months[series.months.indexOf(month) + 1]));
    const [m, r, f] = (location.hash.slice(1) || "").split("/");
    if (REGIONS[r]) region = r;
    if (FUEL[f]) { fuel = f; $("fuel").value = f; }
    await load(m);
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => doc && (drawHours(), drawMonths()), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
