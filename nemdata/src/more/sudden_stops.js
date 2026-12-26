// Coal units that went from a good output to nothing within ten minutes: one tool of the MCP server (see index.js), from the yearly
// files scripts/display/more/stops.py makes.
const FIRST = "2010-11-01", LIMIT = 40, MOST = 200;
const LOOKED = 45;   // days after its year that a file without looked_to was followed for
const NOTE = "Worked out from AEMO's reading of each unit's output every 5 minutes. AEMO publishes no list of trips, and the readings don't say why a unit stopped. A trip from under 60% of a unit's highest output, as coal often runs at midday, isn't here: a planned stop from low output looks the same.";
const NOT_COUNTED = "units that stopped from under 60% of their year's highest output, such as a trip at midday, when coal often runs low: so the newest stop here may not be the latest coal unit to stop";

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, regionList, r1, sum, nemToday, isDay, isMonth, lastOfMonth, addDays, plainName, hasName } = kit;
  const places = (v) => regionList(/^(?:the |whole )?nem$|^national$/i.test(String(v ?? "").trim()) ? null : v);
  // A reading at midnight is the day's last, 24:00.
  const midnight = (t) => (t && t.endsWith(" 00:00") ? `${addDays(t.slice(0, 10), -1)} 24:00` : t);
  const clock = (t) => Date.parse(`${t.slice(0, 10)}T00:00:00Z`) / 6e4 + Number(t.slice(11, 13)) * 60 + Number(t.slice(14, 16));   // minutes
  const span = (a, now) => {
    const one = (v, end) => { const x = String(v).trim(), d = /^\d{4}$/.test(x) ? `${x}-${end ? "12-31" : "01-01"}` : isMonth(x) ? (end ? lastOfMonth(x) : `${x}-01`) : x; if (!isDay(d)) throw new AskError("Give from and to as YYYY, YYYY-MM or YYYY-MM-DD."); return d; };
    const today = nemToday(now), from = a.from == null ? `${today.slice(0, 4)}-01-01` : one(a.from, false), to = a.to == null ? (a.from == null ? today : one(a.from, true)) : one(a.to, true);
    if (from > to) throw new AskError("from can't be later than to.");
    if (to < FIRST) throw new AskError("Readings of each unit begin on 1 November 2010.");
    return { from: from < FIRST ? FIRST : from, to: to > today ? today : to };
  };
  CHECK.sudden_stops = (a) => { places(a.region); span(a, Date.now()); if (a.limit != null && (a.limit < 1 || a.limit > MOST)) throw new AskError(`limit is 1 to ${MOST}.`); };

  tool("sudden_stops", "Coal units that stopped suddenly",
    "How often coal units tripped, or seem to have: each time a coal unit at 60% or more of its year's highest output was at nothing or next to it within ten minutes and stayed there for half an hour, with the MW lost, "
    + "when, and how long until it ran again, however long that was; counts and hours off by unit and by station. A planned stop runs down over an hour or more first. A trip from lower output, as at midday, isn't counted, so it can't say which coal unit was the latest to stop. Worked out from AEMO's 5-minute "
    + "readings, for the whole NEM, a state, a station or a unit, over days, months or years from 1 November 2010 to yesterday (for units off right now, planned_outages). AEMO publishes no list of trips, so this is the nearest thing to one. Gas, "
    + "hydro and batteries aren't in it: they go from full to nothing in minutes as a matter of course.",
    { from: { type: "string", description: "Optional: a year (YYYY), month (YYYY-MM) or day (YYYY-MM-DD). Defaults to this year so far." }, to: { type: "string", description: "Optional: the last year, month or day. Defaults to the end of from." },
      region: { type: "string", description: "Optional: nsw, qld, sa or vic, several separated by commas, or all or nem (the default). Tasmania has no coal." },
      station: { type: "string", description: "Optional: part of a power station's name, for example Bayswater or Callide." }, unit: { type: "string", description: "Optional: AEMO's unit code, for example BW01." },
      sort: { type: "string", enum: ["biggest", "newest", "longest"], description: "Optional: the order of the list: the most MW lost first (the default), the newest first, or the longest off first." },
      limit: { type: "integer", description: `Optional: how many to list, up to ${MOST}. Defaults to ${LIMIT}. The counts cover all of them.` } },
    [], async (env, args, seen, now) => {
      const { from, to } = span(args, now), asked = places(args.region), years = [], docs = [], listed = Object.values(((await read(env, "bids/units.json", seen)) || {}).units || {});
      if (asked.length === 1 && asked[0] === "tas") throw new AskError("Tasmania has no coal power stations: this covers coal units only.");
      for (let y = +from.slice(0, 4); y <= +to.slice(0, 4); y++) years.push(y);
      docs.push(...(await Promise.all(years.map((y) => read(env, `stops/${y}.json`, seen)))).filter(Boolean));
      if (!docs.length) throw new AskError(`No readings on hand from ${from} to ${to}: they run from 1 November 2010, and a day's come in the morning after.`);
      const last = docs.map((d) => d.last_day).sort().pop(), end = to > last ? last : to, st = plainName(args.station), un = String(args.unit || "").trim().toUpperCase();
      if (from > last) throw new AskError(`A day's readings come in the morning after: they are on hand to ${last}. For the coal units that are off right now, and since when, use planned_outages: coal_units_now.`);
      // The coal units that ran in those years, and where each is. What was asked for has to be among them: no stops isn't the same as no such unit.
      const at = new Map(listed.map((u) => [u.duid, { station: u.station, region: String(u.region).replace(/\d$/, "").toLowerCase(), coal: u.fuel === "coal" }]));
      for (const r of docs.flatMap((d) => d.stops)) at.set(r[0], { station: r[1], region: r[2], coal: true });
      for (const d of docs) for (const [u, r] of Object.entries(d.ran || {})) at.set(u, { station: r[0], region: r[1], coal: true });
      const ran = new Set(docs.flatMap((d) => Object.keys(d.highest).filter((u) => !d.ran || (d.ran[u] && d.ran[u][2] <= end && d.ran[u][3] >= from)))), when = `from ${from} to ${end}`, search = "Use search to find it.";
      if (un && !ran.has(un)) throw new AskError(!at.has(un) ? `No unit with the code "${args.unit}". ${search}` : at.get(un).coal ? `${un} (${at.get(un).station}) didn't run ${when}.` : `${un} (${at.get(un).station}) isn't a coal unit: this covers coal units only.`);
      if (st) {
        const named = [...at].filter(([, x]) => hasName(x.station, st)), coal = named.filter(([, x]) => x.coal);
        if (!named.length) throw new AskError(`No power station with "${args.station}" in its name. ${search}`);
        if (!coal.length) throw new AskError(`${named[0][1].station} has no coal units: this covers coal units only.`);
        if (!coal.some(([u]) => ran.has(u))) throw new AskError(`${coal[0][1].station} had no coal unit running ${when}.`);
        if (un && !coal.some(([u]) => u === un)) throw new AskError(`${un} is at ${at.get(un).station}, not "${args.station}".`);
      }
      const regs = asked.filter((r) => [...ran].some((u) => (at.get(u) || {}).region === r && (!un || u === un) && (!st || hasName(at.get(u).station, st))));
      if (!regs.length) throw new AskError(`No coal unit ran ${when} in ${asked.map((r) => REGIONS[r]).join(", ")}${un ? ` with the code ${un}` : st ? ` at a station with "${args.station}" in its name` : ""}.`);
      // A unit still off at the end of the last day looked at has its hours up to then.
      const all = docs.flatMap((d) => { const seenTo = [d.looked_to || addDays(d.last_day, LOOKED), addDays(nemToday(now), -1)].sort()[0]; return d.stops.map((r) => {
        const x = { unit: r[0], station: r[1], region: r[2], last: midnight(r[3]), mw: r[4], pct: r[5], minutes: r[6], back: midnight(r[7]), hours: r[8] };
        return x.back ? x : { ...x, still: seenTo, hours: r1((clock(`${seenTo} 24:00`) - clock(x.last) - x.minutes) / 60) };
      }); }).filter((x) => x.last.slice(0, 10) >= from && x.last.slice(0, 10) <= end && regs.includes(x.region) && (!st || hasName(x.station, st)) && (!un || x.unit === un))
        .map((x) => ({ ...x, within: Math.max(0, Math.min(x.hours, r1((clock(`${end} 24:00`) - clock(x.last) - x.minutes) / 60))) }));   // its hours off up to the end of the period
      const lost = (list) => ({ stops: list.length, biggest_mw_lost: list.length ? r1(Math.max(...list.map((x) => x.mw))) : null, hours_off: r1(sum(list.map((x) => x.hours))), ...(list.some((x) => x.within < x.hours) ? { hours_off_in_period: r1(sum(list.map((x) => x.within))) } : {}), ...(list.some((x) => x.still) ? { not_back_yet: list.filter((x) => x.still).length } : {}) });
      const by = (k) => [...all.reduce((m, x) => m.set(x[k], [...(m.get(x[k]) || []), x]), new Map())].map(([v, list]) => ({ [k]: v, ...(k === "unit" ? { station: list[0].station } : {}), region: REGIONS[list[0].region], ...lost(list) })).sort((a, b) => b.stops - a.stops || b.hours_off - a.hours_off);
      const order = { newest: (a, b) => (a.last < b.last ? 1 : -1), longest: (a, b) => b.hours - a.hours }[args.sort] || ((a, b) => b.mw - a.mw);
      const shown = [...all].sort(order).slice(0, args.limit || LIMIT);
      return {
        answer: { from, to: end, regions: regs.map((r) => REGIONS[r]), ...(asked.length < 5 && regs.length < asked.length ? { no_coal_units_then: asked.filter((r) => !regs.includes(r)).map((r) => REGIONS[r]) } : {}), ...(args.station ? { station: args.station } : {}), ...(un ? { unit: un } : {}), what: "coal units that went from at least 60% of their year's highest output to nothing, or under 5% of it, within ten minutes", not_counted: NOT_COUNTED,
          ...(to > last ? { days_not_in_yet: `after ${last}: a day's readings come in the morning after. For the coal units that are off right now, and since when, use planned_outages: coal_units_now.` } : {}), ...lost(all),
          ...((n) => (n ? { hours_past_the_period: `after ${n === 1 ? "one of these stops" : `${n} of these stops`} the unit was still off at the end of ${end}: hours_off counts all the time it was off, hours_off_in_period only up to then` } : {}))(all.filter((x) => x.within < x.hours).length),
          by_station: by("station").slice(0, 30), by_unit: by("unit").slice(0, 60),
          list: shown.map((x) => ({ unit: x.unit, station: x.station, region: REGIONS[x.region], last_reading_before: x.last, mw_lost: r1(x.mw), pct_of_highest: x.pct, minutes_to_nothing: x.minutes, running_again: x.back, hours_off: x.hours, ...(x.within < x.hours ? { hours_off_in_period: x.within } : {}), ...(x.still ? { still_off_at_end_of: x.still } : {}) })), ...(all.length > shown.length ? { listed: shown.length } : {}) },
        definitions: { stops: "how many times a unit stopped that way", not_counted: "what these figures leave out", days_not_in_yet: "the days asked for that have no readings yet", hours_off_in_period: "the part of hours_off that falls in the period asked; left out where it is all of it", hours_past_the_period: "why the two differ", mw_lost: "the unit's last reading before, MW", biggest_mw_lost: "the most of them", hours_off: "hours until it was making at least 5% of its year's highest output again, added up in the totals; for a unit still off, the hours to the end of the day in still_off_at_end_of", not_back_yet: "how many of the stops the unit wasn't back from on the last day looked at; their hours so far are in hours_off", still_off_at_end_of: "the last day looked at, where the unit wasn't back by then", regions: "the states asked for that had coal units running then", no_coal_units_then: "the states asked for that had none running then, or none that match",
          last_reading_before: "the end of the last 5-minute interval it was still at that output, NEM time", pct_of_highest: "that output as a percentage of the unit's highest reading of the year", minutes_to_nothing: "how long it took to get under 5% of its highest, to the reading: 5 or 10", running_again: "the first reading at 5% of its highest or more after, however long that took; null: still off",
          to: "the last day counted: a day's readings come in the morning after", listed: "how many of them the list shows" },
        note: NOTE, page: `${SITE_URL}/record`,
      };
    });
}
