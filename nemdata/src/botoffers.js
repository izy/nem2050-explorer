// The capacity a fuel's units offered the market (MAXAVAIL in their final bids), added up for a state or the NEM, by month, quarter or
// year, as rows like interval_stats': for chart_stats, which can draw it beside a price or an output. It's from the monthly statistics of
// every unit, which hold each unit's average MW on offer, up to its MAXAVAIL, over every 5 minutes of the month.
const NAMED = /^(coal|gas|hydro|battery|wind|solar)[ _]+(?:max(?:imum)?[ _]*)?(?:avail(?:able|ability)?)(?:[ _]+capacity)?$/i, STATES = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
export const FIRST_MONTH = "2009-07";
export const MOST_MONTHS = 240, AT_ONCE = 8;
const monthsIn = (from, to) => { const out = []; for (let [y, m] = from.split("-").map(Number); ; m === 12 ? (y++, (m = 1)) : m++) { const k = `${y}-${String(m).padStart(2, "0")}`; if (k > to || out.length > MOST_MONTHS) return out; out.push(k); } };
const PERIOD = { month: (m) => m, quarter: (m) => `${m.slice(0, 4)} Q${Math.ceil(m.slice(5) / 3)}`, year: (m) => m.slice(0, 4), none: () => "whole period" };

// The measures of a list that are capacity on offer, and the rest.
export function splitOffers(measure) {
  const all = String(measure || "").split(",").map((x) => x.trim()).filter(Boolean), offers = all.filter((x) => NAMED.test(x));
  return { offers: offers.map((x) => NAMED.exec(x)[1].toLowerCase()), rest: all.filter((x) => !NAMED.test(x)), first: all.length > 0 && NAMED.test(all[0]) };
}

// held keeps each month's figures for a second question of the same months (the whole time's average).
export async function offered(fuels, inputs, call, now, held = new Map()) {
  const by = inputs.group_by || "none", extra = Object.keys(inputs).filter((k) => !["measure", "region", "from", "to", "group_by"].includes(k) && inputs[k] != null && inputs[k] !== "");
  if (!PERIOD[by] || extra.length) return { error: `The capacity on offer is worked out for whole months: group by month, quarter or year, with no ${extra.length ? extra.join(" or ") : "shorter time"}.` };
  const today = new Date((now || Date.now()) + 10 * 3600e3).toISOString().slice(0, 10), from = String(inputs.from || "").slice(0, 4) + (/^\d{4}-\d{2}/.test(inputs.from) ? inputs.from.slice(4, 7) : "-01"), end = String(inputs.to || inputs.from || ""), to = [/^\d{4}$/.test(end) ? `${end}-12` : end.slice(0, 7), today.slice(0, 7)].sort()[0];
  if (!/^\d{4}-\d{2}$/.test(from) || !/^\d{4}-\d{2}$/.test(to) || from > to) return { error: "Give from and to as YYYY-MM." };
  const start = from < FIRST_MONTH ? FIRST_MONTH : from, months = monthsIn(start, to);
  if (months.length > MOST_MONTHS) return { error: `Up to ${MOST_MONTHS} months at once.` };
  const asked = String(inputs.region || "nem").toLowerCase(), states = /^(all|each|every)/.test(asked) ? Object.keys(STATES) : asked.split(",").map((x) => x.trim()).filter(Boolean);
  if (states.some((s) => s !== "nem" && !STATES[s])) return { error: "region is nsw, qld, sa, tas, vic, nem or all." };
  const wanted = months.flatMap((m) => fuels.map((f) => [m, f])).filter(([m, f]) => !held.has(`${m}|${f}`));
  for (let i = 0; i < wanted.length; i += AT_ONCE) {
    await Promise.all(wanted.slice(i, i + AT_ONCE).map(async ([m, f]) => {
      const units = [];
      let covers = null;
      for (let page = 1; page && page <= 5;) {
        const r = await call("rank_units", { fuel: f, month: m, ...(states.length === 1 && states[0] !== "nem" ? { region: states[0] } : {}), ...(page > 1 ? { page } : {}) }), a = ((r && r.structuredContent) || JSON.parse(r.content[0].text)).answer;
        if (!a) break;
        units.push(...a.rows); covers = (a.months && a.months[0]) || covers; page = a.next_page;
      }
      held.set(`${m}|${f}`, covers && covers.offers_to ? { units: units.filter((u) => u.kind !== "load" && Array.isArray(u.offered_mw_by_range)).map((u) => [u.region, u.offered_mw_by_range.reduce((s, v) => s + (v || 0), 0)]), to: covers.offers_to, days: (Date.parse(`${covers.offers_to}:00Z`) - Date.parse(`${m}-01T00:00:00Z`)) / 864e5 } : null);
    }));
  }
  const rows = [], round = (v) => Math.round(v * 10) / 10;
  let newest = "";
  for (const f of fuels) for (const s of states) {
    const groups = new Map();
    for (const m of months) {
      const x = held.get(`${m}|${f}`);
      if (!x || !(x.days > 0)) continue;
      if (x.to > newest) newest = x.to;
      const g = groups.get(PERIOD[by](m)) || { mw: 0, days: 0 }, mine = x.units.filter(([r]) => s === "nem" || r === STATES[s]);
      g.mw += mine.reduce((t, [, v]) => t + v, 0) * x.days; g.days += x.days; groups.set(PERIOD[by](m), g);
    }
    for (const [period, g] of groups) rows.push({ region: s === "nem" ? "the NEM" : STATES[s], measure: `${f}_available`, period, average_mw: round(g.mw / g.days), days: Math.round(g.days) });
  }
  if (!rows.some((r) => r.average_mw > 0)) return { error: `No offers from ${fuels.join(" or ")} units on hand for that place and time. They begin in July 2009.` };
  const last = new Date(Date.parse(`${newest}:00Z`) - 1).toISOString().slice(0, 10);
  return { answer: { from: `${start}-01`, to: last, group_by: by, rows, about_available: `The average, over every 5 minutes, of the maximum availability (MAXAVAIL) in the units' final bids, added up: what they told the market they could run at. A unit that offered nothing counts as zero.${fuels.some((f) => /wind|solar/.test(f)) ? " Wind and solar farms mostly bid their full size whatever the weather, so theirs says little about what they could make." : ""}${months.some((m) => m >= "2021-03" && m <= "2024-07") ? " March 2021 to July 2024 is rebuilt from AEMO's record of every bid and rebid." : ""}` } };
}

// What interval_stats' inputs ask for, with capacity on offer among the measures: that from the units' bids and the rest from
// interval_stats, whichever was named first staying first.
export async function withOffers(inputs, call, now, held) {
  const { offers, rest, first } = splitOffers(inputs.measure), stats = async (a) => { const r = await call("interval_stats", a); return (r && r.structuredContent) || JSON.parse(r.content[0].text); };
  if (!offers.length) return stats(inputs);
  const x = await offered(offers, inputs, call, now, held);
  if (x.error || !rest.length) return x;
  const y = await stats({ ...inputs, measure: rest.join(", ") });
  return y.error || !y.answer ? y : { ...y, answer: { ...x.answer, ...y.answer, rows: first ? [...x.answer.rows, ...y.answer.rows] : [...y.answer.rows, ...x.answer.rows] } };
}
