// "Make a chart": a visitor types what they'd like to see, the fixed wording rules (chart-read.js) set the choices,
// and the visitor can change any of them. Drawn here from the data site's own files: the daily summaries
// (/data/summary/<region>/<year>.json) for anything over days, months or years; the day files (and today's live
// file) for 5-minute detail, a month at most; who set the price (/data/setters/series.json); what was built
// (/data/record/built.json). Six chart types: over time, by group, stacked by fuel, by hour of day, how often,
// and region against region. Nothing happens on hover: a slider moves a dashed line and a table gives that
// point's figures. The choices live in the address, so a link opens the same chart. No AI, and nothing the
// visitor types leaves the browser. No other site is contacted.
(() => {
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const REGIONS = ["nsw", "qld", "sa", "tas", "vic"];
  const RNAME = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria", nem: "The NEM (all five regions)" };
  const RID = { NSW1: "nsw", QLD1: "qld", SA1: "sa", TAS1: "tas", VIC1: "vic" };
  // Region colours: five categorical slots validated for the dark ground and colour-blind readers, always in this order.
  const RCOLOUR = { nsw: "#338ced", qld: "#e76624", sa: "#00a888", tas: "#d28e05", vic: "#e24d8b", nem: "#d9dde0" };
  // Fuels in the day chart's stacking order (bottom first); their colours are in palette.js, by kind.
  const P = window.Palette;
  const FUELS = [["coal", "Coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["other", "Other"], ["battery", "Batteries"], ["wind", "Wind"], ["solar", "Solar farms"], ["rooftop", "Rooftop solar"]];
  const FNAME = { ...Object.fromEntries(FUELS.map(([k, l]) => [k, l])), renewables: "Renewables (hydro, wind and solar farms)" };
  const RENEWABLES = "#4fb286";  // hydro, wind and solar farms in one figure: a colour of its own
  const RENEWABLE = ["hydro", "wind", "solar"];  // grid-scale; rooftop solar is its own choice
  // Charging and pumping is power taken from the grid: below zero, whichever way round the file gives it.
  const fuelOf = (row, fuel) => (fuel === "charging" ? (row.charging == null ? null : -Math.abs(row.charging)) : fuel === "renewables" ? (row.coal == null && row.wind == null ? null : RENEWABLE.reduce((a, k) => a + (row[k] || 0), 0)) : row[fuel]);
  const GRID_FUELS = ["coal", "gas", "hydro", "other", "battery", "wind", "solar"];
  // A fuel's series: its kind (for the colour) and name over the regions it's for. A region's coal is all black or all brown.
  function fuelSeries(f, regs, to) {
    const one = regs.length === 1 ? regs[0] : null, coals = new Set(regs.filter((r) => r !== "tas").map(P.coalIn));
    const kind = f === "coal" ? (coals.size === 1 ? [...coals][0] : "coal") : f === "charging" ? (one ? P.takesIn(one, to) : "charging") : f === "renewables" ? RENEWABLES : f;
    return { key: f, kind, name: f === "renewables" ? FNAME[f] : f === "hydro" ? P.hydroIn(one) : P.LABEL[kind], regs, fuel: f };
  }
  // Output by fuel: every fuel, the NEM's coal split into its two kinds by adding up the regions that burn each, then charging and pumping.
  const mixSeries = (regs, to) => [...FUELS.flatMap(([k]) => (k !== "coal" ? [fuelSeries(k, regs, to)]
    : regs.length === 1 ? (regs[0] === "tas" ? [] : [fuelSeries(k, regs, to)])
      : ["black_coal", "brown_coal"].map((kind) => ({ ...fuelSeries(k, regs.filter((r) => P.coalIn(r) === kind), to), key: kind })))), fuelSeries("charging", regs, to)];
  // Who set the price: its groups' kinds, and names that say which way a battery was going.
  const setterKind = (g) => (g === "loads" ? "load" : g);
  const setterName = (f, g) => (g === "battery" ? P.LABEL.battery : g === "hydro" ? P.hydroIn() : f.labels[g] || FNAME[g]);
  // What can be shown. unit5: the unit in 5-minute detail, where energy is shown as average MW.
  const MEASURES = {
    price: { label: "Price, weighted by demand", unit: "$/MWh" },
    price_avg: { label: "Price, plain average", unit: "$/MWh" },
    price_high: { label: "Highest 5-minute price", unit: "$/MWh" },
    price_low: { label: "Lowest 5-minute price", unit: "$/MWh" },
    demand_avg: { label: "Demand, average", unit: "MW" },
    demand_max: { label: "Demand, highest", unit: "MW" },
    demand_mwh: { label: "Electricity used (demand)", unit: "GWh", unit5: "MW" },
    mix: { label: "Output by fuel", unit: "GWh", unit5: "MW" },
    fuel: { label: "Output of a fuel", unit: "GWh", unit5: "MW" },
    fuel_share: { label: "A fuel's share of grid-scale output", unit: "%" },
    imports: { label: "Net imports (below zero: sent out)", unit: "GWh", unit5: "MW" },
    neg_share: { label: "How often the price was below $0", unit: "% of the time" },
    zero_share: { label: "How often the price was at or below $0 (AEMO's count)", unit: "% of the time" },
    high_share: { label: "How often the price was above $300", unit: "% of the time" },
    cap_share: { label: "How often the price was at the cap", unit: "% of the time" },
    setters: { label: "Who set the price", unit: "% of the time" },
    built: { label: "Capacity built", unit: "MW" },
  };
  const TIMES = { all: ["All day", null], morning: ["Morning, 6 to 10 am", [6, 10]], midday: ["Middle of the day, 10 am to 3 pm", [10, 15]],
    evening: ["Evening peak, 5 to 9 pm", [17, 21]], night: ["Night, 10 pm to 6 am", [22, 6]], daytime: ["Daytime, 6 am to 6 pm", [6, 18]] };
  const GROUPS = { auto: "Best fit", slot: "Each 5 minutes", hour: "Hour of day", day: "Each day", month: "Each month", year: "Each year", fy: "Each financial year" };
  const TYPES = { line: "Over time", bars: "By group", stacked: "Stacked by fuel", hour: "By hour of day", hist: "How often", compare: "Region against region" };
  const MAX_DETAIL_DAYS = 31;

  const num = (v, dp = 0) => (v == null || Number.isNaN(v) ? "–" : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const dpFor = (unit, v) => (unit === "$/MWh" ? 2 : unit.startsWith("%") ? 1 : unit === "GWh" && Math.abs(v) < 100 ? 1 : 0);
  const fmt = (unit, v) => (v == null ? "–" : unit === "$/MWh" ? `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}` : `${num(v, dpFor(unit, v))}${unit.startsWith("%") ? "%" : ` ${unit}`}`);
  const pad = (n) => String(n).padStart(2, "0");
  const addDays = (s, n) => new Date(Date.parse(s + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  const daysBetween = (a, b) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 864e5);
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
  const longDay = (s) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(s + "T00:00:00Z"));
  const shortDay = (s) => new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(s + "T00:00:00Z"));
  const monthWords = (m) => new Intl.DateTimeFormat("en-AU", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(m + "-01T00:00:00Z"));
  const fyOf = (d) => { const y = Number(d.slice(0, 4)), m = Number(d.slice(5, 7)); const e = m >= 7 ? y + 1 : y; return `${e - 1}-${String(e).slice(2)}`; };
  const clock = (i) => { const t = (i + 1) * 5, h = Math.floor(t / 60) % 24, m = t % 60; return `${h % 12 || 12}:${pad(m)} ${h < 12 ? "am" : "pm"}`; };
  const hourWords = (h) => `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;
  const inTime = (time, i) => {
    const r = TIMES[time] && TIMES[time][1];
    if (!r) return true;
    const h = Math.floor(i / 12);
    return r[0] < r[1] ? h >= r[0] && h < r[1] : h >= r[0] || h < r[1];
  };
  const cache = new Map();
  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const p = fetch(path, { headers: { Accept: "application/json" } }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    cache.set(path, p);
    return p;
  }

  let status = null, index = null, state = null, model = null, sel = 0, moveLine = () => {};

  // ---- Choices ----
  function defaults() {
    const last = (status && (status.newest_day || status.latest_day)) || addDays(marketToday(), -1);
    return { measure: "price", regions: ["nsw"], fuels: ["all"], from: addDays(last, -364), to: last, time: "all", group: "auto", type: "auto" };
  }
  function fromHash() {
    const h = new URLSearchParams(location.hash.slice(1)), s = defaults();
    if (MEASURES[h.get("m")]) s.measure = h.get("m");
    const r = (h.get("r") || "").split(",").filter((x) => REGIONS.includes(x) || x === "nem");
    if (r.length) s.regions = r.includes("nem") ? ["nem"] : r;
    const f = (h.get("fu") || "").split(",").filter((x) => FNAME[x] || x === "all");
    if (f.length) s.fuels = f;
    const ok = (d) => /^\d{4}-\d{2}-\d{2}$/.test(d || "") && !Number.isNaN(Date.parse(d));
    if (ok(h.get("f")) && ok(h.get("t")) && h.get("f") <= h.get("t")) { s.from = h.get("f"); s.to = h.get("t"); }
    if (TIMES[h.get("h")]) s.time = h.get("h");
    if (GROUPS[h.get("g")]) s.group = h.get("g");
    if (TYPES[h.get("c")]) s.type = h.get("c");
    return s;
  }
  function toHash(s) {
    const p = new URLSearchParams({ m: s.measure, r: s.regions.join(","), f: s.from, t: s.to });
    if (["fuel", "fuel_share", "setters", "built"].includes(s.measure) && !s.fuels.includes("all")) p.set("fu", s.fuels.join(","));
    if (s.time !== "all") p.set("h", s.time);
    if (s.group !== "auto") p.set("g", s.group);
    if (s.type !== "auto") p.set("c", s.type);
    return `#${p.toString()}`;
  }

  // The grouping and chart type that suit the choices, and what can't be done with them (said in words).
  function settle(s) {
    const days = daysBetween(s.from, s.to) + 1, notes = [];
    if (["fuel", "fuel_share"].includes(s.measure) && s.fuels.includes("all")) s = { ...s, fuels: ["wind"] };
    const detailOK = days <= MAX_DETAIL_DAYS;
    let group = s.group, type = s.type;
    if (s.measure === "setters") {
      if (!["month", "year", "fy"].includes(group)) group = days > 3 * 366 ? "year" : "month";
      if (s.time !== "all") notes.push("Who set the price is shown for whole days.");
      return { ...s, group, type: type === "compare" || s.regions.length > 1 ? "compare" : type === "line" || type === "bars" ? type : "stacked", detail: false, notes };
    }
    // What's built is for the whole NEM, so that's what the title says.
    if (s.measure === "built") {
      if (!s.regions.includes("nem")) notes.push("What's built is shown for the whole NEM.");
      return { ...s, regions: ["nem"], group: "year", type: type === "line" ? "line" : "stacked", detail: false, notes };
    }
    if (type === "hist") {
      if (s.time !== "all") notes.push("How often is worked out from whole days; the time of day isn't applied.");
      if (s.regions.length > 1) notes.push("How often is shown for one region at a time; showing the first.");
      if (["mix"].includes(s.measure)) notes.push("Output by fuel can't be shown as how often; choose one fuel.");
      return { ...s, regions: s.regions.slice(0, 1), group: "day", type: "hist", detail: false, notes };
    }
    if (group === "auto") group = days === 1 ? "slot" : type === "hour" ? "hour" : days <= 62 ? "day" : days <= 3 * 366 ? "month" : "year";
    if (type === "hour") group = "hour";
    if (group === "hour") type = "hour";
    if ((group === "slot" || group === "hour") && !detailOK) {
      notes.push(`5-minute and hour-by-hour detail covers ${MAX_DETAIL_DAYS} days at most; choose a shorter period for it.`);
      group = days <= 62 ? "day" : "month";
      if (type === "hour") type = "auto";
    }
    if (group === "slot" && days > 1) group = "day";
    let detail = group === "slot" || group === "hour";
    if (s.time !== "all") {
      if (detailOK) detail = true;
      else notes.push(`Times of day need ${MAX_DETAIL_DAYS} days or fewer; shown for whole days.`);
    }
    if (s.regions.includes("nem") && s.measure === "imports") notes.push("The NEM's regions trade with each other, so its net imports are close to zero; choose a region.");
    if (s.regions.includes("nem") && s.measure === "demand_max" && !detail) notes.push("The NEM's highest demand needs 5-minute figures; over a longer period this shows the five regions' highest added up, which can be higher.");
    if (type === "auto") type = s.regions.length > 1 ? "compare" : s.measure === "mix" ? "stacked" : ["year", "fy"].includes(group) ? "bars" : "line";
    if (type === "stacked" && s.measure !== "mix") type = "bars";
    if (type === "compare" && s.regions.length < 2) type = "line";
    if (s.regions.length > 1 && s.measure === "mix") { notes.push(`Output by fuel is shown for one region at a time: ${RNAME[s.regions[0]]}.`); s = { ...s, regions: s.regions.slice(0, 1) }; }
    if (s.measure === "fuel_share" && detail && group === "slot") notes.push("Shares are of grid-scale output; rooftop solar isn't included.");
    return { ...s, group, type, detail, notes };
  }

  // ---- Figures ----
  const yearsOf = (from, to) => { const out = []; for (let y = Number(from.slice(0, 4)); y <= Number(to.slice(0, 4)); y += 1) out.push(y); return out; };
  // Daily rows for one region from the summaries: [{date, ...columns, mwh: {...}}].
  async function summaryRows(r, from, to) {
    const files = await Promise.all(yearsOf(from, to).map((y) => getJSON(`/data/summary/${r}/${y}.json`)));
    const rows = [];
    for (const f of files) {
      if (!f) continue;
      f.dates.forEach((d, i) => {
        if (d < from || d > to) return;
        const row = { date: d, mwh: {} };
        for (const k of ["price_avg", "price_weighted", "price_high", "price_low", "price_energy", "demand_avg", "demand_max", "demand_mwh", "intervals", "below_0", "above_300", "at_cap", "output_intervals"]) row[k] = f[k] ? f[k][i] : null;
        for (const k of Object.keys(f.mwh || {})) row.mwh[k] = f.mwh[k][i];
        rows.push(row);
      });
    }
    return rows;
  }
  // 5-minute figures for one region and day, from the day file (today: the live file).
  async function dayFile(r, d) {
    if (d === marketToday()) return getJSON(`/data/live/day/${r}/${d}.json`);
    return getJSON(`/data/day/${r}/${d}.json`);
  }
  const daysIn = (g, k) => (g === "month" ? new Date(Date.UTC(Number(k.slice(0, 4)), Number(k.slice(5, 7)), 0)).getUTCDate()
    : g === "year" ? daysBetween(`${k}-01-01`, `${k}-12-31`) + 1 : g === "fy" ? daysBetween(`${k.slice(0, 4)}-07-01`, `${Number(k.slice(0, 4)) + 1}-06-30`) + 1 : 1);
  const groupKey = (g, d) => (g === "month" ? d.slice(0, 7) : g === "year" ? d.slice(0, 4) : g === "fy" ? fyOf(d) : d);
  const groupLabel = (g, k) => (g === "month" ? monthWords(k) : g === "fy" ? `Financial year ${k}` : g === "year" ? k : g === "hour" ? `${hourWords(Number(k))} to ${hourWords((Number(k) + 1) % 24)}` : g === "slot" ? clock(Number(k)) : longDay(k));
  const tickLabel = (g, k) => (g === "month" ? new Intl.DateTimeFormat("en-AU", { month: "short", year: "2-digit", timeZone: "UTC" }).format(new Date(k + "-01T00:00:00Z"))
    : g === "day" ? new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(k + "T00:00:00Z"))
      : g === "hour" ? hourWords(Number(k)) : g === "slot" ? clock(Number(k) - 1).replace(":00", "") : k);

  // One value from a list of daily rows (one region's, or every region's for the NEM).
  function fromDays(m, rows, fuel, multi) {
    const sum = (f) => rows.reduce((a, r) => { const v = f(r); return v == null ? a : (a ?? 0) + v; }, null);
    const vals = (f) => rows.map(f).filter((v) => v != null);
    switch (m) {
      case "price": { const e = sum((r) => (r.price_weighted != null && r.price_energy ? r.price_energy : null)); return e ? sum((r) => (r.price_weighted != null && r.price_energy ? r.price_weighted * r.price_energy : null)) / e : null; }
      case "price_avg": { const v = vals((r) => r.price_avg); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; }
      case "price_high": { const v = vals((r) => r.price_high); return v.length ? Math.max(...v) : null; }
      case "price_low": { const v = vals((r) => r.price_low); return v.length ? Math.min(...v) : null; }
      case "demand_avg": {
        if (!multi) { const v = vals((r) => r.demand_avg); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; }
        const byDay = {}; for (const r of rows) if (r.demand_avg != null) byDay[r.date] = (byDay[r.date] || 0) + r.demand_avg;
        const v = Object.values(byDay); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
      }
      case "demand_max": {
        if (!multi) { const v = vals((r) => r.demand_max); return v.length ? Math.max(...v) : null; }
        const byDay = {}; for (const r of rows) if (r.demand_max != null) byDay[r.date] = (byDay[r.date] || 0) + r.demand_max;
        const v = Object.values(byDay); return v.length ? Math.max(...v) : null;
      }
      case "demand_mwh": { const v = sum((r) => r.demand_mwh); return v == null ? null : v / 1000; }
      case "fuel": case "mix": { const v = sum((r) => fuelOf(r.mwh, fuel)); return v == null ? null : v / 1000; }
      case "imports": { const v = sum((r) => r.mwh.net_imports); return v == null ? null : v / 1000; }
      case "fuel_share": {
        const tot = sum((r) => (r.mwh.coal == null ? null : GRID_FUELS.reduce((a, k) => a + (r.mwh[k] || 0), 0)));
        return tot ? (100 * sum((r) => (r.mwh.coal == null ? null : fuelOf(r.mwh, fuel) || 0))) / tot : null;
      }
      case "neg_share": case "zero_share": case "high_share": case "cap_share": {
        const col = { neg_share: "below_0", zero_share: "at_or_below_0", high_share: "above_300", cap_share: "at_cap" }[m], n = sum((r) => (r[col] == null ? null : r.intervals));
        return n ? (100 * sum((r) => r[col])) / n : null;
      }
      default: return null;
    }
  }

  // One value from 5-minute figures: `pts` is a list of {p, d, f: {fuel: MW}, imp} for the intervals in the group.
  function fromIntervals(m, pts, fuel) {
    const v = (f) => pts.map(f).filter((x) => x != null);
    const mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : null);
    switch (m) {
      case "price": { const ok = pts.filter((q) => q.p != null && q.d); const e = ok.reduce((a, q) => a + q.d, 0); return e ? ok.reduce((a, q) => a + q.p * q.d, 0) / e : null; }
      case "price_avg": return mean(v((q) => q.p));
      case "price_high": { const a = v((q) => q.p); return a.length ? Math.max(...a) : null; }
      case "price_low": { const a = v((q) => q.p); return a.length ? Math.min(...a) : null; }
      case "demand_avg": case "demand_mwh": return mean(v((q) => q.d));
      case "demand_max": { const a = v((q) => q.d); return a.length ? Math.max(...a) : null; }
      case "fuel": case "mix": return mean(v((q) => (q.f ? fuelOf(q.f, fuel) : null)));
      case "imports": return mean(v((q) => q.imp));
      case "fuel_share": { const ok = pts.filter((q) => q.f && q.f.coal != null); const t = ok.reduce((a, q) => a + GRID_FUELS.reduce((s, k) => s + (q.f[k] || 0), 0), 0); return t ? (100 * ok.reduce((a, q) => a + (fuelOf(q.f, fuel) || 0), 0)) / t : null; }
      case "neg_share": case "zero_share": case "high_share": case "cap_share": {
        const a = v((q) => q.p); if (!a.length) return null;
        // The cap: AEMO's market price cap in force on the day (from the summaries), as the summaries count it.
        const ok = pts.filter((q) => q.p != null);
        if (m === "cap_share" && !ok.some((q) => q.cap != null)) return null;  // no cap on hand for these days: no figure, never 0%
        const hit = ok.filter((q) => (m === "neg_share" ? q.p < 0 : m === "zero_share" ? q.p <= 0 : m === "high_share" ? q.p > 300 : q.cap != null && q.p >= q.cap - 0.005));
        return (100 * hit.length) / ok.length;
      }
      default: return null;
    }
  }

  // The intervals of a day for the regions chosen (the NEM: all five added up, prices weighted by demand).
  function intervals(files) {
    const n = 288, out = [];
    for (let i = 0; i < n; i += 1) {
      let pd = 0, d = 0, any = false, plain = [], f = {}, fok = true, imp = 0;
      for (const df of files) {
        if (!df) continue;
        const p = df.price[i], dem = df.demand[i];
        if (p != null) { plain.push(p); any = true; if (dem) { pd += p * dem; } }
        if (dem != null) d += dem;
        for (const [k] of FUELS) {
          let mw = k === "rooftop" ? (df.rooftop_solar && df.rooftop_solar.mw ? df.rooftop_solar.mw[Math.floor(i / 6)] : null) : df.output && df.output[k] ? df.output[k][i] : null;
          if (k !== "rooftop" && mw == null) fok = false;
          if (mw != null) f[k] = (f[k] || 0) + mw;
        }
        if (df.charging && df.charging[i] != null) f.charging = (f.charging || 0) + df.charging[i];
        if (df.net_imports && df.net_imports[i] != null) imp += df.net_imports[i];
      }
      if (!any) { out.push({ p: null, d: null, f: null, imp: null }); continue; }
      out.push({ p: files.length > 1 ? (d ? pd / d : null) : plain[0], d: d || null, f: fok ? f : null, imp });
    }
    return out;
  }

  // Builds the chart's model: { keys, labels, series: [{key, name, kind, values}], unit, group, type, title, notes }.
  async function build(s) {
    const m = s.measure, M = MEASURES[m], regions = s.regions;
    const unit = s.detail && M.unit5 ? M.unit5 : M.unit;
    const multi = regions.includes("nem");
    const regs = multi ? REGIONS : regions;
    if (m === "setters") return setters(s);
    if (m === "built") return built(s);
    // Series: one per region compared, else one per fuel (mix: every fuel; fuel: those chosen), else one.
    const fuelList = ["fuel", "fuel_share"].includes(m) ? s.fuels : [null];
    const seriesOf = m === "mix" ? mixSeries(regs, s.to) : s.regions.length > 1 ? s.regions.map((r) => ({ key: r, name: RNAME[r], kind: RCOLOUR[r], regs: [r], fuel: fuelList[0] }))
      : fuelList.map((f) => (f ? fuelSeries(f, regs, s.to) : { key: "v", name: RNAME[regions[0]], kind: RCOLOUR[regions[0]], regs, fuel: f }));
    const keys = [], groups = new Map();
    const want = (k) => { if (!groups.has(k)) { groups.set(k, {}); keys.push(k); } return groups.get(k); };
    if (s.detail) {
      const dates = []; for (let d = s.from; d <= s.to; d = addDays(d, 1)) dates.push(d);
      const need = [...new Set(seriesOf.flatMap((x) => x.regs))];
      const files = {};
      await Promise.all(need.flatMap((r) => dates.map(async (d) => { files[`${r}/${d}`] = await dayFile(r, d); })));
      if (s.group === "hour") for (let h = 0; h < 24; h += 1) want(String(h));
      // The market price cap in force each day, from the summaries' list of caps.
      let caps = [];
      if (m === "cap_share") {
        const f = (await Promise.all(yearsOf(s.from, s.to).map((y) => getJSON(`/data/summary/${need[0]}/${y}.json`)))).find((x) => x && x.caps);
        caps = f ? f.caps : [];
      }
      const capOn = (d) => { let c = null; for (const [from, v] of caps) if (from <= d) c = v; return c; };
      for (const d of dates) {
        for (const x of seriesOf) {
          const pts = intervals(x.regs.map((r) => files[`${r}/${d}`]).filter(Boolean));
          if (!pts.length || pts.every((q) => q.p == null)) continue;
          const cap = m === "cap_share" ? capOn(d) : null;
          pts.forEach((q, i) => {
            if (!inTime(s.time, i)) return;
            if (cap != null) q.cap = cap;
            const k = s.group === "slot" ? String(i + 1) : s.group === "hour" ? String(Math.floor(i / 12)) : groupKey(s.group, d);
            const g = want(k);
            (g[x.key] = g[x.key] || []).push(q);
          });
        }
      }
      if (s.group === "slot") keys.sort((a, b) => Number(a) - Number(b));
      else if (s.group !== "hour") keys.sort();
      const series = seriesOf.map((x) => ({ ...x, values: keys.map((k) => (groups.get(k)[x.key] ? fromIntervals(m, groups.get(k)[x.key], x.fuel) : null)) }));
      return finish(s, keys, series, unit);
    }
    const rows = {};
    await Promise.all([...new Set(seriesOf.flatMap((x) => x.regs))].map(async (r) => { rows[r] = await summaryRows(r, s.from, s.to); }));
    for (const x of seriesOf) {
      for (const r of x.regs) for (const row of rows[r] || []) { const g = want(groupKey(s.group, row.date)); (g[x.key] = g[x.key] || []).push(row); }
    }
    keys.sort();
    const series = seriesOf.map((x) => ({ ...x, values: keys.map((k) => (groups.get(k)[x.key] ? fromDays(m, groups.get(k)[x.key], x.fuel, x.regs.length > 1) : null)) }));
    // A month, year or financial year with fewer days than the calendar's (the period's ends, or AEMO's records) is a part period.
    const part = new Set();
    if (["month", "year", "fy"].includes(s.group)) {
      for (const k of keys) {
        const days = new Set(Object.values(groups.get(k)).flat().map((r) => r.date)).size;
        if (days < daysIn(s.group, k) - 1) part.add(k);
      }
    }
    s.part = part;
    // The weighted price needs AEMO's native demand, which comes a day or two after the prices: such a day's weighted
    // price is pending, left out of the weighted figures until it's in, and said so.
    if (m === "price") {
      const pending = [...new Set(Object.values(rows).flat().filter((r) => r.price_avg != null && (r.price_weighted == null || !r.price_energy)).map((r) => r.date))].sort();
      if (pending.length) s.notes = [...(s.notes || []), `The weighted price for ${pending.length === 1 ? longDay(pending[0]) : `${pending.length} days (the newest ${longDay(pending[pending.length - 1])})`} is pending: AEMO's demand figures for it come a day or two after the prices, so it is left out until then.`];
    }
    // How often: the distribution of daily values (one region or the NEM).
    if (s.type === "hist") {
      const daily = [];
      const byDay = new Map();
      for (const r of seriesOf[0].regs) for (const row of rows[r] || []) { if (!byDay.has(row.date)) byDay.set(row.date, []); byDay.get(row.date).push(row); }
      for (const [, rs] of [...byDay].sort()) daily.push(fromDays(m, rs, seriesOf[0].fuel, rs.length > 1));
      return finish(s, keys, series, unit, daily.filter((v) => v != null));
    }
    return finish(s, keys, series, unit);
  }

  async function setters(s) {
    const f = await getJSON("/data/setters/series.json");
    if (!f) return { error: "Who set the price isn't on hand right now." };
    const months = f.months.filter((k) => k >= s.from.slice(0, 7) && k <= s.to.slice(0, 7));
    const keys = [...new Set(months.map((k) => groupKey(s.group, `${k}-01`)))].sort();
    const ids = s.regions.includes("nem") ? Object.keys(RID) : s.regions.map((r) => Object.keys(RID).find((k) => RID[k] === r));
    const avg = (ms, id, g) => { const v = ms.map((k) => ((f.series[k] || {})[id] || {})[g] ?? 0); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
    const inKey = (k) => months.filter((x) => groupKey(s.group, `${x}-01`) === k);
    let series;
    const one = s.fuels && !s.fuels.includes("all") ? s.fuels[0] : null;
    if (one && s.type !== "compare") {
      series = [{ key: one, name: `${setterName(f, one)}, ${s.regions.includes("nem") ? "the NEM" : RNAME[s.regions[0]]}`, kind: setterKind(one),
        values: keys.map((k) => { const v = ids.map((id) => avg(inKey(k), id, one)); return v.reduce((a, b) => a + b, 0) / v.length; }) }];
      return finish({ ...s, type: s.type === "bars" ? "bars" : "line" }, keys, series, "% of the time");
    }
    if (s.type === "compare") {
      const g = one || "coal";
      series = s.regions.filter((r) => r !== "nem").map((r) => { const id = Object.keys(RID).find((k) => RID[k] === r); return { key: r, name: RNAME[r], kind: RCOLOUR[r], values: keys.map((k) => avg(inKey(k), id, g)) }; });
    } else {
      series = f.groups.map((g) => ({ key: g, name: setterName(f, g), kind: setterKind(g),
        values: keys.map((k) => { const v = ids.map((id) => avg(inKey(k), id, g)); return v.reduce((a, b) => a + b, 0) / v.length; }) }))
        .filter((x) => x.values.some((v) => v > 0.05));
    }
    return finish(s, keys, series, "% of the time");
  }

  async function built(s) {
    const f = await getJSON("/data/record/built.json");
    if (!f) return { error: "What's built isn't on hand right now." };
    const keys = Object.keys(f.by_year).filter((y) => y >= s.from.slice(0, 4) && y <= s.to.slice(0, 4)).sort();
    const want = s.fuels && !s.fuels.includes("all") ? s.fuels : null;
    const kinds = f.kinds.filter((k) => !want || want.includes(k) || (k.endsWith("coal") && want.includes("coal")));
    const series = kinds.map((k) => ({ key: k, name: f.labels[k], kind: k, values: keys.map((y) => f.by_year[y][k] || 0) })).filter((x) => x.values.some((v) => v > 0));
    return finish({ ...s, type: s.type === "line" ? "line" : "stacked" }, keys, series, "MW");
  }

  function finish(s, keys, series, unit, daily = null) {
    if (s.measure === "mix") series = series.filter((x) => x.fuel !== "charging" || x.values.some((v) => v));  // none taken from the grid: no row for it
    return { s, keys, series, unit, group: s.group, type: s.type, daily, notes: s.notes };
  }

  // ---- Drawing ----
  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }
  function ticks(lo, hi, most = 6) {
    if (lo === hi) { hi = lo + 1; }
    const span = hi - lo, raw = span / most, mag = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 2.5, 5, 10].map((x) => x * mag).find((x) => span / x <= most) || 10 * mag;
    const out = []; for (let v = Math.floor(lo / step) * step; v <= hi + step * 0.999; v += step) { out.push(Math.round(v * 1e6) / 1e6); if (v >= hi) break; }
    return out;
  }

  function draw() {
    const svg = $("chart");
    svg.textContent = "";
    const W = Math.max(320, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 340 : 400, L = small ? 56 : 70, R = 12, T = 30, B = H - 40;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const md = model;
    if (md.type === "hist") return drawHist(svg, W, H, L, R, T, B, small);
    const n = md.keys.length, stacked = md.type === "stacked";
    const bars = md.type === "bars" || stacked;
    const step = (W - L - R) / Math.max(1, bars ? n : n - 1);
    const x = (i) => (bars ? L + step * (i + 0.5) : L + step * i);
    let lo = 0, hi = 0;
    if (stacked) {
      for (let i = 0; i < n; i += 1) {
        let up = 0, down = 0;
        for (const s of md.series) { const v = s.values[i] || 0; if (v >= 0) up += v; else down += v; }
        hi = Math.max(hi, up); lo = Math.min(lo, down);
      }
    } else {
      const all = md.series.flatMap((s) => s.values).filter((v) => v != null);
      if (!all.length) { el("text", { x: L, y: T + 30, class: "tick" }, svg).textContent = "No figures for these choices."; moveLine = () => {}; return; }
      lo = Math.min(0, ...all); hi = Math.max(0, ...all);
      if (md.unit === "$/MWh" && lo > 0) lo = 0;
    }
    const yt = ticks(lo, hi), ylo = yt[0], yhi = yt[yt.length - 1];
    const y = (v) => B - ((v - ylo) * (B - T)) / (yhi - ylo || 1);
    for (const t of yt) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t, Math.abs(yhi - ylo) < 5 ? 1 : 0);
    }
    el("text", { x: 0, y: T - 14, class: "axis" }, svg).textContent = md.unit;
    // Labels along the bottom: about one per 70 px.
    const every = Math.max(1, Math.ceil(n / Math.floor((W - L - R) / (small ? 60 : 72))));
    md.keys.forEach((k, i) => {
      if (i % every) return;
      el("text", { x: x(i), y: B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = tickLabel(md.group, k);
    });
    if (bars) {
      const bw = Math.max(1, step * (md.series.length > 1 && !stacked ? 0.8 / md.series.length : 0.72));
      for (let i = 0; i < n; i += 1) {
        let up = 0, down = 0;
        md.series.forEach((s, j) => {
          const v = s.values[i];
          if (v == null) return;
          let y0, y1, bx;
          if (stacked) { if (v >= 0) { y0 = up; up += v; y1 = up; } else { y0 = down; down += v; y1 = down; } bx = x(i) - bw / 2; }
          else { y0 = 0; y1 = v; bx = x(i) - (bw * md.series.length) / 2 + j * bw; }
          const top = y(Math.max(y0, y1)), h = Math.max(stacked ? 0 : 1, Math.abs(y(y0) - y(y1)));
          P.bar(svg, s.kind, { x: bx, y: top, width: Math.max(1, bw - (stacked ? 0 : 1)), height: h, class: "bar" });
        });
      }
    } else {
      for (const s of md.series) {
        let d = "", pen = false;
        s.values.forEach((v, i) => { if (v == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; });
        P.line(svg, s.kind, d, { class: "pline" });
      }
    }
    const pick = el("line", { x1: 0, x2: 0, y1: T - 6, y2: B, class: "pickline" }, svg);
    moveLine = (i) => { pick.setAttribute("x1", x(i).toFixed(1)); pick.setAttribute("x2", x(i).toFixed(1)); };
    moveLine(sel);
  }

  // How often: how many days fell in each band of the measure.
  function bins(vals) {
    const sorted = [...vals].sort((a, b) => a - b), q = (p) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))];
    let lo = sorted[0], hi = sorted[sorted.length - 1];
    const cutHi = hi > q(0.98) * 1.5 && sorted.length > 20, cutLo = lo < q(0.02) - Math.abs(q(0.02)) * 0.5 && sorted.length > 20;
    if (cutHi) hi = q(0.98);
    if (cutLo) lo = q(0.02);
    const t = ticks(lo, hi, 14), out = [];
    for (let i = 0; i < t.length - 1; i += 1) out.push({ a: t[i], b: t[i + 1], n: 0, open: (cutLo && i === 0 ? "lo" : "") + (cutHi && i === t.length - 2 ? "hi" : "") });
    for (const v of vals) { let i = out.findIndex((o) => v < o.b); if (i < 0) i = out.length - 1; if (v < out[0].a) i = 0; out[i].n += 1; }
    return out;
  }
  function drawHist(svg, W, H, L, R, T, B, small) {
    const md = model, bs = md.bins, n = bs.length, step = (W - L - R) / n;
    const yt = ticks(0, Math.max(1, ...bs.map((b) => b.n))), yhi = yt[yt.length - 1];
    const y = (v) => B - (v * (B - T)) / yhi;
    for (const t of yt) {
      el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: y(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: T - 14, class: "axis" }, svg).textContent = "Days";
    const every = Math.max(1, Math.ceil(n / Math.floor((W - L - R) / (small ? 56 : 70))));
    bs.forEach((b, i) => {
      P.bar(svg, md.series[0].kind, { x: L + step * i + 1, y: y(b.n), width: Math.max(1, step - 2), height: B - y(b.n), class: "bar" });
      if (!(i % every)) el("text", { x: L + step * i, y: B + 20, class: "tick", "text-anchor": "middle" }, svg).textContent = num(b.a, Math.abs(bs[1] ? bs[1].a - bs[0].a : 1) < 1 ? 1 : 0);
    });
    const pick = el("line", { x1: 0, x2: 0, y1: T - 6, y2: B, class: "pickline" }, svg);
    moveLine = (i) => { const px = L + step * (i + 0.5); pick.setAttribute("x1", px.toFixed(1)); pick.setAttribute("x2", px.toFixed(1)); };
    moveLine(sel);
  }

  // ---- The chosen point, the words, the key ----
  const binLabel = (b, unit) => (b.open === "lo" ? `Below ${fmt(unit, b.b)}` : b.open === "hi" ? `${fmt(unit, b.a)} or more` : `${fmt(unit, b.a)} to ${fmt(unit, b.b)}`);
  const drawnAsLines = () => ["line", "compare", "hour"].includes(model.type);
  function pointCount() { return model.type === "hist" ? model.bins.length : model.keys.length; }
  function table() {
    const md = model, body = $("point-rows");
    body.textContent = "";
    const line = drawnAsLines(), row = (label, value, kind) => {
      const tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td");
      th.scope = "row";
      if (kind) th.appendChild(P.swatch(kind, line));
      th.append(label); td.className = "num"; td.textContent = value; tr.append(th, td); body.appendChild(tr);
    };
    if (md.type === "hist") {
      const b = md.bins[sel];
      $("point-caption").textContent = binLabel(b, md.unit);
      row("Days", num(b.n));
      row("Share of the days", `${num((100 * b.n) / md.daily.length, 1)}%`);
    } else {
      $("point-caption").textContent = labelOf(md, md.keys[sel]);
      for (const s of md.series) row(s.name, fmt(md.unit, s.values[sel]), s.kind);
      if (md.type === "stacked" && md.series.length > 1) {
        const out = md.series.filter((s) => s.fuel !== "charging");  // what was sent out: power taken from the grid isn't netted off
        row(out.length < md.series.length ? "Total output" : "Total", fmt(md.unit, out.reduce((a, s) => a + (s.values[sel] || 0), 0)));
      }
    }
    if (window.howto) window.howto("chart-howto-now", nowWords());
  }
  function select(i) {
    sel = Math.max(0, Math.min(pointCount() - 1, Math.round(i)));
    $("point-t").value = String(sel);
    moveLine(sel);
    table();
    $("point-t").setAttribute("aria-valuetext", $("point-caption").textContent);
  }
  function key() {
    const ul = $("key");
    ul.textContent = "";
    for (const s of model.series) {
      const li = document.createElement("li");
      li.append(P.swatch(s.kind, drawnAsLines()), s.name);
      ul.appendChild(li);
    }
    ul.hidden = model.series.length < 2;
  }
  // The line under the chart: the highest, lowest and average of what's shown, and when.
  // The measure as drawn, with the fuels it's for where it's for some.
  function measureWords(s) {
    const some = s.fuels && s.fuels.length && !s.fuels.includes("all");
    const names = some ? s.fuels.map((f) => (FNAME[f] || f).toLowerCase()).join(" and ") : "";
    if (s.measure === "fuel" && some) return `Output of ${names}`;
    if (s.measure === "fuel_share" && some) return `Share of grid-scale output: ${names}`;
    if (["setters", "built"].includes(s.measure) && some) return `${MEASURES[s.measure].label}: ${names}`;
    return MEASURES[s.measure].label;
  }

  function sentence() {
    const md = model, s = md.s, where = s.regions.includes("nem") ? "the NEM" : s.regions.map((r) => RNAME[r]).join(", ");
    const span = s.from === s.to ? longDay(s.from) : `${longDay(s.from)} to ${longDay(s.to)}`;
    const time = s.time !== "all" && s.detail ? `, ${TIMES[s.time][0].toLowerCase()}` : "";
    const head = `${measureWords(s)}, ${where}, ${span}${time}.`;
    if (md.type === "hist") {
      const v = md.daily, mid = [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
      return `${head} ${num(v.length)} days; half were below ${fmt(md.unit, mid)} and half above.`;
    }
    if (md.series.length !== 1) return head;
    let vals = md.series[0].values.map((v, i) => [v, i]).filter(([v]) => v != null);
    if (!vals.length) return `${head} No figures for these choices.`;
    // Highest and lowest among whole periods, where there are any: a part year isn't compared with whole ones.
    const whole = vals.filter(([, i]) => !(md.s.part && md.s.part.has(md.keys[i])));
    if (whole.length) vals = whole;
    const hiP = vals.reduce((a, b) => (b[0] > a[0] ? b : a)), loP = vals.reduce((a, b) => (b[0] < a[0] ? b : a));
    const among = whole.length && md.s.part && md.s.part.size ? " Part periods, marked in the table, are left out of the highest and lowest." : "";
    return `${head} Highest: ${fmt(md.unit, hiP[0])} (${labelOf(md, md.keys[hiP[1]])}); lowest: ${fmt(md.unit, loP[0])} (${labelOf(md, md.keys[loP[1]])}).${among}`;
  }
  const labelOf = (md, k) => `${groupLabel(md.group, k)}${md.s.part && md.s.part.has(k) ? " (part)" : ""}`;
  function nowWords() {
    const md = model;
    if (md.type === "hist") { const b = md.bins[sel]; return `The bar for ${binLabel(b, md.unit)} is ${num(b.n)} days high: ${num((100 * b.n) / md.daily.length, 1)}% of the ${num(md.daily.length)} days.`; }
    const at = labelOf(md, md.keys[sel]);
    const parts = md.series.filter((s) => s.values[sel] != null && !(md.type === "stacked" && Math.abs(s.values[sel]) < 0.05)).map((s) => `${s.name} ${fmt(md.unit, s.values[sel])}`);
    return parts.length ? `${at}: ${parts.join("; ")}.` : `${at}: no figures.`;
  }
  // "How to read this chart": fixed steps for the chart type and measure.
  function howtoSteps() {
    const md = model, s = md.s, M = MEASURES[s.measure], steps = [];
    const along = { slot: "each 5 minutes of the day, NEM time (AEST, no daylight saving)", hour: "each hour of the day, NEM time, averaged over the period's days", day: "each day", month: "each month", year: "each year", fy: "each financial year (July to June)" }[md.group];
    if (md.type === "hist") {
      steps.push(`Each bar is a band of daily values of ${M.label.toLowerCase()}; its height is how many days fell in that band.`);
      steps.push("Tall bars show the usual days; the bars far to the sides are the unusual ones. The end bars may gather everything beyond them.");
    } else {
      steps.push(`Along the bottom: ${along}.`);
      steps.push(`Up the side: ${M.label.toLowerCase()}, in ${md.unit}.`);
      if (md.type === "stacked") steps.push("Each colour is a fuel, stacked on the one below: a layer's height is that fuel's figure, and the top is all of them together.");
      const below = md.series.find((x) => x.fuel === "charging");
      if (below) steps.push(`Below zero is power taken from the grid: ${below.name.toLowerCase()}.`);
      const both = md.series.map((x) => ({ coal: "black and brown coal", charging: "batteries charging and pumped hydro pumping" })[x.kind]).filter(Boolean);
      if (both.length) steps.push(`Two colours in one ${drawnAsLines() ? "line" : "layer or bar"} mean two kinds are counted here as one: ${both.join("; ")}.`);
      if (md.type === "compare") steps.push("Each line is a region, in the colours of the key.");
    }
    const what = {
      price: "Weighted by demand: each price counts by the region's native demand then, as the AER and AEMO weight it and as on the prices page. $100/MWh is 10 cents a kilowatt-hour, before network and retail costs.",
      price_avg: "The plain average of the 5-minute prices; over several days, the average of each day's plain average.",
      price_high: "The highest single 5-minute price in each period.", price_low: "The lowest single 5-minute price in each period; below zero, generators paid to send power out.",
      demand_avg: "Demand is AEMO's scheduled demand: what scheduled and semi-scheduled generators and imports supply. It leaves out smaller non-scheduled generators and rooftop solar, so it runs a little under the operational demand in AEMO's reports.",
      demand_max: "The highest 5-minute demand in each period.", demand_mwh: "The energy drawn from the grid in each period; a gigawatt-hour (GWh) is a million kilowatt-hours.",
      mix: "Energy each fuel sent out; rooftop solar as AEMO estimates it, from August 2016.", fuel: "Energy the fuel sent out in each period.",
      fuel_share: "The fuel's share of what grid-scale plants sent out; rooftop solar isn't counted.",
      imports: "Power coming in from other regions, less power going out; below zero, the region sent out more than it took in.",
      neg_share: "The share of 5-minute intervals with a price below $0, counted on AEMO's prices before rounding. Before October 2021 the market settled on half-hourly prices; these count 5-minute dispatch prices throughout.",
      zero_share: "The share of 5-minute intervals with a price at or below $0, as AEMO's quarterly reports count it.", high_share: "The share of 5-minute intervals with a price above $300 per MWh.",
      cap_share: "The share of 5-minute intervals with the price at the market price cap.",
      setters: "The share of 5-minute intervals in which each fuel's offers set the price, as AEMO records them. It says nothing about why.",
      built: "The capacity of units that first sent power to the grid each year, at their registered capacity, across the NEM.",
    }[s.measure];
    if (what) steps.push(what);
    if (s.detail && M.unit5) steps.push("In 5-minute and hour-by-hour detail, energy is shown as average megawatts (MW) instead.");
    steps.push("Move the slider to see one point's figures in the table.");
    return steps;
  }

  function csv() {
    const md = model, cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    let head, rows;
    if (md.type === "hist") { head = ["from", "to", "days"]; rows = md.bins.map((b) => [b.a, b.b, b.n]); }
    else { head = [md.group, ...md.series.map((s) => `${s.name} (${md.unit})`)]; rows = md.keys.map((k, i) => [md.group === "slot" ? clock(Number(k) - 1) : md.group === "hour" ? `${pad(Number(k))}:00` : k, ...md.series.map((s) => (s.values[i] == null ? null : Math.round(s.values[i] * 100) / 100))]); }
    const a = $("chart-csv");
    if (a.href.startsWith("blob:")) URL.revokeObjectURL(a.href);
    a.href = URL.createObjectURL(new Blob([[head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }));
    a.download = `nem-chart-${md.s.measure}-${md.s.regions.join("-")}-${md.s.from}-to-${md.s.to}.csv`;
  }

  // ---- The page ----
  function fillChoices() {
    const opt = (id, entries, value) => {
      const e = $(id); e.textContent = "";
      for (const [v, label] of entries) { const o = document.createElement("option"); o.value = v; o.textContent = label; if (v === value) o.selected = true; e.appendChild(o); }
    };
    opt("c-measure", Object.entries(MEASURES).map(([k, v]) => [k, v.label]), state.measure);
    opt("c-region", [["nem", RNAME.nem], ...REGIONS.map((r) => [r, RNAME[r]]), ["all", "Every region, compared"]], state.regions.length > 1 ? (state.regions.length === 5 ? "all" : state.regions[0]) : state.regions[0]);
    const kinds = ["setters", "built"].includes(state.measure) ? [["all", "All kinds"], ...FUELS.filter(([k]) => k !== "rooftop" || state.measure !== "setters").map(([k, l]) => [k, l])] : [...FUELS.map(([k, l]) => [k, l]), ["renewables", FNAME.renewables]];
    opt("c-fuel", kinds, state.fuels.includes("all") && !["setters", "built"].includes(state.measure) ? "wind" : state.fuels[0]);
    $("c-fuel-row").hidden = !["fuel", "fuel_share", "setters", "built"].includes(state.measure);
    $("c-from").value = state.from; $("c-to").value = state.to;
    opt("c-time", Object.entries(TIMES).map(([k, v]) => [k, v[0]]), state.time);
    opt("c-group", Object.entries(GROUPS), state.group);
    opt("c-type", [["auto", "Best fit"], ...Object.entries(TYPES)], state.type);
    const last = (status && (status.newest_day || status.latest_day)) || addDays(marketToday(), -1);
    $("c-from").min = "2009-07-01"; $("c-to").min = "2009-07-01"; $("c-from").max = marketToday(); $("c-to").max = marketToday();
    $("c-last").textContent = `Figures to ${longDay(last)}; today from AEMO's first figures.`;
  }
  function readChoices() {
    const r = $("c-region").value, s = { ...state };
    s.measure = $("c-measure").value;
    s.regions = r === "all" ? [...REGIONS] : [r];
    if (state.regions.length > 1 && state.regions.length < 5 && r === state.regions[0]) s.regions = state.regions;
    s.fuels = ["fuel", "fuel_share", "setters", "built"].includes(s.measure) ? (state.fuels.length > 1 && $("c-fuel").value === state.fuels[0] ? state.fuels : [$("c-fuel").value]) : state.fuels;
    s.from = $("c-from").value || state.from; s.to = $("c-to").value || state.to;
    if (s.from > s.to) [s.from, s.to] = [s.to, s.from];
    s.time = $("c-time").value; s.group = $("c-group").value; s.type = $("c-type").value;
    return s;
  }
  // A typed question's record for the site's private log: the words (email addresses and phone numbers taken
  // out here first), how they were read, whether the visitor then changed the choices, and whether the AI was
  // used. Sent with sendBeacon; no cookies.
  let asked = null;
  const scrubWords = (t) => t.replace(/[A-Z0-9._%+-]+@[A-Z0-9-]+(?:\.[A-Z0-9-]+)*\.[A-Z]{2,}/gi, "[email removed]")
    .replace(/\+?\(?\d[\d\s().-]{6,}\d\)?/g, (m) => (m.replace(/\D/g, "").length < 8 || /^\s*\d{4}-\d{2}-\d{2}\s*$/.test(m)
      || /^\s*(19|20)\d{2}(\s+(19|20)\d{2})+\s*$/.test(m) ? m : "[number removed]"));
  function record(changed) {
    if (!asked || !navigator.sendBeacon) return;
    try {
      navigator.sendBeacon("/log/chart", new Blob([JSON.stringify({ question: asked.question, reading: asked.reading, changed, ai: asked.ai })], { type: "application/json" }));
    } catch {
      // A record that can't be sent is simply left out.
    }
  }

  // When the fixed rules leave words unused, or find no measure, the AI reads the question too (/api/read: it can
  // only pick from the page's own choices), and its reading fills what the rules left (chart-read.js combine). If it
  // doesn't answer in time, the rules' reading stands.
  let asking = 0;
  async function askAI(words) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 8000);
    try {
      const r = await fetch("/api/read", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: words.slice(0, 300) }), signal: ctl.signal });
      const b = await r.json();
      return b && b.ai && b.choices && typeof b.choices === "object" ? b.choices : null;
    } catch {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function readWords() {
    const words = $("ask").value.trim();
    if (!words) return;
    const turn = ++asking;
    let got = window.ChartRead.read(words, marketToday()), ai = false;
    if (window.ChartRead.needsAI(got, words)) {
      $("read-as").textContent = "Reading the question…";
      const aiChoices = await askAI(words);
      if (turn !== asking) return;  // a newer question was asked meanwhile
      if (aiChoices) {
        const merged = window.ChartRead.combine(got.choices, aiChoices, words);
        if (JSON.stringify(merged) !== JSON.stringify(got.choices)) { got = { ...got, choices: merged, unused: [], missed: [] }; ai = true; }
      }
    }
    const c = got.choices, s = defaults();
    asked = { question: scrubWords(words).slice(0, 500), changedSent: false, ai,
      reading: { choices: c, refused: got.outside ? "outside" : got.cant ? got.cant.what : !c.measure ? "no measure" : null, unused: got.unused, missed: got.missed } };
    record(false);
    const notUsed = got.unused && got.unused.length ? ` Words not used: ${got.unused.join(", ")}.` : "";
    const missedWords = got.missed.length ? ` It can't yet use ${got.missed.join(", ")}.` : "";
    // Refuse rather than substitute: a place outside the NEM, something this page can't draw, or no measure at all,
    // draws nothing.
    if (got.outside || got.cant || !c.measure) {
      const ra = $("read-as");
      ra.textContent = got.outside
        ? `${got.outside.replace(/\b\w/g, (x) => x.toUpperCase())} isn't part of the NEM, so AEMO's records here don't cover it. Nothing has been drawn.${notUsed}`
        : got.cant ? `This page can't chart ${got.cant.what} yet, so nothing has been drawn. `
        : `It couldn't tell what to chart from those words, so nothing has been drawn. Name a measure (price, demand, wind, coal, imports, who set the price, what's built) or set the choices below.${notUsed}${missedWords}`;
      if (got.cant && !got.outside) {
        const a = document.createElement("a");
        a.href = got.cant.href; a.textContent = `See ${got.cant.page}`;
        ra.append(a, ".");
      }
      $("figure").hidden = true; $("chart-summary").textContent = ""; $("chart-howto").hidden = true; $("chart-csv").parentElement.hidden = true;
      $("chart-status").textContent = "";
      return;
    }
    if (c.measure) s.measure = c.measure;
    if (c.regions) s.regions = c.regions;
    // No state named: the whole NEM (net imports, which add to about nothing across the NEM: every state).
    else s.regions = c.measure === "imports" ? [...REGIONS] : ["nem"];
    const noState = c.regions ? "" : c.measure === "imports" ? " No state was named, so every state is shown." : " No state was named, so the whole NEM is shown.";
    if (c.fuels) s.fuels = c.fuels;
    if (c.period) { s.from = c.period.from; s.to = c.period.to > s.to && c.period.from <= s.to ? s.to : c.period.to; }
    else if (c.group === "year" || c.group === "fy" || c.measure === "built") s.from = c.measure === "built" ? "2011-01-01" : "2010-01-01";
    if (c.time) s.time = c.time;
    if (c.group && GROUPS[c.group]) s.group = c.group;
    if (c.group === "region" && s.regions.length < 2) s.regions = [...REGIONS];
    if (c.type === "hist") s.type = "hist";
    // "Compare" with no state named compares the states; with one named, it compares fuels or periods there.
    if (c.type === "compare" && !c.regions) s.regions = [...REGIONS];
    if (["fuel", "fuel_share"].includes(c.measure) && (!c.fuels || !c.fuels.length)) s.fuels = ["wind"];
    const near = got.near ? ` The nearest the page has to ${got.near.asked} is ${got.near.shown}, so that's shown.` : "";
    let times = "";
    if (got.times) {
      const named = got.times.join(" and ").replace(/^./, (x) => x.toUpperCase());
      const days = Math.round((Date.parse(s.to) - Date.parse(s.from)) / 864e5) + 1;
      times = days <= MAX_DETAIL_DAYS ? ` ${named} are both shown: the chart goes through the day, hour by hour.`
        : ` ${named} can be compared hour by hour over ${MAX_DETAIL_DAYS} days or fewer, so whole days are shown; choose a shorter period to compare them.`;
    }
    $("read-as").textContent = `${ai ? "Read with the AI's help" : "Read"} as the choices below; change any of them.${noState}${near}${times}${missedWords}${notUsed}`;
    state = s;
    fillChoices();
    show();
  }

  async function show() {
    const s = settle(state);
    history.replaceState(null, "", toHash(state));
    $("chart-status").textContent = "Drawing…";
    const md = await build(s);
    if (md.error) { $("chart-status").textContent = md.error; return; }
    model = md;
    if (md.type === "hist") model.bins = md.daily && md.daily.length ? bins(md.daily) : [];
    const count = md.type === "hist" ? model.bins.length : md.keys.length;
    $("chart-status").textContent = count ? "" : "No figures for these choices: the summaries may still be building, or the period is outside what AEMO's records cover.";
    $("chart-notes").textContent = md.notes.join(" ");
    $("chart-notes").hidden = !md.notes.length;
    if (!count) {
      $("chart").textContent = ""; $("figure").hidden = true; $("chart-summary").textContent = ""; $("chart-howto").hidden = true;
      $("chart-csv").parentElement.hidden = true;
      return;
    }
    $("chart-howto").hidden = false; $("chart-csv").parentElement.hidden = false;
    $("figure").hidden = false;
    $("chart-title").textContent = sentence().split(".")[0];
    $("point-t").max = String(count - 1);
    sel = md.type === "hist" ? model.bins.reduce((b, x, i) => (x.n > model.bins[b].n ? i : b), 0) : count - 1;
    draw();
    key();
    select(sel);
    $("chart-summary").textContent = sentence();
    const ol = $("chart-howto").querySelector("ol"), last = ol.querySelector(".howto-step");
    ol.querySelectorAll("li:not(.howto-step)").forEach((li) => li.remove());
    for (const t of howtoSteps()) { const li = document.createElement("li"); li.textContent = t; ol.insertBefore(li, last); }
    csv();
    $("share").value = location.href;
  }

  async function start() {
    [status, index] = await Promise.all([getJSON("/data/status.json"), getJSON("/data/index.json")]);
    state = fromHash();
    fillChoices();
    $("ask-form").addEventListener("submit", (e) => { e.preventDefault(); readWords(); });
    for (const id of ["c-measure", "c-region", "c-fuel", "c-from", "c-to", "c-time", "c-group", "c-type"]) {
      $(id).addEventListener("change", () => {
        state = readChoices(); fillChoices(); show();
        if (asked && !asked.changedSent) { asked.changedSent = true; record(true); }
      });
    }
    $("point-t").addEventListener("input", () => select(Number($("point-t").value)));
    $("copy-link").addEventListener("click", async () => {
      $("share").select();
      try { await navigator.clipboard.writeText($("share").value); $("copy-link").textContent = "Copied"; } catch { $("copy-link").textContent = "Select and copy"; }
      setTimeout(() => { $("copy-link").textContent = "Copy link"; }, 2000);
    });
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => model && (draw(), moveLine(sel)), 150); });
    window.addEventListener("hashchange", () => { const h = toHash(state); if (location.hash !== h) { state = fromHash(); fillChoices(); show(); } });
    // Nothing is drawn until the visitor asks: a link with choices draws them; otherwise the page waits.
    if (location.hash.length > 1) show();
    else $("chart-status").textContent = "Type what you'd like to see, or set the choices below, and the chart appears here.";
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { settle, fromDays, fromIntervals, intervals, bins, inTime, groupKey, fyOf, ticks };
  else start();
})();
