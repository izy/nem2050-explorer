// Coal units that went from a good output to nothing within ten minutes: one tool of the MCP server (see index.js), from the yearly
// files scripts/display/more/stops.py makes.
const FIRST = "2010-11-01", LIMIT = 40, MOST = 200;
const NOTE = "Worked out from AEMO's reading of each unit's output every 5 minutes. AEMO publishes no list of trips, and the readings don't say why a unit stopped.";

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, regionList, r1, sum, nemToday, isDay, isMonth, lastOfMonth } = kit;
  const span = (a, now) => {
    const one = (v, end) => { const x = String(v).trim(), d = /^\d{4}$/.test(x) ? `${x}-${end ? "12-31" : "01-01"}` : isMonth(x) ? (end ? lastOfMonth(x) : `${x}-01`) : x; if (!isDay(d)) throw new AskError("Give from and to as YYYY, YYYY-MM or YYYY-MM-DD."); return d; };
    const today = nemToday(now), from = a.from == null ? `${today.slice(0, 4)}-01-01` : one(a.from, false), to = a.to == null ? (a.from == null ? today : one(a.from, true)) : one(a.to, true);
    if (from > to) throw new AskError("from can't be later than to.");
    return { from: from < FIRST ? FIRST : from, to: to > today ? today : to };
  };
  CHECK.sudden_stops = (a) => { regionList(a.region); span(a, Date.now()); if (a.limit != null && (a.limit < 1 || a.limit > MOST)) throw new AskError(`limit is 1 to ${MOST}.`); };

  tool("sudden_stops", "Coal units that stopped suddenly",
    "How often coal units tripped, or seem to have: each time a coal unit at 60% or more of its year's highest output was at nothing within ten minutes and stayed there for half an hour, with the MW lost, "
    + "when, and how long until it ran again; counts and hours off by unit and by station. A planned stop runs down over an hour or more first. Worked out from AEMO's 5-minute "
    + "readings, for the whole NEM, a state, a station or a unit, over days, months or years from 1 November 2010 to yesterday. AEMO publishes no list of trips, so this is the nearest thing to one. Gas, "
    + "hydro and batteries aren't in it: they go from full to nothing in minutes as a matter of course.",
    { from: { type: "string", description: "Optional: a year (YYYY), month (YYYY-MM) or day (YYYY-MM-DD). Defaults to this year so far." }, to: { type: "string", description: "Optional: the last year, month or day. Defaults to the end of from." },
      region: { type: "string", description: "Optional: nsw, qld, sa or vic, several separated by commas, or all (the default)." },
      station: { type: "string", description: "Optional: part of a power station's name, for example Bayswater or Callide." }, unit: { type: "string", description: "Optional: AEMO's unit code, for example BW01." },
      sort: { type: "string", enum: ["biggest", "newest", "longest"], description: "Optional: the order of the list: the most MW lost first (the default), the newest first, or the longest off first." },
      limit: { type: "integer", description: `Optional: how many to list, up to ${MOST}. Defaults to ${LIMIT}. The counts cover all of them.` } },
    [], async (env, args, seen, now) => {
      const { from, to } = span(args, now), regs = regionList(args.region), years = [], docs = [];
      for (let y = +from.slice(0, 4); y <= +to.slice(0, 4); y++) years.push(y);
      docs.push(...(await Promise.all(years.map((y) => read(env, `stops/${y}.json`, seen)))).filter(Boolean));
      if (!docs.length) throw new AskError(`No readings on hand from ${from} to ${to}: they run from 1 November 2010, and a day's come in the morning after.`);
      const last = docs.map((d) => d.last_day).sort().pop(), end = to > last ? last : to, st = String(args.station || "").trim().toLowerCase(), un = String(args.unit || "").trim().toUpperCase();
      const known = new Map(docs.flatMap((d) => Object.keys(d.highest).map((u) => [u, true])));
      if (un && !known.has(un)) throw new AskError(`"${args.unit}" isn't a coal unit that ran in that time: this covers coal units only. Use search to find a unit's code.`);
      const all = docs.flatMap((d) => d.stops).filter((r) => r[3].slice(0, 10) >= from && r[3].slice(0, 10) <= end && regs.includes(r[2]) && (!st || String(r[1] || "").toLowerCase().includes(st)) && (!un || r[0] === un));
      const lost = (list) => ({ stops: list.length, biggest_mw_lost: list.length ? r1(Math.max(...list.map((r) => r[4]))) : null, hours_off: r1(sum(list.map((r) => r[8] || 0))), ...(list.some((r) => r[7] == null) ? { not_back_yet: list.filter((r) => r[7] == null).length } : {}) });
      const by = (k, name) => [...all.reduce((m, r) => m.set(r[k], [...(m.get(r[k]) || []), r]), new Map())].map(([x, list]) => ({ [name]: x, ...(name === "unit" ? { station: list[0][1] } : {}), region: REGIONS[list[0][2]], ...lost(list) })).sort((a, b) => b.stops - a.stops || b.hours_off - a.hours_off);
      const order = { newest: (a, b) => (a[3] < b[3] ? 1 : -1), longest: (a, b) => (b[8] ?? 1e9) - (a[8] ?? 1e9) }[args.sort] || ((a, b) => b[4] - a[4]);
      const shown = [...all].sort(order).slice(0, args.limit || LIMIT);
      return {
        answer: { from, to: end, regions: regs.map((r) => REGIONS[r]).filter((x) => x !== "Tasmania"), ...(args.station ? { station: args.station } : {}), ...(un ? { unit: un } : {}), what: "coal units that went from at least 60% of their year's highest output to nothing within ten minutes", ...lost(all),
          by_station: by(1, "station").slice(0, 30), by_unit: by(0, "unit").slice(0, 60),
          list: shown.map((r) => ({ unit: r[0], station: r[1], region: REGIONS[r[2]], last_reading_before: r[3], mw_lost: r1(r[4]), pct_of_highest: r[5], minutes_to_nothing: r[6], running_again: r[7], hours_off: r[8] })), ...(all.length > shown.length ? { listed: shown.length } : {}) },
        definitions: { stops: "how many times a unit stopped that way", mw_lost: "the unit's last reading before, MW", biggest_mw_lost: "the most of them", hours_off: "hours until its output was above 1 MW again, added up in the totals; null where it isn't back yet", not_back_yet: "stops the unit isn't back from on the newest day on hand",
          last_reading_before: "the end of the last 5-minute interval it was still at that output, NEM time", pct_of_highest: "that output as a percentage of the unit's highest reading of the year", minutes_to_nothing: "how long it took to reach 1 MW or less, to the reading: 5 or 10", running_again: "the first reading above 1 MW after; null: not yet",
          to: "the last day counted: a day's readings come in the morning after", listed: "how many of them the list shows" },
        note: NOTE, page: `${SITE_URL}/record`,
      };
    });
}
