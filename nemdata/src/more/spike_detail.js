// price_spike_detail: what else AEMO recorded around a region's high prices on a day. Each spell of prices above a level, with the
// interval an hour before it, its highest one and an hour after it side by side, the links to neighbouring regions, the limits
// binding, the offers that set the price and the rebids lodged just before it. Read from the files the other tools use:
//   day/<region>/<day>.json, link/<link>/<day>.json     (live/... for today)
//   constraints/<day>.json, else live/limits/<day>.json  (the last month, minutes after each interval)
//   setters/units/<region>/<month>.json                  (2 to 6 weeks after the month)
//   rebids/region/<region>/<trading day>.json            (4 am to 4 am)
// It says what was recorded side by side, never which of it caused the price.
import { brief, matching, offerAt, openRows } from "../rebidrows.js";
import { RECENT_DAYS, RECENT_FROM } from "../recent.js";

export const SPELL_GAP = 12;             // high prices less than an hour apart are one spell, so the hour before a spell holds none
export const SPELL_PAGE_BYTES = 56000;   // the most a page's spells are expected to hold, about 60 KB with the definitions
const SPELL_BYTES = 6500, ROW_BYTES = 95, HOUR = 12, PER_DAY = 288;
const FIRST_DAY = "2010-11-01", LOWEST = 100, LEVEL = 300, LIMITS = 8, REBIDS = 5;
const NOTE = "This shows what else was happening. It doesn't prove what caused the price.";

// The spells of a day: [first, last] interval above the level, runs less than an hour apart joined.
export function spellsOf(price, level) {
  const out = [];
  price.forEach((v, i) => {
    if (v == null || !(v > level)) return;
    const s = out[out.length - 1];
    if (s && i - s[1] <= SPELL_GAP) s[1] = i; else out.push([i, i]);
  });
  return out;
}

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, REGION_ARG, FUELS, LINK_LABELS, SITE_URL, PAGE_DEFS, TO_THE_CENT, REBID_KINDS, region, clock, checkPage, r1, r2,
    nemToday, addDays, isDay, ending, lastWith, dayRows, tradingEnd } = kit;
  const COLUMNS = ["price", "demand", "net_imports", ...FUELS, "charging", "rooftop"];
  const levelOf = (a) => (a.level == null ? LEVEL : a.level);

  CHECK.price_spike_detail = (a) => {
    region(a.region);
    if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD.");
    const level = levelOf(a), f = a.start == null ? 0 : clock(a.start), t = a.end == null ? 1440 : clock(a.end);
    if (typeof level !== "number" || !Number.isFinite(level)) throw new AskError("level must be a number of dollars per MWh, for example 300.");
    if (level < LOWEST) throw new AskError(`Give a level of $${LOWEST}/MWh or more (day_on_the_grid gives every 5 minutes of a day).`);
    if (f == null || t == null) throw new AskError("Give start and end as HH:MM, NEM time, for example 16:00 and 18:00.");
    if (t <= f) throw new AskError("end must be later than start.");
  };

  // The newest day with a price above the level: today so far, else this year's or last year's files.
  async function newestAbove(env, r, level, seen, now) {
    const today = nemToday(now), quiet = { t: seen.t, gen: seen.gen, ctx: seen.ctx, now, push() {} };   // files looked through, not answered from
    const live = await read(env, `live/day/${r}/${today}.json`, quiet);
    if (live && live.price && live.price.some((v) => v != null && v > level)) return today;
    for (const y of [+today.slice(0, 4), +today.slice(0, 4) - 1]) {
      const doc = await read(env, level >= LEVEL ? `summary/spikes/${r}/${y}.json` : `summary/${r}/${y}.json`, quiet);
      const highs = doc && (level >= LEVEL ? doc.highest : doc.price_high);
      if (highs) for (let i = doc.dates.length - 1; i >= 0; i -= 1) if (highs[i] != null && highs[i] > level) return doc.dates[i];
    }
    throw new AskError(`No price above $${level}/MWh in ${REGIONS[r]} this year or last. Give a date, or a lower level; price_spikes finds the days above a level in any period.`);
  }

  // A link at one interval, as seen from the region asked: MW into it above zero.
  function linkAt(d, id, r, i) {
    const inward = RID[d.to] === r, other = RID[inward ? d.from : d.to], at = (a) => (a && a[i] != null ? a[i] : null);
    const flow = at(d.flow), a = at(d.export_limit), b = at(d.import_limit), turn = (v) => (v == null ? null : v === 0 ? 0 : -v);
    const mostIn = inward ? a : turn(b), mostOut = inward ? turn(b) : a, into = inward ? flow : turn(flow);
    const known = into != null && mostIn != null && mostOut != null, isIn = known && into >= mostIn - 1, isOut = known && -into >= mostOut - 1;   // within 1 MW, as in power_flows
    return { interconnector: id, ...(LINK_LABELS[id] ? { name: LINK_LABELS[id] } : {}), neighbour: REGIONS[other] || (inward ? d.from : d.to), mw_in: into, most_in: mostIn, most_out: mostOut,
      at_limit: !known ? null : isIn && isOut ? "both" : isIn ? "most_in" : isOut ? "most_out" : "neither",
      neighbour_price: at(inward ? d.price_from : d.price_to) };
  }

  tool("price_spike_detail", "What else was happening in a price spike",
    "What else AEMO recorded around one region's high prices on a day, in one answer. Each spell of prices above a level (default $300/MWh) "
    + "comes with an hour before it, its highest interval and an hour after it side by side: price, demand, net imports, output by fuel, charging and "
    + "rooftop solar, and the change from the hour before to the highest price. Then, at the highest price: the flow and limits of each link to a "
    + "neighbouring region, the strongest limits binding in AEMO's dispatch, and the offers that set the price (published 2 to 6 weeks after each month). "
    + "Then the rebids the region's units lodged from two hours before the spell to its highest price, with the companies' stated reasons, and every 5-minute interval around the spell. "
    + "Use it when asked why a price spiked: it shows what was happening, and doesn't prove what caused the price. Days from November 2010, and today so far. "
    + "Limits and rebids aren't on hand for every day; notes say which are missing. Paged. price_spikes finds the days.",
    { region: REGION_ARG,
      date: { type: "string", description: "Optional: the day, YYYY-MM-DD (NEM time). Defaults to the newest day with a price above the level, today so far included." },
      start: { type: "string", description: "Optional: only spells with a price above the level after this time, HH:MM NEM time. Defaults to 00:00." },
      end: { type: "string", description: "Optional: only spells with a price above the level up to this time, HH:MM NEM time. Defaults to 24:00." },
      level: { type: "number", description: "Optional: the price level in $/MWh, 100 or more; a spell is made of prices above it. Defaults to 300." },
      detail: { type: "string", enum: ["5min", "summary"], description: "Optional: 5min (the default) includes every 5-minute interval around each spell; summary leaves those out." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["region"], async (env, args, seen, now) => {
      const r = region(args.region), level = levelOf(args), today = nemToday(now), page = args.page || 1, full = args.detail !== "summary";
      const date = args.date || await newestAbove(env, r, level, seen, now), live = date === today;
      if (date > today) throw new AskError(`${date} hasn't happened yet: today is ${today}, NEM time.`);
      if (date < FIRST_DAY) throw new AskError(`Days run from ${FIRST_DAY}. price_spikes gives the high prices themselves from July 2009.`);
      const dayKey = (d) => `${d === today ? "live/" : ""}day/${r}/${d}.json`;
      const [d, status] = await Promise.all([read(env, dayKey(date), seen), date >= addDays(today, -7) ? read(env, "status.json", { t: seen.t, gen: seen.gen, ctx: seen.ctx, now, push() {} }) : null]);
      if (!d || !d.price || lastWith(d.price) < 0) throw new AskError(`No figures for ${REGIONS[r]} on ${date}. Days run from 1 November 2010 to the newest complete day, and today from the live figures; whats_available lists AEMO's gaps.`);
      if (seen.first && status && status.latest_day_provisional && status.latest_day === date) seen.first.add(date);

      // The spells with a price above the level in the time asked for, each kept whole, and the pages they fill.
      const lo = args.start == null ? 0 : Math.floor(clock(args.start) / 5), hi = args.end == null ? PER_DAY : Math.floor(clock(args.end) / 5);
      const above = (v) => v != null && v > level, all = spellsOf(d.price, level);
      const spells = all.filter(([a, b]) => d.price.some((v, i) => i >= a && i <= b && i >= lo && i < hi && above(v)));
      const pages = [[]];
      let size = 0;
      for (const s of spells) {
        const n = SPELL_BYTES + (full ? ROW_BYTES * (s[1] - s[0] + 1 + 2 * HOUR) : 0);
        if (size && size + n > SPELL_PAGE_BYTES) { pages.push([]); size = 0; }
        pages[pages.length - 1].push(s); size += n;
      }
      checkPage(page, pages.length);
      const mine = pages[page - 1], peakOf = ([a, b]) => { let k = a; for (let i = a; i <= b; i += 1) if (d.price[i] != null && d.price[i] > d.price[k]) k = i; return k; };

      // Everything the page needs, read side by side.
      const month = date.slice(0, 7), before = addDays(date, -1), after = addDays(date, 1), some = mine.length > 0, get = (yes, key, parse) => (yes ? read(env, key, seen, parse) : null);
      const trading = (i) => (i < 48 ? before : date), ix = some ? await read(env, "index.json", seen) : null;
      const links = Object.entries((ix && ix.links) || {}).filter(([, x]) => (RID[x.from] === r || RID[x.to] === r) && x.first <= date).map(([k]) => k).sort();
      const offerDays = [...new Set(mine.map((s) => trading(peakOf(s))))], recent = date >= RECENT_FROM && date >= addDays(today, -RECENT_DAYS);
      const [prev, next, limitsFile, setters, setIx, linkDocs, offerDocs] = await Promise.all([
        get(mine.some(([a]) => a < HOUR) && before >= FIRST_DAY, dayKey(before)), get(mine.some(([, b]) => b + HOUR >= PER_DAY) && after <= today, dayKey(after)),
        get(some, `constraints/${date}.json`), get(some, `setters/units/${r}/${month}.json`), get(some, "setters/index.json"),
        Promise.all(links.map((k) => get(some, `${live ? "live/" : ""}link/${k}/${date}.json`))), Promise.all(offerDays.map((k) => read(env, `rebids/region/${r}/${k}.json`, seen, openRows)))]);
      const limits = limitsFile || await get(some && recent, `live/limits/${date}.json`);

      // Rows from the day before to the day after, by their place in the day asked for (-1 is the last interval of the day before).
      const rows = new Map([[-1, prev], [0, d], [1, next]].map(([k, x]) => [k, x && x.price ? dayRows(x, x.price.length) : null]));
      const rowAt = (i) => {
        const k = i < 0 ? -1 : i >= PER_DAY ? 1 : 0, j = i - k * PER_DAY, x = rows.get(k) && rows.get(k)[j];
        if (!x || COLUMNS.every((c) => x[c] == null)) return null;   // not on hand, or not yet
        return { interval_ending: `${k ? `${k < 0 ? before : after} ` : ""}${ending(j)}`, ...Object.fromEntries(COLUMNS.map((c) => [c, x[c] ?? null])) };
      };
      const change = (a, b) => (a && b ? Object.fromEntries(COLUMNS.map((c) => [c, a[c] == null || b[c] == null ? null : (c === "price" ? r2 : r1)(b[c] - a[c])])) : null);

      const limitsAt = (i) => {
        const at = limits && limits.intervals[i];
        return at ? at.slice(0, LIMITS).map(([c, mv, limit = null, dispatched = null, over = 0]) => { const [id, description, type, reason] = limits.constraints[c];
          return { constraint: id, description, limit_type: type, reason, marginal_value: mv, limit, dispatched, violated_by: over }; }) : null;
      };
      const setterDay = setters && setters.days && setters.days[date];
      const setAt = (i) => {
        const x = setterDay ? setterDay[i] : null;
        return Array.isArray(x) ? x.map(([unit, offer, side]) => { const u = (setters.units && setters.units[unit]) || []; return { unit, station: u[0] ?? null, company: u[1] ?? null, fuel: u[2] ?? null, offer_price: offer, side }; }) : x ?? null;
      };
      // Rebids lodged from two hours before the spell to when its highest interval began, for the trading day that interval is in; of
      // those whose changes cover that interval, each unit's largest.
      const rebidsBefore = ([a], k) => {
        const day = trading(k), f = offerDocs[offerDays.indexOf(day)];
        if (!f) return null;
        const stamp = (m) => new Date(Date.parse(`${date}T00:00:00Z`) + m * 6e4).toISOString().slice(0, 16), clockOf = (m) => stamp(m).slice(stamp(m).startsWith(date) ? 11 : 0).replace("T", " ");
        const found = matching(f, { lo: stamp(a * 5 - 120), hi: stamp(k * 5 - 1) }).filter((i) => brief(f, i).kind === "REBID").map((i) => offerAt(f, i));
        const at = day === date ? k - 47 : k + 241, by = {}, units = new Map();   // the highest interval in the trading day's own count, 1 to 288
        for (const o of found) { const c = o[3] || "none given"; by[c] = (by[c] || 0) + 1; }
        // What an offer changed isn't in AEMO's record for most past days: then which rebids cover the interval isn't known, and isn't 0.
        const known = found.filter((o) => o[5].some((x) => x[1] != null)).length;
        const covering = found.filter((o) => o[5].some(([, n, x, y]) => n && x <= at && y >= at));
        const mw = (o) => Math.max(...o[5].map((x) => Math.abs(x[4] || 0))), n = (o) => o[5].reduce((t, x) => t + x[1], 0);
        for (const o of covering) { const u = units.get(o[1]) || { count: 0, o }; u.count += 1; if (mw(o) > mw(u.o) || (mw(o) === mw(u.o) && n(o) > n(u.o))) u.o = o; units.set(o[1], u); }
        const top = [...units.values()].sort((x, y) => mw(y.o) - mw(x.o) || n(y.o) - n(x.o) || (x.o[1] < y.o[1] ? -1 : 1)).slice(0, REBIDS);
        return { lodged_from: clockOf(a * 5 - 120), lodged_before: clockOf(k * 5), rebids: found.length, units: new Set(found.map((o) => o[1])).size, by_category: by, rebids_covering_the_highest: found.length && !known ? null : covering.length,
          ...(known && known < found.length ? { rebids_with_changes_on_record: known } : {}),
          largest: found.length && !known ? null : top.map(({ count, o }) => { const u = f.units[o[1]] || {}; return { unit: o[1], station: u.station ?? null, company: u.company ?? null, fuel: u.fuel ?? null, rebids: count, lodged: o[0], category: o[3] || null, reason: o[4] == null ? null : f.reasons[o[4]],
            changed: Object.fromEntries(o[5].map(([dir, c, x, y, m]) => [dir, c ? [c, tradingEnd(x), tradingEnd(y), m] : [0]])) }; }) };
      };

      const answers = mine.map((s) => {
        const [a, b] = s, k = peakOf(s), was = rowAt(a - HOUR), top = rowAt(k), then = rowAt(b + HOUR), high = (x, from, to) => Boolean(x && x.price.slice(Math.max(0, from), Math.max(0, to)).some(above));
        return { first_interval_ending: ending(a), last_interval_ending: ending(b), intervals_above: d.price.slice(a, b + 1).filter(above).length, highest: d.price[k], highest_at: ending(k),
          ...(high(prev, PER_DAY - (HOUR - a), a < HOUR ? PER_DAY : 0) ? { also_above_before_midnight: true } : {}), ...(high(next, 0, b + HOUR + 1 - PER_DAY) ? { also_above_after_midnight: true } : {}),
          an_hour_before: was, at_the_highest: top, an_hour_after: then, change_to_the_highest: change(was, top),
          links: linkDocs.map((x, n) => (x ? linkAt(x, links[n], r, k) : null)).filter(Boolean), limits: limitsAt(k), price_set_by: setAt(k), rebids_before: rebidsBefore(s, k),
          ...(full ? { intervals: Array.from({ length: b - a + 1 + 2 * HOUR }, (_, i) => rowAt(a - HOUR + i)).filter(Boolean).map((x) => [x.interval_ending, ...COLUMNS.map((c) => x[c])]) } : {}) };
      });

      const notes = [...(d.notes || [])], peak = d.price.reduce((k, v, i) => (v != null && (k < 0 || v > d.price[k]) ? i : k), -1), gone = links.filter((_, n) => !linkDocs[n]);
      const window = args.start != null || args.end != null ? ` from ${args.start || "00:00"} to ${args.end || "24:00"}` : "";
      if (!some) notes.push(`No price above $${level}/MWh in ${REGIONS[r]} on ${date}${window}. The day's highest was $${d.price[peak]}/MWh in the 5 minutes ending ${ending(peak)}.${args.start == null && args.end == null && d.price[peak] > LOWEST ? " A lower level shows what was happening around it." : ""}`);
      if (some) {
        if (answers.some((x) => x.limits === null)) notes.push(limits ? "Binding limits aren't on hand for every spell's highest interval." : `Binding limits aren't on hand for ${date}.`);
        if (setIx && setIx.newest && month > setIx.newest && answers.some((x) => x.price_set_by === null)) notes.push(`Who set the price in ${month} isn't published yet: AEMO publishes it 2 to 6 weeks after a month ends. The newest month on hand is ${setIx.newest}.`);
        else if (answers.some((x) => x.price_set_by === null)) notes.push("Who set the price isn't in the records on hand for every spell's highest interval.");
        offerDays.forEach((k, n) => { if (!offerDocs[n]) notes.push(`Rebids aren't on hand for the trading day of ${k} (4 am to 4 am).${k >= addDays(today, -1) ? " Each day's arrive by about 7 am the next morning." : ""}`); });
        if (answers.some((x) => x.rebids_before && x.rebids_before.rebids && x.rebids_before.rebids_covering_the_highest === null)) notes.push("What each rebid changed isn't in AEMO's record for this trading day (true of most days from June 2016 to November 2026), so how many of them covered the highest price isn't known.");
        if (gone.length) notes.push(`Flows aren't on hand for ${gone.map((k) => LINK_LABELS[k] || k).join(", ")} on ${date}.`);
      }
      return {
        answer: { region: REGIONS[r], date, live_so_far: live ? `to ${ending(lastWith(d.price))}, as AEMO first publishes it` : false, level, start: args.start || null, end: args.end || null, detail: full ? "5min" : "summary",
          day: { highest: d.price[peak], highest_at: ending(peak), intervals_above: d.price.filter(above).length, spells: all.length }, spells_found: spells.length, page, pages: pages.length, next_page: page < pages.length ? page + 1 : null,
          ...(full ? { columns: ["interval_ending", ...COLUMNS] } : {}), spells: answers, notes },
        definitions: {
          page: PAGE_DEFS.page, pages: PAGE_DEFS.pages, next_page: PAGE_DEFS.next_page, day: "the whole day, whatever times were asked for", spells_found: "spells in the time asked for, over all pages",
          level: "a spell is made of 5-minute prices above this, $/MWh", spells: "each spell of prices above the level, in time order. High prices less than an hour apart count as one spell, so some prices inside a spell can be at or below the level. A spell stops at midnight",
          first_interval_ending: "when the spell's first 5 minutes above the level ends, NEM time", last_interval_ending: "when its last 5 minutes above the level ends",
          intervals_above: "5-minute intervals with a price above the level", highest: "the highest 5-minute price, $/MWh", highest_at: "when: the time the 5 minutes ends (the first, where several are equal)",
          also_above_before_midnight: "the price was above the level less than an hour before the spell, on the day before: ask for that day too", also_above_after_midnight: "the same, less than an hour after it, on the day after",
          an_hour_before: "the 5 minutes ending an hour before the spell's first interval; null if not on hand", at_the_highest: "the 5 minutes with the highest price", an_hour_after: "the 5 minutes ending an hour after the spell's last interval; null if it hasn't happened yet or isn't on hand",
          change_to_the_highest: "the highest interval's figures less those an hour before the spell: below zero, it fell. Charging is given below zero, so for charging a change above zero means less of it",
          interval_ending: "when the 5 minutes ends, NEM time, with the date in front where it is another day", price: `the region's 5-minute price, $/MWh, ${TO_THE_CENT}`, demand: "AEMO's scheduled demand (total demand), MW",
          net_imports: "MW coming in from other regions; below zero, going out; from AEMO's dispatch, not a measurement", coal: "each fuel (coal, gas, hydro, wind farms, solar farms, battery, other): output in MW, AEMO's reading at the start of the 5 minutes; null where AEMO's records have none",
          charging: "batteries charging and pumped hydro pumping, MW, below zero", rooftop: "AEMO's estimate of rooftop solar, MW, the same in each 5 minutes of its half hour",
          links: "each interconnector to a neighbouring region at the highest price", mw_in: "MW flowing into the region asked for: AEMO's dispatch target; below zero, flowing out",
          most_in: "the most AEMO's dispatch would let flow in, MW; below zero, power had to flow out", most_out: "the most it would let flow out, MW; below zero, power had to flow in",
          at_limit: "which of the two the flow was within 1 MW of, or past: most_in, most_out, both or neither", neighbour_price: "the neighbouring region's price in the same 5 minutes, $/MWh",
          limits: `the limits with the ${LIMITS} largest marginal values in AEMO's dispatch at the highest price, anywhere in the NEM: AEMO's record doesn't say which regions' prices each one moved. network_limits gives the rest`,
          constraint: "AEMO's code for the limit", description: "AEMO's own words for it (for some older days, a later version's: network_limits marks which); null where none are on hand", limit_type: "AEMO's kind of limit", reason: "for a limit, AEMO's reason for it; for a rebid, the reason the company stated, in its own words",
          marginal_value: "$/MWh: how much the cost of dispatch would change with one more MW of the limit. One far beyond the price cap comes from the penalties AEMO's dispatch puts on breaking a limit, not a price anyone pays",
          limit: "the limit, usually MW", dispatched: "what was dispatched against it; null where AEMO's records don't have it, as before November 2010", violated_by: "how far the limit was broken: above zero, over a limit it had to stay under; below zero, short of one it had to reach; 0 if it wasn't",
          price_set_by: "the offers AEMO's records give as setting the price at the highest interval; [] if they name none; \"adjusted\" where the price was changed after dispatch (for example, held at the market price cap) or the market was suspended, so no offer is counted as setting it (who_set_the_price gives the other intervals); null if not on hand (see notes)",
          offer_price: "the unit's offer as AEMO refers it to the region, $/MWh", side: "gen: an offer to generate; load: a bid to consume", company: "the participant AEMO lists for the unit",
          rebids_before: "rebids the region's units lodged from two hours before the spell to when its highest interval began, for the trading day (4 am to 4 am) that interval is in; null if not on hand",
          lodged_from: "from this time, NEM time", lodged_before: "up to this time", rebids: "how many rebids; in largest, how many of that unit's cover the highest interval", units: "by how many units",
          by_category: `by the category the company gave: ${Object.entries(REBID_KINDS).map(([k, v]) => `${k}, ${v}`).join("; ")}`,
          rebids_covering_the_highest: "of those, rebids whose first and last changed intervals are on either side of the highest one (or are it); null where AEMO's record doesn't say what they changed", rebids_with_changes_on_record: "how many of the rebids have what they changed on record, where some don't: only those can count as covering",
          largest: `of rebids_covering_the_highest, one for each of ${REBIDS} units: the units' largest changes in maximum availability, then the most intervals changed. A rebid that only moved MW between price bands shows 0 MW here; from 22 December 2026 the rebids tool, asked for a unit, gives those in full`,
          lodged: "when AEMO received it, NEM time", changed: "by direction (GEN offers to generate, LOAD bids to consume): how many 5-minute intervals it changed, the ends of the first and last, and the largest change in maximum availability in any of them (MW); [0] where it changed nothing ahead",
          columns: "what each value in a row of intervals is, in order", intervals: "every 5-minute interval from an hour before the spell to an hour after it",
        },
        note: NOTE, page: `${SITE_URL}/#${r}/${date}`,
      };
    });
}
