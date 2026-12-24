// What units earned from the frequency services: one tool of the MCP server (see index.js), and the batteries tool's
// frequency_income.
//
// Read from services/ (scripts/display/more/services.py): the MW each unit was enabled for in each service, every 5
// minutes, times the region's price for it. By service and month in services/<year>.json; by day, all services
// together, in services/days/<region>/<year>.json.

const FIRST = "2009-07";
const ORDER = ["raise_1_second", "raise_6_second", "raise_60_second", "raise_5_minute", "raise_regulation", "lower_1_second", "lower_6_second", "lower_60_second", "lower_5_minute", "lower_regulation"];
const GROUPS = { raise: (s) => s.startsWith("raise"), lower: (s) => s.startsWith("lower"), regulation: (s) => s.endsWith("regulation"), contingency: (s) => !s.endsWith("regulation") };
const FUELS = ["battery", "coal", "gas", "hydro", "wind", "solar", "demand", "other"];
const PER_PAGE = 100;                    // units, stations or companies a page of the ranking holds
const ROWS_ONE = 24, ROWS_MANY = 260;    // rows a page holds (one unit or station), and an answer (several)
const DAYS_ONE = 366, DAYS_MANY = 62;
const NO_PRICES = ["2023-10", "2024-07"];   // the 1 second services ran, and AEMO's monthly records don't have their prices
const ESTIMATE = "These are estimates: the MW each unit was enabled for in each service, every 5 minutes, times the region's price for that service. It is the payment for standing ready, before the unit's own share of what the services "
  + "cost, penalties, fees and contracts, so it isn't a company's income.";
const NOTE = "These are estimates worked out from AEMO's records. They say nothing about why.";
export const INCOME_TO_KNOW = "the 1 second services' payments aren't in it from 9 October 2023 to 31 July 2024, when AEMO's monthly records don't have their prices";

const yearsOf = (a, b) => Array.from({ length: Number(b.slice(0, 4)) - Number(a.slice(0, 4)) + 1 }, (_, i) => String(Number(a.slice(0, 4)) + i));
export const yearFile = (y) => `services/${y}.json`;
export const dayFile = (r, y) => `services/days/${r}/${y}.json`;

// The estimated $ a set of units earned in a month, all services together; null where the file has no such month.
export function monthIncome(file, duids, month) {
  const i = file ? file.months.indexOf(month) : -1;
  if (i < 0) return null;
  let t = 0;
  for (const d of duids) { const u = file.units[d]; if (u) for (const list of Object.values(u.paid)) t += list[i] || 0; }
  return t;
}
// The same for a day.
export function dayIncome(file, duids, day) {
  const i = file ? file.dates.indexOf(day) : -1;
  if (i < 0) return null;
  let t = 0;
  for (const d of duids) if (file.units[d]) t += file.units[d][i] || 0;
  return t;
}

// The kind of unit each is counted as: a battery's old charging unit with the battery, and demand response, virtual power
// plants and other loads apart from generators.
export function kinds(units) {
  const at = new Set(units.filter((u) => u.fuel === "battery").map((u) => `${u.region}/${u.station}`));
  return (u) => (u.fuel === "battery" || (u.type === "LOAD" && at.has(`${u.region}/${u.station}`)) ? "battery" : u.fuel === "other" && u.type === "LOAD" ? "demand" : u.fuel);
}

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, SITE_URL, PAGE_DEFS, regionList, checkPage, r2, sum, nemToday, isDay, isMonth, lastOfMonth, monthsFrom, dayList, dayOrMonth } = kit;

  CHECK.frequency_earnings = (a) => {
    regionList(a.region);
    if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (a.unit && a.station) throw new AskError("Give a unit code (unit) or a station's name (station), not both.");
    if (a.service && !ORDER.includes(a.service) && !GROUPS[a.service]) throw new AskError(`service is one of ${[...ORDER, ...Object.keys(GROUPS)].join(", ")}.`);
    if (a.service && a.detail === "daily") throw new AskError("Daily figures are for all the services together: ask for months (detail: monthly) to have one service.");
  };

  const DEFS = {
    average_mw_enabled: "average MW enabled (held ready) for the service over every 5 minutes of the row, zero where it wasn't; several units are added up",
    estimated_earnings: "estimated payments, $: MW enabled times the region's price for the service, over every 5 minutes", total: "all the services asked, $; null where AEMO's records have no prices for them",
    by_service: "each service's part of the total, $; a service with nothing is left out", by_fuel: "each kind of unit's part of the total, $: battery, coal, gas, hydro (with pumps), wind, solar, demand (demand response, virtual power plants and other loads) and other",
    services: "the services counted: raise services put power in when the grid's frequency falls, lower services take it out when it rises; 1 second, 6 second, 60 second and 5 minute (contingency) are for sudden events, regulation for the small changes all the time",
    whole_period: "the whole period asked", rows: "a row for each month, year or day (and each region, when several units are asked)", region: "the region, or the NEM: all five added up",
    days_counted: "days with figures", so_far: "the last day with figures", estimate: "what kind of figures these are", notes: "anything about the period to know",
  };

  tool("frequency_earnings", "What the frequency services paid",
    "What batteries, power stations and demand response earned from the ten frequency services (FCAS): the payments for standing ready to keep the grid's frequency steady, "
    + "estimated from the MW each unit was enabled for and the price, every 5 minutes. One unit or station: average MW enabled and earnings by service, by month (the default), year or day. "
    + "Several (a region, a kind of unit, or the whole NEM, the default): totals by region, service and kind of unit, and a ranking of units, stations or companies. From July 2009 to about two "
    + "days ago. Before each unit's share of what the services cost. For the services' prices, use frequency_prices; for energy market earnings, batteries, unit_history or rank_units.",
    { unit: { type: "string", description: "Optional: one unit by AEMO's code, for example HPR1." },
      station: { type: "string", description: "Optional instead of unit: one station by part of its name, for example Hornsdale (every unit there added up)." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      fuel: { type: "string", enum: FUELS, description: "Optional: one kind of unit; demand is demand response, virtual power plants and other loads." },
      service: { type: "string", enum: [...ORDER, ...Object.keys(GROUPS)], description: "Optional: one service, or raise, lower, regulation or contingency. Defaults to all ten." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      detail: { type: "string", enum: ["monthly", "yearly", "daily"], description: "Optional: monthly (the default), yearly or daily. Daily figures are totals of all the services." },
      rank_by: { type: "string", enum: ["unit", "station", "company"], description: "Optional: what the ranking lists. Defaults to unit." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen, now) => {
      let from = isMonth(args.from) ? `${args.from}-01` : args.from, to = args.to || args.from;
      if (isMonth(to)) to = lastOfMonth(to);
      if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
      const today = nemToday(now), page = args.page || 1, notes = [], single = Boolean(args.unit || args.station);
      if (from > today) throw new AskError(`${from} hasn't happened yet: today is ${today}, NEM time.`);
      if (to < `${FIRST}-01`) throw new AskError("Earnings from the frequency services are on hand from July 2009.");
      if (from < `${FIRST}-01`) { from = `${FIRST}-01`; notes.push("The figures start in July 2009."); }
      if (to > today) to = today;
      const whole = from.endsWith("-01") && (to === today || to === lastOfMonth(to.slice(0, 7)));
      const detail = args.detail || (whole ? "monthly" : "daily");
      if (args.service && detail === "daily") throw new AskError("Days have the total of all the services only: give whole months (YYYY-MM) to have one service.");
      const years = yearsOf(from, to), docs = await Promise.all(years.map((y) => read(env, yearFile(y), seen)));
      if (docs.every((d) => !d)) throw new AskError("Those months' figures aren't on hand right now.");

      // Every unit in the period, as its newest year has it.
      const known = new Map();
      for (const d of docs) if (d) for (const [duid, u] of Object.entries(d.units)) known.set(duid, { duid, region: u.region, station: u.station, company: u.company, fuel: u.fuel, type: u.type });
      const kindOf = kinds([...known.values()]), regs = regionList(args.region), all = [...known.values()].map((u) => ({ ...u, kind: kindOf(u) }));
      const inRegion = all.filter((u) => regs.includes(RID[u.region]));
      let mine = inRegion;
      if (args.unit) {
        const code = String(args.unit).trim().toUpperCase();
        mine = all.filter((u) => u.duid === code);
        if (!mine.length) throw new AskError(`${code} wasn't enabled for any frequency service in this period, or isn't a unit's code (search finds codes).`);
      } else if (args.station) {
        const q = String(args.station).trim().toLowerCase();
        if (q.length < 3) throw new AskError("Give at least three letters of a station's name (station), or a unit's code (unit).");
        const hits = inRegion.filter((u) => String(u.station).toLowerCase().includes(q)), places = [...new Set(hits.map((u) => `${u.region}/${u.station}`))], exact = places.filter((p) => p.toLowerCase().split("/").slice(1).join("/") === q);
        if (!hits.length) throw new AskError(`No station with "${args.station}" in its name was enabled for a frequency service in this period. search lists stations.`);
        if (places.length > 1 && exact.length !== 1) throw new AskError(`"${args.station}" matches ${places.length} stations: ${places.slice(0, 12).map((p) => p.split("/").slice(1).join("/")).join("; ")}${places.length > 12 ? "; ..." : ""}. Give more of the name, or a unit's code.`);
        mine = hits.filter((u) => `${u.region}/${u.station}` === (exact[0] || places[0]));
      }
      if (args.fuel) mine = mine.filter((u) => u.kind === args.fuel);
      const names = regs.map((r) => REGIONS[r]), services = ORDER.filter((s) => !args.service || s === args.service || (GROUPS[args.service] && GROUPS[args.service](s)));
      if (!mine.length) throw new AskError(`No unit${args.fuel ? " of that kind" : ""} was enabled for a frequency service in ${names.length === 5 ? "the NEM" : names.join(", ")} in this period.`);
      const places = [...names, ...(names.length === 5 ? ["the NEM"] : [])], inPlace = (u, p) => p === "the NEM" || REGIONS[RID[u.region]] === p;
      const head = { estimate: ESTIMATE, ...(single ? { units: mine.map((u) => u.duid), station: mine[0].station, company: mine[0].company, region: REGIONS[RID[mine[0].region]], kind: mine[0].kind } : { regions: names, ...(args.fuel ? { kind: args.fuel } : {}) }) };
      const defs = { ...PAGE_DEFS, ...DEFS, units: single ? "AEMO's codes for the units added up" : "how many units are added up", kind: "the kind of unit (by_fuel lists them)", station: "the station's name, as AEMO registers it",
        company: "the participant AEMO lists for the unit, which may trade it for its owners", regions: "the regions asked, in the usual order", rank: "the place, from 1", ranking: "the units, stations or companies that earned most over the whole period, 100 a page",
        ranked: "how many are ranked", ranked_by: "what the ranking lists" };
      const finish = (answer) => ({ answer: { ...head, ...answer, ...(notes.length ? { notes } : {}) }, definitions: defs, note: NOTE, page: `${SITE_URL}/developers` });
      const ranked = (paid) => {
        const by = args.rank_by || "unit", rows = new Map();
        for (const u of mine) {
          const v = paid(u);
          if (!v.total) continue;
          const key = by === "unit" ? u.duid : by === "station" ? `${u.region}/${u.station}` : String(u.company);
          const row = rows.get(key) || { ...(by === "unit" ? { unit: u.duid } : {}), ...(by === "company" ? { company: u.company, regions: new Set(), units: 0 } : { station: u.station, ...(by === "unit" ? { company: u.company } : { units: 0 }), region: REGIONS[RID[u.region]], kind: u.kind }), total: 0, by_service: {} };
          row.total += v.total;
          if (by !== "unit") row.units += 1;
          if (by === "company") row.regions.add(REGIONS[RID[u.region]]);
          for (const [s, x] of Object.entries(v.by_service || {})) row.by_service[s] = (row.by_service[s] || 0) + x;
          rows.set(key, row);
        }
        const list = [...rows.values()].sort((a, b) => b.total - a.total), pages = Math.max(1, Math.ceil(list.length / PER_PAGE));
        checkPage(page, pages);
        return { page, pages, next_page: page < pages ? page + 1 : null, ranked_by: by, ranked: list.length,
          ranking: list.slice((page - 1) * PER_PAGE, page * PER_PAGE).map((r, i) => ({ rank: (page - 1) * PER_PAGE + i + 1, ...r, ...(r.regions ? { regions: names.filter((n) => r.regions.has(n)) } : {}), total: Math.round(r.total), ...(Object.keys(r.by_service).length ? { by_service: tidy(r.by_service) } : { by_service: undefined }) })) };
      };
      const tidy = (o) => Object.fromEntries([...ORDER, ...FUELS].filter((k) => Math.round(o[k] || 0) !== 0).map((k) => [k, Math.round(o[k])]));

      if (detail === "daily") {
        const wanted = [...new Set(mine.map((u) => RID[u.region]))], files = {};
        await Promise.all(wanted.flatMap((r) => years.map(async (y) => { files[`${r}/${y}`] = await read(env, dayFile(r, y), seen); })));
        const days = dayList(from, to).filter((d) => wanted.some((r) => { const f = files[`${r}/${d.slice(0, 4)}`]; return f && f.dates.includes(d); }));
        if (!days.length) throw new AskError("Those days aren't in yet: AEMO's full records come about two days later.");
        const most = single ? DAYS_ONE : DAYS_MANY;
        if (days.length > most) throw new AskError(`Days are given for up to ${most} at a time${single ? "" : " when several units are asked"}: ask for a shorter period, or detail: monthly.`);
        if (to > days[days.length - 1]) notes.push(`So far to ${days[days.length - 1]}: AEMO's full records are about two days behind.`);
        const paid = (us, d) => { let t = 0; for (const u of us) t += dayIncome(files[`${RID[u.region]}/${d.slice(0, 4)}`], [u.duid], d) || 0; return t; };
        const common = { from: days[0], to: days[days.length - 1], detail };
        if (days[0].slice(0, 7) <= NO_PRICES[1] && days[days.length - 1].slice(0, 7) >= NO_PRICES[0]) notes.push("Totals leave out the 1 second services from 9 October 2023 to 31 July 2024, when AEMO's monthly records don't have their prices.");
        if (single) { const rows = days.map((d) => ({ date: d, total: Math.round(paid(mine, d)) })); return finish({ ...common, whole_period: { total: sum(rows.map((r) => r.total)), days_counted: rows.length }, rows }); }
        const per = new Map(mine.map((u) => [u.duid, days.reduce((a, d) => a + paid([u], d), 0)]));
        const rank = ranked((u) => ({ total: per.get(u.duid) }));
        return finish({ ...common, whole_period: places.map((p) => ({ region: p, total: Math.round(sum(mine.filter((u) => inPlace(u, p)).map((u) => per.get(u.duid)))) })),
          ...(page === 1 ? { rows: days.flatMap((d) => places.map((p) => ({ date: d, region: p, total: Math.round(paid(mine.filter((u) => inPlace(u, p)), d)) }))) } : {}), ...rank });
      }

      // Months, or years made of them: every part of the period, with the months' places in their year's file.
      const doc = Object.fromEntries(docs.filter(Boolean).map((d) => [d.year, d])), have = monthsFrom(from.slice(0, 7), to.slice(0, 7)).filter((m) => doc[m.slice(0, 4)] && doc[m.slice(0, 4)].months.includes(m));
      if (!have.length) throw new AskError("Those months aren't in yet: AEMO's full records come about two days after each day.");
      if (!whole) notes.push(`${detail === "yearly" ? "Yearly" : "Monthly"} figures are for whole months, so the period is every month the days asked fall in.`);
      if (have[0] <= NO_PRICES[1] && have[have.length - 1] >= NO_PRICES[0] && services.some((s) => s.endsWith("_1_second")))
        notes.push("The 1 second services began on 9 October 2023, but AEMO's monthly records have their prices only from August 2024: until then their MW are here without earnings, and totals leave them out.");
      const last = doc[have[have.length - 1].slice(0, 4)], end = last.months[last.months.length - 1] === have[have.length - 1] ? last.to : lastOfMonth(have[have.length - 1]);
      if (end < lastOfMonth(have[have.length - 1])) notes.push(`${have[have.length - 1]} so far: to ${end}.`);
      const daysIn = (m) => { const d = doc[m.slice(0, 4)]; return d.days[d.months.indexOf(m)]; };
      const parts = detail === "yearly" ? [...new Set(have.map((m) => m.slice(0, 4)))].map((y) => ({ key: { year: Number(y) }, months: have.filter((m) => m.startsWith(y)) })) : have.map((m) => ({ key: { month: m }, months: [m] }));
      // $ by service and MW by service (times days) of some units over some months.
      const over = (us, ms) => {
        const paid = {}, mw = {};
        for (const m of ms) {
          const d = doc[m.slice(0, 4)], i = d.months.indexOf(m);
          for (const { duid } of us) {
            const u = d.units[duid];
            if (u) for (const s of services) {
              if (u.paid[s] && u.paid[s][i] != null) paid[s] = (paid[s] || 0) + u.paid[s][i];
              if (u.mw[s] && u.mw[s][i] != null) mw[s] = (mw[s] || 0) + u.mw[s][i] * d.days[i];
            }
          }
        }
        const priced = !services.every((s) => s.endsWith("_1_second")) || ms.some((m) => m < NO_PRICES[0] || m > NO_PRICES[1]);
        return { paid, mw, total: sum(Object.values(paid)), shown: priced ? Math.round(sum(Object.values(paid))) : null };
      };
      const common = { from: `${have[0]}-01`, to: end, detail, services: services.length === ORDER.length ? "all ten" : services };
      if (single) {
        const row = (ms) => { const x = over(mine, ms), n = sum(ms.map(daysIn)); return { total: x.shown, estimated_earnings: tidy(x.paid), average_mw_enabled: Object.fromEntries(services.filter((s) => x.mw[s] > 0).map((s) => [s, r2(x.mw[s] / n)])) }; };
        const pages = Math.max(1, Math.ceil(parts.length / ROWS_ONE));
        checkPage(page, pages);
        return finish({ ...common, page, pages, next_page: page < pages ? page + 1 : null, whole_period: { ...row(have), days_counted: sum(have.map(daysIn)) }, rows: parts.slice((page - 1) * ROWS_ONE, page * ROWS_ONE).map((p) => ({ ...p.key, ...row(p.months) })) });
      }
      if (parts.length * places.length > ROWS_MANY) throw new AskError(`That is ${parts.length} ${detail === "yearly" ? "years" : "months"} of ${places.length} rows each, more than one answer holds: ask for detail: yearly, a shorter period, or one region.`);
      const here = Object.fromEntries(places.map((p) => [p, mine.filter((u) => inPlace(u, p))])), fuels = FUELS.filter((f) => mine.some((u) => u.kind === f));
      const block = (p, ms) => { const x = over(here[p], ms); return { region: p, total: x.shown, by_service: tidy(x.paid), ...(args.fuel ? {} : { by_fuel: tidy(Object.fromEntries(fuels.map((f) => [f, over(here[p].filter((u) => u.kind === f), ms).total]))) }) }; };
      const rank = ranked((u) => { const x = over([u], have); return { total: x.total, by_service: x.paid }; });
      return finish({ ...common, whole_period: places.map((p) => ({ ...block(p, have), units: here[p].filter((u) => over([u], have).total).length })),
        ...(page === 1 ? { rows: parts.flatMap((q) => places.map((p) => ({ ...q.key, ...block(p, q.months) }))) } : {}), ...rank });
    });
}
