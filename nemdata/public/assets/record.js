// "What's built and how it runs": the record for the explorer's reality check, from /data/record/
// (built.json, running.json, stopped.json). Capacity first sending power each year, stacked by kind of
// plant, with a year slider and tables; capacity factors by year as lines, with a year slider and a
// table; and the units that have stopped. Fuel colours as on the day chart; brown coal is the coal colour
// dashed. Nothing happens on hover. Headlines talk about kinds of plant only. No other site is contacted.
(() => {
  const NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  // Stacking order, bottom first, as on the day chart.
  const KINDS = [["black_coal", "Black coal", "#a6561c"], ["brown_coal", "Brown coal", "#a6561c", true], ["gas", "Gas", "#6dd3bd"],
    ["hydro", "Hydro", "#178a4c"], ["other", "Other", "#8a8f93"], ["battery", "Batteries", "#5a64c8"], ["wind", "Wind", "#7fa6e3"],
    ["solar", "Solar farms", "#eea23a"]];
  const LABEL = Object.fromEntries(KINDS.map(([k, l]) => [k, l]));
  const COLOUR = Object.fromEntries(KINDS.map(([k, , c]) => [k, c]));
  const LINES = ["black_coal", "brown_coal", "gas", "hydro", "wind", "solar"];  // batteries cycle, so a capacity factor says little
  const REGION = { NSW1: "NSW", QLD1: "QLD", SA1: "SA", TAS1: "TAS", VIC1: "VIC" };
  let built = null, running = null, stopped = null, year = null, period = "fy", runAt = null;

  const num = (v, dp = 0) => (v == null || !Number.isFinite(v) ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const gw = (mw) => `${num(mw / 1000, 1)} GW`;
  const fmtDate = (d) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(`${d}T00:00:00Z`));
  const station = (s) => (window.NameCase ? window.NameCase.station(s || "") : s || "");
  const sum = (a) => a.reduce((x, v) => x + (v || 0), 0);

  async function getJSON(path) {
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    return r.json();
  }
  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
  }
  function ticks(hi, most) {
    hi = Math.max(hi, 1e-9);
    for (let p = Math.pow(10, Math.floor(Math.log10(hi / most))); ; p *= 10) {
      for (const m of [1, 2, 2.5, 5]) {
        const step = m * p, top = (Math.floor(hi / step + 1e-9) + 1) * step;
        if (Math.round(top / step) <= most) return Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
      }
    }
  }
  // The chart's frame: gridlines at `yt` (round ticks from zero, or the ones given).
  function frame(svg, top, unit, fmt, fixed) {
    svg.textContent = "";
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 260 : 300, L = small ? 58 : 60, R = small ? 30 : 12, T = 26, B = H - 34;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const yt = fixed || ticks(top, 5), y = (v) => B - (v * (B - T)) / yt[yt.length - 1];
    el("text", { x: 0, y: T - 12, class: "axis" }, svg).textContent = unit;
    for (const t of yt) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = fmt(t);
    }
    return { W, small, L, R, T, B, y };
  }
  const keyItem = (k, line) => {
    const li = document.createElement("li"), sw = document.createElement("span");
    if (line) { sw.className = KINDS.find(([g]) => g === k)[3] ? "ln ln-dashed" : "ln"; sw.style.borderTopColor = COLOUR[k]; }
    else { sw.className = "sw"; sw.style.background = COLOUR[k]; }
    li.append(sw, LABEL[k]);
    return li;
  };

  // Built each year: stacked bars, the chosen year marked.
  const years = () => Object.keys(built.by_year).filter((y) => Number(y) >= built.first_year).sort();
  function drawBuilt() {
    const ys = years(), svg = $("built-chart");
    const kinds = KINDS.map(([k]) => k).filter((k) => ys.some((y) => (built.by_year[y][k] || 0) > 0));
    const top = Math.max(1, ...ys.map((y) => sum(kinds.map((k) => built.by_year[y][k]))));
    const f = frame(svg, top, "MW first sending power", (t) => num(t));
    const bw = (f.W - f.L - f.R) / ys.length;
    ys.forEach((yr, i) => {
      const x = f.L + i * bw;
      let base = 0;
      for (const k of kinds) {
        const v = built.by_year[yr][k] || 0;
        if (v <= 0) continue;
        el("rect", { x: (x + 1).toFixed(1), y: f.y(base + v).toFixed(1), width: Math.max(1, bw - 2).toFixed(1),
          height: Math.max(0.5, f.y(base) - f.y(base + v)).toFixed(1), fill: COLOUR[k] }, svg);
        base += v;
      }
      if (!f.small || (ys.length - 1 - i) % 2 === 0) {   // on a phone every second year, the latest always
        el("text", { x: (x + bw / 2).toFixed(1), y: f.B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = f.small ? `’${yr.slice(2)}` : yr;
      }
    });
    const xm = f.L + (ys.indexOf(year) + 0.5) * bw;
    el("line", { x1: xm.toFixed(1), x2: xm.toFixed(1), y1: f.T - 6, y2: f.B, class: "pickline" }, svg);
    const key = $("built-key");
    key.textContent = "";
    [...kinds].reverse().forEach((k) => key.appendChild(keyItem(k)));
    const last = ys[ys.length - 1], partial = built.newest_reading && built.newest_reading.slice(0, 4) === last;
    $("built-summary").textContent = `Capacity first sending power to the grid each year from ${ys[0]} to ${last}${partial ? " (so far)" : ""}: `
      + ys.map((y) => `${y} ${num(sum(kinds.map((k) => built.by_year[y][k])))} MW`).join(", ") + ".";
    // The chosen year.
    const t = $("year-t");
    t.max = String(ys.length - 1); t.value = String(ys.indexOf(year)); t.setAttribute("aria-valuetext", year);
    const soFar = partial && year === last ? ` (to ${fmtDate(built.newest_reading.slice(0, 10))})` : "";
    $("year-caption").textContent = `${year}${soFar}`;
    const body = $("year-rows");
    body.textContent = "";
    const by = built.by_year[year] || {};
    for (const k of [...kinds].reverse()) {
      const tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td"), sw = document.createElement("span");
      if (!(by[k] > 0)) tr.className = "zero";
      th.scope = "row"; sw.className = "sw"; sw.style.background = COLOUR[k]; th.append(sw, LABEL[k]);
      td.className = "num mw"; td.textContent = num(by[k] || 0);
      tr.append(th, td); body.appendChild(tr);
    }
    const tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td");
    th.scope = "row"; th.textContent = "Total"; td.className = "num mw"; td.textContent = num(sum(Object.values(by)));
    tr.append(th, td); body.appendChild(tr);
    // Its units.
    const units = built.units.filter((u) => u.first_generated.slice(0, 4) === year);
    $("units-title").textContent = `The units first sending power in ${year}`;
    $("units-caption").textContent = `Units that first sent power to the grid in ${year}`;
    const ub = $("units-body");
    ub.textContent = "";
    for (const u of units) {
      const row = document.createElement("tr");
      const cells = [station(u.station), u.duid, REGION[u.region] || u.region, LABEL[u.kind] || u.kind,
        u.takes_over_from ? `${num(u.added_mw)} added (takes over from ${u.takes_over_from.join(", ")})` : num(u.capacity_mw), fmtDate(u.first_generated)];
      cells.forEach((v, j) => {
        const c = document.createElement(j === 0 ? "th" : "td");
        if (j === 0) c.scope = "row";
        if (j === 4) c.className = "num";
        c.textContent = v;
        row.appendChild(c);
      });
      ub.appendChild(row);
    }
  }

  // How often each kind runs: full years only, as lines; the chosen year marked.
  const fullPeriods = () => {
    const by = period === "fy" ? running.by_financial_year : running.by_year;
    return Object.keys(by).filter((k) => by[k]._months === 12).sort();
  };
  function drawRunning() {
    const by = period === "fy" ? running.by_financial_year : running.by_year, ps = fullPeriods(), svg = $("run-chart");
    if (!ps.includes(runAt)) runAt = ps[ps.length - 1];
    const f = frame(svg, 100, "Capacity factor", (t) => `${num(t)}%`, [0, 25, 50, 75, 100]);
    const x = (i) => f.L + ((i + 0.5) * (f.W - f.L - f.R)) / ps.length;
    for (const k of LINES) {
      const pts = ps.map((p, i) => [i, (by[p][k] || {}).capacity_factor_pct]).filter(([, v]) => v != null);
      if (pts.length < 2) continue;
      el("path", { d: `M${pts.map(([i, v]) => `${x(i).toFixed(1)},${f.y(v).toFixed(1)}`).join("L")}`, fill: "none", stroke: COLOUR[k], "stroke-width": 2,
        "stroke-linejoin": "round", ...(KINDS.find(([g]) => g === k)[3] ? { "stroke-dasharray": "6 4" } : {}) }, svg);
    }
    ps.forEach((p, i) => {
      if ((ps.length - 1 - i) % Math.ceil(ps.length / (f.small ? 4 : 8)) === 0) {
        el("text", { x: x(i).toFixed(1), y: f.B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = p;
      }
    });
    const xm = x(ps.indexOf(runAt));
    el("line", { x1: xm.toFixed(1), x2: xm.toFixed(1), y1: f.T - 6, y2: f.B, class: "pickline" }, svg);
    const key = $("run-key");
    key.textContent = "";
    LINES.filter((k) => ps.some((p) => by[p][k])).forEach((k) => key.appendChild(keyItem(k, true)));
    $("run-summary").textContent = `Capacity factor of each kind of plant, ${period === "fy" ? "financial" : "calendar"} years ${ps[0]} to ${ps[ps.length - 1]}: `
      + LINES.filter((k) => by[ps[ps.length - 1]][k]).map((k) => {
        const first = by[ps[0]][k] && by[ps[0]][k].capacity_factor_pct, last = `${num(by[ps[ps.length - 1]][k].capacity_factor_pct)}%`;
        return `${LABEL[k].toLowerCase()} ${first == null ? `${last} in ${ps[ps.length - 1]}` : `${num(first)}% then ${last}`}`;
      }).join("; ") + ".";
    const t = $("run-t");
    t.max = String(ps.length - 1); t.value = String(ps.indexOf(runAt)); t.setAttribute("aria-valuetext", runAt);
    $("run-caption").textContent = period === "fy" ? `Financial year ${runAt}` : runAt;
    const body = $("run-rows");
    body.textContent = "";
    for (const [k] of [...KINDS].reverse()) {
      const r = by[runAt][k];
      if (!r) continue;
      const tr = document.createElement("tr"), th = document.createElement("th");
      th.scope = "row";
      th.append(keyItem(k).firstChild, LABEL[k]);
      tr.appendChild(th);
      for (const [v, dp, suffix] of [[r.capacity_factor_pct, 0, "%"], [r.share_of_time_generating_pct, 0, "%"], [r.average_capacity_mw, 0, ""]]) {
        const td = document.createElement("td");
        td.className = "num"; td.textContent = v == null ? "–" : `${num(v, dp)}${suffix}`;
        tr.appendChild(td);
      }
      body.appendChild(tr);
    }
    // Gas, by each unit's technology in AEMO's registration list.
    const g = running.gas_by_technology, gb = g && (period === "fy" ? g.by_financial_year : g.by_year)[runAt];
    $("gas-box").hidden = !gb;
    if (gb) {
      $("gas-caption").textContent = `Gas, by technology, ${period === "fy" ? `financial year ${runAt}` : runAt}`;
      const rows = $("gas-rows");
      rows.textContent = "";
      for (const k of g.kinds) {
        const r = gb[k];
        if (!r) continue;
        const tr = document.createElement("tr"), th = document.createElement("th");
        th.scope = "row"; th.textContent = g.labels[k] || k;
        tr.appendChild(th);
        for (const [v, suffix] of [[r.capacity_factor_pct, "%"], [r.share_of_time_generating_pct, "%"], [r.average_capacity_mw, ""]]) {
          const td = document.createElement("td");
          td.className = "num"; td.textContent = v == null ? "–" : `${num(v, 0)}${suffix}`;
          tr.appendChild(td);
        }
        rows.appendChild(tr);
      }
    }
  }

  function drawStopped() {
    const body = $("stopped-body");
    body.textContent = "";
    for (const u of [...stopped.units].reverse()) {
      const row = document.createElement("tr");
      [fmtDate(u.last_generated), station(u.station), u.duid, REGION[u.region] || u.region, LABEL[u.kind] || u.kind, num(u.capacity_mw)].forEach((v, j) => {
        const c = document.createElement(j === 0 ? "th" : "td");
        if (j === 0) c.scope = "row";
        if (j === 5) c.className = "num";
        c.textContent = v;
        row.appendChild(c);
      });
      body.appendChild(row);
    }
  }

  // The headline: what has been built since 2011, and how hard coal ran in the last full financial year.
  function describe() {
    const ys = years(), tot = (k) => sum(ys.map((y) => built.by_year[y][k]));
    const fys = Object.keys(running.by_financial_year).filter((k) => running.by_financial_year[k]._months === 12).sort();
    const last = fys[fys.length - 1], r = running.by_financial_year[last] || {};
    const coal = [r.black_coal && `black coal plants ran at ${num(r.black_coal.capacity_factor_pct)}% of their capacity`,
      r.brown_coal && `brown coal plants at ${num(r.brown_coal.capacity_factor_pct)}%`].filter(Boolean);
    $("headline").textContent = `Since ${ys[0]}, ${gw(tot("wind"))} of wind farms, ${gw(tot("solar"))} of solar farms and ${gw(tot("battery"))} of batteries `
      + `have first sent power to the grid${coal.length ? `; in ${last}, ${coal.join(" and ")}` : ""}.`;
  }

  // Wind and solar output curtailed: what farms could have produced (AEMO's forecast, or what they offered if lower) less AEMO's dispatch targets.
  const REGION_NAME = { NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria", NEM: "All regions" };
  let curtail = null, curtailAt = null;
  const cell = (r) => (!r || r.curtailed_pct == null ? "–" : `${num(r.curtailed_pct, 1)}% (${num(r.curtailed_gwh, r.curtailed_gwh < 10 ? 1 : 0)} GWh)`);
  // A full year has all 12 months to 31 December; any other year is labelled with what it covers.
  const fullYears = () => Object.keys(curtail.by_year).filter((y) => curtail.by_year[y]._months === 12 && (curtail.by_year[y]._to || "").endsWith("-12-31")).sort();
  const shortDay = (iso) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(iso + "T00:00:00Z"));
  const yearLabel = (y) => {
    const r = curtail.by_year[y];
    if (fullYears().includes(y)) return y;
    const fromMonth = (n) => new Intl.DateTimeFormat("en-AU", { month: "short", timeZone: "UTC" }).format(new Date(Date.UTC(2000, n - 1, 1)));
    if (r._to && r._months === Number(r._to.slice(5, 7))) return `${y} (to ${shortDay(r._to)})`;             // January onwards, part way through
    if ((r._to || "").endsWith("-12-31")) return `${y} (from ${fromMonth(13 - r._months)})`;                  // starts part way, ends in December
    return `${y} (${r._months} months)`;
  };
  function drawCurtail() {
    const by = curtail.by_year, ys = Object.keys(by).sort(), full = fullYears();
    if (!curtailAt || !by[curtailAt]) curtailAt = full[full.length - 1] || ys[ys.length - 1];
    const rows = (body, items) => {
      body.textContent = "";
      for (const [label, r] of items) {
        const tr = document.createElement("tr"), th = document.createElement("th");
        th.scope = "row"; th.textContent = label; tr.appendChild(th);
        for (const k of ["wind", "solar"]) {
          // The share, with the energy on a second line so the table fits a phone.
          const td = document.createElement("td"), v = (r || {})[k];
          td.className = "num";
          td.textContent = !v || v.curtailed_pct == null ? "–" : `${num(v.curtailed_pct, 1)}%`;
          if (v && v.curtailed_pct != null) { const g = document.createElement("span"); g.className = "gwh"; g.textContent = `${num(v.curtailed_gwh, v.curtailed_gwh < 10 ? 1 : 0)} GWh`; td.appendChild(g); }
          tr.appendChild(td);
        }
        body.appendChild(tr);
      }
    };
    rows($("curtail-years"), ys.map((y) => [yearLabel(y), by[y].NEM]));
    const tabs = $("curtail-tabs");
    tabs.textContent = "";
    for (const y of ys) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.textContent = y; b.setAttribute("aria-selected", String(y === curtailAt));
      b.addEventListener("click", () => { curtailAt = y; drawCurtail(); });
      tabs.appendChild(b);
    }
    $("curtail-caption").textContent = `By region, ${yearLabel(curtailAt)}`;
    rows($("curtail-regions"), Object.keys(by[curtailAt]).filter((k) => !k.startsWith("_") && k !== "NEM").map((k) => [REGION_NAME[k] || k, by[curtailAt][k]]));
    const n = by[full[full.length - 1]] && by[full[full.length - 1]].NEM;
    $("curtail-lead").textContent = n ? `In ${full[full.length - 1]}, wind farms across the NEM had ${cell(n.wind)} of the output they could have produced `
      + `curtailed, and solar farms ${cell(n.solar)}: by network limits and by their own offers together.` : "";
    $("method-curtail").textContent = curtail.method;
  }

  function csv() {
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const head = ["Year", "First sent power", "Station", "Unit", "Region", "Kind of plant", "Registered MW", "MW added", "Takes over from"];
    const rows = built.units.filter((u) => Number(u.first_generated.slice(0, 4)) >= built.first_year).map((u) => [u.first_generated.slice(0, 4), u.first_generated,
      station(u.station), u.duid, u.region, LABEL[u.kind] || u.kind, u.capacity_mw, u.added_mw, (u.takes_over_from || []).join(" ")]);
    const a = $("built-csv");
    a.href = URL.createObjectURL(new Blob([[head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }));
    a.download = "nem-units-built-since-2011.csv";
  }

  async function start() {
    [built, running, stopped] = await Promise.all(["built", "running", "stopped"].map((f) => getJSON(`/data/record/${f}.json`)));
    const ys = years();
    year = ys.includes(location.hash.slice(1)) ? location.hash.slice(1) : ys[ys.length - 1];
    if (built.newest_reading && built.newest_reading.slice(0, 4) === year && ys.length > 1) year = ys[ys.length - 2];  // a full year first
    $("method-built").textContent = built.method;
    $("method-running").textContent = running.method;
    $("method-stopped").textContent = stopped.method;
    describe();
    drawBuilt();
    drawRunning();
    drawStopped();
    csv();
    // Curtailment comes from its own file, built with the record; the section shows once it's there.
    curtail = await getJSON("/data/record/curtailment.json").catch(() => null);
    if (curtail && curtail.by_year && Object.keys(curtail.by_year).length) { $("curtailed").hidden = false; drawCurtail(); }
    $("year-t").addEventListener("input", () => { year = years()[Number($("year-t").value)]; drawBuilt(); });
    $("run-t").addEventListener("input", () => { runAt = fullPeriods()[Number($("run-t").value)]; drawRunning(); });
    for (const b of $("periods").children) {
      b.addEventListener("click", () => {
        period = b.dataset.period;
        for (const o of $("periods").children) o.setAttribute("aria-selected", String(o === b));
        runAt = null;
        drawRunning();
      });
    }
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { drawBuilt(); drawRunning(); }, 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
