// A chart of anything interval_stats works out (src/more/interval_stats.js), for replies on X: bars or lines, a mark for each
// row. As in botchart.js, the model says what to draw and never gives a number.
import { BOX, FUELS, H, LINES, MONTHS, W, clock, f1, frame, ticks } from "./botchart.js";

export const STATS_CHART = { type: "function", function: { name: "chart_stats",
  description: "Draw a chart of what interval_stats works out, attached to your reply as a picture: for any measure, share, power station, condition or hours of the day. Give the inputs you'd give interval_stats (use group_by for what goes along the bottom: hour for an average day, each_hour for hours one after another, day, month, quarter, year), and which figure to plot. A line or colour for each region, measure or span of hours, six at most. Its answer has the figures too, so you needn't call interval_stats as well. Then call send_reply with one short sentence that gives the main figure.",
  parameters: { type: "object", required: ["inputs", "kind"], properties: {
    inputs: { type: "object", description: "interval_stats inputs, such as {\"measure\": \"coal share\", \"region\": \"nem\", \"from\": \"2015\", \"to\": \"2026\", \"group_by\": \"year\"}." },
    kind: { type: "string", enum: ["bars", "lines"], description: "bars for up to about 40 things to compare; lines for something over time or through the day." },
    plot: { type: "string", description: "Optional: the figure to plot, as the rows name it, such as average_price, hours, share_of_time_pct, energy_mwh, average_daily_gap. Defaults to the average, or the share." },
    title: { type: "string", description: "A plain title of up to 60 characters, without figures, such as: South Australia: hours below zero, by month." } } } } };

const UNITS = [[/^(average_daily|widest|narrowest|.*price|.*gap|weighted_average|cap_payout|standard)/, "$/MWh", true], [/pct$/, "%"], [/_mwh$/, "MWh"], [/mw$/, "MW"], [/tonnes_per/, "t/MWh"], [/^(hours|longest|most_hours)/, "hours"], [/^days/, "days"], [/^intervals/, "intervals"], [/dollars$/, "$", true]];
const MAIN = ["average_price", "share_pct", "average_gap", "tonnes_per_mwh", "hours_at_limit", "average_mw", "cap_payout_average", "hours"];
const MORE = ["#7fa6e3", "#eea23a", "#6dd3bd", "#e05c8a", "#b79cf2", "#fff59e"];
const SAID = { price: "Price", demand: "Demand", rooftop: "Rooftop solar", solar: "Solar farms", battery: "Batteries", net_imports: "Net imports", wind_and_solar: "Wind and solar farms", all_solar: "Solar farms and rooftop", coal_and_gas: "Coal and gas", wind_solar_and_rooftop: "Wind and all solar", underlying_demand: "Demand with rooftop added back", residual_demand: "Demand less wind and solar farms" };
const words = (m) => SAID[m] || (m[0].toUpperCase() + m.slice(1)).replace(/_/g, " ");
const short = (p) => {
  let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):00)?/.exec(p))) return m[4] ? `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)} ${clock(Number(m[4]) * 60)}` : `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)}`;
  if ((m = /^(\d{4})-(\d{2})$/.exec(p))) return `${MONTHS[m[2] - 1].slice(0, 3)} ${m[1]}`;
  if ((m = /^(\d{2}):00-\d{2}:00$/.exec(p))) return clock(Number(m[1]) * 60);
  if ((m = /^(\d{4}) (Q\d)$/.exec(p))) return `${m[2]} ${m[1]}`;
  return p.replace(/^financial year /, "").replace(/^(\w)(\w+) (\d{4})/, (a, b, c, d) => `${b.toUpperCase()}${c} ${d}`);
};

// Too many rows to read: each line's highest, lowest and average.
const brief = (rows, field) => {
  const by = new Map();
  for (const x of rows) { const k = [x.region, x.station, x.units && x.units.join(" "), x.measure].filter(Boolean).join(", "); by.set(k, [...(by.get(k) || []), x]); }
  return [...by.values()].map((l) => {
    const n = l.filter((x) => typeof x[field] === "number"), hi = n.reduce((a, x) => (x[field] > a[field] ? x : a)), lo = n.reduce((a, x) => (x[field] < a[field] ? x : a));
    return { ...(l[0].region ? { region: l[0].region } : {}), ...(l[0].station ? { station: l[0].station, units: l[0].units } : {}), measure: l[0].measure, [`average_of_${field}`]: Math.round((100 * n.reduce((a, x) => a + x[field], 0)) / n.length) / 100, highest: hi[field], highest_in: hi.period, lowest: lo[field], lowest_in: lo.period, points: n.length };
  });
};

export async function chartStats(args, call) {
  const inputs = args.inputs && typeof args.inputs === "object" ? args.inputs : null;
  if (!inputs || !["bars", "lines"].includes(args.kind)) return { error: "Give inputs (an object with interval_stats' inputs) and kind (bars or lines)." };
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
  const rows = b.answer.rows, field = args.plot || MAIN.find((f) => rows.some((x) => typeof x[f] === "number"));
  if (!rows.some((x) => typeof x[field] === "number")) return { error: `The rows have no ${field}. They have: ${Object.keys(rows[0]).filter((k) => typeof rows[0][k] === "number").join(", ")}.` };
  // What tells the lines apart: whichever of these differ.
  const parts = { region: (x) => (x.region || "").replace("the NEM", "The NEM"), station: (x) => (x.units && x.units.length === 1 ? x.units[0] : x.station || ""), interconnector: (x) => x.interconnector || "", measure: (x) => words(x.measure), hours_of_day: (x) => x.hours_of_day || "" };
  const differ = Object.keys(parts).filter((k) => new Set(rows.map(parts[k])).size > 1), flat = b.answer.group_by === "none", along = flat ? differ[0] || "region" : null;
  const nameOf = (x) => differ.filter((k) => k !== along).map((k) => parts[k](x)).join(", "), xs = [...new Set(rows.map((x) => (flat ? parts[along](x) : x.period)))];
  if (!flat && b.answer.group_by !== "hour" && !args.inputs.sort) xs.sort((p, q) => (/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun|summer|autumn|winter|spring|week)/.test(p) ? 0 : p < q ? -1 : p > q ? 1 : 0));
  if (b.answer.group_by === "hour") xs.sort();
  const names = [...new Set(rows.map(nameOf))];
  if (names.length > 6) return { error: `That is ${names.length} lines; a chart holds six. Ask for fewer regions, measures or hours.` };
  if (args.kind === "bars" && xs.length * names.length > 80) return { error: `That is ${xs.length * names.length} bars: use lines, or group by something longer.` };
  const byRegion = differ.filter((k) => k !== along).join() === "region", colours = names.map((n, i) => {
    if (byRegion) { const k = Object.keys(LINES).find((q) => ({ nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria", nem: "The NEM" })[q] === n); if (k) return LINES[k]; }
    const x = rows.find((q) => nameOf(q) === n), f = differ.filter((k) => k !== along).join() === "measure" && FUELS.find(([k]) => k === x.measure);
    return f ? f[2] : x.measure === "renewables" && differ.includes("measure") ? "#2fa866" : MORE[i % MORE.length];
  });
  const val = new Map(rows.map((x) => [`${nameOf(x)}|${flat ? parts[along](x) : x.period}`, typeof x[field] === "number" ? x[field] : null])), all = [...val.values()].filter((v) => v !== null);
  const [, unit, dollars] = UNITS.find(([re]) => re.test(field)) || [null, "", false], top = Math.max(...all.map(Math.abs)), scale = (unit === "MWh" || unit === "MW") && top >= 20000 ? (unit === "MWh" && top >= 2e6 ? 1e6 : 1000) : 1;
  const said = scale === 1e6 ? "TWh" : scale === 1000 ? (unit === "MWh" ? "GWh" : "GW") : unit, ys = ticks(Math.min(0, ...all) / scale, Math.max(...all, 0) / scale || 1), y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b);
  const wide = (W - BOX.l - BOX.r) / xs.length, mid = (i) => BOX.l + (i + 0.5) * wide;
  let marks = "";
  if (args.kind === "bars") {
    const each = (wide * 0.82) / names.length;
    xs.forEach((p, i) => names.forEach((n, j) => { const v = val.get(`${n}|${p}`); if (v == null) return; const a = y(0), c = y(v / scale); marks += `<rect x="${f1(BOX.l + i * wide + wide * 0.09 + j * each)}" y="${f1(Math.min(a, c))}" width="${f1(Math.max(1, each - 1))}" height="${f1(Math.abs(a - c))}" fill="${colours[j]}"/>`; }));
  } else {
    names.forEach((n, j) => { let d = "", on = false; xs.forEach((p, i) => { const v = val.get(`${n}|${p}`); if (v == null) { on = false; return; } d += `${on ? "L" : "M"}${f1(mid(i))} ${f1(y(v / scale))}`; on = true; }); marks += `<path d="${d}" fill="none" stroke="${colours[j]}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>`; });
  }
  const longest = Math.max(...xs.map((p) => short(p).length)), every = Math.max(1, Math.ceil(xs.length / Math.floor((W - BOX.l - BOX.r) / (longest * 11.5 + 18))));
  const under = xs.map((p, i) => [mid(i), short(p), i]).filter(([, , i]) => i % every === 0).map(([a, l]) => [a, l, "middle"]);
  const only = (k) => { const v = [...new Set(rows.map(parts[k]))]; return v.length === 1 ? v[0] : ""; };
  const place = only("station") || only("interconnector") || only("region") || (differ.includes("region") ? "By state" : ""), title = String(args.title || "").replace(/[<>]/g, "").trim().slice(0, 64) || `${place ? `${place}: ` : ""}${words(rows[0].measure).toLowerCase()}`;
  const when = b.answer.from === b.answer.to ? b.answer.from : `${b.answer.from} to ${b.answer.to}`, day = (s) => s.replace(/(\d{4})-(\d{2})-(\d{2})/g, (a, q, m, d) => `${Number(d)} ${MONTHS[m - 1]} ${q}`);
  const sub = [day(when), only("hours_of_day"), inputs.only_when ? `only when ${inputs.only_when}` : "", inputs.only_days_when ? `only days when ${inputs.only_days_when}` : "", field === "share_pct" ? `share of ${rows[0].share_of}`.replace("_", " ") : field.replace(/_/g, " ").replace(/ mwh$| mw$| pct$/, "").replace("tonnes per", "emissions intensity")].filter(Boolean).map((x) => x[0].toUpperCase() + x.slice(1)).join(". ").slice(0, 105);
  const svg = frame({ title, sub: `${sub}. NEM time`, unit: said, ys, y, xs: under, key: names.length > 1 ? names.map((n, i) => [colours[i], n]) : [[colours[0], names[0] || words(rows[0].measure)]], marks: { over: marks }, dollars: dollars && said !== "$" ? true : dollars });
  return { chart: { svg, alt: `${title}. ${sub}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${sub}`, plotted: field, ...b.answer, ...(rows.length > 200 ? { rows: brief(rows, field) } : {}) } };
}
