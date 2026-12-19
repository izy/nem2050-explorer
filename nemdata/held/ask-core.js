// The question box's answers, worked out from the ready-made tables under /data/ask/. Pure functions with no
// page or network: the page (ask.js) fetches the files that needs() names and shows what answer() returns, and
// the check against AEMO's raw tables (scripts/display/ask_check.py) runs this same file in Node.
// Six fixed questions: the average price; the price when wind or solar farms' output was high or low; how
// often the price was below $0, above $300 or at the cap; where a region's power came from; how often a power
// station ran; and what an interconnector carried.
(function (root, make) {
  const m = make();
  if (typeof module === "object" && module.exports) module.exports = m;
  else root.AskCore = m;
}(typeof self !== "undefined" ? self : this, () => {
  "use strict";
  const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
  const REGION_OF = { NSW1: "nsw", QLD1: "qld", SA1: "sa", TAS1: "tas", VIC1: "vic" };
  const FUELS = [["coal", "Coal"], ["gas", "Gas"], ["hydro", "Hydro"], ["wind", "Wind"], ["solar", "Solar farms"], ["battery", "Batteries"],
    ["other", "Other sources"], ["roof", "Rooftop solar"]];
  const KINDS = { black_coal: "black coal", brown_coal: "brown coal", gas: "gas", hydro: "hydro", wind: "wind", solar: "solar",
    battery: "battery", other: "other" };
  const LINKS = {
    "nsw1-qld1": "Queensland–New South Wales (QNI)", "n-q-mnsp1": "Terranora (Directlink)", "vic1-nsw1": "Victoria–New South Wales",
    "v-sa": "Heywood (Victoria–South Australia)", "v-s-mnsp1": "Murraylink (Victoria–South Australia)",
    "nsw1-sa1": "EnergyConnect (New South Wales–South Australia)", "t-v-mnsp1": "Basslink (Tasmania–Victoria)",
  };
  const SOURCES = { wind: ["Wind farms", "wind farms' output"], solar: ["Solar farms", "solar farms' output"],
    both: ["Wind and solar farms together", "wind and solar farms' output together"] };
  const TYPES = {
    price: "The average price",
    when: "Price at low or high wind or solar",
    often: "Negative, high and capped prices",
    mix: "Where a region's power came from",
    station: "How often a power station ran",
    link: "What an interconnector carried",
  };
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. "
    + "Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";

  // Numbers as the site shows them.
  const num = (v, dp = 0) => (v == null ? "–"
    : Number(v).toLocaleString("en-AU", { maximumFractionDigits: dp, minimumFractionDigits: dp }).replace("-", "−"));
  const money = (v) => (v == null ? "–" : `${v < 0 ? "−" : ""}$${num(Math.abs(v), 2)}`);
  const pct = (v) => (v == null ? "–" : v === 0 ? "0%" : v > 0 && v < 0.05 ? "under 0.1%" : `${num(v, 1)}%`);
  const gwh = (mwh) => (mwh == null ? "–" : `${num(mwh / 1000, mwh < 10000 ? 1 : 0)} GWh`);

  // Months and periods. A period is whole months, "YYYY-MM" to "YYYY-MM".
  const nextMonth = (m) => { const [y, mo] = m.split("-").map(Number); return mo === 12 ? `${y + 1}-01` : `${y}-${String(mo + 1).padStart(2, "0")}`; };
  function monthsIn(from, to) {
    const out = [];
    for (let m = from; m <= to; m = nextMonth(m)) out.push(m);
    return out;
  }
  const lastDay = (m) => { const [y, mo] = m.split("-").map(Number); return new Date(Date.UTC(y, mo, 0)).getUTCDate(); };
  const dayWords = (iso) => { const [y, m, d] = iso.split("-").map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };
  const monthWords = (m) => { const [y, mo] = m.split("-").map(Number); return `${MONTHS[mo - 1]} ${y}`; };

  // The choices of period: the last 12 months, calendar years, financial years and months, newest first.
  const shift = (m, k) => { const [y, mo] = m.split("-").map(Number); const t = y * 12 + mo - 1 + k; return `${Math.floor(t / 12)}-${String((t % 12) + 1).padStart(2, "0")}`; };
  const monthName = (m) => MONTHS[Number(m.slice(5, 7)) - 1];
  function periods(first, last) {
    if (!first || !last) return [];
    const out = [];
    if (shift(last, -11) >= first) out.push({ kind: "last12", value: "last12", from: shift(last, -11), to: last, label: "The last 12 months" });
    for (let y = Number(last.slice(0, 4)); y >= Number(first.slice(0, 4)); y -= 1) {
      const from = `${y}-01` < first ? first : `${y}-01`, to = `${y}-12` > last ? last : `${y}-12`;
      const whole = from === `${y}-01` && to === `${y}-12`;
      out.push({ kind: "year", value: String(y), from, to, label: whole ? String(y) : `${y} (${monthName(from)} to ${monthName(to)})` });
    }
    for (let y = Number(last.slice(5, 7)) >= 7 ? Number(last.slice(0, 4)) : Number(last.slice(0, 4)) - 1; `${y + 1}-06` >= first; y -= 1) {
      const a = `${y}-07`, b = `${y + 1}-06`, from = a < first ? first : a, to = b > last ? last : b;
      out.push({ kind: "fy", value: `${y}-${String((y + 1) % 100).padStart(2, "0")}`, from, to,
        label: `${y}–${String((y + 1) % 100).padStart(2, "0")} financial year${from !== a || to !== b ? ` (${monthName(from)} to ${monthName(to)})` : ""}` });
    }
    for (let m = last; m >= first; m = shift(m, -1)) out.push({ kind: "month", value: m, from: m, to: m, label: monthWords(m) });
    return out;
  }

  // The words for a period: "in November 2026", "in 2025", "in the 2024–25 financial year", or "from … to …",
  // ending on the newest day on hand when the period runs up to it.
  function periodWords(from, to, newestDay) {
    const end = `${to}-${String(lastDay(to)).padStart(2, "0")}`;
    if (newestDay && newestDay < end && newestDay >= `${from}-01`) return `from ${dayWords(`${from}-01`)} to ${dayWords(newestDay)}`;
    if (from === to) return `in ${monthWords(from)}`;
    if (from.endsWith("-01") && to === `${from.slice(0, 4)}-12`) return `in ${from.slice(0, 4)}`;
    const y = Number(from.slice(0, 4));
    if (from.endsWith("-07") && to === `${y + 1}-06`) return `in the ${y}–${String((y + 1) % 100).padStart(2, "0")} financial year`;
    return `from ${dayWords(`${from}-01`)} to ${dayWords(end)}`;
  }

  const years = (from, to) => { const out = []; for (let y = Number(from.slice(0, 4)); y <= Number(to.slice(0, 4)); y += 1) out.push(y); return out; };

  // The files a question needs.
  function needs(q) {
    if (q.type === "station") return [`ask/stations/${q.year}.json`];
    if (q.type === "link") return years(q.from, q.to).map((y) => `ask/link/${q.link}/${y}.json`);
    return years(q.from, q.to).map((y) => `ask/region/${q.region}/${y}.json`);
  }

  // Each month of the period from the year files, and the months with nothing on hand.
  function monthsOf(q, files, has) {
    const got = [], missing = [];
    for (const m of monthsIn(q.from, q.to)) {
      const f = files[q.type === "link" ? `ask/link/${q.link}/${m.slice(0, 4)}.json` : `ask/region/${q.region}/${m.slice(0, 4)}.json`];
      const v = f && f.months && f.months[m];
      if (v && has(v)) got.push([m, v]); else missing.push(m);
    }
    return [got, missing];
  }
  function missingWords(missing) {
    if (!missing.length) return "";
    const shown = missing.slice(0, 3).map(monthWords).join(", ");
    return `Nothing is on hand for ${shown}${missing.length > 3 ? ` and ${missing.length - 3} more month${missing.length === 4 ? "" : "s"}` : ""}, so ${missing.length === 1 ? "it is" : "they are"} left out.`;
  }
  const none = (words) => ({ ok: false, sentence: words, rows: [], numbers: null });

  function priceAnswer(q, files, index) {
    const [got, missing] = monthsOf(q, files, (v) => v.pdays > 0);
    if (!got.length) return none("No price figures are on hand for that period.");
    let days = 0, p5 = 0, pe = 0, e = 0;
    for (const [, v] of got) { days += v.pdays; p5 += v.p5; pe += v.pe; e += v.e; }
    const avg = p5 / days, weighted = e > 0 ? pe / e : null;
    const where = REGIONS[q.region], when = periodWords(got[0][0], got[got.length - 1][0], index.newest_day);
    return {
      ok: true,
      sentence: `In ${where} ${when}, the wholesale price averaged ${money(avg)} per MWh across every 5 minutes`
        + (weighted == null ? "." : `, and ${money(weighted)} per MWh weighted by the region's demand.`),
      rows: [["Plain average of the 5-minute prices", `${money(avg)}/MWh`], ["Weighted by demand", weighted == null ? "–" : `${money(weighted)}/MWh`],
        ["Days", num(days)]],
      definition: "The plain average is of every 5-minute price AEMO set in the region, over the days with a complete day of prices. "
        + "The price weighted by demand counts each price by the region's demand at the time, as the Australian Energy Regulator does; "
        + "it weights each 5-minute price by that interval's demand, before 1 October 2021 too (the market then settled on half-hourly prices). Intervention pricing runs are left out.",
      note: missingWords(missing), link: { href: `/prices#${q.region}`, text: "See the prices chart" },
      numbers: { avg, weighted, days },
    };
  }

  function whenAnswer(q, files, index) {
    const [got, missing] = monthsOf(q, files, (v) => v.days > 0);
    if (!got.length) return none("No 5-minute figures are on hand for that period.");
    const t = Math.max(0, Math.min(100, Math.round(Number(q.pct))));
    let nAll = 0, sAll = 0, nWhen = 0, sWhen = 0;
    for (const [, v] of got) {
      for (const [s, n, ps] of ((v.share || {})[q.source] || {})[q.base] || []) {
        nAll += n; sAll += ps;
        if (q.dir === "below" ? s < t : s >= t) { nWhen += n; sWhen += ps; }
      }
    }
    const where = REGIONS[q.region], when = periodWords(got[0][0], got[got.length - 1][0], index.newest_day);
    const [label, output] = SOURCES[q.source];
    const of = q.base === "demand" ? "of the region's demand" : q.source === "both" ? "of their combined capacity" : "of their capacity";
    const cond = `${output} was ${q.dir === "below" ? "below" : "at or above"} ${t}% ${of}`;
    if (!nAll) {
      return none(q.base === "capacity" ? `No ${label.toLowerCase()} were running in ${where} in that period, so there's no share of capacity to compare.`
        : "No 5-minute figures are on hand for that period.");
    }
    const share = (100 * nWhen) / nAll, avgWhen = nWhen ? sWhen / nWhen : null, avgAll = sAll / nAll;
    const sentence = nWhen
      ? `In ${where} ${when}, ${cond} in ${pct(share)} of 5-minute intervals. In those intervals the price averaged ${money(avgWhen)} per MWh, against ${money(avgAll)} per MWh across all intervals.`
      : `In ${where} ${when}, there was no 5-minute interval in which ${cond}. The price averaged ${money(avgAll)} per MWh across all intervals.`;
    return {
      ok: true, sentence,
      rows: [["Intervals when it was so", `${num(nWhen)} of ${num(nAll)} (${pct(share)})`], ["Average price then", avgWhen == null ? "–" : `${money(avgWhen)}/MWh`],
        ["Average price, all intervals", `${money(avgAll)}/MWh`]],
      definition: "Output is AEMO's measure of each wind and solar farm's output every 5 minutes, added up for the region. "
        + (q.base === "demand" ? "Demand is the region's demand as AEMO's dispatch records it, which leaves out what rooftop solar supplies. "
          : "Capacity is the registered capacity of the region's farms that had started generating by that day, and hadn't stopped. ")
        + "Shares are taken in whole percentage points (9.9% counts as 9%), and 100% includes anything above. The prices are the plain "
        + "average of AEMO's 5-minute prices in those intervals. Rooftop solar isn't included, and intervals with no output figures in "
        + "AEMO's records are left out. A low or high share at the same time as a price says nothing about what caused it.",
      note: missingWords(missing), link: { href: `/#${q.region}`, text: "See a day on the grid" },
      numbers: { share, avg_when: avgWhen, avg_all: avgAll, n_when: nWhen, n_all: nAll },
    };
  }

  function capsWords(index, from, to) {
    const caps = (index.caps || []).filter((c, i, a) => c[0] <= `${to}-31` && (i === a.length - 1 || a[i + 1][0] > `${from}-01`));
    const vals = [...new Set(caps.map((c) => c[1]))];
    return vals.length ? `(${vals.map((v) => money(v).replace(".00", "")).join(", then ")} per MWh)` : "";
  }

  function oftenAnswer(q, files, index) {
    const [got, missing] = monthsOf(q, files, (v) => v.days > 0);
    if (!got.length) return none("No 5-minute prices are on hand for that period.");
    let n = 0, neg = 0, high = 0, cap = 0;
    for (const [, v] of got) { n += v.n; neg += v.neg; high += v.high; cap += v.cap; }
    const from = got[0][0], to = got[got.length - 1][0];
    const where = REGIONS[q.region], when = periodWords(from, to, index.newest_day), capw = capsWords(index, from, to);
    const p = (k) => (100 * k) / n;
    return {
      ok: true,
      sentence: `In ${where} ${when}, the 5-minute price was below $0 in ${pct(p(neg))} of intervals, above $300 in ${pct(p(high))}, `
        + `and at the market price cap ${capw} in ${cap ? `${pct(p(cap))} (${num(cap)} interval${cap === 1 ? "" : "s"})` : "none"}.`.replace("  ", " "),
      rows: [["Below $0", `${num(neg)} (${pct(p(neg))})`], ["Above $300", `${num(high)} (${pct(p(high))})`], ["At the cap", `${num(cap)} (${pct(p(cap))})`],
        ["All 5-minute intervals", num(n)]],
      definition: "Every 5-minute price AEMO set in the region, over the days the day view shows. Above $300 includes prices at the cap. "
        + "The market price cap is the highest price the market allows, set for each financial year. Before 1 October 2021 generators were "
        + "paid the half-hourly average of these prices, not each 5-minute price.",
      note: missingWords(missing), link: { href: `/prices#${q.region}`, text: "See the prices chart" },
      numbers: { n, neg, high, cap, neg_pct: p(neg), high_pct: p(high), cap_pct: p(cap) },
    };
  }

  function mixAnswer(q, files, index) {
    const [got, missing] = monthsOf(q, files, (v) => v.days > 0);
    if (!got.length) return none("No output figures are on hand for that period.");
    const mwh = {};
    let days = 0, rdays = 0;
    for (const [k] of FUELS) mwh[k] = 0;
    for (const [, v] of got) {
      for (const [k] of FUELS) if (k !== "roof") mwh[k] += (v.mwh || {})[k] || 0;
      mwh.roof += v.roof || 0; days += v.days; rdays += v.rdays || 0;
    }
    const roofOn = days > 0 && rdays === days;
    const keys = FUELS.map(([k]) => k).filter((k) => roofOn || k !== "roof");
    const total = keys.reduce((a, k) => a + mwh[k], 0);
    if (!(total > 0)) return none("No output figures are on hand for that period.");
    const share = {};
    for (const k of keys) share[k] = (100 * mwh[k]) / total;
    const top = keys.reduce((a, k) => (share[k] > share[a] ? k : a), keys[0]);
    const ws = share.wind + share.solar + (roofOn ? share.roof : 0);
    const label = Object.fromEntries(FUELS);
    const where = REGIONS[q.region], when = periodWords(got[0][0], got[got.length - 1][0], index.newest_day);
    const wsName = roofOn ? "wind and solar (rooftops included)" : "wind and solar farms";
    const together = ["wind", "solar", "roof"].includes(top) ? " together" : "";
    return {
      ok: true,
      sentence: `${label[top]} made ${pct(share[top])} and ${wsName}${together} ${pct(ws)} of the power generated in ${where} ${when}.`,
      rows: keys.filter((k) => mwh[k] > 0).map((k) => [label[k], `${pct(share[k])} (${gwh(mwh[k])})`]),
      definition: "Each fuel's share of the energy sent out by the region's power stations and batteries, from AEMO's measure of each "
        + "unit's output every 5 minutes, over the days the day view shows. "
        + (roofOn ? "Rooftop solar is AEMO's half-hourly estimate. " : "Rooftop solar is left out, as AEMO's estimates aren't on hand for every day of the period (they begin in August 2016). ")
        + "Power from other regions isn't counted, and intervals with no output figures in AEMO's records are left out.",
      note: missingWords(missing), link: { href: `/#${q.region}`, text: "See a day on the grid" },
      numbers: { share, mwh, rooftop: roofOn },
    };
  }

  function stationAnswer(q, files) {
    const f = files[`ask/stations/${q.year}.json`];
    const s = f && (f.stations || []).find((x) => x.id === q.station);
    if (!f || !s) return none("No figures for that power station are on hand for that year.");
    const share = f.intervals ? (100 * s.n_on) / f.intervals : null;
    const partial = !f.complete;
    const last = (f.newest_reading || "").slice(0, 10);
    const yearWords = partial && last.startsWith(String(q.year)) ? `in ${q.year} to ${dayWords(last)}` : `in ${q.year}`;
    const name = q.name || s.name;
    const kinds = (s.kinds || []).map((k) => KINDS[k] || k).join(" and ");
    const thin = f.intervals && s.n < 0.95 * f.intervals
      ? `AEMO's records have readings for it in only ${pct((100 * s.n) / f.intervals)} of the year's intervals: it may have started or stopped during the year. ` : "";
    return {
      ok: true,
      sentence: `${name} was sending out power in ${pct(share)} of the 5-minute intervals ${yearWords}, and generated ${gwh(s.gwh * 1000)} in all.`,
      rows: [["Intervals sending out power", `${num(s.n_on)} of ${num(f.intervals)} (${pct(share)})`], ["Energy sent out", gwh(s.gwh * 1000)],
        ["Region", (REGIONS[REGION_OF[s.region]] || s.region || "–")], ["Kind of plant", kinds || "–"]],
      definition: "A power station is all the generating units AEMO registers at it. It counts as sending out power in a 5-minute interval "
        + "when its units together sent out 1 MW or more, by AEMO's measure of each unit's output. Batteries' charging isn't counted. "
        + "The share is of every 5-minute interval in the year with readings from any unit.",
      note: thin, link: { href: "/record#running", text: "See how each kind of plant runs" },
      numbers: { share, gwh: s.gwh, n_on: s.n_on },
    };
  }

  function linkAnswer(q, files, index) {
    const [got, missing] = monthsOf(q, files, (v) => v.n > 0);
    if (!got.length) return none("No figures for that link are on hand for that period.");
    let n = 0, fwd = 0, back = 0, atF = 0, atB = 0;
    for (const [, v] of got) { n += v.n; fwd += v.fwd; back += v.back; atF += v.at_fwd; atB += v.at_back; }
    const f0 = files[Object.keys(files).find((k) => k.startsWith(`ask/link/${q.link}/`) && files[k])] || {};
    const from = (REGIONS[REGION_OF[f0.from]] || f0.from || "the first region"), to = (REGIONS[REGION_OF[f0.to]] || f0.to || "the second");
    const name = LINKS[q.link] || f0.link || q.link;
    const when = periodWords(got[0][0], got[got.length - 1][0], index.newest_day);
    const p = (k) => (100 * k) / n;
    return {
      ok: true,
      sentence: `${when[0].toUpperCase()}${when.slice(1)}, the ${name} interconnector carried ${gwh(fwd)} from ${from} to ${to} and ${gwh(back)} from ${to} to ${from}. `
        + `It was at its limit towards ${to} in ${pct(p(atF))} of 5-minute intervals, and towards ${from} in ${pct(p(atB))}.`,
      rows: [[`To ${to}`, gwh(fwd)], [`To ${from}`, gwh(back)], [`At its limit towards ${to}`, `${num(atF)} (${pct(p(atF))})`],
        [`At its limit towards ${from}`, `${num(atB)} (${pct(p(atB))})`], ["5-minute intervals", num(n)]],
      definition: `The flow is AEMO's dispatch target for the link every 5 minutes (AEMO's name for it: ${f0.link || q.link}). It counts as at its `
        + "limit when it was carrying power that way and was within 1 MW of the most AEMO allowed that way. Intervention runs are left out.",
      note: missingWords(missing), link: { href: `/links#${q.link}`, text: "See the link's chart" },
      numbers: { n, fwd_gwh: fwd / 1000, back_gwh: back / 1000, at_fwd_pct: p(atF), at_back_pct: p(atB) },
    };
  }

  const ANSWER = { price: priceAnswer, when: whenAnswer, often: oftenAnswer, mix: mixAnswer, station: stationAnswer, link: linkAnswer };
  function answer(q, files, index) {
    const a = (ANSWER[q.type] || (() => none("Pick a question.")))(q, files, index || {});
    return { definition: "", note: "", link: null, credit: CREDIT, ...a };
  }

  return { REGIONS, REGION_OF, FUELS, KINDS, LINKS, SOURCES, TYPES, CREDIT, num, money, pct, gwh, dayWords, monthsIn, periods, periodWords, needs, answer };
}));
