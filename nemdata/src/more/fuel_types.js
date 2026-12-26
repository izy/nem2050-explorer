// Output with coal split into black and brown, gas by the kind of plant, and diesel and kerosene: one tool of the MCP server (see
// index.js). The fuels come from the same files as fuel_mix, so they add up to the same totals. Which gas or liquid fuel unit made
// it comes from the units' own dispatch targets: the monthly statistics, the units' month files, or the day's bid stack.
export const DAYS_PER_PAGE = 1;    // region-days of 5-minute rows a page holds (288 rows)
export const MONTHS_PER_PAGE = 12; // months a page of monthly rows holds (a statistics file each)
const FIRST_DAY = "2010-11-01", PER_DAY = 288;
// Every coal station AEMO has registered in New South Wales and Queensland burns black coal; in Victoria and South Australia, brown
// coal (CO2E_ENERGY_SOURCE in AEMO's registration tables, the same split as scripts/display/record.py).
const COAL = { nsw: "black_coal", qld: "black_coal", vic: "brown_coal", sa: "brown_coal", tas: null };
// Each gas unit's kind of plant, as in data/display/gas-technology.csv (AEMO's NEM Registration and Exemption List). The last units of
// a line, after the bar, closed or were registered again before the lists on hand: they take the type AEMO lists for their station.
const GAS = {
  gas_combined_cycle: "BARCALDN CPSA DDPS1 OSB-AG PPCCGT SITHE01 SWAN_E TALWA1 TVCC201 YARWUN_1",
  gas_open_cycle: "AGLHAL AGLSOM BBTHREE1 BBTHREE2 BBTHREE3 BDL01 BDL02 BOLIVPS1 BRAEMAR1 BRAEMAR2 BRAEMAR3 BRAEMAR5 BRAEMAR6 BRAEMAR7 CG1 CG2 CG3 CG4 DRYCGT1 DRYCGT2 DRYCGT3 "
    + "HUNTER1 HUNTER2 JLA01 JLA02 JLA03 JLA04 JLB01 JLB02 JLB03 LADBROK1 LADBROK2 LNGS1 LNGS2 LONGFORD MINTARO MORTLK11 MORTLK12 OAKEY1 OAKEY2 QPS1 QPS2 QPS3 QPS4 QPS5 ROMA_7 ROMA_8 "
    + "SHOAL1 TALWB1 TVPP104 URANQ11 URANQ12 URANQ13 URANQ14 VPGS1 VPGS2 VPGS3 VPGS4 VPGS5 VPGS6 YABULU YABULU2 | LAVNORTH VPGS",
  gas_steam: "NPS TORRB1 TORRB2 TORRB3 TORRB4 | TORRA1 TORRA2 TORRA3 TORRA4",
  gas_engine: "APPIN BARKIPS1 BBASEHOS GERMCRK GLENNCRK GROSV1 GROSV2 MBAHNTH MORANBAH OAKY2 OAKYCREK TAHMOOR1 TGNSS1 TOWER WILGAPK WILGB01",
};
export const GAS_TYPE = Object.fromEntries(Object.entries(GAS).flatMap(([k, v]) => v.split(/[ |]+/).map((u) => [u, k])));
const GAS_TYPES = Object.keys(GAS), LIQUID = ["diesel", "kerosene"], TYPES = [...GAS_TYPES, ...LIQUID];
// A unit's type, or null for one this tool doesn't split out: gas by its plant, liquid fuel by AEMO's words for the unit.
export function typeOf(duid, fuel, detail) {
  if (fuel === "gas") return GAS_TYPE[duid] || null;
  const m = fuel === "other" && /^liquid fuel \((diesel|kerosene)\)/.exec(detail || "");
  return m ? m[1] : null;
}

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, SITE_URL, PAGE_DEFS, regionList, periodDays, yearlyRows, checkPage, monthsFrom, dayRows, dayOrMonth, fuelDetails,
    r1, sum, sumOrNull, addDays, daysBetween, lastOfMonth, nextMonth, ending, isRebuilt, noRoof, roofNotes, withRoof, roofFirst } = kit;
  const FUELS = ["black_coal", "brown_coal", "gas", "hydro", "wind", "solar", "battery", "other", "rooftop"];

  CHECK.fuel_types = (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); };

  // Coal under the state's own kind; the other kind is a true zero there.
  const splitCoal = (reg, coal) => ({ black_coal: coal == null ? null : COAL[reg] === "black_coal" ? coal : 0, brown_coal: coal == null ? null : COAL[reg] === "brown_coal" ? coal : 0 });
  // One day of a yearly summary file, or null where it has no output (as fuel_mix leaves it out).
  function dayOf(doc, i) {
    const m = doc.mwh || {}, at = (k) => (m[k] ? m[k][i] : null), n = doc.intervals ? doc.intervals[i] : null, out = doc.output_intervals ? doc.output_intervals[i] : null;
    const mwh = { ...splitCoal(RID[doc.region], at("coal")), ...Object.fromEntries(FUELS.slice(2).map((k) => [k, at(k)])) };
    return FUELS.every((k) => mwh[k] == null) ? null : { date: doc.dates[i], mwh, lacking: out == null || (n && out < n) };
  }
  function roll(list, label, regionName) {
    const energy = Object.fromEntries(FUELS.map((k) => [k, sumOrNull(list.map((x) => x.mwh[k]))])), all = sum(Object.values(energy));
    const lacking = [...new Set(list.filter((x) => x.lacking).map((x) => x.date))];
    return { period: label, region: regionName, days: new Set(list.map((x) => x.date)).size, energy_mwh: energy,
      share_of_generation_pct: Object.fromEntries(FUELS.map((k) => [k, all && energy[k] != null ? r1((100 * energy[k]) / all) : null])), ...(lacking.length ? { days_lacking_unit_output: lacking } : {}), ...noRoof(list) };
  }
  // The split of a row's gas and liquid fuel, with the gas it leaves over.
  const withTypes = (row, t) => ({ ...row, by_type_mwh: t ? { ...Object.fromEntries(GAS_TYPES.map((k) => [k, r1(t[k])])), gas_not_by_type: row.energy_mwh.gas == null ? null : r1(row.energy_mwh.gas - sum(GAS_TYPES.map((k) => t[k]))),
    ...Object.fromEntries(LIQUID.map((k) => [k, r1(t[k])])) } : null });
  const none0 = () => Object.fromEntries(TYPES.map((k) => [k, 0]));

  tool("fuel_types", "Output by type of coal, gas and liquid fuel",
    "Output by fuel with black coal and brown coal apart, gas split into combined cycle, open cycle, steam and engines, and diesel and kerosene shown on their "
    + "own, for one region, several or all five (the default). The fuels add up to fuel_mix's totals for the same period. Every 5-minute interval by "
    + "default, one region-day a page; detail: daily (a region's month a page) or monthly (12 months a page, with the whole NEM when all five are asked) "
    + "gives energy and shares. New South Wales and Queensland burn black coal; Victoria, and South Australia until 2016, brown coal. For price, demand and "
    + "charging beside the fuels, use fuel_mix. Days from November 2010 to the newest complete day.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen) => {
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "5min", all = regs.length === 5;
      const { from, to, newest, dates } = await periodDays(env, args, seen, FIRST_DAY);
      const none = () => new AskError(`No output figures for ${all ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: days run from 1 November 2010 to the newest complete day (${newest || "see whats_available"}).`);
      if (!dates.length) throw none();
      const last = dates[dates.length - 1], head = { regions: names, from: dates[0], to: last, detail }, notes = [];
      const said = { ...PAGE_DEFS,
        black_coal: "New South Wales and Queensland's coal stations, all black coal in AEMO's registration", brown_coal: "Victoria's coal stations, and South Australia's until the last closed in 2016, all brown coal in AEMO's registration",
        gas: "every gas unit, whatever its type (coal seam and coal mine gas included)", other: "everything else: bioenergy, diesel and kerosene, and Redbank in New South Wales (closed 2015), whose fuel AEMO lists as other solid fossil fuels, not coal",
        gas_combined_cycle: "gas turbines whose exhaust heat also drives a steam turbine", gas_open_cycle: "gas turbines on their own, mostly peaking plants", gas_steam: "gas burned in a boiler to drive a steam turbine", gas_engine: "gas-fired engines",
        diesel: "units AEMO lists as burning diesel, already counted in other. Units too small to bid are in other only, and gas plants that can also burn diesel are counted as gas", kerosene: "units AEMO lists as burning kerosene, already counted in other",
        notes: "gaps in the split by type" };
      const how = "Each fuel is AEMO's measured output, added up as fuel_mix adds it. The split of gas, and diesel and kerosene, come from the dispatch targets of the units that bid, by the type AEMO's registration list gives each (a closed "
        + "unit not on the list takes its station's), so they can differ a little from measured output.";
      const link = `${SITE_URL}/#${regs[0]}/${last}`;

      if (detail === "5min") {
        const items = dates.flatMap((d) => regs.map((r) => [d, r])), pages = Math.ceil(items.length / DAYS_PER_PAGE);
        checkPage(page, pages);
        const [date, reg] = items[page - 1];
        const [day, before, on, details] = await Promise.all([read(env, `day/${reg}/${date}.json`, seen), read(env, `bids/stack/${reg}/${addDays(date, -1)}.json`, seen), read(env, `bids/stack/${reg}/${date}.json`, seen), fuelDetails(env, seen)]);
        const columns = ["interval_ending", ...FUELS, ...TYPES];
        if (!day || !day.output) return { answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, days: [], days_without_figures: [`${date} ${REGIONS[reg]}`] }, definitions: { ...said, days_without_figures: "region-days on this page with no figures on hand (AEMO's own records lack them)" }, method: how, page: link };
        // Output is read at the start of each interval: the dispatch target for that moment is the interval before's.
        const targets = (doc) => { const t = {}; for (const u of (doc && doc.units) || []) { const k = typeOf(u.unit, u.fuel, u.fuel_detail || details[u.unit]); if (k) (t[k] = t[k] || []).push(u.target); } return t; };
        const [t0, t1] = [targets(before), targets(on)];
        const typeAt = (k, i) => { const doc = i ? on : before, j = i ? i - 1 : PER_DAY - 1; if (!doc || !doc.units.some((u) => u.target[j] != null)) return null; return r1(sum(((i ? t1 : t0)[k] || []).map((x) => Math.max(0, x[j] || 0)))); };
        if (!on) notes.push(`No dispatch targets on hand for ${REGIONS[reg]} on ${date}, so gas isn't split and diesel and kerosene aren't given.`);
        const intervals = dayRows(day, PER_DAY).map((x, i) => { const c = splitCoal(reg, x.coal); return [x.interval_ending, c.black_coal, c.brown_coal, ...FUELS.slice(2).map((k) => x[k] ?? null), ...TYPES.map((k) => typeAt(k, i))]; });
        return {
          answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, columns, days: [{ date, region: REGIONS[reg], intervals }], ...(notes.length ? { notes } : {}) },
          definitions: { ...said, columns: "what each value of an interval is, in order: MW, from black_coal to rooftop as measured (these add up to the region's generation), then the split of gas, and diesel and kerosene, which are already counted in gas and other",
            days: "this page's region-day (a page holds one: the whole answer runs by date, then region)",
            intervals: "every 5-minute interval, a row each, named by its end; output is AEMO's reading at the start of the interval, and the split by type is the dispatch targets for the same moment. Null where AEMO's records have no figure",
            rooftop: "AEMO's rooftop solar estimate, made for each half-hour, so the same in each 5 minutes of its half-hour" },
          method: how, page: `${SITE_URL}/#${reg}/${date}`,
        };
      }

      const rowDefs = { ...said, period: "the day or month the row covers (whole period for the whole answer's total)", region: "the region, or the NEM: the five regions added up", days: "days with figures in the row",
        energy_mwh: "energy over the row by fuel, MWh, as measured: these add up to the row's generation; rooftop is AEMO's rooftop solar estimate, null where AEMO has none",
        share_of_generation_pct: "each one's share of the row's generation (the fuels and rooftop solar), %. The shares leave rooftop solar out for days without it (days_without_rooftop_solar)", shares_leave_out: "what the row's shares don't count: say so with any share quoted from it", days_without_rooftop_solar: "days in the row with no rooftop solar figure in the daily totals: the shares leave it out for those days, so the others read higher than they were",
        by_type_mwh: "energy by type, MWh, from dispatch targets: the split of gas, then diesel and kerosene, which are already counted in energy_mwh's gas and other"
          + (detail === "monthly" ? "; null for a month that isn't over or is only partly asked for (use detail: daily)" : ""),
        gas_not_by_type: "measured gas less the types: units that don't bid (mostly engines burning coal mine gas in New South Wales and Queensland, and a cogeneration plant in New South Wales). A small figure either side of zero is only the difference "
          + "between measured output and dispatch targets",
        days_lacking_unit_output: "days when AEMO's own records lack unit output for some intervals: each fuel counts the intervals it has", rows: "a row for each day or month and region on this page, by date then region",
        whole_period: "each region's figures over the whole period asked (the same on every page)", whole_period_note: "why the whole period isn't added up in this answer" };

      if (detail === "daily") {
        // A region's month a page: its summary file, and a file for each gas and liquid fuel unit that bid in the month (at most about 30).
        const items = monthsFrom(dates[0].slice(0, 7), last.slice(0, 7)).flatMap((m) => regs.map((r) => [m, r]));
        checkPage(page, items.length);
        const [m, reg] = items[page - 1], mine = dates.filter((d) => d.slice(0, 7) === m);
        const [doc, list] = await Promise.all([read(env, `summary/${reg}/${m.slice(0, 4)}.json`, seen).then((d) => withRoof(env, reg, d, mine[0], mine[mine.length - 1], seen)), read(env, "bids/units.json", seen)]);
        const units = Object.entries((list && list.units) || {}).map(([slug, u]) => ({ slug, ...u, kind: typeOf(u.duid, u.fuel, u.fuel_detail) }))
          .filter((u) => u.kind && RID[u.region] === reg && u.first <= m && m <= u.last && !(u.missing || []).includes(m));
        const files = await Promise.all(units.map((u) => read(env, `bids/unit/${u.slug}/${m}.json`, seen)));
        const missing = units.filter((u, k) => !files[k]).map((u) => u.duid);
        if (missing.length) notes.push(`No dispatch targets on hand in ${m} for ${missing.join(", ")}: the split by type leaves them out.`);
        const rows = !doc || !doc.dates ? [] : doc.dates.flatMap((d, i) => {
          const x = mine.includes(d) ? dayOf(doc, i) : null;
          if (!x) return [];
          const t = none0();
          files.forEach((f, k) => { if (!f) return; const at = daysBetween(f.first_day, d) * PER_DAY; t[units[k].kind] += sum(f.target.slice(at, at + PER_DAY).map((v) => (v > 0 ? v : 0))) / 12; });
          return [withTypes(roll([x], d, REGIONS[reg]), units.length && missing.length === units.length ? null : t)];
        });
        if (!rows.length && items.length === 1) throw none();
        notes.push(...roofFirst([doc]), ...roofNotes(rows));
        return { answer: { ...head, page, pages: items.length, next_page: page < items.length ? page + 1 : null, rows_by: "day", month_on_page: m, region_on_page: REGIONS[reg], rows, ...(notes.length ? { notes } : {}) },
          definitions: { ...rowDefs, month_on_page: "the month this page covers (a page holds one region's month: by month, then region)", region_on_page: "the region this page covers" }, method: how, page: `${SITE_URL}/#${reg}/${mine[mine.length - 1]}` };
      }

      const y = await yearlyRows(env, seen, { regs, dates, byDay: false, page, rowsPerPage: MONTHS_PER_PAGE * (regs.length + (all ? 1 : 0)), file: (r, v) => `summary/${r}/${v}.json`, dayOf, roll, fill: (r, doc, a, b) => withRoof(env, r, doc, a, b, seen) });
      if (!y.rows.length && y.pages === 1) throw none();
      // The split, from each whole month's statistics: every unit's energy dispatched.
      const months = [...new Set(y.rows.map((x) => x.period))].filter((m) => `${m}-01` >= dates[0] && lastOfMonth(m) <= last), split = {};
      await Promise.all(months.map(async (m) => {
        const s = await read(env, `bids/stats/${m}.json`, seen);
        if (!s || !(s.dispatch_to >= `${nextMonth(m)}-01`)) return;
        const by = Object.fromEntries(regs.map((r) => [REGIONS[r], none0()])), nem = none0();
        for (const u of s.units) { const k = typeOf(u.duid, u.fuel, u.fuel_detail), t = by[REGIONS[RID[u.region]]]; if (k && t) { t[k] += u.energy_mwh || 0; nem[k] += u.energy_mwh || 0; } }
        split[m] = { ...by, ...(all ? { "the NEM": nem } : {}) };
      }));
      const lacking = [...new Set(y.rows.map((x) => x.period))].filter((m) => !split[m]);
      if (lacking.length) notes.push(`${lacking.join(", ")}: no split by type, which needs a whole month's figures. detail: daily gives it day by day.`);
      notes.push(...roofFirst(y.docs), ...roofNotes(y.rows, y.whole));
      const rows = y.rows.map((x) => withTypes(x, split[x.period] && split[x.period][x.region]));
      const whole = y.whole && y.whole.map((x) => {
        const of = y.pages === 1 ? rows.filter((r) => r.region === x.region) : [];
        const t = none0(); of.forEach((r) => { if (r.by_type_mwh) TYPES.forEach((k) => { t[k] += r.by_type_mwh[k]; }); });
        return of.length && of.every((r) => r.by_type_mwh) ? withTypes(x, t) : x;
      });
      return { answer: { ...head, page, pages: y.pages, next_page: page < y.pages ? page + 1 : null, whole_period: whole, ...(y.note ? { whole_period_note: y.note } : {}), rows_by: "month", rows, ...(notes.length ? { notes } : {}) },
        definitions: rowDefs, method: how, page: link };
    });
}
