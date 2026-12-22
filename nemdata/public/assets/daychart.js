// The day chart shared by "a day on the grid" and the live "today so far": price on top; output by
// fuel stacked below, with rooftop solar on top where the day has AEMO's estimate; charging and pumping
// below zero; demand and net imports as 1.5 px lines, each with a 1 px dark edge at half strength so it
// shows over any fill. A one-line key under the chart names the day's fuels in stacking order; nothing is
// written on the chart itself. Nothing happens on hover. A "Time of day" slider (drag it, or use
// the arrow keys) and two buttons move a dashed line, and a table under the chart gives that 5-minute
// interval's figures in stacking order, top of the stack first, with sources at zero kept in grey. A
// missing figure is a gap, never zero: a known gap in AEMO's records is shaded, and the live chart shades
// the rest of the day as "not yet". Where AEMO's price-setter records are on hand for the day, a thin
// strip under the price shows which fuel's offers set the price each 5 minutes (split where more than one
// did), and the table names them. Used as window.DayChart; no other site is contacted.
(() => {
  // Fuel colours, bottom of the stack first. Every pair of neighbours stays clearly apart for normal vision
  // and for red-, green- and blue-blind readers. Charging and pumping is the batteries colour with stripes.
  const STACK = [
    ["coal", "Coal", "#a6561c"], ["gas", "Gas", "#6dd3bd"], ["hydro", "Hydro", "#178a4c"],
    ["other", "Other", "#8a8f93"], ["battery", "Batteries", "#5a64c8"], ["wind", "Wind", "#7fa6e3"],
    ["solar", "Solar farms", "#eea23a"], ["rooftop", "Rooftop solar", "#fff59e"],
  ];
  const CHARGE = { label: "Charging and pumping", colour: "#5a64c8", ground: "#0d0f10" };
  const SLOTS = 288;
  const NS = "http://www.w3.org/2000/svg";
  // Who set the price: the groups of /data/setters/day/ in their order (bit 0 first); loads striped.
  const SETBY = [["coal", "Coal", "#a6561c"], ["gas", "Gas", "#6dd3bd"], ["hydro", "Hydro", "#178a4c"], ["other", "Other", "#8a8f93"],
    ["battery", "Batteries", "#5a64c8"], ["wind", "Wind", "#7fa6e3"], ["solar", "Solar farms", "#eea23a"], ["basslink", "Basslink", "#d87ab4"],
    ["charging", "Charging and pumping", "#5a64c8", true], ["loads", "Other loads", "#8a8f93", true]];
  const B32 = "0123456789abcdefghijklmnopqrstuv";
  // A day's string of 288 two-character codes, as the groups (indexes into SETBY) that set each interval's
  // price: [] none recorded, "adjusted" left out (price changed after dispatch, or market suspended), null unknown.
  function setters(day) {
    if (typeof day !== "string" || day.length !== SLOTS * 2) return null;
    return Array.from({ length: SLOTS }, (_, i) => {
      const c = day.slice(2 * i, 2 * i + 2);
      if (c === "--") return null;
      if (c === "zz") return "adjusted";
      const v = B32.indexOf(c[0]) * 32 + B32.indexOf(c[1]);
      return SETBY.map((_, k) => k).filter((k) => (v >> k) & 1);
    });
  }
  const setText = (s) => (s === undefined ? "Not published yet" : s === null ? "Not in AEMO's records"
    : s === "adjusted" ? "None: AEMO changed the price after dispatch" : !s.length ? "No energy offer recorded"
      : s.map((k) => SETBY[k][1]).join(" and "));

  const num = (v, dp = 0) => (v == null ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  const signed = (v) => (v == null ? "–" : `${v >= 0.5 ? "+" : v <= -0.5 ? "−" : ""}${num(Math.abs(v))}`);

  // The end of slot i (0 to 287, each 5 minutes from midnight) as a clock time: 12:05 am to midnight.
  function clock(i) {
    const m = (i + 1) * 5;
    if (m >= 1440) return "midnight";
    const h = Math.floor(m / 60);
    return `${h % 12 || 12}:${String(m % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`;
  }

  const hasRoof = (d) => !!(d.rooftop_solar && Array.isArray(d.rooftop_solar.mw));
  // Today's estimate, and a day's of first figures, comes half an hour at a time (`to` is how far it goes): a half-hour with
  // none isn't out yet, so only rooftop solar is left out there, and nothing is shaded.
  const roofComing = (d) => hasRoof(d) && !!d.rooftop_solar.to;
  // AEMO's gaps: intervals its records lack unit output for, and the 5 minutes of any half-hour its rooftop solar
  // estimate is missing (both listed in known-gaps.csv); left blank and shaded, and out of the day's shares.
  const gapsOf = (d) => {
    const g = new Set(d.output_missing || []);
    if (hasRoof(d) && !roofComing(d)) d.rooftop_solar.mw.forEach((v, k) => { if (v == null) for (let i = k * 6; i < k * 6 + 6; i += 1) g.add(i); });
    return g;
  };

  // Output by fuel, and charging, at slot i; null where there is no reading or AEMO's records lack it.
  function mixAt(d, i, gaps) {
    if (gaps.has(i)) return null;
    const o = {};
    for (const [k] of STACK) {
      if (k === "rooftop") continue;
      const v = ((d.output || {})[k] || [])[i];
      if (v == null) return null;
      o[k] = Math.max(0, v);
    }
    const roof = hasRoof(d) ? d.rooftop_solar.mw[Math.floor(i / 6)] : 0;
    o.rooftop = roof == null && roofComing(d) ? null : Math.max(0, roof || 0);
    o.charging = Math.min(0, (d.charging || [])[i] || 0);
    return o;
  }

  // The fuels day d has up to slot `last` (any reading of 0.5 MW or more), top of the stack first, then
  // charging and pumping if there was any.
  function fuelsOf(d, last = SLOTS - 1) {
    const gaps = gapsOf(d), seen = new Set();
    for (let i = 0; i <= last; i += 1) {
      const m = mixAt(d, i, gaps);
      if (!m) continue;
      for (const [k] of STACK) if (m[k] >= 0.5) seen.add(k);
      if (m.charging <= -0.5) seen.add("charging");
    }
    const out = STACK.filter(([k]) => seen.has(k)).reverse().map(([key, label, colour]) => ({ key, label, colour }));
    if (seen.has("charging")) out.push({ key: "charging", label: CHARGE.label, colour: null });
    return out;
  }

  // A CSV file from a header row and rows of values (a missing value stays empty), offered as a download
  // from the link with the given id. Made in the page from the figures already loaded.
  const csvUrls = new Map();
  function offerCsv(id, name, head, rows) {
    const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const text = [head, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
    const a = document.getElementById(id);
    if (!a) return;
    if (csvUrls.has(id)) URL.revokeObjectURL(csvUrls.get(id));
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
    csvUrls.set(id, url);
    a.href = url;
    a.download = name;
  }

  // Day d as CSV rows, interval end in NEM time, up to slot `last`: price, demand, net imports, output by
  // fuel (bottom of the stack first), charging and pumping, and rooftop solar where the day has it.
  function csvOf(d, last = SLOTS - 1, date = d.date) {
    const gaps = gapsOf(d), roof = hasRoof(d), fuels = STACK.filter(([k]) => k !== "rooftop");
    const head = ["interval end (NEM time)", "price $/MWh", "demand MW", "net imports MW",
      ...fuels.map(([, label]) => `${label.toLowerCase()} MW`), "charging and pumping MW (power used)",
      ...(roof ? ["rooftop solar MW (AEMO's half-hourly estimate)"] : [])];
    const next = new Date(Date.parse(date + "T00:00:00Z") + 864e5).toISOString().slice(0, 10);
    const rows = [];
    for (let i = 0; i <= last; i += 1) {
      const m = (i + 1) * 5, end = m >= 1440 ? `${next} 00:00` : `${date} ${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
      const out = (k) => (gaps.has(i) ? null : ((d.output || {})[k] || [])[i] ?? null);
      const ch = gaps.has(i) ? null : (d.charging || [])[i];
      rows.push([end, d.price[i], d.demand[i], d.net_imports[i], ...fuels.map(([k]) => out(k)),
        ch == null ? null : Math.round(-Math.min(0, ch) * 10) / 10, ...(roof ? [d.rooftop_solar.mw[Math.floor(i / 6)] ?? null] : [])]);
    }
    return [head, rows];
  }

  // Slots (in order) split wherever two in a row are more than `step` slots apart.
  function groups(slots, step) {
    const out = [];
    for (const i of slots) {
      const g = out[out.length - 1];
      if (g && i - g[g.length - 1] <= step) g.push(i);
      else out.push([i]);
    }
    return out;
  }

  // The figures at slot i for the table. The live chart reads output by fuel every 10 minutes, a little
  // after price and demand, so where slot i has no reading it gives the newest one up to `back` slots
  // before (15 minutes for the live chart), and says when it was measured: AEMO reads output at the start of each
  // 5-minute interval, so that is the end of the interval before it.
  function point(d, i, back = 0) {
    const gaps = gapsOf(d);
    let m = mixAt(d, i, gaps), note = "";
    for (let k = 1; !m && k <= back && i - k >= 0 && !gaps.has(i); k += 1) {
      if ((m = mixAt(d, i - k, gaps))) note = `Output by fuel as measured at ${i - k > 0 ? clock(i - k - 1) : "12:00 am"}.`;
    }
    if (!m) note = gaps.has(i) ? "AEMO's records have no output figures for this interval." : "No reading of output by fuel for this time.";
    const keys = STACK.filter(([k]) => k !== "rooftop" || hasRoof(d));
    if (m && m.rooftop === null) note = `${note} Rooftop solar isn't out yet for this time (AEMO's estimate comes about 35 minutes after each half hour); the shares are of the rest.`.trim();
    const total = m ? keys.reduce((a, [k]) => a + (m[k] || 0), 0) : 0;
    // In stacking order, top of the stack first, so each row sits where its band does.
    const rows = keys.map(([key, label, colour]) => ({
      key, label, colour, mw: m ? m[key] : null, share: m && m[key] != null && total > 0 ? (100 * m[key]) / total : null,
    })).reverse();
    return {
      time: clock(i), rows, note, price: d.price[i] ?? null, demand: d.demand[i] ?? null,
      imports: d.net_imports[i] ?? null, charging: m ? -m.charging : null,
    };
  }

  // "How to read this chart", its last step: the chosen interval in words, from the same figures as the table.
  function howtoText(p) {
    const price = p.price == null ? "" : ` The price is ${money(p.price)}/MWh.`;
    const lines = p.demand == null ? "" : ` The demand line is at ${num(p.demand)} MW`
      + (p.imports == null ? "." : ` and the net imports line at ${signed(p.imports)} MW${p.imports < -0.5 ? " (power going out to other regions)" : ""}.`);
    const on = p.rows.filter((r) => r.mw != null && r.mw >= 0.5);
    if (!on.length) return `At ${p.time}: ${p.note || "no reading of output by fuel."}${lines}${price}`;
    const total = on.reduce((a, r) => a + r.mw, 0), top = on.reduce((b, r) => (r.mw > b.mw ? r : b));
    return `At ${p.time}, the top of the stack is at ${num(total)} MW; the thickest layer is ${top.label.toLowerCase()}, ${num(top.mw)} MW `
      + `(${num(top.share)}% of it).${lines}${price}`;
  }

  // The slot with the highest demand, up to `last`.
  function peakOf(d, last) {
    let best = -1;
    for (let i = 0; i <= last; i += 1) if (d.demand[i] != null && (best < 0 || d.demand[i] > d.demand[best])) best = i;
    return Math.max(0, best);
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

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent.appendChild(e);
    return e;
  }

  // Draws day d up to slot `last`; `step` is how many slots apart readings of output by fuel may be and
  // still be joined; `notYet` shades the rest of the day. Returns a function that moves the dashed line.
  function draw(svg, d, { last = SLOTS - 1, step = 1, notYet = false, setby = null } = {}) {
    svg.textContent = "";
    // Drawn at the width it's shown at, so text stays readable on a phone.
    const W = Math.max(320, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 470 : 520;
    const L = small ? 52 : 64, R = 12, P0 = 30, P1 = small ? 100 : 120, M0 = P1 + (setby ? 64 : 50), M1 = H - 36;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const x = (i) => L + (i * (W - L - R)) / (SLOTS - 1);
    const gaps = gapsOf(d), roof = hasRoof(d);
    // Charging and pumping's stripes: a 6 px tile at 45 degrees with a 2 px stripe in the page colour.
    const stripes = `${svg.id || "chart"}-stripes`;
    const defs = el("defs", {}, svg);
    const pat = el("pattern", { id: stripes, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
    el("rect", { width: 6, height: 6, fill: CHARGE.colour }, pat);
    el("rect", { width: 2, height: 6, fill: CHARGE.ground }, pat);
    const greyStripes = `${svg.id || "chart"}-grey`;
    const gpat = el("pattern", { id: greyStripes, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
    el("rect", { width: 6, height: 6, fill: "#8a8f93" }, gpat);
    el("rect", { width: 2, height: 6, fill: CHARGE.ground }, gpat);
    const pSlots = [], mix = new Map();
    for (let i = 0; i <= last; i += 1) {
      if (d.price[i] != null) pSlots.push(i);
      const m = mixAt(d, i, gaps);
      if (m) mix.set(i, m);
    }
    // Points along a run of slots; y gets the slot and its place in the run. A run of one reading is
    // drawn 3 px wide so it can be seen.
    const pts = (slots, y) => (slots.length > 1 ? slots.map((i, j) => `${x(i).toFixed(1)},${y(i, j).toFixed(1)}`)
      : [-1.5, 1.5].map((dx) => `${(x(slots[0]) + dx).toFixed(1)},${y(slots[0], 0).toFixed(1)}`));

    // Price panel
    const prices = pSlots.map((i) => d.price[i]);
    // Round ticks with zero marked, up to the step above the day's highest price, so the line never hugs
    // the top; the day's own lowest and highest prices are in the written summary.
    const pt = ticks(Math.min(0, ...prices), Math.max(1, ...prices), 3), pmin = pt[0], ptop = pt[pt.length - 1];
    const py = (v) => P1 - ((v - pmin) * (P1 - P0)) / (ptop - pmin || 1);
    el("text", { x: 0, y: P0 - 14, class: "axis" }, svg).textContent = "Price, $/MWh";
    for (const v of pt) {
      el("line", { x1: L, x2: W - R, y1: py(v), y2: py(v), class: v === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: py(v) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(v);
    }

    // Who set the price: a strip under the price panel, each interval split among the groups that set it.
    if (setby) {
      const y0 = P1 + 16, h = 9, cw = (W - L - R) / (SLOTS - 1);
      el("text", { x: L - 6, y: y0 + 8, class: "tick", "text-anchor": "end" }, svg).textContent = "Set by";
      el("rect", { x: L - cw / 2, y: y0, width: W - L - R + cw, height: h, class: "setby-ground" }, svg);
      for (let i = 0; i <= last; i += 1) {
        const s = setby[i];
        if (!Array.isArray(s) || !s.length) continue;
        s.forEach((k, j) => {
          const [, , colour, striped] = SETBY[k];
          el("rect", { x: (x(i) - cw / 2).toFixed(2), y: (y0 + (j * h) / s.length).toFixed(2), width: (cw + 0.3).toFixed(2), height: (h / s.length).toFixed(2),
            fill: striped ? `url(#${k === "charging" ? stripes : greyStripes})` : colour }, svg);
        });
      }
    }

    // Main panel
    const ms = [...mix.values()];
    const lineVals = [];
    for (let i = 0; i <= last; i += 1) for (const v of [d.demand[i], d.net_imports[i]]) if (v != null) lineVals.push(v);
    const top = Math.max(1, ...ms.map((m) => STACK.reduce((a, [k]) => a + m[k], 0)), ...lineVals);
    const bottom = Math.min(0, ...ms.map((m) => m.charging), ...lineVals);
    const mt = ticks(bottom, top, 6), lo = mt[0], hi = mt[mt.length - 1];
    const my = (v) => M1 - ((v - lo) * (M1 - M0)) / (hi - lo || 1);
    for (const t of mt) {
      el("line", { x1: L, x2: W - R, y1: my(t), y2: my(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: my(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: M0 - 16, class: "axis" }, svg).textContent = "Power, MW";

    // A known gap in AEMO's records: shaded across the output panel, with nothing drawn under it.
    for (const g of groups([...gaps].sort((a, b) => a - b), 1)) {
      const x0 = x(Math.max(0, g[0] - 1)), x1 = x(Math.min(SLOTS - 1, g[g.length - 1] + 1));
      el("rect", { x: x0.toFixed(1), y: M0, width: Math.max(2, x1 - x0).toFixed(1), height: M1 - M0, class: "gapband" }, svg);
    }
    // The live chart: the rest of the day, not yet.
    if (notYet && last < SLOTS - 1) {
      const x0 = x(last);
      el("rect", { x: x0.toFixed(1), y: M0, width: (W - R - x0).toFixed(1), height: M1 - M0, class: "notyet" }, svg);
      const room = W - R - x0;
      if (room > 60) {
        el("text", { x: ((x0 + W - R) / 2).toFixed(1), y: ((M0 + M1) / 2).toFixed(1), class: "notyet-label", "text-anchor": "middle" }, svg)
          .textContent = room > 160 ? "Rest of today: not yet" : "Not yet";
      }
    }

    // Output by fuel, stacked, over each run of readings; charging and pumping below zero.
    for (const g of groups([...mix.keys()], step)) {
      const base = g.map(() => 0);
      for (const [k, , colour] of STACK) {
        if (k === "rooftop" && !roof) continue;
        const upper = g.map((i, j) => base[j] + (mix.get(i)[k] || 0)), at = new Map(g.map((i, j) => [i, j]));
        // Every fuel has a figure at each of these slots but rooftop solar, which stops where AEMO's estimate does.
        for (const run of k === "rooftop" ? groups(g.filter((i) => mix.get(i)[k] != null), step) : [g]) {
          if (!run.some((i) => mix.get(i)[k] > 0)) continue;
          const top = pts(run, (i) => my(upper[at.get(i)])), bot = pts(run, (i) => my(base[at.get(i)])).reverse();
          el("path", { d: `M${top.join("L")}L${bot.join("L")}Z`, fill: colour, class: "area" }, svg);
        }
        upper.forEach((v, j) => { base[j] = v; });
      }
      if (g.some((i) => mix.get(i).charging < 0)) {
        const top = pts(g, () => my(0)), bot = pts(g, (i) => my(mix.get(i).charging)).reverse();
        el("path", { d: `M${top.join("L")}L${bot.join("L")}Z`, fill: `url(#${stripes})`, class: "area charge" }, svg);
      }
    }

    // Lines, broken wherever a reading is missing; `halo` draws the same path underneath, 1 px wider each
    // side in the page colour at half strength, so the line shows over pale or matching fills.
    const line = (vals, y, cls, halo) => {
      const slots = [];
      for (let i = 0; i <= last; i += 1) if (vals[i] != null) slots.push(i);
      for (const g of groups(slots, 1)) {
        const dd = `M${pts(g, (i) => y(vals[i])).join("L")}`;
        if (halo) el("path", { d: dd, class: halo }, svg);
        el("path", { d: dd, class: cls }, svg);
      }
    };
    line(d.net_imports, my, "imports", "halo-imports");
    line(d.demand, my, "demand", "halo-demand");
    line(d.price, py, "price");
    for (const h of small ? [6, 12, 18] : [3, 6, 9, 12, 15, 18, 21]) {
      const i = h * 12 - 1;
      el("line", { x1: x(i), x2: x(i), y1: M1, y2: M1 + 6, class: "grid" }, svg);
      el("text", { x: x(i), y: M1 + 22, class: "tick", "text-anchor": "middle" }, svg).textContent = `${String(h).padStart(2, "0")}:00`;
    }
    const pick = el("line", { x1: 0, x2: 0, y1: P0 - 6, y2: M1, class: "pickline" }, svg);
    return (i) => { pick.setAttribute("x1", x(i).toFixed(1)); pick.setAttribute("x2", x(i).toFixed(1)); };
  }

  // One chart and its controls, from the ids of the page's elements: chart, slider, peak, latest, time,
  // rows, price, demand, imports, charging, note and (optional) fuelkey.
  function create(ids, { step = 1, back = 0, notYet = false } = {}) {
    const $ = (k) => document.getElementById(ids[k]);
    let data = null, last = SLOTS - 1, sel = 0, moveLine = () => {}, setby = null;
    const slider = $("slider");
    // A day of first figures (output_step in its file) has output by fuel about every 10 minutes, as today so far does.
    const apart = (n) => (data && data.output_step ? Math.max(n, 3) : n);

    function table() {
      const p = point(data, sel, apart(back));
      $("time").textContent = p.time;
      const body = $("rows");
      body.textContent = "";
      for (const r of p.rows) {
        const tr = document.createElement("tr");
        if (r.mw == null || r.mw < 0.5) tr.className = "zero";
        const th = document.createElement("th"), sw = document.createElement("span");
        th.scope = "row";
        sw.className = "sw";
        sw.style.background = r.colour;
        th.append(sw, r.label);
        const mw = document.createElement("td"), share = document.createElement("td");
        mw.className = "num mw"; share.className = "num";
        mw.textContent = num(r.mw);
        share.textContent = r.share == null ? "–" : `${num(r.share)}%`;
        tr.append(th, mw, share);
        body.appendChild(tr);
      }
      $("price").textContent = p.price == null ? "–" : `${money(p.price)}/MWh`;
      $("demand").textContent = p.demand == null ? "–" : `${num(p.demand)} MW`;
      $("imports").textContent = p.imports == null ? "–" : `${signed(p.imports)} MW`;
      $("charging").textContent = p.charging == null ? "–" : `${num(p.charging)} MW`;
      $("note").textContent = p.note;
      $("note").hidden = !p.note;
      if (ids.setby) $("setby").textContent = setText(setby ? setby[sel] : undefined);
      if (ids.howto && window.howto) window.howto(ids.howto, howtoText(p));
    }

    function select(i) {
      sel = Math.max(0, Math.min(last, Math.round(i)));
      slider.value = String(sel);
      slider.setAttribute("aria-valuetext", clock(sel));
      moveLine(sel);
      table();
    }

    // The one-line key under the chart: the day's fuels in stacking order, top first.
    function key() {
      const ul = ids.fuelkey && $("fuelkey");
      if (!ul) return;
      ul.textContent = "";
      for (const f of fuelsOf(data, last)) {
        const li = document.createElement("li"), sw = document.createElement("span");
        sw.className = f.colour ? "sw" : "sw sw-charge";
        if (f.colour) sw.style.background = f.colour;
        li.append(sw, f.label);
        ul.appendChild(li);
      }
    }

    function redraw() {
      if (!data) return;
      moveLine = draw($("chart"), data, { last, step: apart(step), notYet, setby });
      moveLine(sel);
    }

    slider.addEventListener("input", () => select(Number(slider.value)));
    $("peak").addEventListener("click", () => data && select(peakOf(data, last)));
    $("latest").addEventListener("click", () => data && select(last));
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(redraw, 150); });

    return {
      // A new day: opens on the peak-demand interval, or the latest.
      show(d, { open = "peak", upTo = SLOTS - 1, setters: day = null } = {}) {
        data = d; last = Math.max(0, Math.min(SLOTS - 1, upTo)); setby = setters(day);
        slider.max = String(last);
        redraw();
        key();
        select(open === "latest" ? last : peakOf(d, last));
      },
      // The same day with more readings: stays on the latest if it was there, else where it was.
      update(d, upTo) {
        const atLatest = sel === last;
        data = d; last = Math.max(0, Math.min(SLOTS - 1, upTo));
        slider.max = String(last);
        redraw();
        key();
        select(atLatest ? last : sel);
      },
      get selected() { return sel; },
    };
  }

  window.DayChart = { STACK, CHARGE, SLOTS, SETBY, setters, setText, clock, num, money, signed, ticks, groups, mixAt, gapsOf, roofComing, fuelsOf, point, peakOf, csvOf,
    offerCsv, draw, create };
})();
