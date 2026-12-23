// The 2050 model: one tool of the MCP server (see index.js). It answers from the Try it page's own code and data
// (site/assets/explorer-model.js, site/data/sliders.json), bundled into this Worker, so its answer is the page's to the figure.
// They are loaded at the first question to this tool, so the Worker starts no slower for everyone else.
let loading = null;
const load = () => loading || (loading = (async () => {
  const [{ default: ExplorerModel }, { default: D }] = await Promise.all([import("../../../site/assets/explorer-model.js"), import("../../../site/data/sliders.json", { with: { type: "json" } })]);
  return { model: ExplorerModel.create(D), D };
})());

// The data site is put online when something in nemdata/ changes, and these files are outside it. So this mark is their
// fingerprint: tests/test_more_model_2050.py fails when they change until it's updated here, which puts the new ones online.
export const MODEL_FILES = "f3973a6e4ceb";

// Each setting under a name that says what it is, with the page's own name for it and, where the page's code uses short words, plain ones.
const LIFE = { csiro: "csiro", at_most_25_years: "cap25", real_world: "by_record", plus_5_years: "plus5", plus_10_years: "plus10" };
const NUCLEAR = { not_built: "none", built_no_extra_first_cost: "low", built_csiro_first_cost: "csiro", built_higher_first_cost: "high" };
const NAMES = { borrowing_rate: "rate", gas_price: "gas", plant_life: "life", carbon_price: "carbon", nuclear: "nuclear", nuclear_cost: "nuclear_cost",
  transmission_cost: "tx", renewables_cost: "renewables", wind_pace: "wind", weather_year: "weather" };
const WORDS = { plant_life: LIFE, nuclear: NUCLEAR };
const PLAIN = Object.fromEntries(Object.entries(NAMES).map(([plain, page]) => [page, plain]));
const plainWord = (name, v) => (WORDS[name] ? Object.keys(WORDS[name]).find((k) => WORDS[name][k] === v) : v);

// What each setting can be, and CSIRO's own; the tests hold these to the page's.
export const RANGE = { borrowing_rate: [3, 10], gas_price: [9.34, 17.45], carbon_price: [0, 517], nuclear_cost: [6700, 31000], transmission_cost: [0.75, 2], renewables_cost: [-1, 1], weather_year: [2011, 2025] };
export const PACES = [1.5, 1.3];
export const CSIRO = { borrowing_rate: 7, gas_price: 13.39, plant_life: "csiro", carbon_price: "none: fossil fuels make 30% of the power customers use", nuclear: "not_built", nuclear_cost: 9606,
  transmission_cost: 1, renewables_cost: 0, wind_pace: "no limit", weather_year: 2011 };
const UNIT = { borrowing_rate: "% a year", gas_price: "$ per GJ", carbon_price: "$ a tonne of CO2-e", nuclear_cost: "$ per kW", transmission_cost: "times CSIRO's cost",
  renewables_cost: "-1 is GenCost's lowest, 0 CSIRO's, 1 GenCost's highest", wind_pace: "GW a year" };
const ABOUT = {
  borrowing_rate: "The yearly return needed on money spent building the grid.",
  gas_price: "From GenCost's low to high 2050 price.",
  plant_life: "How many years each plant's cost is spread over. Longer means smaller yearly repayments.",
  carbon_price: "CSIRO fixes fossil fuels at 30% of the power customers use. A price, $0 included, drops that rule and charges for emissions instead. The cost given leaves out the carbon payments themselves.",
  nuclear: "Nuclear power is banned in Australia, and CSIRO's 2026-27 runs leave it out. CSIRO's extra cost for being first is the one its 2025-26 runs put on the first three plants.",
  nuclear_cost: "For a large plant, before interest during construction. Only counts when the first nuclear plants are built.",
  transmission_cost: "New lines between regions and to renewable energy zones, together.",
  renewables_cost: "Solar, wind and batteries move together between GenCost's lowest and highest 2050 costs.",
  wind_pace: "The most new onshore wind built in a year. CSIRO sets no limit; its grid builds about 1.8 GW a year.",
  weather_year: "The sun, wind and demand of one year on record.",
};
// The build costs at the lowest, CSIRO's and highest settings, from the page's data.
function buildCosts(D) {
  const at = (side) => { const k = (t) => `$${Math.round((side ? D.levers.renewables[t][side] : (D.gen[t] || D.sto[t]).capex) / 1000).toLocaleString("en-AU")}`;
    return `solar ${k("SolLargePV")} and onshore wind ${k("WindOn")} per kW, 2-hour batteries ${k("BattStor02")} per kWh`; };
  return ` Lowest: ${at("low")}. CSIRO's: ${at()}. Highest: ${at("high")}.`;
}

const NOTE = "This is a model's answer, not a forecast: the lowest cost the model finds within the limits and assumptions it is given. It is an independent replication "
  + "of the system model behind CSIRO's draft GenCost 2026-27, checked against CSIRO's published figures and not peer-reviewed.";
const COVERS = "$/MWh, in 2026 dollars. It covers large power stations, wind and solar farms, storage, fuel and new transmission lines, and leaves out poles and wires, retail costs and rooftop solar, so it isn't a household bill";
const SOURCE = "CSIRO, GenCost 2026-27 consultation draft and the data of its system model (CC BY 4.0). Replication and estimates: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by CSIRO.";

// The figures in the page's own words ("$18.3 more than CSIRO's $127.4 (+14.4%)"), so both round the same way.
const figure = (words) => Number(words.replace(/[$,+]/g, "").replace("\u2212", "-"));
function apart(words) {
  const m = /^\$([\d.,]+) (more|less) than .*\(([^)%]+)%\)$/.exec(words);
  return m ? { difference: (m[2] === "less" ? -1 : 1) * figure(m[1]), difference_pct: figure(m[3]) } : { difference: 0, difference_pct: 0 };
}

// One real-world figure as the page marks it. A real nuclear plant's cost already counts being first, so the page builds it with nothing added.
function mark(D, name, m) {
  const real = (D.real_world || []).find((r) => r.label === m.label && r.why === m.about) || {};
  const value = m.value === null ? "no carbon price" : m.value === undefined ? undefined : typeof CSIRO[name] === "number" || UNIT[name] ? Number(m.value) : plainWord(name, m.value);
  return { label: m.label, ...(value !== undefined ? { value } : {}), ...(m.from != null ? { from: m.from, to: m.to } : {}), ...(m.beyond ? { beyond: m.beyond } : {}),
    ...(real.sets && real.sets.nuclear ? { used_with: { nuclear: plainWord("nuclear", real.sets.nuclear) } } : {}),
    about: [m.about.replace(/\(C\d+ \w+, /g, "("), real.note].filter(Boolean).join(" "), source: m.source, ...(m.date ? { date: m.date } : {}), link: m.link };
}

function offered({ model, D }) {
  const offer = Object.fromEntries(model.describe().settings.map((s) => [s.name, s]));
  return Object.entries(NAMES).map(([name, page]) => {
    const s = offer[page];
    return { setting: name, name: s.label, about: ABOUT[name] + (name === "renewables_cost" ? buildCosts(D) : ""), ...(UNIT[name] ? { unit: UNIT[name] } : {}), csiro: CSIRO[name],
      ...(RANGE[name] ? { lowest: RANGE[name][0], highest: RANGE[name][1] } : {}), ...(s.step && s.step !== 1 ? { step: s.step } : {}), ...(name === "carbon_price" ? { steps: s.choices.filter((v) => v != null) } : {}),
      ...(WORDS[name] ? { choices: Object.fromEntries(Object.entries(WORDS[name]).map(([k, v]) => [k, s.words[v]])) } : {}), ...(name === "wind_pace" ? { choices: PACES } : {}),
      real_world: s.marks.map((m) => mark(D, name, m)) };
  });
}

export default function add(kit) {
  const { AskError } = kit;
  const range = (name) => ({ type: "number", minimum: RANGE[name][0], maximum: RANGE[name][1] });
  const between = (name) => `${RANGE[name][0]} to ${RANGE[name][1]}`;

  kit.CHECK.model_2050 = (a) => {
    for (const [name, [lo, hi]] of Object.entries(RANGE)) {
      if (a[name] == null) continue;
      if (typeof a[name] !== "number" || !Number.isFinite(a[name])) throw new AskError(`${name} must be a number.`);
      if (a[name] < lo || a[name] > hi) throw new AskError(`${name} goes from ${lo} to ${hi}${UNIT[name] ? ` (${UNIT[name]})` : ""}, as on the Try it page.`);
    }
  };

  kit.tool("model_2050", "The 2050 grid model",
    "What Australia's main grid could cost in 2050, and what it would run on, with CSIRO's GenCost assumptions changed one at a time or together: borrowing costs, gas price, "
    + "how long plants are paid off over, a carbon price, the first nuclear plants and their cost, transmission line costs, solar, wind and battery costs, how fast wind farms are "
    + "built, and the year's weather. For example: what if borrowing cost 8% and transmission lines cost twice as much? The same answer as the Try it page on gencost2050.au. "
    + "Anything left out stays as CSIRO has it. With no arguments: CSIRO's case, what each setting can be, and real-world figures to compare them with. "
    + "It is an independent replication of CSIRO's draft GenCost 2026-27 model, not a forecast. For today's grid and the past, use the other tools.",
    {
      borrowing_rate: { ...range("borrowing_rate"), description: `Cost of borrowing (discount rate), % a year: ${between("borrowing_rate")}, in steps of 0.5. CSIRO: 7.` },
      gas_price: { ...range("gas_price"), description: `Gas price, $ per GJ: ${between("gas_price")}. CSIRO: ${CSIRO.gas_price}.` },
      plant_life: { type: "string", enum: Object.keys(LIFE), description: "How long power plants are paid off over. csiro: 20 to 40 years by plant type; at_most_25_years; real_world: coal, gas and hydrogen engines 40 years, nuclear and pumped hydro 60, others as CSIRO; plus_5_years and plus_10_years: every plant's life longer." },
      carbon_price: { ...range("carbon_price"), description: `How emissions are limited. A carbon price in $ a tonne, ${between("carbon_price")}, replaces CSIRO's rule that fossil fuels make 30% of the power customers use. Leave out to keep that rule; 0 means neither the rule nor a price.` },
      nuclear: { type: "string", enum: Object.keys(NUCLEAR), description: "The first nuclear plants. not_built (CSIRO's), or built with no extra cost for being first, with CSIRO's extra cost, or with a higher one." },
      nuclear_cost: { ...range("nuclear_cost"), description: `Nuclear build cost, $ per kW for a large plant: ${between("nuclear_cost")}. CSIRO: ${CSIRO.nuclear_cost}. Only counts when nuclear is one of the built choices.` },
      transmission_cost: { ...range("transmission_cost"), description: `Cost of new transmission lines, times CSIRO's: ${between("transmission_cost")}, in steps of 0.05. 2 is twice as much. CSIRO: 1.` },
      renewables_cost: { ...range("renewables_cost"), description: "Solar, wind and battery build costs, moved together: -1 is GenCost's lowest, 0 CSIRO's, 1 GenCost's highest, in steps of 0.05." },
      wind_pace: { type: "number", enum: PACES, description: "How fast wind farms are built: a limit on new onshore wind, in GW a year: 1.5 or 1.3. Leave out for no limit, as CSIRO has it." },
      weather_year: { type: "integer", minimum: RANGE.weather_year[0], maximum: RANGE.weather_year[1], description: `Which year's weather: ${RANGE.weather_year.join(" to ")}. CSIRO: 2011.` },
    }, [], async (env, args) => {
      const given = Object.entries(args).filter(([, v]) => v != null);
      const asked = Object.fromEntries(given.map(([k, v]) => [NAMES[k], WORDS[k] ? WORDS[k][v] : k === "wind_pace" || k === "weather_year" ? String(v) : v]));
      const page = await load(), a = page.model.answer(asked);
      if (!a.ok) throw new AskError(a.why);
      const changed = Object.fromEntries(a.changed.map((c) => [PLAIN[c.name], c])), moved = Object.fromEntries(a.moved.map((m) => [PLAIN[m.name], m]));
      const notes = Object.entries(moved).filter(([name]) => name !== "gas_price" || changed.gas_price).map(([name, m]) => `${name} moves in steps, as on the page: ${m.asked} became ${m.used}.`);
      if (args.nuclear_cost != null && !changed.nuclear) notes.push("nuclear_cost changed nothing here: it only counts when the first nuclear plants are built (nuclear).");
      if (a.no_clear_change) notes.push(`The estimate could be out by about ${a.within_pct}%, so this is no clear change from CSIRO's answer.`);
      if (a.mix_note) notes.push(a.mix_note);
      const settings = Object.keys(NAMES).map((name) => ({ setting: name, used: changed[name] ? (moved[name] ? moved[name].used : args[name]) : CSIRO[name], csiro: CSIRO[name],
        ...(changed[name] && moved[name] ? { asked: moved[name].asked } : {}), ...(UNIT[name] ? { unit: UNIT[name] } : {}), changed: Boolean(changed[name]), ...(changed[name] ? { in_words: `${changed[name].label}: ${changed[name].value} (CSIRO: ${changed[name].csiro})` } : {}) }));
      return {
        answer: { average_cost: figure(a.shown), csiro_average_cost: Number(a.csiro.toFixed(1)), ...apart(a.difference), in_words: a.difference,
          basis: a.basis, how_close: a.how_close.replace(/^How sure: /, "").replace(/^./, (c) => c.toUpperCase()), could_be_out_by_pct: a.within_pct,
          mix_pct: Object.fromEntries(Object.entries(a.mix_pct).map(([k, v]) => [k.toLowerCase(), v])), settings, ...(notes.length ? { notes } : {}), link: a.link,
          ...(given.length ? {} : { settings_on_offer: offered(page) }), source: SOURCE },
        definitions: { average_cost: `the average cost of electricity in 2050 at these settings: ${COVERS}`, csiro_average_cost: "the same at CSIRO's settings: its 2026-27 draft case with 70% renewables, the lowest cost of the thirteen mixes it ran",
          difference: "$/MWh: above zero, dearer than CSIRO's figure; below zero, cheaper", difference_pct: "the same as a percentage of CSIRO's figure",
          basis: "full model run: the model was run in full at exactly these settings. estimate: the grids it has worked out in full are priced at these settings and the cheapest is taken, which can come out a little above or below a full run",
          how_close: "how the figure was got, and how close estimates like it have come to full runs", could_be_out_by_pct: "percent of the cost, either way; 0 for a full model run",
          mix_pct: "percent of the electricity made in 2050 by each source, in the grid this cost comes from; sources under 0.5% are left out. It counts everything made, including spare wind and solar output and power lost in storage, while CSIRO's 30% rule counts what customers use, so coal and gas come to a little under 30% here. hydrogen: engines burning hydrogen",
          settings: "every setting used, beside CSIRO's; changed says which ones differ; asked is given where a setting moves in steps and the step nearest what was asked was used", link: "the same settings on the Try it page",
          settings_on_offer: "what each setting can be: CSIRO's value, the range or choices, and the real-world figures the page marks, with their sources", real_world: "a value or range (from, to) at the setting's own units; beyond means it lies past the end of the range; used_with: what the page sets with it",
          source: "whose model and data this is" },
        note: NOTE, page: a.link,
      };
    });
}
