// Wind and solar farm output curtailed, state by state: one tool of the MCP server (see index.js), from the files
// scripts/display/more/curtailed.py makes: a month of 5-minute figures, and a year of days with each month's hours of the day.
const FIRST_DAY = "2014-06-01";   // scripts/display/more/curtailed.py says why
const PER_DAY = 288;
export const REGION_DAYS_PER_PAGE = 1;   // region-days of 5-minute rows a page holds (about 55 KB with wind and solar)
export const ROWS_PER_PAGE = 186;        // daily or monthly rows a page holds: a month of days for the five regions and the NEM (about 58 KB)
const HOUR_FILES = 25;                   // yearly files an average day reads at most
const FARM_MONTHS = 60;                  // months of one farm's days read at most
const KINDS = ["wind", "solar"];
const ESTIMATE = "These are estimates: what AEMO forecast each wind and solar farm could make (or what the farm offered, if less), minus the output AEMO's dispatch asked of it.";
const NOTE = "Estimates worked out from AEMO's dispatch records. They don't say why output was curtailed: AEMO's records don't separate limits on the network from the farms' own offers.";
const METHOD = "farm by farm, every 5 minutes: AEMO's forecast of what the farm could make, or the availability it offered where that was lower, less AEMO's dispatch target for it where the target was lower; added up for the state. "
  + "It covers the wind and solar farms AEMO forecasts and dispatches (semi-scheduled farms: most of 30 MW or more); older and smaller farms outside that aren't in it, and neither is rooftop solar. Far more farms are counted now than in the early years (farms says how many), so compare percentages, not totals, over long periods. Figures begin in June 2014: before then AEMO's records leave what the farms could have made uncertain";

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, PAGE_DEFS, TO_THE_CENT, regionList, checkPage, r1, r2, sum, addDays, lastOfMonth, monthsFrom, dayOrMonth, ending, periodDays, yearlyRows } = kit;
  const pct = (c, a) => (a > 0 ? r1((100 * c) / a) : null);
  const both = (list) => (list.every((v) => v == null) ? null : sum(list));

  // One day of a yearly file, for the fuels asked.
  const dayOf = (kinds) => (doc, i) => {
    const g = Object.fromEntries(KINDS.map((k) => [k, doc[`${k}_available_mwh`][i] == null ? null : { a: doc[`${k}_available_mwh`][i], c: doc[`${k}_curtailed_mwh`][i] }]));
    if (kinds.every((k) => !g[k])) return null;
    return { date: doc.dates[i], region: doc.region, g, farms: (doc.farms || {})[doc.dates[i].slice(0, 7)] || {}, short: doc.intervals[i] < PER_DAY };
  };
  const figures = (a, c) => ({ available_mwh: Math.round(a), curtailed_mwh: Math.round(c), curtailed_pct: pct(c, a) });
  const roll = (kinds) => (list, label, regionName) => {
    const out = { period: label, region: regionName, days: new Set(list.map((x) => x.date)).size }, add = (k, f) => sum(list.map((x) => (x.g[k] ? x.g[k][f] : 0)));
    for (const k of kinds) if (list.some((x) => x.g[k])) out[k] = figures(add(k, "a"), add(k, "c"));
    if (kinds.every((k) => out[k]) && kinds.length > 1) out.wind_and_solar = figures(add("wind", "a") + add("solar", "a"), add("wind", "c") + add("solar", "c"));
    // The most farms counted in any month of the row, state by state.
    const farms = {};
    for (const x of list) for (const k of kinds) { const at = farms[`${x.region} ${k}`] || 0; farms[`${x.region} ${k}`] = Math.max(at, x.farms[k] || 0); }
    out.farms = Object.fromEntries(kinds.map((k) => [k, sum(Object.entries(farms).filter(([w]) => w.endsWith(` ${k}`)).map(([, n]) => n))]));
    const short = [...new Set(list.filter((x) => x.short).map((x) => x.date))];
    return { ...out, ...(short.length ? { days_with_gaps: short } : {}) };
  };

  // One farm, or the farms of a station: a month's file has every farm's days (farms/<month>.json).
  async function oneFarm(env, args, seen, now) {
    const { from, to, dates } = await periodDays(env, args, seen, FIRST_DAY), un = String(args.unit || "").trim().toUpperCase(), st = String(args.station || "").trim().toLowerCase();
    if (!dates.length) throw new AskError(`No figures from ${from} to ${to}: they run from 1 June 2014 to yesterday.`);
    const months = monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7));
    if (months.length > FARM_MONTHS) throw new AskError(`Ask for up to ${FARM_MONTHS} months of one farm at a time.`);
    const docs = (await Promise.all(months.map((m) => read(env, `farms/${m}.json`, seen)))).filter(Boolean), found = new Map(), elsewhere = new Map(), regs = regionList(args.region), fuel = args.fuel && args.fuel !== "both" ? args.fuel : null;
    for (const d of docs) for (const [u, f] of Object.entries(d.farms)) if (un ? u === un : String(f.station || "").toLowerCase().includes(st)) (regs.includes(f.region) && (!fuel || f.fuel === fuel) ? found : elsewhere).set(u, { station: f.station, region: REGIONS[f.region], fuel: f.fuel, capacity_mw: f.capacity_mw });
    // A farm whose whole name is given, where others' names start with it (Hornsdale Wind Farm, and 2 and 3), is the one meant.
    if ([...found.values()].some((x) => x.station.toLowerCase() === st)) for (const [u, x] of found) if (x.station.toLowerCase() !== st) found.delete(u);
    const names = [...new Set([...found.values()].map((x) => x.station))];
    if (!found.size && elsewhere.size) throw new AskError(`Not with that ${[fuel && "fuel", args.region && "region"].filter(Boolean).join(" and ")}: ${[...new Set([...elsewhere.values()].map((x) => `${x.station} is a ${x.fuel} farm in ${x.region}`))].slice(0, 5).join("; ")}.`);
    if (!found.size) throw new AskError(`No wind or solar farm "${args.unit || args.station}" in AEMO's dispatch then. Farms AEMO doesn't forecast and dispatch (mostly under 30 MW, or older) have no figures. Use search to find a unit's code.`);
    if (names.length > 1) throw new AskError(`"${args.station}" matches ${names.length} farms: ${names.slice(0, 12).join("; ")}. Give more of the name, or a unit code.`);
    const byDay = args.detail === "daily", rows = new Map(), whole = [];
    const put = (list) => { const t = { a: 0, c: 0, b: 0, days: new Set(), short: new Set(), unpriced: false }; for (const x of list) { t.a += x.a; t.c += x.c; if (x.b == null) t.unpriced = true; else t.b += x.b; t.days.add(x.date); if (x.n < PER_DAY) t.short.add(x.date); }
      return { days: t.days.size, available_mwh: r1(t.a), curtailed_mwh: r1(t.c), curtailed_pct: pct(t.c, t.a), ...(t.unpriced ? {} : { curtailed_while_price_below_0_mwh: r1(t.b), that_share_of_curtailed_pct: pct(t.b, t.c) }), ...(t.short.size ? { days_with_gaps: t.short.size } : {}) }; };
    for (const d of docs) for (const u of found.keys()) { const f = d.farms[u]; if (f) f.available.forEach((a, i) => { const date = `${d.month}-${String(i + 1).padStart(2, "0")}`; if (a == null || date < dates[0] || date > dates[dates.length - 1]) return; const x = { date, a, c: f.curtailed[i] || 0, b: f.curtailed_below_0[i], n: f.intervals[i] }, k = byDay ? date : d.month; rows.set(k, [...(rows.get(k) || []), x]); whole.push(x); }); }
    if (!whole.length) throw new AskError(`No figures for ${names[0]} from ${from} to ${to}.`);
    return { answer: { estimate: ESTIMATE, station: names[0], units: [...found.keys()], region: [...found.values()][0].region, fuel: [...found.values()][0].fuel, from: dates[0], to: dates[dates.length - 1], whole_period: put(whole), rows_by: byDay ? "day" : "month", rows: [...rows].sort().map(([period, list]) => ({ period, ...put(list) })) },
      definitions: { estimate: "what kind of figure these are", method: METHOD.replace("; added up for the state", ""), available_mwh: "what the farm could have made, MWh", curtailed_mwh: "how much of that was curtailed, MWh", curtailed_pct: "as a percentage of what it could have made", curtailed_while_price_below_0_mwh: "the part curtailed in intervals when its state's price was below $0, when farms often choose to make less. AEMO's records don't say which limit or offer held a farm down, so this is a guide, not the split", that_share_of_curtailed_pct: "that part as a percentage of all that was curtailed", days_with_gaps: "days AEMO's records lack some intervals", days: "days with figures", rows: "a row for each day or month" },
      page: `${SITE_URL}/record`, note: NOTE };
  }

  CHECK.curtailment = (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (a.unit && a.station) throw new AskError("Give a unit code (unit) or part of a farm's name (station), not both.");
    if ((a.unit || a.station) && ["5min", "by_hour"].includes(a.detail)) throw new AskError(`One farm's figures are by day or month: ask for detail: daily or monthly. ${a.detail === "by_hour" ? "The average day, hour by hour, is" : "Every 5 minutes is"} for a state or the NEM: leave out unit and station.`); };

  tool("curtailment", "Wind and solar output curtailed",
    "How much wind farm and solar farm output was curtailed (the farms made less than they could have, because of limits on the network or because of "
    + "their own offers, for example when prices are below zero; AEMO's records don't separate the two), in one region, several or all five (the default), over "
    + "any period from June 2014. Full detail by default: a row for every 5-minute interval with what the farms could have made, what was curtailed and "
    + "the percentage, beside the price, one region-day a page (the first page in full, how many pages there are, and the page to ask for next). "
    + "detail: daily or monthly gives MWh available, MWh curtailed and the percentage for each day or month and region (and the whole NEM when all "
    + "five are asked), with each region's whole period; by_hour gives the average day over the period, hour by hour. Estimates from AEMO's dispatch "
    + "records of each farm. Rooftop solar isn't in it. For one farm, give unit or station: its MWh available and curtailed by day or month, and how much of that was while the price was below zero.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      fuel: { type: "string", enum: ["wind", "solar", "both"], description: "Optional: wind (wind farms), solar (solar farms) or both. Defaults to both." },
      detail: { type: "string", enum: ["5min", "daily", "monthly", "by_hour"], description: "Optional: 5min (the default) for every 5-minute interval, daily or monthly for a row for each day or month, or by_hour for the average day. One farm has daily or monthly (its default)." },
      unit: { type: "string", description: "Optional: one farm, by AEMO's unit code, for example STOCKYD1. The rows are then by month, or by day with detail: daily." },
      station: { type: "string", description: "Optional instead of unit: part of a farm's name, for example Stockyard Hill." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen, now) => {
      if (args.unit || args.station) return oneFarm(env, args, seen, now);
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "5min";
      const kinds = !args.fuel || args.fuel === "both" ? KINDS : [args.fuel];
      const { from, to, newest, dates } = await periodDays(env, args, seen, FIRST_DAY);
      const none = () => new AskError(`No figures for ${kinds.map((k) => `${k} farms`).join(" and ")} in ${regs.length === 5 ? "the NEM" : names.join(", ")} from ${from} to ${to}: figures run from 1 June 2014, or from when a state's first such farm is in AEMO's dispatch records, to the newest complete day (${newest || "see whats_available"}); a day's come in the morning after.`);
      if (!dates.length) throw none();
      const common = { estimate: ESTIMATE, regions: names, from: dates[0], to: dates[dates.length - 1], detail };
      const defs = { ...PAGE_DEFS, estimate: "what kind of figure these are", method: METHOD,
        curtailed_pct: "the share of what the farms could have made that was curtailed, %; null where they could have made nothing" };
      const link = `${SITE_URL}/#${regs[0]}/${dates[dates.length - 1]}`;

      if (detail === "5min") {
        const items = dates.flatMap((d) => regs.map((r) => [d, r])), pages = Math.ceil(items.length / REGION_DAYS_PER_PAGE);
        checkPage(page, pages);
        const mine = items.slice((page - 1) * REGION_DAYS_PER_PAGE, page * REGION_DAYS_PER_PAGE), days = [], lacking = [];
        for (const [d, r] of mine) {
          const [f, day] = await Promise.all([read(env, `curtailed/${r}/${d.slice(0, 7)}.json`, seen), read(env, `day/${r}/${d}.json`, seen)]);
          const at = (+d.slice(8) - 1) * PER_DAY, have = f ? kinds.filter((k) => f[`${k}_available`] && f[`${k}_available`].slice(at, at + PER_DAY).some((v) => v != null)) : [];
          if (!have.length) { lacking.push(`${d} ${REGIONS[r]}`); continue; }
          const rows = Array.from({ length: PER_DAY }, (_, i) => {
            const row = { interval_ending: ending(i), price: day && day.price ? r2(day.price[i]) : null };
            for (const k of have) { const a = f[`${k}_available`][at + i] ?? null, c = f[`${k}_curtailed`][at + i] ?? null; row[`${k}_available`] = a; row[`${k}_curtailed`] = c; row[`${k}_curtailed_pct`] = a == null ? null : pct(c, a); }
            return row;
          });
          days.push({ date: d, region: REGIONS[r], farms: Object.fromEntries(kinds.map((k) => [k, f.farms[k]])), intervals: rows });
        }
        if (!days.length && pages === 1) throw none();
        return {
          answer: { ...common, page, pages, next_page: page < pages ? page + 1 : null, days, ...(lacking.length ? { days_without_figures: lacking } : {}) },
          definitions: { ...defs, days: "this page's region-day (a page holds one: the whole answer runs by date, then region)",
            farms: "how many wind farms and solar farms the figures count that month",
            intervals: `every 5-minute interval, a row each, by the time it ends: price, $/MWh (${TO_THE_CENT}); wind_available and solar_available, what the farms could have made, MW; wind_curtailed and solar_curtailed, how much of it was curtailed, MW (over 12 for the MWh in the 5 minutes); and the percentage. Null where AEMO's records have no figure; a fuel with no such farms in the state is left out`,
            days_without_figures: "region-days on this page with no figures: no such farms in the state then, or AEMO's records not in yet" },
          page: link, note: NOTE,
        };
      }

      if (detail === "by_hour") {
        const first = dates[0], last = dates[dates.length - 1], months = monthsFrom(first.slice(0, 7), last.slice(0, 7));
        const asked = [...new Set(months.map((m) => m.slice(0, 4)))];
        if (asked.length * regs.length > HOUR_FILES) throw new AskError(`Ask for at most ${HOUR_FILES} region-years at a time for the average day (this is ${asked.length * regs.length}): fewer regions, or fewer years.`);
        const whole = (m) => first <= `${m}-01` && last >= lastOfMonth(m), docs = {};
        await Promise.all(regs.flatMap((r) => [...(months.some(whole) ? asked.map((y) => `${r}/${y}`) : []), ...months.filter((m) => !whole(m)).map((m) => `${r}/${m}`)])
          .map(async (k) => { docs[k] = await read(env, `curtailed/${k}.json`, seen); }));
        // Each region: whole days counted, and MWh in each hour of the day, summed over them.
        const add = (r) => {
          const t = { days: 0, of: {} };   // of: the days each fuel has figures, from the state's first such farm
          const count = (k, n) => { t.of[k] = (t.of[k] || 0) + n; };
          const put = (k, w, h, v) => { const a = (t[`${k}_${w}`] = t[`${k}_${w}`] || new Array(24).fill(0)); a[h] += v; };
          for (const m of months) {
            if (whole(m)) {
              const got = ((docs[`${r}/${m.slice(0, 4)}`] || {}).by_hour_mwh || {})[m];
              if (!got) continue;
              t.days += got.days;
              for (const k of kinds) if (got[`${k}_available`]) { count(k, got.days); for (const w of ["available", "curtailed"]) got[`${k}_${w}`].forEach((v, h) => put(k, w, h, v)); }
              continue;
            }
            const f = docs[`${r}/${m}`];
            for (let d = first > `${m}-01` ? first : `${m}-01`; f && d <= last && d.slice(0, 7) === m; d = addDays(d, 1)) {
              const at = (+d.slice(8) - 1) * PER_DAY, cut = (k, w) => (f[`${k}_${w}`] || []).slice(at, at + PER_DAY), have = KINDS.filter((k) => cut(k, "available").length === PER_DAY);
              if (!have.length || Array.from({ length: PER_DAY }, (_, i) => have.every((k) => cut(k, "available")[i] == null)).some(Boolean)) continue;   // whole days only
              t.days += 1;
              for (const k of kinds.filter((x) => have.includes(x))) { count(k, 1); for (const w of ["available", "curtailed"]) cut(k, w).forEach((v, i) => put(k, w, Math.floor(i / 12), (v || 0) / 12)); }
            }
          }
          return t;
        };
        const sums = regs.map(add), average = [];
        const rowsFor = (region, list) => {
          const have = kinds.filter((k) => list.some((t) => t[`${k}_available`])), days = Math.max(0, ...list.map((t) => t.days));
          if (!have.length || !days) return;
          // Each fuel is averaged over the days from its first farm on: the NEM's, from the first in any state.
          const daysOf = Object.fromEntries(have.map((k) => [k, Math.max(...list.map((t) => t.of[k] || 0))]));
          average.push({ region, days, ...Object.fromEntries(have.filter((k) => daysOf[k] !== days).map((k) => [`${k}_days`, daysOf[k]])), hours: Array.from({ length: 24 }, (_, h) => {
            const row = { hour_ending: `${String(h + 1).padStart(2, "0")}:00` };
            for (const k of have) {
              const mw = (w) => both(list.map((t) => (t[`${k}_${w}`] ? t[`${k}_${w}`][h] / daysOf[k] : null))), a = mw("available"), c = mw("curtailed");
              row[`${k}_available`] = r1(a); row[`${k}_curtailed`] = r1(c); row[`${k}_curtailed_pct`] = pct(c, a);
            }
            return row;
          }) });
        };
        regs.forEach((r, i) => rowsFor(REGIONS[r], [sums[i]]));
        if (regs.length === 5) rowsFor("the NEM", sums);
        if (!average.length) {
          if (dates.length <= 31 && Object.values(docs).some(Boolean)) throw new AskError("AEMO's records lack some 5-minute intervals on every day asked for, and the average day counts whole days only: ask for detail daily or 5min.");
          throw none();
        }
        return {
          answer: { ...common, average_day: average },
          definitions: { ...defs, average_day: "the average day over the period for each region, and for the NEM (the five regions added up) when all are asked",
            days: "the whole days averaged (a day with a gap in AEMO's records is left out)", wind_days: "the days wind is averaged over, where that is fewer: from the first wind farm in the figures", solar_days: "the days solar is averaged over, where that is fewer: from the first solar farm in the figures",
            hours: "each hour of the day by the time it ends: the average MW the farms could have made, the average MW curtailed, and the percentage; a fuel with no such farms in the state is left out" },
          page: link, note: NOTE,
        };
      }

      const y = await yearlyRows(env, seen, { regs, dates, byDay: detail === "daily", page, rowsPerPage: ROWS_PER_PAGE, file: (r, v) => `curtailed/${r}/${v}.json`, dayOf: dayOf(kinds), roll: roll(kinds) });
      if (!y.rows.length && y.pages === 1) throw none();
      return {
        answer: { ...common, page, pages: y.pages, next_page: page < y.pages ? page + 1 : null, whole_period: y.whole, ...(y.note ? { whole_period_note: y.note } : {}), rows_by: detail === "daily" ? "day" : "month", rows: y.rows },
        definitions: { ...defs, period: "the day or month the row covers (whole period for the whole answer's total)", region: "the region, or the NEM: the five regions added up", days: "days with figures in the row",
          available_mwh: "what the farms could have made, MWh", curtailed_mwh: "how much of that was curtailed, MWh", wind: "wind farms", solar: "solar farms", wind_and_solar: "the two added up",
          farms: "how many wind farms and solar farms the figures count (the most in any month of the row)",
          days_with_gaps: "days when AEMO's own records lack some intervals: the row counts the intervals it has",
          whole_period: "each region's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and region on this page, by date then region; a fuel with no such farms in the state is left out",
          whole_period_note: "why the whole period isn't added up in this answer" },
        page: link, note: NOTE,
      };
    });
}
