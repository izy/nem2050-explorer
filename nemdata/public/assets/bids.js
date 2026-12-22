// "A unit's bids": one unit's day of final bids, from /data/bids/ (units.json, the unit's month and its
// region's month of prices). Price on top; the megawatts offered in each band, stacked and shaded by price
// (dark for cheap, light for expensive), with the maximum availability (dashed) and AEMO's dispatch target
// (white); megawatts offered above the maximum availability are faded; bids to consume sit below zero;
// estimated market revenue so far at the bottom. Nothing happens on hover: a "Time of day" slider and two
// buttons move a dashed line, and tables under the chart give that interval's bands. It says what was
// offered and dispatched, never why. No other site is contacted.
(() => {
  // Price ranges, cheapest first; the classes r0..r6 shade them (style.css).
  const RANGES = [
    [-Infinity, 0, "Below $0"], [0, 50, "$0 to $50"], [50, 100, "$50 to $100"], [100, 300, "$100 to $300"],
    [300, 1000, "$300 to $1,000"], [1000, 5000, "$1,000 to $5,000"], [5000, Infinity, "$5,000 and above"],
  ];
  const REGIONS = { NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  const FUEL = { coal: "coal", gas: "gas", hydro: "hydro", wind: "wind", solar: "solar", battery: "battery" };
  const TYPE = { GENERATOR: "Generator", LOAD: "Load", BIDIRECTIONAL: "Two-way (generates and consumes)" };
  const DIRS = { GEN: "Offers to generate", LOAD: "Bids to consume" };
  const NS = "http://www.w3.org/2000/svg";
  const SLOTS = 288;
  const $ = (id) => document.getElementById(id);
  const cache = new Map();
  let units = null, list = [], unit = null, day = null, file = null, prices = null, current = null, sel = 0;
  let moveLine = () => {};

  const num = (v, dp = 0) => (v == null || !Number.isFinite(v) ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v, dp = 2) => (v == null || !Number.isFinite(v) ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), dp)}`);
  const short = (v) => {
    const a = Math.abs(v), s = v < 0 ? "−" : "";
    if (a >= 1e6) return `${s}$${(a / 1e6).toFixed(a >= 1e7 ? 0 : 1)}m`;
    if (a >= 1e3) return `${s}$${Math.round(a / 1e3)}k`;
    return `${s}$${Math.round(a)}`;
  };
  const utc = (iso) => new Date(iso + "T00:00:00Z");
  const fmt = (opts) => new Intl.DateTimeFormat("en-AU", { ...opts, timeZone: "UTC" });
  const fmtDate = (iso) => fmt({ weekday: "long", day: "numeric", month: "long", year: "numeric" }).format(utc(iso));
  const fmtDay = (iso) => fmt({ weekday: "short", day: "numeric", month: "short", year: "numeric" }).format(utc(iso));
  const fmtMonth = (m) => fmt({ month: "long", year: "numeric" }).format(utc(`${m}-01`));
  const addDays = (iso, n) => new Date(utc(iso).getTime() + n * 864e5).toISOString().slice(0, 10);
  const endOf = (m) => addDays(new Date(utc(`${m}-01`).getTime() + 32 * 864e5).toISOString().slice(0, 8) + "01", -1);
  const clock = (i) => {
    const m = (i + 1) * 5;
    if (m >= 1440) return "midnight";
    const h = Math.floor(m / 60);
    return `${h % 12 || 12}:${String(m % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`;
  };
  const span = (intervals) => {
    const mins = intervals * 5;
    if (mins < 60) return `${mins} minutes`;
    const h = Math.round(mins / 6) / 10;
    return `${num(h, h % 1 ? 1 : 0)} hour${h === 1 ? "" : "s"}`;
  };
  const asDay = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(utc(s).getTime()) ? addDays(s, 0) : null);
  // The unit list names the gap only while its months aren't on hand; once rebuilt, it names them as rebuilt.
  const inGap = (m) => Boolean(units && units.gap && units.gap.length && m >= units.gap[0] && m <= units.gap[1]);
  const inRebuilt = (m) => Boolean(units && units.rebuilt && m >= units.rebuilt[0] && m <= units.rebuilt[1]);
  const sum = (a) => a.reduce((x, v) => x + v, 0);

  async function getJSON(path) {
    if (cache.has(path)) return cache.get(path);
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    const j = await r.json();
    cache.set(path, j);
    return j;
  }

  // The run of offers in force at interval i (the newest change point at or before it), or null.
  function runAt(runs, i) {
    let lo = 0, hi = runs.length - 1, best = null;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (runs[mid][0] <= i) { best = runs[mid]; lo = mid + 1; } else hi = mid - 1;
    }
    return best && best[1] != null ? best : null;
  }

  // AEMO's trading day for the interval ending i intervals after the month's start: it starts at 4 am.
  const tradingDay = (first, i) => new Date(utc(first).getTime() + ((i + 1) * 5 - 245) * 60000).toISOString().slice(0, 10);
  const rangeOf = (price) => RANGES.findIndex(([lo, hi]) => price >= lo && price < hi);
  const dayStart = () => ((utc(day) - utc(file.first_day)) / 864e5) * SLOTS;

  // One direction's offer at interval i: maximum availability and [price, MW] for each band.
  function offer(dir, i) {
    const b = file.bids[dir];
    if (!b) return null;
    const run = runAt(b.runs, i), p = b.prices[tradingDay(file.first_day, i)];
    if (!run || !p) return null;
    return { max: run[1], bands: run.slice(2).map((mw, k) => [p[k], mw || 0]) };
  }

  // AEMO dispatches offers to generate cheapest first, and bids to consume dearest first (a load consumes in a
  // band when the price is at or below the band's price), so each direction has its order of price ranges.
  const ORDER = { GEN: RANGES.map((_, k) => k), LOAD: RANGES.map((_, k) => RANGES.length - 1 - k) };

  // The day's figures, interval by interval. The megawatts AEMO could dispatch fill the ranges in dispatch
  // order up to the maximum availability ("on" below); the rest of "all" lies beyond it.
  function series() {
    const base = dayStart(), before5 = file.month < "2021-10";
    const out = [];
    let revenue = 0, any = false;
    for (let j = 0; j < SLOTS; j += 1) {
      const i = base + j, row = {};
      for (const dir of Object.keys(DIRS)) {
        const o = offer(dir, i);
        if (!o) { row[dir] = null; continue; }
        const all = RANGES.map(() => 0);
        for (const [p, mw] of o.bands) if (mw > 0 && p != null) all[rangeOf(p)] += mw;
        let left = o.max == null ? Infinity : Math.max(0, o.max);
        const on = RANGES.map(() => 0);
        for (const k of ORDER[dir]) { on[k] = Math.min(all[k], left); left -= on[k]; }
        row[dir] = { max: o.max, all, on };
      }
      const target = file.target[i], price = prices.price[i];
      const tp = before5 && prices.trading_price ? prices.trading_price[Math.floor(i / 6)] : price;
      // A target is for its interval's end, so revenue uses the mean of the target before it and its own (its own
      // alone for the month's first interval), as the statistics do (scripts/display/stats.py, across).
      const before = i > 0 && file.target[i - 1] != null ? file.target[i - 1] : target;
      if (target != null && tp != null) { revenue += ((before + target) / 2) * tp / 12; any = true; }
      out.push({ ...row, target, price, revenue: any ? revenue : null });
    }
    return out;
  }

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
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

  function draw(s) {
    const svg = $("chart");
    svg.textContent = "";
    const W = Math.max(300, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 560 : 620;
    const L = small ? 52 : 64, R = 10, P0 = 34, P1 = small ? 100 : 116, M0 = P1 + 54, M1 = H - (small ? 156 : 166);
    const V0 = M1 + 50, V1 = H - 34;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const x = (j) => L + (j * (W - L - R)) / (SLOTS - 1);
    const path = (vals, y) => {
      let d = "", on = false;
      vals.forEach((v, j) => {
        if (v == null) { on = false; return; }
        d += `${on ? "L" : "M"}${x(j).toFixed(1)},${y(v).toFixed(1)}`;
        on = true;
      });
      return d;
    };
    const line = (vals, y, cls) => {
      const d = path(vals, y);
      if (!d) return;
      el("path", { d, class: "casing" }, svg);
      el("path", { d, class: cls }, svg);
    };
    const label = (text, y) => { el("text", { x: 0, y, class: "axis" }, svg).textContent = text; };
    const tickAt = (y, text, cls = "grid") => {
      el("line", { x1: L, x2: W - R, y1: y, y2: y, class: cls }, svg);
      el("text", { x: L - 6, y: y + 4, class: "tick", "text-anchor": "end" }, svg).textContent = text;
    };
    // Price
    const ps = s.map((r) => r.price).filter((v) => v != null);
    const pt = ticks(Math.min(0, ...ps), Math.max(1, ...ps), 3), pmin = pt[0], ptop = pt[pt.length - 1];
    const py = (v) => P1 - ((v - pmin) * (P1 - P0)) / (ptop - pmin || 1);
    label("Price, $/MWh", P0 - 16);
    for (const v of pt) tickAt(py(v), num(v), v === 0 ? "zero" : "grid");
    line(s.map((r) => r.price), py, "price");
    // Megawatts: offers to generate above zero, bids to consume below
    const total = (r, dir) => (r[dir] ? Math.max(r[dir].max || 0, sum(r[dir].all)) : 0);
    const top = Math.max(1, ...s.map((r) => total(r, "GEN")), ...s.map((r) => r.target || 0));
    const bottom = Math.min(0, ...s.map((r) => -total(r, "LOAD")), ...s.map((r) => r.target || 0));
    const mt = ticks(bottom, top, 6), lo = mt[0], hi = mt[mt.length - 1];
    const my = (v) => M1 - ((v - lo) * (M1 - M0)) / (hi - lo || 1);
    label("MW", M0 - 18);
    for (const t of mt) tickAt(my(t), num(t), t === 0 ? "zero" : "grid");
    // Each direction stacks outward from zero in dispatch order, so what AEMO could dispatch sits next to zero.
    const stack = (dir, sign, part, faded) => {
      const base = s.map(() => 0);
      ORDER[dir].forEach((k) => {
        const upper = s.map((r, j) => (r[dir] ? base[j] + r[dir][part][k] : null));
        let j = 0;
        while (j < SLOTS) {
          while (j < SLOTS && upper[j] == null) j += 1;
          const a = j;
          while (j < SLOTS && upper[j] != null) j += 1;
          if (j > a && upper.slice(a, j).some((v, q) => v > base[a + q])) {
            const fwd = [], back = [];
            for (let q = a; q < j; q += 1) {
              fwd.push(`${x(q).toFixed(1)},${my(sign * upper[q]).toFixed(1)}`);
              back.push(`${x(q).toFixed(1)},${my(sign * base[q]).toFixed(1)}`);
            }
            if (j - a === 1) {
              fwd.push(`${(x(a) + 2).toFixed(1)},${my(sign * upper[a]).toFixed(1)}`);
              back.push(`${(x(a) + 2).toFixed(1)},${my(sign * base[a]).toFixed(1)}`);
            }
            el("path", { d: `M${fwd.join("L")}L${back.reverse().join("L")}Z`, class: `area r${k}${faded ? " faded" : ""}` }, svg);
          }
        }
        upper.forEach((v, q) => { if (v != null) base[q] = v; });
      });
    };
    for (const [dir, sign] of [["GEN", 1], ["LOAD", -1]]) {
      if (!s.some((r) => r[dir])) continue;
      stack(dir, sign, "all", true);
      stack(dir, sign, "on", false);
    }
    for (const [dir, sign] of [["GEN", 1], ["LOAD", -1]]) {
      line(s.map((r) => (r[dir] && r[dir].max != null ? sign * r[dir].max : null)), my, "maxavail");
    }
    line(s.map((r) => r.target), my, "demand");
    // Estimated market revenue so far
    const rv = s.map((r) => r.revenue).filter((v) => v != null);
    const rt = ticks(Math.min(0, ...rv), Math.max(1, ...rv), 3), rmin = rt[0], rmax = rt[rt.length - 1];
    const ry = (v) => V1 - ((v - rmin) * (V1 - V0)) / (rmax - rmin || 1);
    label("Estimated market revenue so far", V0 - 16);
    for (const v of rt) tickAt(ry(v), short(v), v === 0 ? "zero" : "grid");
    line(s.map((r) => r.revenue), ry, "revenue");
    for (const h of small ? [6, 12, 18] : [3, 6, 9, 12, 15, 18, 21]) {
      const j = h * 12 - 1;
      el("line", { x1: x(j), x2: x(j), y1: V1, y2: V1 + 6, class: "grid" }, svg);
      el("text", { x: x(j), y: V1 + 22, class: "tick", "text-anchor": "middle" }, svg).textContent = `${String(h).padStart(2, "0")}:00`;
    }
    const pick = el("line", { x1: 0, x2: 0, y1: P0 - 6, y2: V1, class: "pickline" }, svg);
    return (j) => { pick.setAttribute("x1", x(j).toFixed(1)); pick.setAttribute("x2", x(j).toFixed(1)); };
  }

  function cell(tag, text, cls) {
    const c = document.createElement(tag);
    if (cls) c.className = cls;
    if (text != null) c.textContent = text;
    return c;
  }

  function tables() {
    const r = current[sel], box = $("bid-tables");
    box.textContent = "";
    const dirs = Object.keys(DIRS).filter((d) => file.bids[d]);
    for (const dir of dirs) {
      const t = cell("table", null, "pointtable"), head = cell("thead"), body = cell("tbody"), hr = cell("tr");
      const named = dir === "GEN" && file.demand_response ? "Offers to reduce demand" : DIRS[dir];
      t.appendChild(cell("caption", dirs.length > 1 || file.demand_response ? `${clock(sel)}: ${named.toLowerCase()}` : clock(sel)));
      for (const [text, cls] of [["Band", ""], ["Price, $/MWh", "num"], ["MW", "num"]]) {
        const th = cell("th", text, cls);
        th.scope = "col";
        hr.appendChild(th);
      }
      head.appendChild(hr);
      const o = offer(dir, dayStart() + sel);
      if (!o) {
        const tr = cell("tr"), td = cell("td", "No bid recorded for this interval.");
        td.colSpan = 3;
        tr.appendChild(td);
        body.appendChild(tr);
      } else {
        o.bands.forEach(([p, mw], k) => {
          const tr = cell("tr", null, mw ? "" : "zero"), th = cell("th");
          th.scope = "row";
          th.append(cell("span", null, `sw r${p == null ? 0 : rangeOf(p)}`), `Band ${k + 1}`);
          tr.append(th, cell("td", money(p), "num"), cell("td", num(mw), "num mw"));
          body.appendChild(tr);
        });
      }
      t.append(head, body);
      box.appendChild(t);
    }
    $("bid-price").textContent = r.price == null ? "–" : `${money(r.price)}/MWh`;
    $("bid-target").textContent = r.target == null ? "–" : `${num(r.target)} MW`;
    const mx = [["GEN", "to generate"], ["LOAD", "to consume"]].filter(([d]) => r[d] && r[d].max != null);
    $("bid-max").textContent = mx.length ? mx.map(([d, w]) => `${num(r[d].max)} MW${mx.length > 1 || d === "LOAD" ? ` ${w}` : ""}`).join(", ") : "–";
    $("bid-revenue").textContent = r.revenue == null ? "–" : money(r.revenue, 0);
    $("bid-t").setAttribute("aria-valuetext", clock(sel));
  }

  function select(j) {
    sel = Math.max(0, Math.min(SLOTS - 1, Math.round(j)));
    $("bid-t").value = String(sel);
    moveLine(sel);
    if (current) tables();
  }
  const highest = () => {
    let k = 0;
    current.forEach((r, j) => { if (r.price != null && (current[k].price == null || r.price > current[k].price)) k = j; });
    return k;
  };

  // What a unit had on offer through a day, in words: the hours it had megawatts on offer, the average
  // then and across the day, and the shares offered below $0 and at $0 to $50. `on` is each interval's MW
  // on offer by price range, cheapest first (RANGES). Says what was offered, never why.
  function offerWords(on, to, num, span) {
    const total = (a) => a.reduce((x, v) => x + (v || 0), 0);
    const mw = on.map(total), all = total(mw), n = mw.filter((v) => v >= 0.5).length;
    if (all / on.length < 0.5) return `had no megawatts on offer ${to}`;
    const pct = (v) => { const x = (100 * v) / all; return x > 0 && x < 0.5 ? "under 1%" : `${num(x)}%`; };
    const below = total(on.map((r) => r[0])), low = total(on.map((r) => r[1]));
    const when = n === on.length ? `all day, ${num(all / on.length)} MW on average`
      : `for ${span(n)} of the day, ${num(all / n)} MW on average in those hours (${num(all / on.length)} MW across the whole day)`;
    const price = below >= 0.5 && low >= 0.5 ? `${pct(below)} of it below $0 and ${pct(low)} at $0 to $50 per MWh`
      : below >= 0.5 ? `${pct(below)} of it below $0` : low >= 0.5 ? `${pct(low)} of it at $0 to $50 per MWh` : "none of it under $50 per MWh";
    return `had megawatts on offer ${to} ${when}, ${price}`;
  }

  // The last interval of the day with any figures (-1 if none).
  const lastWithData = (s) => {
    for (let i = s.length - 1; i >= 0; i -= 1) if (s[i].price != null || s[i].target != null) return i;
    return -1;
  };

  // The automatic sentences: the unit, its fuel and region, what it had on offer and how AEMO dispatched it.
  function describe(s) {
    const u = units.units[unit];
    const name = u.station ? `${NameCase.station(u.station)} (${u.duid})` : u.duid;
    const what = FUEL[u.fuel] ? `a ${FUEL[u.fuel]} unit` : u.fuel_detail && !/^closed/.test(u.fuel_detail) ? `a unit (${u.fuel_detail.replace(/; no longer listed$/, "")})` : "a unit";
    // A part day (AEMO's newest records end at 4 am, the end of its trading day) says how far it runs.
    const upto = lastWithData(s), part = upto >= 0 && upto < SLOTS - 1;
    const where = REGIONS[u.region] || u.region, when = part ? `${fmtDate(day)} so far, to ${clock(upto)}` : fmtDate(day);
    const gen = s.filter((r) => r.GEN), load = s.filter((r) => r.LOAD);
    const loadOn = load.map((r) => sum(r.LOAD.on));
    const generating = s.filter((r) => r.target != null && r.target >= 0.5).length;
    const consuming = s.filter((r) => r.target != null && r.target <= -0.5).length;
    const dr = file.demand_response, to = dr ? "to reduce demand" : "to generate";
    const dispatch = [generating && `${dr ? "reducing demand" : "generating"} for ${span(generating)}`,
      consuming && `consuming for ${span(consuming)}`].filter(Boolean);
    const told = dispatch.length ? `AEMO's dispatch targets had it ${dispatch.join(" and ")}.`
      : part ? "AEMO hadn't dispatched it by then." : "AEMO didn't dispatch it that day.";
    const parts = [];
    if (gen.length) parts.push(offerWords(gen.map((r) => r.GEN.on), to, num, span));
    if (load.length) {
      const avg = sum(loadOn) / load.length;
      parts.push(avg >= 0.5 ? `bid to consume on average ${num(avg)} MW` : gen.length ? "none bid to consume" : "had no megawatts bid to consume");
    }
    const lead = parts.length ? `${parts.join(", and ")}.` : "";
    const text = lead ? `On ${when}, ${name}, ${what} in ${where}, ${lead} ${told}` : `No bid from ${name} is recorded on ${when}.`;
    $("headline").textContent = text;
    const ps = s.map((r) => r.price).filter((v) => v != null), last = s.filter((r) => r.revenue != null).pop();
    $("chart-summary").textContent = `Chart: ${name}, ${when}. ${lead ? `It ${lead} ${told}` : text} `
      + `Estimated market revenue for the day: ${last ? money(last.revenue, 0) : "none"}.`
      + (ps.length ? ` The region's price ran from ${money(Math.min(...ps))} to ${money(Math.max(...ps))} per MWh.` : "");
  }

  function info() {
    const u = units.units[unit], body = $("unit-info");
    body.textContent = "";
    const rows = [["Station", NameCase.station(u.station) || "–"], ["AEMO's unit code", u.duid], ["Region", REGIONS[u.region] || u.region],
      // AEMO's words from its registration list where the group alone says little (other, or a charging half).
      ["Fuel", `${(FUEL[u.fuel] || "other").replace(/^./, (c) => c.toUpperCase())}${u.fuel_detail ? `: ${u.fuel_detail}` : ""}`],
      ["Type", file.demand_response ? "Demand response (registered as a load)" : TYPE[u.type] || u.type || "–"],
      ["Company", file.company || u.company || "–"]];
    for (const [k, v] of rows) {
      const tr = cell("tr"), th = cell("th", k);
      th.scope = "row";
      tr.append(th, cell("td", v));
      body.appendChild(tr);
    }
    $("company-note").textContent = `The company is the participant AEMO lists for the unit at the end of ${fmtMonth(file.month)}. `
      + "It may trade the unit for its owners.";
  }

  // The unit's months on hand, and the nearest day on hand to the one asked for.
  function months(sl) {
    const u = units.units[sl], out = [];
    if (!u) return out;
    let [y, m] = u.first.split("-").map(Number);
    for (;;) {
      const k = `${y}-${String(m).padStart(2, "0")}`;
      if (k > u.last) break;
      if (!inGap(k) && !(u.missing || []).includes(k)) out.push(k);
      [y, m] = m === 12 ? [y + 1, 1] : [y, m + 1];
    }
    return out;
  }
  const lastDayOf = (ms) => {
    const m = ms[ms.length - 1];
    return units.latest_day && units.latest_day.startsWith(m) ? units.latest_day : endOf(m);
  };
  function choose(sl, asked) {
    const ms = months(sl);
    if (!ms.length) return [null, ""];
    const first = `${ms[0]}-01`, last = lastDayOf(ms), d = asDay(asked);
    if (!d || d > last) return [last, ""];
    if (d < first) return [first, `Bids for this unit begin on ${fmtDate(first)}.`];
    const m = d.slice(0, 7);
    if (inGap(m)) {
      const after = ms.find((k) => k > units.gap[1]);
      return [after ? `${after}-01` : last, `${fmtDate(d)} isn't shown. ${units.gap_note}`];
    }
    if (!ms.includes(m)) {
      const after = ms.find((k) => k > m);
      return [after ? `${after}-01` : last, `There are no bids for this unit in ${fmtMonth(m)}.`];
    }
    return [d, ""];
  }
  // The next or previous day on hand, stepping over months with no bids.
  function step(n) {
    const ms = months(unit);
    let d = addDays(day, n);
    const m = d.slice(0, 7);
    if (!ms.includes(m)) {
      const other = n < 0 ? ms.filter((k) => k < m).pop() : ms.find((k) => k > m);
      if (!other) return;
      d = n < 0 ? endOf(other) : `${other}-01`;
    }
    show(unit, d, false);
  }

  let showing = 0;
  async function show(sl, asked, random) {
    const ticket = ++showing;
    const u = units.units[sl];
    $("unit").value = `${NameCase.station(u.station) || u.duid} — ${u.duid}`;
    $("randomnote").hidden = !random;
    const [d, note] = choose(sl, asked);
    const said = [note, d && inRebuilt(d.slice(0, 7)) ? "This month's bids are rebuilt from AEMO's record of every bid and rebid." : ""].filter(Boolean).join(" ");
    $("datenote").textContent = said;
    $("datenote").hidden = !said;
    if (!d) { unit = sl; $("headline").textContent = "No bids are on hand for this unit yet."; return; }
    const m = d.slice(0, 7);
    const f = await getJSON(`/data/bids/unit/${sl}/${m}.json`);
    const p = await getJSON(f.price_file);
    if (ticket !== showing) return;
    unit = sl; day = d; file = f; prices = p;
    current = series();
    // Opened without a day asked for: the newest whole day, not the few hours AEMO's newest records reach.
    if (!asDay(asked) || asDay(asked) > lastDayOf(months(sl))) {
      const upto = lastWithData(current);
      if (upto < SLOTS - 1 && d > `${months(sl)[0]}-01`) return show(sl, addDays(d, -1), random);
    }
    history.replaceState(null, "", `#${sl}/${day}`);
    describe(current);
    info();
    const ms = months(sl);
    $("day").textContent = fmtDay(day);
    $("pick").value = day;
    $("pick").min = `${ms[0]}-01`;
    $("pick").max = lastDayOf(ms);
    $("prev").disabled = day <= `${ms[0]}-01`;
    $("next").disabled = day >= lastDayOf(ms);
    $("download").href = `/data/bids/unit/${sl}/${m}.json`;
    $("download-price").href = file.price_file;
    offerCsv();
    moveLine = draw(current);
    select(highest());
  }

  // This day as a CSV made in the page from the files already loaded: each 5-minute interval's price,
  // dispatch target, revenue so far, and for each direction the maximum availability and each band's
  // price and megawatts, as AEMO records them.
  let csvUrl = null;
  function offerCsv() {
    const dirs = Object.keys(DIRS).filter((d) => file.bids[d]);
    const word = (d) => (d === "LOAD" ? "to consume" : file.demand_response ? "to reduce demand" : "to generate");
    const head = ["interval end (NEM time)", "price $/MWh", "dispatch target MW", "estimated market revenue so far $"];
    for (const d of dirs) {
      head.push(`maximum availability ${word(d)} MW`);
      for (let k = 1; k <= 10; k += 1) head.push(`band ${k} price ${word(d)} $/MWh`, `band ${k} ${word(d)} MW`);
    }
    const base = dayStart(), next = addDays(day, 1), rows = [];
    for (let j = 0; j < SLOTS; j += 1) {
      const m = (j + 1) * 5, end = m >= 1440 ? `${next} 00:00` : `${day} ${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
      const r = current[j], row = [end, r.price, r.target, r.revenue == null ? null : Math.round(r.revenue)];
      for (const d of dirs) {
        const o = offer(d, base + j);
        row.push(o ? o.max : null);
        for (let k = 0; k < 10; k += 1) row.push(o ? o.bands[k][0] : null, o ? o.bands[k][1] : null);
      }
      rows.push(row);
    }
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const text = [head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
    if (csvUrl) URL.revokeObjectURL(csvUrl);
    csvUrl = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    $("bid-csv").href = csvUrl;
    $("bid-csv").download = `nem-bids-${unit}-${day}.csv`;
  }

  function key() {
    const ul = $("key");
    const item = (sw, text) => { const li = cell("li"); li.append(sw, text); ul.appendChild(li); };
    item(cell("span", null, "ln ln-demand"), "Dispatch target");
    item(cell("span", null, "ln ln-maxavail"), "Maximum availability");
    item(cell("span", null, "ln ln-price"), "Price");
    item(cell("span", null, "ln ln-revenue"), "Estimated market revenue so far");
    RANGES.forEach(([, , text], k) => item(cell("span", null, `sw r${k}`), `Band price ${text.replace(/^[A-Z]/, (c) => c.toLowerCase())}`));
    item(cell("span", null, "sw r3 faded"), "Faded: beyond the maximum availability");
  }

  function pickFromInput(loose) {
    const v = $("unit").value.trim().toLowerCase();
    if (!v) return;
    const hit = list.find((o) => o.label.toLowerCase() === v || o.duid === v)
      || (loose && list.find((o) => o.label.toLowerCase().includes(v)));
    if (hit && hit.sl !== unit) show(hit.sl, day, false);
  }

  function fromHash() {
    const [sl, d] = decodeURIComponent(location.hash.slice(1) || "").split("/");
    return units.units[sl] ? [sl, d] : null;
  }

  async function start() {
    key();
    units = await getJSON("/data/bids/units.json");
    if (units.rebuilt_note) $("archive-note").textContent = units.rebuilt_note;
    list = Object.entries(units.units).map(([sl, u]) => ({ sl, duid: u.duid.toLowerCase(), label: `${NameCase.station(u.station) || u.duid} — ${u.duid}` }))
      .sort((a, b) => a.label.localeCompare(b.label));
    const dl = $("units");
    for (const { label } of list) { const o = document.createElement("option"); o.value = label; dl.appendChild(o); }
    $("unit").addEventListener("input", () => pickFromInput(false));
    $("unit").addEventListener("change", () => pickFromInput(true));
    $("bid-t").addEventListener("input", () => select(Number($("bid-t").value)));
    $("bid-high").addEventListener("click", () => { if (current) select(highest()); });
    $("bid-end").addEventListener("click", () => select(SLOTS - 1));
    $("prev").addEventListener("click", () => step(-1));
    $("next").addEventListener("click", () => step(1));
    $("pick").addEventListener("change", () => { if ($("pick").value) show(unit, $("pick").value, false); });
    window.addEventListener("hashchange", () => {
      const h = fromHash();
      if (h && (h[0] !== unit || h[1] !== day)) show(h[0], h[1], false);
    });
    let t = 0;
    window.addEventListener("resize", () => {
      clearTimeout(t);
      t = setTimeout(() => { if (current) { moveLine = draw(current); moveLine(sel); } }, 150);
    });
    const h = fromHash();
    if (h) return show(h[0], h[1], false);
    // With no unit asked for, one picked at random from those with bids in the newest month.
    const newest = list.reduce((m, o) => (units.units[o.sl].last > m ? units.units[o.sl].last : m), "");
    const pool = list.filter((o) => units.units[o.sl].last === newest);
    if (!pool.length) { $("headline").textContent = "No bids are on hand yet."; return; }
    return show(pool[Math.floor(Math.random() * pool.length)].sl, null, true);
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
