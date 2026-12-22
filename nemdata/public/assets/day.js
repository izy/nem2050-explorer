// "A day on the grid": reads the build's status, index and region-day files from /data/ and
// shows one region's day with the shared day chart (daychart.js): price on top, output by fuel stacked
// below with rooftop solar on top, charging and pumping below zero, demand and net imports as lines, and
// a "Time of day" slider with a table of one interval's figures, opening on the peak-demand interval.
// A banner shows when the newest day is more than 3 days old. Where AEMO's price-setter records for the
// day are on hand, the chart's strip and table say which fuel's offers set the price. No other site is contacted.
(() => {
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const { STACK, num, money, mixAt, gapsOf } = window.DayChart;
  const $ = (id) => document.getElementById(id);
  let index = null, region = "nsw", day = null, data = null, dateNote = "", chart = null, setterIndex = null;
  // A trading month's records reach 4 am on the next month's first day, so that month's file exists too, for that day.
  const nextMonth = (m) => { const [y, mo] = m.split("-").map(Number); return mo === 12 ? `${y + 1}-01` : `${y}-${String(mo + 1).padStart(2, "0")}`; };

  const fmtDate = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const fmtDay = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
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

  async function getJSON(path) {
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    return r.json();
  }

  // Each source's share of the day's energy, over the intervals with figures.
  // A half-hour AEMO's rooftop solar estimate is missing for (a known gap).
  const roofGapAny = (d) => !window.DayChart.roofComing(d) && !!(d.rooftop_solar && d.rooftop_solar.mw && d.rooftop_solar.mw.some((v) => v == null));

  function shares(d) {
    const gaps = gapsOf(d), energy = {};
    for (const [k] of STACK) energy[k] = 0;
    for (let i = 0; i < d.price.length; i += 1) {
      // A day of first figures can lack a reading (or have them 10 minutes apart for part of it): the nearest one stands, so that
      // stretch doesn't weigh less than the rest.
      const at = !d.first_figures ? i : [i, i - 1, i + 1, i - 2, i + 2].find((k) => k >= 0 && k < d.price.length && mixAt(d, k, gaps));
      const m = at === undefined ? null : mixAt(d, at, gaps);
      if (m && m.rooftop !== null) for (const [k] of STACK) energy[k] += m[k] / 12;
    }
    const total = Object.values(energy).reduce((a, v) => a + v, 0), pct = {};
    for (const k in energy) pct[k] = total > 0 ? (100 * energy[k]) / total : 0;
    return { pct, ws: pct.wind + pct.solar + pct.rooftop };
  }

  // One sentence: the day's largest source by name, then wind and solar together, so neither is
  // reported without the other. Works whichever source leads, in any region.
  const LEAD = { coal: "Coal", gas: "Gas", hydro: "Hydro", wind: "Wind", solar: "Solar farms", battery: "Batteries", other: "Other sources", rooftop: "Rooftop solar" };
  // The finding only; notes about AEMO's records go in the note box under it.
  function headline(pct, ws, hasRoof, name, when) {
    const keys = STACK.map(([k]) => k).filter((k) => hasRoof || k !== "rooftop");
    const top = keys.reduce((a, k) => (pct[k] > pct[a] ? k : a), keys[0]);
    const wsName = hasRoof ? "wind and solar (rooftops included)" : "wind and solar farms";
    const together = ["wind", "solar", "rooftop"].includes(top) ? " together" : "";
    return `${LEAD[top]} made ${num(pct[top])}% and ${wsName}${together} ${num(ws)}% of the power generated in ${name} on ${when}.`;
  }

  // Which groups set the price most often in the day, in words for the chart summary (fuels only).
  function setWords(setby) {
    const s = window.DayChart.setters(setby);
    if (!s) return " Which fuel set the price each 5 minutes isn't published yet for this day (AEMO's records come 2 to 6 weeks after each month).";
    const count = new Map(), n = s.filter((v) => Array.isArray(v) && v.length).length, known = s.filter((v) => v !== null && v !== undefined).length;
    for (const v of s) if (Array.isArray(v)) for (const k of v) count.set(k, (count.get(k) || 0) + 1);
    const top = [...count.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3);
    if (!n || !top.length) return "";
    // A day AEMO's records only partly cover (the first day of a month whose records aren't out yet) says so.
    const part = known <= s.length - 12 ? ` (AEMO's records cover the first ${num((known * 5) / 60, 1).replace(/\.0$/, "")} hours so far)` : "";
    return ` The strip under the price shows which fuel's offers set it each 5 minutes${part}: most often ${top.map(([k, c]) =>
      `${window.DayChart.SETBY[k][1].toLowerCase()} (${num((100 * c) / n)}% of intervals)`).join(", ")}.`;
  }

  function describe(setby) {
    const d = data, hasRoof = !!d.rooftop_solar, { pct, ws } = shares(d);
    const name = REGIONS[region], when = fmtDate(d.date);
    $("headline").textContent = headline(pct, ws, hasRoof, name, when);
    const early = d.provisional_note ? d.provisional_note : d.provisional ? "These are early figures from AEMO's next-morning report, which leaves out some smaller generators; its full records replace them about two days later." : "";
    // Why rooftop solar is missing: the day file says (not yet out, AEMO's records lack it, or part of it).
    const fileNote = (d.notes || []).find((n) => /rooftop/i.test(n) && /isn't included|missing|no rooftop/.test(n));
    const roof = hasRoof ? (d.notes || []).find((n) => /rooftop solar estimate isn't out yet/.test(n)) || "" : d.date < "2016-08-01" ? "AEMO's rooftop solar estimates begin in August 2016, so rooftop solar isn't included."
      : fileNote || "AEMO's rooftop solar estimate for this day isn't out yet, so rooftop solar isn't included.";
    const prices = d.price.filter((v) => v != null), avg = prices.reduce((a, v) => a + v, 0) / prices.length;
    const peak = d.demand.reduce((b, v, i) => ((v || 0) > (d.demand[b] || 0) ? i : b), 0);
    const mix = STACK.filter(([k]) => pct[k] >= 0.5 && (k !== "rooftop" || hasRoof)).map(([k, label]) => `${label.toLowerCase()} ${num(pct[k])}%`);
    const gaps = gapsOf(d).size;
    $("chart-summary").textContent = `${name}, ${when}. Average price ${money(avg)}/MWh (lowest ${money(Math.min(...prices))}, `
      + `highest ${money(Math.max(...prices))}). Demand peaked at ${num(d.demand[peak])} MW at ${window.DayChart.clock(peak)}. `
      + `Shares of the power generated in the region: ${mix.join(", ")}.`
      + (gaps ? ` Output by fuel${roofGapAny(d) ? " or rooftop solar" : ""} is missing from AEMO's records for ${gaps} interval${gaps === 1 ? "" : "s"} (shaded); the shares are of the rest of the day.` : "")
      + setWords(setby);
    const roofGap = hasRoof ? (d.notes || []).find((n) => /no rooftop solar estimate for the half-hour/.test(n)) || "" : "";
    const words = [dateNote, early, roof, gaps ? d.output_missing_note || "" : "", roofGap].filter(Boolean).join(" ");
    $("datenote").textContent = words;
    $("datenote").hidden = !words;
    $("legend-gap").hidden = !gaps;
    $("download").href = `/data/day/${region}/${d.date}.json`;
    const [head, rows] = window.DayChart.csvOf(d);
    window.DayChart.offerCsv("day-csv", `nem-${region}-${d.date}.csv`, head, rows);
    $("day").textContent = fmtDay(d.date);
    $("pick").value = d.date;
    $("prev").disabled = !stepDay(region, d.date, -1);
    $("next").disabled = !stepDay(region, d.date, 1);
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
    // Who set the price, where AEMO's price-setter records for the day's month are on hand (they come 2 to
    // 6 weeks after a month ends, so the newest days have none yet).
    let setby = null;
    const month = day.slice(0, 7), newest = setterIndex && setterIndex.newest;
    // AEMO's newest month reaches 4 am on the next month's first day, so only that day of the next month has a file.
    if (newest && day <= `${nextMonth(newest)}-01`) {
      try { setby = ((await getJSON(`/data/setters/day/${region}/${month}.json`)).days || {})[day] || null; } catch (e) { setby = null; }
    }
    describe(setby);
    chart.show(data, { open: "peak", setters: setby });
  }

  async function start() {
    chart = window.DayChart.create({ chart: "chart", howto: "day-howto-now", slider: "day-t", peak: "day-peak", latest: "day-latest", time: "day-time",
      rows: "day-rows", price: "day-price", demand: "day-demand", imports: "day-imports", charging: "day-charging", note: "day-note", fuelkey: "day-fuelkey",
      setby: "day-setby" });
    for (const [k, name] of Object.entries(REGIONS)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.region = k; b.textContent = k.toUpperCase(); b.title = name;
      b.onclick = () => show(k, day);
      $("regions").appendChild(b);
    }
    const [status, idx, sidx] = await Promise.all([getJSON("/data/status.json"), getJSON("/data/index.json"),
      getJSON("/data/setters/index.json").catch(() => null)]);
    index = idx;
    setterIndex = sidx;
    const newest = status.newest_day || status.latest_day;
    const age = newest ? daysBetween(newest, marketToday()) : null;
    if (age === null || age > 3) {
      const b = $("stale");
      b.hidden = false;
      b.textContent = newest
        ? `The newest day here is ${fmtDate(newest)}, ${age} days ago. The daily update may have stopped, so these figures are not current.`
        : "No complete day is available yet.";
    }
    const [r, dd] = (location.hash.slice(1) || "").split("/");
    $("prev").onclick = () => { const d = stepDay(region, day, -1); if (d) show(region, d); };
    $("next").onclick = () => { const d = stepDay(region, day, 1); if (d) show(region, d); };
    $("pick").onchange = () => { const v = $("pick").value; if (v) show(region, v); };
    await show(REGIONS[r] ? r : "nsw", dd || newest);
    window.addEventListener("hashchange", () => {
      const [r2, d2] = location.hash.slice(1).split("/");
      if (REGIONS[r2] && (r2 !== region || d2 !== day)) show(r2, d2);
    });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
