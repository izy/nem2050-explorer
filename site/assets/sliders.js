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

  function nuclearFactor(D, s) {
    return s.nuclear_cost ? s.nuclear_cost / D.levers.nuclear_cost_csiro : 1;
  }

  // A technology's build cost at a setting (slider_prices.capex).
  function capex(D, s, t) {
    const base = (D.gen[t] || D.sto[t]).capex;
    if (t === D.levers.nuclear_technology && s.nuclear_cost) return base * s.nuclear_cost / D.levers.nuclear_cost_csiro;
    const x = s.renewables, ren = D.levers.renewables || {};
    if (x && ren[t]) return base + Math.abs(x) * ((x > 0 ? ren[t].high : ren[t].low) - base);
    return base;
  }

  function foakCost(D, s, gc) {
    const prem = (s.nuclear === "low" || s.nuclear === "high") ? D.levers.foak_premium[s.nuclear] : {};
    const nf = nuclearFactor(D, s);
    let total = 0;
    for (const k in D.foak) {
      const t = k.split("|")[0];
      const f = D.foak[k];
      const cost = f.cost * (prem[k] != null ? prem[k] : 1) * (t === D.levers.nuclear_technology ? nf : 1);
      total += f.cap * cost * gc[t] + f.cap * D.gen[t].fom;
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
  function setOf(s) {
    const noTarget = s.carbon != null;
    return noTarget ? (s.nuclear ? "S3" : "S1") : (s.nuclear ? "S2" : "S0");
  }

  function estimate(D, s) {
    const allowed = CANDIDATES[setOf(s)];
    let best = null, which = null;
    for (const id in D.systems) {
      const sy = D.systems[id];
      if (!allowed.includes(sy.set)) continue;
      const c = price(D, s, sy.sums);
      if (best === null || c < best) { best = c; which = id; }
    }
    return { cost: best, from: which };
  }

  // Cost as CSIRO reports it, as the cards show it: no carbon payments, coal at the report's price.
  function reported(D, s, m, total) {
    return total - m.emissions_t * (s.carbon || 0) - m.coal_gj * (D.levers.coal_price_solved - D.levers.coal_price_reported);
  }

  function estimateReported(D, s) {
    const e = estimate(D, s);
    return { cost: e.cost, reported: reported(D, s, D.systems[e.from].sums, e.cost), from: e.from };
  }

  function sameSetting(a, b) {
    const n = (x) => ({ rate: x.rate != null ? x.rate : 0.07, gas: x.gas != null ? x.gas : null, life: JSON.stringify(x.life || "csiro"),
      carbon: x.carbon != null ? x.carbon : null, nuclear: x.nuclear || null, nuclear_cost: x.nuclear_cost || null,
      tx: x.tx && x.tx !== 1 ? x.tx : null, renewables: x.renewables || null });
    const p = n(a), q = n(b);
    const close = (u, v) => (u === null || v === null) ? u === v : Math.abs(u - v) <= 1e-9 * Math.max(1, Math.abs(u));
    return close(p.rate, q.rate) && close(p.gas, q.gas) && p.life === q.life && close(p.carbon, q.carbon)
      && p.nuclear === q.nuclear && close(p.nuclear_cost, q.nuclear_cost) && close(p.tx, q.tx) && close(p.renewables, q.renewables);
  }

  const api = { annuity, conversions, capex, price, estimate, estimateReported, reported, setOf, sameSetting };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  // ---------------------------------------------------------------- the page
  const LIFE = [["cap25", "25 years at most"], ["csiro", "CSIRO's: 20 to 40 years"], [{ plus: 5 }, "5 years longer"], [{ plus: 10 }, "10 years longer"]];
  const NUC = [[null, "Not built"], ["low", "Built, no extra cost for being first"], ["csiro", "Built, CSIRO's extra cost for being first (2025-26)"],
    ["high", "Built, a higher extra cost for being first"]];
  const CARBON = [];
  for (let c = 0; c <= 510; c += 10) CARBON.push(c);
  for (const c of [35, 40, 316, 517]) if (!CARBON.includes(c)) CARBON.push(c);
  CARBON.sort((a, b) => a - b);

  const el = (id) => document.getElementById(id);
  const fmt = (x, d) => x.toLocaleString("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });

  function setup(D, site) {
    const gasCsiro = D.gen[D.levers.gas_technologies[0]].fuel_price;
    const gasLow = 9.3386865119637, gasHigh = 17.44741429983381;  // GenCost's low and high 2050 gas prices (C13)
    const nucCsiro = D.levers.nuclear_cost_csiro / 1000;
    const base = site.base.average_cost;
    const csiro = { "sl-rate": D.scalars.DiscountRate * 100, "sl-gas": gasCsiro, "sl-life": 1, "sl-emis": 0, "sl-nuc": 0, "sl-nuccost": nucCsiro,
      "sl-tx": 1, "sl-ren": 0 };
    const ready = D.ready || {};
    el("sl-tx-row").hidden = !ready.tx;
    el("sl-ren-row").hidden = !ready.renewables;
    el("sl-emis").min = 0;
    el("sl-emis").max = CARBON.length;
    el("sl-emis").step = 1;

    function reset() { for (const id in csiro) el(id).value = csiro[id]; update(); }

    function setting() {
      const s = {};
      const rate = Number(el("sl-rate").value);
      if (Math.abs(rate - csiro["sl-rate"]) > 1e-9) s.rate = rate / 100;
      const g = Number(el("sl-gas").value);
      if (Math.abs(g - gasCsiro) > 0.005) s.gas = g <= 9.34 ? gasLow : g >= 17.45 ? gasHigh : g;
      s.life = LIFE[Number(el("sl-life").value)][0];
      const e = Number(el("sl-emis").value);
      if (e > 0) s.carbon = CARBON[e - 1];
      s.nuclear = NUC[Number(el("sl-nuc").value)][0];
      const nc = Number(el("sl-nuccost").value);
      if (s.nuclear && Math.abs(nc - nucCsiro) > 1) s.nuclear_cost = nc * 1000;
      const tx = Number(el("sl-tx").value);
      if (ready.tx && Math.abs(tx - 1) > 1e-9) s.tx = tx;
      const ren = Number(el("sl-ren").value);
      if (ready.renewables && Math.abs(ren) > 1e-9) s.renewables = ren;
      return s;
    }

    function update() {
      const s = setting();
      el("sl-rate-out").textContent = `${fmt(Number(el("sl-rate").value), 1)}% a year`;
      el("sl-gas-out").textContent = `$${fmt(Number(el("sl-gas").value), 2)} per GJ`;
      el("sl-life-out").textContent = LIFE[Number(el("sl-life").value)][1];
      el("sl-emis-out").textContent = s.carbon == null ? "CSIRO's rule: fossil fuels make 30% of power" : `No 30% rule; carbon price $${fmt(s.carbon, 0)} a tonne`;
      el("sl-nuc-out").textContent = NUC[Number(el("sl-nuc").value)][1];
      el("sl-nuccost-out").textContent = `$${fmt(Number(el("sl-nuccost").value), 0)} per kW`;
      el("sl-tx-out").textContent = `${fmt(Number(el("sl-tx").value), 2)} times CSIRO's`;
      const rx = Number(el("sl-ren").value);
      el("sl-ren-out").textContent = Math.abs(rx) < 1e-9 ? "CSIRO's" : rx <= -1 ? "GenCost's lowest" : rx >= 1 ? "GenCost's highest"
        : `${fmt(Math.abs(rx) * 100, 0)}% of the way to GenCost's ${rx < 0 ? "lowest" : "highest"}`;
      el("sl-ren-help").textContent = `Solar $${fmt(capex(D, { renewables: rx }, "SolLargePV") / 1000, 0)} and onshore wind $${fmt(capex(D, { renewables: rx }, "WindOn") / 1000, 0)} per kW; `
        + `2-hour batteries $${fmt(capex(D, { renewables: rx }, "BattStor02") / 1000, 0)} per kWh. Lowest and highest are GenCost's Global NZE by 2050 and Current policies paths.`;
      el("sl-nuccost").disabled = !s.nuclear;
      el("sl-nuccost-row").classList.toggle("sl-off", !s.nuclear);
      el("sl-nuccost-help").textContent = s.nuclear ? "Dollars per kilowatt for a large plant; the first plants' costs move with it."
        : "Only matters if the first nuclear plants are built.";
      const open = !D.sets_ready || D.sets_ready[setOf(s)] !== false;
      el("sl-exact").hidden = true;
      if (!open) {
        el("sl-answer").textContent = "—";
        el("sl-diff").className = "sl-diff";
        el("sl-diff").textContent = "A carbon price together with the first nuclear plants isn't available yet: it is still being checked.";
        return;
      }
      const est = estimateReported(D, s);
      const avg = base * est.reported / D.base_reported;
      const d = avg - base;
      el("sl-answer").textContent = `$${fmt(avg, 1)}`;
      const pct = (est.reported / D.base_reported - 1) * 100;
      el("sl-diff").textContent = Math.abs(d) < 0.05 ? `The same as CSIRO's $${fmt(base, 1)}`
        : `$${fmt(Math.abs(d), 1)} ${d > 0 ? "more" : "less"} than CSIRO's $${fmt(base, 1)} (${pct > 0 ? "+" : "−"}${fmt(Math.abs(pct), 1)}%)`;
      el("sl-diff").className = "sl-diff " + (Math.abs(d) < 0.05 ? "" : d > 0 ? "sl-up" : "sl-down");
      const exact = Object.values(D.systems).some((sy) => sy.setting && sameSetting(sy.setting, s));
      el("sl-exact").hidden = !exact;
      el("sl-exact").textContent = "Our model was run in full at these settings.";
    }

    function placeMarks() {
      for (const m of document.querySelectorAll(".sl-mark")) {
        const input = el(m.dataset.for);
        const v = csiro[m.dataset.for];
        const pos = (v - Number(input.min)) / (Number(input.max) - Number(input.min));
        m.style.left = `calc(${(pos * 100).toFixed(3)}% + ${(8 - 16 * pos).toFixed(2)}px)`;
      }
    }

    const acc = D.accuracy;
    const n = Object.keys(D.systems).length;
    const within = acc && acc.shown_worst != null ? Math.max(0.1, Math.ceil(acc.shown_worst * 1000) / 10) : null;
    el("sl-how").textContent = acc && acc.page_ok
      ? `How this is worked out: we take the ${n} grids our model has worked out in full, price each at your settings, and show the cheapest. It can come out a little above or below a full run of the model: on ${acc.shown_count} full runs kept aside to test it, it was within ${fmt(within, 1)}%.`
      : `How this is worked out: we take the ${n} grids our model has worked out in full, price each at your settings, and show the cheapest. It can come out a little above or below a full run of the model. How close it gets is still being checked.`;
    for (const input of document.querySelectorAll("#sl-form input")) input.addEventListener("input", update);
    el("sl-reset").addEventListener("click", reset);
    placeMarks();
    reset();
  }

  document.addEventListener("DOMContentLoaded", () => {
    Promise.all([fetch("data/sliders.json").then((r) => r.json()), fetch("data/site.json").then((r) => r.json())])
      .then(([D, site]) => setup(D, site))
      .catch(() => { el("sl-answer").textContent = "—"; el("sl-how").textContent = "The settings data could not be loaded."; });
  });
})();
