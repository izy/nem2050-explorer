// Records: each state's highs and lows, and the whole NEM's: one tool of the MCP server (see index.js), from the files
// scripts/display/more/records.py makes each morning.
const MWH = "MWh", MW = "MW", PRICE = "$/MWh";
// key in the file: [what it is, in words; its unit; what it's about; how to give the figure where that isn't as held]
const RECORDS = {
  demand_highest: ["Highest demand in a 5-minute interval", MW, "demand"],
  demand_lowest: ["Lowest demand in a 5-minute interval", MW, "demand"],
  price_day_highest: ["Dearest day (the day's average price, weighted by demand)", PRICE, "prices"],
  price_day_lowest: ["Cheapest day (the day's average price, weighted by demand)", PRICE, "prices"],
  price_highest: ["Highest 5-minute price", PRICE, "prices"],
  price_lowest: ["Lowest 5-minute price", PRICE, "prices"],
  below_0_most: ["Most time with the price below $0 in a day", "hours", "prices", (v) => Math.round((v / 12) * 100) / 100],
  renewable_share_day: ["Highest renewable share of a day's generation", "%", "output"],
  wind_day: ["Most wind farm output in a day", MWH, "output"],
  solar_day: ["Most solar farm output in a day", MWH, "output"],
  rooftop_day: ["Most rooftop solar output in a day", MWH, "output"],
  battery_day: ["Most battery output in a day", MWH, "output"],
  hydro_day: ["Most hydro output in a day", MWH, "output"],
  gas_day: ["Most gas output in a day", MWH, "output"],
  coal_day_least: ["Least coal output in a day", MWH, "output"],
  gas_day_least: ["Least gas output in a day", MWH, "output"],
  wind_interval: ["Most wind farm output in a 5-minute interval", MW, "output"],
  solar_interval: ["Most solar farm output in a 5-minute interval", MW, "output"],
  rooftop_half_hour: ["Most rooftop solar output in a half hour", MW, "output"],
  battery_interval: ["Most battery output in a 5-minute interval", MW, "output"],
  hydro_interval: ["Most hydro output in a 5-minute interval", MW, "output"],
  gas_interval: ["Most gas output in a 5-minute interval", MW, "output"],
  imports_day: ["Most power brought in from other states in a day (net)", MWH, "imports"],
  exports_day: ["Most power sent to other states in a day (net)", MWH, "imports", (v) => -v],
};
const NOTE = "Worked out from the figures AEMO records, since the month each record gives, not of all time. They say nothing about why.";
const NEM_WORDS = new Set(["nem", "the nem", "whole nem", "the whole nem"]);

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, TO_THE_CENT, regionList } = kit;
  const nemOnly = (v) => NEM_WORDS.has(String(v || "").trim().toLowerCase());

  CHECK.records = (a) => { if (!nemOnly(a.region)) { if (String(a.region || "").split(",").some(nemOnly)) throw new AskError("Ask for the whole NEM on its own (region: nem), or for all: every region and the NEM together."); regionList(a.region); } };

  tool("records", "Records: highs and lows",
    "Record highs and lows for one region, several or all five with the whole NEM (the default), when each was set, the one before it, and how many times "
    + "it was broken in each of the last three calendar years: highest and lowest demand, dearest and cheapest day, highest and lowest 5-minute price, most time "
    + "below $0 in a day, the most output from wind farms, solar farms, rooftop solar, batteries, hydro and gas in a day and in a single interval, least coal and "
    + "least gas in a day, the highest renewable share of a day, and the most power brought in from and sent to other states in a day. Prices are counted since "
    + "July 2009, demand and output since November 2010, and rooftop solar and the renewable share since August 2016, so say \"since\" that month and not \"ever\". Each day is added by about 8 am the next morning, NEM time; to in the answer says the newest day counted.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, nem for the whole NEM alone, or all. Defaults to all." },
      about: { type: "string", enum: ["all", "demand", "prices", "output", "imports"], description: "Optional: only the records about demand, prices, output (by fuel, and the renewable share) or imports (power brought in and sent out). Defaults to all." } },
    [], async (env, args, seen) => {
      const only = nemOnly(args.region), regs = only ? [] : regionList(args.region), about = args.about || "all", withNem = only || regs.length === 5;
      const files = [...new Set([...regs, ...(withNem ? ["nsw"] : [])])], docs = {};   // nsw.json holds the NEM's too
      await Promise.all(files.map(async (r) => { docs[r] = await read(env, `records/${r}.json`, seen); }));
      if (!files.some((r) => docs[r])) throw new AskError("The records aren't on hand just now. Try again later.");
      const to = files.map((r) => docs[r] && docs[r].to).filter(Boolean).sort().pop();
      const one = (x, how) => ({ value: how ? how(x.value) : x.value, date: x.date, ...(x.time ? { interval_ending: x.time } : {}) });
      const list = (held) => Object.entries(RECORDS).filter(([k, d]) => held[k] && (about === "all" || d[2] === about)).map(([k, [what, unit, , how]]) => {
        const x = held[k];
        return { record: what, unit, ...one(x, how), ...(x.days_at_it ? { days_at_it: x.days_at_it } : {}), previous: x.previous ? one(x.previous, how) : null,
          times_broken: x.broken, since: x.since, ...(x.to !== to ? { counted_to: x.to } : {}) };
      });
      const regions = regs.filter((r) => docs[r]).map((r) => ({ region: REGIONS[r], records: list(docs[r].records) }));
      if (withNem && docs.nsw && docs.nsw.nem) { const l = list(docs.nsw.nem); if (l.length) regions.push({ region: "the NEM", records: l }); }
      const missing = regs.filter((r) => !docs[r]).map((r) => REGIONS[r]);
      if (!regions.length) throw new AskError("There are no records about that for the whole NEM: prices and imports are each state's own. Ask for a region, or about demand or output.");
      return {
        answer: { to, regions, ...(missing.length ? { regions_not_on_hand: missing } : {}) },
        definitions: {
          to: "the newest day the records run to; the day before today is added by about 8 am, NEM time",
          regions: "each region asked, and the NEM (the five states added up, for demand and output in one interval, interval by interval) when all are asked",
          records: "a row for each record: the figure (value), the day, and for a single interval the time it ends (NEM time)",
          value: "the record itself. Demand is AEMO's scheduled demand, which leaves out rooftop solar, so it can fall below zero; reports often quote other measures of demand (operational or native), which give other figures. Output is AEMO's reading of each unit at the start of each 5 minutes, added up by fuel; a day's counts only where AEMO's records have all 288 intervals. The renewable share is a whole day's share of generation; reports often quote the highest half hour, or a share of demand, which are higher",
          previous: "the record it broke, and when that one was set; null where it was set on the first day counted",
          times_broken: "how many days broke the record as it stood, in each of the last three calendar years (the newest is the year so far)",
          days_at_it: "how many days have reached the same figure, where there is more than one (the date is the first). The market's rules set a highest price, which goes up most years, and a lowest price of -$1,000, so prices can meet those many times",
          since: "the first day counted: the records are since then, not of all time", counted_to: "the last day counted, where it is earlier than the rest (AEMO's figures for output and rooftop solar come later than prices and demand)",
          method: `worked out from the figures AEMO records. Renewable share: hydro, wind farms, solar farms and rooftop solar over all generation, rooftop solar included; batteries are left out, as they give back power made earlier. Power brought in and sent out: the day's flows between states, one way less the other. Prices are ${TO_THE_CENT}`,
        },
        page: `${SITE_URL}/#${regs[0] || "nsw"}/${to}`, note: NOTE,
      };
    });
}
