// Figures worked out from every 5-minute interval of a period: averages, totals, highs, lows, counts and shares, for any
// hours, days or conditions, grouped as asked. One tool of the MCP server (see index.js). The sums are done here, exactly, so
// an AI needn't page through rows and add them up. From the yearly files of scripts/display/more/fives.py; the days those
// don't have yet come from the day files and the live figures.
const PER = 288, FIRST = "2010-11-01", ROOFTOP_FROM = "2016-08-05";
const FIVE_MINUTE_SETTLEMENT = "2021-10-01";
export const MOST_FILES = 110, MOST_ROWS = 200, MOST_LISTED = 25;
const FUEL = ["coal", "gas", "hydro", "wind", "solar", "battery", "other", "rooftop"];
const STORED = ["price", "demand", "net_imports", "charging", ...FUEL, "generation", "emissions", "sent_out", "wind_curtailed", "solar_curtailed"];
const FROM_DAYS = new Set(["price", "demand", "net_imports", "charging", ...FUEL, "generation"]);
// What each measure adds up, from what's stored.
const SUMS = {
  residual_demand: [["demand", 1], ["wind", -1], ["solar", -1]], underlying_demand: [["demand", 1], ["rooftop", 1]],
  renewables: [["hydro", 1], ["wind", 1], ["solar", 1], ["rooftop", 1]], wind_and_solar: [["wind", 1], ["solar", 1]],
  wind_solar_and_rooftop: [["wind", 1], ["solar", 1], ["rooftop", 1]], all_solar: [["solar", 1], ["rooftop", 1]], coal_and_gas: [["coal", 1], ["gas", 1]],
  charging: [["charging", -1]],   // stored below zero
};
const FLEET = { wind_capacity: "wind", solar_capacity: "solar" };
const HALF_HOURLY = new Set(["rooftop", "operational_demand"]);   // a figure for each half hour
const OTHER = ["operational_demand", "wind_capacity", "solar_capacity", "emissions_intensity", "price_gap", "price_gap_either_way", "price_above_300", "flow", "at_limit", "output", "sold", "charged"];
export const MEASURES = [...STORED.filter((m) => !["emissions", "sent_out"].includes(m)), ...Object.keys(SUMS).filter((m) => m !== "charging"), ...OTHER];
const ALIASES = { "spot price": "price", "wholesale price": "price", rrp: "price", prices: "price", "operational demand": "operational_demand", "op demand": "operational_demand", "scheduled demand": "demand", "residual demand": "residual_demand",
  "underlying demand": "underlying_demand", "rooftop solar": "rooftop", "rooftop pv": "rooftop", "solar farms": "solar", "utility solar": "solar", "wind farms": "wind", batteries: "battery",
  "all generation": "generation", "total generation": "generation", renewable: "renewables", "net imports": "net_imports", imports: "net_imports", "wind and solar": "wind_and_solar",
  "wind solar and rooftop": "wind_solar_and_rooftop", "all solar": "all_solar", "coal and gas": "coal_and_gas", "battery charging": "charging", "emissions intensity": "emissions_intensity",
  "price gap": "price_gap", "price gap either way": "price_gap_either_way", "at limit": "at_limit", "wind curtailed": "wind_curtailed", "solar curtailed": "solar_curtailed", "wind capacity": "wind_capacity", "solar capacity": "solar_capacity" };
const NAMES = [...MEASURES, ...Object.keys(ALIASES)].sort((a, b) => b.length - a.length);
const LINKS = { qni: ["nsw1-qld1", "nsw", "qld"], terranora: ["n-q-mnsp1", "nsw", "qld"], directlink: ["n-q-mnsp1", "nsw", "qld"], basslink: ["t-v-mnsp1", "tas", "vic"], heywood: ["v-sa", "vic", "sa"],
  murraylink: ["v-s-mnsp1", "vic", "sa"], vni: ["vic1-nsw1", "vic", "nsw"], energyconnect: ["nsw1-sa1", "nsw", "sa"] };
for (const v of Object.values(LINKS)) LINKS[v[0]] = v;
const LINK_SAID = { "nsw1-qld1": "QNI", "n-q-mnsp1": "Terranora", "t-v-mnsp1": "Basslink", "v-sa": "Heywood", "v-s-mnsp1": "Murraylink", "vic1-nsw1": "VNI", "nsw1-sa1": "EnergyConnect" };
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const GROUPS = ["none", "year", "financial_year", "quarter", "season", "month", "day", "each_hour", "hour", "day_of_week", "weekday_or_weekend"];
const WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function add(kit) {
  const { tool, inside, CHECK, AskError, read, REGIONS, SITE_URL, regionList, r1, r2, r3, addDays, daysBetween, isDay, isMonth, lastOfMonth, nemToday, unitsFor } = kit;
  const clockNow = (now) => ({ date: nemToday(now) });
  const wrong = (m) => { throw new AskError(m); };
  const said = (r) => (r === "nem" ? "the NEM" : REGIONS[r]);
  const place = (w) => { const x = String(w || "").trim().toLowerCase(); if (["nem", "the nem", "national", "whole nem"].includes(x)) return "nem"; try { return regionList(x).length === 1 ? regionList(x)[0] : null; } catch { return null; } };

  // ---- the question's words ----
  const minutes = (s) => {
    const m = /^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/i.exec(String(s).trim());
    if (!m) return null;
    let h = Number(m[1]);
    if (m[3]) h = (h % 12) + (/pm/i.test(m[3]) ? 12 : 0);
    const t = h * 60 + Number(m[2] || 0);
    return t <= 1440 && t % 5 === 0 ? t : null;
  };
  const SPAN = /(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s*(?:-|to)\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)/i;
  const clockOf = (t) => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
  function hoursOf(text) {
    const m = SPAN.exec(text), a = m && minutes(m[1]), b = m && minutes(m[2]);
    if (!m || a == null || b == null || a === b || m[0].length !== String(text).trim().length) wrong(`hours are spans such as 16:00-19:00 (NEM time), on the 5 minutes, several separated by commas: not "${text}".`);
    const [from, to] = [a / 5, (b || 1440) / 5];
    return { said: `${clockOf(a)}-${clockOf(b || 1440)}`, inside: from < to ? (i) => i >= from && i < to : (i) => i >= from || i < to };
  }
  // "coal share nem", "flow qni towards qld", "output bayswater", "price sa": a measure and where.
  function term(text, given = {}) {
    let w = String(text).trim().toLowerCase().replace(/\s+/g, " ");
    const t = { ...given };
    let m = /\b(?:as a )?(share)(?: of (demand|generation|underlying demand|supply))?\b|\bshare_of_(demand|generation|supply)\b/.exec(w.replace(/_share\b/, " share"));
    if (m) { t.of = (m[2] || m[3] || "generation").replace(" ", "_"); w = w.replace(/_share\b/, " share").replace(m[0], " ").replace(/\s+/g, " ").trim(); }
    m = /\btowards? ([a-z ]+)$/.exec(w);
    if (m) { t.towards = place(m[1]) || wrong(`"${m[1]}" isn't one of the states.`); w = w.slice(0, m.index).trim(); }
    let name = NAMES.find((n) => w === n || w.startsWith(`${n} `)) || NAMES.find((n) => w.endsWith(` ${n}`));
    if (!name) { const k = Object.keys(LINKS).find((x) => w === x); if (k) { name = "flow"; w = `flow ${k}`; } }
    if (!name) wrong(`"${text}" doesn't start with a measure. The measures: ${MEASURES.join(", ")}.`);
    const rest = (w.startsWith(name) ? w.slice(name.length) : w.slice(0, -name.length)).trim().replace(/^(in|of|for|at|on|to)\s+/, "");
    t.measure = ALIASES[name] || name;
    if (["flow", "at_limit"].includes(t.measure)) { if (rest) t.link = rest; if (!t.link) wrong("Say which interconnector: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect."); }
    else if (["output", "sold", "charged"].includes(t.measure)) { if (rest) t.unit = rest; if (!t.unit) wrong(`${t.measure} is for a power station or unit: name it in unit.`); }
    else if (t.measure.startsWith("price_gap")) {
      const two = rest ? rest.split(/\s*(?:,|less|minus|and|-|to|vs|\s)\s*/).map(place).filter(Boolean) : [];
      if (two.length === 2) [t.region, t.other] = two; else if (rest) wrong("price_gap takes two states, such as price_gap sa vic: the first's price less the second's.");
      if (!t.other || t.other === "nem") wrong("price_gap needs a second state, in other_region.");
    } else if (rest) t.region = place(rest) || wrong(`"${rest}" isn't a state or the NEM.`);
    if (t.measure === "net_imports" && t.region === "nem") wrong("net_imports is for one state.");
    if (t.of && !["demand", "net_imports", ...FUEL, ...Object.keys(SUMS)].includes(t.measure)) wrong(`${t.measure} has no share.`);
    return t;
  }
  const OPS = { "<": (a, b) => a < b, ">": (a, b) => a > b, "<=": (a, b) => a <= b, ">=": (a, b) => a >= b, "=": (a, b) => a === b };
  const WORDS = [[/\bis\b/g, " "], [/\b(?:no less than|at least)\b/g, ">="], [/\b(?:no more than|at most)\b/g, "<="], [/\b(?:below|under|less than)\b/g, "<"], [/\b(?:above|over|more than|greater than|beats?)\b/g, ">"]];
  function condition(text, given) {
    let w = String(text).toLowerCase().trim();
    for (const [re, x] of WORDS) w = w.replace(re, x);
    const m = /^(.*?)\s*(<=|>=|<|>|=)\s*(.*)$/.exec(w);
    if (!m) { const t = term(w, given); return t.measure === "at_limit" ? { left: t, op: "=", value: 1, said: text } : wrong(`"${text}" needs a comparison, such as price sa < 0 or rooftop > coal.`); }
    const n = /^\$?\s*(-?)\s*\$?(\d[\d,]*(?:\.\d+)?)\s*(gw|mw|%|\/mwh)?$/.exec(m[3].trim());
    const left = term(m[1], given);
    const by = /^(\d+(?:\.\d+)?)\s*(%\s*of|\*|x|times)\s+(.+)$/.exec(m[3].trim());
    if (by) return { left, op: m[2], right: term(by[3], given), times: Number(by[1]) / (by[2][0] === "%" ? 100 : 1), said: text };
    return n ? { left, op: m[2], value: Number(n[2].replace(/,/g, "")) * (n[1] ? -1 : 1) * (n[3] === "gw" ? 1000 : 1), said: text } : { left, op: m[2], right: term(m[3], given), said: text };
  }
  const split = (s) => String(s || "").split(/\s+and\s+(?!solar|gas|rooftop)|\s*;\s*/i).map((x) => x.trim()).filter(Boolean);
  const NAMED = WEEK.map((d) => `${d.toLowerCase()}s`);
  const DAYSTAT = /^(highest|lowest|average|spread|total)\s+/;
  function dayCondition(text, given) {
    let w = String(text).toLowerCase().trim(), stat = "average";
    const s = DAYSTAT.exec(w);
    if (s) { stat = s[1]; w = w.slice(s[0].length); }
    const h = SPAN.exec(w);
    let hours = null;
    if (h && minutes(h[1]) != null && minutes(h[2]) != null) { const span = h[0].trim(); hours = hoursOf(span); w = w.replace(new RegExp(`\\s*(?:between|from|at|,)?\\s*${span.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`), "").replace(/\s+/g, " "); }
    return { stat, hours, ...condition(w, given), said: text };
  }
  function times(a, now) {
    const T = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})$/, bad = () => wrong("from and to are years (YYYY), months (YYYY-MM), days (YYYY-MM-DD) or times (YYYY-MM-DD HH:MM), from no later than to.");
    const read1 = (v, end) => {
      const x = String(v).trim(), t = T.exec(x);
      if (t && isDay(t[1])) { const [hh, mm] = t[2].split(":").map(Number); if (hh < 24 ? mm < 60 : hh === 24 && !mm) return { day: t[1], at: Math.floor((hh * 60 + mm) / 5) }; }   // 07:43 is taken as 07:40
      const d = /^\d{4}$/.test(x) ? (end ? `${x}-12-31` : `${x}-01-01`) : isMonth(x) ? (end ? lastOfMonth(x) : `${x}-01`) : x;
      return isDay(d) ? { day: d, at: end ? PER : 0 } : bad();
    };
    const a0 = read1(a.from, false), b0 = a.to ? read1(a.to, true) : T.test(String(a.from).trim()) ? { day: now.date, at: PER } : read1(a.from, true);
    if (a0.day > b0.day) bad();
    if (a0.day < FIRST) { a0.day = FIRST; a0.at = 0; }
    if (b0.day > now.date) { b0.day = now.date; b0.at = PER; }
    if (a0.day > b0.day) wrong(`Figures run from 1 November 2010 to today, ${now.date}.`);
    return { first: a0.day, start: a0.at, last: b0.day, end: b0.at };
  }
  // A measure or a condition in full words, given back with the answer: a share of generation isn't a share of demand.
  const inFull = (t) => [t.measure.replace(/_/g, " "), t.of ? `as a percentage of ${t.of === "generation" ? "all generation, rooftop solar included" : t.of === "supply" ? "supply (all generation, plus what came in from other states)" : t.of.replace(/_/g, " ")}` : "", t.link && ["flow", "at_limit"].includes(t.measure) ? `on ${(LINK_SAID[(LINKS[t.link.toLowerCase()] || [])[0]] || t.link)}${t.towards ? ` towards ${said(t.towards)}` : ""}` : "", t.unit && ["output", "sold", "charged"].includes(t.measure) ? `of ${t.unit}` : "", t.region ? `in ${said(t.region)}` : "", t.other && t.measure === "price_gap" ? `less ${said(t.other)}'s (one way only: use price_gap_either_way for both)` : t.other && t.measure === "price_gap_either_way" ? `and ${said(t.other)}, whichever is dearer` : ""].filter(Boolean).join(" ");
  const OP = { "<": "below", ">": "above", "<=": "at or below", ">=": "at or above", "=": "equal to" };
  const fullCondition = (c) => (c.left.measure === "at_limit" && c.op === "=" && c.value === 1 ? `${LINK_SAID[(LINKS[c.left.link.toLowerCase()] || [])[0]] || c.left.link} at its limit${c.left.towards ? ` towards ${said(c.left.towards)}` : ", either way"}` : `${c.stat ? `the day's ${c.stat} ` : ""}${inFull(c.left)}${c.hours ? `, ${c.hours.said},` : ""} ${OP[c.op]} ${c.right ? `${c.times ? `${r2(c.times)} times ` : ""}${inFull(c.right)}` : c.value}`);
  const list = (s) => String(s || "").split(/\s*,\s*/).filter(Boolean);
  function asked(a, now) {
    const given = { ...(a.link ? { link: a.link } : {}), ...(a.towards ? { towards: place(a.towards) || wrong("towards is one of the states.") } : {}), ...(a.unit ? { unit: a.unit } : {}), ...(a.other_region ? { other: place(a.other_region) || wrong("other_region is one of the states.") } : {}) };
    const measures = list(a.measure).map((m) => term(m, given));
    if (!measures.length || measures.length > 8) wrong("Give one to eight measures, separated by commas.");
    const free = measures.some((m) => !m.region && !["flow", "at_limit", "output", "sold", "charged"].includes(m.measure));
    const priced = measures.some((m) => /^price/.test(m.measure) || m.measure === "net_imports");
    const regs = !a.region ? (free ? (priced ? ["nsw", "qld", "sa", "tas", "vic"] : ["nem"]) : [null])
      : [...new Set(list(a.region).flatMap((x) => (place(x) ? [place(x)] : regionList(x))))];
    if (regs.includes("nem") && measures.some((m) => !m.region && m.measure === "net_imports")) wrong("net_imports is for one state.");
    const top = a.top ? /^(\d{1,4})\s+(highest|lowest)\s+(.+)$/i.exec(`${String(a.top).trim()}${/^\d+$/.test(String(a.top).trim()) ? ` highest ${list(a.measure)[0]}` : ""}`) || /^(\d{1,4})\s+(highest|lowest)\s+(.+)$/i.exec(String(a.top).trim()) || wrong("top is such as: 20 highest price nsw, or 10 lowest wind nem.") : null;
    if (top && (Number(top[1]) < 1 || Number(top[1]) > 1000)) wrong("top takes 1 to 1,000.");
    const hours = list(a.hours).map(hoursOf);
    if (hours.length > 6) wrong("Give at most six spans of hours.");
    return { measures, regs, hours: hours.length ? hours : [null], when: split(a.only_when).map((c) => condition(c, given)), dayWhen: split(a.only_days_when).map((c) => dayCondition(c, given)),
      top: top ? { n: Number(top[1]), high: /highest/i.test(top[2]), t: term(top[3], given), said: a.top } : null, weight: a.weighted_by ? term(a.weighted_by, given) : null,
      match: a.compare_with ? term(a.compare_with, given) : null, change: a.change_over_minutes || 0, ...times(a, now) };
  }
  CHECK.interval_stats = (a) => {
    asked(a, clockNow(Date.now()));
    if (a.daily_hours != null && (a.daily_hours < 0 || a.daily_hours > 12)) wrong("daily_hours is 0 to 12.");
    if (/^\s*(operational |scheduled )?demand\b/i.test(a.weighted_by || "") && !a.hours && !a.only_when && !a.only_days_when && !a.top && (a.days || "all") === "all" && !/\d:\d/.test(`${a.from} ${a.to || ""}`)) wrong("For whole days, the prices tool has the price weighted by demand the way the AER and AEMO weight it: use that. weighted_by demand here is for some hours of the day, or a condition.");
    if (a.at_least_hours_a_day != null && !a.only_when) wrong("at_least_hours_a_day goes with only_when.");
    if (a.limit != null && a.limit < 1) wrong("limit starts at 1.");
    if (a.change_over_minutes != null && (a.change_over_minutes < 5 || a.change_over_minutes > 1440 || a.change_over_minutes % 5)) wrong("change_over_minutes is 5 to 1440, in fives.");
  };

  // ---- the figures, each an array with a value for every interval from the first day asked; NaN where there is none ----
  function store(env, seen, q, now) {
    const days = daysBetween(q.first, q.last) + 1, N = days * PER, kept = new Map(), files = { n: 0 };
    const years = []; for (let y = +q.first.slice(0, 4); y <= +q.last.slice(0, 4); y++) years.push(y);
    const months = [...new Set(Array.from({ length: days }, (_, d) => addDays(q.first, d).slice(0, 7)))];
    const once = (k, f) => { if (!kept.has(k)) kept.set(k, f()); return kept.get(k); };
    const file = (key) => { if (++files.n > MOST_FILES) wrong("That takes more figures than one answer can read: ask for fewer years, states or measures."); return read(env, key, seen); };
    const lay = (out, v, from, per) => { const s = PER / per; for (let i = 0; i < v.length; i++) { const x = v[i]; if (x === null || x === undefined) continue; for (let k = 0; k < s; k++) { const at = from + i * s + k; if (at >= 0 && at < N) out[at] = x; } } };
    const blank = () => new Float64Array(N).fill(NaN);
    // The newest days, not yet in the year's file: from the day files, or the figures collected through the day.
    const dayDoc = (r, d) => once(`day/${r}/${d}`, async () => (d < now.date ? await file(`day/${r}/${d}.json`) : null) || file(`live/day/${r}/${d}.json`));
    const nums = (v) => (Array.isArray(v) ? v : []);
    async function daySeries(r, d, s) {
      if (r !== "nem") {
        const doc = await dayDoc(r, d);
        if (!doc) return null;
        const roof = nums(doc.rooftop_solar && doc.rooftop_solar.mw), o = doc.output || {};
        if (s === "rooftop") return Array.from({ length: PER }, (_, i) => roof[Math.floor(i / 6)] ?? null);
        const filled = (v) => (nums(v).some((x) => x != null) ? v : Array.from({ length: PER }, (_, i) => (nums(doc.demand)[i] == null ? null : 0)));   // a fuel the state doesn't have
        if (s === "generation") { const f = FUEL.slice(0, 7).map((k) => filled(o[k])); return Array.from({ length: PER }, (_, i) => (roof[Math.floor(i / 6)] == null || f.some((v) => v[i] == null) ? null : f.reduce((a, v) => a + v[i], 0) + roof[Math.floor(i / 6)])); }
        return FUEL.includes(s) ? filled(o[s]) : s === "charging" ? filled(doc.charging) : nums(doc[s]);
      }
      const all = await Promise.all(["nsw", "qld", "sa", "tas", "vic"].map((x) => daySeries(x, d, s)));
      if (all.some((v) => !v)) return null;
      return Array.from({ length: PER }, (_, i) => (all.some((v) => v[i] == null) ? null : all.reduce((a, v) => a + v[i], 0) / (s === "price" ? all.length : 1)));
    }
    const stored = (r, s) => once(`${r}/${s}`, async () => {
      const out = blank();
      await Promise.all(years.map(async (y) => {
        const doc = await file(s === "operational_demand" ? `opdemand/${r}/${y}.json` : `fives/${r}/${s}/${y}.json`), base = daysBetween(q.first, `${y}-01-01`);
        const held = doc ? doc.days : 0;
        if (doc) lay(out, doc.values, base * PER, doc.a_day);
        if (!FROM_DAYS.has(s)) return;
        const late = [];
        for (let d = [q.first, addDays(`${y}-01-01`, held)].sort().pop(); d <= q.last && d.startsWith(String(y)) && d > addDays(now.date, -8); d = addDays(d, 1)) late.push(d);
        await Promise.all(late.map(async (d) => { const v = await daySeries(r, d, s); if (v) lay(out, v, daysBetween(q.first, d) * PER, PER); }));
      }));
      return out;
    });
    async function linkOf(name) {
      const k = LINKS[String(name).trim().toLowerCase().replace(/^project /, "").replace(/\s+interconnector$/, "")] || wrong(`"${name}" isn't an interconnector: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect.`);
      return once(`link/${k[0]}`, async () => {
        const flow = blank(), limit = blank();
        await Promise.all(years.map(async (y) => {
          const doc = await file(`fives/link/${k[0]}/${y}.json`), base = daysBetween(q.first, `${y}-01-01`);
          if (doc) { lay(flow, doc.flow, base * PER, PER); lay(limit, doc.at_limit, base * PER, PER); }
          const late = [];
          for (let d = [q.first, addDays(`${y}-01-01`, doc ? doc.days : 0)].sort().pop(); d <= q.last && d.startsWith(String(y)) && d > addDays(now.date, -8); d = addDays(d, 1)) late.push(d);
          await Promise.all(late.map(async (d) => {
            const x = (d < now.date ? await file(`link/${k[0]}/${d}.json`) : null) || await file(`live/link/${k[0]}/${d}.json`);
            if (!x) return;
            const at = daysBetween(q.first, d) * PER, e = nums(x.export_limit), m = nums(x.import_limit);
            lay(flow, nums(x.flow), at, PER);
            lay(limit, nums(x.flow).map((f, i) => (f == null ? null : f && e[i] != null && f >= e[i] - 1 ? (e[i] >= 0 ? 1 : -2) : f && m[i] != null && f <= m[i] + 1 ? (m[i] <= 0 ? -1 : 2) : 0)), at, PER);
          }));
        }));
        return { id: k[0], from: k[1], to: k[2], flow, limit };
      });
    }
    const unitOf = (name) => once(`unit/${String(name).toLowerCase()}`, async () => {
      let found;
      try { found = await unitsFor(env, { unit: name }, seen); } catch {
        try { found = await unitsFor(env, { station: name }, seen); } catch (e) {
          // "Eraring" is the power station, though a battery on the site has the name as well.
          const u = await read(env, "bids/units.json", seen), w = String(name).trim().toLowerCase(), hits = Object.entries((u && u.units) || {}).filter(([, x]) => String(x.station || "").toLowerCase().startsWith(w) && !/battery|bess|storage|load|pump/i.test(`${x.station} ${x.fuel} ${x.type}`)).map(([slug, x]) => ({ slug, ...x }));
          if (!hits.length || new Set(hits.map((x) => x.station)).size !== 1) throw e;
          found = hits;
        }
      }
      if (found.length > 14) wrong(`"${name}" has ${found.length} units: name one, or a station.`);
      const out = blank(), held = new Set();
      let any = false;
      await Promise.all(found.flatMap((u) => months.map(async (m) => {
        const doc = await file(`fives/unit/${u.slug}/${m}.json`);
        if (!doc) return;
        any = true;
        const at = daysBetween(q.first, doc.first_day) * PER;
        const sign = doc.kind === "load" ? -1 : 1;   // what a load reads is what it used
        doc.values.forEach((x, i) => { const k = at + i; if (x != null && k >= 0 && k < N) out[k] = (Number.isNaN(out[k]) ? 0 : out[k]) + sign * x; });
        for (let d = 0; d < doc.days; d++) if (doc.values.slice(d * PER, (d + 1) * PER).some((x) => x != null)) held.add(`${u.slug}/${addDays(doc.first_day, d)}`);
      })));
      // The days those files don't have yet: from the day's file, or the readings collected through the day.
      await Promise.all(found.flatMap((u) => Array.from({ length: Math.min(9, days) }, (_, i) => addDays(q.last, -i)).filter((d) => d >= q.first && d > addDays(now.date, -9) && !held.has(`${u.slug}/${d}`)).map(async (d) => {
        const r = String(u.region).slice(0, -1).toLowerCase(), doc = await once(`units/${r}/${d}`, async () => (d < now.date ? await file(`units/output/${r}/${d}.json`) : null) || file(`live/units/${r}/${d}.json`)), v = doc && doc.units && doc.units[u.duid];
        if (!v) return;
        any = true;
        const at = daysBetween(q.first, d) * PER, sign = doc.about && doc.about[u.duid] && doc.about[u.duid].kind === "load" ? -1 : 1;
        nums(v).slice(0, PER).forEach((x, i) => { if (x != null && at + i < N) out[at + i] = (Number.isNaN(out[at + i]) ? 0 : out[at + i]) + sign * x; });
      })));
      if (!any) wrong(`No 5-minute output on hand for ${name} in that time.`);
      return { out, station: found[0].station, units: found.map((u) => u.duid), region: Object.keys(REGIONS).find((r) => String(found[0].region).toLowerCase().startsWith(r)) };
    });
    // {v} the figure in each interval; a share or an intensity has its two parts too, so groups are added up before dividing.
    const get = async (t, row) => {
      const x = await level(t, row), k = q.change ? q.change / 5 : 0;
      if (!k) return x;
      return once(`${JSON.stringify(t)}/${row}/change`, async () => { const v = new Float64Array(N).fill(NaN); for (let i = k; i < N; i++) v[i] = x.v[i] - x.v[i - k]; return { ...x, top: null, under: null, raw: null, kind: x.kind === "price" ? "price_gap" : x.kind === "mw" || x.kind === "flow" ? "change" : x.kind, v }; });
    };
    const level = (t, row) => {
      const r = t.region || row;
      return once(JSON.stringify([t.measure, r, t.of, t.link, t.towards, t.unit, t.other]), async () => {
        const map = (f) => { const v = new Float64Array(N); for (let i = 0; i < N; i++) v[i] = f(i); return v; };
        if (t.measure === "flow" || t.measure === "at_limit") {
          const l = await linkOf(t.link), to = t.towards || l.to;
          if (![l.from, l.to].includes(to)) wrong(`${LINK_SAID[l.id]} runs between ${said(l.from)} and ${said(l.to)}.`);
          const sign = to === l.to ? 1 : -1;
          return { kind: t.measure, link: LINK_SAID[l.id], ...(t.measure === "flow" || t.towards ? { towards: said(to) } : { ends: [l.to, l.from], raw: l.limit }), v: t.measure === "flow" ? map((i) => l.flow[i] * sign) : map((i) => (Number.isNaN(l.limit[i]) ? NaN : (t.towards ? l.limit[i] * sign === 1 : Math.abs(l.limit[i]) === 1) ? 1 : 0)) };
        }
        if (["output", "sold", "charged"].includes(t.measure)) {
          const u = await unitOf(t.unit);
          return { kind: "mw", station: u.station, units: u.units, region: said(u.region), v: t.measure === "output" ? u.out : map((i) => Math.max(0, t.measure === "sold" ? u.out[i] : -u.out[i])) };
        }
        if (!r) wrong(`Say which state ${t.measure} is for.`);
        const at = { region: said(r) };
        if (FLEET[t.measure]) {
          const doc = await once("fleet", () => file("ask/fleet.json")), v = new Float64Array(N);
          for (const [id, kinds] of Object.entries((doc && doc.fleet) || {})) {
            if (r !== "nem" && !id.toLowerCase().startsWith(r)) continue;
            const steps = kinds[FLEET[t.measure]] || [];
            for (let d = 0, k = -1; d < days; d++) { const day = addDays(q.first, d); while (k + 1 < steps.length && steps[k + 1][0] <= day) k++; if (k >= 0) for (let i = 0; i < PER; i++) v[d * PER + i] += steps[k][1]; }
          }
          return { ...at, kind: "mw", v };
        }
        if (t.measure.startsWith("price_gap")) { const [a, b] = await Promise.all([stored(r, "price"), stored(t.other, "price")]), either = t.measure !== "price_gap"; return { ...at, kind: "price_gap", ...(either ? { apart: said(t.other) } : { less: said(t.other) }), v: map((i) => (either ? Math.abs(a[i] - b[i]) : a[i] - b[i])) }; }
        if (t.measure === "price_above_300") { const a = await stored(r, "price"); return { ...at, kind: "price_above_300", v: map((i) => (Number.isNaN(a[i]) ? NaN : Math.max(0, a[i] - 300))) }; }
        if (t.measure === "emissions_intensity") { const [a, b] = await Promise.all([stored(r, "emissions"), stored(r, "sent_out")]); return { ...at, kind: "intensity", top: a, under: b, v: map((i) => (b[i] > 0 ? a[i] / b[i] : NaN)) }; }
        const parts = await Promise.all((SUMS[t.measure] || [[t.measure, 1]]).map(async ([s, k]) => [await stored(r, s), k]));
        const v = parts.length === 1 && parts[0][1] === 1 ? parts[0][0] : map((i) => { let x = 0; for (const [a, k] of parts) x += a[i] * k; return x; });
        if (!t.of) return { ...at, kind: t.measure === "price" ? "price" : "mw", v, ...(HALF_HOURLY.has(t.measure) ? { half: true } : {}) };
        const under = t.of === "supply" ? await (async () => { const g = await stored(r, "generation"), m = r === "nem" ? null : await stored(r, "net_imports"); return map((i) => g[i] + (m ? Math.max(0, m[i]) : 0)); })() : t.of === "underlying_demand" ? (await level({ measure: "underlying_demand", region: r })).v : await stored(r, t.of);
        return { ...at, kind: "share", of: t.of, top: v, under, v: map((i) => (under[i] > 0 ? (100 * v[i]) / under[i] : NaN)) };
      });
    };
    return { days, N, get, level, files };
  }

  // ---- the answer ----
  const FY = (d) => { const y = +d.slice(0, 4) - (d.slice(5) < "07" ? 1 : 0); return `${y}-${String(y + 1).slice(2)}`; };
  const season = (d) => { const y = +d.slice(0, 4), m = +d.slice(5, 7); return m === 12 ? `summer ${y}-${String(y + 1).slice(2)}` : m < 3 ? `summer ${y - 1}-${String(y).slice(2)}` : `${m < 6 ? "autumn" : m < 9 ? "winter" : "spring"} ${y}`; };
  const weekday = (d) => (new Date(`${d}T00:00:00Z`).getUTCDay() + 6) % 7;
  const LABEL = { year: (d) => d.slice(0, 4), financial_year: (d) => `financial year ${FY(d)}`, quarter: (d) => `${d.slice(0, 4)} Q${Math.ceil(+d.slice(5, 7) / 3)}`, season, month: (d) => d.slice(0, 7), day: (d) => d,
    day_of_week: (d) => WEEK[weekday(d)], weekday_or_weekend: (d) => (weekday(d) < 5 ? "weekdays" : "weekends") };
  // Whether the days asked reach both ends of a year, quarter or month named as a group.
  const short = (label, a, b) => { const k = Object.keys(LABEL).find((x) => ["year", "financial_year", "quarter", "season", "month"].includes(x) && LABEL[x](a) === label); return !k || (LABEL[k](addDays(a, -1)) !== label && LABEL[k](addDays(b, 1)) !== label); };
  const hourSaid = (h) => `${String(h).padStart(2, "0")}:00-${String(h + 1).padStart(2, "0")}:00`;

  async function run(env, args, seen, pairs = false) {
    const now = clockNow((seen && seen.now) || Date.now()), q = asked(args, now), by = args.group_by || "none", st = store(env, seen, q, now);
    const { N, days } = st, dates = Array.from({ length: days }, (_, d) => addDays(q.first, d));
    const stamp = (i) => { const d = dates[Math.floor(i / PER)], t = (i % PER + 1) * 5; return `${d} ${clockOf(t)}`; };   // an interval is named by its end
    const base = new Uint8Array(N), which = args.days || "all";
    for (let d = 0; d < days; d++) { const w = weekday(dates[d]), named = NAMED.indexOf(which); if (which === "all" || (named >= 0 ? named === w : (which === "weekdays") === (w < 5))) for (let i = 0; i < PER; i++) if ((d > 0 || i >= q.start) && (d < days - 1 || i < q.end)) base[d * PER + i] = 1; }

    // The NEM has no price of its own, only an average of the five states': no use for highs, lows or "when it was below zero".
    const priced = (t, row) => { if (t && (t.measure === "price" || t.measure === "price_above_300") && (t.region || row) === "nem") wrong("The NEM has no price of its own: each state has one. Name the state (price sa < 0), or give region all for a row for each state."); };
    async function holds(c, row, i0) {
      priced(c.left, row); priced(c.right, row);   // which intervals (or days) a condition is met in
      const [l, r] = await Promise.all([st.level(c.left, row), c.right ? st.level(c.right, row) : null]), op = OPS[c.op];
      if (i0 === undefined) { const out = new Uint8Array(N); for (let i = 0; i < N; i++) { const a = l.v[i], b = r ? r.v[i] * (c.times || 1) : c.value; out[i] = Number.isNaN(a) || Number.isNaN(b) ? 2 : op(a, b) ? 1 : 0; } return out; }
      const stat = (x, d) => { let n = 0, s = 0, hi = -Infinity, lo = Infinity; for (let i = 0; i < PER; i++) { if (c.hours && !c.hours.inside(i)) continue; const v = x.v[d * PER + i]; if (Number.isNaN(v)) continue; n++; s += v; if (v > hi) hi = v; if (v < lo) lo = v; } return !n ? NaN : c.stat === "highest" ? hi : c.stat === "lowest" ? lo : c.stat === "spread" ? hi - lo : c.stat === "total" ? s / 12 : s / n; };
      return Uint8Array.from({ length: days }, (_, d) => { const a = stat(l, d), b = r ? stat(r, d) * (c.times || 1) : c.value; return Number.isNaN(a) || Number.isNaN(b) ? 2 : op(a, b) ? 1 : 0; });
    }
    const masks = new Map();
    const maskOf = (row) => {   // 1 kept; could: what the time and days alone would keep, with figures to test
      if (!masks.has(row)) masks.set(row, (async () => {
        const could = Uint8Array.from(base), on = Uint8Array.from(base);
        for (const c of q.dayWhen) { const ok = await holds(c, row, 0); for (let i = 0; i < N; i++) { const o = ok[Math.floor(i / PER)]; if (o !== 1) on[i] = 0; if (o !== 1) could[i] = 0; } }
        for (const c of q.when) { const ok = await holds(c, row); for (let i = 0; i < N; i++) { if (ok[i] !== 1) on[i] = 0; if (ok[i] === 2) could[i] = 0; } }
        let blocks = null;
        if (q.top) {
          priced(q.top.t, row);
          const t = await st.get(q.top.t, row), size = { "5min": 1, "30min": 6, hour: 12, day: PER, one_a_day: 1 }[args.top_by || "5min"], found = [];
          for (let a = 0; a < N; a += size) { let n = 0, s = 0; for (let i = a; i < a + size; i++) if (on[i] && !Number.isNaN(t.v[i]) && q.hours.some((h) => !h || h.inside(i % PER))) { n++; s += t.v[i]; } if (n) found.push([s / n, a]); }
          found.sort((x, y) => (q.top.high ? y[0] - x[0] : x[0] - y[0]) || x[1] - y[1]);
          if (args.top_by === "one_a_day") { const had = new Set(); for (let k = 0; k < found.length;) { const d = Math.floor(found[k][1] / PER); if (had.has(d)) found.splice(k, 1); else { had.add(d); k++; if (had.size >= q.top.n) { found.length = k; } } } }
          blocks = found.slice(0, q.top.n).map(([value, a]) => ({ value, a, size }));
          const keep = new Uint8Array(N); for (const b of blocks) for (let i = b.a; i < b.a + b.size; i++) keep[i] = 1;
          for (let i = 0; i < N; i++) if (!keep[i]) on[i] = 0;
        }
        return { on, could, blocks };
      })());
      return masks.get(row);
    };

    if (pairs) {   // for a scatter chart: two measures side by side, for each 5 minutes, hour or day that is kept
      const size = { none: 1, each_hour: 12, day: PER }[by], place = q.regs[0];
      if (q.measures.length !== 2 || q.regs.length !== 1) wrong("Give two measures, separated by a comma, and one state: the first goes along the bottom, the second up the side.");
      if (!size) wrong("group_by is each_hour or day, for a dot each; leave it out for a dot each 5 minutes.");
      if (q.measures.some((t) => t.measure === "at_limit")) wrong("at_limit is yes or no, so it can't be drawn that way: use flow.");
      q.measures.forEach((t) => priced(t, place));
      const { on } = await maskOf(place), two = await Promise.all(q.measures.map((t) => st.get(t, place))), xs = [], ys = [];
      for (let a = 0; a < N; a += size) {
        let n = 0; const x = [0, 0], u = [0, 0];
        for (let i = a; i < a + size; i++) if (on[i] && q.hours.some((h) => !h || h.inside(i % PER)) && two.every((s) => !Number.isNaN(s.v[i]))) { n++; two.forEach((s, k) => { x[k] += s.top ? s.top[i] : s.v[i]; u[k] += s.top ? s.under[i] : 1; }); }
        if (n) { const v = two.map((s, k) => ((s.kind === "share" ? 100 : 1) * x[k]) / u[k]); xs.push(v[0]); ys.push(v[1]); }
      }
      if (!xs.length) wrong("Nothing on hand for that place and time, with both figures.");
      return { answer: { from: q.start ? `${dates[0]} ${clockOf(q.start * 5)}` : dates[0], to: q.end < PER ? `${q.last} ${clockOf(q.end * 5)}` : q.last === now.date ? `${q.last} (so far)` : q.last, ...(q.when.length ? { counted_only_when: q.when.map(fullCondition) } : {}), ...(q.dayWhen.length ? { counted_only_days_when: q.dayWhen.map(fullCondition) } : {}),
        ...(which !== "all" ? { days_counted: which } : {}), ...(q.hours[0] ? { hours_of_day: q.hours.map((h) => h.said).join(", ") } : {}), a_point_for_each: { 1: "5 minutes", 12: "hour", [PER]: "day" }[size],
        of: q.measures.map((t, k) => { const s = two[k]; return { measure: t.measure, kind: s.kind, ...(s.region ? { region: s.region } : {}), ...(s.station ? { station: s.station, units: s.units } : {}), ...(s.link ? { interconnector: s.link, towards: s.towards } : {}), ...(s.less ? { less: s.less } : {}), ...(s.of ? { share_of: s.of } : {}) }; }), xs, ys } };
    }
    // Energy was paid the average of each half hour's six prices until 1 October 2021, and each 5-minute price since.
    const settledFrom = (v) => {
      const end = Math.min(N, daysBetween(q.first, FIVE_MINUTE_SETTLEMENT) * PER);
      if (end <= 0) return v;
      const out = Float64Array.from(v);
      for (let a = 0; a < end; a += 6) { let n = 0, s = 0; for (let i = a; i < a + 6; i++) if (!Number.isNaN(v[i])) { n++; s += v[i]; } if (n) for (let i = a; i < a + 6; i++) if (!Number.isNaN(v[i])) out[i] = s / n; }
      out.early = true;
      return out;
    };
    const narrowed = q.when.length > 0 || q.top !== null;
    const rows = [], whole = [], extras = [];
    for (const t of q.measures) if (t.measure === "price_above_300") for (const row of q.regs) priced(t, row);
    for (const row of q.regs) {
      const { on, could, blocks } = await maskOf(row), series = [];
      for (const t of q.measures) series.push([t, await st.get(t, row)]);
      const weight = q.weight ? await st.level(q.weight, row) : null, match = q.match ? await st.get(q.match, row) : null;
      for (const [t, s] of series) for (const h of q.hours) {
        const paid = weight && s.kind === "price" ? settledFrom(s.v) : null;
        const groups = new Map();
        const group = (k) => { let g = groups.get(k); if (!g) groups.set(k, g = { n: 0, sum: 0, sq: 0, top: 0, under: 0, hi: -Infinity, lo: Infinity, hiAt: 0, loAt: 0, pos: 0, neg: 0, up: 0, down: 0, w: 0, ws: 0, could: 0, days: 0, most: 0, mostDay: null, enough: 0, x: 0, xx: 0, xy: 0, y: 0, yy: 0, m: 0, gaps: 0, gapHi: 0, gapLo: 0, wide: null, narrow: null, gapDays: 0, gone: 0, later: 0, d0: -1, d1: -1, p0: -1, p1: -1 }); return g; };
        const add1 = (g, i, v) => {
          g.n++; g.sum += v; g.sq += v * v;
          if (s.top) { g.top += s.top[i]; g.under += s.under[i]; }
          if (v > g.hi) { g.hi = v; g.hiAt = i; } if (v < g.lo) { g.lo = v; g.loAt = i; }
          if (s.raw) { if (s.raw[i] === 1) g.pos++; else if (s.raw[i] === -1) g.neg++; }
          else if (v > 0) { g.pos += v; g.up++; } else if (v < 0) { g.neg -= v; g.down++; }
          if (weight) { const w = weight.v[i]; if (w > 0) { g.w += w; g.ws += w * (paid ? paid[i] : v); } }
          if (match && !Number.isNaN(match.v[i])) { const y = match.v[i]; g.m++; g.x += v; g.xx += v * v; g.y += y; g.yy += y * y; g.xy += v * y; }
        };
        const all = group("whole period");
        for (let d = 0; d < days; d++) {
          const inDay = by === "hour" || by === "each_hour", label = by === "none" || inDay ? null : LABEL[by](dates[d]), g = label === null ? null : group(label);
          for (const x of g ? [all, g] : [all]) { if (x.p0 < 0) x.p0 = d; x.p1 = d; }
          let kept = 0, any = false, none = 0; const cells = args.daily_hours != null ? [] : null, hour = cells && args.daily_hours > 0 ? Array.from({ length: 24 }, () => [0, 0]) : null;
          const seenHours = new Set();
          for (let i = 0; i < PER; i++) {
            const k = d * PER + i;
            if (!base[k] || (h && !h.inside(i))) continue;
            const v = s.v[k];
            if (Number.isNaN(v)) { none++; continue; }
            const hg = inDay ? group(`${by === "each_hour" ? `${dates[d]} ` : ""}${hourSaid(Math.floor(i / 12))}`) : null;
            any = true;
            if (could[k]) { all.could++; if (g) g.could++; if (hg) hg.could++; }
            if (!on[k]) continue;
            kept++;
            add1(all, k, v); if (g) add1(g, k, v);
            if (hg) { add1(hg, k, v); if (!seenHours.has(hg)) { hg.days++; seenHours.add(hg); } }
            if (hour) { const c = hour[Math.floor(i / 12)]; c[0]++; c[1] += v; } else if (cells) cells.push(v);
          }
          for (const x of g ? [all, g] : [all]) {
            if (any) { if (x.d0 < 0) x.d0 = d; x.d1 = d; }
            if (x.d0 >= 0 && dates[d] < now.date) { x.later += none; if (any) { x.gone += x.later; x.later = 0; } }   // gaps before a later figure; today's still to come aren't gaps
            if (kept) x.days++;
            if (kept > x.most) { x.most = kept; x.mostDay = dates[d]; }
            if (args.at_least_hours_a_day != null && kept >= args.at_least_hours_a_day * 12) x.enough++;
          }
          if (cells && kept) {
            let hi, lo;
            if (hour) { const list1 = hour.filter((c) => c[0] === 12).map((c) => c[1] / 12).sort((a, b) => a - b), k = args.daily_hours; if (list1.length < 2 * k) continue; lo = list1.slice(0, k).reduce((a, b) => a + b, 0) / k; hi = list1.slice(-k).reduce((a, b) => a + b, 0) / k; }
            else { hi = -Infinity; lo = Infinity; for (const v of cells) { if (v > hi) hi = v; if (v < lo) lo = v; } }
            for (const x of g ? [all, g] : [all]) { x.gapDays++; x.gaps += hi - lo; x.gapHi += hi; x.gapLo += lo; if (!x.wide || hi - lo > x.wide[0]) x.wide = [hi - lo, dates[d]]; if (!x.narrow || hi - lo < x.narrow[0]) x.narrow = [hi - lo, dates[d]]; }
          }
        }
        const who = { ...(s.region ? { region: s.region } : {}), ...(s.station ? { station: s.station, units: s.units } : {}), ...(s.link ? { interconnector: s.link, ...(s.towards ? { towards: s.towards } : { towards: "either way" }) } : {}), measure: t.measure, ...(s.less ? { less: s.less } : {}), ...(s.apart ? { and: s.apart } : {}), ...(s.of ? { share_of: s.of } : {}) };
        const say = (period, g) => {
          const out = { ...who, period, ...(h ? { hours_of_day: h.said } : {}) }, p = s.kind;
          const count = { ...(narrowed || h || q.dayWhen.length || p === "at_limit" || g.n % PER ? { hours: r2(g.n / 12), intervals: g.n } : {}), days: g.days, ...(q.when.length && !q.top ? { share_of_time_pct: g.could ? r1((100 * g.n) / g.could) : null } : {}) };
          if (!g.n) return { ...out, hours: 0, intervals: 0, days: 0, ...(q.when.length ? { share_of_time_pct: g.could ? 0 : null } : {}) };
          const when = (i) => stamp(s.half ? i - (i % 6) + 5 : i), ends = (unit, r) => ({ [`highest_${unit}`]: r(g.hi), highest_at: when(g.hiAt), [`lowest_${unit}`]: r(g.lo), lowest_at: when(g.loAt) });
          if (p === "price" && s.region === said("nem")) Object.assign(out, { average_price: r2(g.sum / g.n), this_is: "the plain average of the five states' prices, not a price anyone paid; give region all for each state's own highs and lows" });
          else if (p === "price") Object.assign(out, { average_price: r2(g.sum / g.n), ...ends("price", r2), sum_of_prices: r2(g.sum), standard_deviation: r2(Math.sqrt(Math.max(0, g.sq / g.n - (g.sum / g.n) ** 2))) });
          else if (p === "price_gap") Object.assign(out, { average_gap: r2(g.sum / g.n), hours_dearer: r2(g.up / 12), hours_cheaper: r2(g.down / 12), ...ends("gap", r2) });
          else if (p === "price_above_300") Object.assign(out, { cap_payout_average: r2(g.sum / g.n), cap_payout_total: r2(g.sum / 12), intervals_above_300: g.up });
          else if (p === "share") Object.assign(out, { share_pct: r1((100 * g.top) / g.under), energy_mwh: Math.round(g.top / 12), ...ends("share_pct", r1) });
          else if (p === "intensity") Object.assign(out, { tonnes_per_mwh: r3(g.top / g.under), tonnes: Math.round(g.top / 12), ...ends("tonnes_per_mwh", r3) });
          else if (p === "at_limit") Object.assign(out, { hours_at_limit: r2(g.sum / 12), ...(s.raw ? { [`hours_at_limit_towards_${s.ends[0]}`]: r2(g.pos / 12), [`hours_at_limit_towards_${s.ends[1]}`]: r2(g.neg / 12) } : {}), share_of_time_at_limit_pct: r1((100 * g.sum) / g.n), ...(g.sum ? {} : { not_counted: "times it carried nothing, even if AEMO had its limits at zero both ways (shut): power_flows gives the limits" }) });
          else if (p === "flow") Object.assign(out, { average_mw: r1(g.sum / g.n), energy_towards_mwh: Math.round(g.pos / 12), energy_away_mwh: Math.round(g.neg / 12), hours_towards: r2(g.up / 12), hours_away: r2(g.down / 12), ...ends("mw", r1) });
          else if (p === "change") Object.assign(out, { average_change_mw: r1(g.sum / g.n), biggest_rise_mw: r1(g.hi), biggest_rise_to: stamp(g.hiAt), biggest_fall_mw: r1(g.lo), biggest_fall_to: stamp(g.loAt) });
          else Object.assign(out, { average_mw: r1(g.sum / g.n), energy_mwh: r1(g.sum / 12), ...ends("mw", r1) });
          if (weight && g.w) Object.assign(out, { weighted_average: r2(g.ws / g.w), weighted_by: q.weight.measure === "demand" ? "scheduled demand (the prices tool's weighted price uses AEMO's native demand, and differs by a few per cent)" : args.weighted_by, ...(p === "price" && paid.early ? { settled: "up to 30 September 2021 each half hour's average price was what was paid, so that is what's weighted" } : {}), ...(p === "price" ? { weighted_as_pct_of_average: r1((100 * g.ws) / g.w / (g.sum / g.n)), value_dollars: Math.round(g.ws / 12) } : {}) });
          if (match && g.m > 2) { const c = (g.m * g.xy - g.x * g.y) / Math.sqrt((g.m * g.xx - g.x * g.x) * (g.m * g.yy - g.y * g.y)); out.correlation = Number.isFinite(c) ? r2(c) : null; out.correlated_with = args.compare_with; }
          if (args.daily_hours != null && g.gapDays) Object.assign(out, { average_daily_high: r2(g.gapHi / g.gapDays), average_daily_low: r2(g.gapLo / g.gapDays), average_daily_gap: r2(g.gaps / g.gapDays), widest_gap: r2(g.wide[0]), widest_gap_on: g.wide[1], narrowest_gap: r2(g.narrow[0]), narrowest_gap_on: g.narrow[1] });
          Object.assign(out, count);
          if (g.gone) out.missing = `${g.gone.toLocaleString("en-AU")} 5-minute interval${g.gone === 1 ? "" : "s"} in this time ${g.gone === 1 ? "has" : "have"} no figure, and ${g.gone === 1 ? "is" : "are"} left out`;
          if (which === "all" && g.d0 >= 0 && (g.d0 > g.p0 || g.d1 < g.p1 || (by !== "none" && by !== "day" && !short(period, dates[g.p0], dates[g.p1])))) out.part_of_period = `${dates[g.d0]} to ${dates[g.d1]} only`;
          if (q.when.length && !q.top) Object.assign(out, { most_hours_in_a_day: r2(g.most / 12), most_hours_on: g.mostDay });
          if (args.at_least_hours_a_day != null) out.days_with_at_least_those_hours = g.enough;
          return out;
        };
        const mine = [...groups].filter(([k]) => k !== "whole period" || by === "none").map(([k, g]) => ({ r: say(k, g), v: g.n ? (s.top ? g.top / g.under : g.sum / g.n) : null }));
        rows.push(...mine);
        if (by !== "none") whole.push(say("whole period", all));
        if (q.when.length && !q.top && s === series[0][1] && !h) {
          let run1 = 0, at = 0, best = 0, from = 0, runs1 = 0, all1 = 0;
          for (let i = 0; i < N; i++) { if (on[i]) { all1++; if (!run1) { at = i; runs1++; } if (++run1 > best) { best = run1; from = at; } } else if (base[i] || which === "all") run1 = 0; }
          if (best) extras.push({ ...(s.region ? { region: s.region } : {}), longest_run_hours: r2(best / 12), from: stamp(from - 1 < 0 ? 0 : from - 1), to: stamp(from + best - 1), separate_runs: runs1, average_run_hours: r2(all1 / runs1 / 12) });
        }
      }
      if (blocks) extras.push({ ...(row ? { region: said(row) } : {}), top: q.top.said, listed: blocks.slice(0, MOST_LISTED).map((b) => ({ interval_ending: stamp(b.a + b.size - 1), value: r2(b.value),
        ...Object.fromEntries(series.map(([t, s]) => { let n = 0, x = 0, u = 0; for (let i = b.a; i < b.a + b.size; i++) if (on[i] && !Number.isNaN(s.v[i])) { n++; x += s.top ? s.top[i] : s.v[i]; u += s.top ? s.under[i] : 1; } return [`${t.measure}${["mw", "flow", "change"].includes(s.kind) ? (s.kind === "change" ? "_change_mw" : "_mw") : s.kind === "share" ? "_share_pct" : ""}`, n ? r2(((s.kind === "share" ? 100 : 1) * x) / u) : null]; })) })) });
    }
    let out = rows;
    if (args.sort) out = [...rows].filter((x) => x.v !== null).sort((a, b) => (args.sort === "highest" ? b.v - a.v : a.v - b.v));
    const total = out.length;
    if (args.limit) out = out.slice(0, args.limit);
    if (out.length > MOST_ROWS) wrong(`That is ${out.length} rows; an answer holds ${MOST_ROWS}. Group by something longer, or give sort and limit (such as sort: highest, limit: 10).`);
    if (rows.every((x) => x.v === null) && !narrowed && !q.dayWhen.length) wrong("Nothing on hand for that place and time.");
    const runs = extras.filter((x) => x.longest_run_hours !== undefined), tops = extras.filter((x) => x.top);
    return {
      answer: { from: `${dates[0]}${q.start ? ` ${clockOf(q.start * 5)}` : ""}`, to: q.end < PER ? `${q.last} ${clockOf(q.end * 5)}` : q.last === now.date ? `${q.last} (so far)` : q.last, ...(q.when.length ? { counted_only_when: q.when.map(fullCondition) } : {}), ...(q.dayWhen.length ? { counted_only_days_when: q.dayWhen.map(fullCondition) } : {}),
        ...(which !== "all" ? { days_counted: which } : {}), ...(q.change ? { figures_are: `the change over ${q.change} minutes` } : {}), ...(q.first < ROOFTOP_FROM && q.measures.some((t) => t.of === "generation" || t.measure === "generation") ? { note_on_rooftop: `AEMO's rooftop solar estimates begin on 5 August 2016: before then generation, and shares of it, leave rooftop solar out.` } : {}), group_by: by, rows: out.map((x) => x.r), ...(total > out.length ? { rows_in_all: total } : {}), ...(whole.length ? { whole_period: whole } : {}), ...(runs.length ? { longest_runs: runs } : {}), ...(tops.length ? { top: tops } : {}) },
      definitions: DEFS, page: `${SITE_URL}/prices`,
    };
  }
  const DEFS = {
    rows: "a row for each place, measure, span of hours and group; days run midnight to midnight, NEM time", average_price: "the plain average of the 5-minute prices counted, $/MWh, before GST; for the NEM, the plain average of the five states' prices, as the prices tool gives it",
    sum_of_prices: "the 5-minute prices added up, $/MWh: over the last 7 days (2,016 prices), the cumulative price that is set against the cumulative price threshold",
    average_mw: "the average over the intervals counted, MW", energy_mwh: "MWh: MW over a twelfth of an hour for each interval", share_pct: "its energy as a percentage of all generation's (batteries selling and rooftop solar included), or of what share_of says; intervals without a rooftop solar figure are left out",
    hours: "hours that met the conditions: intervals counted, divided by 12", intervals: "5-minute intervals counted", days: "days with at least one interval counted", generation: "every fuel's output, batteries selling and rooftop solar included", net_imports: "what came in from all the states next door, less what went out", missing: "5-minute intervals with no figure in AEMO's records, up to yesterday: totals leave them out", settled: "how a price was weighted before the market settled every 5 minutes", share_of_time_pct: "those intervals as a percentage of all in the same time and hours",
    highest_at: "the end of the 5-minute interval (for rooftop solar and operational demand, of the half hour)", operational_demand: "AEMO's operational demand, the one its record lows and highs are in: what all the grid's generators sent out, rooftop solar not counted; half-hour averages, from August 2024 to the newest month AEMO has published", weighted_average: "the average weighted by what weighted_by names: for a price weighted by a fuel's or station's output, the price it received", value_dollars: "price times output, added up, $: an estimate that leaves out contracts, loss factors and fees",
    cap_payout_average: "how far prices were above $300, averaged over every interval, $/MWh: what a $300 cap paid", cap_payout_total: "the same added up, $ for each MW of cap", average_daily_gap: "each day's highest less its lowest (5-minute figures, or the averages of its daily_hours dearest and cheapest clock hours), averaged over the days",
    energy_towards_mwh: "energy that flowed towards the state named in towards", hours_at_limit: "hours with flow within 1 MW of the most AEMO's dispatch allowed; times it carried nothing aren't counted", tonnes_per_mwh: "estimated tonnes of CO2-e from power stations for each MWh sent out, rooftop solar not counted",
    longest_run_hours: "the longest unbroken stretch that met the conditions", separate_runs: "how many separate stretches met them: a plant's starts, where the condition is that its output was above a few MW", average_run_hours: "their average length", part_of_period: "the figures cover only these days of the period: the rest aren't on hand, or haven't happened yet", output: "a unit's or station's measured output, read at the start of each 5 minutes; a battery's is below zero while it charges (sold and charged count each way by itself)", correlation: "from -1 to 1, interval by interval; it doesn't show that one caused the other",
  };

  inside("interval_pairs", "interval_stats", (env, args, seen) => run(env, args, seen, true));
  tool("interval_stats", "Averages, totals and counts over any hours and days",
    "Works out averages, totals, highs, lows, counts and shares from every 5-minute interval, so no rows need adding up. Use it when a question picks out hours of the day (evening, midday, overnight), "
    + "weekdays or weekends, or only the times something else was true (price below zero, coal above 70% of generation, wind < 10% of demand, QNI flowing north; how many separate times, and for how long), and for averages by hour, month, quarter, season or year, "
    + "the N highest or lowest intervals or days, the gap between each day's dearest and cheapest hours, what a fuel or station was paid on average, or the longest run of something. From November 2010 to a few minutes ago. "
    + "Example, Queensland's evening price by month: measure price, region qld, from 2026-01, to 2026-12, hours 17:00-20:00, group_by month. "
    + "Example, hours below zero in each state last summer: measure price, region all, from 2025-12, to 2026-02, only_when price < 0.",
    { measure: { type: "string", description: `What to work out, up to eight separated by commas: ${MEASURES.join(", ")}. A fuel can be given as a share of generation or demand (coal share, or battery share of demand), or of supply, which adds what came in from other states (net_imports share of supply): use that, not two totals. wind and solar are farms; rooftop is rooftop solar; renewables is hydro, wind, solar and rooftop; generation is every fuel, with rooftop solar already in it; net_imports is from all the states next door together (use flow for one); residual_demand is demand less wind and solar farms; price_gap is one state's price less another's, below zero when it's the cheaper (price_gap sa vic), and price_gap_either_way how far apart they were; price_above_300 is what a $300 cap paid; wind_capacity and solar_capacity are the farms' registered MW, to compare with (wind < 15% of wind_capacity); output is a station's or unit's, and for a battery sold and charged.` },
      from: { type: "string", description: "The start: a year (YYYY), month (YYYY-MM), day (YYYY-MM-DD) or time (YYYY-MM-DD HH:MM), NEM time." },
      to: { type: "string", description: "Optional: the end, inclusive, the same way. Defaults to the end of the year, month or day in from, or to now if from is a time." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas, vic or nem (the five together), several separated by commas, or all for a row for each state. Defaults to each state for prices and the NEM for the rest." },
      hours: { type: "string", description: "Optional: only these hours of the day, NEM time, such as 16:00-19:00. Several spans separated by commas give a row each, to compare them." },
      days: { type: "string", enum: ["all", "weekdays", "weekends", ...NAMED], description: "Optional: only weekdays, weekends or one day of the week. Defaults to all days." },
      only_when: { type: "string", description: "Optional: count only the intervals when this held, such as: price < 0; price sa > 300; flow qni towards qld > 0; coal share nem > 70; rooftop > coal; basslink at limit. Join several with and. Without a state it means the row's own." },
      only_days_when: { type: "string", description: "Optional: count only the days when this held, starting with highest, lowest, average, total or spread, with hours if needed, such as: average rooftop vic 11:00-13:00 > 3000; spread price > 100. Join several with and." },
      group_by: { type: "string", enum: GROUPS, description: "Optional: a row for each of these. hour gives an average day; each_hour is one hour after another. Defaults to none, one figure for the whole time." },
      top: { type: "string", description: "Optional: only the highest or lowest intervals, such as: 20 highest price nsw; 10 lowest wind nem. They are listed, with every measure asked at each." },
      top_by: { type: "string", enum: ["5min", "30min", "hour", "day", "one_a_day"], description: "Optional, with top: what is ranked, by its average. one_a_day ranks days by their one highest (or lowest) 5 minutes, and counts only those: for the 20 highest-demand evenings, say. Defaults to 5min." },
      weighted_by: { type: "string", description: "Optional: also average a price weighted by this, such as demand, wind, solar, output Stockyard Hill, or charged Hornsdale: for output, the price received, and as a percentage of the plain average." },
      daily_hours: { type: "integer", description: "Optional: also average the gap within each day. 0: the day's highest 5-minute figure less its lowest. 1 to 12: the average of its N dearest clock hours less that of its N cheapest." },
      at_least_hours_a_day: { type: "integer", description: "Optional, with only_when: also count the days when it held for at least this many hours." },
      change_over_minutes: { type: "integer", description: "Optional: work on the change over this many minutes instead of the level, for ramps and sudden drops: with measure all_solar and 30, biggest_fall_mw is the biggest half-hour fall. With top, such as 1 lowest all_solar, every measure asked is given as its change at the same time." },
      unit: { type: "string", description: "Optional, for output, sold and charged: a unit code or a station's name." },
      link: { type: "string", description: "Optional, for flow and at_limit: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect." },
      towards: { type: "string", description: "Optional, with link: the state that counts as above zero." },
      other_region: { type: "string", description: "Optional, for price_gap: the state whose price is taken off." },
      compare_with: { type: "string", description: "Optional: also give the correlation with this, such as wind vic." },
      sort: { type: "string", enum: ["highest", "lowest"], description: "Optional: rows in order of their average, highest or lowest first." },
      limit: { type: "integer", description: "Optional: only the first this many rows." } },
    ["measure", "from"], (env, args, seen) => run(env, args, seen));
}
