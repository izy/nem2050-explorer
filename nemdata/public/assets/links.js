// "Power flows between states": reads the build's status, index and interconnector-day files from /data/ and draws
// one interconnector's day: the price at each end on top, and below it the flow, with the band between
// its import and export limits. Positive flow runs from the first region named to the second. Nothing
// happens on hover: a "Time of day" slider and two buttons move a dashed line, and a table under the chart
// gives that 5-minute interval's figures. A banner shows when the newest day is more than 3 days old.
// Today, and any day the daily files haven't reached yet, come from the live panel's store
// (/data/live/link/<link>/<date>.json): AEMO's 5-minute dispatch figures as first published, labelled so,
// refreshed every 5 minutes while today is open, and replaced by the final figures once the daily update
// brings the day in. The page opens on today. No other site is contacted.
(() => {
  const REGION = { NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  // Common names; AEMO's own name for each is shown beside it.
  const NAMES = {
    "nsw1-qld1": "Queensland–New South Wales (QNI)", "n-q-mnsp1": "Terranora (Directlink)", "vic1-nsw1": "Victoria–New South Wales",
    "v-sa": "Heywood (Victoria–South Australia)", "v-s-mnsp1": "Murraylink (Victoria–South Australia)",
    "nsw1-sa1": "EnergyConnect (New South Wales–South Australia)", "t-v-mnsp1": "Basslink (Tasmania–Victoria)",
  };
  // Tabs name the states each link joins, with the link's common name where it has one.
  const SHORT = { "nsw1-qld1": "Qld–NSW (QNI)", "n-q-mnsp1": "NSW–Qld (Terranora)", "vic1-nsw1": "Vic–NSW", "v-sa": "Vic–SA (Heywood)",
    "v-s-mnsp1": "Vic–SA (Murraylink)", "nsw1-sa1": "NSW–SA (EnergyConnect)", "t-v-mnsp1": "Tas–Vic (Basslink)" };
  const ORDER = ["nsw1-qld1", "n-q-mnsp1", "vic1-nsw1", "v-sa", "v-s-mnsp1", "nsw1-sa1", "t-v-mnsp1"];
  // The most each link has carried, either way, since July 2009, in MW (EnergyConnect: what it is built to carry). In a few
  // 5-minute intervals AEMO's records give a limit many times that (28,819 MW on Basslink), which no link could carry: a limit
  // more than twice the figure here is left off the chart, and the page says so. The files and the CSV keep AEMO's figure.
  const MOST = { "nsw1-qld1": 1377, "n-q-mnsp1": 239, "vic1-nsw1": 1935, "v-sa": 719, "v-s-mnsp1": 270, "nsw1-sa1": 800, "t-v-mnsp1": 597 };
  const odd = (v) => v != null && MOST[link] != null && Math.abs(v) > 2 * MOST[link];
  const drawn = (a) => a.map((v) => (odd(v) ? null : v));
  const P = window.Palette;
  const BAND = "#232627";  // the band between the limits as it shows on the page's ground (style.css): what the flow is drawn on
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  let index = null, link = null, day = null, data = null, sel = 0, moveLine = () => {}, timer = null;

  const fmtDate = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const fmtDay = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  // The end of 5-minute interval i (0 to 287) as a clock time: 12:05 am to midnight.
  const clock = (i) => {
    const m = (i + 1) * 5;
    if (m >= 1440) return "midnight";
    const h = Math.floor(m / 60);
    return `${h % 12 || 12}:${String(m % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`;
  };
  const num = (v, dp = 0) => (v == null ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  const addDays = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  // A date typed into the address: kept only if it reads as one, and then written the usual way.
  const asDay = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(Date.parse(s + "T00:00:00Z")) ? addDays(s, 0) : null);
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
  const daysBetween = (a, b) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 864e5);
  // A count of 5-minute intervals in hours and minutes, which add up exactly: "22 hours 15 minutes",
  // "3 hours", "45 minutes".
  const hours = (n) => {
    const h = Math.floor((n * 5) / 60), m = (n * 5) % 60;
    const hs = h ? `${h} hour${h === 1 ? "" : "s"}` : "", ms = m ? `${m} minute${m === 1 ? "" : "s"}` : "";
    return [hs, ms].filter(Boolean).join(" ") || "0 minutes";
  };

  // The values on hand (live days have empty slots), and a line through them broken where one is missing.
  const known = (a) => a.filter((v) => v != null);
  const pathOf = (a, x, y) => {
    let s = "", pen = false;
    a.forEach((v, i) => { if (v == null) { pen = false; return; } s += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; });
    return s;
  };
  const lastKnown = (a) => { for (let i = a.length - 1; i >= 0; i -= 1) if (a[i] != null) return i; return -1; };
  const firstKnown = (a) => a.findIndex((v) => v != null);
  // A live day's span of figures: "since 12:15 pm" when its first figures came after the day began.
  const since = (d) => { const f = firstKnown(d.flow); return f > 0 ? `since ${clock(f - 1)}` : ""; };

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
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path}: ${r.status}`);
    return r.json();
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

  // The days on hand for an interconnector: first, last and the missing ones in the daily files; after
  // the last, every day to today from the live store.
  const span = (k) => index.links[k] || {};
  const LIVE_FROM = "2026-12-19";  // the live store's first day
  const isLive = (k, d) => { const s = span(k); return !!(d && s.last && d > s.last && d >= LIVE_FROM && d <= marketToday()); };
  function has(k, d) {
    const s = span(k);
    return !!(d && s.first && ((d >= s.first && d <= s.last && !(s.missing || []).includes(d)) || isLive(k, d)));
  }
  function stepDay(k, d, n) {
    const s = span(k), end = marketToday();
    for (let x = addDays(d, n), i = 0; i < 400; x = addDays(x, n), i += 1) {
      if (x < s.first || x > end) return null;
      if (has(k, x)) return x;
    }
    return null;
  }
  const nameOf = (k) => NAMES[k] || `${REGION[span(k).from] || span(k).from}–${REGION[span(k).to] || span(k).to}`;

  function draw() {
    const svg = $("chart");
    svg.textContent = "";
    const W = Math.max(320, Math.min(960, Math.round(svg.getBoundingClientRect().width) || 960));
    const small = W < 600, H = small ? 470 : 520;
    const L = small ? 52 : 64, R = 12, P0 = 30, P1 = small ? 100 : 120, M0 = P1 + 50, M1 = H - 36;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const d = data, n = d.flow.length;
    const x = (i) => L + (i * (W - L - R)) / (n - 1);
    // Prices at each end
    const ps = known([...d.price_from, ...d.price_to]);
    const pt = ticks(Math.min(0, ...ps), Math.max(...ps, 1), 3), pmin = pt[0], pmax = pt[pt.length - 1];
    const py = (v) => P1 - ((v - pmin) * (P1 - P0)) / (pmax - pmin || 1);
    el("text", { x: 0, y: P0 - 14, class: "axis" }, svg).textContent = "Price at each end, $/MWh";
    for (const v of pt) {
      el("line", { x1: L, x2: W - R, y1: py(v), y2: py(v), class: v === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: py(v) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(v);
    }
    for (const [vals, cls] of [[d.price_from, "pfrom"], [d.price_to, "pto"]]) {
      el("path", { d: pathOf(vals, x, py), class: cls }, svg);
    }
    // Flow and limits
    const exp = d.export_limit ? drawn(d.export_limit) : null, imp = d.export_limit ? drawn(d.import_limit) : null;
    const lims = exp ? known([...exp, ...imp]) : [];
    const top = Math.max(...known(d.flow), ...lims, 1), bottom = Math.min(...known(d.flow), ...lims, -1);
    const ft = ticks(bottom, top, 6), lo = ft[0], hi = ft[ft.length - 1];
    const my = (v) => M1 - ((v - lo) * (M1 - M0)) / (hi - lo || 1);
    for (const t of ft) {
      el("line", { x1: L, x2: W - R, y1: my(t), y2: my(t), class: t === 0 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: my(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: M0 - 16, class: "axis" }, svg).textContent = `Flow, MW (above zero: ${small ? "to" : "towards"} ${REGION[d.to] || d.to})`;
    if (d.export_limit) {
      // The band between the limits, one piece for each run of intervals with both limits.
      let run = [];
      const band = () => {
        if (run.length > 1) {
          const up = run.map((i) => `${x(i).toFixed(1)},${my(exp[i]).toFixed(1)}`);
          const down = run.map((i) => `${x(i).toFixed(1)},${my(imp[i]).toFixed(1)}`).reverse();
          el("path", { d: `M${up.join("L")}L${down.join("L")}Z`, class: "band" }, svg);
        }
        run = [];
      };
      exp.forEach((v, i) => { if (v == null || imp[i] == null) band(); else run.push(i); });
      band();
      for (const vals of [exp, imp]) el("path", { d: pathOf(vals, x, my), class: "limit" }, svg);
    }
    P.line(svg, link, pathOf(d.flow, x, my), { ground: BAND, class: "flow" });
    // A live day whose figures began after midnight says so in the empty part of the chart.
    const first = d.live ? firstKnown(d.flow) : 0;
    if (first >= 12) {
      el("text", { x: ((L + x(first)) / 2).toFixed(1), y: ((M0 + M1) / 2).toFixed(1), class: "notyet-label", "text-anchor": "middle" }, svg)
        .textContent = `No figures before ${clock(first - 1)}`;
    }
    for (const h of small ? [6, 12, 18] : [3, 6, 9, 12, 15, 18, 21]) {
      const i = h * 12 - 1;
      el("line", { x1: x(i), x2: x(i), y1: M1, y2: M1 + 6, class: "grid" }, svg);
      el("text", { x: x(i), y: M1 + 22, class: "tick", "text-anchor": "middle" }, svg).textContent = `${String(h).padStart(2, "0")}:00`;
    }
    const pick = el("line", { x1: 0, x2: 0, y1: P0 - 6, y2: M1, class: "pickline" }, svg);
    moveLine = (i) => { pick.setAttribute("x1", x(i).toFixed(1)); pick.setAttribute("x2", x(i).toFixed(1)); };
    moveLine(sel);
  }

  // At one of its limits: the flow within 1 MW of a limit, or past it (as the MCP server counts it). "to" or "from":
  // flowing that way at the most allowed; "held-from" or "held-to": a limit on the far side of zero, so the link had
  // to carry power that way.
  const atLimit = (d, i) => {
    if (!d.export_limit) return null;
    const v = d.flow[i], e = d.export_limit[i], m = d.import_limit[i];
    if (v == null || v === 0) return "";  // no flow at all: counted once, as no flow
    if (e != null && v >= e - 1) return e >= 0 ? "to" : "held-from";
    if (m != null && v <= m + 1) return m <= 0 ? "from" : "held-to";
    return "";
  };

  // The chosen interval's figures.
  function table() {
    const d = data, i = sel, to = REGION[d.to] || d.to, from = REGION[d.from] || d.from, f = d.flow[i];
    $("link-time").textContent = clock(i);
    $("link-name").textContent = nameOf(link);
    const mw = (v) => (v == null ? "–" : `${num(v)} MW`);
    const lim = atLimit(d, i);
    const rows = [["Flow", f == null ? "No figure yet" : Math.abs(f) < 0.5 ? "No flow" : `${num(Math.abs(f))} MW towards ${f > 0 ? to : from}`]];
    if (d.export_limit) {
      // A limit below zero means the link had to carry power the other way: say so in words.
      const most = (v, other) => (v == null ? "–" : odd(v) ? `AEMO's records say ${num(Math.abs(v))} MW, which isn't believable` : v < -0.5 ? `None; at least ${num(-v)} MW had to flow towards ${other}` : mw(Math.max(0, v)));
      rows.push([`Most it could carry towards ${to}`, most(d.export_limit[i], from)], [`Most it could carry towards ${from}`, most(d.import_limit[i] == null ? null : -d.import_limit[i], to)],
        ["At one of its limits", odd(d.export_limit[i]) || odd(d.import_limit[i]) ? "Not clear: a limit isn't believable" : !lim ? "No" : lim.startsWith("held") ? `Yes: it had to carry power towards ${lim === "held-to" ? to : from}` : `Yes, towards ${lim === "to" ? to : from}`]);
    }
    rows.push([`Price in ${from}`, `${money(d.price_from[i])}/MWh`], [`Price in ${to}`, `${money(d.price_to[i])}/MWh`]);
    const body = $("link-rows");
    body.textContent = "";
    for (const [label, value] of rows) {
      const tr = document.createElement("tr"), th = document.createElement("th"), td = document.createElement("td");
      th.scope = "row"; th.textContent = label;
      td.className = "num mw"; td.textContent = value;
      tr.append(th, td);
      body.appendChild(tr);
    }
    // "How to read this chart", its last step: the chosen interval in words.
    if (window.howto) {
      const where = f == null ? `the flow line has no point yet` : Math.abs(f) < 0.5 ? "the flow line is at zero: no flow"
        : `the flow line is ${f > 0 ? "above" : "below"} zero, at ${num(Math.abs(f))} MW towards ${f > 0 ? to : from}`;
      const known = d.export_limit && (d.export_limit[i] != null || d.import_limit[i] != null);
      const edge = !known ? "" : odd(d.export_limit[i]) || odd(d.import_limit[i]) ? "; AEMO's records give a limit here that isn't believable, so the chart leaves it out" : lim ? `; it touches the band's edge, so the link was carrying all it could towards ${lim === "to" ? to : from}`
        : "; it's inside the band, so the link could have carried more";
      window.howto("link-howto-now", `At ${clock(i)}, ${where}${f == null ? "" : edge}. The price was ${money(d.price_from[i])}/MWh in ${from} `
        + `and ${money(d.price_to[i])}/MWh in ${to}.`);
    }
  }

  function select(i) {
    sel = Math.max(0, Math.min(data.flow.length - 1, Math.round(i)));
    $("link-t").value = String(sel);
    $("link-t").setAttribute("aria-valuetext", clock(sel));
    moveLine(sel);
    table();
  }
  // The interval with the largest flow either way.
  const largest = () => data.flow.reduce((b, v, i) => (v != null && (data.flow[b] == null || Math.abs(v) > Math.abs(data.flow[b])) ? i : b), 0);

  function describe() {
    const d = data, to = REGION[d.to] || d.to, from = REGION[d.from] || d.from, flows = known(d.flow), n = flows.length;
    const fwd = flows.filter((v) => v > 0).length, back = flows.filter((v) => v < 0).length, still = flows.filter((v) => v === 0).length;
    const at = d.export_limit ? d.flow.filter((v, i) => atLimit(d, i)).length : null;
    const mean = flows.reduce((a, v) => a + v, 0) / (n || 1);
    const avg = (a) => { const k = known(a); return k.length ? k.reduce((s, v) => s + v, 0) / k.length : null; };
    const upto = lastKnown(d.flow);
    const began = d.live ? since(d) : "";
    const when = !d.live ? `On ${fmtDate(d.date)}`
      : d.date === marketToday() ? (began ? `Today ${began} (to ${clock(upto)})` : `Today so far (to ${clock(upto)})`)
        : `On ${fmtDate(d.date)} (${began ? `${began} ` : ""}to ${clock(upto)})`;
    $("livenote").hidden = !d.live;
    $("livenote").textContent = d.live ? `${d.date === marketToday() ? "Today so far" : fmtDate(d.date)}: AEMO's 5-minute dispatch figures as first `
      + "published, kept as they arrive (empty where none arrived). They are replaced by AEMO's final figures once the daily update brings the day in, "
      + `usually two days later.${began ? ` None are on hand from before ${began.replace("since ", "")}.` : ""}` : "";
    if (!n) {
      $("headline").textContent = `No figures for ${fmtDate(d.date)} are on hand yet.`;
      $("chart-summary").textContent = "";
    } else {
      $("headline").textContent = `${when}, power flowed from ${from} to ${to} for ${hours(fwd)} and the other way for `
        + `${hours(back)}${still ? `, with no flow for ${hours(still)}` : ""}.` + (at != null ? ` The link was at one of its limits for ${hours(at)}.` : "");
      $("chart-summary").textContent = `${nameOf(link)} (AEMO's name ${d.link}), ${fmtDate(d.date)}${d.live ? ", AEMO's first figures" : ""}. The flow averaged `
        + `${num(Math.abs(mean))} MW towards ${mean >= 0 ? to : from}, from ${num(Math.abs(Math.min(...flows)))} MW towards ${Math.min(...flows) < 0 ? from : to} `
        + `to ${num(Math.abs(Math.max(...flows)))} MW towards ${Math.max(...flows) < 0 ? from : to}. Average price ${money(avg(d.price_from))}/MWh `
        + `in ${from} and ${money(avg(d.price_to))}/MWh in ${to}.`;
    }
    // Limits no link could carry: said under the chart, with where AEMO's figure is kept.
    const strange = d.export_limit ? d.export_limit.map((v, i) => (odd(v) || odd(d.import_limit[i]) ? i : -1)).filter((i) => i >= 0) : [];
    const worst = strange.reduce((m, i) => Math.max(m, ...[d.export_limit[i], d.import_limit[i]].filter(odd).map(Math.abs)), 0);
    $("oddnote").hidden = !strange.length;
    $("oddnote").textContent = !strange.length ? "" : `AEMO's records give a limit of ${strange.length > 1 ? "up to " : ""}${num(worst)} MW `
      + `${strange.length > 1 ? `in ${strange.length} of this day's 5-minute intervals` : `for the 5 minutes to ${clock(strange[0])}`}. ${link === "nsw1-sa1" ? "This link is built to carry" : "This link has never carried more than"} about `
      + `${num(MOST[link])} MW, so the chart leaves ${strange.length > 1 ? "those limits" : "that limit"} out. The files keep AEMO's figure${strange.length > 1 ? "s" : ""}.`;
    $("download").href = d.live ? `/data/live/link/${link}/${d.date}.json` : `/data/link/${link}/${d.date}.json`;
    const next = addDays(d.date, 1), endOf = (i) => {
      const m = (i + 1) * 5;
      return m >= 1440 ? `${next} 00:00` : `${d.date} ${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
    };
    offerCsv("link-csv", `nem-flow-${link}-${d.date}.csv`,
      ["interval end (NEM time)", `flow MW (above zero: towards ${to})`, ...(d.export_limit ? [`most it could carry towards ${to} MW`, `most it could carry towards ${from} MW`] : []),
        `price in ${from} $/MWh`, `price in ${to} $/MWh`],
      d.flow.map((f, i) => [endOf(i), f, ...(d.export_limit ? [d.export_limit[i], d.import_limit[i] == null ? null : -d.import_limit[i]] : []), d.price_from[i], d.price_to[i]]));
    $("day").textContent = fmtDay(d.date);
    $("pick").value = d.date;
    $("prev").disabled = !stepDay(link, d.date, -1);
    $("next").disabled = !stepDay(link, d.date, 1);
    P.paint($("legend-flow"), link, BAND);
    $("legend-from").textContent = `Price in ${from}`;
    $("legend-to").textContent = `Price in ${to}`;
  }

  // The day to show for a date asked for (in the address, the date picker or a tab): that date when
  // it's on hand, otherwise the nearest day that is, with a note saying why.
  function choose(k, asked) {
    const s = span(k), d = asDay(asked), today = marketToday();
    if (!s.first) return [null, ""];
    if (!d || d > today) return [today, ""];
    if (isLive(k, d)) return [d, ""];
    if (d > s.last) return [s.last, `The daily files reach ${fmtDate(s.last)}; ${fmtDate(d)} comes with the next daily update.`];
    if (d < s.first) return [s.first, `Figures for the ${nameOf(k)} interconnector begin on ${fmtDate(s.first)}.`];
    if (has(k, d)) return [d, ""];
    const back = stepDay(k, d, -1), fwd = stepDay(k, d, 1);
    const near = back && (!fwd || daysBetween(back, d) <= daysBetween(d, fwd)) ? back : fwd;
    return [near, `The figures for the ${nameOf(k)} interconnector on ${fmtDate(d)} are incomplete, so that day isn't shown. This is the nearest complete day.`];
  }

  async function show(k, dayIso) {
    link = k;
    for (const b of $("links").children) b.setAttribute("aria-selected", String(b.dataset.link === link));
    const s = span(link);
    const [d, note] = choose(link, dayIso);
    day = d;
    $("datenote").textContent = note;
    $("datenote").hidden = !note;
    if (!day) { $("headline").textContent = `No days for ${nameOf(link)} yet.`; return; }
    $("pick").min = s.first; $("pick").max = marketToday();
    clearTimeout(timer);
    if (isLive(link, day)) {
      const got = await live(link, day);
      if (!got) {
        // Nothing in the live store for that day (it keeps 31 days, and began on 19 December 2026).
        const missing = day;
        $("livenote").hidden = true;
        await show(link, s.last);
        $("datenote").textContent = `AEMO's 5-minute figures for ${fmtDate(missing)} aren't on hand yet; this is the newest day in the daily files.`;
        $("datenote").hidden = false;
        return;
      }
      data = got;
    } else {
      data = await getJSON(`/data/link/${link}/${day}.json`);
    }
    history.replaceState(null, "", `#${link}/${day}`);
    $("link-t").max = String(data.flow.length - 1);
    describe();
    if (data.live) sel = Math.max(0, lastKnown(data.flow));  // a live day opens at its newest interval
    else sel = largest();
    draw();
    select(sel);
    // Today's figures arrive every 5 minutes: fetch them again while today is open.
    if (data.live && day === marketToday()) timer = setTimeout(() => refresh(link, day), 5 * 60000);
  }

  // A day from the live store, or null if it has none.
  async function live(k, d) {
    try {
      const r = await fetch(`/data/live/link/${k}/${d}.json`, { cache: "no-store" });
      if (!r.ok) return null;
      const j = await r.json();
      return { ...j, live: true };
    } catch (e) { return null; }
  }
  async function refresh(k, d) {
    if (k !== link || d !== day) return;
    const got = await live(k, d), atEnd = sel >= lastKnown(data.flow);
    if (got && k === link && d === day) {
      data = got;
      describe();
      if (atEnd) sel = Math.max(0, lastKnown(data.flow));
      draw();
      select(sel);
    }
    if (k === link && d === day) timer = setTimeout(() => refresh(k, d), 5 * 60000);
  }

  async function start() {
    const [status, idx] = await Promise.all([getJSON("/data/status.json"), getJSON("/data/index.json")]);
    index = idx;
    if (!index.links) throw new Error("no interconnectors in the index yet");
    const keys = [...ORDER.filter((k) => index.links[k]), ...Object.keys(index.links).filter((k) => !ORDER.includes(k)).sort()];
    for (const k of keys) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab"); b.dataset.link = k; b.textContent = SHORT[k] || nameOf(k); b.title = nameOf(k);
      b.onclick = () => show(k, day);
      $("links").appendChild(b);
    }
    const newest = status.newest_day || status.latest_day;
    const age = newest ? daysBetween(newest, marketToday()) : null;
    if (age === null || age > 3) {
      const b = $("stale");
      b.hidden = false;
      b.textContent = newest
        ? `The newest day here is ${fmtDate(newest)}, ${age} days ago. The daily update may have stopped, so these figures are not current.`
        : "No complete day is available yet.";
    }
    $("link-t").addEventListener("input", () => select(Number($("link-t").value)));
    $("link-largest").addEventListener("click", () => { if (data) select(largest()); });
    $("link-latest").addEventListener("click", () => { if (data) select(Math.max(0, lastKnown(data.flow))); });
    $("prev").onclick = () => { const d = stepDay(link, day, -1); if (d) show(link, d); };
    $("next").onclick = () => { const d = stepDay(link, day, 1); if (d) show(link, d); };
    $("pick").onchange = () => { const v = $("pick").value; if (v) show(link, v); };
    const [k, dd] = (location.hash.slice(1) || "").split("/");
    await show(index.links[k] ? k : keys.includes("vic1-nsw1") ? "vic1-nsw1" : keys[0], dd);
    let t = 0;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => data && draw(), 150); });
  }

  start().catch((e) => { $("headline").textContent = "The data couldn't be loaded. Please try again later."; console.error(e); });
})();
