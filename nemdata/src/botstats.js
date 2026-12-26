// A chart of anything interval_stats works out (src/more/interval_stats.js), for replies on X: bars or lines, a mark for each
// row, or a scatter of one measure against another. As in botchart.js, the model says what to draw and never gives a number.
import { BACK, LOAD, edgeOf, hasPumps, linkColour, measureColour, plainFor, textured, unitColour } from "./botcolours.js";
import { BLUE, BOX, FAR, GREY, H, LINES, REGIONS, T, W, along, f1, frame, lineOf, pair, room, rules, sheet, ticks, twoScales, twoSided } from "./botchart.js";
import { splitOffers, withOffers } from "./botoffers.js";
import { MONTHS, STATES, asObject, capital, clock, figure, headOf, hoursSaid, placesFor, plant, spanSaid, titleOf, unitOf, widthOf, words, wrap } from "./botlabels.js";

export const STATS_CHART = { type: "function", function: { name: "chart_stats",
  description: "Draw a chart of what interval_stats works out, attached to your reply as a picture: for any measure, share, power station, condition or hours of the day; or a scatter of one measure against another. Give the inputs you'd give interval_stats (use group_by for what goes along the bottom: hour for an average day, each_hour for hours one after another, day, week, month, quarter, year), and which figure to plot. A line or colour for each region, measure or span of hours, six at most; two measures with different units (price and demand, or coal's output and the price) share one chart with a scale on each side, the first measure's on the left. One more measure than interval_stats has: coal_available (or gas_, hydro_, battery_, wind_ or solar_available), the capacity those units offered, which is MAXAVAIL in their bids added up, by month, quarter or year from July 2009, for a state or the NEM. Its answer has the figures too, so you needn't call interval_stats as well. Then call send_reply with one short sentence that gives the main figure.",
  parameters: { type: "object", required: ["inputs", "kind"], properties: {
    inputs: { type: "object", description: "interval_stats inputs, such as {\"measure\": \"coal share\", \"region\": \"nem\", \"from\": \"2015\", \"to\": \"2026\", \"group_by\": \"year\"}. For a scatter: two measures and one state, such as {\"measure\": \"residual_demand, price\", \"region\": \"nsw\", \"from\": \"2026-07\", \"to\": \"2026-09\", \"days\": \"weekdays\", \"group_by\": \"each_hour\"}: the first goes along the bottom, with a dot for each hour, each day (group_by day) or each 5 minutes (no group_by)." },
    kind: { type: "string", enum: ["bars", "lines", "scatter", "duration"], description: "bars for up to about 40 things to compare; lines for something over time or through the day; scatter for one measure against another; duration for a duration curve (one measure, such as price or demand, highest to lowest, against the share of the time), a line for each state." },
    against: { type: "object", description: "Optional: a second time to set beside the first, such as last December beside this one: {\"from\": \"2025-12\", \"to\": \"2025-12\"}. Goes with group_by hour, day_of_week, weekday_or_weekend, month, quarter or none, each time within one year.", properties: { from: { type: "string" }, to: { type: "string" } } },
    plot: { type: "string", description: "Optional: the figure to plot, as the rows name it, such as average_price, hours, share_of_time_pct, energy_mwh, average_daily_gap. Defaults to the average, or the share." },
    separate: { type: "boolean", description: "true only when the post asks for two measures on two charts, one above the other." },
    mark_stops: { type: "string", description: "Puts a dot on the line at each sudden stop (trip) of a coal unit, from sudden_stops: whose, as qld, nsw, vic, sa or all, or part of a station's name. With group_by each_hour, day, week, month, quarter or year. It has coal units only: say so if the post asks about every generator." },
    years_apart: { type: "boolean", description: "true for each year as a line of its own, January to December along the bottom, to compare years: up to 20 of them, with group_by month, one measure and one state (or the NEM)." },
    title: { type: "string", description: "A plain title of up to 60 characters, without figures, such as: South Australia: hours below zero, by month." } } } } };

export const MAIN = ["average_price", "share_pct", "average_gap", "tonnes_per_mwh", "hours_at_limit", "average_mw", "average_change_mw", "average_price_change", "average_gap_change", "average_change_pct_points", "average_change_tonnes_per_mwh", "average_temperature_change", "cap_payout_average", "average_temperature", "hours"];
const REGION = Object.fromEntries(Object.entries(REGIONS).map(([k, v]) => [v, k]));
// ---- Colours ----
// The fuel of each unit or station in some rows, from the search tool, by the first unit's code. A station with pumps goes by what generates.
async function fuelsOf(rows, call) {
  const each = [...new Map(rows.filter((x) => x.units).map((x) => [x.units[0], x])).values()].slice(0, 8);
  return new Map(await Promise.all(each.map(async (x) => {
    try { const r = await call("search", { query: x.units.length > 1 && x.station ? x.station : x.units[0] }), b = (r && r.structuredContent) || JSON.parse(r.content[0].text), mine = b.answer.units.filter((u) => x.units.includes(u.unit)); return [x.units[0], mine.find((u) => u.kind !== "load") || mine[0]]; } catch { return [x.units[0], null]; }
  })));
}
// A row's own colour, as { up, down (below zero, where it's another) }: its interconnector's, its station's fuel, or its fuel. Null for a price and the like.
const ownColour = (x, fuels) => { const c = x.interconnector ? linkColour(x.interconnector) : x.units ? null : measureColour(x.measure, x.region); return x.units ? unitColour(x.measure, fuels.get(x.units[0])) : c ? { up: c } : null; };
// What a fuel's figures have in them that its colour doesn't say.
const holds = (rows) => [...(rows.some((x) => x.measure === "hydro" && hasPumps(REGION[x.region])) ? ["Hydro includes pumped hydro's output"] : []), ...(rows.some((x) => x.measure === "coal" && x.region === REGIONS.nem) ? ["Coal is black and brown together"] : [])];
// Charging in the tool's figures is batteries charging and pumped hydro pumping together. A picture has them apart: batteries' is a
// measure of its own, and what is left is the pumps'.
const PUMPED = new Set(["average_mw", "energy_mwh"]);
async function apartCharging(a, inputs, get) {
  const isIt = (x) => x.measure === "charging" && !x.share_of, key = (x) => [x.region, x.period, x.hours_of_day].join("|");
  if (!a || !a.rows.some(isIt)) return a;
  const other = await get({ ...inputs, measure: String(inputs.measure).replace(/(^|,\s*)charging\b/gi, "$1battery_charging") }), own = new Map(((other.answer && other.answer.rows) || []).filter((x) => x.measure === "battery_charging").map((x) => [key(x), x]));
  return { ...a, rows: a.rows.flatMap((x) => { const mine = isIt(x) && own.get(key(x)); return !mine ? [x] : !hasPumps(REGION[x.region]) ? [mine] : [mine, { ...Object.fromEntries(Object.entries(x).filter(([k]) => ["region", "period", "hours_of_day", "days", "part_of_period"].includes(k))), measure: "pumping", ...Object.fromEntries([...PUMPED].filter((k) => typeof x[k] === "number" && typeof mine[k] === "number").map((k) => [k, Math.max(0, Math.round((x[k] - mine[k]) * 10) / 10)])) }]; }) };
}
// A frequency service is priced for each MW of it, for an hour; energy for each MWh.
const SERVICE = /^(raise|lower)_/;
const axisUnit = (field, measure = "") => { const [unit, dollars] = unitOf(field); return [SERVICE.test(measure) && unit === "$/MWh" ? "$/MW" : unit || (/^(hours|longest|most_hours)/.test(field) ? "hours" : /^days/.test(field) ? "days" : /^intervals/.test(field) ? "intervals" : ""), dollars]; };
const short = (p) => {
  let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):00)?/.exec(p))) return m[4] ? `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)} ${clock(Number(m[4]) * 60)}` : `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)}`;
  if ((m = /^(\d{4})-(\d{2})$/.exec(p))) return `${MONTHS[m[2] - 1].slice(0, 3)} ${m[1]}`;
  if ((m = /^(\d{2}):00-\d{2}:00$/.exec(p))) return clock(Number(m[1]) * 60);
  if ((m = /^(\d{4}) (Q\d)$/.exec(p))) return `${m[2]} ${m[1]}`;
  if ((m = /^week from (\d{4})-(\d{2})-(\d{2})$/.exec(p))) return `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)} ${m[1]}`;
  return p.replace(/^financial year /, "").replace(/^(\w)(\w+) (\d{4})/, (a, b, c, d) => `${b.toUpperCase()}${c} ${d}`);
};
export const inDollars = (condition) => condition.replace(/^((?:the day's \w+ )?price\b.* (?:below|above|equal to) )(-?)(\d[\d.]*)$/, "$1$2$$$3");
// A span that ends later today runs only to the newest figures: its rows by the hour say when that is, else the time now.
export function runsTo(a, now) {
  const nem = now ? new Date(Math.floor((now + 10 * 3600e3) / 3e5) * 3e5).toISOString().slice(0, 16).replace("T", " ") : "", today = nem.slice(0, 10), to = String(a.to || "");
  if (!nem || to.slice(0, 10) !== today || (/ \d\d:\d\d$/.test(to) && to <= nem)) return null;
  const ends = (a.rows || []).flatMap((x) => { const m = /^(\d{4}-\d{2}-\d{2}) (\d{2}):00-/.exec(x.period || ""); return m && m[1] === today && x.intervals && x.intervals <= 12 ? [m[2] * 60 + 5 * x.intervals] : []; }), last = Math.max(...ends);
  return `${today} ${ends.length ? `${String(Math.floor(last / 60)).padStart(2, "0")}:${String(last % 60).padStart(2, "0")}` : nem.slice(11)}`;
}
// The dates and hours of a picture: hours that are only the span's own ends aren't said twice, and ones that aren't over yet stop at the newest.
function whenOf(a, hours, now) {
  const end = runsTo(a, now), from = String(a.from), oneDay = from.slice(0, 10) === String(a.to).slice(0, 10);
  if (oneDay && hours && `${from.slice(11)}-${String(a.to).slice(11)}` === hours) hours = "";
  if (!end) return { a, hours };
  if (/^\d{2}:\d{2}-\d{2}:\d{2}$/.test(hours) && oneDay && hours.slice(6) > end.slice(11)) return hours.slice(0, 5) < end.slice(11) ? { a: { ...a, to: a.to.slice(0, 10) }, hours: `${hours.slice(0, 5)}-${end.slice(11)}`, late: " so far" } : { a, hours };
  return / \d\d:\d\d$/.test(a.to) ? { a: { ...a, to: `${end} (so far)` }, hours } : { a, hours };
}
// What a picture of interval_stats' figures covers, in words: the dates, the hours, the days and any condition.
export const covers = (whole, all = "", now = 0) => { const { a, hours, late = "" } = whenOf(whole, all, now); return coveredBy(a, hours, late); };
const coveredBy = (a, hours, late) => [spanSaid(a.from, a.to), hours ? `${hours.split(", ").map(hoursSaid).join(" and ")}${late}` : "", a.days_counted || "", a.months_counted ? `only ${a.months_counted}` : "", ...(a.counted_only_when || []).map((c) => `only when ${inDollars(c)}`), ...(a.counted_only_days_when || []).map((c) => `only days when ${inDollars(c)}`)].filter(Boolean).map(capital);
// A measure in words, with what it's a share of or whose it is: Coal, share of generation.
export const measureSaid = (x) => `${words(x.measure)}${x.less ? `, less ${x.less}'s` : x.and ? ` with ${x.and}` : ""}`;
export const shareSaid = (x) => `share of ${String(x.share_of || "generation").replace(/_/g, " ")}`;
export const unitsSaid = (x) => (x.station || x.units ? `${plant(x.station || x.units[0])}${x.units && x.units.length === 1 && x.station ? ` (${x.units[0]})` : ""}` : "");
// Periods in the order they come: those named by date sort as they are; days of the week and hours keep the tool's order.
export const inOrder = (list) => (list.every((p) => /^(\d{4}|financial year|week from)/.test(p)) ? [...list].sort() : list.every((p) => /^\d\d:/.test(p)) ? [...list].sort() : list);

// Too many rows to read: each line's highest, lowest and average.
const brief = (rows, field, whole) => {
  const by = new Map();
  for (const x of rows) { const k = [x.region, x.station, x.units && x.units.join(" "), x.measure].filter(Boolean).join(", "); by.set(k, [...(by.get(k) || []), x]); }
  return [...by.values()].map((l) => {
    const n = l.filter((x) => typeof x[field] === "number"), hi = n.reduce((a, x) => (x[field] > a[field] ? x : a)), lo = n.reduce((a, x) => (x[field] < a[field] ? x : a));
    return { ...(l[0].region ? { region: l[0].region } : {}), ...(l[0].station ? { station: l[0].station, units: l[0].units } : {}), measure: l[0].measure, ...(whole ? {} : { [`average_of_${field}`]: Math.round((100 * n.reduce((a, x) => a + x[field], 0)) / n.length) / 100 }), highest: hi[field], highest_in: hi.period, lowest: lo[field], lowest_in: lo.period, points: n.length };
  });
};

// A second span of time beside the first: its rows as well, each marked with whose time it is, and months and quarters by their names alone, so
// that they lie over each other.
const SAME = { hour: (p) => p, day_of_week: (p) => p, weekday_or_weekend: (p) => p, none: (p) => p, month: (p) => MONTHS[p.slice(5, 7) - 1].slice(0, 3), quarter: (p) => p.slice(5) };
async function beside(first, against, inputs, get) {
  const by = first.group_by, name = SAME[by];
  if (!name) return { error: `against goes with group_by hour, day_of_week, weekday_or_weekend, month, quarter or none, not ${by}: for ${by}, ask for the whole time in one.` };
  const r = await get({ ...inputs, from: against.from, to: against.to || against.from });
  if (r.error || !r.answer) return { error: `For against: ${String(r.error || "no figures").slice(0, 400)}` };
  const second = await apartCharging(r.answer, inputs, get), list = [first, second].sort((p, q) => (String(p.from) < String(q.from) ? -1 : 1)), said = list.map((a) => spanSaid(a.from, a.to, true));
  if (["month", "quarter"].includes(by) && list.some((a) => String(a.from).slice(0, 4) !== String(a.to).slice(0, 4))) return { error: "By month or quarter, each of the two times has to be within one year." };
  const { whole_period: gone, ...rest } = list[1];
  return { spans: said, answer: { ...rest, times: list.map((a) => ({ from: a.from, to: a.to })), rows: list.flatMap((a, i) => a.rows.map((x) => ({ ...x, period: name(x.period), time: said[i] }))), ...(by === "none" ? {} : { whole_period: list.flatMap((a, i) => (a.whole_period || []).map((x) => ({ ...x, time: said[i] }))) }) } };
}

// ---- A duration curve: every 5 minutes of the time, from the highest figure to the lowest ----
const MARKS = [1, 5, 10, 25, 50, 75, 90, 95, 99];
async function duration(args, inputs, call, now) {
  const measure = String(inputs.measure || "price").split(",")[0].trim(), names = Object.keys(REGIONS).filter((k) => k !== "nem"), asked = String(inputs.region || (measure === "price" ? "all" : "nem")).toLowerCase(), regions = /^(all|each|every)/.test(asked) ? names : asked.split(",").map((x) => x.trim()).filter(Boolean);
  if (regions.length > 5) return { error: "Up to five states in one picture." };
  const { group_by: gone, sort: gone2, limit: gone3, ...rest } = inputs, got = [];
  for (const region of regions) {
    const r = await call("interval_pairs", { ...rest, measure: `${measure}, ${measure !== "demand" ? "demand" : region === "nem" ? "wind" : "price"}`, region }), b = (r && r.structuredContent) || JSON.parse(r.content[0].text);
    if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 400) };
    if (b.answer.xs.length < 100) return { error: `Only ${b.answer.xs.length} five-minute figures in that time: too few for a duration curve.` };
    got.push({ a: b.answer, v: Float64Array.from(b.answer.xs).sort().reverse() });
  }
  const of = got[0].a.of[0], [unit, dollars = false] = KIND[of.kind] || ["MW"], at = (v, pct) => v[Math.min(v.length - 1, Math.round((pct / 100) * (v.length - 1)))];
  // The axis stops short of a few figures far from the rest, as a scatter's does, and the picture says so.
  const all = Float64Array.from(got.flatMap((g) => Array.from({ length: 1001 }, (_, i) => at(g.v, i / 10)))).sort(), [lo0, hi0] = reach(all), scale = unit === "MW" && Math.max(Math.abs(lo0), Math.abs(hi0)) >= 20000 ? 1000 : 1, ys = ticks(Math.min(0, lo0) / scale, hi0 / scale), top = ys[ys.length - 1] * scale, low = ys[0] * scale;
  const y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b), x = (pct) => BOX.l + (pct / 100) * (W - BOX.l - BOX.r), into = (v) => Math.min(top, Math.max(low, v)) / scale;
  const own = regions.length === 1 ? measureColour(measure, regions[0]) || LINES[regions[0]] || BLUE : null, colours = regions.map((r) => own || LINES[r] || BLUE);
  const marks = got.map((g, k) => lineOf(Array.from({ length: 1001 }, (_, i) => ({ at: i / 10, v: into(at(g.v, i / 10)) })), x, y, colours[k])).join("");
  const highest = Math.max(...got.map((g) => g.v[0])), lowest = Math.min(...got.map((g) => g.v[g.v.length - 1])), said = (v) => `${v < 0 ? "\u2212" : ""}${dollars ? "$" : ""}${Math.abs(Math.round(v * 100) / 100).toLocaleString("en-AU")}`;
  const beyond = [highest > top ? `the highest, ${said(highest)}` : "", lowest < low ? `the lowest, ${said(lowest)}` : ""].filter(Boolean).join(", and "), places = regions.map((r) => REGIONS[r] || r);
  const title = titleOf(args.title, [inputs], `${regions.length === 1 ? `${places[0].replace("the NEM", "The NEM")}: ` : ""}${regions.length === 1 ? words(measure).toLowerCase() : words(measure)} duration curve`);
  const sub = [...covers({ ...got[0].a, rows: [] }, "", now), "Every 5 minutes, from the highest to the lowest", beyond ? `Off the picture: ${beyond}` : ""].filter(Boolean).join(". ");
  const svg = frame({ title, sub: `${sub}. NEM time`, unit: scale > 1 ? "GW" : unit, ys, y, dollars, xs: [0, 25, 50, 75, 100].map((p) => [x(p), p === 100 ? "100% of the time" : `${p}%`, p === 100 ? "end" : "middle"]), key: regions.length > 1 ? places.map((n, k) => [colours[k], n]) : [], marks: { over: marks } });
  const r2 = (v) => Math.round(v * 100) / 100;
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}`, from: got[0].a.from, to: got[0].a.to, measure, unit,
    regions: got.map((g, k) => ({ region: places[k], highest: r2(g.v[0]), lowest: r2(g.v[g.v.length - 1]), above_this_for_that_share_of_the_time: Object.fromEntries(MARKS.map((p) => [`${p}%`, r2(at(g.v, p))])), below_zero_share_of_time_pct: Math.round((1000 * g.v.filter((v) => v < 0).length) / g.v.length) / 10, intervals: g.v.length })) } };
}

// Whose figures a picture has: temperatures are Open-Meteo's to be credited.
export const dataOf = (a) => (a.weather_credit ? "AEMO, Open-Meteo.com" : undefined);
// A year or month as its first or last day; a date as it is.
const wholeDate = (d, last) => { const m = /^(\d{4})(?:-(\d{2}))?$/.exec(d || ""); return !m ? d : !last ? `${m[1]}-${m[2] || "01"}-01` : m[2] ? new Date(Date.UTC(m[1], +m[2], 0)).toISOString().slice(0, 10) : `${m[1]}-12-31`; };
// ---- Dots on a line for the coal units that stopped suddenly ----
const STOP = "#ff5a52", MOST_STOPS = 200, DOT = 5, pad = (n) => String(n).padStart(2, "0"), dayOn = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
// The period of a chart that a time falls in (the end of a 5-minute interval: 14:00 is in the hour to it).
const PERIODS = { year: (d) => d.slice(0, 4), quarter: (d) => `${d.slice(0, 4)} Q${Math.ceil(d.slice(5, 7) / 3)}`, month: (d) => d.slice(0, 7), week: (d) => `week from ${dayOn(d, -((new Date(`${d}T00:00:00Z`).getUTCDay() + 6) % 7))}`, day: (d) => d,
  each_hour: (d, t) => { const h = Math.floor((t.slice(0, 2) * 60 + Number(t.slice(3, 5)) - 1) / 60); return `${d} ${pad(h)}:00-${pad(h + 1)}:00`; } };
async function stopsFor(whose, a, call) {
  const by = PERIODS[a.group_by], w = String(whose).trim().toLowerCase(), states = w.split(",").map((x) => x.trim()), everywhere = /^(all|every|nem|the nem|coal|true)/.test(w);
  if (!by) return { error: "mark_stops goes with group_by each_hour, day, week, month, quarter or year." };
  const r = await call("sudden_stops", { from: String(a.from).slice(0, 10), to: String(a.to).slice(0, 10), sort: "newest", limit: MOST_STOPS, ...(everywhere ? {} : states.every((x) => /^(nsw|qld|vic|sa|tas|new south wales|queensland|victoria|south australia|tasmania)$/.test(x)) ? { region: states.join(",") } : { station: whose }) }), body = (r && r.structuredContent) || JSON.parse(r.content[0].text), got = body.answer;
  if (body.error || !got) return { error: String(body.error || "No sudden stops on hand for that time.").slice(0, 300) };
  if (got.stops > MOST_STOPS) return { error: `That is ${got.stops} stops; a chart holds ${MOST_STOPS} dots. Ask for a shorter time, one state or one station.` };
  return { at: got.list.map((x) => by(x.last_reading_before.slice(0, 10), x.last_reading_before.slice(11, 16))), answer: { stops_marked: got.stops, stops_are: `${got.what}: coal units only`, ...(got.stops ? { stops_by_station: got.by_station.map((x) => ({ station: x.station, stops: x.stops })).slice(0, 10), newest_stop: got.list[0] } : {}), stops_not_counted: got.not_counted, stops_counted_to: got.to } };
}
// ---- A line for each year, with the months along the bottom ----
// Up to five years have a colour each. More run from dim to bright, oldest to newest, with the newest in a colour of its own.
const NEWEST = "#f5b841", mixed = (t) => `#${[[58, 74, 94], [170, 205, 255]].reduce((a, b) => a.map((v, i) => Math.round(v + (b[i] - v) * t))).map((v) => v.toString(16).padStart(2, "0")).join("")}`;
function yearsApart(args, a, fieldOf, now) {
  const rows = a.rows.filter((x) => fieldOf.has(x.measure) && /^\d{4}-\d{2}$/.test(x.period || "")), who = new Set(rows.map((x) => [x.region, x.measure, x.station, x.interconnector, x.hours_of_day].join("|")));
  if (a.group_by !== "month" || who.size !== 1) return { error: "A line for each year goes with group_by month, one measure and one state (or the NEM)." };
  const field = fieldOf.get(rows[0].measure), years = [...new Set(rows.map((x) => x.period.slice(0, 4)))], at = new Map(rows.map((x) => [x.period, typeof x[field] === "number" ? x[field] : null])), all = [...at.values()].filter((v) => v !== null);
  if (years.length > 20) return { error: `That is ${years.length} years; a chart holds 20.` };
  if (years.length < 2) return { error: "That is one year: give from and to some years apart." };
  const [unit, dollars] = axisUnit(field, rows[0].measure), scale = (unit === "MWh" || unit === "MW") && Math.max(...all.map(Math.abs)) >= 20000 ? 1000 : 1, ys = ticks(Math.min(0, ...all) / scale, Math.max(...all, 0) / scale || 1), y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b);
  const wide = (W - BOX.l - BOX.r) / 12, mid = (i) => BOX.l + (i + 0.5) * wide, few = plainFor([NEWEST]).slice(0, 4), colours = years.map((n, i) => (i === years.length - 1 ? NEWEST : years.length <= few.length + 1 ? few[i] : mixed(i / Math.max(1, years.length - 2))));
  const key = (n, m) => `${n}-${String(m + 1).padStart(2, "0")}`, lines = years.map((n, i) => lineOf(MONTHS.map((_, m) => ({ at: m, v: at.get(key(n, m)) == null ? null : at.get(key(n, m)) / scale })), mid, y, colours[i])).join("");
  const place = placeOf(rows[0]), title = titleOf(args.title, [asObject(args.inputs), years.length, ...years.map(Number)], `${place}: ${measureSaid(rows[0]).toLowerCase()}, year by year`), said = field.replace(/_/g, " ").replace(/ mwh$| mw$| pct$/, ""), sub = [...covers(a, rows[0].hours_of_day || "", now), `${capital(/^average_/.test(field) ? "monthly averages" : `${said}, by month`)}, a line for each year`, ...holds(rows)].join(". ");
  const svg = frame({ title, sub: `${sub}. NEM time`, unit: scale > 1 ? (unit === "MWh" ? "GWh" : "GW") : unit, ys, y, dollars, xs: MONTHS.map((m, i) => [mid(i), m.slice(0, 3), "middle"]), key: years.map((n, i) => [colours[i], n]), marks: { over: lines }, data: dataOf(a) });
  // Each year's own figures: its months' average (each by its days), and its highest and lowest month.
  const by = years.map((n) => { const mine = rows.filter((x) => x.period.startsWith(n) && typeof x[field] === "number"), days = mine.reduce((s, x) => s + (x.days || 0), 0), top = mine.reduce((m, x) => (x[field] > m[field] ? x : m)), low = mine.reduce((m, x) => (x[field] < m[field] ? x : m));
    return { year: n, ...(mine.length < 12 ? { months: mine.length } : {}), ...(/^average_(mw|price)$/.test(field) && days ? { [field]: Math.round((10 * mine.reduce((s, x) => s + x[field] * x.days, 0)) / days) / 10 } : {}), highest_month: top.period, highest: top[field], lowest_month: low.period, lowest: low[field] }; });
  const { rows: gone, ...rest } = a;
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}`, plotted: field, region: rows[0].region, measure: rows[0].measure, ...rest, years: by } };
}
const placeOf = (x) => (x.station || x.units ? plant(x.station || x.units[0]) : x.interconnector || (x.region || "").replace("the NEM", "The NEM"));
// Too dark a colour for figures on the picture's background.
const dim = (c) => { const [r, g, b] = [1, 3, 5].map((i) => (parseInt(c.slice(i, i + 2), 16) / 255) ** 2.2); return 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.2; };
const monthsOf = ([a, b]) => (b.slice(0, 4) - a.slice(0, 4)) * 12 + Number(b.slice(5, 7)) - a.slice(5, 7) + 1;
export async function chartStats(args, call, now = 0) {
  const inputs = asObject(args.inputs);
  if (!inputs || !["bars", "lines", "scatter", "duration"].includes(args.kind)) return { error: "Give inputs (an object with interval_stats' inputs) and kind (bars, lines, scatter or duration)." };
  if (args.kind === "duration") return duration(args, inputs, call, now);
  if (args.kind === "scatter") return scatter(args, inputs, call, now);
  const byMonth = new Map(), get = (a) => withOffers(a, call, now, byMonth);
  let b;
  // More hours, days or weeks than one answer holds are asked for a piece at a time.
  const isDate = /^\d{4}-\d{2}-\d{2}$/, ends = [wholeDate(inputs.from), wholeDate(inputs.to || inputs.from, true)], per = { each_hour: 1 / 24, day: 1, week: 7 }[inputs.group_by];
  const lines = Math.max(1, String(inputs.measure).split(",").length) * (/^(all|each|every)\b/i.test(inputs.region || "") ? 5 : Math.max(1, String(inputs.region || "x").split(",").length)), piece = per < 7 ? Math.max(1, Math.floor((200 * per) / lines)) : 7 * Math.floor(200 / lines);
  if (per && !inputs.sort && !inputs.limit && ends.every((d) => isDate.test(d || "")) && (Date.parse(ends[1]) - Date.parse(ends[0])) / 864e5 >= piece) {
    const at = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10), monday = (d) => at(d, -((new Date(`${d}T00:00:00Z`).getUTCDay() + 6) % 7));
    if ((Date.parse(ends[1]) - Date.parse(ends[0])) / 864e5 / piece > 12) return { error: `That's too many ${{ each_hour: "hours", day: "days", week: "weeks" }[inputs.group_by]} for one chart: group by ${{ each_hour: "day", day: "week", week: "month" }[inputs.group_by]}.` };
    for (let d = ends[0], next; d <= ends[1]; d = next) { next = at(per === 7 ? monday(d) : d, piece); const x = await get({ ...inputs, from: d, to: [at(next, -1), ends[1]].sort()[0] }); if (x.error || !x.answer) { b = b || x; continue; } if (!b || !b.answer) b = x; else { b.answer.rows.push(...x.answer.rows); b.answer.to = x.answer.to; } }
    // The figures for the whole time are asked for by themselves: an average of the pieces' averages would count part of a week as a whole one.
    if (b.answer) { const all = await get({ ...inputs, group_by: "none" }); if (all.answer) b.answer.whole_period = all.answer.rows; else delete b.answer.whole_period; }
  } else if (inputs.group_by === "month" && !inputs.sort && !inputs.limit && ends.every((d) => isDate.test(d || "")) && monthsOf(ends) > Math.floor(200 / lines)) {
    for (let d = ends[0], next; d <= ends[1]; d = next) { next = new Date(Date.UTC(d.slice(0, 4), d.slice(5, 7) - 1 + Math.floor(200 / lines), 1)).toISOString().slice(0, 10); const x = await get({ ...inputs, from: d, to: [new Date(Date.parse(next) - 864e5).toISOString().slice(0, 10), ends[1]].sort()[0] }); if (x.error || !x.answer) { b = x; break; } if (!b) b = x; else { b.answer.rows.push(...x.answer.rows); b.answer.to = x.answer.to; } }
    if (b.answer) { const all = await get({ ...inputs, group_by: "none" }); if (all.answer) b.answer.whole_period = all.answer.rows; else delete b.answer.whole_period; }
  } else b = await get(inputs);
  if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 400) };
  b = { ...b, answer: await apartCharging(b.answer, inputs, get) };
  let spans = null;
  if (args.against && args.against.from) { const two = await beside(b.answer, args.against, inputs, get); if (two.error) return two; b = { ...b, answer: two.answer }; spans = two.spans; }
  if (b.answer.rows.length === 1 && splitOffers(inputs.measure).offers.length) return { answer: { chart: "none drawn: it is a single figure", ...b.answer } };
  const rows = b.answer.rows, measures = [...new Set(rows.map((x) => x.measure))], has = (m, f) => rows.some((x) => x.measure === m && typeof x[f] === "number");
  // Each measure's own figure: the one asked for if it has it, or its average or share.
  const fieldOf = new Map(measures.map((m) => [m, args.plot && has(m, args.plot) ? args.plot : MAIN.find((f) => has(m, f))]).filter(([, f]) => f)), fields = [...new Set(fieldOf.values())];
  if (!fields.length || (args.plot && !fields.includes(args.plot))) return { error: `The rows have no ${args.plot || "figures"}. They have: ${Object.keys(rows[0] || {}).filter((k) => typeof rows[0][k] === "number").join(", ")}.` };
  if (args.years_apart) return yearsApart(args, b.answer, fieldOf, now);
  const kinds = [...new Set([...fieldOf].map(([m, f]) => axisUnit(f, m)[0]))];
  if (kinds.length > 2) return { error: `Those are ${kinds.length} different units (${kinds.join(", ")}); a picture holds two charts. Ask for fewer measures.` };
  // What tells the lines apart: whichever of these differ.
  const parts = { region: (x) => (x.region || "").replace("the NEM", "The NEM"), station: unitsSaid, interconnector: (x) => x.interconnector || "", measure: measureSaid, hours_of_day: (x) => (x.hours_of_day ? hoursSaid(x.hours_of_day) : ""), time: (x) => x.time || "" };
  const differIn = (list) => Object.keys(parts).filter((k) => new Set(list.map(parts[k])).size > 1), flat = b.answer.group_by === "none", along1 = !flat ? null : rows.every((x) => x.units) && differIn(rows).includes("station") ? "station" : differIn(rows)[0] || "region";
  let xs = [...new Set(rows.map((x) => (flat ? parts[along1](x) : x.period)))];
  if (!flat && !inputs.sort) xs = spans && b.answer.group_by === "month" ? MONTHS.map((m) => m.slice(0, 3)).filter((m) => xs.includes(m)) : inOrder(xs);
  // Two units, over time: one chart with a scale on each side, where one side has a single line and there are three at most.
  const linesIn = (k) => new Set(rows.filter((x) => fieldOf.has(x.measure) && axisUnit(fieldOf.get(x.measure), x.measure)[0] === k).map((x) => Object.values(parts).map((f) => f(x)).join("|"))).size, held = kinds.map(linesIn), sided = kinds.length === 2 && !flat && !args.separate && Math.min(...held) === 1 && held[0] + held[1] <= 3;
  const wide = ((sided ? FAR : W - BOX.r) - BOX.l) / xs.length, mid = (i) => BOX.l + (i + 0.5) * wide;
  // Colours: a fuel's, a station's by its fuel, an interconnector's; a state's, where only the state differs; and for the rest, others that
  // can't be taken for those. The same name has the same one in both charts.
  const fuels = await fuelsOf(rows, call), own = rows.map((x) => ownColour(x, fuels)).filter(Boolean), plain = plainFor(own.flatMap((c) => [c.up, ...(c.down ? [c.down] : [])])), taken = new Map();
  const spare = (n) => { if (!taken.has(n)) taken.set(n, { up: plain[taken.size % plain.length] }); return taken.get(n); };
  // One chart for each unit: its lines or bars, their names and colours, and the size of unit that suits them.
  const charts = kinds.map((kind, k) => {
    const mine = rows.filter((x) => fieldOf.has(x.measure) && axisUnit(fieldOf.get(x.measure), x.measure)[0] === kind), differ = differIn(mine).filter((p) => p !== along1), of = (x) => fieldOf.get(x.measure);
    const nameOf = (x) => differ.map((p) => (p === "region" && x.units && (along1 === "station" || differ.includes("station")) ? "" : parts[p](x))).filter(Boolean).join(", "), names = [...new Set(mine.map(nameOf))], only = differ.join();
    const first = names.map((n) => mine.find((x) => nameOf(x) === n)), paint = first.map((x, i) => (only === "region" ? { up: LINES[REGION[x.region]] } : (!mine.some((y) => x.measure === `${y.measure}_available`) && ownColour(x, fuels)) || spare(names[i] || `chart ${k}`)));   // on offer beside output: a colour each
    // Of one colour: up to three are told apart by dashes, or stripes for bars. More than that, and colour by fuel would say nothing.
    const alike = paint.map((c) => paint.filter((d) => d.up === c.up).length), colours = paint.map((c, i) => (alike[i] > 3 ? spare(names[i]) : { ...c, dash: paint.slice(0, i).filter((d) => d.up === c.up).length }));
    const val = new Map(mine.map((x) => [`${nameOf(x)}|${flat ? parts[along1](x) : x.period}`, typeof x[of(x)] === "number" ? x[of(x)] : null])), all = [...val.values()].filter((v) => v !== null), top = Math.max(...all.map(Math.abs));
    // Bars that are each a different fuel, station or line have a colour each.
    const each = new Map(flat && names.length === 1 ? mine.map((x) => [parts[along1](x), ownColour(x, fuels) || colours[0]]) : []), below = Math.min(0, ...all) < 0 ? [...new Set([...colours, ...each.values()].map((c) => c.below).filter(Boolean))].join(" or ") : "";
    const [unit, dollars] = axisUnit(of(mine[0]), mine[0].measure), scale = (unit === "MWh" || unit === "MW") && top >= 20000 ? (unit === "MWh" && top >= 2e6 ? 1e6 : 1000) : 1;
    // Which way a flow runs above zero is said beside its name.
    const flows = mine.some((x) => x.measure === "flow"), to = (x, n) => (x.measure === "flow" && x.towards ? `${n || "Flow"} to ${STATES[x.towards] || x.towards}` : n), labels = first.map((x, i) => to(x, names[i]));
    return { names, labels, under: (p) => to(mine.find((x) => parts[along1](x) === p) || {}, p), back: flows && Math.min(...all) < 0, colours, each, below, differ, dollars, unit: scale === 1e6 ? "TWh" : scale === 1000 ? (unit === "MWh" ? "GWh" : "GW") : unit, any: Math.max(...all) > 0, lo: Math.min(0, ...all) / scale, hi: Math.max(...all, 0) / scale || 1, at: (n, p) => { const v = val.get(`${n}|${p}`); return v == null ? null : v / scale; },
      name: `${[...new Set(mine.map((x) => (unitsSaid(x) ? `${plant(x.station || x.units[0])}'s ${measureSaid(x).toLowerCase()}` : `${measureSaid(x)}${x.share_of ? `, ${shareSaid(x)}` : ""}`)))].slice(0, 2).map((x, i) => (i ? x.toLowerCase() : x)).join(" and ")}${below ? ` (below zero: ${below})` : ""}` };
  });
  const most = Math.max(...charts.map((c) => c.names.length));
  if (most > 6) return { error: `That is ${most} lines; a chart holds six. Ask for fewer regions, measures or hours.` };
  if (args.kind === "bars" && xs.length * most > 80) return { error: `That is ${xs.length * most} bars: use lines, or group by something longer.` };
  const two = (c, j) => (c.below && c.colours[j].down ? [c.colours[j].up, c.colours[j].down] : c.colours[j].up), asBars = (c) => args.kind === "bars" && !(sided && c === charts[1]), swatches = (c, j) => (asBars(c) && !Array.isArray(two(c, j)) ? [textured(two(c, j), c.colours[j].dash)] : [two(c, j)]);
  const dashOf = (c, j) => (asBars(c) ? 0 : c.colours[j].dash);
  const stops = args.mark_stops ? await stopsFor(args.mark_stops, b.answer, call) : null;
  if (stops && stops.error) return { error: stops.error };
  if (stops && charts[0].names.length > 1) return { error: "Dots for sudden stops need one line to sit on: ask for one state and one measure (a second measure with another unit is fine)." };
  // A dot for each stop, on the first measure's line; more than one in a period are stacked.
  const dots = (c, y) => {
    if (!stops || c !== charts[0]) return "";
    const piles = new Map();
    for (const p of stops.at) { const i = xs.indexOf(p); if (i >= 0 && c.at(c.names[0], p) !== null) piles.set(i, (piles.get(i) || 0) + 1); }
    return [...piles].map(([i, n]) => { const at = y(c.at(c.names[0], xs[i])), step = 2 * DOT + 2, up = at - n * step - DOT > BOX.t ? -1 : 1; return Array.from({ length: n }, (_, m) => `<circle cx="${f1(mid(i))}" cy="${f1(at + up * (DOT + 4 + m * step))}" r="${DOT}" fill="${STOP}" stroke="${BACK}" stroke-width="1.5"/>`).join(""); }).join("");
  };
  const stopKey = stops && stops.at.length ? [[STOP, "Each dot: a coal unit stopping suddenly"]] : [];
  const marksOf = (c, y) => shapesOf(c, y) + dots(c, y), shapesOf = (c, y) => (asBars(c)
    ? xs.map((p, i) => c.names.map((n, j) => { const v = c.at(n, p), each = (wide * 0.82) / c.names.length; if (v === null) return ""; const from = y(0), to = y(v), paint = c.each.get(p) || c.colours[j], fill = v < 0 && paint.down ? paint.down : paint.up, light = edgeOf(fill) && Math.abs(from - to) >= 4 && each >= 8; return `<rect x="${f1(BOX.l + i * wide + wide * 0.09 + j * each)}" y="${f1(Math.min(from, to))}" width="${f1(Math.max(1, each - 1))}" height="${f1(Math.abs(from - to))}" fill="${textured(fill, paint.dash)}"${light ? ` stroke="${edgeOf(fill)}" stroke-width="1.5"` : ""}/>`; }).join("")).join("")
    : c.names.map((n, j) => lineOf(xs.map((p, i) => ({ at: i, v: c.at(n, p) })), mid, y, two(c, j), c.colours[j].dash)).join(""));
  // Hours one after another are marked at each midnight, where there are a few days of them; anything else, as many as fit.
  const nights = b.answer.group_by === "each_hour" ? xs.map((p, i) => [p, i]).filter(([p]) => / 00:00-/.test(p)) : [], marked = nights.length > 2 ? nights.map(([p, i]) => [mid(i), short(p.slice(0, 10)), "middle"]) : xs.map((p, i) => [mid(i), short(p), "middle"]);
  const longest = Math.max(...marked.map((x) => widthOf(x[1], 22))), step = (marked.length > 1 ? marked[1][0] - marked[0][0] : W), every = Math.max(1, Math.ceil((longest + 22) / step)), under = marked.filter((x, i) => i % every === 0);
  const only = (k) => { const v = [...new Set(rows.map(parts[k]).filter(Boolean))]; return v.length === 1 ? v[0] : ""; };
  const plants = [...new Set(rows.map((x) => (x.station || x.units ? plant(x.station || x.units[0]) : "")))], place = only("station") || (plants.length === 1 && plants[0]) || only("interconnector") || only("region"), what = [...new Set(rows.map((x) => words(x.measure)))].slice(0, sided ? 3 : 2).join(", ").replace(/, ([^,]*)$/, " and $1").toLowerCase();
  const title = titleOf(args.title, [inputs, xs.length], place ? `${place}: ${what}` : `${capital(what)}${new Set(rows.map(parts.region)).size > 1 ? " by state" : ""}`);
  const figureSaid = fields.length > 1 ? (sided && fields.every((f) => f.startsWith("average_") && MAIN.includes(f)) && { hour: "each hour's average", day: "daily averages", week: "weekly averages", month: "monthly averages", quarter: "quarterly averages", year: "yearly averages" }[b.answer.group_by]) || "" : fields[0] === "share_pct" ? shareSaid(rows[0]) : fields[0] === "tonnes_per_mwh" ? "emissions intensity" : fields[0].replace(/_/g, " ").replace(/ mwh$| mw$| pct$/, "");
  const sub = [...(spans ? [capital(spans.join(" and "))] : []), ...covers(b.answer, only("hours_of_day") ? rows[0].hours_of_day : "", now).slice(spans ? 1 : 0), capital(figureSaid), ...(b.answer.group_by === "week" ? ["Weeks are Monday to Sunday"] : []), ...holds(rows), ...(charts.length === 1 && charts[0].below && (charts[0].names.length > 1 || charts[0].each.size > 1) ? [`Below zero is ${charts[0].below}`] : []), ...(charts.some((c) => c.back) ? ["Below zero is the other way"] : [])].filter(Boolean).join(". "), info = { title, sub: `${sub}. NEM time`, xs: under, data: dataOf(b.answer) };
  let svg;
  if (charts.length === 1) {
    const [c] = charts, ys = ticks(c.lo, c.hi), y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b);
    const named = c.labels[0] || (/^(hours|days|intervals|share_of_time)/.test(fields[0]) ? capital(figureSaid) : measureSaid(rows[0])), many = new Set([...c.each.values()].map((x) => x.up)).size > 1;
    // A key for each line or bar; none for bars with a colour each, whose names are under them.
    const key = c.names.length > 1 ? c.names.map((n, i) => [...swatches(c, i), c.labels[i], dashOf(c, i)]) : many ? [] : c.below ? [...(c.any ? [[c.colours[0].up, c.below === "charging" ? "Discharging" : "Generating"]] : []), [c.colours[0].down, capital(c.below)]] : [[c.colours[0].up, named]];
    if (many) info.xs = xs.map((p, i) => [mid(i), wrap(c.under(p).replace(/ \([A-Z0-9_/#-]+\)$/, ""), 22, wide - 10, 2).join("\n"), "middle"]);
    svg = frame({ ...info, unit: c.unit, ys, y, key: [...key, ...stopKey], marks: { over: marksOf(c, y) }, dollars: c.dollars });
  } else if (sided) {
    const scales = twoScales(...charts.map((c) => [c.lo, c.hi])), side = ["left", "right"], light = (c) => { const own = [two(c, 0)].flat()[0]; return c.names.length > 1 || edgeOf(own) || dim(own) ? GREY : own; };
    svg = twoSided({ ...info, sides: charts.map((c, i) => ({ ...scales[i], unit: c.unit, dollars: c.dollars, colour: light(c) })), marks: charts.map((c, i) => marksOf(c, scales[i].y)).join(""),
      key: charts.flatMap((c, i) => c.names.map((n, j) => [...swatches(c, j), `${c.names.length > 1 ? c.labels[j] : c.name}, ${c.unit} (${side[i]})`, dashOf(c, j)])).concat(stopKey) });
  } else {
    const key = new Map(charts.flatMap((c) => (c.names.length > 1 ? c.names.map((n, i) => [n, [...swatches(c, i), c.labels[i], dashOf(c, i)]]) : [])));
    svg = pair({ ...info, key: [...key.values(), ...stopKey], panels: charts.map((c, i) => { const r = room(i, c.lo, c.hi); return { ...r, name: c.name, unit: c.unit, dollars: c.dollars, colour: c.names.length > 1 ? null : two(c, 0), marks: marksOf(c, r.y) }; }) });
  }
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}${sided ? `. One chart with two scales. Left: ${charts[0].name}. Right: ${charts[1].name}` : charts.length > 1 ? `. Two charts, one above the other: ${charts.map((c) => c.name).join("; ")}` : ""}`, plotted: fields.join(", "), ...(runsTo(b.answer, now) ? { figures_run_to: `${runsTo(b.answer, now)}: the rest of the day hasn't happened yet` } : {}), ...b.answer, ...(stops ? stops.answer : {}), ...(rows.length > 200 ? { rows: measures.filter((m) => fieldOf.has(m)).flatMap((m) => brief(rows.filter((x) => x.measure === m), fieldOf.get(m), b.answer.whole_period)) } : {}) } };
}

// ---- A scatter: a dot for each 5 minutes, hour or day, by two measures (up to a year of 5 minutes, which takes about 0.1 seconds) ----
const MOST_DOTS = 2000, MOST_PAIRS = 110000, CELL = 18, PLOT = { top: 176, foot: 620, tall: 800 };
const KIND = { price: ["$/MWh", true], price_gap: ["$/MWh", true], price_above_300: ["$/MWh", true], share: ["%"], intensity: ["t CO2-e/MWh"], service: ["$/MW", true], temperature: ["Celsius"] };
// What an axis runs over. A few figures far from the rest (a price spike) would squash all the others into a line, so where
// some are further out than the whole width of the middle 98%, the axis stops short of them, and the picture says so.
function reach(sorted) {
  const n = sorted.length, at = (q) => sorted[Math.min(n - 1, Math.floor(q * n))], low = at(0.01), high = at(0.99), span = high - low || Math.abs(high) || 1;
  let lo = sorted[0], hi = sorted[n - 1];
  if (n >= 50 && hi > high + span) hi = high;
  if (n >= 50 && lo < low - span) lo = low;
  if (lo > 0 && lo < 0.15 * hi) lo = 0;
  if (lo === hi) return [Math.min(0, lo), Math.max(1, hi)];
  const room = 0.03 * (hi - lo);
  return [lo === 0 ? 0 : lo - room, hi + room];
}
const brisk = (x) => `${x.interconnector ? `${x.interconnector} ` : x.station ? `${plant(x.station)} ` : ""}${words(x.measure).toLowerCase()}${x.share_of ? " share" : ""}`;
async function scatter(args, inputs, call, now) {
  const r = await call("interval_pairs", inputs), b = (r && r.structuredContent) || JSON.parse(r.content[0].text);
  if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 400) };
  const { xs, ys, of, ...a } = b.answer, n = xs.length;
  if (n < 3) return { error: `Only ${n} of them met that: too few for a scatter.` };
  if (n > MOST_PAIRS) return { error: "That's too many points for one picture: use group_by each_hour or day, or fewer months." };
  const where = (x) => (x.interconnector ? `${x.interconnector} flow towards ${x.towards}` : x.station ? `${unitsSaid(x)}: ${words(x.measure).toLowerCase()}` : `${measureSaid(x)}${x.share_of ? `, ${shareSaid(x)}` : ""}`), places = [...new Set(of.map((x) => x.region).filter(Boolean))];
  // The colour of what is up the side, or along the bottom, where that is a fuel, a station or an interconnector; otherwise the state's. What a
  // battery or pumped hydro took, below zero, has its own.
  const fuels = await fuelsOf(of, call), [side, own] = [1, 0].map((k) => [k, ownColour(of[k], fuels)]).find(([, c]) => c && c.up !== LOAD) || [1, null];
  const axes = [xs, ys].map((v, k) => {
    const sorted = Float64Array.from(v).sort(), [unit, dollars = false] = KIND[of[k].kind] || ["MW"], [lo, hi] = reach(sorted), scale = unit === "MW" && Math.max(Math.abs(lo), Math.abs(hi)) >= 20000 ? 1000 : 1, marks = ticks(lo / scale, hi / scale, 6).filter((m) => m * scale >= lo && m * scale <= hi);
    return { v, sorted, dollars, scale, marks, unit: scale > 1 ? "GW" : unit, lo, hi, name: `${where(of[k])}${sorted[0] < 0 && of[k].interconnector ? " (below zero: the other way)" : sorted[0] < 0 && of[k].measure === "output" ? ` (below zero: ${(own && side === k && own.below) || "charging"})` : ""}${places.length > 1 && of[k].region && !of[k].station ? `, ${STATES[of[k].region] || of[k].region}` : ""}` };
  });
  const [ax, ay] = axes, { top, foot, tall } = PLOT, wide = W - BOX.r - BOX.l, X = (v) => BOX.l + ((v - ax.lo) / (ax.hi - ax.lo)) * wide, Y = (v) => foot - ((v - ay.lo) / (ay.hi - ay.lo)) * (foot - top), into = (v, [lo, hi]) => Math.min(hi, Math.max(lo, v));
  const each = a.a_point_for_each, many = { "5 minutes": "5-minute intervals", hour: "hours", day: "days" }[each], region = Object.keys(STATES).indexOf(of[1].region || of[0].region), state = places.length === 1 && region >= 0 ? Object.values(LINES)[region] : BLUE;
  const colour = own ? own.up : state, under = (own && own.down) || colour, less = (x, y) => (own && own.down && (side ? y > Y(0) : x < X(0)) ? 1 : 0);   // by where a dot is
  const inside = [], out = { up: new Set(), down: new Set(), right: 0, left: 0, above: 0, below: 0 };
  for (let i = 0; i < n; i++) {
    const x = xs[i], y = ys[i], edge = Math.round(X(into(x, [ax.lo, ax.hi])) / 14) * 14;
    if (x > ax.hi) out.right++; else if (x < ax.lo) out.left++;
    if (y > ay.hi) { out.above++; out.up.add(edge); } else if (y < ay.lo) { out.below++; out.down.add(edge); } else if (x <= ax.hi && x >= ax.lo) inside.push(i);
  }
  // Up to 2,000 dots are each drawn. More are gathered into groups of near neighbours, the bigger the dot the more in it.
  const grouped = inside.length > MOST_DOTS;
  const dots = ["", ""];
  if (grouped) {
    const cells = new Map();
    for (const i of inside) { const k = Math.floor((X(xs[i]) - BOX.l) / CELL) * 1000 + Math.floor((Y(ys[i]) - top) / CELL); cells.set(k, (cells.get(k) || 0) + 1); }
    const counts = [...cells.values()].sort((p, q) => p - q), full = counts[Math.floor(0.97 * (counts.length - 1))];
    for (const [k, c] of cells) { const x = BOX.l + (Math.floor(k / 1000) + 0.5) * CELL, y = top + ((k % 1000) + 0.5) * CELL; dots[less(x, y)] += `<circle cx="${x}" cy="${y}" r="${f1(Math.max(2.2, Math.min(1, Math.sqrt(c / full)) * (CELL / 2)))}"/>`; }
  } else for (const i of inside) dots[less(X(xs[i]), Y(ys[i]))] += `<circle cx="${f1(X(xs[i]))}" cy="${f1(Y(ys[i]))}" r="${n <= 150 ? 8 : n <= 600 ? 6 : 5}"/>`;
  const up = (x, y) => `M${f1(x - 7)} ${f1(y + 6)}h14l-7 -12z`, down = (x, y) => `M${f1(x - 7)} ${f1(y - 6)}h14l-7 12z`, extreme = (k, v) => figure(v / axes[k].scale, placesFor([v / axes[k].scale], { dollars: axes[k].dollars }), axes[k]);
  const notes = [...(out.above ? [[up, `${out.above.toLocaleString("en-AU")} higher, up to ${extreme(1, ay.sorted[n - 1])}`]] : []), ...(out.below ? [[down, `${out.below.toLocaleString("en-AU")} lower, down to ${extreme(1, ay.sorted[0])}`]] : [])];
  let at = W - BOX.r, beyond = "";
  for (const [shape, said] of [...notes].reverse()) { beyond += T(at, top - 28, 22, said, { fill: GREY, anchor: "end" }); at -= widthOf(said, 22) + 16; beyond += `<path d="${shape(at, top - 36)}" fill="${colour}"/>`; at -= 34; }
  const aside = out.right + out.left ? `; ${(out.right + out.left).toLocaleString("en-AU")} further ${out.left ? "out" : "right"} not shown` : "";
  const key = grouped ? `The bigger the dot, the more ${many} it stands for: ${n.toLocaleString("en-AU")} in all${aside}` : `A dot for ${each === "5 minutes" ? "each 5 minutes" : `each ${each}`}: ${n.toLocaleString("en-AU")} in all${aside}`;
  const same = places.length === 1 ? places[0].replace("the NEM", "The NEM") : "", title = titleOf(args.title, [inputs, n], `${same ? `${same}: ` : ""}${brisk(of[1])} against ${brisk(of[0])}`), sub = covers(a, a.hours_of_day, now).join(". ");
  const body = `${T(40, top - 28, 24, `${ay.name}, ${ay.unit}`, { weight: 600 })}${beyond}${ax.marks.map((v) => `<line x1="${f1(X(v * ax.scale))}" x2="${f1(X(v * ax.scale))}" y1="${top}" y2="${foot}" stroke="${v === 0 ? "#7d858b" : "#1f2427"}" stroke-width="1.5"/>`).join("")}${rules(ay.marks, (v) => Y(v * ay.scale), ay.dollars)}<path d="M${BOX.l} ${top}V${foot}H${W - BOX.r}" fill="none" stroke="#4a5156" stroke-width="1.5"/>`
    + `${dots.map((d, i) => (!d ? "" : `<g fill="${i ? under : colour}"${own ? ` stroke="${edgeOf(i ? under : colour) || BACK}"` : ` fill-opacity="${grouped ? 0.85 : n <= 150 ? 0.8 : n <= 600 ? 0.6 : 0.45}"`}>${d}</g>`)).join("")}<path fill="${colour}" d="${[...out.up].map((x) => up(x, top - 8)).join("")}"/><path fill="${side ? under : colour}" d="${[...out.down].map((x) => down(x, foot + 8)).join("")}"/>`
    + `${along(ax.marks.map((v) => [X(v * ax.scale), figure(v, Math.max(...ax.marks.map((m) => (String(m).split(".")[1] || "").length)), ax), X(v * ax.scale) > W - BOX.r - 40 ? "end" : "middle"]), foot + 36)}${T(BOX.l, foot + 76, 24, `${ax.name}, ${ax.unit}`, { weight: 600 })}${T(BOX.l, foot + 112, 22, key, { fill: GREY })}`;
  const svg = sheet({ title, sub: `${sub}. NEM time`, height: tall, body, data: dataOf(a) });
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}. A scatter: ${ax.name} along the bottom, ${ay.name} up the side. ${key}${notes.length ? `. Beyond the scale, marked at the edge: ${notes.map((x) => x[1]).join("; ")}` : ""}`, ...a, dots: n, ...pattern(axes, of) } };
}
// What the dots show, in figures: how closely the two go together, and the second measure in the quarters of the first.
function pattern([ax, ay], of) {
  const n = ax.v.length, mean = (v) => v.reduce((s, x) => s + x, 0) / n, mx = mean(ax.v), my = mean(ay.v), r2 = (v) => Math.round(v * 100) / 100;
  let xy = 0, xx = 0, yy = 0;
  for (let i = 0; i < n; i++) { const p = ax.v[i] - mx, q = ay.v[i] - my; xy += p * q; xx += p * p; yy += q * q; }
  const tail = (k) => ({ "$/MWh": "", "$/MW": "", Celsius: "", "%": "_pct", "t CO2-e/MWh": "_tonnes_per_mwh" })[KIND[of[k].kind] ? KIND[of[k].kind][0] : ""] ?? "_mw", [mX, mY] = of.map((x) => x.measure);
  const edges = [1, 2, 3].map((k) => ax.sorted[Math.floor((k * n) / 4)]), held = [[], [], [], []], ends = held.map(() => [Infinity, -Infinity]);
  for (let i = 0; i < n; i++) { const x = ax.v[i], k = x < edges[0] ? 0 : x < edges[1] ? 1 : x < edges[2] ? 2 : 3; held[k].push(ay.v[i]); if (x < ends[k][0]) ends[k][0] = x; if (x > ends[k][1]) ends[k][1] = x; }
  const quarters = n < 20 ? [] : ["lowest", "second", "third", "highest"].flatMap((name, k) => { const v = Float64Array.from(held[k]).sort(); return v.length ? [{ ...(of[1].region ? { region: of[1].region } : {}), quarter: `${name}, by ${words(mX).toLowerCase()}`, [`${mX}_from${tail(0)}`]: r2(ends[k][0]), [`${mX}_to${tail(0)}`]: r2(ends[k][1]), [`average_${mY}${tail(1)}`]: r2(v.reduce((s, x) => s + x, 0) / v.length), [`middle_${mY}${tail(1)}`]: r2(v[Math.floor(v.length / 2)]) }] : []; });
  return { correlation: xx && yy ? r2(xy / Math.sqrt(xx * yy)) : null, about_correlation: "from -1 to 1; it doesn't show that one caused the other, and a few extreme figures can make it small", ...(quarters.length ? { quarters } : {}), [`highest_${mY}${tail(1)}`]: r2(ay.sorted[n - 1]), [`lowest_${mY}${tail(1)}`]: r2(ay.sorted[0]) };
}
