// What changed in the bids between two days: one tool of the MCP server (see index.js). It reads the two days' bid stack files
// (bids/stack/, the same as bid_stack) and compares the average MW in each price step, by company, unit or fuel.
export const PAGE_BYTES = 55000;   // the most a page of rows holds, about
const MIDNIGHT_TO_4 = 48;          // intervals ending up to 04:00 use the trading day before's band prices
const SIDES = [["GEN", "offers"], ["LOAD", "bids_to_consume"]];

const PLACEHOLDERS = "AEMO Reserve Trader";   // the company AEMO lists for them
export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, REGION_ARG, SITE_URL, PAGE_DEFS, region, clock, checkPage, r1, sum, addDays, isDay, ending, stepOf, unitOffers,
    unitsFor, fuelDetails, isRebuilt, REBUILT_NOTE, beingRebuilt, FUELS } = kit;
  const STEP_NAMES = [-1, 0, 50, 100, 300, 1000, 5000].map(stepOf);   // the steps bid_stack uses, lowest first
  const COLUMNS = ["price_step", "offered_against", "offered_on_date", "offered_change", "available_against", "available_on_date", "available_change"];
  const window = (a) => [a.start == null ? 0 : clock(a.start), a.end == null ? 1440 : clock(a.end)];

  CHECK.bid_changes = (a) => {
    if (a.unit == null && a.region == null) throw new AskError("Give a region (nsw, qld, sa, tas or vic), or a unit code (unit).");
    if (a.region != null) region(a.region);
    for (const k of ["date", "against"]) if (a[k] != null && !isDay(a[k])) throw new AskError("Give date and against as YYYY-MM-DD.");
    if (a.date != null && a.date === a.against) throw new AskError("date and against are the same day: give two different days.");
    if (a.company != null && a.company.replace(/[^a-z0-9]/gi, "").length < 3) throw new AskError("Give at least three letters of the company's name.");
    const [from, to] = window(a);
    if (from == null || to == null) throw new AskError("Give start and end as HH:MM, NEM time, for example 16:00 and 18:00.");
    if (Math.floor(to / 5) <= Math.floor(from / 5)) throw new AskError("end must be at least 5 minutes later than start.");
  };

  // A company by part of its name: from the start of a word, or, for five letters or more, wherever it falls once spaces are left out.
  const nameMatcher = (words) => {
    const flat = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]/g, ""), q = flat(words);
    const start = new RegExp(`\\b${words.trim().replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "i");
    return (name) => start.test(String(name || "")) || (q.length >= 5 && flat(name).includes(q));
  };

  // A bid's change points over intervals i0 to i1-1 of a day, each with the band prices of the trading day it falls in.
  function stretches(bid, date, i0, i1) {
    const runs = (bid && bid.runs) || [], out = [];
    runs.forEach((r, k) => {
      if (r[1] == null) return;
      const until = k + 1 < runs.length ? runs[k + 1][0] : 288;
      for (const [a, b, day] of [[0, MIDNIGHT_TO_4, addDays(date, -1)], [MIDNIGHT_TO_4, 288, date]]) {
        const from = Math.max(r[0], i0, a), to = Math.min(until, i1, b);
        if (from < to && bid.prices[day]) out.push({ from, to, run: r.slice(1), prices: bid.prices[day] });
      }
    });
    return out;
  }
  // How many intervals of a window any unit has a bid for: the averages are over these, so a gap in AEMO's record isn't counted as 0 MW.
  function covered(doc, i0, i1) {
    const on = new Array(288).fill(false);
    for (const u of doc.units) for (const bid of Object.values(u.bids)) for (const x of stretches(bid, doc.date, i0, i1)) on.fill(true, x.from, x.to);
    return on.filter(Boolean).length;
  }
  // One unit's average MW in each price step over those n intervals, one side, with the intervals the unit itself had no bid
  // (counted as 0 MW, as bid_stack counts them).
  function averages(bid, date, consume, i0, i1, n) {
    const offered = new Array(STEP_NAMES.length).fill(0), available = new Array(STEP_NAMES.length).fill(0);
    let bidding = 0;
    for (const x of stretches(bid, date, i0, i1)) {
      const share = (x.to - x.from) / n;
      bidding += x.to - x.from;
      for (const [, price, mw, avail] of unitOffers(bid, x.run, x.prices, null, consume)) { const s = STEP_NAMES.indexOf(stepOf(price)); offered[s] += mw * share; available[s] += avail * share; }
    }
    return { offered, available, none: n - bidding };
  }

  // Two days' averages side by side, rounded first so each row adds up as shown.
  const row = (name, o0, o1, a0, a1) => { const v = [r1(o0), r1(o1), r1(a0), r1(a1)]; return [name, v[0], v[1], r1(v[1] - v[0]), v[2], v[3], r1(v[3] - v[2])]; };
  const table = (x) => ({ steps: STEP_NAMES.map((s, k) => row(s, x.o0[k], x.o1[k], x.a0[k], x.a1[k])).filter((r) => r.slice(1).some((v) => v)), total: row("all prices", sum(x.o0), sum(x.o1), sum(x.a0), sum(x.a1)) });
  // The MW that changed step, came or went: a shift of 100 MW between steps counts once, as 100.
  const moved = (steps, c) => r1(Math.max(sum(steps.map((r) => Math.max(0, r[c]))), sum(steps.map((r) => Math.max(0, -r[c])))));
  const zeros = () => new Array(STEP_NAMES.length).fill(0);
  const blank = () => ({ o0: zeros(), o1: zeros(), a0: zeros(), a1: zeros() });
  const addTo = (t, x) => { for (const k of ["o0", "o1", "a0", "a1"]) x[k].forEach((v, s) => { t[k][s] += v; }); };

  tool("bid_changes", "What changed in the bids between two days",
    "What changed in the final bids between two days, for a region, a company, a fuel or one unit: the average MW offered in each price step (below $0, "
    + "$0 to $50 and so on) on each day and the change, the change in total MW available, and any change in a unit's ten band prices. The largest move comes "
    + "first. Bids to consume (batteries charging, pumped hydro, loads) are kept apart from offers to generate. By company by default, or by unit when a unit "
    + "or company is named. It compares a day with the day before unless you name another (against). For every rebid along the way, and the reasons given, use "
    + "rebids. Every day from July 2009 (March 2021 to July 2024 rebuilt from AEMO's record of every bid and rebid).",
    { region: { ...REGION_ARG, description: `${REGION_ARG.description} Needed unless a unit is given.` },
      date: { type: "string", description: "Optional: the day, YYYY-MM-DD (NEM time). Defaults to the newest complete day." },
      against: { type: "string", description: "Optional: the day to compare it with, YYYY-MM-DD. Defaults to the day before; give the same weekday a week earlier to compare like with like across a weekend." },
      unit: { type: "string", description: "Optional: one unit, by AEMO's unit code, for example LYA1. search finds codes." },
      company: { type: "string", description: "Optional: only units of companies whose name has these words, for example AGL." },
      fuel: { type: "string", enum: FUELS, description: "Optional: only units of this fuel group." },
      start: { type: "string", description: "Optional: from this time, HH:MM NEM time (intervals ending after it). Defaults to 00:00." },
      end: { type: "string", description: "Optional: to this time, HH:MM NEM time (intervals ending at or before it). Defaults to 24:00." },
      detail: { type: "string", enum: ["company", "unit", "fuel"], description: "Optional: a row for each company, unit or fuel. Defaults to unit when a unit or company is given, otherwise company." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    [], async (env, args, seen) => {
      const [st, list] = await Promise.all(["status.json", "bids/units.json"].map((k) => read(env, k, seen)));
      const one = args.unit == null ? null : (await unitsFor(env, { unit: args.unit }, seen))[0];
      const reg = one ? RID[one.region] : region(args.region);
      if (one && args.region != null && region(args.region) !== reg) throw new AskError(`${one.duid} is in ${REGIONS[reg]}, not ${REGIONS[region(args.region)]}.`);
      const newest = [st && st.latest_day, list && list.latest_day].filter(Boolean).sort()[0];
      const date = args.date || newest;
      if (!isDay(date)) throw new AskError("Give the date as YYYY-MM-DD.");
      const against = args.against || addDays(date, -1);
      if (against === date) throw new AskError("date and against are the same day: give two different days.");
      const docs = await Promise.all([against, date].map((d) => read(env, `bids/stack/${reg}/${d}.json`, seen)));
      [against, date].forEach((d, k) => {
        if (newest && d > newest) throw new AskError(`${d}${k === 0 && !args.against ? " (the day before, which it would be compared with)" : ""} isn't complete yet: the newest whole day of final bids is ${newest}.`);
        if (docs[k]) return;
        if (beingRebuilt(list, d.slice(0, 7))) throw new AskError(`No bids yet for ${d}: AEMO's monthly archive doesn't hold the final bids for March 2021 to July 2024, and they are being rebuilt from AEMO's record of every bid and rebid.`);
        throw new AskError(`No bids on hand for ${REGIONS[reg]} on ${d}${k === 0 && !args.against ? " (the day before, which it would be compared with)" : ""}. The days run from 1 July 2009 to ${newest || "the newest complete day"}.`);
      });
      const [from, to] = window(args), i0 = Math.floor(from / 5), i1 = Math.floor(to / 5);
      const spans = docs.map((d) => covered(d, i0, i1));
      spans.forEach((n, k) => { if (!n) throw new AskError(`AEMO's record has no bids in ${REGIONS[reg]} on ${[against, date][k]} for the time asked for.`); });
      const details = await fuelDetails(env, seen), fits = args.company == null ? () => true : nameMatcher(args.company);
      // Each unit once, its name, company and fuel as in the day's own file (the other day's where it had no bids).
      const [was, is] = docs.map((d) => new Map(d.units.map((u) => [u.unit, u])));
      // AEMO's own placeholder entries (its reserve trader and dummy generators: thousands of MW, none available) aren't companies' bids.
      const units = [...new Set([...is.keys(), ...was.keys()])].sort().map((code) => ({ code, was: was.get(code), is: is.get(code), info: is.get(code) || was.get(code) }))
        .filter((u) => (one ? u.code === one.duid : u.info.company !== PLACEHOLDERS) && (!args.fuel || u.info.fuel === args.fuel) && fits(u.info.company));
      if (!units.length) {
        if (one) throw new AskError(`${one.duid} had no bids on ${against} or ${date}.`);
        throw new AskError(`No unit${args.fuel ? ` of fuel ${args.fuel}` : ""}${args.company != null ? ` of a company named "${args.company}"` : ""} had bids in ${REGIONS[reg]} on ${against} or ${date}. Use search to find a unit's company as AEMO lists it, or leave company out to see them all.`);
      }
      const detail = args.detail || (one || args.company != null ? "unit" : "company");
      const keyOf = (u) => (detail === "unit" ? u.code : detail === "fuel" ? u.info.fuel : u.info.company || "not listed");
      const found = {}, totals = {}, same = {};
      for (const [dir, side] of SIDES) {
        const groups = new Map(), all = blank();
        for (const u of units) {
          const b = [u.was, u.is].map((x) => (x && x.bids[dir]) || null);
          if (!b[0] && !b[1]) continue;
          const [x, y] = [averages(b[0], against, dir === "LOAD", i0, i1, spans[0]), averages(b[1], date, dir === "LOAD", i0, i1, spans[1])];
          const mine = { o0: x.offered, o1: y.offered, a0: x.available, a1: y.available }, key = keyOf(u);
          if (!groups.has(key)) groups.set(key, { ...blank(), units: [], u, b, none: [0, 0] });
          const g = groups.get(key);
          addTo(g, mine); addTo(all, mine); g.units.push(u.code); g.none = [x.none, y.none];
        }
        if (!groups.size) continue;
        totals[side] = table(all);
        const rows = [...groups].map(([key, g]) => {
          const t = table(g), out = { [detail]: key };
          if (detail === "unit") {
            const d = g.u.info.fuel_detail || details[key];
            Object.assign(out, { station: g.u.info.station, company: g.u.info.company, fuel: g.u.info.fuel, ...(d ? { fuel_detail: d } : {}) });
          } else out.units = g.units;
          out.mw_moved = moved(t.steps, 6);
          Object.assign(out, t);
          if (detail === "unit") {
            if (g.none[0] || g.none[1]) out.intervals_without_a_bid = { against: g.none[0], on_date: g.none[1] };
            const parts = [[i0 < MIDNIGHT_TO_4, "to 04:00", -1], [i1 > MIDNIGHT_TO_4, "after 04:00", 0]].filter(([on]) => on).map(([, part, shift]) => {
              const [p, q] = [[g.b[0], against], [g.b[1], date]].map(([bid, d]) => (bid && bid.prices[addDays(d, shift)]) || null);
              return p && q ? { part, bands: p.map((v, k) => [k + 1, v, q[k]]).filter(([, v, w]) => v !== w) } : null;
            }).filter((x) => x && x.bands.length);
            if (parts.length) out.band_price_changes = parts;
          }
          out.changed = Boolean(out.band_price_changes) || [...t.steps, t.total].some((r) => r[3] || r[6]);
          return out;
        });
        const size = (x) => moved(x.steps, 3);
        rows.sort((p, q) => q.mw_moved - p.mw_moved || size(q) - size(p) || (p[detail] < q[detail] ? -1 : 1));
        const quiet = one ? [] : rows.filter((x) => !x.changed).map((x) => x[detail]);
        if (quiet.length) same[side] = quiet;
        found[side] = rows.filter((x) => one || x.changed).map(({ changed, ...x }) => x);
      }
      // Pages by size: the offers first, then the bids to consume.
      const pages = [[]];
      let bytes = 0;
      for (const [, side] of SIDES) for (const x of found[side] || []) {
        const n = JSON.stringify(x).length + 1;
        if (bytes && bytes + n > PAGE_BYTES) { pages.push([]); bytes = 0; }
        pages[pages.length - 1].push([side, x]); bytes += n;
      }
      const page = args.page || 1;
      checkPage(page, pages.length);
      const here = (side) => pages[page - 1].filter(([s]) => s === side).map(([, x]) => x);
      const count = (side) => (found[side] || []).length;
      const notes = [against, date].some((d) => isRebuilt(d.slice(0, 7))) ? [REBUILT_NOTE] : [];
      spans.forEach((n, k) => { if (n < i1 - i0) notes.push(`AEMO's record has bids for ${n} of the ${i1 - i0} 5-minute intervals asked for on ${[against, date][k]}; that day's averages are over those.`); });
      if (detail === "company" && units.some((u) => u.was && u.is && u.was.company !== u.is.company)) notes.push("AEMO lists a different company for some units on the two days; each unit is counted here under its company on the date asked for.");
      return {
        answer: { region: REGIONS[reg], date, against, compared_with: args.against ? "the day asked for" : "the day before (the default)", start: i0 ? ending(i0 - 1) : "00:00", end: ending(i1 - 1),
          unit: one ? one.duid : null, company_asked: args.company ?? null, fuel_asked: args.fuel ?? null, detail, page, pages: pages.length, next_page: page < pages.length ? page + 1 : null,
          columns: COLUMNS, totals, offers_changed: count("offers"), bids_to_consume_changed: count("bids_to_consume"),
          offers: here("offers"), bids_to_consume: here("bids_to_consume"), ...(Object.keys(same).length ? { unchanged: same } : {}), ...(notes.length ? { notes } : {}) },
        definitions: {
          against: "the day compared with; every change is the date's figure less this day's", columns: "what each value in steps and total is, in order",
          offers: "offers to generate that changed, largest mw_moved first", bids_to_consume: "bids to consume that changed (batteries charging, pumped hydro pumping, loads), largest mw_moved first; "
            + "here the price is the most the unit would pay. Pages give the offers first, then these",
          totals: "every unit asked about added up, changed or not. AEMO's own placeholder entries (its reserve trader and dummy generators, thousands of MW with none available) are left out of the totals and the rows", total: "the same figures at all prices together",
          price_step: "the band's price as the unit bid it, $/MWh; each step includes its lower price and not its upper one. A step with no MW on either day is left out",
          offered_against: "average MW in the unit's bands at that price on the day compared with, over the time asked for", offered_on_date: "the same on the date",
          offered_change: "offered_on_date less offered_against, MW",
          available_against: "average MW of those bands within the unit's maximum availability as bid, on the day compared with: a unit that is out of service still has MW in its bands, but none available. Wind and solar "
            + "farms mostly bid their full capacity whatever the weather", available_on_date: "the same on the date", available_change: "available_on_date less available_against, MW",
          mw_moved: "the size of the change: average MW available that moved from one price step to another, was added or was taken away, worked out from the row's own averages, so moves that cancel out "
            + "(between units, or between times of the day) don't show",
          band_price_changes: "the bands whose price differs, as [band, price on the day compared with, price on the date], $/MWh. AEMO's trading day runs from 4 am, so the intervals ending up to 04:00 use the prices of the trading day before",
          intervals_without_a_bid: "5-minute intervals of the time asked for with no bid on hand for the unit, counted as 0 MW", unchanged: "those with the same average MW in every step on both days (and, by unit, the same band prices)",
          units: "the units added up in the row", company: "the participant AEMO lists for the unit at the end of the month, which may trade it for its owners",
          offers_changed: "how many rows of offers there are over all the pages", bids_to_consume_changed: "how many rows of bids to consume there are over all the pages", ...PAGE_DEFS,
        },
        words: "This shows what was offered on each day, as AEMO records the final bids. It says nothing about why.",
        page: one ? `${SITE_URL}/bids#${one.slug}/${date}` : `${SITE_URL}/bids`,
      };
    });
}
