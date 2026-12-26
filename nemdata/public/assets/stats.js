// "Units and companies": one month's statistics from /data/bids/stats/ (index.json and the month's file),
// added up from the published bid files. A small chart of energy dispatched by fuel, with the average price
// each fuel's units received; then a table of units or companies that the visitor can sort by any column
// (nothing is ranked unless they sort it). Headlines talk about fuels and regions, never a company. It says
// what was offered and dispatched, never why. No other site is contacted.
(() => {
  const REGIONS = { all: "All regions", NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  const TABS = [["all", "All"], ["NSW1", "NSW"], ["QLD1", "QLD"], ["SA1", "SA"], ["TAS1", "TAS"], ["VIC1", "VIC"]];
  const FUELS = [["coal", "Coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["other", "Other"], ["battery", "Batteries"], ["wind", "Wind"], ["solar", "Solar farms"]];
  // The chart's bars, by kind (palette.js has their colours): energy sent out, then energy taken from the grid.
  const P = window.Palette;
  const MADE = [["black_coal", "Black coal"], ["brown_coal", "Brown coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["pumped_hydro", "Pumped hydro generating"], ["diesel", "Diesel and kerosene"],
    ["biomass", "Bioenergy"], ["other", "Other"], ["battery", "Batteries generating"], ["wind", "Wind"], ["solar", "Solar farms"]];
  const USED = [["battery_charging", "Batteries charging"], ["pumping", "Pumped hydro pumping"], ["load", "Other loads"]];
  // The generating units of the stations with pumps of their own: Wivenhoe, Shoalhaven and Kidston. Tumut 3's units count with
  // hydro: AEMO registers its pumps as a station apart, and its records don't say how much of its output was pumped water.
  const PUMPED = new Set(["W/HOE#1", "W/HOE#2", "SHGEN", "KIDSPHG1", "KIDSPHG2"]);
  const madeBy = (u) => (u.fuel === "coal" ? P.coalIn(u.region) : u.fuel === "hydro" ? (PUMPED.has(u.duid) ? "pumped_hydro" : "hydro")
    : /^liquid fuel/.test(u.fuel_detail || "") ? "diesel" : /^bioenergy/.test(u.fuel_detail || "") ? "biomass" : u.fuel || "other");
  // A load is a battery charging where its station has a battery: before two-way units, each battery's charging side was a load.
  const usedBy = (u, batteries) => (u.type === "BIDIRECTIONAL" || u.fuel === "battery" || batteries.has(u.station) ? "battery_charging" : u.fuel === "hydro" ? "pumping" : "load");
  const FUEL = Object.fromEntries(FUELS.map(([k, l]) => [k, l]));
  // The file's seven price ranges, shown in three groups.
  const GROUPS = [["Below $0", [0]], ["$0 to $50", [1]], ["$50 to $300", [2, 3]], ["$300 and above", [4, 5, 6]]];
  const NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  const cache = new Map();
  let index = null, month = null, data = null, region = "all", fuel = "all", view = "units", sortKey = null, sortDir = 1, all = false, find = "";
  // The table shows the first 20 rows of the sort chosen; "Show all" and the search box show more.
  const FIRST = 20;

  const num = (v, dp = 0) => (v == null || !Number.isFinite(v) ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v, dp = 2) => (v == null || !Number.isFinite(v) ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), dp)}`);
  const cents = (v) => {
    if (v == null) return "–";
    const c = Math.round(Math.round(Math.abs(v) * 100) / 10) / 100;
    return `${v < 0 && c > 0 ? "−" : ""}${c.toLocaleString("en-AU", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };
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
  const sum = (a) => a.reduce((x, v) => x + (v || 0), 0);
  const gwh = (mwh) => `${num(mwh / 1000, mwh < 10000 ? 1 : 0)} GWh`;
  const group = (mw) => GROUPS.map(([, ks]) => Math.round(sum(ks.map((k) => mw[k])) * 10) / 10);

  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    const j = await r.json();
    cache.set(path, j);
    return j;
  }

  // The rows shown: units in the region and fuel chosen, or companies added up from those units.
  function unitRows() {
    return data.units.filter((u) => (region === "all" || u.region === region) && (fuel === "all" || u.fuel === fuel));
  }
  function companyRows() {
    const by = new Map();
    for (const u of unitRows()) {
      const k = `${u.company || ""}`;
      const c = by.get(k) || { company: u.company, units: 0, energy_mwh: 0, revenue: 0, gen_rev: 0, offered: GROUPS.map(() => 0), regions: new Set() };
      c.units += 1;
      c.energy_mwh += u.energy_mwh || 0;
      c.revenue += u.revenue || 0;
      if (u.avg_price_received != null) c.gen_rev += u.avg_price_received * (u.energy_mwh || 0);
      group(u.offered_mw).forEach((v, i) => { c.offered[i] += v; });
      c.regions.add(u.region.replace(/1$/, ""));
      by.set(k, c);
    }
    return [...by.values()].map((c) => ({ ...c, avg_price_received: c.energy_mwh >= 1 ? c.gen_rev / c.energy_mwh : null,
      regions: [...c.regions].sort().join(", "), offered: c.offered.map((v) => Math.round(v * 10) / 10) }));
  }

  const COLUMNS = {
    units: [
      ["station", "Unit", (u) => NameCase.station(u.station) || u.duid, "text"], ["region", "Region", (u) => u.region.replace(/1$/, ""), "text"],
      ["fuel", "Fuel", (u) => `${FUEL[u.fuel] || "Other"}${u.fuel_detail ? `: ${u.fuel_detail}` : ""}`, "text"], ["company", "Company", (u) => u.company || "–", "text"],
      ["energy_mwh", "Energy dispatched, MWh", (u) => u.energy_mwh, "num"], ["ran_pct", "Ran, % of the time", (u) => u.ran_pct, "pct"],
      ["capacity_factor_pct", "Capacity factor, %", (u) => u.capacity_factor_pct, "pct"],
      ["avg_price_received", "Average price received, $/MWh", (u) => u.avg_price_received, "money"],
      ["revenue", "Estimated market revenue, $", (u) => u.revenue, "dollars"],
      ...GROUPS.map(([label], i) => [`offer${i}`, `On offer ${label.toLowerCase()}, MW`, (u) => group(u.offered_mw)[i], "mw"]),
    ],
    companies: [
      ["company", "Company", (c) => c.company || "–", "text"], ["units", "Units", (c) => c.units, "num"],
      ["regions", "Regions", (c) => c.regions, "text"], ["energy_mwh", "Energy dispatched, MWh", (c) => c.energy_mwh, "num"],
      ["avg_price_received", "Average price received, $/MWh", (c) => c.avg_price_received, "money"],
      ["revenue", "Estimated market revenue, $", (c) => c.revenue, "dollars"],
      ...GROUPS.map(([label], i) => [`offer${i}`, `On offer ${label.toLowerCase()}, MW`, (c) => c.offered[i], "mw"]),
    ],
  };
  const show = (v, kind) => (kind === "text" ? v : kind === "pct" ? num(v, 1) : kind === "money" ? money(v)
    : kind === "dollars" ? money(v, 0) : kind === "mw" ? num(v, 1) : num(v));

  // A row matches the search when its station, unit code or company contains every word typed.
  const matches = (r, words) => {
    const text = [r.station && NameCase.station(r.station), r.station, r.duid, r.company].filter(Boolean).join(" ").toLowerCase();
    return words.every((w) => text.includes(w));
  };

  function table() {
    const cols = COLUMNS[view];
    let rows = view === "units" ? unitRows() : companyRows();
    const words = find.toLowerCase().split(/\s+/).filter(Boolean);
    if (words.length) rows = rows.filter((r) => matches(r, words));
    if (!sortKey || !cols.some(([k]) => k === sortKey)) { sortKey = cols[0][0]; sortDir = 1; }
    const [, , get, kind] = cols.find(([k]) => k === sortKey);
    rows = [...rows].sort((a, b) => {
      const x = get(a), y = get(b);
      if (x == null && y == null) return 0;
      if (x == null) return 1;
      if (y == null) return -1;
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
    const total = rows.length, shown = all || words.length ? rows : rows.slice(0, FIRST);
    $("table-count").textContent = !total ? (words.length ? "Nothing matches that." : "")
      : shown.length < total ? `Showing ${shown.length} of ${total} ${view}, in the order chosen above.` : `${total} ${total === 1 ? view.replace(/s$/, "").replace(/ie$/, "y") : view}.`;
    $("show-all").hidden = shown.length >= total;
    $("show-all").textContent = `Show all ${total}`;
    for (const r of shown) {
      const row = document.createElement("tr");
      cols.forEach(([k, , g, kd], j) => {
        const cell = document.createElement(j === 0 ? "th" : "td");
        if (j === 0) cell.scope = "row";
        if (kd !== "text") cell.className = "num";
        if (view === "units" && k === "station") {
          const a = document.createElement("a");
          a.href = `/bids#${r.slug}/${month}-01`;
          a.textContent = g(r);
          const code = document.createElement("span");
          code.className = "muted"; code.textContent = ` ${r.duid}`;
          cell.append(a, code);
        } else cell.textContent = show(g(r), kd);
        row.appendChild(cell);
      });
      body.appendChild(row);
    }
    $("table-title").textContent = view === "units" ? `Units, ${fmtMonth(month)}` : `Companies, ${fmtMonth(month)}`;
    $("table-caption").textContent = `${view === "units" ? "Units" : "Companies"} in ${REGIONS[region]}${fuel === "all" ? "" : `, ${FUEL[fuel]}`}, ${fmtMonth(month)}`;
    offerCsv(cols, rows);
  }

  let csvUrl = null;
  function offerCsv(cols, rows) {
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const head = cols.map(([, l]) => l);
    if (view === "units") head.splice(1, 0, "AEMO's unit code");
    const lines = [head, ...rows.map((r) => {
      const vals = cols.map(([, , g]) => g(r));
      if (view === "units") vals.splice(1, 0, r.duid);
      return vals;
    })];
    const text = lines.map((l) => l.map(cell).join(",")).join("\r\n") + "\r\n";
    if (csvUrl) URL.revokeObjectURL(csvUrl);
    csvUrl = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    $("table-csv").href = csvUrl;
    $("table-csv").download = `nem-${view}-${region === "all" ? "nem" : region.toLowerCase().replace(/1$/, "")}${fuel === "all" ? "" : `-${fuel}`}-${month}.csv`;
  }

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
  }

  // Energy added up over groups of units, with the average price; groups with none are left out.
  const added = (units, groups, of, energy, price) => groups.map(([k, label]) => {
    const us = units.filter((u) => of(u) === k), e = sum(us.map((u) => u[energy])), rev = sum(us.map((u) => (u[price] || 0) * (u[energy] || 0)));
    return { k, label, e, price: e >= 1 ? rev / e : null };
  }).filter((r) => r.e >= 1);

  // Energy dispatched by kind, with each kind's average price received at the end of its bar; under it, the energy batteries
  // took to charge and pumped hydro to pump, with the average price paid.
  function chart() {
    const svg = $("chart");
    svg.textContent = "";
    const units = data.units.filter((u) => region === "all" || u.region === region);
    const batteries = new Set(units.filter((u) => u.fuel === "battery" && u.type !== "LOAD").map((u) => u.station));
    const made = added(units, MADE, madeBy, "energy_mwh", "avg_price_received"), used = added(units, USED, (u) => usedBy(u, batteries), "consumed_mwh", "avg_price_paid");
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, row = small ? 36 : 30, gap = used.length ? 34 : 0, H = 20 + (made.length + used.length) * row + gap + 10, L = small ? 116 : 196, R = small ? 124 : 250;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const max = Math.max(1, ...made.map((r) => r.e), ...used.map((r) => r.e));
    const draw = (r, y, words) => {
      const w = ((W - L - R) * r.e) / max, mid = r.label.length > 12 ? r.label.lastIndexOf(" ") : -1;
      // On a phone a long name takes two lines.
      for (const [text, dy] of small && mid > 0 ? [[r.label.slice(0, mid), 9], [r.label.slice(mid + 1), 25]] : [[r.label, 16]]) {
        el("text", { x: L - 8, y: y + dy, class: "tick", "text-anchor": "end" }, svg).textContent = text;
      }
      P.bar(svg, r.k, { x: L, y: y + 3, width: Math.max(1, w), height: 18 });
      el("text", { x: L + w + 6, y: y + 16, class: "tick" }, svg).textContent = small ? `${gwh(r.e)} · ${money(r.price, 0)}` : `${gwh(r.e)} · ${money(r.price)} per MWh${words}`;
    };
    made.forEach((r, i) => draw(r, 20 + i * row, ""));
    if (used.length) el("text", { x: 0, y: 20 + made.length * row + 20, class: "axis" }, svg).textContent = "Taken from the grid, and the average price paid";
    used.forEach((r, i) => draw(r, 20 + (made.length + i) * row + gap, " paid"));
    const total = sum(made.map((r) => r.e)), list = (rows, word) => rows.map((r) => `${r.label.toLowerCase()} ${gwh(r.e)} at an average ${money(r.price)} per MWh ${word}`).join("; ");
    $("chart-summary").textContent = `${REGIONS[region]}, ${fmtMonth(month)}: ${list(made, "received")}. Total ${gwh(total)}.`
      + (used.length ? ` Taken from the grid: ${list(used, "paid")}.` : "");
    return { rows: added(units, FUELS, (u) => u.fuel || "other", "energy_mwh", "avg_price_received"), total };
  }

  // The headline: the month's energy and the average price received across all units, by region; never a company.
  function describe(c) {
    const where = region === "all" ? "across the NEM" : `in ${REGIONS[region]}`;
    const rev = sum(c.rows.map((r) => (r.price || 0) * r.e)), avg = c.total >= 1 ? rev / c.total : null;
    const top = [...c.rows].sort((a, b) => b.e - a.e).slice(0, 2);
    $("headline").textContent = !c.total ? `No energy dispatched to units with bids ${where} in ${fmtMonth(month)}.`
      : `${inMonth(month, data && data.dispatch_to)}, AEMO dispatched ${gwh(c.total)} from units with bids ${where}, `
        + `most from ${top.map((r) => `${r.label.toLowerCase()} (${num((100 * r.e) / c.total)}%)`).join(" and ")}; `
        + `they received on average ${money(avg)} per MWh (${cents(avg)} cents a kWh).`;
  }

  async function load(m) {
    const months = index.months;
    month = months.includes(m) ? m : months[months.length - 1];
    data = await getJSON(`/data/bids/stats/${month}.json`);
    history.replaceState(null, "", `#${month}/${region}`);
    $("month").textContent = fmtMonth(month);
    const i = months.indexOf(month);
    $("prev").disabled = i <= 0;
    $("next").disabled = i >= months.length - 1;
    $("method").textContent = data.method;
    $("download").href = `/data/bids/stats/${month}.json`;
    $("datenote").hidden = true;
    render();
  }

  function render() {
    for (const b of $("regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    for (const b of $("views").children) b.setAttribute("aria-selected", String(b.dataset.view === view));
    history.replaceState(null, "", `#${month}/${region}`);
    describe(chart());
    table();
  }

  async function start() {
    for (const [k, label] of TABS) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = label; b.title = REGIONS[k];
      b.addEventListener("click", () => { region = k; all = false; render(); });
      $("regions").appendChild(b);
    }
    for (const [k, label] of [["all", "All fuels"], ...FUELS]) {
      const o = document.createElement("option");
      o.value = k; o.textContent = label;
      $("fuel").appendChild(o);
    }
    $("fuel").addEventListener("change", () => { fuel = $("fuel").value; all = false; table(); });
    $("show-all").addEventListener("click", () => { all = true; table(); });
    let ft = 0;
    $("find").addEventListener("input", () => { clearTimeout(ft); ft = setTimeout(() => { find = $("find").value; table(); }, 150); });
    for (const b of $("views").children) b.addEventListener("click", () => { view = b.dataset.view; sortKey = null; all = false; render(); });
    index = await getJSON("/data/bids/stats/index.json");
    if (index.rebuilt_note) $("archive-note").textContent = index.rebuilt_note;
    if (!index.months || !index.months.length) { $("headline").textContent = "No statistics are on hand yet."; return; }
    $("prev").addEventListener("click", () => load(index.months[index.months.indexOf(month) - 1]));
    $("next").addEventListener("click", () => load(index.months[index.months.indexOf(month) + 1]));
    const [m, r] = (location.hash.slice(1) || "").split("/");
    if (REGIONS[r]) region = r;
    await load(m);
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => data && describe(chart()), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
