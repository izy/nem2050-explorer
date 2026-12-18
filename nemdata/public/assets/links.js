// "Interconnectors": reads the build's status, index and interconnector-day files from /data/ and draws
// one interconnector's day: the price at each end on top, and below it the flow, with the band between
// its import and export limits. Positive flow runs from the first region named to the second. Tap or
// point for one interval's figures. A banner shows when the newest day is more than 3 days old.
// No other site is contacted.
(() => {
  const REGION = { NSW1: "New South Wales", QLD1: "Queensland", SA1: "South Australia", TAS1: "Tasmania", VIC1: "Victoria" };
  // Common names; AEMO's own name for each is shown beside it.
  const NAMES = {
    "nsw1-qld1": "Queensland–New South Wales (QNI)", "n-q-mnsp1": "Terranora (Directlink)", "vic1-nsw1": "Victoria–New South Wales",
    "v-sa": "Heywood (Victoria–South Australia)", "v-s-mnsp1": "Murraylink (Victoria–South Australia)",
    "nsw1-sa1": "EnergyConnect (New South Wales–South Australia)", "t-v-mnsp1": "Basslink (Tasmania–Victoria)",
  };
  const SHORT = { "nsw1-qld1": "Qld–NSW", "n-q-mnsp1": "Terranora", "vic1-nsw1": "Vic–NSW", "v-sa": "Heywood", "v-s-mnsp1": "Murraylink",
    "nsw1-sa1": "EnergyConnect", "t-v-mnsp1": "Basslink" };
  const ORDER = ["nsw1-qld1", "n-q-mnsp1", "vic1-nsw1", "v-sa", "v-s-mnsp1", "nsw1-sa1", "t-v-mnsp1"];
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  let index = null, link = null, day = null, data = null;

  const fmtDate = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const fmtDay = (iso) => new Intl.DateTimeFormat("en-AU", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    .format(new Date(iso + "T00:00:00Z"));
  const hhmm = (i) => { const m = (i + 1) * 5; return `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };
  const num = (v, dp = 0) => (v == null ? "–" : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  const addDays = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  // A date typed into the address: kept only if it reads as one, and then written the usual way.
  const asDay = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(Date.parse(s + "T00:00:00Z")) ? addDays(s, 0) : null);
  const marketToday = () => new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
  const daysBetween = (a, b) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 864e5);
  const hours = (n) => { const h = (n * 5) / 60; return `${num(h, h % 1 ? 1 : 0)} hour${h === 1 ? "" : "s"}`; };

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

  function nice(max) {
    const p = Math.pow(10, Math.floor(Math.log10(Math.max(max, 1))));
    for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= max) return m * p;
    return 10 * p;
  }

  // The days on hand for an interconnector: first, last and the missing ones.
  const span = (k) => index.links[k] || {};
  function has(k, d) {
    const s = span(k);
    return !!(d && s.first && d >= s.first && d <= s.last && !(s.missing || []).includes(d));
  }
  function stepDay(k, d, n) {
    const s = span(k);
    for (let x = addDays(d, n), i = 0; i < 400; x = addDays(x, n), i += 1) {
      if (x < s.first || x > s.last) return null;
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
    const ps = [...d.price_from, ...d.price_to];
    const pmin = Math.min(0, ...ps), pmax = Math.max(...ps, 1);
    const py = (v) => P1 - ((v - pmin) * (P1 - P0)) / (pmax - pmin || 1);
    el("text", { x: 0, y: P0 - 14, class: "axis" }, svg).textContent = "Price at each end, $/MWh";
    for (const v of [pmin, pmax]) {
      el("line", { x1: L, x2: W - R, y1: py(v), y2: py(v), class: "grid" }, svg);
      el("text", { x: L - 6, y: py(v) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(v);
    }
    if (pmin < 0) el("line", { x1: L, x2: W - R, y1: py(0), y2: py(0), class: "zero" }, svg);
    for (const [vals, cls] of [[d.price_from, "pfrom"], [d.price_to, "pto"]]) {
      el("path", { d: vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${py(v).toFixed(1)}`).join(""), class: cls }, svg);
    }
    // Flow and limits
    const lims = d.export_limit ? [...d.export_limit, ...d.import_limit] : [];
    const top = Math.max(...d.flow, ...lims, 1), bottom = Math.min(...d.flow, ...lims, -1);
    const step = nice((top - bottom) / 5);
    const hi = Math.ceil(top / step) * step, lo = Math.floor(bottom / step) * step;
    const my = (v) => M1 - ((v - lo) * (M1 - M0)) / (hi - lo || 1);
    for (let t = lo; t <= hi + 1e-9; t += step) {
      el("line", { x1: L, x2: W - R, y1: my(t), y2: my(t), class: Math.abs(t) < 1e-9 ? "zero" : "grid" }, svg);
      el("text", { x: L - 6, y: my(t) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = num(t);
    }
    el("text", { x: 0, y: M0 - 16, class: "axis" }, svg).textContent = `Flow, MW (above zero: towards ${REGION[d.to] || d.to})`;
    if (d.export_limit) {
      const up = d.export_limit.map((v, i) => `${x(i).toFixed(1)},${my(v).toFixed(1)}`);
      const down = d.import_limit.map((v, i) => `${x(i).toFixed(1)},${my(v).toFixed(1)}`).reverse();
      el("path", { d: `M${up.join("L")}L${down.join("L")}Z`, class: "band" }, svg);
      for (const vals of [d.export_limit, d.import_limit]) {
        el("path", { d: vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${my(v).toFixed(1)}`).join(""), class: "limit" }, svg);
      }
    }
    el("path", { d: d.flow.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${my(v).toFixed(1)}`).join(""), class: "flow" }, svg);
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
      const f = d.flow[i], to = REGION[d.to] || d.to, from = REGION[d.from] || d.from;
      const dir = Math.abs(f) < 0.5 ? "no flow" : `${num(Math.abs(f))} MW towards ${f > 0 ? to : from}`;
      const lim = d.export_limit ? ` Limits: ${num(d.export_limit[i])} MW towards ${to}, ${num(-d.import_limit[i])} MW towards ${from}.` : "";
      $("readout").textContent = `${hhmm(i)}: ${dir}.${lim} Price ${money(d.price_from[i])}/MWh in ${from}, ${money(d.price_to[i])}/MWh in ${to}.`;
    };
    svg.onpointermove = pick;
    svg.onclick = pick;
  }

  function describe() {
    const d = data, to = REGION[d.to] || d.to, from = REGION[d.from] || d.from, n = d.flow.length;
    const fwd = d.flow.filter((v) => v > 0.5).length, back = d.flow.filter((v) => v < -0.5).length;
    const at = d.export_limit ? d.flow.filter((v, i) => v >= d.export_limit[i] - 1 || v <= d.import_limit[i] + 1).length : null;
    const mean = d.flow.reduce((a, v) => a + v, 0) / n;
    $("headline").textContent = `On ${fmtDate(d.date)}, the ${nameOf(link)} interconnector carried power from ${from} to ${to} `
      + `for ${hours(fwd)} and the other way for ${hours(back)}.` + (at != null ? ` It was at one of its limits for ${hours(at)}.` : "");
    $("chart-summary").textContent = `${nameOf(link)} (AEMO's name ${d.link}), ${fmtDate(d.date)}. The flow averaged `
      + `${num(Math.abs(mean))} MW towards ${mean >= 0 ? to : from}, from ${num(Math.abs(Math.min(...d.flow)))} MW towards ${Math.min(...d.flow) < 0 ? from : to} `
      + `to ${num(Math.abs(Math.max(...d.flow)))} MW towards ${Math.max(...d.flow) < 0 ? from : to}. Average price ${money(d.price_from.reduce((a, v) => a + v, 0) / n)}/MWh `
      + `in ${from} and ${money(d.price_to.reduce((a, v) => a + v, 0) / n)}/MWh in ${to}.`;
    $("download").href = `/data/link/${link}/${d.date}.json`;
    $("day").textContent = fmtDay(d.date);
    $("pick").value = d.date;
    $("prev").disabled = !stepDay(link, d.date, -1);
    $("next").disabled = !stepDay(link, d.date, 1);
    $("legend-from").textContent = `Price in ${from}`;
    $("legend-to").textContent = `Price in ${to}`;
    $("readout").textContent = "Tap or point at the chart to see the figures for a 5-minute interval.";
  }

  // The day to show for a date asked for (in the address, the date picker or a tab): that date when
  // it's on hand, otherwise the nearest day that is, with a note saying why.
  function choose(k, asked) {
    const s = span(k), d = asDay(asked);
    if (!s.first) return [null, ""];
    if (!d || d > s.last) return [s.last, ""];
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
    $("pick").min = s.first; $("pick").max = s.last;
    history.replaceState(null, "", `#${link}/${day}`);
    data = await getJSON(`/data/link/${link}/${day}.json`);
    describe();
    draw();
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
    const age = status.latest_day ? daysBetween(status.latest_day, marketToday()) : null;
    if (age === null || age > 3) {
      const b = $("stale");
      b.hidden = false;
      b.textContent = status.latest_day
        ? `The newest day here is ${fmtDate(status.latest_day)}, ${age} days ago. The daily update may have stopped, so these figures are not current.`
        : "No complete day is available yet.";
    }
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
