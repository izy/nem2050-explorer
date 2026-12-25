// What grid batteries did: one tool of the MCP server (see index.js). When each charged and sold, at what prices, and an
// estimate of what it made in the energy market.
//
// The method and the files are unit_history's, so the two tools give the same dollars for the same battery and days: average
// output over each 5 minutes (the dispatch targets at its start and end) times the price it settled at. Months of many
// batteries come from the monthly statistics (bids/stats/). A day AEMO's dispatch targets aren't in for yet (today) comes from its
// readings of each unit's output (live/units/). Until 2024 AEMO registered most batteries as two units, one selling and one
// charging: they are put together here by station.

import { INCOME_TO_KNOW, dayFile, dayIncome, monthIncome, yearFile } from "./frequency_earnings.js";

const FILES = 40;            // unit and price files one answer reads at most
const DAYS_5MIN = 7;         // days a page of 5-minute rows holds (about 50 KB)
const DAYS_DAILY = 186;      // daily rows a page holds
const MONTHS_ONE = 24, MONTHS_MANY = 12;   // months a page (one battery), and an answer (several), reads
const READINGS_FROM = "2026-12-23", READINGS_DAYS = 31;   // whole days of AEMO's readings of each unit: from, and how far back
const PER_DAY = 288;
const SORT = { net_revenue: "net_revenue", sold: "sold_mwh", bought: "bought_mwh", price_received: "average_price_received", price_paid: "average_price_paid",
  registered_mw: "registered_mw", full_power_hours: "full_power_hours_a_day", round_trip: "round_trip_pct", frequency_income: "frequency_income" };
const ESTIMATE = "These are estimates. net_revenue is for the energy market only; frequency_income, where given, is what the battery was paid for standing ready in the frequency services. Contracts, fees, losses and a battery's own share of what those services cost aren't in either. "
  + "They follow AEMO's dispatch targets, as unit_history does: what AEMO's dispatch asked each battery to sell and to draw, not what was measured, which can differ a good deal. unit_output has what was measured.";
const FROM_READINGS = ESTIMATE.replace(/They follow.*$/, "They follow AEMO's readings of each battery's output, as its dispatch targets aren't used for these days.");
const NOTE = "These are estimates worked out from AEMO's records. They say nothing about why.";

// Every battery: the battery units at a station, with the old charging unit AEMO lists under no fuel at three of them.
export function batteryList(units) {
  const all = Object.entries(units).map(([slug, x]) => ({ slug, ...x })), at = new Map(), key = (x) => `${x.region}/${x.station}`;
  for (const x of all) if (x.fuel === "battery") { if (!at.has(key(x))) at.set(key(x), []); at.get(key(x)).push(x); }
  for (const x of all) if (x.fuel !== "battery" && x.type === "LOAD" && at.has(key(x))) at.get(key(x)).push(x);
  return [...at.values()].map((list) => ({ station: list[0].station, region: list[0].region, units: list.sort((a, b) => (a.duid < b.duid ? -1 : 1)) }));
}

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, SITE_URL, PAGE_DEFS, UNIT_REVENUE, regionList, checkPage, r1, r2, sum, nemToday, addDays, daysBetween, isDay, isMonth, lastOfMonth,
    monthsFrom, dayList, dayOrMonth, ending, settledPrices } = kit;

  // ---- sums ----
  const blank = () => ({ sold: 0, bought: 0, soldAcross: 0, boughtAcross: 0, earned: 0, paid: 0, net: 0, mwDays: 0, days: 0 });
  // freq, the frequency services' payments, is null where none of the rows added up has a figure, and undefined where they weren't looked up.
  const addTo = (a, b) => { for (const k of Object.keys(a)) if (k !== "freq") a[k] += b[k]; if (b.freq !== undefined) a.freq = b.freq == null ? a.freq ?? null : (a.freq || 0) + b.freq; return a; };
  // A row's figures. whole: the period is long enough for a round trip to mean something.
  const figures = (t, mw, whole = true) => ({ sold_mwh: r1(t.sold), average_price_received: t.soldAcross > 0 ? r2(t.earned / t.soldAcross) : null,
    bought_mwh: r1(t.bought), average_price_paid: t.boughtAcross > 0 ? r2(t.paid / t.boughtAcross) : null, net_revenue: Math.round(t.net), ...(t.freq === undefined ? {} : { frequency_income: t.freq == null ? null : Math.round(t.freq) }),
    ...(whole ? { round_trip_pct: t.bought > 0 ? r1((100 * t.sold) / t.bought) : null } : {}),
    ...(mw === undefined ? {} : { registered_mw: mw }), full_power_hours_a_day: t.mwDays > 0 ? r2(t.sold / t.mwDays) : null });
  // Registered MW of a battery's units: the two-way units, or in older months the selling unit.
  const capacity = (rows) => { const two = rows.filter((x) => x.type === "BIDIRECTIONAL"), of = (two.length ? two : rows.filter((x) => x.type !== "LOAD")).filter((x) => x.capacity_mw != null); return of.length ? r1(sum(of.map((x) => x.capacity_mw))) : null; };

  // One battery's day from its units' MW at the end of each 5 minutes (below zero: charging) and the MW before the first.
  function dayFigures(list, price, mw) {
    if (!price) return null;
    const sell = new Array(PER_DAY).fill(null), buy = new Array(PER_DAY).fill(null), t = blank();
    for (const { mw: v, before: b0 } of list) {
      for (let i = 0; i < PER_DAY; i += 1) {
        const now = v[i], p = price[i];
        if (now == null) continue;
        const before = (i ? v[i - 1] : b0) ?? now;
        const up = (Math.max(before, 0) + Math.max(now, 0)) / 2, down = (Math.max(-before, 0) + Math.max(-now, 0)) / 2;
        t.sold += Math.max(now, 0) / 12; t.bought += Math.max(-now, 0) / 12;
        if (p != null) { t.soldAcross += up / 12; t.boughtAcross += down / 12; t.earned += (up * p) / 12; t.paid += (down * p) / 12; t.net += ((up - down) * p) / 12; }
        sell[i] = (sell[i] || 0) + Math.max(now, 0); buy[i] = (buy[i] || 0) + Math.max(-now, 0);
      }
    }
    const n = sell.filter((x) => x != null).length;
    if (!n) return null;
    t.days = n / PER_DAY; t.mwDays = mw ? mw * t.days : 0;
    return { sell, buy, price, t };
  }

  // Every battery's figures for some days: by day, then battery (null where AEMO's records have none).
  async function dailyFigures(env, seen, list, days, mws, fromReadings, today) {
    const unitFiles = {}, prices = {}, out = new Map(), regs = [...new Set(list.map((b) => RID[b.region]))];
    const targets = days.filter((d) => !fromReadings(d)), readings = days.filter(fromReadings);
    const wanted = filesFor(list, targets);
    await Promise.all([...wanted.units.map(async (k) => { unitFiles[k] = await read(env, `bids/unit/${k}.json`, seen); }),
      ...wanted.prices.map(async (k) => { prices[k] = await read(env, `bids/price/${k}.json`, seen); }),
      ...readings.flatMap((d) => regs.flatMap((r) => [read(env, `live/units/${r}/${d}.json`, seen).then((f) => { unitFiles[`${r}/${d}`] = f; }),
        read(env, `${d === today ? "live/" : ""}day/${r}/${d}.json`, seen).then((f) => { prices[`${r}/${d}`] = f; })]))]);
    for (const d of days) {
      const m = d.slice(0, 7), settled = {};
      for (const r of regs) {
        const f = prices[`${r}/${fromReadings(d) ? d : m}`];
        if (!f || !f.price) { settled[r] = null; continue; }
        if (fromReadings(d)) { settled[r] = f.price; continue; }
        const i0 = daysBetween(f.first_day, d) * PER_DAY;
        settled[r] = f.trading_price ? Array.from({ length: PER_DAY }, (_, i) => f.trading_price[Math.floor((i0 + i) / 6)] ?? null) : settledPrices(f.price.slice(i0, i0 + PER_DAY), d);
      }
      out.set(d, list.map((b, k) => {
        const r = RID[b.region], mine = [];
        for (const u of b.units) {
          if (fromReadings(d)) {
            // A reading is at the start of its 5 minutes, so the next one is the output at the end.
            const v = unitFiles[`${r}/${d}`] && unitFiles[`${r}/${d}`].units[u.duid], sign = u.type === "LOAD" ? -1 : 1;
            if (v) mine.push({ mw: v.map((x, i) => (v[i + 1] == null ? (i === PER_DAY - 1 && x != null ? sign * x : null) : sign * v[i + 1])), before: v[0] == null ? null : sign * v[0] });
          } else {
            const f = unitFiles[`${u.slug}/${m}`];
            if (!f) continue;
            const i0 = daysBetween(f.first_day, d) * PER_DAY;
            mine.push({ mw: f.target.slice(i0, i0 + PER_DAY), before: i0 ? f.target[i0 - 1] : null });
          }
        }
        return dayFigures(mine, settled[r], mws[k]);
      }));
    }
    return out;
  }
  const heldIn = (u, m) => u.first <= m && u.last >= m && !(u.missing || []).includes(m);
  function filesFor(list, days) {
    const months = [...new Set(days.map((d) => d.slice(0, 7)))];
    return { units: months.flatMap((m) => list.flatMap((b) => b.units.filter((u) => heldIn(u, m)).map((u) => `${u.slug}/${m}`))),
      prices: months.flatMap((m) => [...new Set(list.map((b) => RID[b.region]))].map((r) => `${r}/${m}`)) };
  }

  // One battery's month from the statistics file: its units' rows added up.
  function monthFigures(s, b) {
    const rows = ((s && s.units) || []).filter((x) => b.units.some((u) => u.duid === x.duid));
    if (!rows.length) return null;
    const t = blank(), mw = capacity(rows), last = lastOfMonth(s.month), partial = Boolean(s.dispatch_to && s.dispatch_to.slice(0, 10) <= last);
    for (const x of rows) {
      t.sold += x.energy_mwh || 0; t.bought += x.consumed_mwh || 0; t.net += x.revenue || 0;
      if (x.avg_price_received != null) { t.soldAcross += x.energy_mwh; t.earned += x.avg_price_received * x.energy_mwh; }
      if (x.avg_price_paid != null) { t.boughtAcross += x.consumed_mwh; t.paid += x.avg_price_paid * x.consumed_mwh; }
    }
    t.days = partial ? (Date.parse(`${s.dispatch_to}:00Z`) - Date.parse(`${s.first_day}T00:00:00Z`)) / 864e5 : s.days;
    t.mwDays = mw ? mw * t.days : 0;
    return { t, mw };
  }

  // The average day: MW charging and selling, and the price, by hour, over every interval with figures.
  function byHour(dayLists) {
    const h = Array.from({ length: 24 }, () => ({ sell: 0, buy: 0, n: 0, price: 0, priced: 0 }));
    for (const list of dayLists) {
      const got = list.filter(Boolean);
      for (let i = 0; i < PER_DAY && got.length; i += 1) {
        const with_ = got.filter((x) => x.sell[i] != null), at = h[Math.floor(i / 12)];
        if (!with_.length) continue;
        at.n += 1; at.sell += sum(with_.map((x) => x.sell[i])); at.buy += sum(with_.map((x) => x.buy[i]));
        if (with_[0].price[i] != null) { at.price += with_[0].price[i]; at.priced += 1; }
      }
    }
    return h.map((x, k) => ({ hour_ending: ending(k, 60), charging_mw: x.n ? r1(x.buy / x.n) : null, selling_mw: x.n ? r1(x.sell / x.n) : null, average_price: x.priced ? r2(x.price / x.priced) : null }));
  }

  // The battery asked for, by a unit's code or a station's name.
  function oneBattery(args, list, units) {
    if (args.unit) {
      const code = String(args.unit).trim().toUpperCase(), b = list.find((x) => x.units.some((u) => u.duid === code));
      if (!b) {
        const other = Object.values(units).find((u) => u.duid === code);
        throw new AskError(other ? `${code} isn't a battery. unit_history gives any unit's output, charging and estimated revenue.` : `No battery with the unit code "${args.unit}". Use search with fuel: battery to list them.`);
      }
      // A station with several two-way units: the one asked, or its old pair of units.
      const two = b.units.filter((u) => u.type === "BIDIRECTIONAL");
      if (two.length < 2) return b;
      return { ...b, units: two.some((u) => u.duid === code) ? two.filter((u) => u.duid === code) : b.units.filter((u) => u.type !== "BIDIRECTIONAL") };
    }
    const q = String(args.station).trim().toLowerCase();
    if (q.length < 3) throw new AskError("Give at least three letters of a battery's station name (station), or its unit code (unit).");
    const hits = list.filter((b) => b.station.toLowerCase().includes(q)), exact = hits.filter((b) => b.station.toLowerCase() === q);
    if (!hits.length) throw new AskError(`No battery's station name contains "${args.station}". Use search with fuel: battery to list them.`);
    if (hits.length > 1 && exact.length !== 1) throw new AskError(`"${args.station}" matches ${hits.length} batteries: ${hits.slice(0, 12).map((b) => b.station).join("; ")}${hits.length > 12 ? "; ..." : ""}. Give more of the name, or a unit code.`);
    return exact.length === 1 ? exact[0] : hits[0];
  }

  CHECK.batteries = (a) => {
    regionList(a.region);
    if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (a.unit && a.station) throw new AskError("Give a unit code (unit) or a station's name (station), not both.");
    if (!a.unit && !a.station && a.detail === "5min") throw new AskError("Every 5 minutes is for one battery at a time: name it (unit or station), or ask for detail: daily, monthly or by_hour.");
  };

  const FIGURE_DEFS = {
    sold_mwh: "energy sent out, MWh: output above zero, a twelfth of an hour an interval (source says whether output is AEMO's dispatch target or what was measured)", bought_mwh: "energy taken to charge, MWh: output below zero, the same way",
    average_price_received: "average price of the energy sold, $/MWh; null where none was", average_price_paid: "average price of the energy bought, $/MWh; below zero when the battery was paid to charge; null where none was",
    net_revenue: "estimated market revenue, $: average output over each 5 minutes (source says what output is) times the regional price (before 1 October 2021, the half-hourly trading price), less what the energy bought cost; energy only, before loss factors, fees, frequency-service income and contracts; not a company's income", frequency_income: `estimated payments for standing ready in the frequency services, $: MW enabled times the service's price, every 5 minutes, before the battery's own share of what the services cost; ${INCOME_TO_KNOW}; null where the day or month isn't in yet (about two days). frequency_earnings gives it by service`, round_trip_pct: "energy sold over energy bought, %. It isn't the battery's efficiency: over a few days it depends on what was stored at the start and left at the end, so it can pass 100, and what was measured can differ from the dispatch targets",
    registered_mw: "registered capacity to sell, as AEMO lists it now, MW; it can be well above the most the battery may send out (projects_and_closures has AEMO's figure for that), and then full_power_hours_a_day reads low", full_power_hours_a_day: "MWh sold a day for each registered MW: the hours a day at full power it would take to sell as much. In monthly figures a battery's first month counts every day of the month",
    source: "dispatch_targets: AEMO's dispatch target for the end of each 5 minutes, as unit_history uses, not what was measured (unit_output has that); output_readings: AEMO's readings of each unit's output, a few minutes after each, for days its targets aren't in for yet, or one recent day of several regions; output over each 5 minutes is then the average of the readings at its start and end",
    so_far: "how far the day's figures go (NEM time)", intervals_with_figures: "how many of the day's 288 five-minute intervals have figures, given where some are missing", days_without_figures: "days asked with no figures on hand",
    units: "AEMO's unit codes for the battery. Until 2024 most were two units, one selling and one charging, added up here",
    estimate: "what kind of figures these are", notes: "anything about the period to know",
  };

  tool("batteries", "What batteries did",
    "What grid batteries did: when they charged and when they sold, at what prices, and an estimate of what they made from buying low and selling high (MWh bought "
    + "and sold, average price paid and received, revenue less the cost of charging). One battery (unit or station), or every battery in a region, several regions or "
    + "all five (the default). One battery: every 5 minutes by default (charging, selling, price), a week a page, with each day's totals; detail: daily, monthly or "
    + "by_hour (its average day) on request. Several batteries: a ranking, with each region's totals by month (up to 12 months) or by day (a shorter period), or by_hour for "
    + "each region's average day. From November 2017 to today so far. Estimated earnings from the frequency services are given beside the energy market's for days and months (frequency_income; frequency_earnings has them by service). Contracts, fees and losses aren't included.",
    { unit: { type: "string", description: "Optional: one battery by AEMO's unit code, for example HPR1." },
      station: { type: "string", description: "Optional instead of unit: one battery by part of its station's name, for example Hornsdale." },
      region: { type: "string", description: "Optional: every battery in nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      detail: { type: "string", enum: ["5min", "daily", "monthly", "by_hour"], description: "Optional: 5min (the default for one battery), daily, monthly (the default for several batteries over whole months) or by_hour (the average day)." },
      sort_by: { type: "string", enum: Object.keys(SORT), description: "Optional: what the ranking of several batteries goes by. Defaults to net_revenue." },
      order: { type: "string", enum: ["highest_first", "lowest_first"], description: "Optional: highest_first (the default) or lowest_first." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen, now) => {
      const wholeMonths = (a, b) => a.endsWith("-01") && b === lastOfMonth(b.slice(0, 7));
      let from = isMonth(args.from) ? `${args.from}-01` : args.from, to = args.to || args.from;
      if (isMonth(to)) to = lastOfMonth(to);
      if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
      const today = nemToday(now), page = args.page || 1, notes = [], single = Boolean(args.unit || args.station);
      if (from > today) throw new AskError(`${from} hasn't happened yet: today is ${today}, NEM time.`);
      const [listed, st] = await Promise.all([read(env, "bids/units.json", seen), read(env, "status.json", seen)]);
      if (!listed || !st) throw new AskError("The list of batteries isn't on hand right now.");
      const regs = regionList(args.region), everyOne = batteryList(listed.units).filter((b) => regs.includes(RID[b.region]));
      const one = single ? oneBattery(args, everyOne, listed.units) : null;
      const detail = args.detail || (single ? "5min" : wholeMonths(from, to) ? "monthly" : "daily");
      if (detail === "monthly" && !wholeMonths(from, to)) {
        from = `${from.slice(0, 7)}-01`; to = lastOfMonth(to.slice(0, 7));
        notes.push("Monthly figures are for whole months, so the period is every month the days asked fall in.");
      }
      const months = monthsFrom(from.slice(0, 7), to.slice(0, 7));
      // The list's newest month stands for a month just begun, until the morning's build adds it.
      const listedTo = (listed.latest_day || st.latest_day).slice(0, 7), held = (u, m) => heldIn(u, m > listedTo ? listedTo : m);
      const during = (b) => b.units.filter((u) => months.some((m) => held(u, m)));
      const asked = single ? [one] : everyOne, list = asked.map((b) => ({ ...b, units: during(b) })).filter((b) => b.units.length);
      const names = regs.map((r) => REGIONS[r]);
      const none = (what) => { const u = asked.flatMap((b) => b.units), a = u.map((x) => x.first).sort()[0], z = u.map((x) => x.last).sort().pop();
        return new AskError(u.length ? `No figures for ${what} from ${args.from}${args.to ? ` to ${args.to}` : ""}: they run from ${a} to ${z}.` : `No batteries that make offers in AEMO's market in ${what}.`); };
      const what = single ? one.station : names.length === 5 ? "the NEM's batteries" : `batteries in ${names.join(", ")}`;
      if (!list.length) throw none(single ? one.station : asked.length ? what : names.join(", "));
      const about = (b) => ({ battery: b.station, region: REGIONS[RID[b.region]], units: b.units.map((u) => u.duid) });
      const head = { estimate: ESTIMATE, ...(single ? { ...about(list[0]), company: [...list[0].units].sort((a, b) => (a.last < b.last ? -1 : 1)).pop().company || null } : { regions: names }) };
      const lastDay = to < st.latest_day ? to : st.latest_day, seller = single && list[0].units.find((u) => u.type !== "LOAD" && heldIn(u, lastDay.slice(0, 7)));
      const link = `${SITE_URL}/bids${seller ? `#${seller.slug}/${lastDay}` : ""}`;
      if (args.unit) {
        const rest = everyOne.find((b) => b.station === one.station && b.region === one.region).units.filter((u) => !one.units.includes(u)).map((u) => u.duid);
        if (rest.length) notes.push(`${one.station} has other battery units (${rest.join(", ")}): give the station's name for all of them together.`);
      }
      const done = (answer, defs) => ({ answer: { ...head, ...answer, ...(notes.length ? { notes } : {}) },
        definitions: { ...PAGE_DEFS, ...FIGURE_DEFS, battery: "the station's name, as AEMO registers it", batteries: "how many batteries are added up: those that make offers in AEMO's market",
          company: "the participant AEMO lists for the battery, which may trade it for its owners", ...defs }, note: NOTE, page: link });
      const pagesOf = (n, per) => { const pages = Math.max(1, Math.ceil(n / per)); checkPage(page, pages); return pages; };
      const paged = (pages) => ({ page, pages, next_page: page < pages ? page + 1 : null });
      // Several batteries: the ranking, each region's totals and (all five asked) the NEM's.
      const field = SORT[args.sort_by || "net_revenue"], low = args.order === "lowest_first";
      const ranked = (perBattery) => {
        const rows = perBattery.filter((x) => x.t.days).map((x) => ({ ...about(x.b), ...figures(x.t, x.mw) }));
        rows.sort((a, b) => { const x = a[field], y = b[field]; return x == null || y == null ? (x == null) - (y == null) || (a.battery < b.battery ? -1 : 1) : x === y ? (a.battery < b.battery ? -1 : 1) : low ? x - y : y - x; });
        return { sorted_by: args.sort_by || "net_revenue", order: low ? "lowest_first" : "highest_first", ranking: rows.map((r, i) => ({ rank: i + 1, ...r })) };
      };
      const places = [...names, ...(names.length === 5 ? ["the NEM"] : [])];
      const inPlace = (b, p) => p === "the NEM" || REGIONS[RID[b.region]] === p;
      const total = (items) => items.reduce((a, x) => addTo(a, x.t), blank());
      const RANK_DEFS = { regions: "the regions asked, in the usual order", ranking: "every battery over the whole period, in the order of sorted_by", rank: "the battery's place, from 1; one with no figure for it comes last",
        sorted_by: "what the ranking goes by", order: "highest_first or lowest_first", whole_period: "every battery in each region added up over the whole period (and the NEM, all five, when all are asked)",
        rows: "every battery in the region added up for each day or month, by date then region" };

      if (detail === "monthly") {
        const ix = await read(env, "bids/stats/index.json", seen), on = new Set((ix && ix.months) || []);
        const have = months.filter((m) => on.has(m) && list.some((b) => b.units.some((u) => heldIn(u, m))));
        if (!have.length) throw none(what);
        if (!single && have.length > MONTHS_MANY) throw new AskError(`Several batteries are added up over at most ${MONTHS_MANY} months in one answer: ask for a year or less (for example from 2025-01 to 2025-12), or one battery.`);
        const pages = single ? pagesOf(have.length, MONTHS_ONE) : pagesOf(1, 1), mine = single ? have.slice((page - 1) * MONTHS_ONE, page * MONTHS_ONE) : have;
        const docs = await Promise.all(mine.map((m) => read(env, `bids/stats/${m}.json`, seen)));
        const cut = docs.find((s) => s && s.dispatch_to && s.dispatch_to.slice(0, 10) <= lastOfMonth(s.month)), end = lastOfMonth(have[have.length - 1]);
        if (cut) notes.push(`${cut.month} so far: to ${cut.dispatch_to.replace("T", " ")} (NEM time).`);
        const got = docs.map((s) => list.map((b) => { const x = monthFigures(s, b); return x && { b, ...x }; }).filter(Boolean));
        // What each earned from the frequency services in those months, from the files frequency_earnings reads.
        const paidIn = Object.fromEntries(await Promise.all([...new Set(mine.map((m) => m.slice(0, 4)))].map(async (y) => [y, await read(env, yearFile(y), seen)])));
        got.forEach((xs, i) => { for (const x of xs) x.t.freq = monthIncome(paidIn[mine[i].slice(0, 4)], x.b.units.map((u) => u.duid), mine[i]); });
        const common = { from: `${have[0]}-01`, to: end > today ? today : end, detail, source: "dispatch_targets", ...paged(pages) };
        const defs = { month: "the month", rows: "a row for each month", whole_period: "the whole period asked", whole_period_note: "why the whole period isn't added up" };
        if (single) {
          const rows = mine.map((m, i) => got[i][0] && { month: m, ...figures(got[i][0].t, got[i][0].mw) }).filter(Boolean);
          return done({ ...common, whole_period: pages === 1 ? figures(total(got.flat())) : null, ...(pages > 1 ? { whole_period_note: `Added up only when the period fits on one page (${MONTHS_ONE} months).` } : {}), rows }, defs);
        }
        const per = list.map((b) => { const xs = got.flat().filter((x) => x.b === b); return { b, t: total(xs), mw: xs.length ? xs[xs.length - 1].mw : null }; }), rows = [];
        const last = got[got.length - 1] || [];
        mine.forEach((m, i) => places.forEach((p) => { const xs = got[i].filter((x) => inPlace(x.b, p)); if (xs.length) rows.push({ month: m, region: p, batteries: xs.length, ...figures(total(xs), r1(sum(xs.map((x) => x.mw)))) }); }));
        const whole = places.map((p) => { const xs = per.filter((x) => inPlace(x.b, p) && x.t.days), end = last.filter((x) => inPlace(x.b, p)); return xs.length ? { region: p, batteries: xs.length, ...figures(total(xs), r1(sum(end.map((x) => x.mw)))) } : null; }).filter(Boolean);
        return done({ ...common, whole_period: whole, rows, ...ranked(per) }, { ...defs, ...RANK_DEFS, region: "the region, or the NEM: all five added up" });
      }

      // Days: from AEMO's dispatch targets up to the newest whole day they are in for, and its readings of output after that.
      const newest = [st.latest_day, listed.latest_day ? addDays(listed.latest_day, -1) : st.latest_day].sort()[0];
      const days = dayList(from < "2017-11-01" ? "2017-11-01" : from, to > today ? today : to);
      let readings = (d) => d > newest;
      const usable = days.filter((d) => list.some((b) => b.units.some((u) => held(u, d.slice(0, 7)))) && (d <= newest || d >= addDays(today, -1)));
      if (!usable.length) throw none(what);
      const count = (l, ds) => { const f = filesFor(l, ds.filter((d) => !readings(d))); return f.units.length + f.prices.length; };
      const pages = !single || detail === "by_hour" ? pagesOf(1, 1) : pagesOf(usable.length, detail === "5min" ? DAYS_5MIN : DAYS_DAILY);
      const per = detail === "5min" ? DAYS_5MIN : DAYS_DAILY, mine = single && detail !== "by_hour" ? usable.slice((page - 1) * per, page * per) : usable;
      if ((!single || detail === "by_hour") && count(list, mine) > FILES) {
        // One recent day of every region: AEMO's readings are a file for each region, not one for each battery.
        if (mine.length === 1 && mine[0] >= READINGS_FROM && mine[0] >= addDays(today, -READINGS_DAYS)) readings = () => true;
        else throw new AskError(single ? "That is too long to average in one answer: ask for a year or less." : `That is more than one answer can add up day by day: ask for ${[regs.length > 1 ? "one region" : "", mine.length > 1 ? "a shorter period" : "", detail === "daily" ? "whole months (detail: monthly)" : ""].filter(Boolean).join(", or ")}.`);
      }
      const capMonth = [...mine].reverse().find((d) => d <= newest) || newest, stats = await read(env, `bids/stats/${capMonth.slice(0, 7)}.json`, seen);
      const mws = list.map((b) => capacity(((stats && stats.units) || []).filter((x) => b.units.some((u) => u.duid === x.duid))));
      const got = await dailyFigures(env, seen, list, mine, mws, readings, today);
      if (detail !== "by_hour") {
        const want = [...new Set(mine.flatMap((d) => list.map((b) => `${RID[b.region]}/${d.slice(0, 4)}`)))], paid = Object.fromEntries(await Promise.all(want.map(async (k) => [k, await read(env, dayFile(...k.split("/")), seen)])));
        for (const d of mine) got.get(d).forEach((x, k) => { if (x) x.t.freq = dayIncome(paid[`${RID[list[k].region]}/${d.slice(0, 4)}`], list[k].units.map((u) => u.duid), d); });
      }
      const unpaid = mine.filter((d) => got.get(d).some((x) => x && x.t.freq === null));
      if (unpaid.length) notes.push(`frequency_income isn't in yet for ${unpaid.join(", ")} (it comes with AEMO's full records, about two days behind), and totals leave those days out.`);
      const lacking = days.filter((d) => !usable.includes(d)).concat(mine.filter((d) => got.get(d).every((x) => !x))).sort();
      const sourceOf = (d) => (readings(d) ? "output_readings" : "dispatch_targets");
      // Today: how far the figures go. A past day with some missing: how many of its 288 intervals have any.
      const soFar = (d) => {
        const on = new Set(), rows = got.get(d);
        for (const x of rows) if (x) x.sell.forEach((v, i) => { if (v != null) on.add(i); });
        if (!on.size) return {};
        if (d === today) return { so_far: ending(Math.max(...on)) };
        return on.size < 288 ? { intervals_with_figures: on.size } : {};
      };
      const sources = [...new Set(mine.map(sourceOf))], onlyReadings = !sources.includes("dispatch_targets"), good = mine.filter((d) => got.get(d).some(Boolean));
      if (!good.length && pages === 1) throw new AskError(`AEMO's records have no figures ${today === usable[usable.length - 1] ? "yet " : ""}for ${what} from ${usable[0]} to ${usable[usable.length - 1]}.`);
      const common = { ...(onlyReadings ? { estimate: FROM_READINGS } : {}), from: usable[0], to: usable[usable.length - 1], detail, ...(sources.length === 1 ? { source: sources[0] } : {}) };
      const mark = (d) => ({ ...(sources.length > 1 ? { source: sourceOf(d) } : {}), ...soFar(d) });
      const without = lacking.length ? { days_without_figures: lacking } : {};
      const defs = { date: "the day", days: "each day on this page", rows: "a row for each day", whole_period: "the whole period asked", whole_period_note: "why the whole period isn't added up",
        interval_ending: "when the 5 minutes ends (NEM time)", charging_mw: "MW the battery was taking to charge: at the end of the 5 minutes, or on average by_hour", selling_mw: "MW the battery was sending out, the same way",
        price: "the region's price as the energy settled, $/MWh: every 5 minutes from 1 October 2021, each half hour before that", hour_ending: "the hour's end (NEM time)",
        average_price: "average price in the region in that hour, $/MWh", hours: "the average day: each hour averaged over every day of the period", days_counted: "days with figures" };

      if (detail === "by_hour") {
        const items = (p) => list.map((b, k) => ({ b, k })).filter((x) => single || inPlace(x.b, p));
        const block = (xs) => ({ ...figures(total(xs.flatMap(({ k }) => good.map((d) => got.get(d)[k]).filter(Boolean))), r1(sum(xs.map(({ k }) => mws[k])))), hours: byHour(good.map((d) => xs.map(({ k }) => got.get(d)[k]))) });
        const extra = good.includes(today) ? soFar(today) : good.length === 1 ? soFar(good[0]) : {};
        if (single) return done({ ...common, days_counted: good.length, ...extra, ...paged(1), ...block(items()), ...without }, defs);
        return done({ ...common, days_counted: good.length, ...extra, ...paged(1), average_days: names.filter((p) => items(p).length).map((p) => ({ region: p, batteries: items(p).length, ...block(items(p)) })), ...without },
          { ...defs, regions: RANK_DEFS.regions, average_days: "each region's batteries added up" });
      }
      if (single) {
        const all = total(good.map((d) => got.get(d)[0]));
        const whole = pages === 1 ? { whole_period: figures(all) } : { whole_period: null, whole_period_note: "Added up only when the period fits on one page: detail: monthly covers longer ones." };
        const answer = { ...common, registered_mw: mws[0], ...paged(pages), ...whole };
        if (detail === "daily") return done({ ...answer, rows: good.map((d) => ({ date: d, ...figures(got.get(d)[0].t, undefined, false), ...mark(d) })), ...without }, defs);
        return done({ ...answer, interval_columns: ["interval_ending", "charging_mw", "selling_mw", "price"], days: good.map((d) => { const x = got.get(d)[0], n = d === today ? x.sell.reduce((a, v, i) => (v == null ? a : i + 1), 0) : PER_DAY;
          return { date: d, ...mark(d), ...figures(x.t, undefined, false), intervals: Array.from({ length: n }, (_, i) => [ending(i), r2(x.buy[i]), r2(x.sell[i]), x.price[i] == null ? null : r2(x.price[i])]) }; }), ...without },
          { ...defs, intervals: "every 5 minutes, in the order of interval_columns; null where AEMO's records have no figure" });
      }
      const perBattery = list.map((b, k) => ({ b, mw: mws[k], t: total(good.map((d) => got.get(d)[k]).filter(Boolean)) })), rows = [];
      for (const d of good) for (const p of places) { const xs = got.get(d).filter((x, k) => x && inPlace(list[k], p)); if (xs.length) rows.push({ date: d, region: p, batteries: xs.length, ...figures(total(xs), undefined, false), ...mark(d) }); }
      const whole = places.map((p) => { const xs = perBattery.filter((x) => inPlace(x.b, p) && x.t.days); return xs.length ? { region: p, batteries: xs.length, ...figures(total(xs), r1(sum(xs.map((x) => x.mw)))) } : null; }).filter(Boolean);
      return done({ ...common, ...paged(1), whole_period: whole, rows, ...ranked(perBattery), ...without }, { ...defs, ...RANK_DEFS, region: "the region, or the NEM: all five added up" });
    });
}
