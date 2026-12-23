// Emissions of the power each state used, imports counted: one tool of the MCP server (see index.js).
// Worked out from files already published: emissions/ (tonnes and MW sent out by state) and link/ (flows between states), and
// their yearly summaries for daily and monthly rows.
const FIRST_DAY = "2010-12-01", PER_DAY = 288;
export const ROWS_PER_PAGE = 240;    // daily or monthly rows a page holds (about 50 KB)
export const MONTHS_PER_PAGE = 24;   // so a page reads at most three years of files: five states and every interconnector for each
export const WHOLE_YEARS = 3;        // calendar years a whole period is added up over, for the same reason
const NOTE = "These are estimates worked out from AEMO's records. They say nothing about why.";
const ESTIMATE = "These are estimates, not measurements: each power station's output times AEMO's registered emission factor for it, followed from state to state with the power that flowed between them.";
const METHOD = "an estimate: a state's supply is what its own power stations sent out plus what flowed in from other states, and all of it, used in the state or sent on, carries the average "
  + "emissions per MWh of that mix (worked out for the five states together, because power can pass through one state to another). The five states' emissions of power used add up to "
  + "the total from all power stations. Output and emissions are the emissions tool's, and flows are AEMO's dispatch targets for each interconnector. Rooftop solar isn't counted. Power that charges "
  + "a battery counts as used when it charges, so what batteries give back isn't counted again; pumped hydro's output counts as hydro, with no emissions. Power lost along the lines is ignored. "
  + "Where a state sent out more than its power stations and imports supplied, the rest is taken as from rooftop solar or batteries, with no emissions";
const FROM_TOTALS = "Daily and monthly figures are worked out from each day's totals, so they differ a little from adding up 5-minute results. In the two whole months compared (June 2025 and November 2026) "
  + "each state's emissions came out within 0.4% in New South Wales, Queensland and Victoria, 1.3% in South Australia and 4.9% in Tasmania. A single day can differ by more (up to about a quarter in South Australia). "
  + "The 5min detail gives each day's total from its 5-minute results.";
const COLUMNS = ["interval_ending", "used_t_an_hour", "from_imports_t_an_hour", "used_mw", "used_intensity", "made_intensity"];

// All the states at once. made[i]: tonnes from state i's own power stations; sent[i]: the MWh they sent out; flows[i][j]: the
// MWh that went from state i to state j. Each state's mix has one figure of tonnes per MWh, x[i]:
//   x[i] * supply[i] = made[i] + the sum over j of flows[j][i] * x[j]
// one equation a state, solved together. Returns each state's tonnes and MWh used, and the tonnes of those that came with imports.
export function usedByState(made, sent, flows) {
  const n = made.length, out = Array(n).fill(0), into = Array(n).fill(0), supply = [], rows = [], x = [], used = [];
  for (let i = 0; i < n; i++) for (let k = 0; k < n; k++) { out[i] += flows[i][k]; into[k] += flows[i][k]; }
  for (let i = 0; i < n; i++) {
    supply.push(Math.max(sent[i] + into[i], out[i]));   // more sent on than supplied: the rest is rooftop solar or batteries
    const row = [];
    for (let k = 0; k < n; k++) row.push((i === k ? supply[i] : 0) - flows[k][i]);
    row.push(made[i]);
    rows.push(row);
  }
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(rows[r][c]) > Math.abs(rows[p][c])) p = r;
    const top = rows[p];
    rows[p] = rows[c]; rows[c] = top;
    if (Math.abs(top[c]) < 1e-9) continue;   // a state with no supply at all
    for (let r = 0; r < n; r++) if (r !== c && rows[r][c]) { const k = rows[r][c] / top[c]; for (let m = c; m <= n; m++) rows[r][m] -= k * top[m]; }
  }
  for (let i = 0; i < n; i++) x.push(Math.abs(rows[i][i]) < 1e-9 ? 0 : rows[i][n] / rows[i][i]);
  for (let i = 0; i < n; i++) {
    const mwh = supply[i] - out[i];
    let brought = 0;
    for (let k = 0; k < n; k++) brought += flows[k][i] * x[k];
    used.push({ tonnes: x[i] * mwh, imported: supply[i] > 0 ? (mwh / supply[i]) * brought : 0, mwh });
  }
  return used;
}

export default function add(kit) {
  const { tool, CHECK, AskError, read, REGIONS, RID, SITE_URL, PAGE_DEFS, regionList, checkPage, r1, r3, sum, ending, monthsFrom, dayOrMonth, periodDays } = kit;
  const STATES = Object.keys(REGIONS), whole = (v) => Math.round(v) || 0, per = (t, mwh) => (mwh > 0 ? r3(t / mwh) : null);
  CHECK.emissions_of_power_used = (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); };

  // The interconnectors that had begun by a day. One of those with no figures leaves the day (or interval) with no answer.
  const linksOn = (links, d) => links.filter((l) => l.first <= d);
  // The flows between states: each(name) gives an interconnector's [energy to its second state, energy back], or null. Two
  // interconnectors between the same two states are added up.
  const between = (links, each) => {
    const f = STATES.map(() => STATES.map(() => 0));
    for (const l of links) {
      const v = each(l.name);
      if (!v || v[0] == null || v[1] == null) return null;
      f[l.a][l.b] += v[0]; f[l.b][l.a] += v[1];
    }
    return f;
  };
  // Days or intervals added up as one row's figures: x.u is the power used, x.t and x.mwh what the power stations made.
  const figures = (list, nem) => {
    const u = sum(list.map((x) => x.u.tonnes)), used = sum(list.map((x) => x.u.mwh)), t = sum(list.map((x) => x.t)), mwh = sum(list.map((x) => x.mwh));
    return { used: { emissions_t: whole(u), from_imports_t: nem ? 0 : whole(sum(list.map((x) => x.u.imported))), mwh: whole(used), intensity: per(u, used) },
      made: { emissions_t: whole(t), mwh: whole(mwh), intensity: per(t, mwh) } };
  };
  const FIGURE_DEFS = {
    used: "the power used in the state: what its power stations sent out plus what came in from other states, less what went out to them",
    made: "the power the state's own power stations sent out, for comparison: the emissions tool's figures",
    emissions_t: "tonnes of CO2-e", from_imports_t: "of the emissions of the power used, the tonnes that came in with power from other states (0 for the NEM, whose states trade only with each other)",
    mwh: "energy, MWh", intensity: "tonnes of CO2-e per MWh: emissions_t over mwh; null when there was no energy",
  };

  tool("emissions_of_power_used", "Estimated emissions of the power each state used",
    "Estimated emissions of the power each state used, counting the power it brought in from other states and leaving out what it sent away, so states can be compared by "
    + "the power they use as well as the power they make. One state, several or all five (the default), over any period from December 2010. Full detail by default: a row for every "
    + "5-minute interval with tonnes of CO2-e an hour, how much of that came with imports, the MW used, and tonnes per MWh used beside tonnes per MWh made, with each day's total, "
    + "one day a page (two days when one or two states are asked), and the page to ask for next. detail: daily or monthly gives the same for each day or month and state (and the whole NEM "
    + "when all five are asked), with each state's whole period when it spans up to three calendar years. For emissions by fuel from the power stations inside a state, use emissions.",
    { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
      from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
      to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
      detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
      page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
    ["from"], async (env, args, seen) => {
      const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), at = regs.map((r) => STATES.indexOf(r)), page = args.page || 1, detail = args.detail || "5min";
      const { from, to, newest, dates } = await periodDays(env, args, seen, FIRST_DAY);
      const none = () => new AskError(`No emissions figures for ${regs.length === 5 ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: days run from 1 December 2010 to the newest complete day (${newest || "see whats_available"}).`);
      if (!dates.length) throw none();
      const end = dates[dates.length - 1], ix = await read(env, "index.json", seen);
      const links = Object.entries((ix && ix.links) || {}).map(([name, l]) => ({ name, first: l.first, a: STATES.indexOf(RID[l.from]), b: STATES.indexOf(RID[l.to]) })).filter((l) => l.a >= 0 && l.b >= 0);
      if (!links.length) throw new AskError("The list of interconnectors isn't on hand right now.");
      const common = { estimate: ESTIMATE, regions: names, from: dates[0], to: end, detail };
      const defs = { ...PAGE_DEFS, estimate: "what kind of figure these are", method: METHOD, ...FIGURE_DEFS };
      const link = `${SITE_URL}/#${regs[0]}/${end}`;

      if (detail === "5min") {
        const each = regs.length <= 2 ? 2 : 1, pages = Math.ceil(dates.length / each);
        checkPage(page, pages);
        const mine = dates.slice((page - 1) * each, page * each), month = {}, flow = {};
        await Promise.all([
          ...[...new Set(mine.map((d) => d.slice(0, 7)))].flatMap((m) => STATES.map(async (r) => { month[`${r}/${m}`] = await read(env, `emissions/${r}/${m}.json`, seen); })),
          ...mine.flatMap((d) => linksOn(links, d).map(async (l) => { flow[`${l.name}/${d}`] = await read(env, `link/${l.name}/${d}.json`, seen); }))]);
        const days = [], lacking = [];
        for (const d of mine) {
          const files = STATES.map((r) => month[`${r}/${d.slice(0, 7)}`]), start = (+d.slice(8) - 1) * PER_DAY, on = linksOn(links, d);
          const rows = regs.map(() => []), lists = regs.map(() => []);
          for (let i = 0; i < PER_DAY; i++) {
            const sent = files.map((f) => (f ? f.sent_out_mw[start + i] ?? null : null));
            const made = files.map((f) => { const v = f ? [f.coal, f.gas, f.other].map((a) => a[start + i]) : [null]; return v.some((x) => x == null) ? null : sum(v); });
            const flows = between(on, (k) => { const f = flow[`${k}/${d}`], v = f && f.flow ? f.flow[i] : null; return v == null ? null : [Math.max(v, 0), Math.max(-v, 0)]; });
            const used = flows && !sent.includes(null) && !made.includes(null) ? usedByState(made, sent, flows) : null;
            at.forEach((s, k) => {
              const u = used && used[s], own = made[s] == null || sent[s] == null ? null : per(made[s], sent[s]);
              rows[k].push(u ? [ending(i), r1(u.tonnes), r1(u.imported), whole(u.mwh), per(u.tonnes, u.mwh), own] : [ending(i), null, null, null, null, own]);
              if (u) lists[k].push({ u: { tonnes: u.tonnes / 12, imported: u.imported / 12, mwh: u.mwh / 12 }, t: made[s] / 12, mwh: sent[s] / 12 });
            });
          }
          if (!lists[0].length) { lacking.push(d); continue; }
          regs.forEach((r, k) => days.push({ date: d, region: REGIONS[r], ...(lists[k].length < PER_DAY ? { intervals_with_figures: lists[k].length } : {}), day_total: figures(lists[k]), intervals: rows[k] }));
        }
        return {
          answer: { ...common, page, pages, next_page: page < pages ? page + 1 : null, interval_columns: COLUMNS, days, ...(lacking.length ? { days_without_figures: lacking } : {}) },
          definitions: { ...defs, days: "this page's day for each state asked (two days when one or two states are asked), by date then state",
            interval_columns: "what each place in a row of intervals holds", intervals: "every 5-minute interval, a row each, in the order of interval_columns; null where AEMO's records lack output or a flow",
            interval_ending: "the time the 5 minutes ends", used_t_an_hour: "emissions of the power used in the state, tonnes of CO2-e an hour (over 12 for the tonnes in the 5 minutes)",
            from_imports_t_an_hour: "of that, what came in with power from other states, tonnes an hour", used_mw: "the power used in the state, MW", used_intensity: "tonnes of CO2-e per MWh used; null when no power was used",
            made_intensity: "tonnes of CO2-e per MWh sent out by the state's own power stations, as in the emissions tool", day_total: "the day's 5-minute results added up",
            intervals_with_figures: "given where some of the day's 288 intervals have no figures: how many do, which is what day_total counts", days_without_figures: "days on this page with no figures on hand" },
          note: NOTE, page: link,
        };
      }

      // Daily or monthly rows: each day is worked out from its totals in the yearly files.
      const byDay = detail === "daily", all = regs.length === 5, sets = regs.length + (all ? 1 : 0);
      const keys = byDay ? dates : monthsFrom(dates[0].slice(0, 7), end.slice(0, 7));
      const each = byDay ? Math.floor(ROWS_PER_PAGE / sets) : MONTHS_PER_PAGE, pages = Math.ceil(keys.length / each);
      checkPage(page, pages);
      const mine = new Set(keys.slice((page - 1) * each, page * each)), key = (d) => (byDay ? d : d.slice(0, 7));
      const yearsOf = (list) => [...new Set(list.map((d) => d.slice(0, 4)))], withWhole = yearsOf(dates).length <= WHOLE_YEARS;
      const wanted = withWhole ? dates : dates.filter((d) => mine.has(key(d))), docs = {};
      await Promise.all(yearsOf(wanted).flatMap((y) => [...STATES.map((r) => `emissions/${r}/${y}`), ...linksOn(links, `${y}-12-31`).map((l) => `link/${l.name}/${y}`)])
        .map(async (k) => { const doc = await read(env, `summary/${k}.json`, seen); if (doc && doc.dates) docs[k] = { doc, place: new Map(doc.dates.map((d, i) => [d, i])) }; }));
      const on = (k, d) => { const f = docs[`${k}/${d.slice(0, 4)}`], i = f ? f.place.get(d) : undefined; return i === undefined || !f.doc.intervals[i] ? null : [f.doc, i, f.doc.intervals[i]]; };
      const solved = [];
      for (const d of wanted) {
        const own = STATES.map((r) => { const f = on(`emissions/${r}`, d); return f && { t: f[0].coal_t[f[1]] + f[0].gas_t[f[1]] + f[0].other_t[f[1]], mwh: f[0].sent_out_mwh[f[1]], n: f[2] }; });
        if (own.includes(null)) continue;
        const n = Math.min(...own.map((x) => x.n));
        // The energy each way, for as much of the day as has output (nearly always all of it).
        const flows = between(linksOn(links, d), (k) => { const f = on(`link/${k}`, d); return f && [f[0].mwh_to[f[1]], f[0].mwh_from[f[1]]].map((v) => (v * n) / f[2]); });
        if (!flows) continue;
        const u = usedByState(own.map((x) => x.t), own.map((x) => x.mwh), flows);
        solved.push({ date: d, short: n < PER_DAY, states: own.map((x, i) => ({ u: u[i], t: x.t, mwh: x.mwh })) });
      }
      const roll = (list, period) => {
        const short = list.filter((x) => x.short).map((x) => x.date), extra = short.length ? { days_lacking_unit_output: short } : {};
        const rows = regs.map((r, k) => ({ period, region: REGIONS[r], days: list.length, ...figures(list.map((x) => x.states[at[k]])), ...extra }));
        return all ? [...rows, { period, region: "the NEM", days: list.length, ...figures(list.flatMap((x) => x.states), true), ...extra }] : rows;
      };
      const groups = new Map();
      solved.forEach((x) => { const k = key(x.date); if (mine.has(k)) { if (!groups.has(k)) groups.set(k, []); groups.get(k).push(x); } });
      const rows = [...groups].flatMap(([k, list]) => roll(list, k));
      if (!rows.length && pages === 1) throw none();
      return {
        answer: { ...common, page, pages, next_page: page < pages ? page + 1 : null, worked_out_from: FROM_TOTALS,
          whole_period: withWhole && solved.length ? roll(solved, "whole period") : null,
          ...(withWhole ? {} : { whole_period_note: `The whole period isn't added up over more than ${WHOLE_YEARS} calendar years in one answer: add up the rows, or ask for fewer years.` }),
          rows_by: byDay ? "day" : "month", rows },
        definitions: { ...defs, worked_out_from: "how daily and monthly figures compare with the 5-minute ones", period: "the day or month the row covers (whole period for the whole answer's total)",
          region: "the state, or the NEM: the five added up", days: "days with figures in the row", days_lacking_unit_output: "days when AEMO's own records lack output for some intervals: the row counts the part of the day it has",
          whole_period: "each state's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and state on this page, by date then state",
          whole_period_note: "why the whole period isn't added up in this answer" },
        note: NOTE, page: link,
      };
    });
}
