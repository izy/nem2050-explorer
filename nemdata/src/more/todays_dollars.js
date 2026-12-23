// Past prices in today's dollars: one tool of the MCP server (see index.js). Prices come from monthly/<region>.json by the
// same sums as the prices tool (priceUnits, rollPrices), and the consumer price index from dollars/cpi.json
// (scripts/display/more/dollars.py). Each month is converted with its own quarter's index, then the row is added up.
export const DOLLAR_ROWS_PER_PAGE = 200;   // rows a page holds (about 45 KB)
const FILE = "dollars/cpi.json", FIRST_MONTH = "2009-07";
const QUARTER_WORDS = { Q1: "March", Q2: "June", Q3: "September", Q4: "December" };

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, PAGE_DEFS, regionList, checkPage, r2, sum, isMonth, lastOfMonth, nextMonth, monthsFrom, newestDay, priceUnits, rollPrices } = kit;
  const quarterOf = (m) => `${m.slice(0, 4)}-Q${Math.ceil(+m.slice(5, 7) / 3)}`;
  const quarterWords = (q) => `${QUARTER_WORDS[q.slice(5)]} quarter ${q.slice(0, 4)}`;
  const financialYear = (m) => { const y = +m.slice(0, 4) - (+m.slice(5, 7) < 7 ? 1 : 0); return `${y}-${String((y + 1) % 100).padStart(2, "0")}`; };
  const GROUPS = { financial_year: financialYear, calendar_year: (m) => m.slice(0, 4), quarter: quarterOf, month: (m) => m };

  CHECK.prices_in_todays_dollars = (a) => {
    regionList(a.region);
    for (const k of ["from", "to"]) if (a[k] != null && !isMonth(a[k])) throw new AskError("Give from and to as YYYY-MM, for example 2019-07 (July 2019).");
    if (a.from && a.to && a.from > a.to) throw new AskError("from is after to: give from no later than to.");
  };

  tool("prices_in_todays_dollars", "Prices in today's dollars",
    "Wholesale electricity prices adjusted for inflation: as they were, and in the dollars of the newest quarter of the consumer price index, for one "
    + "region, several or all five (the default), from July 2009. A row for each financial year (July to June, the default), calendar year, quarter or "
    + "month and region, with the price weighted by demand and the plain average, each both ways, and how many times higher consumer prices are now. "
    + "Inflation is the Australian Bureau of Statistics' consumer price index (all groups, the eight capital cities together). Use it to compare "
    + "prices across years; the prices tool gives daily and 5-minute prices.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "Optional: first month, YYYY-MM. Defaults to July 2009." },
      to: { type: "string", description: "Optional: last month, YYYY-MM. Defaults to the newest." },
      detail: { type: "string", enum: ["financial_year", "calendar_year", "quarter", "month"], description: "Optional: a row for each financial_year (July to June, the default), calendar_year, quarter or month." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    [], async (env, args, seen) => {
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "financial_year";
      const [st, cpi, ...monthly] = await Promise.all(["status.json", FILE, ...regs.map((r) => `monthly/${r}.json`)].map((k) => read(env, k, seen)));
      if (!cpi || !cpi.quarters || !cpi.quarters.length) throw new AskError("The consumer price index isn't on hand right now; the prices tool gives prices as they were.");
      const newest = newestDay(st);
      const first = args.from && args.from > FIRST_MONTH ? args.from : FIRST_MONTH, last = args.to && newest && args.to < newest.slice(0, 7) ? args.to : newest && newest.slice(0, 7);
      const none = () => new AskError(`No prices from ${args.from || first} to ${args.to || last || "now"}: they run from July 2009 to the newest complete day (${newest || "see whats_available"}).`);
      if (!last || first > last) throw (args.from && !args.to ? new AskError(`No prices from ${args.from} yet: they run from July 2009 to the newest complete day (${newest || "see whats_available"}).`) : none());
      const months = monthsFrom(first, last), keyOf = GROUPS[detail], groups = [...new Set(months.map(keyOf))];
      const per = Math.floor(DOLLAR_ROWS_PER_PAGE / regs.length), pages = Math.ceil(groups.length / per);
      checkPage(page, pages);
      const mine = new Set(groups.slice((page - 1) * per, page * per)), wanted = months.filter((m) => mine.has(keyOf(m)));

      // The index each month is converted with: its own quarter's, or the newest where that quarter isn't published yet.
      const index = new Map(cpi.quarters.map((q, i) => [q, cpi.index[i]])), now = cpi.quarters[cpi.quarters.length - 1];
      const indexFor = (m) => index.get(quarterOf(m)) ?? index.get(now);
      const units = await Promise.all(regs.map((r, k) => priceUnits(env, r, `${wanted[0]}-01`, lastOfMonth(wanted[wanted.length - 1]), false, newest, seen,
        monthly[k] ? monthly[k].newest_complete_day : newest)));
      const rows = [];
      for (const g of mine) {
        regs.forEach((r, k) => {
          const list = units[k].filter((u) => keyOf(u.month) === g);
          if (!list.length) return;
          const was = rollPrices(list, g, REGIONS[r]), times = (u) => index.get(now) / indexFor(u.month);
          const energy = sum(list.map((u) => u.energy)), at = [...new Set(list.map((u) => u.month))].map(indexFor);
          const covers = monthsOf(g), short = covers.length > at.length || (newest && lastOfMonth(covers[covers.length - 1]) > newest);
          rows.push({ period: g, region: REGIONS[r], weighted: was.weighted, weighted_todays_dollars: energy ? r2(sum(list.map((u) => u.wsum * times(u))) / energy / 100) : null,
            average: was.average, average_todays_dollars: r2(sum(list.map((u) => u.avgsum * times(u))) / was.days / 100),
            consumer_prices_since: Math.round((1000 * index.get(now) * at.length) / sum(at)) / 1000, days: was.days,
            ...(short ? { part_of_period: true } : {}), ...(was.weighted_pending ? { weighted_pending: was.weighted_pending } : {}) });
        });
      }
      if (!rows.length) throw none();
      // The months a group's name covers, asked for or not, to say where a row holds only part of them.
      function monthsOf(g) {
        const start = detail === "month" ? g : detail === "quarter" ? `${g.slice(0, 4)}-${String(+g.slice(6) * 3 - 2).padStart(2, "0")}` : detail === "calendar_year" ? `${g}-01` : `${g.slice(0, 4)}-07`;
        const out = [start];
        while (out.length < { month: 1, quarter: 3 }[detail] || (out.length < 12 && detail.endsWith("year"))) out.push(nextMonth(out[out.length - 1]));
        return out;
      }
      const waiting = [...new Set(wanted.map(quarterOf))].filter((q) => q > now);
      return {
        answer: { dollars_of: `${quarterWords(now)} (${now}), the newest quarter of the consumer price index on hand`, regions: names, from: `${first}-01`, to: last === newest.slice(0, 7) ? newest : lastOfMonth(last), detail,
          page, pages, next_page: page < pages ? page + 1 : null, rows,
          ...(waiting.length ? { quarters_without_an_index_yet: waiting } : {}), inflation_source: `${cpi.source} (CC BY 4.0)${cpi.read_from ? `, from the ${cpi.read_from.replace(/^the /, "")}` : ""}` },
        definitions: { ...PAGE_DEFS, dollars_of: "the quarter whose dollars the converted prices are in",
          rows: "a row for each period and region on this page, by period then region", period: "the financial year (2025-26 is July 2025 to June 2026), calendar year, quarter (2026-Q3 is July to September 2026) or month the row covers",
          weighted: "price as it was, weighted by native demand (as the AER and AEMO weight it), $/MWh: the same figure as the prices tool's",
          average: "price as it was, the plain average of the 5-minute prices, $/MWh: the same figure as the prices tool's",
          weighted_todays_dollars: "the weighted price in the dollars of dollars_of, $/MWh: each month's price times the newest index over its own quarter's index, then averaged over the row. Our calculation",
          average_todays_dollars: "the plain average price converted the same way, $/MWh. Our calculation",
          consumer_prices_since: "how many times higher consumer prices were in the quarter of dollars_of than over the row's months (1.25 is 25% higher)",
          days: "days with prices in the row", part_of_period: "true where the row holds only part of its year, quarter or month: the period asked, or the figures so far, stop inside it",
          weighted_pending: "days whose weighted price is still to come: left out of the weighted price, kept in the average",
          quarters_without_an_index_yet: "quarters whose consumer price index isn't published yet: their prices are left as they were, as if in the dollars of dollars_of",
          inflation_source: "where the consumer price index comes from: all groups, weighted average of the eight capital cities, quarterly, not seasonally adjusted" },
        note: "Prices as they were are AEMO's records. Prices in today's dollars are our calculation with the consumer price index. They say nothing about why.",
        page: `${SITE_URL}/prices#${regs[0]}/${last === newest.slice(0, 7) ? newest : lastOfMonth(last)}`,
      };
    });
}
