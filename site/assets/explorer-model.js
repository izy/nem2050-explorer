"use strict";
// The 2050 model for other tools, such as the data site's AI connection: the same answer, in the same words,
// as the sliders page (sliders.html), from the same code (sliders.js, ask.js) and the same data
// (data/sliders.json). Only settings the sliders page offers are taken; anything else is refused with the
// reason, so a tool never gives an answer the page wouldn't.
//
//   const ExplorerModel = require("./explorer-model.js");   // or import, in a Worker
//   const model = ExplorerModel.create(slidersJson);          // the parsed site/data/sliders.json
//   model.describe()        // the settings on offer: names, ranges or choices, CSIRO's values, real-world marks
//   model.answer({ gas: 15, rate: 5 })   // the cost in 2050, how it was got, and how close estimates have been
//
// Settings use the page address's names and units: rate (% a year), gas ($ per GJ), life, carbon ($ a tonne, or
// null for CSIRO's 30% rule), nuclear, nuclear_cost ($ per kW), tx (times CSIRO's), renewables (-1 GenCost's lowest
// to 1 its highest), wind (GW a year), weather (a year). A value between a slider's steps moves to the nearest
// step, as the page's slider does, and the answer says so. tests/test_explorer_model.py checks the answers
// against the sliders page itself, to the cent.
(function () {
  const isNode = typeof module !== "undefined" && module.exports;
  const SE = isNode ? require("./sliders.js") : window.SliderEstimate;
  const Ask = isNode ? require("./ask.js") : window.Ask;
  const SITE = "https://gencost2050.au";

  const fmt = (x, d) => x.toLocaleString("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });
  const decimals = (step) => (String(step).split(".")[1] || "").length;
  // A range slider's own rounding: the nearest step from its low end, the higher one on a tie.
  const snap = (v, lo, step) => Number((lo + Math.round((v - lo) / step + 1e-9) * step).toFixed(Math.max(decimals(step), decimals(lo))));

  const UNIT = { rate: "% a year", gas: "$ per GJ", nuclear_cost: "$ per kW", tx: "times CSIRO's cost",
    renewables: "-1 is GenCost's lowest costs, 0 CSIRO's, 1 GenCost's highest", carbon: "$ a tonne of CO2-e" };
  const SLIDER = { rate: "sl-rate", gas: "sl-gas", life: "sl-life", carbon: "sl-emis", nuclear: "sl-nuc", nuclear_cost: "sl-nuccost",
    tx: "sl-tx", renewables: "sl-ren", wind: "sl-wind", weather: "sl-weather" };
  const YEARS = [];
  for (let y = 2011; y <= 2025; y++) YEARS.push(String(y));
  const LIMITS = { S0: "CSIRO's 30% rule, no nuclear", S1: "a carbon price, no nuclear", S2: "CSIRO's 30% rule with the first nuclear plants",
    S3: "a carbon price with the first nuclear plants" };
  const ABOUT = "What a 2050 grid with 70% renewables would cost, in dollars per MWh, with CSIRO's GenCost assumptions changed "
    + "one at a time or together. Cost is counted as CSIRO reports it: without carbon payments, and with coal at the price in CSIRO's report. "
    + "An estimate prices the grids our model has worked out in full at the new settings and takes the cheapest; it can come out a little "
    + "above or below a full run of the model.";

  function create(D, origin) {
    const site = origin || SITE;
    const C = Ask.context(D, { base: { average_cost: D.base_average_cost } });
    const ready = C.ready;
    const live = {  // the settings the sliders page shows, from its own data
      rate: true, gas: true, life: true, carbon: true, nuclear: true, nuclear_cost: true,
      tx: !!ready.tx, renewables: !!ready.renewables, wind: !!ready.wind_cap, weather: !!ready.weather,
    };
    const marks = (key) => (D.real_world || []).filter((r) => r.slider === SLIDER[key]).map((r) => {
      const m = { label: r.label, about: r.why, source: r.src, date: r.date || null,
        link: /^https?:/.test(r.link) ? r.link : `${site}/${r.link.replace(/^\.\//, "")}` };
      if (key === "carbon" && r.carbon) m.value = r.carbon;
      else if (key === "carbon" && r.at === 0) m.value = null;
      else if (key === "life" && r.step) m.value = r.step;
      else if (key === "nuclear") m.value = r.step;
      else if (key === "wind" && r.at != null) m.value = [null, "1.5", "1.3"][r.at];
      else if (key === "weather" && r.at != null) m.value = YEARS[r.at];
      else if (r.from != null) { m.from = r.from; m.to = r.to; }
      else if (r.pin) m.beyond = "the highest setting";
      else if (r.at != null) m.value = r.at;
      return m;
    });
    const ranges = { rate: C.range.rate, gas: C.range.gas, nuclear_cost: C.range.nuclear_cost, tx: C.range.tx, renewables: C.range.renewables };
    const withLimits = (lev) => Object.keys(LIMITS).filter((k) => ((D.new_sets_ready || {})[lev] || {})[k]).map((k) => LIMITS[k]);

    function describe() {
      const cs = C.csiro, out = [];
      for (const key of ["rate", "gas", "life", "carbon", "nuclear", "nuclear_cost", "tx", "renewables", "wind", "weather"]) {
        if (!live[key]) continue;
        const lab = Ask.LABEL[key === "wind" ? "wind_cap" : key];
        const d = { name: key, label: lab };
        if (ranges[key]) Object.assign(d, { unit: UNIT[key], min: ranges[key][0], max: ranges[key][1], step: ranges[key][2], csiro: cs[key] });
        if (key === "carbon") Object.assign(d, { unit: UNIT.carbon, choices: [null].concat(C.carbon), csiro: null,
          note: "null keeps CSIRO's rule (fossil fuels make 30% of power); a price drops that rule and charges fossil fuels instead." });
        if (key === "life") Object.assign(d, { choices: C.life.slice(), words: Object.fromEntries(C.life.map((k) => [k, Ask.LIFE_WORDS[k]])), csiro: "csiro" });
        if (key === "nuclear") Object.assign(d, { choices: ["none", "low", "csiro", "high"], words: Ask.NUC_WORDS, csiro: "none" });
        if (key === "nuclear_cost") d.note = "Only counts when the first nuclear plants are built.";
        if (key === "wind") Object.assign(d, { unit: "GW a year", choices: [null, "1.5", "1.3"], csiro: null,
          note: "null is no limit, as CSIRO has it.", available_with: withLimits("wind_cap") });
        if (key === "weather") Object.assign(d, { choices: YEARS.slice(), csiro: "2011", available_with: withLimits("weather") });
        d.marks = marks(key);
        out.push(d);
      }
      const pair = withLimits("wind_cap+weather");
      return {
        about: ABOUT,
        csiro: { cost: Number(C.base.toFixed(2)), shown: `$${fmt(C.base, 1)}`, unit: "$ per MWh" },
        settings: out,
        together: live.wind && live.weather ? (pair.length ? `Wind pace and weather year together: with ${pair.join("; ")}.` : "Wind pace and weather year can't be set together yet.") : null,
        page: `${site}/sliders.html`,
      };
    }

    // The settings as the page's controls would hold them, with each change the controls made.
    function settle(given) {
      const s = Object.assign({}, C.csiro), moved = [], refused = [];
      for (const key of Object.keys(given || {})) {
        if (!(key in SLIDER)) { refused.push(`${key} isn't one of the settings`); continue; }
        if (!live[key]) { refused.push(`${Ask.LABEL[key === "wind" ? "wind_cap" : key]} isn't on gencost2050.au yet`); continue; }
        const v = given[key];
        if (ranges[key]) {
          const x = Number(v), [lo, hi, step] = ranges[key];
          if (v === null || v === "" || !Number.isFinite(x)) { refused.push(`${key} needs a number`); continue; }
          if (x < lo - 1e-9 || x > hi + 1e-9) { refused.push(`${key} goes from ${lo} to ${hi} (${UNIT[key]})`); continue; }
          const y = snap(Math.min(hi, Math.max(lo, x)), lo, step);
          if (Math.abs(y - x) > 1e-9) moved.push({ name: key, asked: x, used: y });
          s[key] = y;
        } else if (key === "carbon") {
          if (v === null) { s.carbon = null; continue; }
          const x = Number(v);
          if (!Number.isFinite(x) || x < 0) { refused.push("carbon is a price in $ a tonne, or null for CSIRO's rule"); continue; }
          const hiC = C.carbon[C.carbon.length - 1];
          if (x > hiC) { refused.push(`carbon goes up to $${hiC} a tonne`); continue; }
          const y = C.carbon.reduce((a, b) => (Math.abs(b - x) < Math.abs(a - x) ? b : a));
          if (y !== x) moved.push({ name: key, asked: x, used: y });
          s.carbon = y;
        } else if (key === "life") {
          if (!C.life.includes(v)) { refused.push(`life is one of ${C.life.join(", ")}`); continue; }
          s.life = v;
        } else if (key === "nuclear") {
          if (!["none", "low", "csiro", "high"].includes(v)) { refused.push("nuclear is one of none, low, csiro, high"); continue; }
          s.nuclear = v;
        } else if (key === "wind") {
          if (v === null || v === "none") { s.wind_cap = null; continue; }
          const k = Ask.WIND_STEPS[String(v)] ? String(v) : null;
          if (!k) { refused.push("wind is null (no limit), 1.5 or 1.3 GW a year"); continue; }
          s.wind_cap = Ask.WIND_STEPS[k];
        } else if (key === "weather") {
          if (!YEARS.includes(String(v))) { refused.push("weather is a year from 2011 to 2025"); continue; }
          s.weather = String(v);
        }
      }
      return { s, moved, refused };
    }

    // The page's own words for settings it doesn't offer yet (sliders.js update).
    function notReady(e) {
      const nsr = D.new_sets_ready || {}, set = SE.setOf(e);
      const both = e.wind_cap != null && !!e.weather;
      const bothUntested = both && !(nsr["wind_cap+weather"] || {})[set];
      const windUntested = (e.wind_cap != null && !(nsr.wind_cap || {})[set]) || bothUntested;
      const weatherUntested = (!!e.weather && (!(nsr.weather || {})[set] || !SE.weatherMeasured(D, e))) || bothUntested;
      if (windUntested || weatherUntested) {
        const limits = e.carbon != null && e.nuclear ? "a carbon price and the first nuclear plants" : e.carbon != null ? "a carbon price" : "the first nuclear plants";
        const which = windUntested && weatherUntested ? "The wind build pace and weather year sliders aren't"
          : windUntested ? "The wind build pace slider isn't" : "The weather year slider isn't";
        if (e.carbon != null || e.nuclear) return `${which} available yet with ${limits}: still being checked.`;
        return bothUntested ? "The wind build pace and weather year sliders aren't available together yet: still being checked."
          : `${which} available yet: still being checked.`;
      }
      const beyond = SE.carbonBeyond(D, e);
      if (beyond !== null) return SE.beyondWords(beyond, e);
      return SE.NOT_READY[set] || "These settings aren't available yet: they are still being checked.";
    }

    function answer(given) {
      const { s, moved, refused } = settle(given);
      if (refused.length) return { ok: false, why: refused.join("; ") + "." };
      const q = Ask.toQuery(s, C);
      const link = `${site}/sliders.html${q ? `?${q}` : ""}`;
      const keys = Ask.changedKeys(s, C);
      const changed = Ask.lines(C, s, keys).map((l) => ({ name: l.key === "wind_cap" ? "wind" : l.key, label: l.label, value: l.value, csiro: l.csiro }));
      const a = Ask.answer(SE, C, s);
      if (!a.ready) return { ok: false, why: notReady(Ask.estSetting(s, C)), changed, link };
      const e = Ask.estSetting(s, C);
      const est = SE.estimateReported(D, e);
      const full = SE.ranInFull(D, e);
      const sure = Ask.howSure(SE, C, s);
      const same = Math.abs(a.d) < 0.05;
      const shown = SE.mixAt(D, e, est.from), mix = shown.mix || {};
      const total = Object.values(mix).reduce((x, y) => x + y, 0);
      return {
        ok: true,
        cost: Number(a.avg.toFixed(2)),
        shown: `$${fmt(a.avg, 1)}`,
        unit: "$ per MWh",
        csiro: Number(C.base.toFixed(2)),
        difference: same ? `The same as CSIRO's $${fmt(C.base, 1)}`
          : `$${fmt(Math.abs(a.d), 1)} ${a.d > 0 ? "more" : "less"} than CSIRO's $${fmt(C.base, 1)} (${a.pct > 0 ? "+" : "−"}${fmt(Math.abs(a.pct), 1)}%)`,
        change_pct: Number(a.pct.toFixed(2)),
        basis: full ? "full model run" : "estimate",
        how_close: full ? "Our model was run in full at these settings."
          : Ask.sureWords(sure),
        within_pct: full ? 0 : sure.z,
        no_clear_change: !full && sure.z != null && !same && Math.abs(a.pct) < sure.z,
        mix_pct: Object.fromEntries(Object.entries(mix).filter(([, v]) => v / total >= 0.005).map(([k, v]) => [k, Number((v / total * 100).toFixed(1))])),
        // With another year's weather and no full run at these settings, the mix is the 2011 grid's: said, not left to be read as that year's.
        ...(shown.weather2011 ? { mix_note: `The mix of the grid this cost comes from, worked out for 2011's weather. In ${e.weather}'s it would differ.` } : {}),
        changed,
        moved,
        link,
      };
    }

    return { describe, answer };
  }

  const api = { create };
  if (isNode) module.exports = api;
  else window.ExplorerModel = api;
})();
