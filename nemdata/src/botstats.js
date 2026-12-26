// A chart of anything interval_stats works out (src/more/interval_stats.js), for replies on X: bars or lines, a mark for each
// row, or a scatter of one measure against another. As in botchart.js, the model says what to draw and never gives a number.
import { BLUE, BOX, FUELS, GREY, H, LINES, T, W, along, f1, frame, lineOf, pair, room, rules, sheet, ticks } from "./botchart.js";
import { MONTHS, STATES, asObject, capital, clock, figure, headOf, hoursSaid, placesFor, plant, spanSaid, titleOf, unitOf, widthOf, words } from "./botlabels.js";

export const STATS_CHART = { type: "function", function: { name: "chart_stats",
  description: "Draw a chart of what interval_stats works out, attached to your reply as a picture: for any measure, share, power station, condition or hours of the day; or a scatter of one measure against another. Give the inputs you'd give interval_stats (use group_by for what goes along the bottom: hour for an average day, each_hour for hours one after another, day, month, quarter, year), and which figure to plot. A line or colour for each region, measure or span of hours, six at most; two measures with different units (price and demand, or a battery's output and the price) become two charts, one above the other. Its answer has the figures too, so you needn't call interval_stats as well. Then call send_reply with one short sentence that gives the main figure.",
  parameters: { type: "object", required: ["inputs", "kind"], properties: {
    inputs: { type: "object", description: "interval_stats inputs, such as {\"measure\": \"coal share\", \"region\": \"nem\", \"from\": \"2015\", \"to\": \"2026\", \"group_by\": \"year\"}. For a scatter: two measures and one state, such as {\"measure\": \"residual_demand, price\", \"region\": \"nsw\", \"from\": \"2026-07\", \"to\": \"2026-09\", \"days\": \"weekdays\", \"group_by\": \"each_hour\"}: the first goes along the bottom, with a dot for each hour, each day (group_by day) or each 5 minutes (no group_by)." },
    kind: { type: "string", enum: ["bars", "lines", "scatter"], description: "bars for up to about 40 things to compare; lines for something over time or through the day; scatter for one measure against another." },
    plot: { type: "string", description: "Optional: the figure to plot, as the rows name it, such as average_price, hours, share_of_time_pct, energy_mwh, average_daily_gap. Defaults to the average, or the share." },
    title: { type: "string", description: "A plain title of up to 60 characters, without figures, such as: South Australia: hours below zero, by month." } } } } };

export const MAIN = ["average_price", "share_pct", "average_gap", "tonnes_per_mwh", "hours_at_limit", "average_mw", "average_change_mw", "average_price_change", "average_gap_change", "average_change_pct_points", "average_change_tonnes_per_mwh", "average_temperature_change", "cap_payout_average", "average_temperature", "hours"];
const MORE = ["#7fa6e3", "#eea23a", "#6dd3bd", "#e05c8a", "#b79cf2", "#fff59e"];
// A frequency service is priced for each MW of it, for an hour; energy for each MWh.
const SERVICE = /^(raise|lower)_/;
const axisUnit = (field, measure = "") => { const [unit, dollars] = unitOf(field); return [SERVICE.test(measure) && unit === "$/MWh" ? "$/MW" : unit || (/^(hours|longest|most_hours)/.test(field) ? "hours" : /^days/.test(field) ? "days" : /^intervals/.test(field) ? "intervals" : ""), dollars]; };
const short = (p) => {
  let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):00)?/.exec(p))) return m[4] ? `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)} ${clock(Number(m[4]) * 60)}` : `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)}`;
  if ((m = /^(\d{4})-(\d{2})$/.exec(p))) return `${MONTHS[m[2] - 1].slice(0, 3)} ${m[1]}`;
  if ((m = /^(\d{2}):00-\d{2}:00$/.exec(p))) return clock(Number(m[1]) * 60);
  if ((m = /^(\d{4}) (Q\d)$/.exec(p))) return `${m[2]} ${m[1]}`;
  return p.replace(/^financial year /, "").replace(/^(\w)(\w+) (\d{4})/, (a, b, c, d) => `${b.toUpperCase()}${c} ${d}`);
};
export const inDollars = (condition) => condition.replace(/^((?:the day's \w+ )?price\b.* (?:below|above|equal to) )(-?)(\d[\d.]*)$/, "$1$2$$$3");
// What a picture of interval_stats' figures covers, in words: the dates, the hours, the days and any condition.
export const covers = (a, hours = "") => [spanSaid(a.from, a.to), hours ? hours.split(", ").map(hoursSaid).join(" and ") : "", a.days_counted || "", a.months_counted ? `only ${a.months_counted}` : "", ...(a.counted_only_when || []).map((c) => `only when ${inDollars(c)}`), ...(a.counted_only_days_when || []).map((c) => `only days when ${inDollars(c)}`)].filter(Boolean).map(capital);
// A measure in words, with what it's a share of or whose it is: Coal, share of generation.
export const measureSaid = (x) => `${words(x.measure)}${x.less ? `, less ${x.less}'s` : x.and ? ` with ${x.and}` : ""}`;
export const shareSaid = (x) => `share of ${String(x.share_of || "generation").replace(/_/g, " ")}`;
export const unitsSaid = (x) => (x.station || x.units ? `${plant(x.station || x.units[0])}${x.units && x.units.length === 1 && x.station ? ` (${x.units[0]})` : ""}` : "");
// Periods in the order they come: those named by date sort as they are; days of the week and hours keep the tool's order.
export const inOrder = (list) => (list.every((p) => /^(\d{4}|financial year)/.test(p)) ? [...list].sort() : list.every((p) => /^\d\d:/.test(p)) ? [...list].sort() : list);

// Too many rows to read: each line's highest, lowest and average.
const brief = (rows, field) => {
  const by = new Map();
  for (const x of rows) { const k = [x.region, x.station, x.units && x.units.join(" "), x.measure].filter(Boolean).join(", "); by.set(k, [...(by.get(k) || []), x]); }
  return [...by.values()].map((l) => {
    const n = l.filter((x) => typeof x[field] === "number"), hi = n.reduce((a, x) => (x[field] > a[field] ? x : a)), lo = n.reduce((a, x) => (x[field] < a[field] ? x : a));
    return { ...(l[0].region ? { region: l[0].region } : {}), ...(l[0].station ? { station: l[0].station, units: l[0].units } : {}), measure: l[0].measure, [`average_of_${field}`]: Math.round((100 * n.reduce((a, x) => a + x[field], 0)) / n.length) / 100, highest: hi[field], highest_in: hi.period, lowest: lo[field], lowest_in: lo.period, points: n.length };
  });
};

// Whose figures a picture has: temperatures are Open-Meteo's to be credited.
export const dataOf = (a) => (a.weather_credit ? "AEMO, Open-Meteo.com" : undefined);
export async function chartStats(args, call) {
  const inputs = asObject(args.inputs);
  if (!inputs || !["bars", "lines", "scatter"].includes(args.kind)) return { error: "Give inputs (an object with interval_stats' inputs) and kind (bars, lines or scatter)." };
  if (args.kind === "scatter") return scatter(args, inputs, call);
  const get = async (a) => { const r = await call("interval_stats", a); return (r && r.structuredContent) || JSON.parse(r.content[0].text); };
  let b;
  const isDate = /^\d{4}-\d{2}-\d{2}$/, ends = [inputs.from, inputs.to || inputs.from];
  if (inputs.group_by === "each_hour" && ends.every((d) => isDate.test(d || "")) && ends[1] > ends[0]) {   // more hours than one answer holds: a few days at a time
    const at = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10), step = Math.max(1, Math.floor(8 / Math.max(1, String(inputs.measure).split(",").length * String(inputs.region || "x").split(",").length)));
    if ((Date.parse(ends[1]) - Date.parse(ends[0])) / 864e5 / step > 12) return { error: "That's too many hours for one chart: group by day." };
    for (let d = ends[0]; d <= ends[1]; d = at(d, step)) { const x = await get({ ...inputs, from: d, to: [at(d, step - 1), ends[1]].sort()[0] }); if (x.error || !x.answer) { if (b) continue; b = x; break; } if (!b) b = x; else { b.answer.rows.push(...x.answer.rows); b.answer.to = x.answer.to; } }
    if (b.answer) delete b.answer.whole_period;
  } else b = await get(inputs);
  if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 400) };
  const rows = b.answer.rows, measures = [...new Set(rows.map((x) => x.measure))], has = (m, f) => rows.some((x) => x.measure === m && typeof x[f] === "number");
  // Each measure's own figure: the one asked for if it has it, or its average or share.
  const fieldOf = new Map(measures.map((m) => [m, args.plot && has(m, args.plot) ? args.plot : MAIN.find((f) => has(m, f))]).filter(([, f]) => f)), fields = [...new Set(fieldOf.values())];
  if (!fields.length || (args.plot && !fields.includes(args.plot))) return { error: `The rows have no ${args.plot || "figures"}. They have: ${Object.keys(rows[0]).filter((k) => typeof rows[0][k] === "number").join(", ")}.` };
  const kinds = [...new Set([...fieldOf].map(([m, f]) => axisUnit(f, m)[0]))];
  if (kinds.length > 2) return { error: `Those are ${kinds.length} different units (${kinds.join(", ")}); a picture holds two charts. Ask for fewer measures.` };
  // What tells the lines apart: whichever of these differ.
  const parts = { region: (x) => (x.region || "").replace("the NEM", "The NEM"), station: unitsSaid, interconnector: (x) => x.interconnector || "", measure: measureSaid, hours_of_day: (x) => (x.hours_of_day ? hoursSaid(x.hours_of_day) : "") };
  const differIn = (list) => Object.keys(parts).filter((k) => new Set(list.map(parts[k])).size > 1), flat = b.answer.group_by === "none", along1 = flat ? differIn(rows)[0] || "region" : null;
  let xs = [...new Set(rows.map((x) => (flat ? parts[along1](x) : x.period)))];
  if (!flat && !inputs.sort) xs = inOrder(xs);
  const wide = (W - BOX.l - BOX.r) / xs.length, mid = (i) => BOX.l + (i + 0.5) * wide, taken = new Map();
  // One chart for each unit: its lines or bars, their names and colours, and the size of unit that suits them.
  const charts = kinds.map((kind, k) => {
    const mine = rows.filter((x) => fieldOf.has(x.measure) && axisUnit(fieldOf.get(x.measure), x.measure)[0] === kind), differ = differIn(mine).filter((p) => p !== along1), of = (x) => fieldOf.get(x.measure);
    const nameOf = (x) => differ.map((p) => parts[p](x)).filter(Boolean).join(", "), names = [...new Set(mine.map(nameOf))], only = differ.join();
    const colours = names.map((n) => {
      if (names.length === 1 && kinds.length > 1) { const c = MORE[taken.size % MORE.length]; taken.set(`chart ${k}`, c); return c; }   // two charts: a colour for each measure
      const x = mine.find((q) => nameOf(q) === n), f = only === "measure" && FUELS.find(([q]) => q === x.measure), r = only === "region" && Object.keys(LINES).find((q) => ({ nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria", nem: "The NEM" })[q] === n);
      if (!taken.has(n)) taken.set(n, r ? LINES[r] : f ? f[2] : x.measure === "renewables" && differ.includes("measure") ? "#2fa866" : MORE[taken.size % MORE.length]);
      return taken.get(n);
    });
    const val = new Map(mine.map((x) => [`${nameOf(x)}|${flat ? parts[along1](x) : x.period}`, typeof x[of(x)] === "number" ? x[of(x)] : null])), all = [...val.values()].filter((v) => v !== null), top = Math.max(...all.map(Math.abs));
    const [unit, dollars] = axisUnit(of(mine[0]), mine[0].measure), scale = (unit === "MWh" || unit === "MW") && top >= 20000 ? (unit === "MWh" && top >= 2e6 ? 1e6 : 1000) : 1;
    return { names, colours, differ, dollars, unit: scale === 1e6 ? "TWh" : scale === 1000 ? (unit === "MWh" ? "GWh" : "GW") : unit, lo: Math.min(0, ...all) / scale, hi: Math.max(...all, 0) / scale || 1, at: (n, p) => { const v = val.get(`${n}|${p}`); return v == null ? null : v / scale; },
      name: `${[...new Set(mine.map((x) => (unitsSaid(x) ? `${plant(x.station || x.units[0])}'s ${measureSaid(x).toLowerCase()}` : `${measureSaid(x)}${x.share_of ? `, ${shareSaid(x)}` : ""}`)))].slice(0, 2).map((x, i) => (i ? x.toLowerCase() : x)).join(" and ")}${mine[0].measure === "output" && Math.min(...all) < 0 ? " (below zero: charging)" : ""}` };
  });
  const most = Math.max(...charts.map((c) => c.names.length));
  if (most > 6) return { error: `That is ${most} lines; a chart holds six. Ask for fewer regions, measures or hours.` };
  if (args.kind === "bars" && xs.length * most > 80) return { error: `That is ${xs.length * most} bars: use lines, or group by something longer.` };
  const marksOf = (c, y) => (args.kind === "bars"
    ? xs.map((p, i) => c.names.map((n, j) => { const v = c.at(n, p), each = (wide * 0.82) / c.names.length; if (v === null) return ""; const from = y(0), to = y(v); return `<rect x="${f1(BOX.l + i * wide + wide * 0.09 + j * each)}" y="${f1(Math.min(from, to))}" width="${f1(Math.max(1, each - 1))}" height="${f1(Math.abs(from - to))}" fill="${c.colours[j]}"/>`; }).join("")).join("")
    : c.names.map((n, j) => lineOf(xs.map((p, i) => ({ at: i, v: c.at(n, p) })), mid, y, c.colours[j])).join(""));
  // Hours one after another are marked at each midnight, where there are a few days of them; anything else, as many as fit.
  const nights = b.answer.group_by === "each_hour" ? xs.map((p, i) => [p, i]).filter(([p]) => / 00:00-/.test(p)) : [], marked = nights.length > 2 ? nights.map(([p, i]) => [mid(i), short(p.slice(0, 10)), "middle"]) : xs.map((p, i) => [mid(i), short(p), "middle"]);
  const longest = Math.max(...marked.map((x) => widthOf(x[1], 22))), step = (marked.length > 1 ? marked[1][0] - marked[0][0] : W), every = Math.max(1, Math.ceil((longest + 22) / step)), under = marked.filter((x, i) => i % every === 0);
  const only = (k) => { const v = [...new Set(rows.map(parts[k]).filter(Boolean))]; return v.length === 1 ? v[0] : ""; };
  const plants = [...new Set(rows.map((x) => (x.station || x.units ? plant(x.station || x.units[0]) : "")))], place = only("station") || (plants.length === 1 && plants[0]) || only("interconnector") || only("region"), what = [...new Set(rows.map((x) => words(x.measure)))].slice(0, 2).join(" and ").toLowerCase();
  const title = titleOf(args.title, [inputs, xs.length], place ? `${place}: ${what}` : `${capital(what)}${new Set(rows.map(parts.region)).size > 1 ? " by state" : ""}`);
  const figureSaid = fields.length > 1 ? "" : fields[0] === "share_pct" ? shareSaid(rows[0]) : fields[0] === "tonnes_per_mwh" ? "emissions intensity" : fields[0].replace(/_/g, " ").replace(/ mwh$| mw$| pct$/, "");
  const sub = [...covers(b.answer, only("hours_of_day") ? rows[0].hours_of_day : ""), capital(figureSaid)].filter(Boolean).join(". "), info = { title, sub: `${sub}. NEM time`, xs: under, data: dataOf(b.answer) };
  let svg;
  if (charts.length === 1) {
    const [c] = charts, ys = ticks(c.lo, c.hi), y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b);
    svg = frame({ ...info, unit: c.unit, ys, y, key: c.names.length > 1 ? c.names.map((n, i) => [c.colours[i], n]) : [[c.colours[0], c.names[0] || (/^(hours|days|intervals|share_of_time)/.test(fields[0]) ? capital(figureSaid) : measureSaid(rows[0]))]], marks: { over: marksOf(c, y) }, dollars: c.dollars });
  } else {
    const key = new Map(charts.flatMap((c) => (c.names.length > 1 ? c.names.map((n, i) => [n, c.colours[i]]) : [])));
    svg = pair({ ...info, key: [...key].map(([n, c]) => [c, n]), panels: charts.map((c, i) => { const r = room(i, c.lo, c.hi); return { ...r, name: c.name, unit: c.unit, dollars: c.dollars, colour: c.names.length > 1 ? null : c.colours[0], marks: marksOf(c, r.y) }; }) });
  }
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}${charts.length > 1 ? `. Two charts, one above the other: ${charts.map((c) => c.name).join("; ")}` : ""}`, plotted: fields.join(", "), ...b.answer, ...(rows.length > 200 ? { rows: measures.filter((m) => fieldOf.has(m)).flatMap((m) => brief(rows.filter((x) => x.measure === m), fieldOf.get(m))) } : {}) } };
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
async function scatter(args, inputs, call) {
  const r = await call("interval_pairs", inputs), b = (r && r.structuredContent) || JSON.parse(r.content[0].text);
  if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 400) };
  const { xs, ys, of, ...a } = b.answer, n = xs.length;
  if (n < 3) return { error: `Only ${n} of them met that: too few for a scatter.` };
  if (n > MOST_PAIRS) return { error: "That's too many points for one picture: use group_by each_hour or day, or fewer months." };
  const where = (x) => (x.interconnector ? `${x.interconnector} flow towards ${x.towards}` : x.station ? `${unitsSaid(x)}: ${words(x.measure).toLowerCase()}` : `${measureSaid(x)}${x.share_of ? `, ${shareSaid(x)}` : ""}`), places = [...new Set(of.map((x) => x.region).filter(Boolean))];
  const axes = [xs, ys].map((v, k) => {
    const sorted = Float64Array.from(v).sort(), [unit, dollars = false] = KIND[of[k].kind] || ["MW"], [lo, hi] = reach(sorted), scale = unit === "MW" && Math.max(Math.abs(lo), Math.abs(hi)) >= 20000 ? 1000 : 1, marks = ticks(lo / scale, hi / scale, 6).filter((m) => m * scale >= lo && m * scale <= hi);
    return { v, sorted, dollars, scale, marks, unit: scale > 1 ? "GW" : unit, lo, hi, name: `${where(of[k])}${sorted[0] < 0 && of[k].interconnector ? " (below zero: the other way)" : sorted[0] < 0 && of[k].measure === "output" ? " (below zero: charging)" : ""}${places.length > 1 && of[k].region && !of[k].station ? `, ${STATES[of[k].region] || of[k].region}` : ""}` };
  });
  const [ax, ay] = axes, { top, foot, tall } = PLOT, wide = W - BOX.r - BOX.l, X = (v) => BOX.l + ((v - ax.lo) / (ax.hi - ax.lo)) * wide, Y = (v) => foot - ((v - ay.lo) / (ay.hi - ay.lo)) * (foot - top), into = (v, [lo, hi]) => Math.min(hi, Math.max(lo, v));
  const each = a.a_point_for_each, many = { "5 minutes": "5-minute intervals", hour: "hours", day: "days" }[each], region = Object.keys(STATES).indexOf(of[1].region || of[0].region), colour = places.length === 1 && region >= 0 ? Object.values(LINES)[region] : BLUE;
  const inside = [], out = { up: new Set(), down: new Set(), right: 0, left: 0, above: 0, below: 0 };
  for (let i = 0; i < n; i++) {
    const x = xs[i], y = ys[i], edge = Math.round(X(into(x, [ax.lo, ax.hi])) / 14) * 14;
    if (x > ax.hi) out.right++; else if (x < ax.lo) out.left++;
    if (y > ay.hi) { out.above++; out.up.add(edge); } else if (y < ay.lo) { out.below++; out.down.add(edge); } else if (x <= ax.hi && x >= ax.lo) inside.push(i);
  }
  // Up to 2,000 dots are each drawn. More are gathered into groups of near neighbours, the bigger the dot the more in it.
  const grouped = inside.length > MOST_DOTS;
  let dots = "";
  if (grouped) {
    const cells = new Map();
    for (const i of inside) { const k = Math.floor((X(xs[i]) - BOX.l) / CELL) * 1000 + Math.floor((Y(ys[i]) - top) / CELL); cells.set(k, (cells.get(k) || 0) + 1); }
    const counts = [...cells.values()].sort((p, q) => p - q), full = counts[Math.floor(0.97 * (counts.length - 1))];
    for (const [k, c] of cells) dots += `<circle cx="${BOX.l + (Math.floor(k / 1000) + 0.5) * CELL}" cy="${top + ((k % 1000) + 0.5) * CELL}" r="${f1(Math.max(2.2, Math.min(1, Math.sqrt(c / full)) * (CELL / 2)))}"/>`;
  } else for (const i of inside) dots += `<circle cx="${f1(X(xs[i]))}" cy="${f1(Y(ys[i]))}" r="${n <= 150 ? 8 : n <= 600 ? 6 : 5}"/>`;
  const up = (x, y) => `M${f1(x - 7)} ${f1(y + 6)}h14l-7 -12z`, down = (x, y) => `M${f1(x - 7)} ${f1(y - 6)}h14l-7 12z`, extreme = (k, v) => figure(v / axes[k].scale, placesFor([v / axes[k].scale], { dollars: axes[k].dollars }), axes[k]);
  const notes = [...(out.above ? [[up, `${out.above.toLocaleString("en-AU")} higher, up to ${extreme(1, ay.sorted[n - 1])}`]] : []), ...(out.below ? [[down, `${out.below.toLocaleString("en-AU")} lower, down to ${extreme(1, ay.sorted[0])}`]] : [])];
  let at = W - BOX.r, beyond = "";
  for (const [shape, said] of [...notes].reverse()) { beyond += T(at, top - 28, 22, said, { fill: GREY, anchor: "end" }); at -= widthOf(said, 22) + 16; beyond += `<path d="${shape(at, top - 36)}" fill="${colour}"/>`; at -= 34; }
  const aside = out.right + out.left ? `; ${(out.right + out.left).toLocaleString("en-AU")} further ${out.left ? "out" : "right"} not shown` : "";
  const key = grouped ? `The bigger the dot, the more ${many} it stands for: ${n.toLocaleString("en-AU")} in all${aside}` : `A dot for ${each === "5 minutes" ? "each 5 minutes" : `each ${each}`}: ${n.toLocaleString("en-AU")} in all${aside}`;
  const same = places.length === 1 ? places[0].replace("the NEM", "The NEM") : "", title = titleOf(args.title, [inputs, n], `${same ? `${same}: ` : ""}${brisk(of[1])} against ${brisk(of[0])}`), sub = covers(a, a.hours_of_day).join(". ");
  const body = `${T(40, top - 28, 24, `${ay.name}, ${ay.unit}`, { weight: 600 })}${beyond}${ax.marks.map((v) => `<line x1="${f1(X(v * ax.scale))}" x2="${f1(X(v * ax.scale))}" y1="${top}" y2="${foot}" stroke="${v === 0 ? "#7d858b" : "#1f2427"}" stroke-width="1.5"/>`).join("")}${rules(ay.marks, (v) => Y(v * ay.scale), ay.dollars)}<path d="M${BOX.l} ${top}V${foot}H${W - BOX.r}" fill="none" stroke="#4a5156" stroke-width="1.5"/>`
    + `<g fill="${colour}" fill-opacity="${grouped ? 0.85 : n <= 150 ? 0.8 : n <= 600 ? 0.6 : 0.45}">${dots}</g><path fill="${colour}" d="${[...out.up].map((x) => up(x, top - 8)).join("")}${[...out.down].map((x) => down(x, foot + 8)).join("")}"/>`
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
