// Temperature beside demand, price and rooftop solar: one tool of the MCP server (see index.js). Temperatures are a weather
// model's estimate for each state's capital (weather/<region>/<year>.json, scripts/display/more/weather.py); the rest are the
// site's own day files and yearly summaries.
export const HOURLY_REGION_DAYS = 23;       // region-days of hourly rows a page holds (about 55 KB, a day file each)
export const DAILY_FILES = 40;              // files a page of daily rows reads: a day file each, for when demand peaked, and two yearly ones a region
export const BAND_REGION_YEARS = 20;        // region-years that days grouped by temperature read at most, two files each
const FIRST_DAY = "2009-07-01", FIRST_DAY_FILE = "2010-11-01";

const FROM = { final: "ERA5", early: "IFS (provisional)" };

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, PAGE_DEFS, regionList, checkPage, r1, r2, sum, addDays, daysBetween, dayOrMonth, ending, periodDays } = kit;
  const weatherKey = (r, y) => `weather/${r}/${y}.json`, summaryKey = (r, y) => `summary/${r}/${y}.json`;
  const mean = (a) => { const v = a.filter((x) => x != null); return v.length ? sum(v) / v.length : null; };
  const middle = (a) => { const v = a.filter((x) => x != null).sort((x, y) => x - y), n = v.length; return n ? (v[(n - 1) >> 1] + v[n >> 1]) / 2 : null; };
  const yearsOf = (dates) => [...new Set(dates.map((d) => d.slice(0, 4)))];

  // A year's files by region and year, and one day of the temperature file: its 24 values, highest, lowest and whether provisional.
  async function yearFiles(env, seen, regs, years, key) {
    const docs = {};
    await Promise.all(regs.flatMap((r) => years.map(async (y) => { docs[`${r}/${y}`] = await read(env, key(r, y), seen); })));
    return docs;
  }
  function weatherDay(docs, r, d) {
    const f = docs[`${r}/${d.slice(0, 4)}`], i = f ? daysBetween(f.first_day, d) : -1;
    if (!f || i < 0 || i >= f.days || f.highest[i] == null) return null;
    return { hourly: f.hourly.slice(i * 24, i * 24 + 24), highest: f.highest[i], lowest: f.lowest[i], early: f.provisional_days.includes(d) };
  }

  CHECK.temperature = (a) => {
    regionList(a.region);
    if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (a.step != null && (a.step < 1 || a.step > 20)) throw new AskError("step is 1 to 20 degrees.");
    if (a.step != null && a.detail !== "by_temperature") throw new AskError("step goes with detail: by_temperature.");
  };

  tool("temperature", "Temperature beside demand",
    "Temperature in each state's capital (Sydney, Brisbane, Adelaide, Hobart, Melbourne) beside the state's electricity demand, wholesale price and rooftop "
    + "solar, for any period since July 2009, one region, several or all five (the default). Hourly by default, paged. detail: daily gives a row a day "
    + "with the highest and lowest temperature, the peak demand and when it came, and the average price. detail: by_temperature shows how demand "
    + "differs between cool and hot days: days grouped by their highest temperature (5 degree steps, or your own), with the average peak demand and price of each "
    + "group. Temperatures are a weather model's estimate for the city, not a weather station's reading and not the Bureau of Meteorology's.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      detail: { type: "string", enum: ["hourly", "daily", "by_temperature"], description: "Optional: hourly (the default), daily for a row a day, or by_temperature for days grouped by their highest temperature (one region for the whole history, or up to 4 years of all five)." },
      step: { type: "integer", description: "Optional, with by_temperature: the width of each group in degrees Celsius, 1 to 20. Defaults to 5." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen) => {
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "hourly";
      const { from, to, newest, dates } = await periodDays(env, args, seen, FIRST_DAY);
      if (!dates.length) throw new AskError(`No figures from ${from} to ${to}: days run from 1 July 2009 to the newest complete day (${newest || "see whats_available"}).`);
      const last = dates[dates.length - 1], common = { regions: names, from: dates[0], to: last, detail };
      let answer, defs, mine = [], weather;

      if (detail === "by_temperature") {
        const step = args.step || 5, years = yearsOf(dates);
        if (years.length * regs.length > BAND_REGION_YEARS) throw new AskError(`That is ${regs.length} regions over ${years.length} years: ask for one region at a time, or at most ${Math.floor(BAND_REGION_YEARS / regs.length)} years.`);
        checkPage(page, 1);
        let summary;
        [weather, summary] = await Promise.all([weatherKey, summaryKey].map((key) => yearFiles(env, seen, regs, years, key)));
        mine = dates.flatMap((d) => regs.map((r) => [d, r]));
        const groups = [], left = [];
        for (const r of regs) {
          const by = new Map();
          let without = 0;
          for (const y of years) {
            const s = summary[`${r}/${y}`];
            const at = new Map(((s && s.dates) || []).map((d, i) => [d, i]));
            for (const d of dates.filter((x) => x.startsWith(y))) {
              const w = weatherDay(weather, r, d), i = at.get(d);
              if (!w || i === undefined) { without += 1; continue; }
              const low = Math.floor(w.highest / step) * step;
              if (!by.has(low)) by.set(low, []);
              by.get(low).push({ date: d, top: w.highest, peak: s.demand_max[i], avg: s.demand_avg[i], price: s.price_avg[i] });
            }
          }
          [...by.keys()].sort((a, b) => a - b).forEach((low) => {
            const list = by.get(low), peaks = list.filter((x) => x.peak != null), most = peaks.reduce((a, x) => (a && a.peak >= x.peak ? a : x), null);
            groups.push({ region: REGIONS[r], highest_temperature: `${low} to under ${low + step}`, days: list.length, average_highest_temperature: r1(mean(list.map((x) => x.top))),
              average_peak_demand: r1(mean(list.map((x) => x.peak))), average_demand: r1(mean(list.map((x) => x.avg))),
              largest_peak_demand: most ? { value: most.peak, date: most.date } : null,
              average_price: r2(mean(list.map((x) => x.price))), middle_price: r2(middle(list.map((x) => x.price))),
              ...(peaks.length < list.length ? { days_with_demand: peaks.length } : {}) });
          });
          if (without) left.push({ region: REGIONS[r], days: without });
        }
        if (!groups.length) throw new AskError(`No temperatures on hand for ${names.join(", ")} from ${dates[0]} to ${last}.`);
        answer = { ...common, step_degrees: step, groups, ...(left.length ? { days_left_out: left } : {}) };
        defs = { groups: "each region's days grouped by the day's highest temperature, coolest first", step_degrees: "the width of each group, degrees Celsius",
          highest_temperature: "the group: days whose highest hourly temperature was in this range, degrees Celsius", days: "days in the group (in days_left_out, days left out)",
          average_highest_temperature: "the average of the group's daily highest temperatures, degrees Celsius",
          average_peak_demand: "the average of the days' peak demands, MW: each day's highest 5-minute scheduled demand", average_demand: "the average demand over the group's days, MW",
          largest_peak_demand: "the highest peak demand of any day in the group, MW, and its date",
          average_price: "the average of the days' average prices, $/MWh; a few days of very high prices can lift it a long way", middle_price: "the middle one of the days' average prices (the median), $/MWh",
          days_with_demand: "days in the group with demand figures, where fewer than its days (they start in November 2010)",
          days_left_out: "days in the period with no temperature on hand, or no demand and price" };
      } else {
        // Pages hold whole days for every region asked, fixed before any figures are read.
        const per = Math.max(1, detail === "daily" ? Math.floor(DAILY_FILES / regs.length) - 2 : Math.floor(HOURLY_REGION_DAYS / regs.length));
        const pages = Math.ceil(dates.length / per);
        checkPage(page, pages);
        const days = dates.slice((page - 1) * per, page * per), years = yearsOf(days), dayFiles = {};
        mine = days.flatMap((d) => regs.map((r) => [d, r]));
        const [w, summary] = await Promise.all([yearFiles(env, seen, regs, years, weatherKey), detail === "daily" ? yearFiles(env, seen, regs, years, summaryKey) : null,
          ...mine.filter(([d]) => d >= FIRST_DAY_FILE).map(async ([d, r]) => { dayFiles[`${r}/${d}`] = await read(env, `day/${r}/${d}.json`, seen); })]);
        weather = w;
        const paged = { ...common, page, pages, next_page: page < pages ? page + 1 : null };
        const pagedDefs = { ...PAGE_DEFS, days: "a day for each region on this page, by date then region" };
        if (detail === "daily") {
          answer = { ...paged, days: mine.map(([d, r]) => {
            const t = weatherDay(weather, r, d), s = summary[`${r}/${d.slice(0, 4)}`], i = s ? s.dates.indexOf(d) : -1, f = dayFiles[`${r}/${d}`];
            const v = (a) => (i >= 0 && a[i] != null ? a[i] : null);
            let at = -1;
            if (f && f.demand) f.demand.forEach((x, k) => { if (x != null && (at < 0 || x > f.demand[at])) at = k; });
            return { date: d, region: REGIONS[r], highest_temperature: t ? t.highest : null, lowest_temperature: t ? t.lowest : null, temperatures_from: t ? FROM[t.early ? "early" : "final"] : null,
              peak_demand: at >= 0 ? { value: f.demand[at], interval_ending: ending(at) } : i >= 0 && s.demand_max[i] != null ? { value: s.demand_max[i], interval_ending: null } : null,
              average_price: v(i >= 0 ? s.price_avg : []) };
          }) };
          defs = { ...pagedDefs, highest_temperature: "the highest of the day's 24 hourly temperatures, degrees Celsius", lowest_temperature: "the lowest of them, degrees Celsius",
            peak_demand: "the day's highest 5-minute scheduled demand (which leaves out what rooftop solar supplies), MW, and when; null before November 2010",
            interval_ending: "the end of the 5-minute interval with the peak, NEM time", average_price: "the plain average of the day's 5-minute prices, $/MWh" };
        } else {
          // Days with no day file (before November 2010, and AEMO's gaps) still have their prices, from the month's price file.
          const lacking = mine.filter(([d, r]) => !dayFiles[`${r}/${d}`]), months = {};
          await Promise.all([...new Set(lacking.map(([d, r]) => `${r}/${d.slice(0, 7)}`))].map(async (k) => { months[k] = await read(env, `bids/price/${k}.json`, seen); }));
          answer = { ...paged, days: mine.map(([d, r]) => {
            const t = weatherDay(weather, r, d), f = dayFiles[`${r}/${d}`], m = months[`${r}/${d.slice(0, 7)}`], from5 = (+d.slice(8) - 1) * 288;
            const price = f ? f.price : m && m.price ? m.price.slice(from5, from5 + 288) : [], demand = (f && f.demand) || [], roof = (f && f.rooftop_solar && f.rooftop_solar.mw) || [];
            return { date: d, region: REGIONS[r], temperatures_from: t ? FROM[t.early ? "early" : "final"] : null, hours: Array.from({ length: 24 }, (_, h) => ({ hour_ending: ending(h, 60), temperature: t ? t.hourly[h] : null,
              demand: r1(mean(demand.slice(h * 12, h * 12 + 12))), price: r2(mean(price.slice(h * 12, h * 12 + 12))), rooftop_solar: r1(mean(roof.slice(h * 2, h * 2 + 2))) })) };
          }) };
          defs = { ...pagedDefs, hours: "the day's 24 hours, a row each", hour_ending: "the end of the hour, NEM time",
            temperature: "the temperature 2 m above the ground at the end of the hour, degrees Celsius",
            demand: "the average scheduled demand over the hour (which leaves out what rooftop solar supplies), MW; null before November 2010",
            price: "the average 5-minute price over the hour, $/MWh", rooftop_solar: "the average of AEMO's rooftop solar estimate over the hour, MW; null where AEMO has none" };
        }
      }

      // Each region's newest day with temperatures, of the years read here; the answer names the earliest of them.
      const newestOf = regs.map((r) => Object.entries(weather).filter(([k, f]) => f && k.startsWith(`${r}/`)).map(([, f]) => f).sort((a, b) => a.year - b.year).pop());
      const files = newestOf.filter(Boolean), one = files[0], late = files.map((f) => f.last_day).sort()[0];
      const early = [...new Set(mine.filter(([d, r]) => (weatherDay(weather, r, d) || {}).early).map(([d]) => d))];
      return {
        answer: { cities: Object.fromEntries(regs.flatMap((r, k) => (newestOf[k] ? [[REGIONS[r], newestOf[k].city]] : []))), ...answer,
          ...(late && late < mine[mine.length - 1][0] ? { temperatures_run_to: late } : {}), ...(early.length ? { provisional_temperature_days: early } : {}),
          ...(one ? { weather_source: one.source, weather_credit: one.credit } : { temperatures: "none on hand for this period" }) },
        definitions: { ...defs, regions: PAGE_DEFS.regions, from: PAGE_DEFS.from, to: PAGE_DEFS.to, cities: "the city each region's temperatures are for",
          temperatures_run_to: "the newest day with temperatures, which come in about two days behind",
          temperatures_from: "which weather model all of the day's temperatures come from: ERA5 (the reanalyses ERA5-Land and ERA5), or IFS (provisional), the forecasting model used for the newest days; null where there are none yet",
          provisional_temperature_days: "days whose temperatures come from the forecasting model IFS until the reanalysis has them, about a week later; the two can differ by about 3 degrees on the same day",
          temperatures: "whether temperatures are on hand", weather_source: "the weather model the temperatures come from", weather_credit: "the credit to give with the temperatures" },
        note: "Temperature and the grid's figures are side by side: that doesn't show what moved demand or price. Temperatures are a weather model's estimate for the "
          + "area around the city's centre, not a weather station's reading. The model runs cool by day: in 2019 its daily highs averaged about 1 to 2 degrees below the "
          + "Bureau of Meteorology's city stations in Sydney, Brisbane, Adelaide and Melbourne, and single hot days can be further below (Sydney on 23 January 2020: 34.0 against 41.2).",
        page: `${SITE_URL}/#${regs[0]}/${last}`,
      };
    });
}
