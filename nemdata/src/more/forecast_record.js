// AEMO's past forecasts beside what happened: one tool of the MCP server (see index.js). Its files, forecasts/<region>/<month>.json,
// are built by scripts/display/more/forecast_record.py.
export const FIRST_DAY = "2024-12-01", FIRST_MONTH = "December 2024", AHEAD = [1, 4, 12, 24], SPIKE = 300;
export const REGION_DAYS_PER_PAGE = 8, REGION_DAYS_ONE_AHEAD = 22;   // half-hourly: all four distances, or one (about 60 KB)
export const DAILY_ROWS_PER_PAGE = 600, FILES_PER_PAGE = 36;
const NOTE = "AEMO's published forecasts beside AEMO's recorded figures. Companies change their offers after seeing a forecast, so a difference isn't a mistake. This says nothing about why.";
const FIGURES = ["hours_ahead", "half_hours", "price_difference_size", "price_difference", "above_300_not_forecast", "forecast_above_300_not_reached", "above_300_and_forecast",
  "demand_difference_size", "demand_difference"];
const SIGN = "actual less forecast: above zero, it turned out higher than forecast; below zero, lower";
const METHOD = "AEMO runs its pre-dispatch forecast every half hour, on the half hour, and publishes it a few minutes later. A forecast 4 hours ahead is from the run that started 4 hours before the "
  + "half hour began (or the newest one before that, where AEMO's archive lacks it), and so on. A run covers every half hour to 4 am at the end of the last trading day it has offers for, 16 to 40 hours, so "
  + "24 hours ahead there are no forecasts for half hours from 4 am to 12:30 pm. Forecasts are AEMO's as published; actual figures are averages of AEMO's six 5-minute figures in the half hour, and the differences are our sums.";
const NOT_ALIKE = "24 hours ahead leaves out half hours from 4 am to 12:30 pm, so don't set it beside 1, 4 and 12 hours ahead unless compare is same_half_hours";
const SUMMARY_DEFS = {
  columns: `what each value in a row is, in order; ${NOT_ALIKE}`, hours_ahead: "how far ahead the forecast was made, hours (see method)",
  compare: "all: each row counts every half hour that has a forecast at its own distance ahead; same_half_hours: only half hours with a forecast at all four distances, so the distances can be set side by side",
  half_hours: `how many half hours the row compares: those with a forecast and an actual figure, for price and demand. ${NOT_ALIKE}`,
  price_difference_size: "the average size of the difference between actual and forecast price, whichever way it went, $/MWh",
  price_difference: `the average difference in price with its sign, $/MWh (${SIGN})`,
  above_300_not_forecast: "half hours when the actual price was above $300/MWh and the forecast wasn't",
  forecast_above_300_not_reached: "half hours when the forecast was above $300/MWh and the actual price wasn't", above_300_and_forecast: "half hours when both were above $300/MWh",
  demand_difference_size: "the average size of the difference between actual and forecast demand, whichever way it went, MW",
  demand_difference: `the average difference in demand with its sign, MW (${SIGN})`,
  whole_period: "a row for each region on this page and distance ahead, over the whole period asked",
};

// What a row of a summary adds up. A half hour counts where price and demand both have a forecast and an actual figure.
const nothing = () => ({ n: 0, size: 0, sum: 0, only: 0, called: 0, both: 0, dsize: 0, dsum: 0 });
// same: only those with a forecast at every distance ahead. sumOf(i): the row a half hour belongs to.
function count(f, h, from, to, same, sumOf) {
  const every = same ? AHEAD.flatMap((k) => [f.price.forecast[k], f.demand.forecast[k]]) : [];
  const P = f.price.actual, D = f.demand.actual, PF = f.price.forecast[h], DF = f.demand.forecast[h];
  for (let i = from; i < to; i += 1) {
    const p = P[i], d = D[i], pf = PF[i], df = DF[i];
    if (p == null || d == null || pf == null || df == null || every.some((x) => x[i] == null)) continue;
    const t = sumOf(i);
    t.n += 1; t.size += Math.abs(p - pf); t.sum += p - pf; t.dsize += Math.abs(d - df); t.dsum += d - df;
    if (p > SPIKE && pf > SPIKE) t.both += 1; else if (p > SPIKE) t.only += 1; else if (pf > SPIKE) t.called += 1;
  }
}
const added = (list) => list.reduce((a, b) => Object.fromEntries(Object.keys(a).map((k) => [k, a[k] + b[k]])), nothing());

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, PAGE_DEFS, regionList, checkPage, periodDays, monthsFrom, dayOrMonth, ending, r1, r2, addDays, lastOfMonth } = kit;
  CHECK.forecast_record = (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (a.compare === "same_half_hours" && (a.detail || "30min") === "30min") throw new AskError("compare: same_half_hours goes with detail: daily, monthly or by_hour."); };
  const figures = (h, t) => [h, t.n, ...(t.n ? [r2(t.size / t.n), r2(t.sum / t.n), t.only, t.called, t.both, r1(t.dsize / t.n), r1(t.dsum / t.n)] : [null, null, null, null, null, null, null])];
  const less = (a, b, round) => (a == null || b == null ? null : round(a - b));

  tool("forecast_record", "AEMO's past forecasts and what happened",
    `How AEMO's past forecasts of price and demand compared with what happened, in one region, several or all five (the default), from ${FIRST_MONTH} to `
    + "the newest month in AEMO's archive (a month arrives about 3 weeks after it ends). Forecasts made 1, 4, 12 and 24 hours ahead. Full detail by default: every "
    + "half hour's actual price and demand, each forecast and the difference, paged (the first page in full, how many pages there are, and the page to ask for "
    + "next). detail: daily, monthly or by_hour (hour of the day) gives the average size of the difference, the average difference with its sign, and how often "
    + "the price went above $300/MWh when the forecast didn't, and the other way round. 24 hours ahead has no forecasts for 4 am to 12:30 pm, so its averages aren't like for like with the other distances; "
    + "compare: same_half_hours makes them so. For AEMO's forecast of the hours to come, use price_forecast.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      ahead: { type: "integer", enum: AHEAD, description: "Optional: only forecasts made this many hours ahead: 1, 4, 12 or 24. Defaults to all four." },
      detail: { type: "string", enum: ["30min", "daily", "monthly", "by_hour"], description: "Optional: 30min (the default) for every half hour; daily or monthly for a row for each day or month; by_hour for a row for each hour of the day over the whole period." },
      compare: { type: "string", enum: ["all", "same_half_hours"], description: "Optional, with detail daily, monthly or by_hour: all (the default) counts every half hour with a forecast at each distance ahead; same_half_hours counts only those with a forecast at all four, so 1, 4, 12 and 24 hours ahead can be compared fairly." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen) => {
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "30min", compare = args.compare || "all", same = compare === "same_half_hours";
      const aheads = args.ahead ? [args.ahead] : AHEAD, file = (r, m) => read(env, `forecasts/${r}/${m}.json`, seen);
      const asked = await periodDays(env, args, seen, FIRST_DAY), n = asked.dates.length;
      // The newest month on hand is found from the period's end: AEMO's archive runs about 3 weeks behind.
      const held = n ? monthsFrom(asked.dates[0].slice(0, 7), asked.dates[n - 1].slice(0, 7)) : [];
      const docs = {};
      while (held.length && !(docs[`${regs[0]}/${held[held.length - 1]}`] = await file(regs[0], held[held.length - 1]))) held.pop();
      if (!held.length) {
        // Say to which day they do run: the newest of the last few months that is on hand.
        let m = String(asked.newest || "").slice(0, 7), newest = null;
        for (let i = 0; i < 4 && m && asked.to >= FIRST_DAY && !newest; i += 1, m = addDays(`${m}-01`, -1).slice(0, 7)) if (await file(regs[0], m)) newest = lastOfMonth(m);
        throw new AskError(`No past forecasts on hand for ${asked.from} to ${asked.to}. They run from 1 ${FIRST_MONTH} to ${newest ? `${newest}, ` : ""}the end of the newest month in AEMO's archive: a whole month arrives at once, about 3 weeks after it ends${newest ? `, so nothing after ${newest} is on hand yet` : ""}.`);
      }
      const dates = asked.dates.filter((d) => d.slice(0, 7) <= held[held.length - 1]), last = dates[dates.length - 1], late = last < asked.dates[n - 1] ? { not_on_hand_yet: `${addDays(last, 1)} to ${asked.dates[n - 1]}: past forecasts run to ${last}, and a whole month arrives at once, about 3 weeks after it ends` } : {};
      const load = (keys) => Promise.all([...new Set(keys)].map(async (k) => { docs[k] = docs[k] || await file(...k.split("/")); }));
      const common = (pages) => ({ regions: names, from: dates[0], to: last, ...late, detail, hours_ahead: aheads, ...(detail === "30min" ? {} : { compare }), page, pages, next_page: page < pages ? page + 1 : null });
      const done = (answer, defs) => ({ answer, definitions: { ...PAGE_DEFS, ...(late.not_on_hand_yet ? { not_on_hand_yet: "the days asked for that AEMO's archive doesn't have yet" } : {}), hours_ahead: SUMMARY_DEFS.hours_ahead, ...defs, method: METHOD }, note: NOTE, page: `${SITE_URL}/prices#${regs[0]}/${last}` });

      if (detail === "30min" || detail === "daily") {
        const byDay = detail === "daily", items = dates.flatMap((d) => regs.map((r) => [d, r]));
        const per = byDay ? DAILY_ROWS_PER_PAGE / aheads.length : aheads.length > 1 ? REGION_DAYS_PER_PAGE : REGION_DAYS_ONE_AHEAD;
        const pages = Math.ceil(items.length / per);
        checkPage(page, pages);
        const mine = items.slice((page - 1) * per, page * per), lacking = [], out = [];
        await load(mine.map(([d, r]) => `${r}/${d.slice(0, 7)}`));
        for (const [d, r] of mine) {
          const f = docs[`${r}/${d.slice(0, 7)}`], at = (+d.slice(8) - 1) * 48;
          if (!f || f.price.actual.slice(at, at + 48).every((v) => v == null)) lacking.push(`${d} ${REGIONS[r]}`);
          else if (byDay) for (const h of aheads) { const t = nothing(); count(f, h, at, at + 48, same, () => t); out.push([d, REGIONS[r], ...figures(h, t)]); }
          else out.push({ date: d, region: REGIONS[r], half_hours: Array.from({ length: 48 }, (_, k) => [ending(k, 30), ...[["price", r2], ["demand", r1]].flatMap(([key, round]) => {
            const a = f[key].actual[at + k];
            return [a, ...aheads.flatMap((h) => { const v = f[key].forecast[h][at + k]; return [v, less(a, v, round)]; })]; })]) });
        }
        const missing = lacking.length ? { days_without_figures: lacking } : {}, lack = { days_without_figures: "region-days on this page with no figures on hand" };
        if (byDay) return done({ ...common(pages), columns: ["date", "region", ...FIGURES], rows: out, ...missing }, { ...SUMMARY_DEFS, ...lack, rows: "a row for each day, region and distance ahead, in that order" });
        const kinds = [["price", "$/MWh"], ["demand", "MW"]];
        return done({ ...common(pages), columns: ["half_hour_ending", ...kinds.flatMap(([k]) => [k, ...aheads.flatMap((h) => [`${k}_forecast_${h}h`, `${k}_difference_${h}h`])])], days: out, ...missing },
          { ...lack, days: "a day of half hours for each region on this page, by date then region", half_hours: "every half hour, a list each, in the order columns gives; null where there's no figure",
            columns: "what each value in a half hour's list is, in order", half_hour_ending: "when the half hour ends, NEM time",
            price: "the actual price: the average of the half hour's six 5-minute prices, $/MWh", demand: "the actual demand: the average of the half hour's six 5-minute figures, MW (AEMO's scheduled demand, which leaves out what rooftop solar and smaller generators supply)",
            ...Object.fromEntries(kinds.flatMap(([k, unit]) => aheads.flatMap((h) => [[`${k}_forecast_${h}h`, `AEMO's forecast of ${k} made ${h} hour${h > 1 ? "s" : ""} ahead, ${unit}`], [`${k}_difference_${h}h`, `how far the actual ${k} was from that forecast, ${unit} (${SIGN})`]]))) });
      }

      // By month, or by hour of the day: whole regions to a page, each with its whole period.
      if (held.length > FILES_PER_PAGE) throw new AskError(`Ask for at most ${FILES_PER_PAGE} months at a time with detail: ${detail}.`);
      const per = Math.max(1, Math.floor(FILES_PER_PAGE / held.length)), pages = Math.ceil(regs.length / per);
      checkPage(page, pages);
      const mine = regs.slice((page - 1) * per, page * per), byHour = detail === "by_hour", rows = [], whole = [], name = byHour ? "hour_ending" : "month";
      await load(mine.flatMap((r) => held.map((m) => `${r}/${m}`)));
      for (const r of mine) {
        const keys = byHour ? Array.from({ length: 24 }, (_, k) => ending(k, 60)) : held;
        const sums = keys.map(() => aheads.map(nothing));
        held.forEach((m, k) => {
          const f = docs[`${r}/${m}`];
          if (!f) return;
          const a = dates[0].slice(0, 7) === m ? (+dates[0].slice(8) - 1) * 48 : 0, b = last.slice(0, 7) === m ? +last.slice(8) * 48 : f.half_hours;
          aheads.forEach((h, j) => count(f, h, a, b, same, byHour ? (i) => sums[(i % 48) >> 1][j] : () => sums[k][j]));
        });
        keys.forEach((k, x) => aheads.forEach((h, j) => rows.push([REGIONS[r], k, ...figures(h, sums[x][j])])));
        aheads.forEach((h, j) => whole.push([REGIONS[r], ...figures(h, added(sums.map((x) => x[j])))]));
      }
      return done({ ...common(pages), whole_period_columns: ["region", ...FIGURES], whole_period: whole, columns: ["region", name, ...FIGURES], rows },
        { ...SUMMARY_DEFS, region: "the region", whole_period_columns: "what each value in a row of whole_period is, in order", month: "the month the row covers, or the part of it asked for",
          hour_ending: "the hour of the day the row covers, by when it ends (NEM time): 18:00 is the half hours ending 17:30 and 18:00 on every day of the period",
          rows: `a row for each region on this page, ${byHour ? "hour of the day" : "month"} and distance ahead, in that order` });
    });
}
