// Figures worked out from every 5-minute interval of a period: averages, totals, highs, lows, counts and shares, for any
// hours, days or conditions, grouped as asked. One tool of the MCP server (see index.js). The sums are done here, exactly, so
// an AI needn't page through rows and add them up. From the yearly files of scripts/display/more/fives.py; the days those
// don't have yet come from the day files and the live figures. The frequency services' prices are read from their months
// (scripts/display/more/frequency.py), and temperatures from their years (scripts/display/more/weather.py).
import { SERVICE_KEYS } from "../recent.js";
import { yearFigures } from "../yearfigures.js";

const PER = 288, FIRST = "2010-11-01", ROOFTOP_FROM = "2016-08-01";
const FIVE_MINUTE_SETTLEMENT = "2021-10-01";
export const MOST_FILES = 110, MOST_ROWS = 200, MOST_LISTED = 25, TIES = 40;
// The most work in one answer, in days of one 5-minute series read (a year's file is 365): a Worker has 15 seconds of processing (wrangler.jsonc) and 128 MB
// for everything, and the heaviest questions take about 4 seconds. KEEP: up to this much, what a ranking read is kept for its second time through.
const MOST_WORK = 75000, KEEP = 15000;
const STATES = ["nsw", "qld", "sa", "tas", "vic"];
const PLANT = ["output", "sold", "charged"], LINE = ["flow", "at_limit"];   // of a power station, and of an interconnector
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
const SERVICES = new Set(SERVICE_KEYS), ONE_SECOND_FROM = "2024-08-01";   // the 1 second services' prices on hand begin
const OTHER = ["operational_demand", "wind_capacity", "solar_capacity", "emissions_intensity", "price_gap", "price_gap_either_way", "price_above_300", "flow", "at_limit", "output", "sold", "charged", "battery_charging", "temperature"];
export const MEASURES = [...STORED.filter((m) => !["emissions", "sent_out"].includes(m)), ...Object.keys(SUMS).filter((m) => m !== "charging"), ...OTHER, ...SERVICE_KEYS];
const ALIASES = { "spot price": "price", "wholesale price": "price", rrp: "price", prices: "price", "operational demand": "operational_demand", "op demand": "operational_demand", "scheduled demand": "demand", "residual demand": "residual_demand",
  "underlying demand": "underlying_demand", "rooftop solar": "rooftop", "rooftop pv": "rooftop", "solar farms": "solar", "utility solar": "solar", "wind farms": "wind", batteries: "battery", "battery discharging": "battery", "batteries discharging": "battery",
  "all generation": "generation", "total generation": "generation", renewable: "renewables", "net imports": "net_imports", imports: "net_imports", "wind and solar": "wind_and_solar",
  "solar and wind": "wind_and_solar", "wind solar and rooftop": "wind_solar_and_rooftop", "wind, solar and rooftop": "wind_solar_and_rooftop", "wind and solar and rooftop": "wind_solar_and_rooftop", "all solar": "all_solar", "solar and rooftop": "all_solar", "rooftop and solar": "all_solar", "solar farms and rooftop": "all_solar", "coal and gas": "coal_and_gas", "gas and coal": "coal_and_gas", "battery charging": "battery_charging", "batteries charging": "battery_charging", "emissions intensity": "emissions_intensity",
  "price gap": "price_gap", "price gap either way": "price_gap_either_way", "at limit": "at_limit", "wind curtailed": "wind_curtailed", "solar curtailed": "solar_curtailed", "wind capacity": "wind_capacity", "solar capacity": "solar_capacity", temperatures: "temperature", temp: "temperature",
  "cap payout": "price_above_300", "cap payouts": "price_above_300", "$300 caps": "price_above_300", caps: "price_above_300", "price above 300": "price_above_300", "price above $300": "price_above_300", "cumulative price": "price", "cum price": "price" };
// "raise 6 second price", "lower reg", "raise 5 min": a frequency service, as people write it.
const SERVICE = /\b(raise|lower)[ _]?(?:(1|6|60)[ _]?s(?:ec(?:ond)?)?s?|(5)[ _]?min(?:ute)?s?|reg(?:ulation)?)(?:[ _]prices?)?\b/;
const NAMES = [...MEASURES, ...Object.keys(ALIASES)].sort((a, b) => b.length - a.length);
const LINKS = { qni: ["nsw1-qld1", "nsw", "qld"], terranora: ["n-q-mnsp1", "nsw", "qld"], directlink: ["n-q-mnsp1", "nsw", "qld"], basslink: ["t-v-mnsp1", "tas", "vic"], heywood: ["v-sa", "vic", "sa"],
  murraylink: ["v-s-mnsp1", "vic", "sa"], vni: ["vic1-nsw1", "vic", "nsw"], energyconnect: ["nsw1-sa1", "nsw", "sa"] };
// The lines that join each pair of states: sa-vic (in order of the alphabet) is Heywood and Murraylink.
const JOINS = {};
for (const v of Object.values(LINKS)) { LINKS[v[0]] = v; const k = [v[1], v[2]].sort().join("-"); JOINS[k] = [...new Set([...(JOINS[k] || []), v[0]])]; }
const LINK_SAID = { "nsw1-qld1": "QNI", "n-q-mnsp1": "Terranora", "t-v-mnsp1": "Basslink", "v-sa": "Heywood", "v-s-mnsp1": "Murraylink", "vic1-nsw1": "VNI", "nsw1-sa1": "EnergyConnect" };
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const GROUPS = ["none", "year", "financial_year", "quarter", "season", "month", "week", "day", "each_hour", "hour", "day_of_week", "weekday_or_weekend"];
const SEASONS = { summer: [12, 1, 2], autumn: [3, 4, 5], winter: [6, 7, 8], spring: [9, 10, 11] };
const WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function add(kit) {
  const { tool, inside, CHECK, AskError, read, REGIONS, SITE_URL, regionList, r1, r2, r3, addDays, daysBetween, isDay, isMonth, lastOfMonth, nemToday, unitsFor, plainName, hasName } = kit;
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
  function hoursOf(said) {
    const text = String(said).replace(/\b(?:noon|midday)\b/gi, "12pm").replace(/\bmidnight\b/gi, "12am");
    const m = SPAN.exec(text), half = (x) => (/[ap]m/i.exec(x) || [])[0], bare = (x) => !half(x) && Number.parseInt(x, 10) >= 1 && Number.parseInt(x, 10) <= 12;
    let a = m && minutes(m[1]), b = m && minutes(m[2]);
    // "4-7pm" is 4 pm to 7 pm, "11-2pm" 11 am to 2 pm and "10pm-6" 10 pm to 6 am: the half of the day not given is the one that makes the shorter span.
    const nearer = (x, span) => ["am", "pm"].map((h) => minutes(`${x}${h}`)).filter((t) => t !== null).sort((t, u) => span(t) - span(u))[0] ?? null;
    if (m && half(m[2]) && bare(m[1]) && b != null) a = nearer(m[1], (t) => (b - t + 1440) % 1440 || 1440);
    if (m && half(m[1]) && bare(m[2]) && a != null) b = nearer(m[2], (t) => (t - a + 1440) % 1440 || 1440);
    if (!m || a == null || b == null || a === b || m[0].length !== String(text).trim().length) wrong(`hours are spans such as 16:00-19:00 (NEM time), on the 5 minutes, several separated by commas: not "${said}".`);
    const [from, to] = [a / 5, (b || 1440) / 5];
    return { said: `${clockOf(a)}-${clockOf(b || 1440)}`, inside: from < to ? (i) => i >= from && i < to : (i) => i >= from || i < to };
  }
  // "12,1,2", "Jun-Aug" or "winter": months of the year.
  function monthsOf(text) {
    const one = (w) => (/^\d{1,2}$/.test(w) ? (+w <= 12 ? +w : 0) : /^[a-z]{3,}$/.test(w) ? MONTHS.findIndex((m) => m.toLowerCase().startsWith(w)) + 1 : 0), out = new Set();
    for (const x of list(String(text).toLowerCase().trim())) {
      const [a, b = a, more] = SEASONS[x] ? [SEASONS[x][0], SEASONS[x][2]] : x.split(/\s*-\s*|\s+to\s+/).map(one);
      if (!a || !b || more !== undefined) wrong(`months are months of the year separated by commas, such as 12,1,2 for summer, with the years in from and to: not "${x}".`);
      for (let m = a; ; m = (m % 12) + 1) { out.add(m); if (m === b) break; }
    }
    return out.size ? out : null;
  }
  // An interconnector, or all the lines between two states (vic-sa, "victoria to south australia"); null for anything else.
  function line(name) {
    const w = String(name).trim().toLowerCase().replace(/^project /, "").replace(/\s+interconnector$/, ""), k = LINKS[w];
    if (k) return { id: k[0], ids: [k[0]], from: k[1], to: k[2], said: LINK_SAID[k[0]] };
    const two = /^(?:from |between )?(.+?)\s*(?:-|\/|\bto\b|\band\b)\s*(.+)$/.exec(w), from = two && place(two[1]), to = two && place(two[2]);
    if (!from || !to || from === to || from === "nem" || to === "nem") return null;
    const ids = JOINS[[from, to].sort().join("-")] || wrong(`No line joins ${said(from)} and ${said(to)}. The pairs with one: ${Object.keys(JOINS).join(", ")}.`);
    return { id: `${from}-${to}`, ids, from, to, said: ids.map((x) => LINK_SAID[x]).join(" and ") };
  }
  const NO_LINE = (x) => `"${x}" isn't an interconnector: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect, or two states for all the lines between them, such as vic-sa.`;
  // The state a flow counts towards: the one named; for a share of a state's demand, that state; or the line's far end.
  const facing = (t, row) => t.towards || (t.of && [t.region, row].find((x) => [line(t.link).from, line(t.link).to].includes(x))) || line(t.link).to;
  // "coal share nem", "flow qni towards qld", "output bayswater", "price sa": a measure and where.
  function term(text, given = {}) {
    let w = String(text).trim().toLowerCase().replace(/\s+/g, " ");
    const t = { ...given }, f = SERVICE.exec(w);
    if (f) w = w.replace(f[0], `${f[1]}_${f[2] ? `${f[2]}_second` : f[3] ? "5_minute" : "regulation"}`).replace(/\bfcas\b/, " ").replace(/\s+/g, " ").trim();
    w = w.replace(/\b(coal|gas|hydro|wind|solar|solar farm|wind farm|battery|rooftop|rooftop solar|renewables?|coal and gas|wind and solar) (?:generation|output)\b/, "$1");   // "wind generation" is wind
    let m = /\b(?:as a )?(share)(?: of (demand|generation|underlying[ _]demand|supply))?\b|\bshare_of_(demand|generation|supply|underlying_demand)\b/.exec(w.replace(/_share\b/, " share"));
    const shareOf = m && (m[2] || m[3]);
    if (m) { t.of = (m[2] || m[3] || "generation").replace(" ", "_"); w = w.replace(/_share\b/, " share").replace(m[0], " ").replace(/\s+/g, " ").trim(); }
    m = /\btowards? ([a-z ]+)$/.exec(w);
    if (m) { t.towards = place(m[1]) || wrong(`"${m[1]}" isn't one of the states.`); w = w.slice(0, m.index).trim(); }
    let name = NAMES.find((n) => w === n || w.startsWith(`${n} `)) || NAMES.find((n) => w.endsWith(` ${n}`));
    if (!name && line(w)) { name = "flow"; w = `flow ${w}`; }
    if (!name) wrong(`"${text}" doesn't start with a measure. The measures: ${MEASURES.join(", ")}.`);
    const rest = (w.startsWith(name) ? w.slice(name.length) : w.slice(0, -name.length)).trim().replace(/^(in|of|for|at|on|to)\s+/, "");
    t.measure = ALIASES[name] || name;
    if (LINE.includes(t.measure)) {
      const k = /^(.+?)\s+(?:(?:in|of)\s+)?(\S+)$/.exec(rest);
      if (k && !line(rest) && line(k[1]) && place(k[2])) { t.link = k[1]; t.region = place(k[2]); } else if (rest) t.link = rest;   // "flow vic-sa share of demand sa"
      if (!t.link) wrong("Say which interconnector: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect, or two states for all the lines between them, such as vic-sa.");
      const l = line(t.link) || wrong(NO_LINE(t.link));
      if (t.of && !shareOf) t.of = "demand";
      if (t.measure === "at_limit" && l.ids.length > 1) wrong(`at_limit is for one interconnector: ${l.said.replace(" and ", " or ")}.`);
    } else if (PLANT.includes(t.measure)) { if (rest) t.unit = rest; if (!t.unit) wrong(`${t.measure} is for a power station or unit: name it in unit.`); }
    else if (t.measure.startsWith("price_gap")) {
      const two = rest ? rest.split(/\s*(?:,|less|minus|and|-|to|vs|\s)\s*/).map(place).filter(Boolean) : [];
      if (two.length === 2) [t.region, t.other] = two; else if (rest) wrong("price_gap takes two states, such as price_gap sa vic: the first's price less the second's.");
      if (!t.other || t.other === "nem") wrong("price_gap needs a second state, in other_region.");
    } else if (rest) t.region = place(rest) || wrong(/^and\b/.test(rest) ? `"${text}" isn't one of the measures. Those that add some up: ${ADDED}. For anything else, ask for each on its own.` : `"${rest}" isn't a state or the NEM.`);
    if (t.measure === "net_imports" && t.region === "nem") wrong("net_imports is for one state.");
    if (t.of && !["demand", "net_imports", "flow", "battery_charging", ...FUEL, ...Object.keys(SUMS)].includes(t.measure)) wrong(`${t.measure} has no share.`);
    return t;
  }
  const ADDED = "wind_and_solar, wind_solar_and_rooftop, all_solar (farms and rooftop), coal_and_gas and renewables";
  const OPS = { "<": (a, b) => a < b, ">": (a, b) => a > b, "<=": (a, b) => a <= b, ">=": (a, b) => a >= b, "=": (a, b) => a === b };
  const WORDS = [[/\b(?:is|was|were|goes|went)\b/g, " "], [/\b(?:zero|nought)\b/g, "0"], [/^\s*(negative|positive)\s+(.+)$/, "$2 $1"], [/\s+negative\s*$/, " < 0"], [/\s+positive\s*$/, " > 0"], [/\b(?:less|lower) than or equal to\b/g, "<="], [/\b(?:more|greater|higher) than or equal to\b/g, ">="], [/\b(?:no less than|at least)\b/g, ">="], [/\b(?:no more than|at most)\b/g, "<="], [/\b(?:below|under|less than)\b/g, "<"], [/\b(?:above|over|more than|greater than|beats?)\b/g, ">"]];
  // own: the one measure asked for, which "below zero" on its own is about.
  function condition(text, given, own) {
    let w = String(text).toLowerCase().trim().replace(/^flow (?=.*\bat[ _]limit$)/, "");
    for (const [re, x] of WORDS) w = w.replace(re, x);
    const m = /^(.*?)\s*(<=|>=|<|>|=)\s*(.*)$/.exec(w);
    if (m && !m[1].trim()) m[1] = /^\$/.test(m[3]) && !/^(price|raise|lower)/.test(own || "") ? "price" : own || wrong(`"${text}" doesn't say what of: such as price sa < 0.`);
    if (!m) { const t = term(w, given); return t.measure === "at_limit" ? { left: t, op: "=", value: 1, said: text } : wrong(`"${text}" needs a comparison, such as price sa < 0 or rooftop > coal.`); }
    const n = /^\$?\s*(-?)\s*\$?(\d[\d,]*(?:\.\d+)?)\s*(gw|mw|%|\/mwh?|°\s?c?|c|degrees?(?: c| celsius)?)?$/.exec(m[3].trim());
    const left = term(m[1], given);
    const by = /^(\d+(?:\.\d+)?)\s*(%\s*of|\*|x|times)\s+(.+)$/.exec(m[3].trim());
    if (by) return { left, op: m[2], right: term(by[3], given), times: Number(by[1]) / (by[2][0] === "%" ? 100 : 1), said: text };
    if (n && n[3] === "%" && !left.of) {   // "coal > 70%" is its share: without this it would be 70 MW
      if (!FUEL.includes(left.measure) && !(SUMS[left.measure] && !/demand|charging/.test(left.measure))) wrong(`"${text}" is a percentage, but not of what: say so, such as wind > 20% of demand.`);
      left.of = "generation";
    }
    return n ? { left, op: m[2], value: Number(n[2].replace(/,/g, "")) * (n[1] ? -1 : 1) * (n[3] === "gw" ? 1000 : 1), said: text } : { left, op: m[2], right: term(m[3], given), said: text };
  }
  const TESTED = /<|>|=|\b(?:below|under|above|over|less than|more than|greater than|beats?|at least|at most|negative|positive)\b|\bat[ _]limit\b/i;
  // The conditions in a text, joined by "and": but "wind and solar > 500" is one, as is "rooftop > coal and gas".
  function split(text) {
    const all = String(text || "").replace(/\bor equal to\b/gi, "").split(/\s*;\s*/).filter(Boolean), out = [];
    if (all.some((x) => /\bbetween\s+\$?-?\d/i.test(x) && !SPAN.test(x))) wrong("between isn't read here: give both ends, such as price > 0 and price < 50.");
    if (all.some((x) => /\bor\b/i.test(x))) wrong("Conditions are joined with and, not or: ask once for each side (their totals can't be added up where both held at once).");
    for (const part of String(text || "").split(/\s*;\s*/).filter(Boolean)) {
      const bits = part.trim().split(/\s+and\s+/i), mine = [];
      let held = "";
      bits.forEach((bit, i) => {
        const x = held ? `${held} and ${bit}` : bit, ahead = i + 1 < bits.length && `${x} and ${bits[i + 1]}`.toLowerCase();
        held = "";
        if (TESTED.test(bit)) mine.push(x);
        else if (ahead && NAMES.some((n) => n.includes(" and ") && ahead.startsWith(n))) held = x;
        else if (mine.length && NAMES.some((n) => n.includes(" and ") && new RegExp(`(?:^|[^a-z])${n}(?:$|[^a-z])`).test(`${mine[mine.length - 1]} and ${bit}`.toLowerCase()))) mine[mine.length - 1] += ` and ${bit}`;   // "rooftop > coal and gas"
        else if (ahead) held = x;
        else mine.push(x);
      });
      out.push(...mine);
    }
    return out;
  }
  const NAMED = WEEK.map((d) => `${d.toLowerCase()}s`);
  const DAYSTAT = /^(?:the day's |daily )?(highest|lowest|average|spread|total|maximum|max|peak|minimum|min|mean)\s+/, SAME = { maximum: "highest", max: "highest", peak: "highest", minimum: "lowest", min: "lowest", mean: "average" };
  // "highest demand nsw 16:00-20:00": which figure of the day, over which hours, and the rest of the words.
  function dayWords(text) {
    let w = String(text).toLowerCase().trim(), stat = null;
    const s = DAYSTAT.exec(w);
    if (s) { stat = SAME[s[1]] || s[1]; w = w.slice(s[0].length); }
    const h = SPAN.exec(w);
    let hours = null;
    if (h && minutes(h[1]) != null && minutes(h[2]) != null) { const span = h[0].trim(); hours = hoursOf(span); w = w.replace(new RegExp(`\\s*(?:between|from|at|,)?\\s*${span.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`), "").replace(/\s+/g, " "); }
    return { stat, hours, w };
  }
  function dayCondition(text, given, own) {
    const { stat, hours, w } = dayWords(text), c = condition(w, given, own);
    return { stat: stat || (c.left.measure === "temperature" ? "highest" : "average"), hours, ...c, said: text };   // a day over 35 degrees is one whose highest was
  }
  // compare_with: a measure, for each interval; or a day's figure of one (highest temperature nsw), day by day.
  function beside(text, given) {
    const { stat, hours, w } = dayWords(text), plain = NAMES.some((n) => String(text).trim().toLowerCase().startsWith(n));   // "total generation" is a measure
    return stat && !plain ? { t: term(w, given), stat, hours } : { t: term(text, given) };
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
    const said1 = b0.at ? null : `${b0.day} 00:00`;   // midnight is the end of the day before
    if (a0.day === b0.day && b0.at <= a0.at) wrong(`to (${String(a.to || a.from).trim()}) is no later than from (${String(a.from).trim()}): for a night, give to the next day's date; for the same hours of several days, use hours, such as 18:00-06:00.`);
    if (said1) { b0.day = addDays(b0.day, -1); b0.at = PER; }
    if (a0.day < FIRST) { a0.day = FIRST; a0.at = 0; }
    if (b0.day > now.date) { b0.day = now.date; b0.at = PER; }
    if (a0.day > b0.day) wrong(`Figures run from 1 November 2010 to today, ${now.date}.`);
    return { first: a0.day, start: a0.at, last: b0.day, end: b0.at, to: said1 };
  }
  // A measure or a condition in full words, given back with the answer: a share of generation isn't a share of demand.
  const inFull = (t) => [`${t.measure.replace(/_/g, " ")}${SERVICES.has(t.measure) ? " price" : ""}`, t.of ? `as a percentage of ${t.of === "generation" ? "all generation, rooftop solar included" : t.of === "supply" ? "supply (all generation, plus what came in from other states)" : t.of.replace(/_/g, " ")}` : "", t.link && LINE.includes(t.measure) ? `on ${line(t.link).said}${t.towards ? ` towards ${said(t.towards)}` : ""}` : "", t.unit && PLANT.includes(t.measure) ? `of ${t.unit}` : "", t.region ? `in ${said(t.region)}` : "", t.other && t.measure === "price_gap" ? `less ${said(t.other)}'s (one way only: use price_gap_either_way for both)` : t.other && t.measure === "price_gap_either_way" ? `and ${said(t.other)}, whichever is dearer` : ""].filter(Boolean).join(" ");
  const plain = (t) => `${t.measure.replace(/_/g, " ")}${t.of === "underlying_demand" ? " as a share of underlying demand" : ""}`;
  const OP = { "<": "below", ">": "above", "<=": "at or below", ">=": "at or above", "=": "equal to" };
  const fullCondition = (c) => (c.left.measure === "at_limit" && c.op === "=" && c.value === 1 ? `${line(c.left.link).said} at its limit${c.left.towards ? ` towards ${said(c.left.towards)}` : ", either way"}` : `${c.stat ? `the day's ${c.stat} ` : ""}${inFull(c.left)}${c.hours ? `, ${c.hours.said},` : ""} ${OP[c.op]} ${c.right ? `${c.times ? `${r2(c.times)} times ` : ""}${inFull(c.right)}` : c.value}`);
  const list = (s) => String(s || "").split(/\s*,\s*/).filter(Boolean);
  // The yearly series behind a measure, as [name, size].
  function seriesOf(t, row) {
    const r = t.region || row, one = (s, x = r) => [`${x}/${s}`, HALF_HOURLY.has(s) ? 0.2 : 1];
    const under = (x) => (!t.of ? [] : t.of === "supply" ? [one("generation", x), one("net_imports", x)] : (SUMS[t.of] || [[t.of]]).map(([s]) => one(s, x)));
    if (LINE.includes(t.measure)) return [...line(t.link).ids.map((id) => [`link/${id}`, 2]), ...under(t.of && facing(t, row))];
    if (t.measure === "battery_charging") return [one("charging"), ...under(r)];
    if (PLANT.includes(t.measure) || SERVICES.has(t.measure) || FLEET[t.measure]) return [];
    if (t.measure === "temperature") return [[`${r}/temperature`, 0.1]];
    if (t.measure.startsWith("price_gap")) return [one("price"), one("price", t.other)];
    if (t.measure === "price_above_300") return [one("price")];
    if (t.measure === "emissions_intensity") return [one("emissions"), one("sent_out")];
    return [...(SUMS[t.measure] || [[t.measure]]).map(([s]) => one(s)), ...under(r)];
  }
  // How often a measure has a new figure, in minutes: a change over less than that is a step, or nothing.
  const HAS_ROOFTOP = new Set(["rooftop", ...Object.keys(SUMS).filter((m) => SUMS[m].some(([s]) => s === "rooftop"))]);
  const every = (t) => (t.measure === "temperature" ? 60 : HAS_ROOFTOP.has(t.measure) || t.measure === "generation" || t.measure === "operational_demand" || ["generation", "supply", "underlying_demand"].includes(t.of) ? 30 : 5);
  function asked(a, now) {
    const given = { ...(a.link ? { link: a.link } : {}), ...(a.towards ? { towards: place(a.towards) || wrong("towards is one of the states.") } : {}), ...(a.unit ? { unit: a.unit } : {}), ...(a.other_region ? { other: place(a.other_region) || wrong("other_region is one of the states.") } : {}) };
    const measures = list(a.measure).map((m) => term(m.replace(/^(?:the )?average\s+/i, ""), given));   // the average is always given
    if (!measures.length || measures.length > 8) wrong("Give one to eight measures, separated by commas.");
    const free = measures.some((m) => !m.region && !LINE.includes(m.measure) && !PLANT.includes(m.measure));
    const priced = measures.some((m) => /^price/.test(m.measure) || m.measure === "net_imports" || m.measure === "temperature" || SERVICES.has(m.measure));
    const regs = !a.region ? (free ? (priced ? ["nsw", "qld", "sa", "tas", "vic"] : ["nem"]) : [null])
      : [...new Set(list(a.region).flatMap((x) => (place(x) ? [place(x)] : regionList(x))))];
    if (regs.includes("nem") && measures.some((m) => !m.region && m.measure === "net_imports")) wrong("net_imports is for one state.");
    const top = a.top ? /^(\d{1,4})\s+(highest|lowest)\s+(.+)$/i.exec(`${String(a.top).trim()}${/^\d+$/.test(String(a.top).trim()) ? ` highest ${list(a.measure)[0]}` : ""}`) || /^(\d{1,4})\s+(highest|lowest)\s+(.+)$/i.exec(String(a.top).trim()) || wrong("top is such as: 20 highest price nsw, or 10 lowest wind nem.") : null;
    if (top && (Number(top[1]) < 1 || Number(top[1]) > 1000)) wrong("top takes 1 to 1,000.");
    const hours = list(a.hours).map(hoursOf);
    if (hours.length > 6) wrong("Give at most six spans of hours.");
    const own = measures.length === 1 ? String(a.measure).trim().toLowerCase().replace(/^(?:the )?average\s+/, "") : null;
    const q = { measures, regs, hours: hours.length ? hours : [null], months: a.months ? monthsOf(a.months) : null, when: split(a.only_when).map((c) => condition(c, given, own)), dayWhen: split(a.only_days_when).map((c) => dayCondition(c, given, own)),
      top: top ? { n: Number(top[1]), high: /highest/i.test(top[2]), t: term(top[3], given), said: a.top } : null, weight: a.weighted_by ? term(a.weighted_by, given) : null,
      match: a.compare_with ? beside(a.compare_with, given) : null, change: a.change_over_minutes || 0, ...times(a, now) };
    if (q.months) { let m = q.first.slice(0, 7); while (m <= q.last.slice(0, 7) && !q.months.has(+m.slice(5))) m = addDays(`${m}-28`, 4).slice(0, 7); if (m > q.last.slice(0, 7)) wrong(`None of those months is between ${q.first} and ${q.last}: change months, or from and to.`); }
    if (q.change) for (const t of [...measures, q.top && q.top.t, q.match && !q.match.stat && q.match.t].filter(Boolean)) {
      if (t.measure === "at_limit") wrong("at_limit is yes or no, so it has no change over some minutes: ask for flow.");
      if (t.measure === "price_above_300") wrong("change_over_minutes doesn't go with price_above_300: use price.");
      if (q.change < every(t)) wrong(t.measure === "temperature" ? "Temperatures are hourly, so change_over_minutes is 60 or more for them." : `AEMO gives ${t.measure === "operational_demand" ? "operational demand" : "rooftop solar"} for each half hour, not each 5 minutes, ${t.measure === "operational_demand" || t.measure === "rooftop" ? "" : `and ${plain(t)} ${t.of ? "is worked out with it" : "has it in it"}, `}so a change over ${q.change} minutes would be the step from one half hour to the next: use change_over_minutes of 30 or more${t.measure === "operational_demand" ? ", or demand" : ", or a measure without rooftop solar, such as solar, wind or demand"}.`);
    }
    // The NEM's price weighted by something is each state's price times its own, added up: so it has to be something every state has.
    if (q.weight && measures.some((m) => m.measure === "price" && (m.region ? m.region === "nem" : regs.includes("nem"))) && (q.weight.of || (q.weight.region && q.weight.region !== "nem") || !["demand", "charging", "battery_charging", "operational_demand", "generation", ...FUEL, ...Object.keys(SUMS), ...Object.keys(FLEET)].includes(q.weight.measure))) wrong("The NEM has no price of its own, so its price is weighted by something every state has, such as demand or wind. For a station, or one state's figure, name the state in region.");
    q.terms = [...measures, ...[...q.when, ...q.dayWhen].flatMap((c) => [c.left, c.right]), q.top && q.top.t, q.weight, q.match && q.match.t].filter(Boolean);
    // The frequency services anywhere in the question: their files hold all ten, and are read once.
    q.services = [...new Set(q.terms.filter((t) => SERVICES.has(t.measure)).map((t) => t.measure))];
    // The yearly series to read, each with its size beside a 5-minute one, and so how much work the question is.
    q.reads = new Map(regs.flatMap((row) => q.terms.flatMap((t) => [...seriesOf(t, row), ...(q.weight && t.measure === "price" && (t.region || row) === "nem" ? STATES.flatMap((x) => [...seriesOf({ measure: "price" }, x), ...seriesOf({ ...q.weight, region: x }, x)]) : [])])));
    q.days = daysBetween(q.first, q.last) + 1;
    const size = (terms) => [...new Map(regs.flatMap((row) => terms.flatMap((t) => seriesOf(t, row)))).values()].reduce((x, y) => x + y, 0), series = [...q.reads.values()].reduce((x, y) => x + y, 0);
    q.cost = q.days * series;
    const tests = q.when.length + q.dayWhen.length, again = q.top ? 0.25 * regs.length + (q.cost > KEEP ? size([q.top.t, ...[...q.when, ...q.dayWhen].flatMap((c) => [c.left, c.right]).filter(Boolean)]) : 0) : 0;
    const work = q.days * (series + 0.25 * regs.length * measures.length * q.hours.length + 0.35 * regs.length * tests + again);
    if (work > MOST_WORK) wrong(`That is too much for one answer: ${Math.round(series)} series of 5-minute figures over ${r1(q.days / 365.25)} years. Ask for up to ${Math.max(1, Math.floor((q.days / 365.25) * (MOST_WORK / work)))} years at a time, or for fewer states, measures, conditions or spans of hours.`);
    if (q.last < ONE_SECOND_FROM && q.services.some((s) => s.endsWith("_1_second"))) wrong("The 1 second services' prices are on hand from 1 August 2024: ask from then on, or for another service.");
    return q;
  }
  CHECK.interval_stats = (a) => {
    asked(a, clockNow(Date.now()));
    if (a.daily_hours != null && (a.daily_hours < 0 || a.daily_hours > 12)) wrong("daily_hours is 0 to 12.");
    if (/^\s*(operational |scheduled )?demand\b/i.test(a.weighted_by || "") && !a.hours && !a.only_when && !a.only_days_when && !a.top && !a.months && (a.days || "all") === "all" && !/\d:\d/.test(`${a.from} ${a.to || ""}`)) wrong("For whole days, the prices tool has the price weighted by demand the way the AER and AEMO weight it: use that. weighted_by demand here is for some hours of the day, or a condition.");
    if (a.at_least_hours_a_day != null && !a.only_when) wrong("at_least_hours_a_day goes with only_when.");
    if (a.limit != null && a.limit < 1) wrong("limit starts at 1.");
    if (a.change_over_minutes != null && (a.change_over_minutes < 5 || a.change_over_minutes > 1440 || a.change_over_minutes % 5)) wrong("change_over_minutes is 5 to 1440, in fives.");
  };

  // ---- the figures, a year at a time: a piece of the time asked, so that a long question never holds more than a few years at once.
  // Each series is an array with a value for every interval of the piece; NaN where there is none ----
  function store(ctx, p, before) {
    const { env, seen, q, now } = ctx, days = p.days, N = days * PER, kept = new Map(), years = [];
    for (let y = +p.first.slice(0, 4); y <= +p.last.slice(0, 4); y++) years.push(y);
    const months = [...new Set(Array.from({ length: days }, (_, d) => addDays(p.first, d).slice(0, 7)))].filter((m) => !q.months || q.change || q.months.has(+m.slice(5)));
    const once = (k, f) => { if (!kept.has(k)) kept.set(k, f()); return kept.get(k); };
    const always = (k, f) => { if (!ctx.kept.has(k)) ctx.kept.set(k, f()); return ctx.kept.get(k); };   // the same in every piece
    const file = (key) => { if (++ctx.files > MOST_FILES) wrong(`That takes more figures than one answer can read: ask for fewer years, states or measures.${q.services.length ? " Frequency services are read a month at a time, so one answer holds up to about nine years of one state, or one year of all five; for longer, frequency_prices has each month's average and highest." : ""}${q.terms.some((t) => PLANT.includes(t.measure)) ? " A station is read a month at a time for each of its units, so one answer holds about nine years of one unit, or two of a station with four." : ""}${q.terms.some((t) => t.measure === "battery_charging") ? " battery_charging takes off the pumps of pumped hydro, which are read a month at a time: ask for one year of the NEM, two of Queensland or four of New South Wales." : ""}`); return read(env, key, seen); };
    const yearFile = (key) => read(env, key, seen, yearFigures);
    const lay = (out, v, from, per) => {
      if (per === PER && v instanceof Float64Array) { const a = Math.max(0, -from), b = Math.min(v.length, N - from); if (b > a) out.set(v.subarray(a, b), from + a); return; }
      const s = PER / per;
      for (let i = 0; i < v.length; i++) { const x = v[i]; if (x === null || x === undefined || x !== x) continue; for (let k = 0; k < s; k++) { const at = from + i * s + k; if (at >= 0 && at < N) out[at] = x; } }
    };
    const blank = () => new Float64Array(N).fill(NaN);
    // The newest days, not yet in the year's file: from the day files, or the figures collected through the day.
    const lateDays = (y, held) => { const out = []; for (let d = [p.first, addDays(`${y}-01-01`, held)].sort().pop(); d <= p.last && d.startsWith(String(y)) && d > addDays(now.date, -8); d = addDays(d, 1)) out.push(d); return out; };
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
      const all = await Promise.all(STATES.map((x) => daySeries(x, d, s)));
      if (all.some((v) => !v)) return null;
      return Array.from({ length: PER }, (_, i) => (all.some((v) => v[i] == null) ? null : all.reduce((a, v) => a + v[i], 0) / (s === "price" ? all.length : 1)));
    }
    const stored = (r, s) => once(`${r}/${s}`, async () => {
      const key = (y) => (s === "operational_demand" ? `opdemand/${r}/${y}.json` : `fives/${r}/${s}/${y}.json`);
      const docs = await Promise.all(years.map((y) => yearFile(key(y)))), late = FROM_DAYS.has(s) ? years.flatMap((y, i) => lateDays(y, docs[i] ? docs[i].days : 0)) : [];
      if (s === "operational_demand") docs.forEach((doc, i) => { if (doc) ctx.published = [ctx.published || "", addDays(`${years[i]}-01-01`, doc.days - 1)].sort().pop(); });
      const one = docs[0], from = daysBetween(`${years[0]}-01-01`, p.first) * PER;
      if (docs.length === 1 && one && one.a_day === PER && !late.length && one.values.length >= from + N) return one.values.subarray(from, from + N);   // the file's own figures, not a copy
      const out = blank();
      docs.forEach((doc, i) => { if (doc) lay(out, doc.values, daysBetween(p.first, `${years[i]}-01-01`) * PER, doc.a_day); });
      await Promise.all(late.map(async (d) => { const v = await daySeries(r, d, s); if (v) lay(out, v, daysBetween(p.first, d) * PER, PER); }));
      return out;
    });
    // The frequency services' prices: AEMO's full records, a file for each month, then the figures as first published for the days since.
    const servicesOf = (r) => once(`services/${r}`, async () => {
      const out = Object.fromEntries(q.services.map((s) => [s, blank()])), late = [];
      await Promise.all(months.filter((m) => `${m}-01` >= ONE_SECOND_FROM || q.services.some((s) => !s.endsWith("_1_second"))).map(async (m) => {
        const doc = await file(`frequency/${r}/${m}.json`);
        if (doc) for (const s of q.services) lay(out[s], nums(doc.prices[s]), daysBetween(p.first, doc.first_day) * PER, PER);
      }));
      for (let d = [p.first, addDays(now.date, -7)].sort().pop(); d <= p.last; d = addDays(d, 1)) if (months.includes(d.slice(0, 7)) && q.services.some((s) => { const at = daysBetween(p.first, d) * PER; return out[s].subarray(at, at + PER).some(Number.isNaN); })) late.push(d);
      await Promise.all(late.map(async (d) => {
        const doc = await file(`live/frequency/${r}/${d}.json`), at = daysBetween(p.first, d) * PER;
        if (!doc) return;
        if (seen && seen.first && d < now.date) seen.first.add(d);
        for (const s of q.services) nums(doc.prices[s]).slice(0, PER).forEach((x, i) => { if (x != null && Number.isNaN(out[s][at + i])) out[s][at + i] = x; });
      }));
      return out;
    });
    // Each hour's temperature in the state's capital, as the temperature tool gives it. A file with no place is an earlier build's.
    const temperatureOf = (r) => once(`temperature/${r}`, async () => {
      const out = blank();
      for (const doc of await Promise.all(years.map((y) => read(env, `weather/${r}/${y}.json`, seen)))) if (doc && doc.place) { lay(out, doc.hourly, daysBetween(p.first, doc.first_day) * PER, 24); if (!ctx.weather.has(r) || ctx.weather.get(r).last_day < doc.last_day) ctx.weather.set(r, doc); }
      return out;
    });
    const lineOf = (id) => once(`link/${id}`, async () => {
      const flow = blank(), limit = blank();
      await Promise.all(years.map(async (y) => {
        const doc = await yearFile(`fives/link/${id}/${y}.json`), base = daysBetween(p.first, `${y}-01-01`);
        if (doc) { lay(flow, doc.flow, base * PER, PER); lay(limit, doc.at_limit, base * PER, PER); }
        await Promise.all(lateDays(y, doc ? doc.days : 0).map(async (d) => {
          const x = (d < now.date ? await file(`link/${id}/${d}.json`) : null) || await file(`live/link/${id}/${d}.json`);
          if (!x) return;
          const at = daysBetween(p.first, d) * PER, e = nums(x.export_limit), m = nums(x.import_limit);
          lay(flow, nums(x.flow), at, PER);
          lay(limit, nums(x.flow).map((f, i) => (f == null ? null : f && e[i] != null && f >= e[i] - 1 ? (e[i] >= 0 ? 1 : -2) : f && m[i] != null && f <= m[i] + 1 ? (m[i] <= 0 ? -1 : 2) : 0)), at, PER);
        }));
      }));
      return { flow, limit };
    });
    // One line's flow, or two states' lines added up, above zero from `from` to `to`; and for one line whether it was at its limit.
    async function linkOf(name) {
      const l = line(name), parts = await Promise.all(l.ids.map(lineOf)), sign = l.ids.map((id) => (LINKS[id][2] === l.to ? 1 : -1));
      if (l.ids.length === 1 && sign[0] === 1) return { ...l, ...parts[0] };
      const v = new Float64Array(N);
      parts.forEach((x, j) => { for (let i = 0; i < N; i++) v[i] += x.flow[i] * sign[j]; });
      return { ...l, flow: v, limit: l.ids.length === 1 ? parts[0].limit.map((x) => -x) : null };
    }
    // The units a name stands for. What was sold or charged is a battery's, so for those a battery of that name comes first: "Western Downs" has a solar farm too.
    const unitsOf = (name, battery) => always(`unit/${battery}/${String(name).toLowerCase()}`, async () => {
      let found;
      if (battery) {
        const all = Object.entries(((await read(env, "bids/units.json", seen)) || {}).units || {}).map(([slug, x]) => ({ slug, ...x })), w = String(name).trim().toLowerCase();
        const mine = all.some((x) => String(x.duid).toLowerCase() === w) ? [] : [...new Set(all.filter((x) => (x.fuel === "battery" || x.type === "BIDIRECTIONAL") && hasName(x.station, w)).map((x) => x.station))];
        if (mine.length > 1) wrong(`"${name}" could be ${mine.length} batteries: ${mine.slice(0, 12).join("; ")}. Give more of the name.`);
        if (mine.length) return all.filter((x) => x.station === mine[0]).sort((x, y) => x.duid.localeCompare(y.duid));
      }
      try { found = await unitsFor(env, { unit: name }, seen); } catch {
        try { found = await unitsFor(env, { station: name }, seen); } catch (e) {
          // "Eraring" is the power station, though a battery on the site has the name as well.
          const u = await read(env, "bids/units.json", seen), w = plainName(name), hits = Object.entries((u && u.units) || {}).filter(([, x]) => plainName(x.station).startsWith(w) && !/battery|bess|storage|load|pump/i.test(`${x.station} ${x.fuel} ${x.type}`)).map(([slug, x]) => ({ slug, ...x }));
          if (!hits.length || new Set(hits.map((x) => x.station)).size !== 1) throw e;
          found = hits;
        }
      }
      // What pumped hydro used: Tumut 3's pumps are listed as a station of their own.
      const base = (x) => String(x).toLowerCase().replace(/\s+(?:power station|pumps?)$/, "");
      if (battery && found.length && found.every((x) => x.fuel === "hydro" && x.type !== "LOAD") && String(name).trim().toLowerCase() !== String(found[0].duid).toLowerCase()) {
        const pumps = Object.entries(((await read(env, "bids/units.json", seen)) || {}).units || {}).filter(([, x]) => x.type === "LOAD" && x.fuel === "hydro" && base(x.station) === base(found[0].station)).map(([slug, x]) => ({ slug, ...x }));
        found = [...found, ...pumps];
      }
      if (found.length > 14) wrong(`"${name}" has ${found.length} units: name one, or a station.`);
      return found;
    });
    const unitOf = (name, battery) => once(`unit/${battery}/${String(name).toLowerCase()}`, async () => {
      const found = await unitsOf(name, battery), got = await readings(found);
      ctx.outputs.set(name, ctx.outputs.get(name) || got.any);   // whether any piece has a reading
      return { out: got.out, station: found[0].station, units: found.map((u) => u.duid), pumps: found.some((u) => u.type === "LOAD" && u.fuel === "hydro"), region: Object.keys(REGIONS).find((r) => String(found[0].region).toLowerCase().startsWith(r)) };
    });
    // Units' measured output added up; a load's is below zero.
    async function readings(found) {
      const out = blank(), held = new Set();
      let any = false;
      await Promise.all(found.flatMap((u) => months.map(async (m) => {
        const doc = await file(`fives/unit/${u.slug}/${m}.json`);
        if (!doc) return;
        any = true;
        const at = daysBetween(p.first, doc.first_day) * PER;
        const sign = doc.kind === "load" ? -1 : 1;   // what a load reads is what it used
        doc.values.forEach((x, i) => { const k = at + i; if (x != null && k >= 0 && k < N) out[k] = (Number.isNaN(out[k]) ? 0 : out[k]) + sign * x; });
        for (let d = 0; d < doc.days; d++) if (doc.values.slice(d * PER, (d + 1) * PER).some((x) => x != null)) held.add(`${u.slug}/${addDays(doc.first_day, d)}`);
      })));
      // The days those files don't have yet: from the day's file, or the readings collected through the day.
      await Promise.all(found.flatMap((u) => Array.from({ length: Math.min(9, days) }, (_, i) => addDays(p.last, -i)).filter((d) => d >= p.first && d > addDays(now.date, -9) && !held.has(`${u.slug}/${d}`)).map(async (d) => {
        const r = String(u.region).slice(0, -1).toLowerCase(), doc = await once(`units/${r}/${d}`, async () => (d < now.date ? await file(`units/output/${r}/${d}.json`) : null) || file(`live/units/${r}/${d}.json`)), v = doc && doc.units && doc.units[u.duid];
        if (!v) return;
        any = true;
        const at = daysBetween(p.first, d) * PER, sign = doc.about && doc.about[u.duid] && doc.about[u.duid].kind === "load" ? -1 : 1;
        nums(v).slice(0, PER).forEach((x, i) => { if (x != null && at + i < N) out[at + i] = (Number.isNaN(out[at + i]) ? 0 : out[at + i]) + sign * x; });
      })));
      return { out, any };
    }
    // What batteries alone used: everything that charged or pumped, less the pumps of pumped hydro.
    // Before a state's first battery that is nought: the two are rounded, so a little would be left over.
    const batteriesOf = (r) => once(`batteries/${r}`, async () => {
      const { pumps, since } = await always(`pumps/${r}`, async () => {
        const all = Object.entries(((await read(env, "bids/units.json", seen)) || {}).units || {}).map(([slug, x]) => ({ slug, ...x })).filter((x) => r === "nem" || String(x.region).toLowerCase().startsWith(r)), own = all.filter((x) => x.fuel === "battery" || x.type === "BIDIRECTIONAL");
        return { pumps: all.filter((x) => x.type === "LOAD" && x.fuel === "hydro"), since: own.length && own.every((x) => x.first) ? own.map((x) => x.first).sort()[0] : "" };
      });
      const [all, pumped] = await Promise.all([stored(r, "charging"), pumps.length ? readings(pumps.filter((x) => x.first <= p.last.slice(0, 7))) : null]), v = new Float64Array(N);
      for (let i = 0; i < N; i++) v[i] = Math.max(0, -all[i] + (pumped && !Number.isNaN(pumped.out[i]) ? pumped.out[i] : 0));
      const none = since ? Math.min(N, daysBetween(p.first, `${since}-01`) * PER) : 0;
      for (let i = 0; i < none; i++) if (v[i] > 0) v[i] = 0;
      return v;
    });
    // {v} the figure in each interval; a share or an intensity has its two parts too, so groups are added up before dividing.
    const get = async (t, row) => {
      const x = await level(t, row), k = q.change ? q.change / 5 : 0;
      if (!k) return x;
      return once(`${JSON.stringify(t)}/${row}/change`, async () => {
        const old = before && before(), was = old ? (await old.level(t, row)).v : null, v = new Float64Array(N);
        for (let i = 0; i < N; i++) v[i] = x.v[i] - (i >= k ? x.v[i - k] : was ? was[was.length - k + i] : NaN);
        return { ...x, top: null, under: null, raw: null, kind: "change", was: x.kind, v };
      });
    };
    const level = (t, row) => {
      const r = t.region || row;
      return once(JSON.stringify([t.measure, r, t.of, t.link, t.towards, t.unit, t.other]), async () => {
        const map = (f) => { const v = new Float64Array(N); for (let i = 0; i < N; i++) v[i] = f(i); return v; };
        const beneath = async (x) => (t.of === "supply" ? (async () => { const [g, m] = await Promise.all([stored(x, "generation"), x === "nem" ? null : stored(x, "net_imports")]); return map((i) => g[i] + (m ? Math.max(0, m[i]) : 0)); })() : t.of === "underlying_demand" ? (await level({ measure: "underlying_demand", region: x })).v : stored(x, t.of));
        const share = (top, under) => ({ kind: "share", of: t.of, top, under, v: map((i) => (under[i] > 0 ? (100 * top[i]) / under[i] : NaN)) });
        if (LINE.includes(t.measure)) {
          const l = await linkOf(t.link), to = facing(t, row);
          if (![l.from, l.to].includes(to)) wrong(`${l.said} ${l.ids.length > 1 ? "run" : "runs"} between ${said(l.from)} and ${said(l.to)}.`);
          const sign = to === l.to ? 1 : -1;
          if (t.of) return { ...share(map((i) => Math.max(0, l.flow[i] * sign)), await beneath(to)), region: said(to), link: l.said, towards: said(to), counts: `only power that flowed towards ${said(to)}: a time it flowed the other way counts as nought` };
          return { kind: t.measure, link: l.said, ...(t.measure === "flow" || t.towards ? { towards: said(to) } : { ends: [l.to, l.from], raw: l.limit }), v: t.measure === "flow" ? map((i) => l.flow[i] * sign) : map((i) => (Number.isNaN(l.limit[i]) ? NaN : (t.towards ? l.limit[i] * sign === 1 : Math.abs(l.limit[i]) === 1) ? 1 : 0)) };
        }
        if (PLANT.includes(t.measure)) {
          const u = await unitOf(t.unit, t.measure !== "output");
          return { kind: "mw", station: u.station, units: u.units, region: said(u.region), ...(u.pumps && t.measure === "output" ? { net: "less what its pumps used: ask for sold and charged for what it generated and what it pumped" } : {}), v: t.measure === "output" ? u.out : map((i) => Math.max(0, t.measure === "sold" ? u.out[i] : -u.out[i])) };
        }
        if (!r) wrong(`Say which state ${t.measure} is for.`);
        const at = { region: said(r) };
        if (SERVICES.has(t.measure)) { if (r === "nem") wrong("Each state has its own prices for the frequency services: name the state (raise_6_second sa), or give region all for a row for each state."); return { ...at, kind: "service", v: (await servicesOf(r))[t.measure] }; }
        if (t.measure === "temperature") { if (r === "nem") wrong("Temperatures are for each state's capital: name the state, such as highest temperature nsw."); return { ...at, kind: "temperature", v: await temperatureOf(r), hourly: true }; }
        if (FLEET[t.measure]) {
          const doc = await always("fleet", () => file("ask/fleet.json")), v = new Float64Array(N);
          for (const [id, kinds] of Object.entries((doc && doc.fleet) || {})) {
            if (r !== "nem" && !id.toLowerCase().startsWith(r)) continue;
            const steps = kinds[FLEET[t.measure]] || [];
            for (let d = 0, k = -1; d < days; d++) { const day = addDays(p.first, d); while (k + 1 < steps.length && steps[k + 1][0] <= day) k++; if (k >= 0) for (let i = 0; i < PER; i++) v[d * PER + i] += steps[k][1]; }
          }
          return { ...at, kind: "mw", v };
        }
        if (t.measure.startsWith("price_gap")) { const [a, b] = await Promise.all([stored(r, "price"), stored(t.other, "price")]), either = t.measure !== "price_gap"; return { ...at, kind: "price_gap", ...(either ? { apart: said(t.other), raw: Int8Array.from(a, (x, i) => Math.sign(x - b[i]) || 0) } : { less: said(t.other) }), v: map((i) => (either ? Math.abs(a[i] - b[i]) : a[i] - b[i])) }; }
        if (t.measure === "price_above_300") { const a = settled(await stored(r, "price"), p.first); return { ...at, kind: "price_above_300", v: map((i) => (Number.isNaN(a[i]) ? NaN : Math.max(0, a[i] - 300))) }; }
        if (t.measure === "emissions_intensity") { const [a, b] = await Promise.all([stored(r, "emissions"), stored(r, "sent_out")]); return { ...at, kind: "intensity", top: a, under: b, v: map((i) => (b[i] > 0 ? a[i] / b[i] : NaN)) }; }
        if (t.measure === "battery_charging") { const v = await batteriesOf(r); return t.of ? { ...at, ...share(v, await beneath(r)) } : { ...at, kind: "mw", v }; }
        const parts = await Promise.all((SUMS[t.measure] || [[t.measure, 1]]).map(async ([s, k]) => [await stored(r, s), k]));
        const v = parts.length === 1 && parts[0][1] === 1 ? parts[0][0] : new Float64Array(N);
        if (v !== parts[0][0]) for (const [a, k] of parts) for (let i = 0; i < N; i++) v[i] += a[i] * k;
        if (!t.of) return { ...at, kind: t.measure === "price" ? "price" : "mw", v, ...(HALF_HOURLY.has(t.measure) ? { half: true } : {}) };
        if (t.measure === "net_imports" && t.of === "supply") return { ...at, ...share(map((i) => Math.max(0, v[i])), await beneath(r)), counts: "only what came in: a time when more went out counts as nought" };
        return { ...at, ...share(v, await beneath(r)) };
      });
    };
    return { N, get, level };
  }

  // ---- the answer ----
  const FY = (d) => { const y = +d.slice(0, 4) - (d.slice(5) < "07" ? 1 : 0); return `${y}-${String(y + 1).slice(2)}`; };
  const season = (d) => { const y = +d.slice(0, 4), m = +d.slice(5, 7); return m === 12 ? `summer ${y}-${String(y + 1).slice(2)}` : m < 3 ? `summer ${y - 1}-${String(y).slice(2)}` : `${m < 6 ? "autumn" : m < 9 ? "winter" : "spring"} ${y}`; };
  const weekday = (d) => (new Date(`${d}T00:00:00Z`).getUTCDay() + 6) % 7;
  const LABEL = { year: (d) => d.slice(0, 4), financial_year: (d) => `financial year ${FY(d)}`, quarter: (d) => `${d.slice(0, 4)} Q${Math.ceil(+d.slice(5, 7) / 3)}`, season, month: (d) => d.slice(0, 7), week: (d) => `week from ${addDays(d, -weekday(d))}`, day: (d) => d,
    day_of_week: (d) => WEEK[weekday(d)], weekday_or_weekend: (d) => (weekday(d) < 5 ? "weekdays" : "weekends") };
  // Whether the days asked reach both ends of a year, quarter, month or week named as a group (of the months counted, where only some are).
  const short = (label, a, b, wanted) => {
    const k = Object.keys(LABEL).find((x) => ["year", "financial_year", "quarter", "season", "month", "week"].includes(x) && LABEL[x](a) === label);
    const beyond = (d, step) => { for (let x = addDays(d, step); LABEL[k](x) === label; x = addDays(x, step)) if (wanted(x)) return true; return false; };
    return !k || !(beyond(a, -1) || beyond(b, 1));
  };
  const correlation = (n, x, xx, y, yy, xy) => { const c = (n * xy - x * y) / Math.sqrt((n * xx - x * x) * (n * yy - y * y)); return Number.isFinite(c) ? r2(c) : null; };
  const hourSaid = (h) => `${String(h).padStart(2, "0")}:00-${String(h + 1).padStart(2, "0")}:00`;

  // Energy was paid the average of each half hour's six prices until 1 October 2021, and each 5-minute price since.
  function settled(v, first) {
    const end = Math.min(v.length, daysBetween(first, FIVE_MINUTE_SETTLEMENT) * PER);
    if (end <= 0) return v;
    const out = Float64Array.from(v);
    for (let a = 0; a < end; a += 6) { let n = 0, s = 0; for (let i = a; i < a + 6; i++) if (!Number.isNaN(v[i])) { n++; s += v[i]; } if (n) for (let i = a; i < a + 6; i++) if (!Number.isNaN(v[i])) out[i] = s / n; }
    return out;
  }
  // The names of a change's figures, by what changed.
  const CHANGED = { price: ["price_", ""], service: ["price_", ""], price_gap: ["gap_", ""], share: ["", "_pct_points"], intensity: ["", "_tonnes_per_mwh"], temperature: ["temperature_", ""] }, changed = (s) => CHANGED[s.was] || ["", "_mw"];
  const newGroup = () => ({ zero: 0, least: Infinity, open: false, n: 0, first: 0, last: 0, sum: 0, sq: 0, top: 0, under: 0, hi: -Infinity, lo: Infinity, hiAt: 0, loAt: 0, hiN: 0, loN: 0, pos: 0, neg: 0, up: 0, down: 0, w: 0, ws: 0, could: 0, days: 0, most: 0, mostDay: null, enough: 0, x: 0, xx: 0, xy: 0, y: 0, yy: 0, m: 0,
    gaps: 0, gapHi: 0, gapLo: 0, wide: null, narrow: null, gapDays: 0, gone: 0, later: 0, d0: -1, d1: -1, p0: -1, p1: -1, pairs: null });
  const groupIn = (groups, k) => { let g = groups.get(k); if (!g) groups.set(k, g = newGroup()); return g; };
  // Adds intervals idx[a] to idx[b - 1] to a group, in order. at: where the piece starts in the time asked.
  function take(g, x, idx, a, b, at) {
    const { v, top, under, raw } = x.s;
    let { sum, sq, hi, lo, hiAt, loAt, hiN, loN, pos, neg, up, down } = g;
    for (let j = a; j < b; j++) {
      const k = idx[j], z = v[k];
      sum += z; sq += z * z;
      if (z > hi) { hi = z; hiAt = at + k; hiN = 1; } else if (z === hi) hiN++;
      if (z < lo) { lo = z; loAt = at + k; loN = 1; } else if (z === lo) loN++;
      if (raw) { if (raw[k] === 1) pos++; else if (raw[k] === -1) neg++; } else if (z > 0) { pos += z; up++; } else if (z < 0) { neg -= z; down++; }
    }
    if (!g.n) g.first = at + idx[a];
    g.last = at + idx[b - 1];
    Object.assign(g, { sum, sq, hi, lo, hiAt, loAt, hiN, loN, pos, neg, up, down }); g.n += b - a;
    if (top) { let t = g.top, u = g.under, least = g.least; for (let j = a; j < b; j++) { const y = under[idx[j]]; t += top[idx[j]]; u += y; if (y < least) least = y; } g.top = t; g.under = u; g.least = least; }
    if (x.weight) for (let j = a; j < b; j++) { const k = idx[j], w = x.weight[k]; if (w > 0) { g.w += w; g.ws += w * x.paid[k]; } }
    if (x.match) for (let j = a; j < b; j++) { const k = idx[j], y = x.match[k], z = v[k]; if (!Number.isNaN(y)) { g.m++; g.x += z; g.xx += z * z; g.y += y; g.yy += y * y; g.xy += z * y; } }
  }
  // A day's figure of the measure (its highest and average) beside the other measure's.
  function pair(g, y, hi, av) {
    const p = g.pairs || (g.pairs = { n: 0, y: 0, yy: 0, hi: [0, 0, 0], av: [0, 0, 0], bands: new Map() }), low = Math.floor(y / 5) * 5, b = p.bands.get(low) || [0, 0, 0];
    p.n++; p.y += y; p.yy += y * y;
    for (const [k, v] of [[p.hi, hi], [p.av, av]]) { k[0] += v; k[1] += v * v; k[2] += v * y; }
    p.bands.set(low, [b[0] + 1, b[1] + hi, b[2] + av]);
  }
  // The best n of what's offered, best first; of equals, the first in time. They are offered in order of time.
  function ranking(n, high) {
    let list = [], worst = null;
    const cut = () => { list.sort((x, y) => (high ? y[0] - x[0] : x[0] - y[0]) || x[1] - y[1]); list.length = Math.min(list.length, n); if (list.length === n) worst = list[n - 1][0]; };
    return { offer: (value, a) => { if (worst !== null && (high ? value <= worst : value >= worst)) return; list.push([value, a]); if (list.length >= 4 * n + 256) cut(); }, best: () => { cut(); return list; } };
  }

  async function run(env, args, seen, pairs = false) {
    const now = clockNow((seen && seen.now) || Date.now()), q = asked(args, now), by = args.group_by || "none", inDay = by === "hour" || by === "each_hour", which = args.days || "all", named = NAMED.indexOf(which);
    const days = daysBetween(q.first, q.last) + 1, dates = Array.from({ length: days }, (_, d) => addDays(q.first, d));
    const stamp = (i) => { const d = dates[Math.floor(i / PER)], t = (i % PER + 1) * 5; return `${d} ${clockOf(t)}`; };   // an interval is named by its end
    const wanted = (d) => !q.months || q.months.has(+d.slice(5, 7));
    // The NEM has no price of its own, only an average of the five states': no use for highs, lows or "when it was below zero".
    const priced = (t, row) => { if (t && (t.measure === "price" || t.measure === "price_above_300") && (t.region || row) === "nem") wrong("The NEM has no price of its own: each state has one. Name the state (price sa < 0), or give region all for a row for each state."); };
    for (const row of q.regs) {
      for (const t of q.measures) if (t.measure === "price_above_300" || (q.match && q.match.stat)) priced(t, row);
      for (const c of [...q.dayWhen, ...q.when]) { priced(c.left, row); priced(c.right, row); }
      if (q.top) priced(q.top.t, row);
      if (q.match && q.match.stat) priced(q.match.t, row);
    }

    // For a scatter chart: two measures side by side, for each 5 minutes, hour or day that is kept.
    const dot = { none: 1, each_hour: 12, day: PER }[by];
    if (pairs) {
      if (q.measures.length !== 2 || q.regs.length !== 1) wrong("Give two measures, separated by a comma, and one state: the first goes along the bottom, the second up the side.");
      if (!dot) wrong("group_by is each_hour or day, for a dot each; leave it out for a dot each 5 minutes.");
      if (q.measures.some((t) => t.measure === "at_limit")) wrong("at_limit is yes or no, so it can't be drawn that way: use flow.");
      q.measures.forEach((t) => priced(t, q.regs[0]));
    }

    // The time asked in pieces, a calendar year each, as the files are. `at` is the piece's first day, counted from the first asked.
    let unfinished = false;   // whether today's part so far was left out of a ranking
    const ctx = { env, seen, q, now, files: 0, kept: new Map(), weather: new Map(), outputs: new Map() }, pieces = [], stores = [];
    for (let a = q.first; a <= q.last;) {
      const last = [q.last, `${a.slice(0, 4)}-12-31`].sort()[0], first = q.change && a === q.first && a > FIRST ? addDays(a, -1) : a, p = { first, last, at: daysBetween(q.first, first), days: daysBetween(first, last) + 1 };   // a change needs the day before, too
      p.want = Array.from({ length: p.days }, (_, d) => p.at + d >= 0 && wanted(dates[p.at + d]));
      p.label = by === "none" || inDay ? null : p.want.map((x, d) => (x ? LABEL[by](dates[p.at + d]) : null));
      p.base = new Uint8Array(p.days * PER);
      for (let d = 0; d < p.days; d++) {
        const D = p.at + d, w = p.want[d] && weekday(dates[D]);
        if (p.want[d] && (which === "all" || (named >= 0 ? named === w : (which === "weekdays") === (w < 5)))) p.base.fill(1, d * PER + (D === 0 ? q.start : 0), d * PER + (D === days - 1 ? q.end : PER));
      }
      pieces.push(p); a = addDays(last, 1);
    }
    const storeAt = (k) => (k < 0 ? null : stores[k] || (stores[k] = store(ctx, pieces[k], () => storeAt(k - 1))));
    // Goes through the pieces in order, reading a few ahead. Unless they are kept for a second time through, a piece is let go once the next no longer needs it.
    const ahead = Math.max(1, Math.min(6, Math.floor(24 / Math.max(1, q.reads.size))));
    async function through(prepare, use, keep) {
      const coming = [];
      for (let k = 0, next = 0; k < pieces.length; k++) {
        while (next < pieces.length && coming.length < ahead) { const x = prepare(next++); x.catch(() => {}); coming.push(x); }
        use(pieces[k], await coming.shift());
        if (!keep) stores[k - 1] = undefined;
      }
    }

    const scaled = (x) => (x.kind === "share" ? 100 : 1);
    // A day's highest, lowest, average, total or spread, over the whole day or some hours of it.
    // The average of a share, or of an intensity, is its energy over all the energy, as the rows give it: not the average of each 5 minutes' share.
    const dayFigure = (x, d, c) => { const ratio = c.stat === "average" && x.top; let n = 0, s = 0, u = 0, hi = -Infinity, lo = Infinity; for (let i = 0; i < PER; i++) { if (c.hours && !c.hours.inside(i)) continue; const k = d * PER + i, v = x.v[k]; if (Number.isNaN(v)) continue; n++; if (ratio) { s += x.top[k]; u += x.under[k]; } else s += v; if (v > hi) hi = v; if (v < lo) lo = v; } return !n ? NaN : c.stat === "highest" ? hi : c.stat === "lowest" ? lo : c.stat === "spread" ? hi - lo : c.stat === "total" ? s / 12 : ratio ? (scaled(x) * s) / u : s / n; };
    // The intervals counted: on, those that meet the conditions; could, those with the figures to test them.
    async function masks(st, p, row) {
      if (!q.when.length && !q.dayWhen.length) return { on: p.base, could: p.base };
      const on = Uint8Array.from(p.base), could = Uint8Array.from(p.base), sides = (c) => Promise.all([st.level(c.left, row), c.right ? st.level(c.right, row) : null]);
      for (const c of q.dayWhen) {
        const [l, r] = await sides(c), op = OPS[c.op];
        for (let d = 0; d < p.days; d++) { const a = dayFigure(l, d, c), b = r ? dayFigure(r, d, c) * (c.times || 1) : c.value; if (Number.isNaN(a) || Number.isNaN(b) || !op(a, b)) { on.fill(0, d * PER, (d + 1) * PER); could.fill(0, d * PER, (d + 1) * PER); } }
      }
      for (const c of q.when) {
        const [l, r] = await sides(c), op = OPS[c.op], a = l.v, b = r && r.v, times = c.times || 1;
        for (let i = 0; i < st.N; i++) { if (!could[i]) continue; const x = a[i], y = b ? b[i] * times : c.value; if (x !== x || y !== y) { on[i] = 0; could[i] = 0; } else if (!op(x, y)) on[i] = 0; }
      }
      return { on, could };
    }

    // The highest or lowest first, where they're asked for: only those are counted the second time through.
    // A figure that comes each half hour or hour is ranked by those: by 5 minutes, one hot hour would fill the list twelve times over.
    const step = q.top && !q.top.t.of ? (q.top.t.measure === "temperature" ? 12 : HALF_HOURLY.has(q.top.t.measure) ? 6 : 1) : 1, own = q.change && (q.change / 5) % step ? 1 : step;
    const size = q.top ? Math.max(own, { "5min": 1, "30min": 6, hour: 12, day: PER, one_a_day: 1 }[args.top_by || "5min"]) : 0, inHours = (i) => q.hours.some((h) => !h || h.inside(i));
    const blocks = q.top ? q.regs.map(() => ranking(q.top.n + TIES, q.top.high)) : null, ties = [];   // a few more than asked, to see which are as high as the last of them
    if (q.top) {
      const hourly = Array.from({ length: PER }, (_, i) => inHours(i)), high = q.top.high;
      await through(async (k) => { const st = storeAt(k); return Promise.all(q.regs.map(async (row) => ({ on: (await masks(st, pieces[k], row)).on, x: await st.get(q.top.t, row) }))); }, (p, rows) => rows.forEach(({ on, x: ranked1 }, r) => {
        const { v, top, under } = ranked1, by100 = scaled(ranked1);
        for (let d = 0; d < p.days; d++) {
          let best = NaN, at = -1;
          for (let j = 0; j < PER; j += size) {
            let n = 0, s = 0, u = 0, open = false;
            for (let i = j; i < j + size; i++) { const k = d * PER + i, x = v[k]; if (on[k] && x === x && hourly[i]) { n++; if (top && size > 1) { s += top[k]; u += under[k]; } else s += x; } else if (size > 1 && x !== x && hourly[i] && p.base[d * PER + i]) open = true; }
            if (!n) continue;
            if (open && dates[p.at + d] === now.date) { unfinished = true; continue; }
            const value = u ? (by100 * s) / u : s / n;
            if (args.top_by !== "one_a_day") blocks[r].offer(value, (p.at + d) * PER + j); else if (at < 0 || (high ? value > best : value < best)) { best = value; at = j; }
          }
          if (at >= 0) blocks[r].offer(best, (p.at + d) * PER + at);
        }
      }), q.cost <= KEEP);
      blocks.forEach((b, r) => { const all = b.best(), n = q.top.n, last = all[n - 1]; ties[r] = last ? all.slice(n).filter(([value]) => value === last[0]).length : 0; blocks[r] = all.slice(0, n).map(([value, a]) => ({ value, a, size, also: null })); });
    }

    // What each measure is called in the list: by its place, station or line as well, where two would share a name (price nsw, price vic).
    const namesOf = (series, row) => {
      const slug = (x) => String(x).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, ""), end = (s) => (s.kind === "change" ? `_change${changed(s)[1]}` : s.kind === "mw" || s.kind === "flow" ? "_mw" : s.kind === "share" ? "_share_pct" : "");
      const plainly = q.measures.map((t, m) => `${t.measure}${end(series[m])}`), twice = (list) => (x) => list.indexOf(x) !== list.lastIndexOf(x);
      const placed = plainly.map((x, m) => { const t = q.measures[m]; return twice(plainly)(x) ? `${t.measure}_${slug(LINE.includes(t.measure) ? `${t.link}${t.towards ? ` to ${t.towards}` : ""}` : PLANT.includes(t.measure) ? t.unit : `${t.region || row}${t.other ? ` ${t.other}` : ""}`)}${end(series[m])}` : x; });
      return placed.map((x, m) => (twice(placed)(x) && q.measures[m].of ? x.replace(/_share_pct$/, `_share_of_${q.measures[m].of}_pct`) : x));
    };
    // The intervals counted that are among those ranked.
    const ranked = (p, on, r) => { const out = new Uint8Array(on.length); for (const b of blocks[r]) { const a = b.a - p.at * PER; if (a >= 0 && a < on.length) out.set(on.subarray(a, a + size), a); } return out; };
    // What was asked, as it was read, for the answer.
    const scope = () => ({ from: `${dates[0]}${q.start ? ` ${clockOf(q.start * 5)}` : ""}`, to: q.to || (q.end < PER ? `${q.last} ${clockOf(q.end * 5)}` : q.last === now.date ? `${q.last} (so far)` : q.last), ...(q.when.length ? { counted_only_when: q.when.map(fullCondition) } : {}), ...(q.dayWhen.length ? { counted_only_days_when: q.dayWhen.map(fullCondition) } : {}),
      ...(which !== "all" ? { days_counted: which } : {}), ...(q.months ? { months_counted: [...q.months].map((m) => MONTHS[m - 1]).join(", ") } : {}), ...(q.change ? { figures_are: `the change over ${q.change} minutes` } : {}) });
    if (pairs) {
      const place = q.regs[0], xs = [], ys = [];
      let of = null;
      await through(async (k) => { const st = storeAt(k), [mask, two] = await Promise.all([masks(st, pieces[k], place), Promise.all(q.measures.map((t) => st.get(t, place)))]); return { on: mask.on, two }; }, (p, { on, two }) => {
        const keep = blocks ? ranked(p, on, 0) : on, [x, y] = two;
        of = of || two.map((s, k) => ({ measure: q.measures[k].measure, kind: s.kind === "change" && !["mw", "flow"].includes(s.was) ? s.was : s.kind, ...(s.region ? { region: s.region } : {}), ...(s.station ? { station: s.station, units: s.units } : {}), ...(s.link ? { interconnector: s.link, towards: s.towards } : {}), ...(s.less ? { less: s.less } : {}), ...(s.of ? { share_of: s.of } : {}) }));
        for (let a = 0; a < keep.length; a += dot) {
          let n = 0; const sum = [0, 0], under = [0, 0];
          for (let i = a; i < a + dot; i++) if (keep[i] && !Number.isNaN(x.v[i]) && !Number.isNaN(y.v[i]) && inHours(i % PER)) { n++; two.forEach((s, k) => { sum[k] += s.top ? s.top[i] : s.v[i]; under[k] += s.top ? s.under[i] : 1; }); }
          if (n) { const v = two.map((s, k) => ((s.kind === "share" ? 100 : 1) * sum[k]) / under[k]); xs.push(v[0]); ys.push(v[1]); }
        }
      }, false);
      if (!xs.length) wrong("Nothing on hand for that place and time, with both figures.");
      return { answer: { ...scope(), ...(ctx.weather.size ? { weather_credit: [...ctx.weather.values()][0].credit } : {}), ...(q.hours[0] ? { hours_of_day: q.hours.map((h) => h.said).join(", ") } : {}), a_point_for_each: { 1: "5 minutes", 12: "hour", [PER]: "day" }[dot], of, xs, ys } };
    }
    const narrowed = q.when.length > 0 || q.top !== null, early = q.first < FIVE_MINUTE_SETTLEMENT;
    // What's added up: for each place, measure and span of hours, its groups; and for each place its longest run.
    const sums = q.regs.map(() => q.measures.map(() => q.hours.map(() => new Map([["whole period", newGroup()]])))), about = q.regs.map(() => []), runs = q.regs.map(() => ({ now: 0, at: 0, best: 0, from: 0, count: 0, all: 0 }));
    const idx = new Uint32Array(PER);
    function tally(p, { on, could }, x, groups, h) {
      const { base } = p, { v, top, under } = x.s, zeros = x.s.kind === "share", all = groups.get("whole period"), start = p.at * PER;
      for (let d = 0; d < p.days; d++) {
        if (!p.want[d]) continue;
        const D = p.at + d, date = dates[D], g = p.label ? groupIn(groups, p.label[d]) : null, both = g ? [all, g] : [all];
        for (const y of both) { if (y.p0 < 0) y.p0 = D; y.p1 = D; }
        let kept = 0, any = false, none = 0, zero = 0;
        for (let from = 0; from < PER; from += inDay ? 12 : PER) {
          const first = kept, gaps = none; let some = false, tested = 0;
          for (let i = from, to = from + (inDay ? 12 : PER); i < to; i++) {
            const k = d * PER + i;
            if (!base[k] || (h && !h.inside(i))) continue;
            const z = v[k];
            if (z !== z) { if (zeros && under[k] <= 0 && top[k] === top[k]) zero++; else none++; continue; }
            some = true;
            if (could[k]) tested++;
            if (on[k]) idx[kept++] = k;
          }
          if (!some) continue;
          any = true; all.could += tested; if (g) g.could += tested;
          if (inDay) { const hour = groupIn(groups, `${by === "each_hour" ? `${date} ` : ""}${hourSaid(from / 12)}`); hour.could += tested; if (date === now.date && none > gaps) hour.open = true; if (kept > first) { take(hour, x, idx, first, kept, start); hour.days++; } }
        }
        if (kept) { take(all, x, idx, 0, kept, start); if (g) take(g, x, idx, 0, kept, start); }
        const open = date === now.date && none > 0;
        for (const y of both) {
          y.zero += zero; if (open) y.open = true;
          if (any) { if (y.d0 < 0) y.d0 = D; y.d1 = D; }
          if (y.d0 >= 0 && date < now.date) { y.later += none; if (any) { y.gone += y.later; y.later = 0; } }   // gaps before a later figure; today's still to come aren't gaps
          if (kept) y.days++;
          if (kept > y.most) { y.most = kept; y.mostDay = date; }
          if (args.at_least_hours_a_day != null && kept >= args.at_least_hours_a_day * 12) y.enough++;
        }
        if (x.other && kept && !Number.isNaN(x.other[d])) { let hi = -Infinity, s = 0, u = 0; for (let j = 0; j < kept; j++) { const k = idx[j], z = v[k]; if (top) { s += top[k]; u += under[k]; } else s += z; if (z > hi) hi = z; } for (const y of both) pair(y, x.other[d], hi, top ? (scaled(x.s) * s) / u : s / kept); }
        if (args.daily_hours != null && kept && open) unfinished = true;
        else if (args.daily_hours != null && kept) {
          let hi = -Infinity, lo = Infinity; const n = args.daily_hours;
          if (n > 0) {
            const hour = Array.from({ length: 24 }, () => [0, 0]);
            for (let j = 0; j < kept; j++) { const c = hour[Math.floor((idx[j] % PER) / 12)]; c[0]++; c[1] += v[idx[j]]; }
            const list1 = hour.filter((c) => c[0] === 12).map((c) => c[1] / 12).sort((a, b) => a - b);
            if (list1.length < 2 * n) continue;
            lo = list1.slice(0, n).reduce((a, b) => a + b, 0) / n; hi = list1.slice(-n).reduce((a, b) => a + b, 0) / n;
          } else for (let j = 0; j < kept; j++) { const z = v[idx[j]]; if (z > hi) hi = z; if (z < lo) lo = z; }
          for (const y of both) { y.gapDays++; y.gaps += hi - lo; y.gapHi += hi; y.gapLo += lo; if (!y.wide || hi - lo > y.wide[0]) y.wide = [hi - lo, date]; if (!y.narrow || hi - lo < y.narrow[0]) y.narrow = [hi - lo, date]; }
        }
      }
    }
    await through(async (k) => {
      const st = storeAt(k), p = pieces[k];
      return Promise.all(q.regs.map(async (row) => {
        const [mask, series, weight, match, other] = await Promise.all([masks(st, p, row), Promise.all(q.measures.map((t) => st.get(t, row))), q.weight ? st.level(q.weight, row) : null, q.match && !q.match.stat ? st.get(q.match.t, row) : null, q.match && q.match.stat ? st.level(q.match.t, row) : null]);
        // The NEM's price weighted by something is each state's own price times its own, added up; not the average price times the NEM's total.
        const nem = q.weight && series.some((s) => s.kind === "price" && s.region === said("nem")) ? await Promise.all(STATES.map(async (x) => { const [price, w] = await Promise.all([st.level({ measure: "price" }, x), st.level({ ...q.weight, region: x }, x)]); return [settled(price.v, p.first), w.v]; })) : null;
        return { mask, series, weight, match, other, nem };
      }));
    }, (p, rows) => rows.forEach(({ mask, series, weight, match, other, nem }, r) => {
      if (blocks) {
        const on = ranked(p, mask.on, r);
        for (const b of blocks[r].filter((x) => x.a >= p.at * PER && x.a < (p.at + p.days) * PER)) {
          const a = b.a - p.at * PER;
          const names = namesOf(series, q.regs[r]);
          b.also = Object.fromEntries(series.map((s, m) => { let n = 0, x = 0, u = 0; for (let i = a; i < a + size; i++) if (on[i] && !Number.isNaN(s.v[i])) { n++; x += s.top ? s.top[i] : s.v[i]; u += s.top ? s.under[i] : 1; } return [names[m], n ? (s.kind === "intensity" ? r3 : r2)((scaled(s) * x) / u) : null]; }));
        }
        mask = { on, could: mask.could };
      }
      // Day by day: the other measure's figure for each day, set beside each measure's own highest and average. Today isn't over, so it's left out.
      const others = other ? Array.from({ length: p.days }, (_, d) => (dates[p.at + d] < now.date ? dayFigure(other, d, q.match) : NaN)) : null;
      series.forEach((s, m) => {
        if (!about[r][m]) about[r][m] = { ...s, v: null, top: Boolean(s.top), under: null, raw: Boolean(s.raw) };
        const x = { s, weight: weight && weight.v, paid: weight && s.kind === "price" ? settled(s.v, p.first) : s.v, match: match && match.v, other: others };
        if (nem && s.kind === "price" && s.region === said("nem")) {
          x.weight = new Float64Array(s.v.length); x.paid = new Float64Array(s.v.length);
          for (let i = 0; i < s.v.length; i++) { let w = 0, value = 0; for (const [price, mw] of nem) { w += mw[i]; value += price[i] * mw[i]; } x.weight[i] = w; x.paid[i] = value / w; }
        }
        q.hours.forEach((h, j) => tally(p, mask, x, sums[r][m][j], h));
      });
      if (q.when.length && !q.top && !q.hours[0]) {
        const run1 = runs[r], { on } = mask;
        for (let i = 0; i < on.length; i++) { if (on[i]) { run1.all++; if (!run1.now) { run1.at = p.at * PER + i; run1.count++; } if (++run1.now > run1.best) { run1.best = run1.now; run1.from = run1.at; } } else run1.now = 0; }   // days not counted end a run too
      }
    }), false);
    for (const [name, any] of ctx.outputs) if (!any) wrong(`No 5-minute output on hand for ${name} in that time.`);

    // Nothing can be said of a time whose temperatures aren't in yet: "0 hours over 35 degrees" would be wrong.
    const degrees = (t) => t && t.measure === "temperature", oldest = [...ctx.weather].map(([, f]) => f.last_day).sort()[0];
    if ((q.measures.every(degrees) || (q.top && degrees(q.top.t)) || [...q.when, ...q.dayWhen].some((c) => degrees(c.left) || degrees(c.right))) && !(oldest >= q.first)) wrong(oldest ? `Temperatures run to ${oldest}, the newest day on hand: they come in about six days behind. Ask for days up to then.` : "Nothing on hand for that place and time: temperatures come in about six days behind.");
    const rows = [], whole = [], extras = [];
    q.regs.forEach((row, r) => {
      q.measures.forEach((t, m) => q.hours.forEach((h, j) => {
        const groups = sums[r][m][j], s = about[r][m], { weight, match } = { weight: q.weight, match: q.match && !q.match.stat };
        const who = { ...(s.region ? { region: s.region } : {}), ...(s.station ? { station: s.station, units: s.units } : {}), ...(s.link ? { interconnector: s.link, ...(s.towards ? { towards: s.towards } : { towards: "either way" }) } : {}), measure: t.measure, ...(s.counts ? { counts: s.counts } : {}), ...(s.net ? { net: s.net } : {}), ...(s.less ? { less: s.less } : {}), ...(s.apart ? { and: s.apart } : {}), ...(s.of ? { share_of: s.of } : {}), ...(SERVICES.has(t.measure) ? { prices_are: "$/MW for an hour of the service" } : {}) };
        const say = (period, g) => {
          const out = { ...who, period, ...(h ? { hours_of_day: h.said } : {}) }, p = s.kind;
          const count = { ...(narrowed || h || q.dayWhen.length || p === "at_limit" || g.n % PER ? { hours: r2(g.n / 12), intervals: g.n } : {}), days: g.days, ...(q.when.length && !q.top ? { share_of_time_pct: g.could ? r1((100 * g.n) / g.could) : null } : {}) };
          if (!g.n) return { ...out, hours: 0, intervals: 0, days: 0, ...(q.when.length ? { share_of_time_pct: g.could ? 0 : null } : {}) };
          const each = s.half ? 6 : s.hourly ? 12 : 1, when = (i) => stamp(i - (i % each) + each - 1), ends = (unit, r) => ({ [`highest_${unit}`]: r(g.hi), highest_at: when(g.hiAt), [`lowest_${unit}`]: r(g.lo), lowest_at: when(g.loAt) });
          // A price can be at its highest or lowest (the market's cap or floor, say) more than once: the times given are the first.
          const often = g.n > 1 && g.hi > g.lo ? { ...(g.hiN > 1 ? { intervals_at_highest: g.hiN } : {}), ...(g.loN > 1 ? { intervals_at_lowest: g.loN } : {}) } : {};
          if (p === "price" && s.region === said("nem")) Object.assign(out, { average_price: r2(g.sum / g.n), this_is: "the plain average of the five states' prices, not a price anyone paid; give region all for each state's own highs and lows" });
          else if (p === "price") Object.assign(out, { average_price: r2(g.sum / g.n), ...ends("price", r2), ...often, sum_of_prices: r2(g.sum), standard_deviation: r2(Math.sqrt(Math.max(0, g.sq / g.n - (g.sum / g.n) ** 2))) });
          else if (p === "service") Object.assign(out, { average_price: r2(g.sum / g.n), ...ends("price", r2), ...often });
          else if (p === "temperature") Object.assign(out, { average_temperature: r1(g.sum / g.n), ...ends("temperature", r1) });
          else if (p === "price_gap") Object.assign(out, { average_gap: r2(g.sum / g.n), hours_dearer: r2((s.raw ? g.pos : g.up) / 12), hours_cheaper: r2((s.raw ? g.neg : g.down) / 12), ...ends("gap", r2) });
          else if (p === "price_above_300") Object.assign(out, { cap_payout_average: r2(g.sum / g.n), cap_payout_total: r2(g.sum / 12), intervals_above_300: g.up, ...(early ? { settled: "up to 30 September 2021 each half hour's average price was what was paid, so that is what is set against $300" } : {}) });
          else if (p === "share") Object.assign(out, { share_pct: r1((100 * g.top) / g.under), energy_mwh: Math.round(g.top / 12), ...(s.of.endsWith("demand") && (g.zero || g.least < (0.1 * g.under) / g.n) ? { no_highest_or_lowest: `${s.of.replace("_", " ")} was close to zero or below it at times, and a share of that in one interval can be any size` } : ends("share_pct", r1)) });
          else if (p === "intensity") Object.assign(out, { tonnes_per_mwh: r3(g.top / g.under), tonnes: Math.round(g.top / 12), ...ends("tonnes_per_mwh", r3) });
          else if (p === "at_limit") Object.assign(out, { hours_at_limit: r2(g.sum / 12), ...(s.raw ? { [`hours_at_limit_towards_${s.ends[0]}`]: r2(g.pos / 12), [`hours_at_limit_towards_${s.ends[1]}`]: r2(g.neg / 12) } : {}), share_of_time_at_limit_pct: r1((100 * g.sum) / g.n), ...(g.sum ? {} : { not_counted: "times it carried nothing, even if AEMO had its limits at zero both ways (shut): power_flows gives the limits" }) });
          else if (p === "flow") Object.assign(out, { average_mw: r1(g.sum / g.n), energy_towards_mwh: Math.round(g.pos / 12), energy_away_mwh: Math.round(g.neg / 12), hours_towards: r2(g.up / 12), hours_away: r2(g.down / 12), ...ends("mw", r1) });
          else if (p === "change") {
            const [of, unit] = changed(s), r = unit === "_mw" || unit === "_pct_points" || of === "temperature_" ? r1 : unit ? r3 : r2;
            Object.assign(out, { [`average_${of}change${unit}`]: r(g.sum / g.n), [`biggest_${of}rise${unit}`]: r(g.hi), [`biggest_${of}rise_to`]: when(g.hiAt), [`biggest_${of}fall${unit}`]: r(g.lo), [`biggest_${of}fall_to`]: when(g.loAt) });
          }
          else Object.assign(out, { average_mw: r1(g.sum / g.n), energy_mwh: r1(g.sum / 12), ...ends("mw", r1) });
          if (weight && g.w) Object.assign(out, { weighted_average: r2(g.ws / g.w), weighted_by: q.weight.measure === "demand" ? "scheduled demand (the prices tool's weighted price uses AEMO's native demand, and differs by a few per cent)" : args.weighted_by, ...(p === "price" && early ? { settled: "up to 30 September 2021 each half hour's average price was what was paid, so that is what's weighted" } : {}), ...(p === "price" && s.region === said("nem") ? { weighted_how: "each state's price times its own, added up over the five states" } : {}), ...(p === "price" ? { weighted_as_pct_of_average: r1((100 * g.ws) / g.w / (g.sum / g.n)), value_dollars: Math.round(g.ws / 12) } : {}) });
          if (match && g.m > 2) { out.correlation = correlation(g.m, g.x, g.xx, g.y, g.yy, g.xy); out.correlated_with = args.compare_with; }
          if (q.match && q.match.stat) {
            const m = q.match, x = g.pairs || { n: 0 }, unit = { mw: "_mw", flow: "_mw", change: `_change${changed(s)[1]}`, share: "_share_pct", price: "_price", service: "_price", price_gap: "_gap" }[p] || "";
            out.day_by_day = { compared_with: `the day's ${m.stat} ${inFull({ ...m.t, region: m.t.region || (LINE.includes(m.t.measure) || PLANT.includes(m.t.measure) ? undefined : row) })}${m.hours ? `, ${m.hours.said}` : ""}`, days: x.n,
              ...(x.n > 2 ? { correlation_of_daily_highest: correlation(x.n, x.hi[0], x.hi[1], x.y, x.yy, x.hi[2]), correlation_of_daily_average: correlation(x.n, x.av[0], x.av[1], x.y, x.yy, x.av[2]) } : {}),
              ...(x.n && m.t.measure === "temperature" && period === "whole period" ? { by_temperature: [...x.bands].sort((a, b) => a[0] - b[0]).map(([low, [n, hi, av]]) => ({ [`${m.stat}_temperature`]: `${low} to under ${low + 5}`, days: n, [`average_of_daily_highest${unit}`]: r2(hi / n), [`average_of_daily_average${unit}`]: r2(av / n) })) } : {}) };
          }
          if (args.daily_hours != null && g.gapDays) Object.assign(out, { average_daily_high: r2(g.gapHi / g.gapDays), average_daily_low: r2(g.gapLo / g.gapDays), average_daily_gap: r2(g.gaps / g.gapDays), widest_gap: r2(g.wide[0]), widest_gap_on: g.wide[1], narrowest_gap: r2(g.narrow[0]), narrowest_gap_on: g.narrow[1] });
          Object.assign(out, count);
          if (period === "whole period" && !q.top) Object.assign(out, q.when.length ? { first_at: stamp(g.first), last_at: stamp(g.last) } : q.dayWhen.length ? { first_day: stamp(g.first).slice(0, 10), last_day: stamp(g.last).slice(0, 10) } : {});
          if (g.gone) out.missing = `${g.gone.toLocaleString("en-AU")} 5-minute interval${g.gone === 1 ? "" : "s"} in this time ${g.gone === 1 ? "has" : "have"} no figure, and ${g.gone === 1 ? "is" : "are"} left out`;
          if (g.zero) out.left_out = `${g.zero.toLocaleString("en-AU")} 5-minute interval${g.zero === 1 ? "" : "s"} when ${s.of.replace("_", " ")} was zero or below: nothing can be a share of that`;
          if ((which === "all" || q.months) && g.d0 >= 0 && ((which === "all" && (g.d0 > g.p0 || g.d1 < g.p1)) || (by !== "none" && by !== "day" && !short(period, dates[g.p0], dates[g.p1], wanted)))) out.part_of_period = `${dates[g.d0]} to ${dates[g.d1]} only`;
          if (q.when.length && !q.top) Object.assign(out, { most_hours_in_a_day: r2(g.most / 12), most_hours_on: g.mostDay });
          if (args.at_least_hours_a_day != null) out.days_with_at_least_those_hours = g.enough;
          return out;
        };
        const mine = [...groups].filter(([k]) => k !== "whole period" || by === "none").map(([k, g]) => ({ r: say(k, g), open: g.open && (by === "day" || by === "each_hour"), v: g.n ? (s.top ? g.top / g.under : g.sum / g.n) : null }));
        rows.push(...mine);
        if (by !== "none") whole.push(say("whole period", groups.get("whole period")));
        // The middle day, for each figure on its own: the day with the middle average isn't always the one with the middle low.
        const days = by === "day" && !q.top ? mine.filter((x) => x.v !== null && !x.open).map((x) => x.r) : [], figure = (k) => days.every((x) => typeof x[k] === "number");
        if (days.length > 2) whole[whole.length - 1].medians_of_the_days = Object.fromEntries(Object.keys(days[0]).filter((k) => /^(average|highest|lowest|energy)_/.test(k) && figure(k)).map((k) => { const l = days.map((x) => x[k]).sort((a, b) => a - b), h = l.length >> 1; return [k, l.length % 2 ? l[h] : r2((l[h - 1] + l[h]) / 2)]; }));
      }));
      if (runs[r].best) extras.push({ ...(about[r][0].region ? { region: about[r][0].region } : {}), longest_run_hours: r2(runs[r].best / 12), from: `${dates[Math.floor(runs[r].from / PER)]} ${clockOf((runs[r].from % PER) * 5)}`, to: stamp(runs[r].from + runs[r].best - 1), separate_runs: runs[r].count, average_run_hours: r2(runs[r].all / runs[r].count / 12) });
      if (blocks) extras.push({ ...(row ? { region: said(row) } : {}), top: q.top.said, ...(ties[r] ? { as_high_or_low_but_not_listed: ties[r] === TIES ? `${TIES} or more` : ties[r] } : {}), ...(size === own && own > 1 ? { ranked: own === 12 ? "hours, as temperatures are hourly" : `half hours, as AEMO gives ${q.top.t.measure === "rooftop" ? "rooftop solar" : plain(q.top.t)} for each` } : {}), listed: blocks[r].slice(0, MOST_LISTED).map((b) => ({ interval_ending: stamp(b.a + b.size - 1), value: (q.top.t.measure === "emissions_intensity" ? r3 : r2)(b.value), ...b.also })) });
    });
    let out = rows;
    if (args.sort && rows.some((x) => x.open)) unfinished = true;
    if (args.sort) out = [...rows].filter((x) => x.v !== null && !x.open).sort((a, b) => (args.sort === "highest" ? b.v - a.v : a.v - b.v));
    // Days (or hours) that didn't meet the conditions have nothing to show: where there are too many rows, those go first.
    const empty = (q.when.length || q.dayWhen.length) && out.length > MOST_ROWS && !args.limit ? out.filter((x) => x.v === null).length : 0;
    if (empty && empty < out.length) out = out.filter((x) => x.v !== null);
    const total = out.length;
    if (args.limit) out = out.slice(0, args.limit);
    if (out.length > MOST_ROWS) wrong(`That is ${out.length} rows; an answer holds ${MOST_ROWS}. Group by something longer, or give sort and limit (such as sort: highest, limit: 10)${by === "day" ? ": whole_period, with each state's median day, covers every day either way" : ""}.`);
    if (rows.every((x) => x.v === null)) {
      const roof = q.last < ROOFTOP_FROM && q.terms.find((t) => HAS_ROOFTOP.has(t.measure) || t.of === "underlying_demand");
      if (roof) wrong(`AEMO's rooftop solar estimates begin on 1 August 2016, so there is no figure before then for ${plain(roof)}${roof.measure === "rooftop" ? "" : ", which has rooftop solar in it"}. Hydro, wind, solar (farms) and wind_and_solar go back to November 2010.`);
      if (!narrowed && !q.dayWhen.length) wrong(q.measures.some((t) => t.measure === "operational_demand") ? `Operational demand is on hand from August 2024 to ${ctx.published && ctx.published < q.first ? ctx.published : "the newest month AEMO has published"}, so there is none for that time. demand, AEMO's scheduled demand, has the days since, but isn't the same figure.`
        : q.last >= now.date && q.measures.some((t) => t.of === "generation" || /rooftop|all_solar|renewables|emissions/.test(t.measure)) ? "Nothing on hand for that time yet: AEMO's rooftop solar estimate comes in up to an hour behind the rest, and shares of generation need it. Ask for times up to about an hour ago, or for a fuel's output in MW, which is up to date." : "Nothing on hand for that place and time.");
    }
    const longest = extras.filter((x) => x.longest_run_hours !== undefined), tops = extras.filter((x) => x.top);
    const weather = [...ctx.weather], runTo = weather.map(([, f]) => f.last_day).sort()[0];
    // What a reader has to know of the figures, where it bears on them.
    const has = (f) => q.terms.some(f), notes = {};
    if (q.first < ROOFTOP_FROM) {
      const without = has((t) => t.measure === "generation" || t.of === "generation" || t.of === "supply"), none = q.terms.find((t) => HAS_ROOFTOP.has(t.measure) || t.of === "underlying_demand");
      if (without || none) notes.note_on_rooftop = `AEMO's rooftop solar estimates begin on 1 August 2016: before then ${[without && "generation, and shares of it, leave rooftop solar out", none && `there is no figure for ${plain(none)}, so none of that time is counted where it's needed`].filter(Boolean).join("; and ")}.`;
    }
    if (early && !q.change && has((t) => t.measure === "price")) notes.note_on_half_hours = "These are the 5-minute prices. Until 1 October 2021 what was paid was the average of each half hour's six, so for those years highs, lows and hours above or below a price differ from figures worked out from half-hour prices.";
    if (q.measures.some((t) => t.of === "demand" && HAS_ROOFTOP.has(t.measure))) notes.note_on_demand = "demand leaves out what rooftop solar supplied, and this measure has rooftop solar in it, so the share is overstated: for a like-for-like share ask for a share of underlying demand, which adds rooftop solar back.";
    if (q.first < ONE_SECOND_FROM && q.services.some((x) => x.endsWith("_1_second"))) notes.note_on_1_second = "The 1 second services' prices are on hand from 1 August 2024: nothing before then is counted.";
    if (unfinished) notes.left_out = `today, ${now.date}, which isn't over: part of a day isn't ranked or averaged with whole ones`;
    return {
      answer: { ...scope(), ...notes,
        ...(weather.length ? { cities: Object.fromEntries(weather.map(([r, f]) => [said(r), f.place])), ...(runTo < q.last ? { temperatures_run_to: runTo } : {}), weather_source: weather[0][1].source, weather_credit: weather[0][1].credit } : {}), group_by: by, rows: out.map((x) => x.r), ...(empty && empty < rows.length ? { rows_with_nothing_counted: `${empty.toLocaleString("en-AU")} more, left out: none of their time met the conditions, or has figures` } : {}), ...(total > out.length ? { rows_in_all: total } : {}), ...(whole.length ? { whole_period: whole } : {}), ...(longest.length ? { longest_runs: longest } : {}), ...(tops.length ? { top: tops } : {}) },
      definitions: { ...DEFS, measure: [...new Set(q.measures.map((t) => t.measure))].filter((m) => MEANS[m]).map((m) => `${m}: ${MEANS[m]}`).join("; ") || "what was worked out" }, page: `${SITE_URL}/prices`,
      ...(weather.length ? { note: `This shows what happened, not why. On the temperatures: ${weather[0][1].note}` } : {}),
    };
  }
  // What each measure is; an answer gives those asked for.
  const MEANS = { price: "the wholesale spot price, set every 5 minutes, $/MWh, before GST", demand: "AEMO's scheduled demand, which leaves out what rooftop solar supplied", residual_demand: "scheduled demand less wind and solar farms' output", underlying_demand: "scheduled demand with rooftop solar added back",
    operational_demand: "AEMO's operational demand, the one its record lows and highs are in: what all the grid's generators sent out, rooftop solar not counted, so it is below zero when rooftop solar makes more than the whole state is using; half-hour averages, from August 2024 to the newest month AEMO has published", net_imports: "what came in from all the states next door, less what went out",
    charging: "what batteries used to charge and pumped hydro used to pump, together: battery_charging is batteries alone", battery_charging: "what batteries used to charge, pumped hydro's pumps left out", battery: "what batteries sent out", rooftop: "AEMO's estimate of rooftop solar, for each half hour", solar: "solar farms' output", wind: "wind farms' output",
    generation: "every fuel's output, batteries selling and rooftop solar included", renewables: "hydro, wind and solar farms and rooftop solar", all_solar: "solar farms and rooftop solar", wind_solar_and_rooftop: "wind and solar farms and rooftop solar", wind_curtailed: "wind farm output held back, an estimate", solar_curtailed: "solar farm output held back, an estimate",
    wind_capacity: "wind farms' registered MW", solar_capacity: "solar farms' registered MW", emissions_intensity: "estimated tonnes of CO2-e from power stations for each MWh sent out", price_gap: "the first state's price less the second's, $/MWh", price_gap_either_way: "how far apart the two states' prices were, $/MWh", price_above_300: "how far the price was above $300, or nought: what a $300 cap paid",
    flow: "power over the interconnector named, or over all the lines between two states added up", at_limit: "whether an interconnector carried within 1 MW of the most AEMO's dispatch allowed", output: "a unit's or station's measured output, read at the start of each 5 minutes; a battery's is below zero while it charges, and pumped hydro's while it pumps", sold: "what a battery or station sent out", charged: "what a battery used to charge, or a pumped hydro station to pump",
    temperature: "the temperature in or near the state's capital at the end of each hour, a weather model's estimate" };
  const DEFS = {
    rows: "a row for each place, measure, span of hours and group; days run midnight to midnight, NEM time", hours_of_day: "only these hours of each day, NEM time: 16:00-19:00 is the 5-minute intervals ending 16:05 to 19:00", average_price: "the plain average of the 5-minute prices counted, $/MWh, before GST; for the NEM, the plain average of the five states' prices, as the prices tool gives it",
    sum_of_prices: "the 5-minute prices added up, $/MWh: over the last 7 days (2,016 prices), the cumulative price that is set against the cumulative price threshold", standard_deviation: "how far the prices spread around their average, $/MWh",
    average_mw: "the average over the intervals counted, MW", energy_mwh: "MWh: MW over a twelfth of an hour for each interval", share_of: "what the share is a share of", share_pct: "its energy as a percentage of all generation's (batteries selling and rooftop solar included), or of what share_of says; intervals without a rooftop solar figure are left out", no_highest_or_lowest: "why the highest and lowest share aren't given",
    hours: "hours that met the conditions: intervals counted, divided by 12", intervals: "5-minute intervals counted", days: "days with at least one interval counted", missing: "5-minute intervals with no figure in AEMO's records, up to yesterday: totals leave them out", left_out: "what isn't counted, and why", counts: "what the top of the share is", settled: "how prices counted before the market settled every 5 minutes", share_of_time_pct: "those intervals as a percentage of all in the same time and hours",
    highest_at: "the end of the 5-minute interval (for rooftop solar and operational demand, of the half hour)", lowest_at: "the same, for the lowest", weighted_average: "the average weighted by what weighted_by names: for a price weighted by a fuel's or station's output, the price it received", weighted_by: "what each interval counts in proportion to", weighted_how: "how the NEM's price is weighted", weighted_as_pct_of_average: "the weighted average as a percentage of the plain one", value_dollars: "price times output, added up, $: an estimate that leaves out contracts, loss factors and fees",
    as_high_or_low_but_not_listed: "how many more came level with the last one listed", intervals_at_highest: "5-minute intervals the price was at its highest, where more than one: highest_at is the first", intervals_at_lowest: "the same for its lowest", cap_payout_average: "how far prices were above $300, averaged over every interval, $/MWh: what a $300 cap paid", cap_payout_total: "the same added up, $ for each MW of cap", intervals_above_300: "5-minute intervals it paid in", less: "the state whose price is taken off", and: "the other state", average_gap: "the average of the gap over the intervals counted, $/MWh", hours_dearer: "hours the first state's price was the higher", hours_cheaper: "hours it was the lower",
    average_daily_gap: "each day's highest less its lowest (5-minute figures, or the averages of its daily_hours dearest and cheapest clock hours), averaged over the days", average_daily_high: "those highs, averaged over the days", average_daily_low: "those lows, averaged over the days", widest_gap: "the biggest of the days' gaps", widest_gap_on: "its day", narrowest_gap: "the smallest", narrowest_gap_on: "its day",
    interconnector: "the line, or all the lines between the two states", towards: "the state that counts as above zero", energy_towards_mwh: "energy that flowed towards the state named in towards", energy_away_mwh: "energy that flowed the other way", hours_towards: "hours it flowed towards that state", hours_away: "hours it flowed the other way", hours_at_limit: "hours with flow within 1 MW of the most AEMO's dispatch allowed; times it carried nothing aren't counted", share_of_time_at_limit_pct: "those as a percentage of all the hours counted", not_counted: "what hours_at_limit leaves out", tonnes_per_mwh: "estimated tonnes of CO2-e from power stations for each MWh sent out, rooftop solar not counted", tonnes: "estimated tonnes of CO2-e",
    longest_runs: "for each place, how long the conditions held without a break; a day that isn't counted ends a run", net: "what the output is after", ranked: "what was ranked, where it isn't each 5 minutes", longest_run_hours: "the longest unbroken stretch that met the conditions", separate_runs: "how many separate stretches met them: a plant's starts, where the condition is that its output was above a few MW", average_run_hours: "their average length", most_hours_in_a_day: "the most hours of one day that met the conditions", most_hours_on: "that day", days_with_at_least_those_hours: "days that met them for at least at_least_hours_a_day",
    part_of_period: "the figures cover only these days of the period: the rest aren't on hand, or haven't happened yet", correlation: "from -1 to 1, interval by interval; it doesn't show that one caused the other", correlated_with: "what the measure is compared with", counted_only_when: "the conditions an interval had to meet, in full", counted_only_days_when: "the conditions a day had to meet, in full", days_counted: "the days of the week counted, public holidays among them", months_counted: "the months counted, of every year",
    figures_are: "what each figure is, where it isn't the level", rows_in_all: "rows before limit was applied", rows_with_nothing_counted: "how many days or hours have no row", first_at: "the end of the first 5-minute interval of the period that met the conditions, NEM time", last_at: "the same, for the last", first_day: "the first day of the period that met the conditions", last_day: "the last", whole_period: "the same figures for the whole time asked", medians_of_the_days: "each figure's median over the days: half the days were higher and half lower; a day not yet over isn't counted", top: "the intervals (or hours, or days) ranked, and the first of them", listed: "best first; every measure's figure at each", interval_ending: "the end of the interval, hour or day", value: "the figure it was ranked by",
    prices_are: "the unit of a frequency service's prices: $ for each MW of the service, for an hour, as AEMO's dispatch set it for the state, before GST", average_temperature: "the average of the hourly temperatures counted, degrees Celsius, each standing for the hour it ends", cities: "the place in or near each state's capital that the temperatures are for",
    temperatures_run_to: "the newest day with temperatures, which come in about six days behind: days since aren't counted wherever a temperature is needed", weather_source: "the weather model the temperatures come from", weather_credit: "the credit to give with the temperatures",
    day_by_day: "each day's figures beside the same day's figure of compared_with: how many days have both (today isn't over, so it's left out), and how closely they move together", compared_with: "the day's figure of the other measure", correlation_of_daily_highest: "the correlation, from -1 to 1, between each day's highest figure of the measure (for demand, the day's peak) and compared_with; it doesn't show that one caused the other",
    correlation_of_daily_average: "the same for each day's average", by_temperature: "the days grouped by that temperature, in steps of 5 degrees Celsius, with the averages of their highest and of their average figures",
    ...Object.fromEntries(["", "_mw", "_share_pct", "_price", "_gap"].flatMap((u) => ["highest", "average"].map((x) => [`average_of_daily_${x}${u}`, `the days' ${x} figures, averaged`]))),
    ...Object.fromEntries(STATES.map((r) => [`hours_at_limit_towards_${r}`, `those with power flowing to ${REGIONS[r]}`])),
    ...Object.fromEntries([["price", "$/MWh"], ["gap", "$/MWh"], ["mw", "MW"], ["share_pct", "%"], ["tonnes_per_mwh", "tonnes for each MWh"], ["temperature", "degrees Celsius"]].flatMap(([k, unit]) => ["highest", "lowest"].map((x) => [`${x}_${k}`, `the ${x} figure counted, ${k === "price" ? "$/MWh (or as prices_are says)" : unit}`]))),
    ...Object.fromEntries(Object.entries({ "/_mw": "MW", "/_pct_points": "percentage points", "/_tonnes_per_mwh": "tonnes for each MWh", "price_/": "$/MWh (or as prices_are says)", "gap_/": "$/MWh", "temperature_/": "degrees Celsius" }).flatMap(([k, unit]) => { const [of, u] = k.split("/"); return [[`average_${of}change${u}`, `the average change, ${unit}`], ...["rise", "fall"].flatMap((x) => [[`biggest_${of}${x}${u}`, `the biggest ${x} over that many minutes, ${unit}`], [`biggest_${of}${x}_to`, "the end of that time"]])]; })),
  };

  inside("interval_pairs", "interval_stats", (env, args, seen) => run(env, args, seen, true));
  tool("interval_stats", "Averages, totals and counts over any hours and days",
    "Works out averages, totals, highs, lows, counts and shares from every 5-minute interval, so no rows need adding up. Use it when a question picks out hours of the day (evening, midday, overnight), "
    + "weekdays or weekends, one season, or only the times something else was true (price below zero, coal above 70% of generation, wind < 10% of demand, QNI flowing north; how many separate times, and for how long), and for averages by hour, month, quarter, season or year, "
    + "the N highest or lowest intervals or days, the gap between each day's dearest and cheapest hours, what a fuel or station was paid on average in those hours, the longest run of something, when something first happened, or how closely daily peaks follow the temperature. From November 2010 to a few minutes ago. "
    + "Example, Queensland's evening price by month: measure price, region qld, from 2026-01, to 2026-12, hours 17:00-20:00, group_by month. "
    + "Example, hours below zero in each state last summer: measure price, region all, from 2025-12, to 2026-02, only_when price < 0.",
    { measure: { type: "string", description: `What to work out, up to eight separated by commas: ${MEASURES.filter((m) => !SERVICES.has(m)).join(", ")}; or a frequency service's price, $/MW: raise_ or lower_ and 1_second, 6_second, 60_second, 5_minute or regulation (raise_6_second). A fuel can be given as a share of generation or demand (coal share, or battery share of demand), or of supply, which adds what came in from other states (net_imports share of supply): use that, not two totals. wind and solar are farms; rooftop is rooftop solar; renewables is hydro, wind, solar and rooftop; generation is every fuel, with rooftop solar already in it; net_imports is from all the states next door together; for one of them use flow with both states (flow vic-sa is what went from Victoria to South Australia, flow vic-sa share of demand how much of South Australia's demand that was); charging has pumped hydro's pumps in it, battery_charging doesn't; residual_demand is demand less wind and solar farms; price_gap is one state's price less another's, below zero when it's the cheaper (price_gap sa vic), and price_gap_either_way how far apart they were; price_above_300 is what a $300 cap paid; wind_capacity and solar_capacity are the farms' registered MW, to compare with (wind < 15% of wind_capacity); output is a station's or unit's, and for a battery sold and charged; temperature is hourly, in the state's capital.` },
      from: { type: "string", description: "The start: a year (YYYY), month (YYYY-MM), day (YYYY-MM-DD) or time (YYYY-MM-DD HH:MM), NEM time." },
      to: { type: "string", description: "Optional: the end, inclusive, the same way. Defaults to the end of the year, month or day in from, or to now if from is a time." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas, vic or nem (the five together), several separated by commas, or all for a row for each state. Defaults to each state for prices and the NEM for the rest." },
      hours: { type: "string", description: "Optional: only these hours of the day, NEM time, such as 16:00-19:00. Several spans separated by commas give a row each, to compare them." },
      days: { type: "string", enum: ["all", "weekdays", "weekends", ...NAMED], description: "Optional: only weekdays, weekends or one day of the week. Defaults to all days." },
      months: { type: "string", description: "Optional: only these months, in every year asked, such as 12,1,2 for summers." },
      only_when: { type: "string", description: "Optional: count only the intervals when this held, such as: price < 0; price sa > 300; raise_regulation sa > 300; flow qni towards qld > 0; coal share nem > 70; rooftop > coal; basslink at limit. Join several with and. Without a state it means the row's own. first_at and last_at are then the first and last time it held, so from an early year they date when something first happened." },
      only_days_when: { type: "string", description: "Optional: count only the days when this held, starting with highest, lowest, average, total or spread, with hours if needed, such as: average rooftop vic 11:00-13:00 > 3000; spread price > 100; highest temperature nsw > 35. Join several with and." },
      group_by: { type: "string", enum: GROUPS, description: "Optional: a row for each of these. hour gives an average day; each_hour is one hour after another; week is Monday to Sunday; day also gives the days' medians, in whole_period. Defaults to none, one figure for the whole time." },
      top: { type: "string", description: "Optional: only the highest or lowest intervals, such as: 20 highest price nsw; 10 lowest wind nem. They are listed, with every measure asked at each." },
      top_by: { type: "string", enum: ["5min", "30min", "hour", "day", "one_a_day"], description: "Optional, with top: what is ranked, by its average. one_a_day ranks days by their one highest (or lowest) 5 minutes, and counts only those: for the 20 highest-demand evenings, say. Defaults to 5min." },
      weighted_by: { type: "string", description: "Optional: also average a price weighted by this, such as demand, wind, solar, output Stockyard Hill, or charged Hornsdale (a battery is found first): for output, the price received, and as a percentage of the plain average." },
      daily_hours: { type: "integer", description: "Optional: also average the gap within each day. 0: the day's highest 5-minute figure less its lowest. 1 to 12: the average of its N dearest clock hours less that of its N cheapest." },
      at_least_hours_a_day: { type: "integer", description: "Optional, with only_when: also count the days when it held for at least this many hours." },
      change_over_minutes: { type: "integer", description: "Optional: work on the change over this many minutes instead of the level, for ramps and sudden drops (30 or more with rooftop solar in it, which AEMO gives each half hour): with measure all_solar and 30, biggest_fall_mw is the biggest half-hour fall. With top, such as 1 lowest all_solar, every measure asked is given as its change at the same time." },
      unit: { type: "string", description: "Optional, for output, sold and charged: a unit code or a station's name." },
      link: { type: "string", description: "Optional, for flow and at_limit: QNI, Terranora, Basslink, Heywood, Murraylink, VNI or EnergyConnect; or for flow two states, such as vic-sa, for all the lines between them added up." },
      towards: { type: "string", description: "Optional, with link: the state that counts as above zero." },
      other_region: { type: "string", description: "Optional, for price_gap: the state whose price is taken off." },
      compare_with: { type: "string", description: "Optional: also give the correlation with this, interval by interval, such as wind vic. Start it with highest, lowest or average to go day by day: with measure demand, highest temperature nsw sets each day's peak and average demand beside its highest temperature." },
      sort: { type: "string", enum: ["highest", "lowest"], description: "Optional: rows in order of their average, highest or lowest first." },
      limit: { type: "integer", description: "Optional: only the first this many rows." } },
    ["measure", "from"], (env, args, seen) => run(env, args, seen));
}
