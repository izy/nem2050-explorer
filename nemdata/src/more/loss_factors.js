// Each unit's marginal loss factors by financial year: one tool of the MCP server (see index.js), from the file
// scripts/display/more/losses.py makes.
const NOTE = "From AEMO's registration of each unit. AEMO's own published list for the year is the official one.";
const ROWS = 150;

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, regionList, nemToday } = kit;
  const r4 = (v) => (v == null ? null : Math.round(v * 1e4) / 1e4);
  const yearOf = (v) => { const m = /^(\d{4})(?:-(\d{2}|\d{4}))?$/.exec(String(v).trim()); if (!m || (m[2] && +m[2].slice(-2) !== (+m[1] + 1) % 100)) throw new AskError("Give year as a financial year, such as 2026-27."); return m[2] ? `${m[1]}-${m[2].slice(-2)}` : `${m[1]}-${String((+m[1] + 1) % 100).padStart(2, "0")}`; };
  CHECK.loss_factors = (a) => { regionList(a.region); if (a.year != null) yearOf(a.year); if (a.limit != null && (a.limit < 1 || a.limit > ROWS)) throw new AskError(`limit is 1 to ${ROWS}.`); };

  tool("loss_factors", "Marginal loss factors",
    "The marginal loss factor (MLF) and distribution loss factor (DLF) of each generator, battery and load in the NEM, for a financial year (July to June), beside the year before: one unit or station with every year since "
    + "2009-10, or a state's or a fuel's units ranked by their factor or by how far it rose or fell. A unit is paid its region's price times its loss factors, so 0.90 means it is paid for 90% of its output.",
    { unit: { type: "string", description: "Optional: AEMO's unit code, for example DARLSF1." }, station: { type: "string", description: "Optional: part of a station's name, for example Darlington Point." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic, several separated by commas, or all (the default)." }, fuel: { type: "string", description: "Optional: only this fuel: coal, gas, hydro, wind, solar or battery." },
      year: { type: "string", description: "Optional: the financial year, such as 2026-27. Defaults to the current one." },
      sort: { type: "string", enum: ["lowest", "highest", "biggest_fall", "biggest_rise"], description: "Optional: how to rank them. Defaults to lowest." }, limit: { type: "integer", description: `Optional: how many units to give, up to ${ROWS} (the default).` } },
    [], async (env, args, seen, now) => {
      const doc = await read(env, "losses/factors.json", seen);
      if (!doc) throw new AskError("The loss factors aren't on hand right now.");
      const today = nemToday(now), y0 = +today.slice(0, 4) - (today.slice(5) < "07" ? 1 : 0), year = args.year == null ? yearOf(String(y0)) : yearOf(args.year), before = yearOf(String(+year.slice(0, 4) - 1));
      const regs = regionList(args.region), st = String(args.station || "").trim().toLowerCase(), un = String(args.unit || "").trim().toUpperCase(), fuel = String(args.fuel || "").trim().toLowerCase();
      const mine = Object.entries(doc.units).filter(([u, x]) => (!un || u === un) && (!st || String(x.station || "").toLowerCase().includes(st)) && regs.includes(x.region) && (!fuel || x.fuel === fuel));
      if (!mine.length) throw new AskError(un || st ? `No unit "${args.unit || args.station}" in AEMO's registration${args.region || args.fuel ? " with that region and fuel" : ""}. Use search to find it.` : "No units of that kind.");
      const row = ([u, x]) => { const a = x.years[year], b = x.years[before]; return { unit: u, station: x.station, region: REGIONS[x.region], fuel: x.fuel, capacity_mw: x.capacity_mw, mlf: a ? r4(a[0]) : null, dlf: a ? r4(a[1]) : null, mlf_year_before: b ? r4(b[0]) : null, mlf_change: a && b ? r4(a[0] - b[0]) : null }; };
      const defs = { mlf: "marginal loss factor: the transmission one, from AEMO's registration of the unit, in force on 1 July (or on its first day, if later)", dlf: "distribution loss factor", mlf_year_before: "the same for the financial year before", mlf_change: "this year's less last year's", capacity_mw: "registered capacity, MW", year: "the financial year, July to June" };
      if (un || st) {
        return { answer: { year, units: mine.slice(0, 40).map((e) => ({ ...row(e), every_year: Object.fromEntries(Object.entries(e[1].years).map(([k, v]) => [k, r4(v[0])])) })) },
          definitions: { ...defs, every_year: "the marginal loss factor for each financial year on hand" }, note: NOTE, page: SITE_URL };
      }
      const all = mine.map(row).filter((x) => x.mlf != null), change = /^biggest/.test(args.sort || "");
      if (!all.length) throw new AskError(`No loss factors on hand for ${year}: the newest year is ${doc.newest_year}.`);
      const list = change ? all.filter((x) => x.mlf_change != null) : all, key = change ? "mlf_change" : "mlf", down = ["highest", "biggest_rise"].includes(args.sort);
      list.sort((a, b) => (down ? b[key] - a[key] : a[key] - b[key]) || (a.unit < b.unit ? -1 : 1));
      const shown = list.slice(0, args.limit || ROWS), mean = all.reduce((a, x) => a + x.mlf, 0) / all.length;
      return { answer: { year, regions: regs.map((r) => REGIONS[r]), ...(fuel ? { fuel } : {}), units_found: list.length, average_mlf: r4(mean), sorted_by: args.sort || "lowest", units: shown },
        definitions: { ...defs, units_found: "units with a factor for the year", average_mlf: "their plain average, not weighted by size" }, note: NOTE, page: SITE_URL };
    });
}
