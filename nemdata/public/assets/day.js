// "The latest day on the grid": reads the build's status, index and region-day files from /data/ and
// draws one region's day: price on top, output by fuel stacked below with rooftop solar on top,
// charging and pumping below zero, demand and net imports as lines. Tap or point for one interval's
// figures. A banner shows when the newest day is more than 3 days old. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const STACK = [
    ["coal", "Coal", "#e76624"], ["gas", "Gas", "#00a888"], ["hydro", "Hydro", "#0aac23"],
    ["other", "Other", "#8a8f93"], ["battery", "Batteries", "#9887ef"], ["wind", "Wind", "#338ced"],
    ["solar", "Solar farms", "#d28e05"], ["rooftop", "Rooftop solar", "#f3cf6b"],
  ];
  const CHARGE = ["charging", "Charging and pumping", "#c9bff7"];
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  let index = null, region = "nsw", day = null, data = null, dateNote = "";

  const fmtDate = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const fmtDay = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const hhmm = (i) => { const m = (i + 1) * 5; return `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };
  const num = (v, dp = 0) => (v == null ? "–" : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
  const daysBetween = (a, b) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 864e5);
  const addDays = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  // A date typed into the address: kept only if it reads as one, and then written the usual way.
  const asDay = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(Date.parse(s + "T00:00:00Z")) ? addDays(s, 0) : null);

  // The days on hand for a region (index.json): first, last and the missing ones. An older index
  // listed every day; read that too.
  function span(r) {
    const s = index.regions[r] || {};
    if (!Array.isArray(s)) return s;
    if (!s.length) return {};
    const have = new Set(s), missing = [];
    for (let x = s[0]; x < s[s.length - 1]; x = addDays(x, 1)) if (!have.has(x)) missing.push(x);
    return { first: s[0], last: s[s.length - 1], missing };
  }
  function has(r, d) {
    const s = span(r);
    return !!(d && s.first && d >= s.first && d <= s.last && !(s.missing || []).includes(d));
  }
  function stepDay(r, d, n) {
    const s = span(r);
    for (let x = addDays(d, n), i = 0; i < 400; x = addDays(x, n), i += 1) {
      if (x < s.first || x > s.last) return null;
      if (has(r, x)) return x;
    }
    return null;
  }

  function el(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  async function getJSON(path) {
    const r = await fetch(path, { cache: "no-cache" });
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    return r.json();
  }

  // The intervals AEMO's own records have no output figures for (a known gap): left blank, never zero.
  const gapsOf = (d) => new Set(d.output_missing || []);

  function series(d) {
    const s = {}, gap = gapsOf(d);
    for (const [k] of STACK) s[k] = (d.output[k] || []).map((v) => v || 0);
    const roof = d.rooftop_solar ? d.rooftop_solar.mw : null;
    s.rooftop = d.price.map((_, i) => (roof && !gap.has(i) ? roof[Math.floor(i / 6)] || 0 : 0));
    s.charging = d.charging.map((v) => v || 0);
    return s;
  }

  // Runs of consecutive intervals, as [first, last] pairs: those with output figures (keep = true) or
  // those without.
  function runs(n, gap, keep) {
    const out = [];
    for (let i = 0; i < n; i += 1) {
      if (gap.has(i) === keep) continue;
      if (out.length && out[out.length - 1][1] === i - 1) out[out.length - 1][1] = i;
      else out.push([i, i]);
    }
    return out;
  }

  function shares(s, hasRoof) {
    const energy = {};
    let total = 0;
    for (const [k] of STACK) {
      energy[k] = s[k].reduce((a, v) => a + v, 0) / 12;
      total += energy[k];
    }
    const pct = {};
    for (const k in energy) pct[k] = total > 0 ? (100 * energy[k]) / total : 0;
    return { pct, ws: pct.wind + pct.solar + (hasRoof ? pct.rooftop : 0) };
  }

  function nice(max) {
    const p = Math.pow(10, Math.floor(Math.log10(Math.max(max, 1))));
    for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= max) return m * p;
    return 10 * p;
  }

  function draw() {
    const svg = $("chart");
    svg.textContent = "";
    // Drawn at the width it's shown at, so text stays readable on a phone.
    const W = Math.max(320, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 470 : 520;
    const L = small ? 52 : 64, R = 12, P0 = 30, P1 = small ? 100 : 120, M0 = P1 + 50, M1 = H - 36;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const d = data, s = series(d), n = d.price.length, gap = gapsOf(d);
    const have = runs(n, gap, true);
    const x = (i) => L + (i * (W - L - R)) / (n - 1);
    // Price panel
    const pmin = Math.min(0, ...d.price), pmax = Math.max(...d.price, 1);
    const py = (v) => P1 - ((v - pmin) * (P1 - P0)) / (pmax - pmin || 1);
    el("text", { x: 0, y: P0 - 14, class: "axis" }, svg).textContent = "Price, $/MWh";
    for (const v of [pmin, pmax]) {
      el("line", { x1: L, x2: W - R, y1: py(v), y2: py(v), class: "grid" }, svg);
      el("text", { x: L - 6, y: py(v) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(v);
    }
    if (pmin < 0) el("line", { x1: L, x2: W - R, y1: py(0), y2: py(0), class: "zero" }, svg);
    el("path", { d: d.price.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${py(v).toFixed(1)}`).join(""), class: "price" }, svg);
    // Main panel
    const tops = s.coal.map((_, i) => STACK.reduce((a, [k]) => a + s[k][i], 0));
    const top = Math.max(...tops, ...d.demand.map((v) => v || 0), ...d.net_imports.map((v) => v || 0), 1);
    const bottom = Math.min(0, ...s.charging, ...d.net_imports.map((v) => v || 0));
    const step = nice((top - bottom) / 5);
    const hi = Math.ceil(top / step) * step, lo = Math.floor(bottom / step) * step;
    const my = (v) => M1 - ((v - lo) * (M1 - M0)) / (hi - lo || 1);
    for (let t = lo; t <= hi + 1e-9; t += step) {
      el("line", { x1: L, x2: W - R, y1: my(t), y2: my(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: my(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: M0 - 16, class: "axis" }, svg).textContent = "Power, MW";
    // A known gap in AEMO's records: shaded across the output panel, with nothing drawn under it.
    for (const [a, b] of runs(n, gap, false)) {
      const x0 = x(Math.max(0, a - 1)), x1 = x(Math.min(n - 1, b + 1));
      el("rect", { x: x0.toFixed(1), y: M0, width: Math.max(2, x1 - x0).toFixed(1), height: M1 - M0, class: "gapband" }, svg);
    }
    const base = new Array(n).fill(0);
    const span = (vals, a, b) => vals.slice(a, b + 1).map((v, j) => `${x(a + j).toFixed(1)},${my(v).toFixed(1)}`);
    for (const [k, , colour] of STACK) {
      const upper = base.map((b, i) => b + s[k][i]);
      if (s[k].some((v) => v > 0)) {
        for (const [a, b] of have) {
          el("path", { d: `M${span(upper, a, b).join("L")}L${span(base, a, b).reverse().join("L")}Z`, fill: colour, class: "area" }, svg);
        }
      }
      upper.forEach((v, i) => { base[i] = v; });
    }
    if (s.charging.some((v) => v < 0)) {
      for (const [a, b] of have) {
        el("path", { d: `M${x(a)},${my(0)}L${span(s.charging, a, b).join("L")}L${x(b)},${my(0)}Z`, fill: CHARGE[2], class: "area charge" }, svg);
      }
    }
    const line = (vals, cls) => el("path", { d: vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${my(v || 0).toFixed(1)}`).join(""), class: cls }, svg);
    line(d.net_imports, "imports");
    line(d.demand, "demand");
    for (const h of small ? [6, 12, 18] : [3, 6, 9, 12, 15, 18, 21]) {
      const i = h * 12 - 1;
      el("line", { x1: x(i), x2: x(i), y1: M1, y2: M1 + 6, class: "grid" }, svg);
      el("text", { x: x(i), y: M1 + 22, class: "tick", "text-anchor": "middle" }, svg).textContent = `${String(h).padStart(2, "0")}:00`;
    }
    const guide = el("line", { x1: 0, x2: 0, y1: P0, y2: M1, class: "guide", visibility: "hidden" }, svg);
    const pick = (ev) => {
      const r = svg.getBoundingClientRect();
      const fx = ((ev.clientX - r.left) / r.width) * W;
      const i = Math.max(0, Math.min(n - 1, Math.round(((fx - L) * (n - 1)) / (W - L - R))));
      guide.setAttribute("x1", x(i)); guide.setAttribute("x2", x(i)); guide.setAttribute("visibility", "visible");
      const parts = STACK.filter(([k]) => s[k][i] > 0.5).map(([k, label]) => `${label} ${num(s[k][i])}`);
      if (s.charging[i] < -0.5) parts.push(`charging and pumping ${num(-s.charging[i])}`);
      $("readout").textContent = `${hhmm(i)}: price ${money(d.price[i])}/MWh; demand ${num(d.demand[i])} MW; `
        + `net imports ${num(d.net_imports[i])} MW. `
        + (gap.has(i) ? "Output by fuel: AEMO's records have no figures for this interval." : `Output (MW): ${parts.join(", ") || "none"}.`);
    };
    svg.onpointermove = pick;
    svg.onclick = pick;
  }

  // One sentence: the day's largest source by name, then wind and solar together, so neither is
  // reported without the other. Works whichever source leads, in any region.
  const LEAD = { coal: "Coal", gas: "Gas", hydro: "Hydro", wind: "Wind", solar: "Solar farms", battery: "Batteries", other: "Other sources", rooftop: "Rooftop solar" };
  function headline(pct, ws, hasRoof, name, when, early) {
    const keys = STACK.map(([k]) => k).filter((k) => hasRoof || k !== "rooftop");
    const top = keys.reduce((a, k) => (pct[k] > pct[a] ? k : a), keys[0]);
    const wsName = hasRoof ? "wind and solar (rooftops included)" : "wind and solar farms";
    const together = ["wind", "solar", "rooftop"].includes(top) ? " together" : "";
    const tail = hasRoof ? "." : early ? "; AEMO's rooftop solar estimates begin in August 2016."
      : "; AEMO's rooftop solar estimate for the day isn't out yet.";
    return `${LEAD[top]} made ${num(pct[top])}% and ${wsName}${together} ${num(ws)}% of the power generated in ${name} on ${when}${tail}`;
  }

  function describe() {
    const d = data, s = series(d), hasRoof = !!d.rooftop_solar, { pct, ws } = shares(s, hasRoof);
    const name = REGIONS[region], when = fmtDate(d.date);
    $("headline").textContent = headline(pct, ws, hasRoof, name, when, d.date < "2016-08-01")
      + (d.provisional ? " These are early figures from AEMO's next-morning report; its full records replace them about two days later." : "");
    const avg = d.price.reduce((a, v) => a + v, 0) / d.price.length;
    const peak = d.demand.reduce((b, v, i) => ((v || 0) > (d.demand[b] || 0) ? i : b), 0);
    const mix = STACK.filter(([k]) => pct[k] >= 0.5 && (k !== "rooftop" || hasRoof)).map(([k, label]) => `${label.toLowerCase()} ${num(pct[k])}%`);
    const gaps = gapsOf(d).size;
    $("chart-summary").textContent = `${name}, ${when}. Average price ${money(avg)}/MWh (lowest ${money(Math.min(...d.price))}, `
      + `highest ${money(Math.max(...d.price))}). Demand peaked at ${num(d.demand[peak])} MW at ${hhmm(peak)}. `
      + `Shares of the power generated in the region: ${mix.join(", ")}.`
      + (gaps ? ` Output by fuel is missing from AEMO's records for ${gaps} interval${gaps === 1 ? "" : "s"} (shaded); the shares are of the rest of the day.` : "");
    const words = [dateNote, gaps ? d.output_missing_note || "" : ""].filter(Boolean).join(" ");
    $("datenote").textContent = words;
    $("datenote").hidden = !words;
    $("legend-gap").hidden = !gaps;
    $("download").href = `/data/day/${region}/${d.date}.json`;
    $("day").textContent = fmtDay(d.date);
    $("pick").value = d.date;
    $("prev").disabled = !stepDay(region, d.date, -1);
    $("next").disabled = !stepDay(region, d.date, 1);
    $("readout").textContent = "Tap or point at the chart to see the figures for a 5-minute interval.";
  }

  // The day to show for a date asked for (in the address, the date picker or a region tab): that date
  // when it's on hand, otherwise the nearest day that is, with a note saying why.
  function choose(r, asked) {
    const s = span(r), d = asDay(asked);
    if (!s.first) return [null, ""];
    if (!d || d > s.last) return [s.last, ""];
    if (d < s.first) {
      return [s.first, `This view begins on ${fmtDate(s.first)}, when AEMO's 5-minute records of each power station's output start.`];
    }
    if (has(r, d)) return [d, ""];
    const back = stepDay(r, d, -1), fwd = stepDay(r, d, 1);
    const near = back && (!fwd || daysBetween(back, d) <= daysBetween(d, fwd)) ? back : fwd;
    const gap = (index.gaps || {})[d];
    if (gap) return [near, `${fmtDate(d)} isn't shown: ${gap} This is the nearest complete day.`];
    return [near, `The figures for ${REGIONS[r]} on ${fmtDate(d)} are incomplete, so that day isn't shown. This is the nearest complete day.`];
  }

  async function show(r, dayIso) {
    region = r;
    const [d, note] = choose(region, dayIso);
    day = d;
    dateNote = note;
    $("datenote").textContent = note;
    $("datenote").hidden = !note;
    $("pick").min = span(region).first || ""; $("pick").max = span(region).last || "";
    for (const b of $("regions").children) b.setAttribute("aria-selected", String(b.dataset.region === region));
    if (!day) { $("headline").textContent = `No days for ${REGIONS[region]} yet.`; return; }
    history.replaceState(null, "", `#${region}/${day}`);
    data = await getJSON(`/data/day/${region}/${day}.json`);
    describe();
    draw();
  }

  async function start() {
    const legend = $("legend");
    for (const [, label, colour] of [...STACK, CHARGE]) {
      const li = document.createElement("li"), sw = document.createElement("span");
      sw.className = "sw";
      sw.style.background = colour;
      li.append(sw, label);
      legend.appendChild(li);
    }
    for (const [label, cls] of [["Demand", "ln-demand"], ["Net imports", "ln-imports"], ["Price", "ln-price"]]) {
      const li = document.createElement("li"), sw = document.createElement("span");
      sw.className = `ln ${cls}`;
      li.append(sw, label);
      legend.appendChild(li);
    }
    const gapItem = document.createElement("li"), gapSw = document.createElement("span");
    gapSw.className = "sw sw-gap";
    gapItem.id = "legend-gap";
    gapItem.hidden = true;
    gapItem.append(gapSw, "No figures in AEMO's records");
    legend.appendChild(gapItem);
    for (const [k, name] of Object.entries(REGIONS)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = k.toUpperCase(); b.title = name;
      b.onclick = () => show(k, day);
      $("regions").appendChild(b);
    }
    const [status, idx] = await Promise.all([getJSON("/data/status.json"), getJSON("/data/index.json")]);
    index = idx;
    const age = status.latest_day ? daysBetween(status.latest_day, marketToday()) : null;
    if (age === null || age > 3) {
      const b = $("stale");
      b.hidden = false;
      b.textContent = status.latest_day
        ? `The newest day here is ${fmtDate(status.latest_day)}, ${age} days ago. The daily update may have stopped, so these figures are not current.`
        : "No complete day is available yet.";
    }
    const [r, dd] = (location.hash.slice(1) || "").split("/");
    $("prev").onclick = () => { const d = stepDay(region, day, -1); if (d) show(region, d); };
    $("next").onclick = () => { const d = stepDay(region, day, 1); if (d) show(region, d); };
    $("pick").onchange = () => { const v = $("pick").value; if (v) show(region, v); };
    await show(REGIONS[r] ? r : "nsw", dd || status.latest_day);
    window.addEventListener("hashchange", () => {
      const [r2, d2] = location.hash.slice(1).split("/");
      if (REGIONS[r2] && (r2 !== region || d2 !== day)) show(r2, d2);
    });
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => data && draw(), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
