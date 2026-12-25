// Each unit's marginal loss factors by financial year: one tool of the MCP server (see index.js), from the file
// scripts/display/more/losses.py makes. A battery has two, one for what it sells and one for what it draws to charge.
const NOTE = "From AEMO's registration of each unit. AEMO's own published list for the year is the official one.";
const ROWS = 150, NAMED = 40;
const FUELS = { coal: ["black_coal", "brown_coal"], "black coal": ["black_coal"], "brown coal": ["brown_coal"], gas: ["gas"], hydro: ["hydro"], wind: ["wind"], solar: ["solar"], battery: ["battery"], other: ["other"] };
const SAME = { batteries: "battery", bess: "battery", storage: "battery", "battery storage": "battery", "natural gas": "gas", "pumped hydro": "hydro", water: "hydro", lignite: "brown coal" };
const COMMON = { black_coal: "coal", brown_coal: "coal" };   // the name every tool uses

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, SITE_URL, regionList, nemToday } = kit;
  const r4 = (v) => (v == null ? null : Math.round(v * 1e4) / 1e4);
  const places = (v) => regionList(/^(?:the |whole )?nem$|^national$/i.test(String(v ?? "").trim()) ? null : v);
  const yearOf = (v) => { const m = /^(\d{4})(?:-(\d{2}|\d{4}))?$/.exec(String(v).trim()); if (!m || (m[2] && +m[2].slice(-2) !== (+m[1] + 1) % 100)) throw new AskError("Give year as a financial year, such as 2026-27."); return m[2] ? `${m[1]}-${m[2].slice(-2)}` : `${m[1]}-${String((+m[1] + 1) % 100).padStart(2, "0")}`; };
  const fuelOf = (v) => {
    const w = String(v).trim().toLowerCase().replace(/[_-]+/g, " ").replace(/\s+/g, " ").replace(/ (?:farms?|power|power stations?|generation|plants?)$/, ""), f = SAME[w] || w;
    if (!FUELS[f]) throw new AskError(`"${v}" isn't one of the fuels: ${Object.keys(FUELS).join(", ")}.`);
    return f;
  };
  CHECK.loss_factors = (a) => { places(a.region); if (a.year != null) yearOf(a.year); if (a.fuel != null && String(a.fuel).trim()) fuelOf(a.fuel); if (a.limit != null && (a.limit < 1 || a.limit > ROWS)) throw new AskError(`limit is 1 to ${ROWS}.`); };

  tool("loss_factors", "Marginal loss factors",
    "The marginal loss factor (MLF) and distribution loss factor (DLF) of each generator, battery and load in the NEM, for a financial year (July to June), beside the year before: one unit or station with every year since "
    + "2009-10, or a state's or a fuel's units ranked by their factor or by how far it rose or fell. A unit is paid its region's price times its loss factors, so 0.90 means it is paid for 90% of its output. "
    + "A battery has two, one for what it sells and one for what it draws to charge, and is ranked by the first.",
    { unit: { type: "string", description: "Optional: AEMO's unit code, for example DARLSF1." }, station: { type: "string", description: "Optional: part of a station's name, for example Darlington Point." },
      region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic, several separated by commas, or all or nem (the default)." }, fuel: { type: "string", description: "Optional: only this fuel: coal (or black coal, brown coal), gas, hydro, wind, solar, battery or other." },
      year: { type: "string", description: "Optional: the financial year, such as 2026-27. Defaults to the current one." },
      sort: { type: "string", enum: ["lowest", "highest", "biggest_fall", "biggest_rise"], description: "Optional: how to rank them. Defaults to lowest." }, limit: { type: "integer", description: `Optional: how many units to give, up to ${ROWS}. Defaults to ${ROWS}, or ${NAMED} for a station's name.` } },
    [], async (env, args, seen, now) => {
      const doc = await read(env, "losses/factors.json", seen);
      if (!doc) throw new AskError("The loss factors aren't on hand right now.");
      const today = nemToday(now), y0 = +today.slice(0, 4) - (today.slice(5) < "07" ? 1 : 0), year = args.year == null ? yearOf(String(y0)) : yearOf(args.year), before = yearOf(String(+year.slice(0, 4) - 1));
      const regs = places(args.region), st = String(args.station || "").trim().toLowerCase(), un = String(args.unit || "").trim().toUpperCase(), fuel = args.fuel != null && String(args.fuel).trim() ? fuelOf(args.fuel) : null;
      const mine = Object.entries(doc.units).filter(([u, x]) => (!un || u === un) && (!st || String(x.station || "").toLowerCase().includes(st)) && regs.includes(x.region) && (!fuel || FUELS[fuel].includes(x.fuel)));
      if (!mine.length) throw new AskError(un || st ? `No unit "${args.unit || args.station}" in AEMO's registration${args.region || fuel ? " with that region and fuel" : ""}. Use search to find it.` : `No ${fuel} units in ${regs.map((r) => REGIONS[r]).join(", ")}.`);
      // A year's factors: s for what it sells, c for what it draws where that differs. A file without columns has only the second for a battery.
      const of = (x, y) => { const v = x.years[y]; return !v ? null : !doc.columns && x.type === "BIDIRECTIONAL" ? { s: null, d: v[1], c: v[0], two: true } : { s: v[0], d: v[1], c: v[2] ?? v[0], two: v.length > 2 }; };
      const less = (a, b) => (a == null || b == null ? null : r4(a - b));
      const said = (s, c, two) => (two ? { mlf_selling: r4(s), mlf_charging: r4(c) } : { mlf: r4(s) });
      const row = ([u, x], every) => {
        const a = of(x, year), b = of(x, before), changed = Object.entries(x.changed || {}).filter(([y]) => every || y === year);
        return { unit: u, station: x.station, region: REGIONS[x.region], fuel: COMMON[x.fuel] || x.fuel, capacity_mw: x.capacity_mw,
          ...(a && a.two ? { mlf_selling: r4(a.s), mlf_charging: r4(a.c), dlf: r4(a.d), mlf_selling_year_before: b ? r4(b.s) : null, mlf_charging_year_before: b ? r4(b.c) : null, mlf_selling_change: b ? less(a.s, b.s) : null, mlf_charging_change: b ? less(a.c, b.c) : null }
            : { mlf: a ? r4(a.s) : null, dlf: a ? r4(a.d) : null, mlf_year_before: b ? r4(b.s) : null, mlf_change: a && b ? less(a.s, b.s) : null }),
          ...(every ? { every_year: Object.fromEntries(Object.keys(x.years).map((y) => { const v = of(x, y); return [y, v.two ? said(v.s, v.c, true) : r4(v.s)]; })) } : {}),
          ...(changed.length ? { changed_during_year: Object.fromEntries(changed.map(([y, list]) => [y, list.map(([from, s, c]) => ({ from, ...said(s, c, c !== undefined) }))])) } : {}) };
      };
      const defs = { mlf: "marginal loss factor: the transmission one, from AEMO's registration of the unit. For a load, what its use is multiplied by", mlf_selling: "where AEMO gives a unit two, as for batteries: the marginal loss factor for what it sells", mlf_charging: "the one for what it draws to charge",
        dlf: "distribution loss factor", mlf_year_before: "the same for the financial year before", mlf_selling_year_before: "the same for the financial year before", mlf_charging_year_before: "the same for the financial year before",
        mlf_change: "this year's less last year's", mlf_selling_change: "this year's less last year's", mlf_charging_change: "this year's less last year's", capacity_mw: "registered capacity, MW",
        year: "the financial year, July to June. AEMO can change a factor during a year: a year's is the last that applied in it (for this year, the one in force now), so a change is from where last year's ended up",
        changed_during_year: "years when AEMO changed it part way through: each factor and the day it began", units_found: "how many units matched", listed: "how many of them are here: the list is cut short, and limit gives more, up to " + ROWS };
      const cut = (list, n) => (list.length > n ? { listed: n } : {});
      const change = /^biggest/.test(args.sort || ""), down = ["highest", "biggest_rise"].includes(args.sort);
      const key = ([, x]) => { const a = of(x, year), b = of(x, before); return !a || a.s == null ? null : change ? (b ? less(a.s, b.s) : null) : a.s; };
      const ranked = (list) => list.map((e) => [key(e), e]).filter(([k]) => k != null).sort(([a, p], [b, q]) => (down ? b - a : a - b) || (p[0] < q[0] ? -1 : 1)).map(([, e]) => e);
      if (un || st) {
        const order = args.sort ? ranked(mine) : [], all = [...order, ...mine.filter((e) => !order.includes(e))], n = args.limit || NAMED;
        return { answer: { year, units_found: all.length, ...cut(all, n), units: all.slice(0, n).map((e) => row(e, true)) }, definitions: { ...defs, every_year: "the marginal loss factor for each financial year on hand" }, note: NOTE, page: SITE_URL };
      }
      // Ranked: what sells power. Loads, demand response, AEMO's reserve trader and its dummy units, most of them set at exactly 1, aren't.
      const held = mine.filter(([, x]) => x.years[year]), sells = held.filter(([u, x]) => x.type !== "LOAD" && !/^(?:DG|RT)_/.test(u)), known = sells.map(([, x]) => of(x, year).s).filter((v) => v != null);
      if (!held.length) throw new AskError(`No loss factors on hand for ${year}: the newest year is ${doc.newest_year}.`);
      if (!known.length) throw new AskError(sells.length ? "Those units' factors for what they sell aren't on hand right now: give a unit for the one it draws at." : "Only loads match, which aren't ranked: give a unit or station for theirs.");
      const list = ranked(sells), n = args.limit || ROWS;
      return { answer: { year, regions: regs.map((r) => REGIONS[r]), ...(fuel ? { fuel } : {}), units_found: list.length, ...cut(list, n), average_mlf: r4(known.reduce((a, v) => a + v, 0) / known.length), ...(sells.length > known.length ? { factor_not_on_hand: sells.length - known.length } : {}), ...(held.length > sells.length ? { loads_and_dummies_left_out: held.length - sells.length } : {}), sorted_by: args.sort || "lowest", units: list.slice(0, n).map((e) => row(e, false)) },
        definitions: { ...defs, units_found: `units that sell power, with a factor for the year${change ? " and the one before" : ""}`, average_mlf: "the plain average of every such unit's factor for the year, not weighted by size: a battery's is the one for selling",
          factor_not_on_hand: "units that sell power whose factor for it isn't on hand: not ranked, or in the average", loads_and_dummies_left_out: "units with a factor that aren't ranked or in the average: pumps and other loads, demand response, AEMO's reserve trader and its dummy units, most of them set at exactly 1. Give a unit or station for theirs", sorted_by: "how they are ranked: a battery by the one for selling" }, note: NOTE, page: SITE_URL };
    });
}
