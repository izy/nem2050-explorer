"use strict";
// The slider page (sliders.html). Each setting is priced on the stored grids our model has fully
// worked out: every grid solved under the same limits is priced again at the slider's prices, and the
// cheapest is the answer (scripts/slider_estimate.py does the same in Python, and tests/test_sliders.py
// checks the two agree). data/sliders.json holds each grid's quantities summed by what the sliders change.
(function () {
  function annuity(r, life, build) {
    if (r === 0) return 1 / life;
    const g = Math.pow(1 + r, life);
    return Math.pow(1 + r, build) * r * g / (g - 1);
  }

  function lives(D, s) {
    const gl = {}, sl = {};
    for (const t in D.gen) gl[t] = D.gen[t].life;
    for (const k in D.sto) sl[k] = D.sto[k].life;
    const life = s.life || "csiro";
    if (life === "cap25") {
      for (const t in D.levers.life_cap25) (t in gl ? gl : sl)[t] = D.levers.life_cap25[t];
    } else if (life === "by_record") {
      for (const t in D.levers.life_by_record) (t in gl ? gl : sl)[t] = D.levers.life_by_record[t];
    } else if (typeof life === "object") {
      for (const t of D.levers.life_plus_technologies) (t in gl ? gl : sl)[t] += Number(life.plus);
    }
    return [gl, sl];
  }

  function conversions(D, s) {
    const r = s.rate != null ? s.rate : D.scalars.DiscountRate;
    const same = Math.abs(r - D.scalars.DiscountRate) < 1e-15;
    const [gl, sl] = lives(D, s);
    const gc = {}, stc = {};
    for (const t in D.gen) gc[t] = same && gl[t] === D.gen[t].life ? D.gen[t].conversion : annuity(r, gl[t], D.gen[t].build);
    for (const k in D.sto) stc[k] = same && sl[k] === D.sto[k].life ? D.sto[k].conversion : annuity(r, sl[k], D.sto[k].build);
    const txc = same ? D.scalars.TxCapCostConversion : annuity(r, D.scalars.TxEconomicLife_Yrs, D.scalars.TxConstructPeriod_Yrs);
    return [gc, stc, txc];
  }

  // A technology's build cost at a setting (slider_prices.capex).
  function capex(D, s, t) {
    const base = (D.gen[t] || D.sto[t]).capex;
    if (t === D.levers.nuclear_technology && s.nuclear_cost) return base * s.nuclear_cost / D.levers.nuclear_cost_csiro;
    const x = s.renewables, ren = D.levers.renewables || {};
    if (x && ren[t]) return base + Math.abs(x) * ((x > 0 ? ren[t].high : ren[t].low) - base);
    return base;
  }

  // What each of the first three plants costs to build, in $/MW: its technology's own cost, the premium on it for
  // being first, and its connection. The build cost slider moves the two large plants; the small reactor stays at CSIRO's.
  function firstPlants(D, s) {
    const out = {};
    for (const k in D.foak) out[k] = capex(D, s, k.split("|")[0]) * (1 + D.levers.foak_premium[s.nuclear][k]) + D.foak[k].connect;
    return out;
  }

  function foakCost(D, s, gc) {
    const unit = firstPlants(D, s);
    let total = 0;
    for (const k in D.foak) {
      const t = k.split("|")[0], f = D.foak[k];
      total += f.cap * unit[k] * gc[t] + f.cap * D.gen[t].fom;
    }
    return total;
  }

  function price(D, s, m) {
    const [gc, stc, txc] = conversions(D, s);
    const tx = s.tx || 1;
    let total = m.fixed + (m.rez + m.tx) * tx * txc;
    for (const t in m.regcap) total += (capex(D, s, t) * m.regcap[t] + m.cap[t]) * gc[t];
    for (const k in m.sto_regcap) total += (capex(D, s, k) * m.sto_regcap[k] + m.sto[k]) * stc[k];
    for (const t in m.gas_gj) total += m.gas_gj[t] * (s.gas != null ? s.gas : D.gen[t].fuel_price);
    total += m.emissions_t * (s.carbon || 0);
    if (s.nuclear) total += foakCost(D, s, gc);
    return total;
  }

  const CANDIDATES = { S0: ["S0"], S1: ["S0", "S1"], S2: ["S2"], S3: ["S2", "S3"] };
  // What the page says when a combination's held-back runs don't yet pass the 1% check.
  const NOT_READY = {
    S1: "A carbon price in place of CSIRO's fossil-share target isn't available yet: it is still being checked.",
    S2: "Building the first nuclear plants isn't available yet: it is still being checked.",
    S3: "A carbon price together with the first nuclear plants isn't available yet: it is still being checked.",
  };
  const beyondWords = (top, s) => {
    if (weatherMoved(s)) {
      return `Above $${top} a tonne, another weather year only works with the other settings at CSIRO's. Otherwise our estimates aren't close enough to full runs, so there's no answer here.`;
    }
    const w = [s.weather && s.weather !== "2011" && "another weather year", s.wind_cap != null && "this wind build pace",
      s.wind_cap != null && s.nuclear && "the first nuclear plants"].filter(Boolean);
    return `Our model hasn't been run with ${w.length > 1 ? w.slice(0, -1).join(", ") + " and " + w[w.length - 1] : w[0]} at carbon prices above $${top} a tonne yet, so there's no answer here.`;
  };
  function setOf(s) {
    const noTarget = s.carbon != null;
    return noTarget ? (s.nuclear ? "S3" : "S1") : (s.nuclear ? "S2" : "S0");
  }

  // Under a limit on new onshore wind, a stored grid is a candidate only if it built no more (slider_estimate.feasible).
  function feasible(sy, s) {
    return s.wind_cap == null || (sy.sums.new_mw.WindOn || 0) <= s.wind_cap + 1;
  }
  // Another year's weather scales the estimate by that year's change (slider_estimate.weather_factor): the published
  // change with CSIRO's fossil-share rule; with a carbon price, straight lines through the changes measured at each
  // solved price in D.weather_carbon, held at the last above it. basis is "total" (the yearly cost, carbon payments in) or
  // "reported" (what the page shows: the change in cost per MWh, as another year's weather brings another year's demand).
  const yearChange = (D, y, basis) => (basis === "total" && D.weather_total ? D.weather_total : D.weather)[y];
  function weatherPoints(D, y, basis) {
    const wc = D.weather_carbon, pts = [[0, yearChange(D, y, basis)]];
    for (const p of (wc && wc.prices) || []) {
      const ch = ((wc[basis] || {})[String(p)] || {})[y];
      if (ch != null) pts.push([p, ch]);
    }
    return pts;
  }

  // A carbon price with a weather year that wasn't solved at every measured price: still being checked.
  function weatherMeasured(D, s) {
    if (!s.weather || s.weather === "2011") return true;
    // With the first nuclear plants (and CSIRO's rule): the year's change measured with them (batch P21); with a
    // wind build limit: the change measured with that limit (batch P22).
    if (s.carbon == null && s.nuclear && s.wind_cap != null) {  // with a wind build limit too: the change measured with both (P28)
      const t = ((D.weather_wind_nuclear || {}).reported || {})[String(s.wind_cap)];
      return !!(t && t[s.weather] != null);
    }
    if (s.carbon == null && s.nuclear) return !!(D.weather_nuclear && (D.weather_nuclear.reported || {})[s.weather] != null);
    // With a wind build limit and a carbon price: the change with that limit alone, and with both at every solved price (P24 on).
    if (s.carbon != null && !s.nuclear && s.wind_cap != null) {
      const t = (D.weather_wind_carbon || {})[String(s.wind_cap)];
      return windWeather(D, s, "reported") != null && !!(t && t.prices && t.prices.length
        && t.prices.every((p) => ((t.reported || {})[String(p)] || {})[s.weather] != null));
    }
    // With a wind build limit, nuclear and a carbon price: the change with that limit and nuclear, and with all three at
    // every solved price (P29 on).
    if (s.carbon != null && s.nuclear && s.wind_cap != null) {
      const t = (D.weather_wind_both || {})[String(s.wind_cap)];
      const n = ((((D.weather_wind_nuclear || {}).reported || {})[String(s.wind_cap)]) || {})[s.weather];
      return n != null && !!(t && t.prices && t.prices.length  // needed: the prices solved for more than one year
        && (t.needed || t.prices).every((p) => ((t.reported || {})[String(p)] || {})[s.weather] != null));
    }
    // With both a carbon price and nuclear: the change with nuclear alone, and with both at every solved price (P23 on).
    if (s.carbon != null && s.nuclear) {
      const wb = D.weather_both;
      return !!(D.weather_nuclear && (D.weather_nuclear.reported || {})[s.weather] != null && wb && wb.prices && wb.prices.length
        && wb.prices.every((p) => ((wb.reported || {})[String(p)] || {})[s.weather] != null));
    }
    if (s.carbon == null && s.wind_cap != null) return windWeather(D, s, "reported") != null;
    if (s.carbon == null) return true;
    const wc = D.weather_carbon;
    return !!(wc && wc.prices && wc.prices.length && wc.prices.every((p) => ((wc.reported || {})[String(p)] || {})[s.weather] != null));
  }

  // The highest carbon price this combination was solved at, when the setting is above it; null when it isn't. With a wind
  // build limit: solved in full with that limit (and with or without the first nuclear plants, as set). With another
  // weather year: the highest price any other year was solved at (with a wind limit too, solved with that limit, and with
  // or without nuclear, as set). No answer is shown above it: nothing solved there says how the cost, or the weather's
  // effect on it, changes. With another weather year and another slider moved, the page stops at D.weather_moved_top: above
  // it, full runs came out too far from the estimate.
  function carbonBeyond(D, s) {
    if (s.carbon == null) return null;
    const other = s.wind_cap != null ? ((D.weather_wind_tops || {})[String(s.wind_cap)] || {})[s.nuclear ? "nuclear" : "none"] : D.weather_carbon_top;
    let top = s.weather && s.weather !== "2011" && other != null ? other : Infinity;
    if (s.wind_cap != null) {
      let wind = 0;
      for (const id in D.systems) {
        const st = D.systems[id].setting || {};
        if (st.wind_cap === s.wind_cap && !!st.nuclear === !!s.nuclear && st.carbon > wind) wind = st.carbon;
      }
      top = Math.min(top, wind);
    }
    if (D.weather_moved_top != null && weatherMoved(s)) top = Math.min(top, D.weather_moved_top);
    return s.carbon > top ? top : null;
  }

  function windWeather(D, s, basis) {
    const t = ((D.weather_wind || {})[basis] || {})[String(s.wind_cap)];
    return t && t[s.weather] != null ? t[s.weather] : null;
  }

  // (price, change) points: the change at no carbon price, then each solved price for that year.
  function pointsFrom(w0, table, basis, y) {
    const pts = [[0, w0]];
    for (const p of table.prices) {
      const ch = ((table[basis] || {})[String(p)] || {})[y];
      if (ch != null) pts.push([p, ch]);
    }
    return pts;
  }
  function through(c, pts) {
    const last = pts[pts.length - 1];
    if (c >= last[0]) return 1 + last[1];
    for (let i = 1; i < pts.length; i++) {
      const [p0, v0] = pts[i - 1], [p1, v1] = pts[i];
      if (c <= p1) return 1 + v0 + (v1 - v0) * (c - p0) / (p1 - p0);
    }
    return 1 + last[1];
  }

  function weatherFactor(D, s, basis) {
    if (!s.weather || s.weather === "2011" || !D.weather || D.weather[s.weather] == null) return 1;
    const w0 = yearChange(D, s.weather, basis || "reported"), wc = D.weather_carbon, wn = D.weather_nuclear;
    if (s.carbon == null && !s.nuclear && s.wind_cap != null && windWeather(D, s, basis || "reported") != null) return 1 + windWeather(D, s, basis || "reported");
    if (s.carbon != null && !s.nuclear && s.wind_cap != null) {
      const b = basis || "reported", t = (D.weather_wind_carbon || {})[String(s.wind_cap)], w = windWeather(D, s, b);
      if (w == null || !t || !t.prices || !t.prices.length) return 1 + w0;
      return through(s.carbon, pointsFrom(w, t, b, s.weather));
    }
    if (s.carbon != null && s.nuclear && s.wind_cap != null) {  // a wind build limit, nuclear and a carbon price (P29)
      const b = basis || "reported", t = (D.weather_wind_both || {})[String(s.wind_cap)];
      const n = (((D.weather_wind_nuclear || {})[b] || {})[String(s.wind_cap)] || {})[s.weather];
      if (n != null && t && t.prices && t.prices.length) return through(s.carbon, pointsFrom(n, t, b, s.weather));
    }
    if (s.carbon != null && s.nuclear) {
      const b = basis || "reported", wb = D.weather_both;
      const n = ((wn || {})[b] || {})[s.weather];
      if (n == null || !wb || !wb.prices || !wb.prices.length) return 1 + w0;
      return through(s.carbon, pointsFrom(n, wb, b, s.weather));
    }
    if (s.carbon == null && s.nuclear && s.wind_cap != null) {  // a wind build limit and the first nuclear plants (P28)
      const t = ((D.weather_wind_nuclear || {})[basis || "reported"] || {})[String(s.wind_cap)];
      if (t && t[s.weather] != null) return 1 + t[s.weather];
    }
    if (s.carbon == null && s.nuclear && wn && (wn[basis || "reported"] || {})[s.weather] != null) return 1 + wn[basis || "reported"][s.weather];
    if (s.carbon == null || !wc || !wc.prices || !wc.prices.length) return 1 + w0;
    const pts = weatherPoints(D, s.weather, basis || "reported");
    const c = s.carbon, last = pts[pts.length - 1];
    if (c >= last[0]) return 1 + last[1];
    for (let i = 1; i < pts.length; i++) {
      const [p0, v0] = pts[i - 1], [p1, v1] = pts[i];
      if (c <= p1) return 1 + v0 + (v1 - v0) * (c - p0) / (p1 - p0);
    }
    return 1 + last[1];
  }

  function estimate(D, s) {
    const allowed = CANDIDATES[setOf(s)];
    let best = null, which = null;
    for (const id in D.systems) {
      const sy = D.systems[id];
      if (!allowed.includes(sy.set) || !feasible(sy, s)) continue;
      const c = price(D, s, sy.sums);
      if (best === null || c < best) { best = c; which = id; }
    }
    return { cost: best, from: which };
  }

  // Cost as CSIRO reports it, as the cards show it: no carbon payments, coal at the report's price.
  function reported(D, s, m, total) {
    return total - m.emissions_t * (s.carbon || 0) - m.coal_gj * (D.levers.coal_price_solved - D.levers.coal_price_reported);
  }

  function estimateAt(D, s) {
    const e = estimate(D, s);
    if (e.from === null) return { cost: null, reported: null, from: null };
    return { cost: e.cost * weatherFactor(D, s, "total"),
      reported: reported(D, s, D.systems[e.from].sums, e.cost) * weatherFactor(D, s, "reported"), from: e.from };
  }
  // At a carbon price between two solved ones, the cost shown (which leaves the carbon payments out) comes from how fast the
  // total cost rises between them: each extra dollar a tonne adds a dollar for every tonne still emitted, so the rise gives
  // the emissions, and the cost shown is the total less the payments on them. slider_estimate.between_prices is the same rule.
  function pricesBeside(D, s) {
    const ps = (D.solved_prices || {})[`${s.wind_cap == null ? "" : s.wind_cap}|${s.weather || "2011"}|${s.nuclear ? 1 : 0}`], c = s.carbon;
    if (!c || !ps || ps.includes(c) || c < ps[0] || c > ps[ps.length - 1]) return null;
    const i = ps.findIndex((p) => p > c);
    return [ps[i - 1], ps[i]];
  }
  function betweenPrices(c, low, high, demand) {
    const [p1, t1, r1, k1] = low, [p2, t2, r2, k2] = high;
    const e1 = (t1 - r1 * demand - k1) / p1, e2 = (t2 - r2 * demand - k2) / p2, h = p2 - p1, t = (c - p1) / h;
    if (e1 - e2 <= 1e-9 * Math.abs(e1)) return r1 + (r2 - r1) * t;  // no fall in emissions to go by: a straight line
    const m = Math.min(0.98, Math.max(0.02, ((t2 - t1) / h - e2) / (e1 - e2)));
    let fall, area;
    if (m >= 0.5) { const a = m / (1 - m); fall = 1 - t ** a; area = t - t ** (a + 1) / (a + 1); }  // the emissions fall late
    else { const b = (1 - m) / m; fall = (1 - t) ** b; area = (1 - (1 - t) ** (b + 1)) / (b + 1); }
    const e = e2 + (e1 - e2) * fall, total = t1 + h * (e2 * t + (e1 - e2) * area) + t * (t2 - t1 - h * (e2 + (e1 - e2) * m));
    const shown = (total - c * e - (k1 + (k2 - k1) * t)) / demand;
    return Math.min(Math.max(r1, r2), Math.max(Math.min(r1, r2), shown));
  }
  function estimateReported(D, s) {
    const at = estimateAt(D, s), beside = at.from === null ? null : pricesBeside(D, s);
    if (!beside) return at;
    const ends = beside.map((p) => {
      const e = estimateAt(D, { ...s, carbon: p });
      return [p, e.cost, e.reported, D.systems[e.from].sums.coal_gj * (D.levers.coal_price_solved - D.levers.coal_price_reported)];
    });
    const year = s.weather || "2011";
    return { ...at, reported: betweenPrices(s.carbon, ends[0], ends[1], year === "2011" ? 1 : D.weather_demand[year]) };
  }

  function sameSetting(a, b) {
    const n = (x) => ({ rate: x.rate != null ? x.rate : 0.07, gas: x.gas != null ? x.gas : null, life: JSON.stringify(x.life || "csiro"),
      carbon: x.carbon != null ? x.carbon : null, nuclear: x.nuclear || null, nuclear_cost: x.nuclear_cost || null,
      tx: x.tx && x.tx !== 1 ? x.tx : null, renewables: x.renewables || null,
      wind_cap: x.wind_cap || null, weather: x.weather && x.weather !== "2011" ? String(x.weather) : null });
    const p = n(a), q = n(b);
    const close = (u, v) => (u === null || v === null) ? u === v : Math.abs(u - v) <= 1e-9 * Math.max(1, Math.abs(u));
    return close(p.rate, q.rate) && close(p.gas, q.gas) && p.life === q.life && close(p.carbon, q.carbon)
      && p.nuclear === q.nuclear && close(p.nuclear_cost, q.nuclear_cost) && close(p.tx, q.tx) && close(p.renewables, q.renewables)
      && close(p.wind_cap, q.wind_cap) && p.weather === q.weather;
  }
  // Whether our model was run in full at this setting, so the figure is a run's own and not an estimate. The extra cost
  // on the first nuclear plants is a constant in the total (they are always built), so a run stands for every step of it.
  const anyPremium = (s) => (s.nuclear ? { ...s, nuclear: "csiro" } : s);
  const ranInFull = (D, s) => Object.values(D.systems).some((sy) => sy.setting && sameSetting(anyPremium(sy.setting), anyPremium(s)));

  // The mix to show: with another year's weather, the full run's own where there is one at exactly these settings;
  // otherwise the grid's the estimate comes from, worked out for 2011's weather (weather2011: true).
  function mixAt(D, s, from) {
    const mix = D.systems[from].mix;
    if (!s.weather || s.weather === "2011") return { mix, weather2011: false };
    const run = (D.weather_mixes || []).find((r) => sameSetting(anyPremium(r.setting), anyPremium(s)));
    return run ? { mix: run.mix, weather2011: false } : { mix, weather2011: true };
  }

  // How far the shown cost steps beside a setting (slider_estimate.step_beside). The estimate picks the stored grid with
  // the lowest full cost, but the page shows cost without the carbon payments, which steps where the pick changes. The
  // true shown cost lies between the grids on either side, so the estimate can be out by as much as the whole step.
  // "Beside": the next grid up and down in carbon price on the slider, and any grid within STEP_TIE of the lowest full
  // cost (the pick could change with any slider there). Above STEP_FAR dollars a tonne with another slider moved too,
  // few runs were solved close by and near-equal grids differ most in the cost shown: STEP_TIE_FAR there.
  const STEP_TIE = 0.002, STEP_TIE_FAR = 0.006, STEP_FAR = 150, CARBON_TOP = 517;
  const othersMoved = (s) => !sameSetting({ ...s, carbon: null, wind_cap: null, weather: null, nuclear: s.nuclear === "csiro" ? null : s.nuclear }, {});
  const weatherMoved = (s) => !!s.weather && s.weather !== "2011" && othersMoved(s);  // slider_estimate.weather_moved
  function stepBeside(D, s) {
    const allowed = CANDIDATES[setOf(s)], priced = s.carbon != null, flat = priced ? { ...s, carbon: 0 } : s, c = s.carbon || 0;
    const grids = [];
    let at = null;
    for (const id in D.systems) {
      const sy = D.systems[id];
      if (!allowed.includes(sy.set) || !feasible(sy, s)) continue;
      const a = price(D, flat, sy.sums), g = { a, e: sy.sums.emissions_t, r: reported(D, flat, sy.sums, a) };
      grids.push(g);
      if (!at || a + c * g.e < at.a + c * at.e) at = g;
    }
    if (!at) return 0;
    const lowest = at.a + c * at.e, tie = c > STEP_FAR && othersMoved(s) ? STEP_TIE_FAR : STEP_TIE;
    let widest = 0, up = CARBON_TOP, down = 0, above = null, below = null;
    for (const g of grids) {
      if ((g.a + c * g.e) / lowest - 1 <= tie) widest = Math.max(widest, Math.abs(g.r / at.r - 1));
      if (!priced) continue;
      if (g.e < at.e && (g.a - at.a) / (at.e - g.e) < up) { up = (g.a - at.a) / (at.e - g.e); above = g; }
      if (g.e > at.e && (at.a - g.a) / (g.e - at.e) > down) { down = (at.a - g.a) / (g.e - at.e); below = g; }
    }
    for (const g of [above, below]) if (g) widest = Math.max(widest, Math.abs(g.r / at.r - 1));
    return widest;
  }

  // How close the estimate came to full runs kept aside to test it, for settings like these: the widest gap for this
  // combination of limits and for each slider with a check of its own, or the step in cost beside the setting where
  // that is wider. "step": the step is the wider; "kind": such runs were tested; "less": none like these yet, so the
  // widest gap of all; "overall": the data has one figure only; "unknown": still being checked.
  const NUCLEAR_TESTED_HIGH = 24e6;  // $/MW; dearer than this has its own check (slider_estimate.py)
  const pctOf = (w) => Math.max(0.1, Math.ceil(w * 1000 - 1e-9) / 10);
  function tested(D) {  // every run kept aside whose combination the page shows: how many, and the widest gap
    const A = D.accuracy || {};
    if (!A.page_ok || A.shown_worst == null) return null;
    let count = A.shown_count, worst = A.shown_worst;
    for (const sets of Object.values(D.accuracy_new || {})) {
      for (const v of Object.values(sets)) if (v.ready) { count += v.count; worst = Math.max(worst, v.worst); }
    }
    return { count, z: pctOf(worst) };
  }
  // Between two solved prices with nothing else moved, the cost shown doesn't step with the grid picked, and every run kept
  // aside there was within BETWEEN_TOP. slider_estimate.margin_step is the same rule.
  const BETWEEN_TOP = 0.01;
  const marginStep = (D, s) => pricesBeside(D, s) && !othersMoved(s) ? Math.min(stepBeside(D, s), BETWEEN_TOP) : stepBeside(D, s);
  function closeness(D, s) {
    const c = testedGap(D, s);
    if (c.z == null) return c;
    const step = marginStep(D, s);
    return pctOf(step) > c.z ? { kind: "step", z: pctOf(step) } : c;
  }
  function testedGap(D, s) {
    const all = tested(D);
    if (!all) return { kind: "unknown", z: null };
    if (!D.accuracy_sets) return { kind: "overall", z: all.z };
    const set = setOf(s), need = [D.accuracy_sets[set]], lev = D.accuracy_levers || {}, nw = D.accuracy_new || {};
    if (s.tx != null && Math.abs(s.tx - 1) > 1e-9) need.push(lev.tx);
    if (s.renewables) need.push(lev.renewables);
    if (s.life === "by_record") need.push(lev.life_by_record);
    if (s.nuclear && s.nuclear_cost > NUCLEAR_TESTED_HIGH) need.push(lev.nuclear_cost_high);
    const wind = s.wind_cap != null, weather = !!s.weather && s.weather !== "2011";
    if (wind) need.push((nw.wind_cap || {})[set]);
    if (weather) need.push((nw.weather || {})[set]);
    if (wind && weather) need.push((nw["wind_cap+weather"] || {})[set]);
    if (need.some((v) => !v || !v.count)) return { kind: "less", z: all.z };
    // n: how many full runs tested settings like these (the fewest, where more than one of the sliders moved has its own check)
    return { kind: "kind", z: pctOf(Math.max(...need.map((v) => v.worst))), n: Math.min(...need.map((v) => v.count)) };
  }

  const api = { annuity, conversions, capex, firstPlants, price, estimate, estimateReported, reported, setOf, sameSetting, ranInFull, mixAt, feasible, weatherFactor, weatherMeasured,
    closeness, tested, stepBeside, marginStep, carbonBeyond, beyondWords, NOT_READY };
  if (typeof window !== "undefined") window.SliderEstimate = api;  // for the ask box (ask.js)
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  // ---------------------------------------------------------------- the page
  const LIFE_ALL = { cap25: ["cap25", "25 years at most"], csiro: ["csiro", "CSIRO's: 20 to 40 years"],
    by_record: ["by_record", "Real-world lives: coal, gas and hydrogen engines 40 years, nuclear and pumped hydro 60, others as CSIRO"],
    plus5: [{ plus: 5 }, "Every life 5 years longer"], plus10: [{ plus: 10 }, "Every life 10 years longer"] };
  let LIFE = [];  // [setting, words, address key], from the steps the page data allows
  const NUC = { none: null, low: "low", csiro: "csiro", high: "high" };
  // Wind build pace: no limit (CSIRO), or new onshore wind held to 1.5 or 1.3 GW a year (36 or 31.2 GW by 2050).
  const WIND = [[null, "No limit", ""], [36000, "1.5 GW a year (36 GW by 2050)", "1.5"], [31200, "1.3 GW a year (31.2 GW by 2050), about the 2021 to 2025 average", "1.3"]];
  const YEARS = [];
  for (let y = 2011; y <= 2025; y++) YEARS.push(String(y));
  const CARBON = [];
  for (let c = 0; c <= 510; c += 10) CARBON.push(c);
  for (const c of [35, 40, 316, 517]) if (!CARBON.includes(c)) CARBON.push(c);
  CARBON.sort((a, b) => a - b);
  const MIX_VAR = { Coal: "--mix-coal", Gas: "--mix-gas", Hydrogen: "--mix-hydrogen", Nuclear: "--mix-nuclear",
    Hydro: "--mix-hydro", Wind: "--mix-wind", Solar: "--mix-solar" };

  const el = (id) => document.getElementById(id);
  const fmt = (x, d) => x.toLocaleString("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });
  const make = (tag, attrs = {}, text) => {
    const e = document.createElement(tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  };

  function setup(D, site) {
    const gasCsiro = D.gen[D.levers.gas_technologies[0]].fuel_price;
    const gasLow = 9.3386865119637, gasHigh = 17.44741429983381;  // GenCost's low and high 2050 gas prices (C13)
    const nucCsiro = D.levers.nuclear_cost_csiro / 1000;
    // A carbon mark (a real-world price) is a stop of its own, once the model has run at exactly that price.
    for (const r of D.real_world || []) if (r.slider === "sl-emis" && r.carbon && !CARBON.includes(r.carbon)) CARBON.push(r.carbon);
    CARBON.sort((a, b) => a - b);
    LIFE = (D.life_steps || ["cap25", "csiro", "plus5", "plus10"]).map((k) => [LIFE_ALL[k][0], LIFE_ALL[k][1], k]);
    el("sl-life").max = LIFE.length - 1;
    if (D.nuclear_cost_range) { el("sl-nuccost").min = D.nuclear_cost_range[0]; el("sl-nuccost").max = D.nuclear_cost_range[1]; }
    const base = site.base.average_cost;
    const groups = site.mix_groups.map((g) => g.name);
    const csiro = { "sl-rate": D.scalars.DiscountRate * 100, "sl-gas": gasCsiro, "sl-life": 1, "sl-emis": 0, "sl-nuccost": nucCsiro,
      "sl-tx": 1, "sl-ren": 0, "sl-wind": 0, "sl-weather": 0 };
    const ready = D.ready || {};
    el("sl-tx-row").hidden = !ready.tx;
    el("sl-ren-row").hidden = !ready.renewables;
    el("sl-wind-row").hidden = !ready.wind_cap;
    el("sl-weather-row").hidden = !ready.weather;
    el("sl-wind").max = WIND.length - 1;
    el("sl-weather").max = YEARS.length - 1;
    el("sl-emis").min = 0;
    el("sl-emis").max = CARBON.length;
    el("sl-emis").step = 1;
    const nucInput = (v) => document.querySelector(`input[name="sl-nuc"][value="${v}"]`);
    const nucValue = () => (document.querySelector('input[name="sl-nuc"]:checked') || nucInput("none")).value;

    function reset() {
      for (const id in csiro) el(id).value = csiro[id];
      nucInput("none").checked = true;
      update();
    }

    function setting() {
      const s = {};
      const rate = Number(el("sl-rate").value);
      if (Math.abs(rate - csiro["sl-rate"]) > 1e-9) s.rate = rate / 100;
      const g = Number(el("sl-gas").value);
      if (Math.abs(g - gasCsiro) > 0.005) s.gas = g <= 9.34 ? gasLow : g >= 17.45 ? gasHigh : g;
      s.life = LIFE[Number(el("sl-life").value)][0];
      const e = Number(el("sl-emis").value);
      if (e > 0) s.carbon = CARBON[e - 1];
      s.nuclear = NUC[nucValue()];
      const nc = Number(el("sl-nuccost").value);
      if (s.nuclear && Math.abs(nc - nucCsiro) > 1) s.nuclear_cost = nc * 1000;
      const tx = Number(el("sl-tx").value);
      if (ready.tx && Math.abs(tx - 1) > 1e-9) s.tx = tx;
      const ren = Number(el("sl-ren").value);
      if (ready.renewables && Math.abs(ren) > 1e-9) s.renewables = ren;
      const w = WIND[Number(el("sl-wind").value)][0];
      if (ready.wind_cap && w != null) s.wind_cap = w;
      const yr = YEARS[Number(el("sl-weather").value)];
      if (ready.weather && yr !== "2011") s.weather = yr;
      return s;
    }

    // The settings live in the page address, so a link shares them: only what differs from CSIRO's.
    function toAddress() {
      const q = new URLSearchParams();
      // A slider snaps to its step, so a value within half a step of CSIRO's is CSIRO's.
      const put = (k, id, d) => {
        const inp = el(id), v = Number(inp.value);
        if (Math.abs(v - csiro[id]) > Number(inp.step) / 2) q.set(k, fmt(v, d).replace(/,/g, ""));
      };
      put("rate", "sl-rate", 1);
      put("gas", "sl-gas", 2);
      if (el("sl-life").value !== "1") q.set("life", LIFE[Number(el("sl-life").value)][2]);
      const e = Number(el("sl-emis").value);
      if (e > 0) q.set("carbon", String(CARBON[e - 1]));
      if (nucValue() !== "none") { q.set("nuclear", nucValue()); put("nuclear_cost", "sl-nuccost", 0); }
      if (ready.tx) put("tx", "sl-tx", 2);
      if (ready.renewables) put("renewables", "sl-ren", 2);
      if (ready.wind_cap && Number(el("sl-wind").value) > 0) q.set("wind", WIND[Number(el("sl-wind").value)][2]);
      if (ready.weather && Number(el("sl-weather").value) > 0) q.set("weather", YEARS[Number(el("sl-weather").value)]);
      const str = q.toString();
      try { history.replaceState(null, "", str ? `?${str}` : location.pathname); } catch (err) { /* a preview frame may refuse */ }
    }

    function fromAddress() {
      const q = new URLSearchParams(location.search);
      const num = (k, id) => {
        if (!q.has(k)) return;
        const v = Number(q.get(k)), inp = el(id);
        if (Number.isFinite(v)) inp.value = Math.min(Number(inp.max), Math.max(Number(inp.min), v));
      };
      num("rate", "sl-rate"); num("gas", "sl-gas"); num("nuclear_cost", "sl-nuccost");
      if (ready.tx) num("tx", "sl-tx");
      if (ready.renewables) num("renewables", "sl-ren");
      const life = LIFE.findIndex((x) => x[2] === q.get("life"));
      if (life >= 0) el("sl-life").value = life;
      if (q.has("carbon")) {
        const c = Number(q.get("carbon"));
        let best = 0;
        CARBON.forEach((v, i) => { if (Math.abs(v - c) < Math.abs(CARBON[best] - c)) best = i; });
        if (Number.isFinite(c)) el("sl-emis").value = best + 1;
      }
      if (NUC[q.get("nuclear")] !== undefined && q.get("nuclear")) nucInput(q.get("nuclear")).checked = true;
      const wi = WIND.findIndex((x) => x[2] && x[2] === q.get("wind"));
      if (ready.wind_cap && wi > 0) el("sl-wind").value = wi;
      const yi = YEARS.indexOf(q.get("weather") || "");
      if (ready.weather && yi > 0) el("sl-weather").value = yi;
    }

    function drawMix(mix) {
      const bar = el("sl-mixbar"), lg = el("sl-legend");
      bar.textContent = ""; lg.textContent = "";
      const total = groups.reduce((a, g) => a + (mix[g] || 0), 0);
      const words = [];
      for (const g of groups) {
        const sh = (mix[g] || 0) / total * 100;
        if (sh < 0.5) continue;
        const seg = make("span", { class: "sl-seg", style: `width:${sh.toFixed(2)}%;background:var(${MIX_VAR[g]})`, title: `${g} ${fmt(sh, 0)}%` });
        bar.append(seg);
        const li = make("li");
        li.append(make("span", { class: "swatch", style: `background:var(${MIX_VAR[g]})` }), document.createTextNode(`${g} ${fmt(sh, 0)}%`));
        lg.append(li);
        words.push(`${g} ${fmt(sh, 0)}%`);
      }
      bar.setAttribute("aria-label", `Electricity made: ${words.join(", ")}`);
    }

    function show(answer, diff, cls) {
      el("sl-answer").textContent = answer;
      el("sl-bar-cost").textContent = answer;
      el("sl-diff").textContent = diff;
      el("sl-bar-diff").textContent = diff;
      el("sl-diff").className = "sl-diff " + cls;
      el("sl-bar-diff").className = "sl-bar-diff " + cls;
    }

    function update() {
      const s = setting();
      el("sl-rate-out").textContent = `${fmt(Number(el("sl-rate").value), 1)}% a year`;
      el("sl-gas-out").textContent = `$${fmt(Number(el("sl-gas").value), 2)} per GJ`;
      el("sl-life-out").textContent = LIFE[Number(el("sl-life").value)][1];
      el("sl-emis-out").textContent = s.carbon == null ? "CSIRO's rule: fossil fuels make 30% of power" : `No 30% rule; carbon price $${fmt(s.carbon, 0)} a tonne`;
      el("sl-nuccost-out").textContent = `$${fmt(Number(el("sl-nuccost").value), 0)} per kW`;
      el("sl-tx-out").textContent = `${fmt(Number(el("sl-tx").value), 2)} times CSIRO's`;
      el("sl-wind-out").textContent = WIND[Number(el("sl-wind").value)][1];
      el("sl-weather-out").textContent = `${YEARS[Number(el("sl-weather").value)]} weather`;
      const rx = Number(el("sl-ren").value);
      el("sl-ren-out").textContent = Math.abs(rx) < 1e-9 ? "CSIRO's" : rx <= -1 ? "GenCost's lowest" : rx >= 1 ? "GenCost's highest"
        : `${fmt(Math.abs(rx) * 100, 0)}% of the way to GenCost's ${rx < 0 ? "lowest" : "highest"}`;
      el("sl-ren-help").textContent = `Solar $${fmt(capex(D, { renewables: rx }, "SolLargePV") / 1000, 0)} and onshore wind $${fmt(capex(D, { renewables: rx }, "WindOn") / 1000, 0)} per kW; `
        + `2-hour batteries $${fmt(capex(D, { renewables: rx }, "BattStor02") / 1000, 0)} per kWh. Lowest and highest are GenCost's Global NZE by 2050 and Current policies paths.`;
      el("sl-nuccost").disabled = !s.nuclear;
      el("sl-nuccost-row").classList.toggle("sl-off", !s.nuclear);
      el("sl-nuccost-help").textContent = s.nuclear ? "Dollars per kilowatt for a large plant. This moves the large plants only."
        : "Only matters if the first nuclear plants are built.";
      firstPlantsLine(s);
      toAddress();
      document.dispatchEvent(new Event("sl-settings"));  // for the ask box: an answer it shows may be out of date now
      el("sl-exact").hidden = true;
      // The wind pace and weather sliders show where their own held-back runs pass (new_sets_ready, by
      // combination of limits); elsewhere the page says they are still being checked.
      const nsr = D.new_sets_ready || {};
      // Both together are judged as a pair (new_sets_ready["wind_cap+weather"]): they interact.
      const both = s.wind_cap != null && !!s.weather && s.weather !== "2011";
      const bothUntested = both && !(nsr["wind_cap+weather"] || {})[setOf(s)];
      const windUntested = (s.wind_cap != null && !(nsr.wind_cap || {})[setOf(s)]) || bothUntested;
      const weatherUntested = (!!s.weather && (!(nsr.weather || {})[setOf(s)] || !weatherMeasured(D, s))) || bothUntested;
      const untested = windUntested || weatherUntested;
      const beyond = untested ? null : carbonBeyond(D, s);
      const est0 = untested ? null : estimateReported(D, s);
      const open = (!D.sets_ready || D.sets_ready[setOf(s)] !== false) && !untested && beyond === null && est0.from !== null;
      el("sl-mix-box").hidden = !open;
      if (!open) {
        const limits = s.carbon != null && s.nuclear ? "a carbon price and the first nuclear plants" : s.carbon != null ? "a carbon price" : "the first nuclear plants";
        const which = windUntested && weatherUntested ? "The wind build pace and weather year sliders aren't"
          : windUntested ? "The wind build pace slider isn't" : "The weather year slider isn't";
        const inS0 = s.carbon == null && !s.nuclear;
        const msg = !inS0 ? `${which} available yet with ${limits}: still being checked.`
          : bothUntested ? "The wind build pace and weather year sliders aren't available together yet: still being checked."
          : `${which} available yet: still being checked.`;
        delete el("sl-answer").dataset.cost;
        el("sl-how").hidden = true;  // no answer, so no line on how close it is
        el("sl-exact").hidden = true;
        show("—", untested ? msg : beyond !== null ? beyondWords(beyond, s)
          : NOT_READY[setOf(s)] || "These settings aren't available yet: they are still being checked.", "");
        return;
      }
      const est = est0;
      const avg = base * est.reported / D.base_reported;
      const d = avg - base;
      const pct = (est.reported / D.base_reported - 1) * 100;
      el("sl-answer").dataset.cost = avg.toFixed(2);  // to the cent, for checking other tools against the page
      show(`$${fmt(avg, 1)}`, Math.abs(d) < 0.05 ? `The same as CSIRO's $${fmt(base, 1)}`
        : `$${fmt(Math.abs(d), 1)} ${d > 0 ? "more" : "less"} than CSIRO's $${fmt(base, 1)} (${pct > 0 ? "+" : "−"}${fmt(Math.abs(pct), 1)}%)`,
        Math.abs(d) < 0.05 ? "" : d > 0 ? "sl-up" : "sl-down");
      // One line on how the figure was got: a full run at exactly these settings, or the estimate.
      const exact = ranInFull(D, s);
      el("sl-exact").hidden = !exact;
      el("sl-exact").textContent = "Our model was run in full at these settings.";
      el("sl-how").hidden = exact;
      const sure = closeness(D, s);
      el("sl-how").textContent = `An estimate from ${Object.keys(D.systems).length} grids our model has worked out in full. `
        + (sure.kind === "step" ? `The grid changes near these settings, so it could be out by about ${fmt(sure.z, 1)}%.`
          : sure.kind === "kind" ? `Tested against ${sure.n} full ${sure.n === 1 ? "run" : "runs"} with settings like these, it was within ${fmt(sure.z, 1)}%.`
          : sure.kind === "less" ? `Settings like these haven't been tested against full runs yet; where others have, it was within ${fmt(sure.z, 1)}%.`
            : sure.kind === "overall" ? `Tested against full runs, it was within ${fmt(sure.z, 1)}%.` : "How close it gets is still being checked.");
      const shown = mixAt(D, s, est.from);
      drawMix(shown.mix);
      el("sl-mix-help").textContent = (shown.weather2011 ? `The mix of the grid this cost comes from, worked out for 2011's weather. In ${s.weather}'s it would differ.`
        : "The mix of the grid this cost comes from.") + " Shares are rounded, so they may not add to 100%.";
    }

    // Each label's tick sits on its point. A label is centred on its tick unless that would
    // take it past either end of the track; then it runs inward from the tick instead. A label
    // wider than the whole track wraps across it. Real-world labels that would overlap go on
    // further rows, each with a longer tick. All rechecked whenever a track changes size or
    // comes into view (a hidden row has no size).
    const placed = new Map();
    const fit = typeof ResizeObserver === "function"
      ? new ResizeObserver((es) => { for (const e of es) { for (const [m, a] of placed) if (a[0] === e.target) place(m, ...a); stack(e.target); } })
      : null;
    function align(m, edge) {
      m.style.transform = { start: "translateX(-8px)", end: "translateX(calc(-100% + 8px))", mid: "translateX(-50%)" }[edge];
      m.style.setProperty("--tick", { start: "8px", end: "calc(100% - 8px)", mid: "50%" }[edge]);
    }
    function place(m, input, v, clampIt) {
      if (!placed.has(m) && fit) fit.observe(input);
      placed.set(m, [input, v, clampIt]);
      const lo = Number(input.min), hi = Number(input.max);
      const x = clampIt ? Math.min(hi, Math.max(lo, v)) : v;
      const pos = (x - lo) / (hi - lo);
      m.style.whiteSpace = ""; m.style.width = "";
      m.style.left = `calc(${(pos * 100).toFixed(3)}% + ${(8 - 16 * pos).toFixed(2)}px)`;
      align(m, pos < 0.12 ? "start" : pos > 0.88 ? "end" : "mid");
      if (!m.isConnected) return;
      const t = input.getBoundingClientRect();
      if (!t.width) return;
      const r = m.getBoundingClientRect();
      if (r.width > t.width) {
        m.style.whiteSpace = "normal"; m.style.width = `${t.width}px`; m.style.left = "0px"; m.style.transform = "none";
        m.style.setProperty("--tick", `${(8 + pos * (t.width - 16)).toFixed(1)}px`);
        return;
      }
      if (pos < 0.12 || pos > 0.88) return;
      if (r.left < t.left) align(m, "start");
      else if (r.right > t.right) align(m, "end");
    }
    function stack(input) {
      const host = input.parentElement;
      const ms = [...host.querySelectorAll(".sl-real:not(.sl-real-pin)")];
      for (const m of ms) { m.style.removeProperty("--top"); m.style.removeProperty("--lift"); m.style.zIndex = ""; }
      host.style.paddingBottom = "";
      if (!ms.length || !input.getBoundingClientRect().width) return;
      const rows = [], row = new Map();
      for (const [m, r] of ms.map((m) => [m, m.getBoundingClientRect()]).sort((a, b) => a[1].left - b[1].left)) {
        let k = rows.findIndex((rs) => !rs.some((q) => r.left < q.right + 6 && r.right + 6 > q.left));
        if (k < 0) k = rows.push([]) - 1;
        rows[k].push(r); row.set(m, k);
      }
      // A tick that would run through the word CSIRO stops just below it, and the labels drop a little to make room.
      const hostTop = host.getBoundingClientRect().top;
      const word = host.querySelector(".sl-mark");
      const wr = word && word.getBoundingClientRect();
      const tickX = (m) => m.getBoundingClientRect().left + (parseFloat(getComputedStyle(m, "::before").left) || 0);
      const under = new Set(wr && wr.width ? ms.filter((m) => { const x = tickX(m); return x > wr.left - 4 && x < wr.right + 4; }) : []);
      const wordBottom = wr && wr.width ? wr.bottom - hostTop : 41;
      const base = under.size ? Math.max(42, Math.round(wordBottom + 8)) : 42;
      const tops = [base];
      for (const rs of rows) tops.push(tops[tops.length - 1] + Math.max(...rs.map((r) => r.height)) + 6);
      // Upper labels sit in front, so a lower label's tick passes behind them.
      for (const [m, k] of row) {
        m.style.zIndex = String(20 - k);
        const lift = under.has(m) ? tops[k] - Math.round(wordBottom) - 11 : tops[k] - 42;
        if (tops[k] !== 42) m.style.setProperty("--top", `${tops[k]}px`);
        if (lift) m.style.setProperty("--lift", `${lift}px`);
      }
      if (rows.length > 1 || base !== 42) host.style.paddingBottom = `${44 + tops[rows.length] - tops[1] + base - 42}px`;
    }

    // What the first plants cost at these settings, and why nothing is added at a real build's own cost.
    function firstPlantsLine(s) {
      const line = el("sl-first-help");
      line.hidden = !s.nuclear;
      if (!s.nuclear) return;
      const c = firstPlants(D, s), kw = (k) => `$${fmt(c[k] / 1000, 0)}`;
      line.textContent = `First large plant ${kw("NucLarge|CNSW")}, second ${kw("NucLarge|SEV")}, small reactor ${kw("NucSMR|CSA")} per kW, grid connection included.`;
      const built = (D.real_world || []).find((r) => r.slider === "sl-nuccost" && r.sets && r.sets.nuclear === s.nuclear && r.at * 1000 === s.nuclear_cost);
      if (!built) return;
      line.append(` ${built.note} `, make("a", { href: built.link, target: "_blank", rel: "noopener" }, "Source"), ".");
    }

    function placeMarks() {
      // Tapping a mark, CSIRO's or a real-world one, moves its slider there.
      const move = (input, value) => { input.value = value; update(); };
      for (const m of document.querySelectorAll(".sl-mark")) {
        place(m, el(m.dataset.for), csiro[m.dataset.for]);
        m.addEventListener("click", () => move(el(m.dataset.for), csiro[m.dataset.for]));
      }
      for (const r of D.real_world || []) {
        const attrs = { type: "button", class: "sl-real", title: r.why };
        if (r.slider === "sl-nuc") {  // a word on one of the options, which it chooses
          const input = nucInput(r.step);
          if (!input) continue;
          input.nextElementSibling.append(" (", make("i", { class: "sl-real-word", title: r.why }, r.label), ")");
          continue;
        }
        const input = el(r.slider);
        if (!input || input.type !== "range") continue;
        const step = Number(input.step), lo0 = Number(input.min), hi0 = Number(input.max);
        const ok = (v) => { const k = (v - lo0) / step; return v >= lo0 - 1e-9 && v <= hi0 + 1e-9 && Math.abs(k - Math.round(k)) < 1e-6; };
        const at = r.slider === "sl-emis" && r.carbon ? CARBON.indexOf(r.carbon) + 1 : r.at;
        if (r.slider === "sl-emis" && r.carbon && at < 1) continue;
        if (!r.pin && r.slider !== "sl-emis" && ![r.at, r.from, r.to].filter((v) => v != null).every(ok)) continue;  // only where the slider reaches
        const a = make("button", Object.assign(attrs, { class: "sl-real" + (r.from != null ? " sl-real-band" : "") + (r.pin ? " sl-real-pin" : "") }),
          r.pin ? `${r.label} \u25B8` : r.label);
        // A range is set to its middle; one past the end of the slider's reach, to that end.
        const to = r.pin ? hi0 : r.from != null ? lo0 + Math.round(((r.from + r.to) / 2 - lo0) / step) * step : at;
        a.setAttribute("aria-label", `Set the slider to this real-world figure: ${r.label}. ${r.why}`);
        a.addEventListener("click", () => {
          if (r.sets && r.sets.nuclear) nucInput(r.sets.nuclear).checked = true;   // a real build's cost comes with the plants built
          move(input, to);
        });
        if (r.pin) {  // names no position: it sits past the end of the slider's reach
          input.parentElement.append(a);
        } else if (r.from != null) {
          const lo = Number(input.min), hi = Number(input.max);
          const p0 = (r.from - lo) / (hi - lo), p1 = (r.to - lo) / (hi - lo);
          const band = make("span", { class: "sl-band", "aria-hidden": "true" });
          band.style.left = `calc(${(p0 * 100).toFixed(3)}% + ${(8 - 16 * p0).toFixed(2)}px)`;
          band.style.width = `calc(${((p1 - p0) * 100).toFixed(3)}% - ${(16 * (p1 - p0)).toFixed(2)}px)`;
          input.parentElement.append(band);
          input.parentElement.append(a);
          place(a, input, (r.from + r.to) / 2);
        } else {
          input.parentElement.append(a);
          place(a, input, at);
        }
        input.parentElement.classList.add("sl-has-real");
      }
      for (const id of new Set((D.real_world || []).map((r) => r.slider))) if (el(id)) stack(el(id));
    }

    const n = Object.keys(D.systems).length, A = D.accuracy || {};
    el("sl-how-full").textContent = `We take the ${n} grids our model has worked out in full, price each at your settings, and show the cheapest. `
      + "It can come out above or below a full run of the model. "
      + (A.page_ok && A.aside_count ? `Of ${A.aside_count} full runs kept aside to test it, ${A.aside_within_1pct} were within 1% and the widest gap was ${fmt(A.aside_worst * 100, 1)}%. ` : "")
      + "With a carbon price the cost can jump from one grid to the next; beside a jump the estimate is less sure, and the line under the answer allows for that. "
      + "Cost is counted as CSIRO reports it, and as on the rest of this site: without carbon payments, and with coal at the price in CSIRO's report. "
      + "The mix shown is the stored grid's own, at the settings it was worked out at. Marks under each slider show CSIRO's setting and, where we found one, a real-world figure; tap one to set the slider there (a range, to its middle).";
    // Where each real-world mark comes from, once each.
    const from = el("sl-sources"), seen = new Set();
    for (const r of D.real_world || []) {
      if (seen.has(r.link)) continue;
      seen.add(r.link);
      const li = make("li", {}, `${(D.real_world || []).filter((x) => x.link === r.link).map((x) => x.label).join(", ")}: `);
      li.append(make("a", { href: r.link }, r.src), r.date ? `, ${r.date}` : "");
      from.append(li);
    }

    for (const input of document.querySelectorAll("#sl-form input")) input.addEventListener("input", update);
    for (const input of document.querySelectorAll('input[name="sl-nuc"]')) input.addEventListener("change", update);
    el("sl-reset").addEventListener("click", reset);
    el("sl-copy").addEventListener("click", () => {
      const note = el("sl-copied");
      const done = () => { note.textContent = "Link copied."; note.hidden = false; setTimeout(() => { note.hidden = true; }, 2500); };
      const manual = () => { note.textContent = `Copy this link: ${location.href}`; note.hidden = false; };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(location.href).then(done, manual);
      else manual();
    });
    placeMarks();
    for (const id in csiro) el(id).value = csiro[id];
    nucInput("none").checked = true;
    fromAddress();
    update();
  }

  document.addEventListener("DOMContentLoaded", () => {
    Promise.all([fetch("data/sliders.json").then((r) => r.json()), fetch("data/site.json").then((r) => r.json())])
      .then(([D, site]) => setup(D, site))
      .catch(() => { el("sl-answer").textContent = "—"; el("sl-how").textContent = "The settings data could not be loaded."; });
  });
})();
