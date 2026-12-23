// "Who set the price": how often each fuel's offers set each region's price, from /data/setters/ (series.json
// for every month, and the chosen month's file). The month (bars and a table with the average offer),
// through the day (each hour, a slider and a table) and month by month (a slider and a table). Fuels in
// the day chart's colours; charging and pumping is the batteries colour with stripes, other loads grey
// with stripes. Nothing happens on hover. Headlines talk about fuels and regions only, and say what AEMO
// recorded, never why. No other site is contacted.
(() => {
  const REGIONS = { all: "the NEM", NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  const TABS = [["all", "All"], ["NSW1", "NSW"], ["QLD1", "QLD"], ["SA1", "SA"], ["TAS1", "TAS"], ["VIC1", "VIC"]];
  // Stacking order and colours, as on the day chart; Basslink's pink stays clear of its neighbours for
  // normal vision and for red-, green- and blue-blind readers.
  const GROUPS = [["coal", "Coal", "#a6561c"], ["gas", "Gas", "#6dd3bd"], ["hydro", "Hydro", "#178a4c"], ["other", "Other", "#8a8f93"],
    ["battery", "Batteries", "#5a64c8"], ["wind", "Wind", "#7fa6e3"], ["solar", "Solar farms", "#eea23a"], ["basslink", "Basslink", "#d87ab4"],
    ["charging", "Charging and pumping", "#5a64c8", true], ["loads", "Other loads", "#8a8f93", true]];
  const LABEL = Object.fromEntries(GROUPS.map(([k, l]) => [k, l]));
  // How the headline names each group.
  const WHO = { coal: "coal units", gas: "gas units", hydro: "hydro units", other: "units of other fuels", battery: "batteries", wind: "wind farms",
    solar: "solar farms", basslink: "the Basslink cable", charging: "charging batteries and pumps", loads: "other loads" };
  const GROUND = "#0d0f10";
  const NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  const cache = new Map();
  let series = null, month = null, doc = null, region = "all", hour = 18;

  const num = (v, dp = 0) => (v == null || !Number.isFinite(v) ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const pct = (v) => (v == null ? "–" : v > 0 && v < 0.5 ? "under 1%" : `${num(v)}%`);
  const money = (v) => (v == null || !Number.isFinite(v) ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 0)}`);
  const fmtMonth = (m) => new Intl.DateTimeFormat("en-AU", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${m}-01T00:00:00Z`));
  const hourLabel = (h) => `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;
  const where = () => (region === "all" ? "across the NEM" : `in ${REGIONS[region]}`);

  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    const j = await r.json();
    cache.set(path, j);
    return j;
  }

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
  }
  // Each group's fill: its colour, or for loads its colour with stripes (a 6 px tile at 45 degrees with a
  // 2 px stripe in the page colour, as on the day chart).
  function fills(svg) {
    const defs = el("defs", {}, svg), out = {};
    for (const [k, , colour, striped] of GROUPS) {
      if (!striped) { out[k] = colour; continue; }
      const id = `${svg.id}-${k}`;
      const pat = el("pattern", { id, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
      el("rect", { width: 6, height: 6, fill: colour }, pat);
      el("rect", { width: 2, height: 6, fill: GROUND }, pat);
      out[k] = `url(#${id})`;
    }
    return out;
  }
  const swatch = (k) => {
    const sw = document.createElement("span");
    sw.className = k === "charging" ? "sw sw-charge" : k === "loads" ? "sw sw-loads" : "sw";
    if (k !== "charging" && k !== "loads") sw.style.background = GROUPS.find(([g]) => g === k)[2];
    return sw;
  };
  const present = (share) => GROUPS.filter(([k]) => (share[k] || 0) > 0).map(([k]) => k);

  // The month: one bar per group present, in stacking order, with its share and average offer.
  function drawShares() {
    const svg = $("share-chart"), r = doc.regions[region] || { share: {}, avg_offer: {} };
    svg.textContent = "";
    const fill = fills(svg), keys = present(r.share);
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, row = 30, H = 20 + keys.length * row + 10, L = small ? 176 : 180, R = small ? 54 : 70;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const max = Math.max(1, ...keys.map((k) => r.share[k]));
    keys.forEach((k, i) => {
      const y = 20 + i * row, w = ((W - L - R) * r.share[k]) / max;
      el("text", { x: L - 8, y: y + 15, class: "tick", "text-anchor": "end" }, svg).textContent = LABEL[k];
      el("rect", { x: L, y: y + 3, width: Math.max(1, w).toFixed(1), height: 18, fill: fill[k] }, svg);
      el("text", { x: L + w + 6, y: y + 16, class: "tick" }, svg).textContent = pct(r.share[k]);
    });
    $("share-summary").textContent = `${REGIONS[region]}, ${fmtMonth(month)}: ` + keys.map((k) => `${LABEL[k].toLowerCase()} ${pct(r.share[k])}`).join(", ") + ".";
    const body = $("table-body");
    body.textContent = "";
    const rows = keys.map((k) => [LABEL[k], r.share[k], r.avg_offer[k]]);
    for (const [k, [label, s, o]] of keys.map((k, i) => [k, rows[i]])) {
      const tr = document.createElement("tr"), th = document.createElement("th"), a = document.createElement("td"), b = document.createElement("td");
      th.scope = "row"; th.append(swatch(k), label);
      a.className = "num"; a.textContent = pct(s);
      b.className = "num"; b.textContent = money(o);
      tr.append(th, a, b);
      body.appendChild(tr);
    }
    $("month-title").textContent = fmtMonth(month);
    $("table-caption").textContent = `How often each fuel set the price ${where()}, ${fmtMonth(month)}`;
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const text = [["Fuel", "Share of the time, %", "Average offer when setting the price, $/MWh"], ...rows].map((l) => l.map(cell).join(",")).join("\r\n") + "\r\n";
    const a = $("table-csv");
    if (a.dataset.url) URL.revokeObjectURL(a.dataset.url);
    a.dataset.url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    a.href = a.dataset.url;
    a.download = `nem-price-setters-${region === "all" ? "nem" : region.toLowerCase().replace(/1$/, "")}-${month}.csv`;
  }

  // Stacked bars to 100%, one per column (each {group: share}); `mark` is the column marked.
  function bars(svg, cols, labels, mark) {
    svg.textContent = "";
    const fill = fills(svg);
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 260 : 300, L = small ? 50 : 54, R = 10, T = 26, B = H - 34;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const n = cols.length, bw = (W - L - R) / n;
    const y = (v) => B - (v * (B - T)) / 100;
    el("text", { x: 0, y: T - 12, class: "axis" }, svg).textContent = "Share of the time";
    for (const t of [0, 25, 50, 75, 100]) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = `${t}%`;
    }
    cols.forEach((c, i) => {
      if (!c) return;
      const x = L + i * bw, tot = GROUPS.reduce((s, [k]) => s + (c[k] || 0), 0) || 1;
      let base = 0;
      for (const [k] of GROUPS) {
        const v = (100 * (c[k] || 0)) / tot;
        if (v <= 0) continue;
        el("rect", { x: (x + (bw > 4 ? 0.5 : 0)).toFixed(1), y: y(base + v).toFixed(1), width: Math.max(0.6, bw - (bw > 4 ? 1 : 0)).toFixed(1),
          height: Math.max(0.3, y(base) - y(base + v)).toFixed(1), fill: fill[k] }, svg);
        base += v;
      }
    });
    labels.forEach(([i, text]) => {
      el("text", { x: (L + (i + 0.5) * bw).toFixed(1), y: B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = text;
    });
    if (mark != null && mark >= 0) {
      const xm = L + (mark + 0.5) * bw;
      el("line", { x1: xm.toFixed(1), x2: xm.toFixed(1), y1: T - 6, y2: B, class: "pickline" }, svg);
    }
  }

  function rowsInto(body, share) {
    body.textContent = "";
    for (const k of present(share)) {
      const tr = document.createElement("tr"), th = document.createElement("th"), a = document.createElement("td");
      th.scope = "row"; th.append(swatch(k), LABEL[k]);
      a.className = "num"; a.textContent = pct(share[k]);
      tr.append(th, a);
      body.appendChild(tr);
    }
  }

  function key() {
    const ul = $("key"), groups = new Set();
    ul.textContent = "";
    for (const m of series.months) for (const k of Object.keys((series.series[m] || {})[region] || {})) groups.add(k);
    for (const [k, label] of GROUPS) {
      if (!groups.has(k)) continue;
      const li = document.createElement("li");
      li.append(swatch(k), label);
      ul.appendChild(li);
    }
  }

  function drawHours() {
    const bh = (doc.regions[region] || {}).by_hour || {};
    const cols = Array.from({ length: 24 }, (_, h) => Object.fromEntries(Object.entries(bh).map(([k, v]) => [k, v[h]])));
    bars($("hours-chart"), cols, (window.innerWidth < 600 ? [0, 6, 12, 18] : [0, 3, 6, 9, 12, 15, 18, 21]).map((h) => [h, hourLabel(h)]), hour);
    $("hour-caption").textContent = `${hourLabel(hour)} to ${hourLabel((hour + 1) % 24)}, ${fmtMonth(month)}`;
    $("hour-t").value = String(hour);
    $("hour-t").setAttribute("aria-valuetext", `${hourLabel(hour)} to ${hourLabel((hour + 1) % 24)}`);
    rowsInto($("hour-rows"), cols[hour]);
    const top = (c) => present(c).sort((a, b) => c[b] - c[a])[0];
    const night = top(cols[2]), noon = top(cols[12]), evening = top(cols[18]);
    $("hours-summary").textContent = `${REGIONS[region]}, ${fmtMonth(month)}: the share of the times each fuel set the price in each hour. `
      + (night ? `Most often from 2 am: ${LABEL[night].toLowerCase()}; from noon: ${LABEL[noon].toLowerCase()}; from 6 pm: ${LABEL[evening].toLowerCase()}.` : "");
  }

  function drawMonths() {
    const ms = series.months;
    const all = [];
    let [y, m] = ms[0].split("-").map(Number);
    while (`${y}-${String(m).padStart(2, "0")}` <= ms[ms.length - 1]) {
      all.push(`${y}-${String(m).padStart(2, "0")}`);
      [y, m] = m === 12 ? [y + 1, 1] : [y, m + 1];
    }
    const cols = all.map((k) => ((series.series[k] || {})[region]) || null);
    const years = all.map((k, i) => [i, k]).filter(([, k]) => k.endsWith("-01"));
    const every = Math.ceil(years.length / (window.innerWidth < 600 ? 4 : 9));
    bars($("months-chart"), cols, years.filter((_, j) => j % every === 0).map(([i, k]) => [i, k.slice(0, 4)]), all.indexOf(month));
    $("months-caption").textContent = fmtMonth(month);
    rowsInto($("months-rows"), (series.series[month] || {})[region] || {});
    const t = $("month-t");
    t.max = String(ms.length - 1);
    t.value = String(ms.indexOf(month));
    t.setAttribute("aria-valuetext", fmtMonth(month));
    $("months-summary").textContent = `${REGIONS[region]}: the share of the times each fuel set the price, for each month from ${fmtMonth(ms[0])} to ${fmtMonth(ms[ms.length - 1])}.`;
  }

  // The headline: the three groups that set the price most often in the month. Fuels and regions only.
  function describe() {
    const r = doc.regions[region] || { share: {} };
    const top = present(r.share).sort((a, b) => r.share[b] - r.share[a]).slice(0, 3);
    if (!top.length) { $("headline").textContent = `AEMO's records show no energy offer setting the price ${where()} in ${fmtMonth(month)}.`; return; }
    const rest = top.slice(1).map((k) => `${WHO[k]} (${pct(r.share[k])})`);
    $("headline").textContent = `In ${fmtMonth(month)}, ${WHO[top[0]]} set the price ${where()} most often: ${pct(r.share[top[0]])} of the time`
      + (rest.length ? `, then ${rest.join(" and ")}.` : ".");
  }

  function render() {
    for (const b of $("regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    history.replaceState(null, "", `#${month}/${region}`);
    const r = doc.regions[region] || {};
    // What was counted: for the NEM, the five regions' 5-minute intervals added up.
    $("counts").textContent = r.intervals == null ? "" : `${fmtMonth(month)}, ${REGIONS[region]}: ${num(r.intervals)} 5-minute intervals counted`
      + `${region === "all" ? " (each region's counted separately)" : ""}`
      + `${r.adjusted ? `; ${num(r.adjusted)} left out because AEMO changed the price after dispatch or the market was suspended` : ""}`
      + `${r.no_offer ? `; ${num(r.no_offer)} left out with no energy offer recorded as setting the price` : ""}`
      + `${r.missing ? `; ${num(r.missing)} missing from AEMO's records` : ""}.`;
    describe();
    key();
    drawShares();
    drawHours();
    drawMonths();
  }

  async function load(m) {
    month = series.months.includes(m) ? m : series.months[series.months.length - 1];
    doc = await getJSON(`/data/setters/${month}.json`);
    const i = series.months.indexOf(month);
    $("month").textContent = fmtMonth(month);
    $("prev").disabled = i <= 0;
    $("next").disabled = i >= series.months.length - 1;
    $("download-month").href = `/data/setters/${month}.json`;
    $("method").textContent = doc.method || "";
    render();
  }

  async function start() {
    for (const [k, label] of TABS) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = label; b.title = k === "all" ? "All regions" : REGIONS[k];
      b.addEventListener("click", () => { region = k; render(); });
      $("regions").appendChild(b);
    }
    $("hour-t").addEventListener("input", () => { hour = Number($("hour-t").value); drawHours(); });
    let pending = 0;
    $("month-t").addEventListener("input", () => {
      const m = series.months[Number($("month-t").value)];
      $("months-caption").textContent = fmtMonth(m);
      rowsInto($("months-rows"), (series.series[m] || {})[region] || {});
      clearTimeout(pending);
      pending = setTimeout(() => load(m), 200);
    });
    series = await getJSON("/data/setters/series.json");
    if (!series.months || !series.months.length) { $("headline").textContent = "No figures are on hand yet."; return; }
    // When the next month comes: AEMO publishes each month 2 to 6 weeks after it ends.
    const shift = (m, k) => { const [y, mo] = m.split("-").map(Number); const t = y * 12 + mo - 1 + k; return `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, "0")}`; };
    const newest = series.months[series.months.length - 1], name = (m) => fmtMonth(m).split(" ")[0];
    $("newest").textContent = `AEMO publishes these records 2 to 6 weeks after each month ends, so the newest here is ${fmtMonth(newest)}; `
      + `${fmtMonth(shift(newest, 1))} follows in ${name(shift(newest, 2))} or early ${name(shift(newest, 3))}.`;
    $("prev").addEventListener("click", () => load(series.months[series.months.indexOf(month) - 1]));
    $("next").addEventListener("click", () => load(series.months[series.months.indexOf(month) + 1]));
    const [m, r] = (location.hash.slice(1) || "").split("/");
    if (REGIONS[r]) region = r;
    await load(m);
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => doc && (drawShares(), drawHours(), drawMonths()), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
