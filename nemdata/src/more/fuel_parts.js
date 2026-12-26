// What fuel_mix's figures leave together and AEMO's readings of each unit tell apart: pumped hydro from other hydro, pumping
// from batteries charging, and bioenergy and liquid fuel from the rest of "other". For the pictures on X (src/botchart.js), which
// show each on its own; not one of the server's tools (mcp.js, INSIDE). It takes fuel_mix's place, days and detail, reads the files
// unit_output does, and gives only the parts: fuel_mix's figure less its parts is what is left.
const FIRST_DAY = "2010-11-01", PER_DAY = 288;
// Stations AEMO's NEM Generation Information lists as pumped hydro: Shoalhaven, Wivenhoe and Kidston. Tumut 3 is listed as a dam: it can
// pump, but much of what it generates is from water it didn't pump, so its output stays with other hydro. Its pumps are counted.
const PUMPED = "SHGEN W/HOE#1 W/HOE#2 KIDSPHG1 KIDSPHG2";
// Units in "other" that burn bagasse, landfill gas and the like, and diesel or kerosene (data/display/other-units.csv).
const BIOENERGY = "AGLNOW1 AGLSITA1 AWABAREF BOLIVAR1 BPLANDF1 BROADMDW BROOKLYN BWTR1 CBWWBG1 CLAYTON CONDONG1 CORIO1 EASTCRK EASTCRK2 EDLRGNRD GRANGEAV "
  + "HALAMRD1 HIGHBRY1 ICSM INVICTA JACKSGUL KINCUM1 LUCAS2S2 LUCASHGT MLLFGEF1 MORNW MUGGALG1 MUGGALG2 PEDLER1 PIONEER PMATTAEP RACOMIL1 REMOUNT "
  + "ROCHEDAL RPCG SHEP1 STAPYLTON1 SUNCOAST SVALE1 TABMILL2 TATURA01 TEATREE1 TERALBA TITREE TULLYSM1 VICMILL1 WDLNGN01 WHIT1 WINGF1_1 WINGF2_1 "
  + "WOLLERT1 WOYWOY1 WYNDW";
const LIQUID = "AMCORGR ANGAS1 ANGAS2 ANGAST1 BANKSPT1 BBDISEL1 BLULAKE1 BOWWDG1 CATAGUN1 CBWWDG1 CBWWDG2 ERGT01 GB01 GEORGTN1 GEORGTN2 HEZ HEZ1 HVGTS "
  + "LONSDALE MACKAYGT MEADOWB2 MSTUART1 MSTUART2 MSTUART3 NINEWIL1 POR01 POR03 PORTLAT1 PTSTAN1 QUERIVE1 SATGN1 SATGS1 SNAPPER1 SNUG1 SNUG2 SNUG3 "
  + "SNUGNL1 STANV1 STANV2 STGEORG1 STHBKTEC TATIARA1 WESTCBT1 WESTILL1";
export const PART_OF = Object.fromEntries([["pumped_hydro", PUMPED], ["biomass", BIOENERGY], ["diesel", LIQUID]].flatMap(([k, v]) => v.split(" ").map((u) => [u, k])));
const PARTS = ["pumped_hydro", "pumping", "biomass", "diesel"], PUMPS_IN = ["nsw", "qld"];
// Every load counted as hydro is a pump.
const partOf = (code, u) => (u.fuel === "hydro" && u.kind === "load" ? "pumping" : ["hydro", "other"].includes(u.fuel) ? PART_OF[code] : null);

export default function add({ inside, read, REGIONS, regionList, newestDay, nemToday, addDays, monthsFrom }) {
  inside("fuel_parts", "fuel_mix", async (env, args, seen) => {
    const regs = regionList(args.region), today = nemToday(seen.now), detail = args.detail || "5min";
    // A day's readings: AEMO's records, or as first published.
    const dayOf = async (r, d) => (d < today ? await read(env, `units/output/${r}/${d}.json`, seen) : null) || read(env, `live/units/${r}/${d}.json`, seen);
    const unitsIn = (doc) => Object.entries(doc.about || {}).flatMap(([code, u]) => (partOf(code, u) && doc.units[code] ? [[partOf(code, u), doc.units[code]]] : []));
    // AEMO's forecast of rooftop solar for a day's 5-minute intervals, for the last part of today, which its estimate comes too late for. Half
    // hours already begun keep the last forecast made for them (src/forecast.js). Null where there is none.
    const forecastOf = async (r, date) => {
      const f = date >= addDays(today, -1) && await read(env, `live/forecast/${r}.json`, seen).catch(() => null), roof = f && f.rooftop_solar;
      if (!roof) return {};
      const first = (Date.parse(`${date}T00:30:00Z`) - Date.parse(`${roof.first_interval_end}:00Z`)) / 18e5, mw = Array.from({ length: PER_DAY }, (_, i) => roof.mw[first + Math.floor(i / 6)] ?? null);
      return mw.some((v) => v !== null) ? { rooftop_forecast: mw } : {};
    };
    if (detail === "5min") {
      const to = args.to || args.from, days = [];
      for (let d = args.from; d <= to && d <= today && days.length < 4; d = addDays(d, 1)) days.push(d);
      const rows = await Promise.all(days.flatMap((date) => regs.map(async (r) => {
        const [doc, forecast] = await Promise.all([dayOf(r, date), forecastOf(r, date)]), out = Object.fromEntries(PARTS.map((k) => [k, new Array(PER_DAY).fill(0)]));
        if (!doc) return null;
        for (const [k, mw] of unitsIn(doc)) for (let i = 0; i < PER_DAY; i++) out[k][i] += Math.max(0, mw[i] || 0);
        return { region: REGIONS[r], date, ...out, ...forecast };
      })));
      return { answer: { rows: rows.filter(Boolean), split: PARTS } };
    }
    // By day or month: each unit's days, a file for each state's month. Bioenergy and liquid fuel can be several per cent of one
    // state's month (Tasmania's diesel in April 2016) but not of the whole NEM's, so for its months only the states with pumps are read.
    const newest = newestDay(await read(env, "status.json", seen)), dates = [];
    for (let d = args.from < FIRST_DAY ? FIRST_DAY : args.from; d <= (args.to || args.from) && d < today && (!newest || d <= newest); d = addDays(d, 1)) dates.push(d);
    if (!dates.length) return { answer: { rows: [], split: PARTS } };
    const months = monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7)), every = detail === "daily" || regs.length === 1, wanted = new Set(dates), sums = new Map();
    const put = (r, d, k, v) => { const key = `${r}|${detail === "monthly" ? d.slice(0, 7) : d}`, x = sums.get(key) || Object.fromEntries(PARTS.map((p) => [p, 0])); x[k] += v; sums.set(key, x); };
    await Promise.all((every ? regs : regs.filter((r) => PUMPS_IN.includes(r))).flatMap((r) => months.map(async (m) => {
      const doc = await read(env, `units/output/month/${r}/${m}.json`, seen), held = new Set((doc && doc.days_held) || []);
      if (doc) {
        const mine = doc.dates.map((d, i) => [d, i]).filter(([d]) => held.has(d) && wanted.has(d));
        for (const [d] of mine) put(r, d, "pumping", 0);
        for (const [code, u] of Object.entries(doc.units)) { const k = partOf(code, u); if (k) for (const [d, i] of mine) put(r, d, k, (k === "pumping" ? u.used_mwh : u.out_mwh)[i] || 0); }
      }
      // The newest days, before the month's file has them.
      await Promise.all(dates.filter((d) => d.slice(0, 7) === m && !held.has(d) && d > addDays(today, -9)).map(async (d) => {
        const day = await dayOf(r, d);
        if (day) for (const [k, mw] of unitsIn(day)) put(r, d, k, mw.reduce((s, v) => s + Math.max(0, v || 0), 0) / 12);
      }));
    })));
    return { answer: { rows: [...sums].map(([key, x]) => ({ region: REGIONS[key.split("|")[0]], period: key.split("|")[1], ...x })), split: every ? PARTS : PARTS.slice(0, 2) } };
  });
}
