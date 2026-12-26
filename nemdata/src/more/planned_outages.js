// What generators have told AEMO about the months ahead: which units will be out or cut back, from when to when. One tool of the MCP
// server (see index.js), from the file scripts/display/more/outages.py makes each morning (outages/planned.json).
const NOTE = "This is what each generator has told AEMO it plans, as AEMO publishes it, not what has happened and not a forecast. Plans change. It shows what is available, not why. New plant still being built or tested, such as a battery registered lately, is listed as out too.";
const OFF_MW = 5;   // a unit that is off still reads a little either side of nothing
const LIMIT = 40, MOST = 100, MONTHS_AHEAD = 3, MOST_DAYS = 186, TIMELINES = 12, STEPS = 8, CHANGES = 20, STALE_DAYS = 4;
const FUELS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
// AEMO's unit states, in plain words, from its MT PASA process description.
const STATES = {
  NODERATINGS: "available, with no reduction or only a hot-weather rating",
  DERATINGPLANBASIC: "planned reduction", DERATINGPLANEXTEND: "planned reduction, going on longer than first planned",
  DERATINGUNPLANFORCED: "unplanned reduction that couldn't be put off past the next weekend", DERATINGUNPLANMAINT: "unplanned reduction for maintenance that could be put off past the next weekend, but not to the next planned one",
  OUTAGEPLANBASIC: "planned outage", OUTAGEPLANEXTEND: "planned outage, going on longer than first planned",
  OUTAGEUNPLANFORCED: "unplanned outage that couldn't be put off past the next weekend", OUTAGEUNPLANMAINT: "unplanned outage for maintenance that could be put off past the next weekend, but not to the next planned one",
  INACTIVERESERVE: "inactive reserve: off for business reasons, and could be back in a short time, typically days", MOTHBALLED: "mothballed: off for business reasons, and could be back with notice, typically weeks or months",
  RETIRED: "retired: not expected to come back",
};
// AEMO's own pages spell some of the codes more than one way (DeratingsPlanBasic, DeratingPlanBasics).
const stateWords = (code) => (code == null ? "none given" : STATES[String(code).toUpperCase().replace(/^DERATINGS/, "DERATING").replace(/BASICS$/, "BASIC")] || `AEMO's code ${code}`);

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, FUEL_KEYS, regionList, r1, sum, nemToday, addDays, daysBetween, isDay, isMonth, lastOfMonth } = kit;
  const monthsOn = (d, n) => { const t = new Date(`${d.slice(0, 7)}-01T00:00:00Z`); t.setUTCMonth(t.getUTCMonth() + n); const m = t.toISOString().slice(0, 7), end = lastOfMonth(m); return `${m}-${d.slice(8)}` > end ? end : `${m}-${d.slice(8)}`; };
  const period = (a, now) => {
    const one = (v, end) => { const x = String(v).trim(), d = isMonth(x) ? (end ? lastOfMonth(x) : `${x}-01`) : x; if (!isDay(d)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM."); return d; };
    const today = nemToday(now), from = a.from == null ? today : one(a.from, false), to = a.to != null ? one(a.to, true) : a.from != null && isMonth(String(a.from).trim()) ? one(a.from, true) : monthsOn(from, MONTHS_AHEAD);
    if (from > to) throw new AskError("from can't be later than to.");
    if (to < today) throw new AskError("This covers the days ahead. For days gone by, unit_output has what each unit made, and sudden_stops the coal units that stopped suddenly.");
    return { from: from < today ? today : from, to };
  };
  const fuelOf = (v) => { if (v == null || !String(v).trim()) return null; const k = FUEL_KEYS[String(v).trim().toLowerCase()]; if (!k) throw new AskError(`Unknown fuel "${v}". Use one of: ${FUELS.join(", ")}.`); return k; };
  CHECK.planned_outages = (a) => { regionList(a.region); fuelOf(a.fuel); const p = period(a, Date.now()); if (a.totals === "day" && daysBetween(p.from, p.to) >= MOST_DAYS) throw new AskError(`Totals by day are for up to ${MOST_DAYS} days: ask for fewer, or for totals by month.`); if (a.limit != null && (a.limit < 1 || a.limit > MOST)) throw new AskError(`limit is 1 to ${MOST}.`); };

  // A unit's spans with the day each ends, and each run of days it is out, cut back or retired.
  const spansOf = (u, last) => u.spans.map(([from, mw, state, recall, kind], i) => ({ from, to: i + 1 < u.spans.length ? addDays(u.spans[i + 1][0], -1) : last, mw, state, recall, kind }));
  const runsOf = (list) => list.reduce((out, s) => { const run = out[out.length - 1]; if (s.kind && run && run.kind === s.kind && addDays(run.to, 1) === s.from) { run.to = s.to; run.spans.push(s); } else if (s.kind) out.push({ kind: s.kind, from: s.from, to: s.to, spans: [s] }); return out; }, []);

  // Which coal units are making nothing right now, from the live readings, and since when (today's and yesterday's readings).
  const coalNow = async (env, list, doc, seen, now) => {
    if (!list.length) return null;
    const today = nemToday(now), first = today > doc.first_day ? today : doc.first_day, days = [addDays(today, -1), today], files = {};
    await Promise.all([...new Set(list.map(([, x]) => x.region))].flatMap((r) => days.map(async (d) => { files[`${r}/${d}`] = ((await read(env, `live/units/${r}/${d}.json`, seen)) || {}).units || {}; })));
    const stamp = (i) => { const m = (i % 288) * 5 + 5, d = days[Math.floor(i / 288)]; return m === 1440 ? `${addDays(d, 1)} 00:00` : `${d} ${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };
    const off = []; let running = 0, mw = 0, newest = -1;
    for (const [u, x] of list) {
      const v = days.flatMap((d) => { const a = files[`${x.region}/${d}`][u]; return Array.from({ length: 288 }, (_, i) => (a && a[i] != null ? a[i] : null)); });
      let i = v.length - 1; while (i >= 0 && v[i] == null) i -= 1;
      if (i < 0) continue;
      newest = Math.max(newest, i);
      if (v[i] > OFF_MW) { running += 1; mw += v[i]; continue; }
      let j = i; while (j > 0 && (v[j - 1] == null || v[j - 1] <= OFF_MW)) j -= 1;
      const listed = runsOf(spansOf(x, doc.last_day)).find((r) => r.kind === "out" && r.from <= first && r.to >= first);
      off.push({ unit: u, station: x.station, region: REGIONS[x.region], capacity_mw: r1(x.capacity_mw), ...(j > 0 ? { off_since: stamp(j) } : { off_since_before: stamp(0) }), expected_back: listed && x.spans.some((s) => s[0] === addDays(listed.to, 1) && s[1] > 0) ? addDays(listed.to, 1) : null });
    }
    return newest < 0 ? null : { as_of: stamp(newest), units_running: running, running_mw: r1(mw), units_off: off.sort((a, b) => b.capacity_mw - a.capacity_mw || (a.unit < b.unit ? -1 : 1)) };
  };

  tool("planned_outages", "Planned outages",
    "Which generating units are out or will be, and when each is due back; for coal, also which units are off right now. It holds what every scheduled generator has told AEMO about each day ahead, for about three years (AEMO's MT PASA, updated here each morning). For the next "
    + "scheduled outage of a fuel in a state, whether a unit is out in a given month, or how much coal is out next month. Gives units already out and those to come, the next first, with start, end, MW out, and whether AEMO has it as "
    + "planned, unplanned or mothballed; big partial reductions; the MW out by fuel over the period, by day or month on request; and which outages have moved in the last two weeks. Plans change. For closures use projects_and_closures; "
    + "for coal units that stopped suddenly, sudden_stops.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic, several separated by commas, or all (the default)." }, fuel: { type: "string", description: "Optional: only this fuel: coal, gas, hydro, wind, solar, battery or other." },
      station: { type: "string", description: "Optional: part of a power station's name, for example Eraring." }, unit: { type: "string", description: "Optional: AEMO's unit code, for example ER03." },
      from: { type: "string", description: "Optional: the first day (YYYY-MM-DD), or a month (YYYY-MM). Defaults to today." }, to: { type: "string", description: `Optional: the last day, or a month. Defaults to the end of from's month if from is a month, else ${MONTHS_AHEAD} months after from.` },
      kind: { type: "string", enum: ["outages", "reductions"], description: "Optional: outages for units at 0 MW only, or reductions for units cut back only. Defaults to both." },
      totals: { type: "string", enum: ["day", "month"], description: `Optional: also give the MW out by fuel for each day (up to ${MOST_DAYS} days) or each month.` },
      limit: { type: "integer", description: `Optional: how many outages to list, up to ${MOST}. Defaults to ${LIMIT}. The totals cover all of them.` } },
    [], async (env, args, seen, now) => {
      const asked = period(args, now), regs = regionList(args.region), fuel = fuelOf(args.fuel), st = String(args.station || "").trim().toLowerCase(), un = String(args.unit || "").trim().toUpperCase();
      const doc = await read(env, "outages/planned.json", seen);
      if (!doc || !doc.units) throw new AskError("Planned outages aren't on hand right now.");
      if (asked.from > doc.last_day) throw new AskError(`What generators have told AEMO covers ${doc.first_day} to ${doc.last_day}.`);
      // AEMO's file starts tomorrow, so a question about today alone gets its first day.
      const from = asked.from < doc.first_day ? doc.first_day : asked.from, to = asked.to > doc.last_day ? doc.last_day : asked.to < doc.first_day ? doc.first_day : asked.to;
      const mine = Object.entries(doc.units).filter(([u, x]) => (!un || u === un) && (!st || String(x.station || "").toLowerCase().includes(st)) && regs.includes(x.region) && (!fuel || x.fuel === fuel));
      if (!mine.length) throw new AskError(un || st ? `No unit "${args.unit || args.station}" in what generators have told AEMO${args.region || args.fuel ? ", with that region and fuel" : ""}. Use search to find its code. Loads, and units not registered yet, aren't in it.` : /^(wind|solar)$/.test(fuel || "") ? "Wind and solar farms aren't in what generators tell AEMO here: only scheduled units are." : "No units of that kind.");
      const kinds = args.kind === "outages" ? ["out"] : args.kind === "reductions" ? ["reduced"] : ["out", "reduced"], name = (u, x) => ({ unit: u, station: x.station, region: REGIONS[x.region], fuel: x.fuel });

      const rows = [], retired = [], days = daysBetween(from, to) + 1, out = {};   // out: fuel -> MW out each day
      for (const [u, x] of mine) {
        for (const run of runsOf(spansOf(x, doc.last_day))) {
          if (run.to < from || run.from > to) continue;
          if (run.kind === "retired") { retired.push({ ...name(u, x), capacity_mw: r1(x.capacity_mw), from: run.from }); continue; }
          if (!kinds.includes(run.kind)) continue;
          for (const s of run.spans) for (let i = Math.max(0, daysBetween(from, s.from)), n = Math.min(days - 1, daysBetween(from, s.to)); i <= n; i += 1) (out[x.fuel] = out[x.fuel] || Array(days).fill(0))[i] += Math.max(0, x.capacity_mw - s.mw);
          // On the file's first day a unit may have been out for a while: since when, if an earlier file showed it.
          const [start, exact] = run.from === doc.first_day && x.since ? x.since : [run.from, run.from > doc.first_day], after = addDays(run.to, 1), back = x.spans.find((s) => s[0] === after);
          const here = run.spans.filter((s) => s.to >= from && s.from <= to), least = Math.min(...here.map((s) => s.mw)), states = here.filter((s, i) => !i || s.state !== here[i - 1].state);
          rows.push({ ...name(u, x), what: run.kind === "out" ? "out" : "reduced", start, ...(exact ? {} : { started_on_or_before: true }), end: run.to, ...(run.kind === "out" ? { expected_back: back && back[1] > 0 ? after : null } : {}), ...(exact ? { days: daysBetween(start, run.to) + 1 } : {}),
            mw_out: r1(Math.max(0, x.capacity_mw - least)), mw_available: r1(least), capacity_mw: r1(x.capacity_mw), state: stateWords(states[0].state), aemo_state: states[0].state, recall_days: here[0].recall,
            ...(run.kind === "reduced" && new Set(here.map((s) => s.mw)).size > 1 ? { steps: here.slice(0, STEPS).map((s) => ({ from: s.from, to: s.to, mw_available: r1(s.mw) })) } : {}),
            ...(states.length > 1 ? { then: states.slice(1).map((s) => ({ from: s.from, state: stateWords(s.state), aemo_state: s.state })) } : {}) });
        }
      }
      const before = (r) => r.start < from || r.started_on_or_before, already = rows.filter(before).sort((a, b) => b.mw_out - a.mw_out || (a.unit < b.unit ? -1 : 1));
      const coming = rows.filter((r) => !before(r)).sort((a, b) => (a.start === b.start ? b.mw_out - a.mw_out || (a.unit < b.unit ? -1 : 1) : a.start < b.start ? -1 : 1));
      const coal = asked.from <= nemToday(now) && args.kind !== "reductions" ? await coalNow(env, mine.filter(([, x]) => x.fuel === "coal" && x.spans[0][4] !== "retired"), doc, seen, now) : null;
      const limit = args.limit || LIMIT, fuels = FUELS.filter((f) => out[f]), all = Array.from({ length: days }, (_, i) => sum(fuels.map((f) => out[f][i])));
      const line = (v, a = 0, b = days) => { const x = v.slice(a, b), most = Math.max(...x); return { average_mw: r1(sum(x) / x.length), highest_mw: r1(most), highest_on: most > 0 ? addDays(from, a + x.indexOf(most)) : null }; };
      const each = (a, b) => ({ ...Object.fromEntries(fuels.map((f) => [f, line(out[f], a, b)])), total: line(all, a, b) });
      const by = [];
      if (args.totals === "day") all.forEach((v, i) => by.push({ day: addDays(from, i), ...Object.fromEntries(fuels.map((f) => [f, r1(out[f][i])])), total: r1(v) }));
      if (args.totals === "month") for (let a = 0; a < days;) { const m = addDays(from, a).slice(0, 7), b = Math.min(days, daysBetween(from, lastOfMonth(m)) + 1); by.push({ month: m, days: b - a, ...each(a, b) }); a = b; }

      const units = new Map(mine), changes = args.kind === "reductions" ? [] : (doc.changes || []).filter((c) => units.has(c[1]));
      const words = ([when, , a, b, c, d]) => (!a ? "new" : !c ? (a <= when.slice(0, 10) ? "back early: no longer listed as out" : "no longer listed")
        : a === c ? (d > b ? "ends later" : "ends earlier") : c > a ? (b === d ? "starts later" : "moved later") : b === d ? "starts earlier" : "moved earlier");
      const old = daysBetween(doc.published.slice(0, 10), nemToday(now));
      return {
        answer: { from, to, regions: regs.map((r) => REGIONS[r]), ...(fuel ? { fuel } : {}), ...(args.station ? { station: args.station } : {}), ...(un ? { unit: un } : {}), published: doc.published, covers: { first_day: doc.first_day, last_day: doc.last_day },
          units_covered: mine.length, ...(coal ? { coal_units_now: coal } : {}), ...(args.kind === "reductions" ? {} : { next_outage: coming.find((r) => r.what === "out") || null }), already_out_or_reduced: already.slice(0, limit), coming: coming.slice(0, limit), ...(already.length > limit || coming.length > limit ? { found: { already: already.length, coming: coming.length } } : {}),
          mw_out: each(0, days), ...(args.totals ? { [`by_${args.totals}`]: by } : {}), ...(retired.length ? { retired: retired.sort((a, b) => (a.from < b.from ? -1 : 1)).slice(0, limit) } : {}),
          ...((un || st) && mine.length <= TIMELINES ? { availability: mine.map(([u, x]) => ({ ...name(u, x), capacity_mw: r1(x.capacity_mw), days: spansOf(x, doc.last_day).filter((s) => s.to >= from && s.from <= to)
            .map((s) => ({ from: s.from < from ? from : s.from, to: s.to > to ? to : s.to, mw_available: r1(s.mw), state: stateWords(s.state), recall_days: s.recall })) })) } : {}),
          ...(changes.length ? { changes_since: doc.changes_since, changes: changes.slice(0, CHANGES).map((c) => ({ seen: c[0], ...name(c[1], units.get(c[1])), change: words(c), was: c[2] ? { start: c[2], end: c[3] } : null, now: c[4] ? { start: c[4], end: c[5] } : null })) } : {}) },
        definitions: { ...(coal ? { coal_units_now: "what is happening now, from AEMO's newest 5-minute readings; everything else here is what generators have told AEMO about the days ahead", as_of: "the time of those readings, NEM time", units_running: "coal units making power", running_mw: "their output together, MW", units_off: "coal units making nothing, the biggest first. expected_back for them comes from AEMO's list; null: the list doesn't have the unit out, or gives no day",
          off_since: "when its output fell to nothing", off_since_before: "it was off already at this time, the first of the readings looked at" } : {}), what: `out: the generator has told AEMO the unit will have 0 MW available. reduced: at least ${doc.reduced_from_pct}% of its registered capacity won't be available, but some will. Smaller reductions, and lower hot-weather ratings, aren't listed or counted`,
          published: "when AEMO published the file these came from, NEM time", covers: "the days on hand. Where a generator has given nothing for a day, AEMO carries its last figure on", units_covered: "how many units matched, out or not",
          next_outage: "the first unit to go to 0 MW in the period, from its first day; null: none listed", already_out_or_reduced: "units out or cut back since before the period's first day, the most MW first", coming: "those that start in the period, the next first",
          start: "the first day it is out or cut back", started_on_or_before: "it was out already on the first day of the oldest file on hand, so it began then or earlier", end: `the last day, whether or not that is in the period; ${doc.last_day} is as far as AEMO's file goes`, expected_back: "the first day it is listed as available again; null: not in AEMO's file, or it retires", days: "from start to end; left out where it was out already on the first day on hand, since when it began isn't known",
          mw_out: "registered capacity less what is available: the most on any day of the period for one unit; for a fuel, added up over the units listed as out or cut back", mw_available: "the least the unit would have available on any day of the period (in availability: on those days). AEMO counts what could be had with 24 hours' notice, so a unit that is off but could be called on is available",
          capacity_mw: "registered capacity, MW", state: "AEMO's unit state for it, in plain words: the kind of outage, not the reason", aemo_state: "AEMO's code for it", recall_days: "days of notice the generator says it needs to bring the unit back to normal; null: none given, or it can't be brought back early", steps: `where a cut-back unit's MW change part-way: what it would have available from when to when, up to ${STEPS} of them. mw_out and mw_available are for the worst of them`, then: "where the state changes part-way", average_mw: "averaged over the days", highest_mw: "the most on any one day", highest_on: "the first day of that",
          retired: "units AEMO's file has as retired, and from when; not counted as out", availability: "what the unit would have available on every day of the period", changes: "outages (units at 0 MW) that aren't as they were in the file read before, over the last two weeks", changes_since: "the first day the files have been compared from", seen: "when AEMO published the file with the change", change: "what is different", was: "as it was listed before; null: it wasn't", now: "as it is listed in that file; null: it isn't", found: "how many there are, where not all are listed", total: "all fuels together" },
        note: [NOTE, asked.from < from ? `The days on hand start on ${from}.` : "", old > STALE_DAYS ? `AEMO's newest file on hand is ${old} days old.` : "", doc.states_given ? "" : "AEMO's file gave no unit states.", doc.changes_since ? "" : "Only one of AEMO's files is on hand so far, so which outages have moved isn't known yet."].filter(Boolean).join(" "), page: SITE_URL,
      };
    });
}
