"use strict";
// The ask box on the sliders page (sliders.html). A visitor types what they want modelled; fixed rules,
// run here in the browser, read it as slider settings; the page shows that reading, with CSIRO's setting
// on each line, and answers only after the visitor confirms it. The answer is the sliders' own estimate
// (sliders.js), shown with each change on its own in both directions and how sure it is.
// The typed words never leave the browser and are never put in the page address: only the confirmed
// settings are, in the sliders' own address format. tests/test_ask.py checks the readings and the wording.
(function () {
  // ------------------------------------------------------------ the words the page shows
  // Kept together so tests/test_ask.py can check none of them takes a side.
  const TEXT = {
    title: "Ask in your own words",
    label: "What do you want modelled?",
    placeholder: "What if borrowing cost 5% and transmission lines cost twice as much?",
    read: "Read it",
    examples: "For example:",
    privacy: "Fixed rules read your words in your browser. When they can't, your words go to an AI that Cloudflare runs for this site, which can only pick slider settings. What you type isn't kept.",
    reading: "Reading your question…",
    aiLate: "The AI reader didn't answer in time, so this is what the fixed rules read.",
    aiOff: "The AI reader isn't available just now, so this is what the fixed rules read.",
    aiRead: "An AI read this where the fixed rules couldn't. It can only pick slider settings: check each line before you go on.",
    heading: "Here's how we read your question",
    everythingElse: "Everything else stays at CSIRO's settings.",
    nothingChanged: "Everything stays at CSIRO's settings.",
    yes: "Yes, show the answer",
    notQuite: "Not quite",
    notQuiteHint: "Try other words, or set the sliders below yourself.",
    nearest: "Show the nearest the sliders reach",
    outside: (lo, hi) => `outside the range this slider covers (${lo} to ${hi})`,
    rounded: "rounded to the slider's nearest step",
    unread: (bits) => `We couldn't read this part: ${bits}.`,
    asked: "You asked for",
    askedNearest: "The nearest the sliders reach",
    answer: (avg, d, base, pct) => Math.abs(d) < 0.05
      ? `With these settings, the 2050 grid costs ${avg} per MWh, the same as CSIRO's ${base}.`
      : `With these settings, the 2050 grid costs ${avg} per MWh, ${d} than CSIRO's ${base} (${pct}).`,
    noClear: (z) => `The estimate could be out by about ${z}%, so that's no clear change from CSIRO's answer.`,
    notReady: "These settings aren't on the sliders yet: they're still being checked.",
    eachWay: "Each change on its own, both ways",
    forComparison: "for comparison,",
    sure: (z, n) => `How sure: tested against ${n} full ${n === 1 ? "run" : "runs"} with settings like these, within ${z}%.`,
    sureFull: "How sure: our model was run in full at these settings.",
    sureStep: (z) => `How sure: the grid changes near these settings, so the estimate could be out by about ${z}%.`,
    sureOverall: (z) => `How sure: tested against full runs kept aside, within ${z}% across every kind of setting tested.`,
    lessSure: (z) => `How sure: less sure. This combination hasn't been tested against full runs yet; across the kinds that have, the estimate was within ${z}%.`,
    firstPlants: (a, b, c) => `First large plant ${a}, second ${b}, small reactor ${c} per kW, grid connection included.`,
    sureUnknown: "How sure: how close the estimate gets is still being checked.",
    again: "Ask something else",
    moved: "You've changed the settings since; the answer beside the sliders is for the settings now.",
    reply: {
      empty: "Type what you'd like to change, for example a discount rate, a gas price or a carbon price.",
      unread: "We couldn't read that.",
      smr: "The model's first nuclear plants are two large ones and one 600 MW small reactor, built together, so a small reactor can't be chosen on its own. Try “with nuclear”.",
      bills: "The explorer works out what the 2050 grid costs to build and run, not household bills.",
      now: "That's about the grid now. The explorer models the grid in 2050.",
      years: "The model is Australia's main grid in 2050, so other years aren't on the sliders.",
      places: "The model is Australia's main grid (the NEM) in 2050, so other places aren't on the sliders.",
      windfaster: "Building wind faster isn't on the sliders: CSIRO's settings already put no limit on how fast wind farms are built. The wind build pace slider only slows it, to 1.3 or 1.5 GW a year.",
      retire: "Retiring plants early isn't tested yet. The nearest slider is how long power plants are paid off over: “25 years at most” pays new plants off sooner, but doesn't close old ones.",
      coal: "Keeping coal plants open longer isn't tested yet. The nearest slider is how long power plants are paid off over (every life 5 or 10 years longer, or real-world lives): it spreads what new plants cost over more years, and doesn't keep old coal running.",
      untested: "The explorer doesn't test that yet. The reality check lists the arguments its tests don't cover yet, two from each side.",
      untestedLink: "See what isn't covered yet",
      allowed: (base) => `Allowed but not required, our model builds no nuclear at CSIRO's costs, so the number stays at ${base}. To see what the first plants would cost, choose one of the “Built” options on the sliders, or ask “build nuclear”.`,
      nonuclear: "Nuclear power is banned in Australia, and CSIRO's settings already leave it out. That's where the sliders start.",
      nocarbon: "CSIRO's settings have no carbon price: they hold fossil fuels to 30% of power instead. That's where the sliders start.",
      weather: "CSIRO's year, 2011, is already the dearest of the 15 years tested, 2011 to 2025. The weather slider's Median and Easiest marks show 2012 and 2019; or name any of the 15.",
      target: "The sliders keep CSIRO's rule (fossil fuels make 30% of power) or swap it for a carbon price. Other targets aren't on the sliders.",
      view: "The explorer shows what changes when an assumption changes; it doesn't take sides. Try a change to one of the sliders.",
      hidden: "That slider isn't shown yet: it's still being checked.",
    },
    sharedSlider: "Solar, wind and batteries move together on this slider.",
    notApart: "Solar, wind and batteries move together here, so one can't be changed on its own. This is the nearest: all three move.",
    vague: (word, what) => `We read “${word}” as ${what}. Change it on the sliders if you meant something else.`,
    nocarbon: "No carbon price: CSIRO's settings have none (they hold fossil fuels to 30% of power), so that stays.",
    typedPrice: "Read as every large plant at this price, the first ones included. To add CSIRO's extra cost for being first, ask for it, or choose it on the sliders.",
    allowed: "Nuclear allowed but not required: at CSIRO's settings our model builds none, so it stays out here. To see what the first plants would cost, choose one of the “Built” options.",
    allowedPriced: "Allowing nuclear isn't building it, but the sliders can only price the first plants once they're built, so that's what this shows.",
    threePlants: "The model's first nuclear plants are three built together, two large ones and one 600 MW small reactor, so one can't be chosen on its own. This is the nearest: all three.",
    nonuclear: "No nuclear plants: CSIRO's settings already leave them out, so that stays.",
    weatherWhich: (lo, hi) => `Which year's weather? The slider has each year from ${lo} to ${hi}.`,
  };

  const EXAMPLES = ["a 5% discount rate", "nuclear plants at $12,000 a kilowatt", "solar and wind at GenCost's lowest costs",
    "a carbon price of $100 a tonne", "gas at $15 a gigajoule", "transmission lines costing twice as much"];

  // ------------------------------------------------------------ what the sliders reach
  const GAS_LOW = 9.3386865119637, GAS_HIGH = 17.44741429983381;  // as sliders.js: GenCost's low and high 2050 gas prices
  const LIFE_VALUE = { cap25: "cap25", csiro: "csiro", by_record: "by_record", plus5: { plus: 5 }, plus10: { plus: 10 } };
  const LIFE_WORDS = { cap25: "25 years at most", csiro: "CSIRO's: 20 to 40 years",
    by_record: "Real-world lives: coal, gas and hydrogen engines 40 years, nuclear and pumped hydro 60, others as CSIRO",
    plus5: "Every life 5 years longer", plus10: "Every life 10 years longer" };
  const NUC_WORDS = { none: "Not built", low: "Built, no extra cost for being first", csiro: "Built, at CSIRO's extra cost for being first",
    high: "Built, the first costing more" };
  const NUC_SHORT = { low: "no extra cost for being first", csiro: "CSIRO's extra cost for being first", high: "the first costing more" };
  const LIFE_SHORT = { cap25: "25 years at most", csiro: "CSIRO's lives", by_record: "real-world lives", plus5: "every life 5 years longer",
    plus10: "every life 10 years longer" };
  const LABEL = { rate: "Cost of borrowing (discount rate)", gas: "Gas price", life: "How long power plants are paid off over",
    carbon: "How emissions are limited", nuclear: "The first nuclear plants", nuclear_cost: "Nuclear build cost",
    tx: "Cost of new transmission lines", renewables: "Solar, wind and battery build costs",
    wind_cap: "How fast wind farms are built", weather: "Which year's weather" };
  // The wind pace slider's steps (sliders.js WIND), by their address value.
  const WIND_STEPS = { "1.5": 36000, "1.3": 31200 };

  function carbonSteps(D) {
    const c = [];
    for (let v = 0; v <= 510; v += 10) c.push(v);
    for (const v of [35, 40, 316, 517]) if (!c.includes(v)) c.push(v);
    // and each real-world carbon price shown as a stop (sliders.js)
    for (const r of (D && D.real_world) || []) if (r.slider === "sl-emis" && r.carbon && !c.includes(r.carbon)) c.push(r.carbon);
    return c.sort((a, b) => a - b);
  }

  function context(D, site) {
    const nr = D.nuclear_cost_range || [6700, 24000];
    return {
      D, base: site.base.average_cost,
      csiro: { rate: D.scalars.DiscountRate * 100, gas: D.gen[D.levers.gas_technologies[0]].fuel_price, life: "csiro", carbon: null,
        nuclear: "none", nuclear_cost: D.levers.nuclear_cost_csiro / 1000, tx: 1, renewables: 0, wind_cap: null, weather: "2011" },
      range: { rate: [3, 10, 0.5], gas: [9.34, 17.45, 0.01], nuclear_cost: [nr[0], nr[1], 1], tx: [0.75, 2, 0.05], renewables: [-1, 1, 0.05] },
      carbon: carbonSteps(D),
      life: D.life_steps || ["cap25", "csiro", "plus5", "plus10"],
      ready: D.ready || {},
      marks: (D.real_world || []).filter((r) => r.slider === "sl-nuccost" && r.at != null),
    };
  }

  // ------------------------------------------------------------ reading the words
  const NUM = String.raw`(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)`;
  const SCALE = String.raw`(?:\s?(k|thousand|m|million|bn|billion)\b)?`;
  const WORD_NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15,
    twenty: 20, "twenty-five": 25, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90, hundred: 100 };

  function normalise(text) {
    let t = " " + String(text || "").toLowerCase() + " ";
    t = t.replace(/[\u2018\u2019\u02bc`]/g, "'").replace(/[\u2013\u2014\u2212]/g, "-").replace(/\s+/g, " ");
    t = t.replace(/\b(a|au|aud)\s?\$/g, "$").replace(/\baud\s?(?=\d)/g, "$");
    t = t.replace(/\bper ?cent\b|\bpercent\b|\bpct\b/g, "%");
    const words = Object.keys(WORD_NUM).sort((a, b) => b.length - a.length).join("|");
    t = t.replace(new RegExp(String.raw`\b(${words})\b(?=\s?(%|years?|times|dollars?|per|a tonne|points?))`, "g"), (m) => String(WORD_NUM[m]));
    t = t.replace(new RegExp(NUM + String.raw`\s?(k|thousand|million|billion)?\s?(?:australian )?dollars?\b`, "g"),
      (m, n, s) => `$${n}${s ? " " + s : ""}`);
    t = t.replace(/\b(in|by|for|at|around|from) 2050\b|\b2050'?s?\b/g, " ");
    t = t.replace(/\bco2\b|\bco2e\b/g, " ");
    // "1.5 GW of wind a year" is a build pace, as "wind at 1.5 GW a year" is.
    t = t.replace(new RegExp(NUM + String.raw`\s?(?:gw|gigawatts?) of (?:new |more |extra )?(?:onshore )?wind(?: farms?| turbines?| power| capacity)?(?: (?:being )?(?:built|added|installed))? (?:a|per|each|every) year`, "g"),
      (m, n) => `wind at ${n} gw a year`);
    return t.replace(/\s+/g, " ");
  }

  const num = (s) => Number(String(s).replace(/,/g, ""));
  const scaled = (n, s) => n * ({ k: 1e3, thousand: 1e3, m: 1e6, million: 1e6, bn: 1e9, billion: 1e9 }[s] || 1);
  const UNIT = (u) => /^(gj|gigajoules?)$/.test(u) ? "gj" : /^(kw|kilowatts?)$/.test(u) ? "kw" : /^(mw|megawatts?)$/.test(u) ? "mw"
    : /^(t|tonnes?|tons?)$/.test(u) ? "t" : /^(kwh|mwh|kilowatt[- ]hours?|megawatt[- ]hours?)$/.test(u) ? "energy" : null;
  const DOWN = "cheaper|lower|less|down|fall|falls|drop|drops|cut|decrease|smaller|reduction|off|below";
  const UP = "dearer|higher|more expensive|more costly|costlier|more|up|rise|rises|increase|bigger|above|extra";

  // Values in the words: each with its kind and where it sits.
  const TOKENS = [
    ["gwyear", new RegExp(String.raw`${NUM}\s?(?:gw|gigawatts?) (?:a|per|each|every) year`, "g"), (m) => ({ value: num(m[1]) })],
    ["pace", /\b(the recent (pace|rate)|recent (pace|rate)|(the )?2021 to 2025 (average|pace|rate)|as fast as (lately|recently)|today'?s (pace|rate))\b/g, () => ({ value: 31200 })],
    ["nolimit", /\b(no limit|unlimited|no cap|without (a |any )?(limit|cap))\b/g, () => ({})],
    // "Slow" with no figure: the slowest wind build pace, said back (TEXT.vague), as "cheap" reads as the lowest cost.
    ["slow", /\b(slow(?:er|est|ly)?|sluggish)\b/g, () => ({ value: 31200 })],
    ["nuc_low", /\b((?:no|without (?:the |any |an )?) ?extra cost for being first|no first[- ]of[- ]a[- ]kind (premium|cost|costs)|without (the |a )?first[- ]of[- ]a[- ]kind( premium| cost)?)\b/g, () => ({})],
    ["nuc_high", /\b(the first (nuclear )?(plants? )?(costing|cost|costs) more|first (nuclear )?(plants? )?(?:are |is |were )?(cost(ing|s)? more|dearer)|first[- ]of[- ]a[- ]kind (overruns?|costs? more))\b/g, () => ({})],
    ["nuc_csiro", /\b(csiro'?s (?:extra cost|premium)( for being first)?|(?:with|plus|and|at) (?:the |an |a )?(?:extra cost|premium)( for being first)?|(?:with|plus|and) (?:the |a )?first[- ]of[- ]a[- ]kind (?:premium|costs?))\b/g, () => ({})],
    ["nuc_none", /\b(not built|no nuclear|without nuclear|nuclear ban|ban(ned)? nuclear|keep the ban)\b/g, () => ({})],
    ["nuc_built", /\b(build(ing)? nuclear|with nuclear|nuclear (is |was |were )?(built|included|in the mix)|add(ing)? nuclear)\b/g, () => ({})],
    ["no_rule", /\b(no (30% )?(rule|target)|without (the |a )?(30% )?(rule|target)|(drop|dropped|scrap|scrapped|remove|removed|replace|replaced|instead of|swap|swapped)( the)? (30% )?(rule|target))\b/g, () => ({})],
    ["realworld", /\b(real[- ]world (lives|life|lifetimes)|(as long as )?they really last|actual (lives|lifetimes)|record lives)\b/g, () => ({})],
    ["end", /\b(gencost'?s )?(lowest|cheapest|lowest[- ]cost)\b/g, () => ({ value: -1 })],
    ["end", /\b(gencost'?s )?(highest|dearest|highest[- ]cost)\b/g, () => ({ value: 1 })],
    ["end", /\bgencost'?s (low)\b/g, () => ({ value: -1 })],
    ["end", /\bgencost'?s (high)\b/g, () => ({ value: 1 })],
    ["csiro", /\bcsiro'?s( own)?( settings?| figures?| lives| life| rate| price| cost| assumptions?)?\b/g, () => ({})],
    ["money", new RegExp(String.raw`(?:\$\s?)?${NUM}${SCALE}\s?(?:(?:per|a|an|each|\/)\s?)(gj|gigajoules?|kw|kilowatts?|mw|megawatts?|kwh|mwh|kilowatt[- ]hours?|megawatt[- ]hours?|tonnes?|tons?|t)\b`, "g"),
      (m) => ({ value: scaled(num(m[1]), m[2]), unit: UNIT(m[3]) })],
    ["money", new RegExp(String.raw`\$\s?${NUM}${SCALE}`, "g"), (m) => ({ value: scaled(num(m[1]), m[2]), unit: null })],
    ["change", new RegExp(String.raw`${NUM}\s?%\s?(?:(?:more|less) )?(${DOWN}|${UP})\b`, "g"),
      (m) => ({ value: num(m[1]) * (new RegExp(`^(${DOWN})$`).test(m[2]) ? -1 : 1) })],
    ["change", new RegExp(String.raw`\b(cut|cuts|reduced?|lowered|lower|drops?|falls?|raised?|increased?|rises?|goes up|goes down|up|down)\s(?:by\s)?${NUM}\s?%`, "g"),
      (m) => ({ value: num(m[2]) * (/^(cut|cuts|reduced?|lowered|lower|drops?|falls?|goes down|down)$/.test(m[1]) ? -1 : 1) })],
    ["points", new RegExp(String.raw`${NUM}\s?(?:percentage )?points? (higher|lower|up|down|more|less|above|below)\b`, "g"),
      (m) => ({ value: num(m[1]) * (/^(lower|down|less|below)$/.test(m[2]) ? -1 : 1) })],
    ["pct", new RegExp(String.raw`${NUM}\s?%`, "g"), (m) => ({ value: num(m[1]) })],
    ["times", new RegExp(String.raw`${NUM}\s?(?:x|times)\b`, "g"), (m) => ({ value: num(m[1]) })],
    ["times", /\b(twice|double[ds]?|doubling)\b/g, () => ({ value: 2 })],
    ["times", /\b(triple[ds]?|tripling)\b/g, () => ({ value: 3 })],
    ["times", /\b(half|halve[ds]?|halving)\b/g, () => ({ value: 0.5 })],
    ["years", new RegExp(String.raw`${NUM}\s?-?\s?(?:years?|yrs?)\b(?:\s(longer|more|extra))?`, "g"), (m) => ({ value: num(m[1]), more: !!m[2] })],
    ["years", new RegExp(String.raw`\b${NUM} (?:more|extra) years\b`, "g"), (m) => ({ value: num(m[1]), more: true })],
    ["year", /\b(19\d\d|20\d\d)\b/g, (m) => ({ value: Number(m[1]) })],
    // "Cheap" or "expensive" with no figure: read only for nuclear, and always said back (TEXT.vague).
    ["vague", /\b(cost(s|ing)? less( than expected)?|cheap|cheaper(?! than (?!expected|csiro))|cheaply|low[- ]cost|inexpensive|affordable|(a |like a )?bargain)\b/g, () => ({ value: -1 })],
    ["vague", /\b(cost(s|ing)? more( than expected)?)\b/g, () => ({ value: 1 })],
    ["level", /\b(high|higher|steep|steeper)\b/g, () => ({ value: 1 })],
    ["level", /\b(low|lower)\b/g, () => ({ value: -1 })],
    ["vague", /\b(expensive|costly|dear|dearer(?! than (?!expected|csiro))|costlier|pricier|high[- ]cost|pricey)\b/g, () => ({ value: 1 })],
    // A plain number after a slider's name ("carbon price 100", "nuclear at 9000"): each slider takes it only
    // in its own range (accepts).
    ["bare", new RegExp(String.raw`(?<![\w.,$])${NUM}${SCALE}(?![\w%.,])`, "g"), (m) => ({ value: scaled(num(m[1]), m[2]) })],
  ];

  // Where each slider is named in the words. Earlier entries take their words first.
  const MENTIONS = [
    ["smr", /\b(smrs?|small modular( nuclear)?( reactors?)?)\b/g],
    ["rule", /\b(\d+(?:\.\d+)? ?% (?:renewables?|renewable energy|clean energy|target|rule|share)|(?:30|70) ?% (?:fossil|rule|target)|fossil[- ]fuel (?:share|limit|cap)|(?:the )?30% rule|share target|renewables? target|renewable energy target|emissions? (?:target|limit|cap)|(?:the )?(?:30% )?(?:rule|target))\b/g],
    ["carbon", /\b(carbon (?:price|tax|pricing|cost)|price on (?:carbon|emissions)|emissions? (?:price|pricing|tax)|carbon)\b/g],
    ["rate", /(?<=%\s?)rates?\b|\b(discount rates?|cost of borrowing|borrowing(?: costs?)?|borrow|interest(?: rates?)?|cost of capital|wacc|financ(?:e|ing)(?: costs?)?)\b/g],
    ["gas", /\b(gas prices?|price of gas|gas)\b/g],
    ["life", /\b(economic li(?:fe|ves)|plant li(?:fe|ves)|li(?:fe|ves)|lifetimes?|lifespans?|paid off|pay(?:ing)? off|(?:plants?|stations?|they) last(?:s|ed|ing)?|last(?:s|ing)? longer|\d+ (?:more )?years? longer|\d+ more years)\b/g],
    ["nuclear", /\b(nuclear(?: power)?(?: plants?| reactors?| stations?)?(?: build)?(?: costs?)?|reactors?)\b/g],
    ["tx", /\b(transmission(?: lines?| costs?| network)?|poles and wires|power lines|new lines|interconnectors?|network costs?|grid lines)\b/g],
    ["wind_cap", /\b((?:onshore )?wind(?: farms?)? (?:build(?:ing)? (?:pace|rate|speed)|build(?:s|ing)? pace|(?:are |is |being )?built|rollout|roll-out|construction|(?:build )?(?:caps?|limits?)|capped|limited|held)|(?:pace|rate|speed) (?:of|for) (?:building )?(?:new )?(?:onshore )?wind(?: farms?)?|build(?:ing)? (?:new )?(?:onshore )?wind(?: farms?)?|how fast (?:new )?wind(?: farms?)?(?: are| is)?(?: built)?|(?:caps?|limits?) on (?:building )?(?:new )?(?:onshore )?wind(?: farms?)?)\b/g],
    ["weather", /\b(weather(?: years?| patterns?| data)?|(?:windy|calm|still|sunny|cloudy|dry|wet|drought) years?|(?:bad|good|poor|weak|low|strong|high|still|windless|dull) (?:wind|solar|sun(?:shine)?|weather) years?|(?:wind|solar) droughts?|dunkelflaute|(?:the )?wind (?:is|was) (?:weak|low|poor|light|strong|high)|(?:weak|light|low|poor|strong) winds?)\b/g],
    ["renewables", /\b(solar(?: farms?| panels?| pv)?|wind(?: farms?| turbines?| power)?|batter(?:y|ies)(?: storage)?|renewables?|storage)\b/g],
  ];

  const REFUSALS = [
    ["smr", /\b(smrs?|small modular)\b/],
    ["windfaster", /\b((?:build(?:ing|s)?|built|roll(?:ing)? ?out|install(?:ing)?) (?:new |more )?(?:onshore )?wind(?: farms?| turbines?)? (?:faster|quicker|more quickly|sooner|at a faster (?:pace|rate))|faster (?:build(?:ing)?|rollout|roll-out|construction) of (?:onshore )?wind|(?:speed(?:ing)?|ramp(?:ing)?) up (?:the )?(?:build(?:ing)? of |construction of )?(?:onshore )?wind|accelerat\w* (?:the )?(?:build(?:ing)? of |rollout of )?(?:onshore )?wind|wind(?: farms?)? (?:built|build(?:ing)?) faster)\b/],
    ["retire", /\b(retire[ds]? (early|earlier|sooner)|retir(ing|ement)s? (early|earlier|sooner)|early retirements?|retire[ds]? before|clos(e|ed|es|ing|ures?) (early|earlier|sooner)|early clos(ure|ures|ing)|shut (down )?(early|earlier|sooner))\b/],
    ["target", /\b(net[- ]zero|zero (net )?emissions|carbon[- ]neutral|100 ?% renewables?|fully renewable)\b/],
    ["target", /\b((strict|tight|tough|strong|low|loose|weak|high)(er)?|looser|more ambitious|less ambitious) (emissions?|fossil|carbon|climate) (limits?|caps?|targets?|rules?|budgets?)\b|\b(emissions?|fossil) (limits?|caps?|targets?|rules?) (stricter|tighter|tougher|lower|looser|weaker|higher)\b/],
    ["coal", /\b(keep(ing|s)?|kept|leav(e|es|ing)|hold(ing)?) [^,.;]{0,40}\bcoal\b[^,.;]{0,40}\b(open|longer|running|going|on|past|beyond|until|more years|extra years)\b|\bcoal\b[^,.;]{0,30}\b(stay(s|ing)?|kept|keep(s|ing)?|remain(s|ing)?|run(s|ning)?|open|operat(e|es|ing))\b[^,.;]{0,30}\b(open|longer|running|going|past|beyond|until|more years|extra years)\b|\b(run(ning)?|extend(ing)?|operat(e|ing)) [^,.;]{0,30}\bcoal\b[^,.;]{0,30}\b(longer|more years|extra years|past|beyond|until)\b/],
    ["coal", /\b(keep(ing|s)? (the )?coal|coal (plants?|power stations?|stations?|generators?)? ?(open|running|going|on) (longer|past|until|to|beyond|for longer)|coal (plants? )?(stay(s|ing)?|kept|remain(s|ing)?) open|extend\w* (the life of |the lives of )?coal|coal life extension|coal (plants? )?(last|lasting|run|running) longer|longer[- ]lasting coal|delay\w* (the )?coal closures?)\b/],
    ["untested", /\b(hydrogen|electric (cars?|vehicles?|trucks?|buses)|evs?|electrification|electrify\w*|heat pumps?|data cent(re|er)s?|(more|higher|extra|lower|less|growing|rising|falling) (electricity |power )?demand|demand (grows|growing|rises|rising|falls|falling|is higher|is lower|doubles)|waste|decommission\w*|no (new )?(transmission|power lines|lines|interconnectors?)|without (any )?new (transmission|lines|interconnectors?)|(stop|stopping|ban|banning|halt|halting|block|blocking) (building )?(new )?(transmission|lines|interconnectors?)|snowy ?2(\.0)?|snowy hydro 2(\.0)?|delay(s|ed)?|(take|takes|took|taking) \d+ years to build|years to build|build(ing)? times?|construction times?|lead times?|behind schedule|running late|late projects?|life[- ]extend\w*|(stays?|staying|kept|keeps?|remains?) open|before 20[34]\d|until 20[34]\d|transmission (build )?(caps?|limits?)|limits? on (building )?(new )?transmission|caps? on (building )?(new )?transmission|total cap)\b/],
    ["bills", /\b(bills?|household|retail|tariffs?|my (power|electricity)|network charges?|electricity prices? (for|at) home)\b/],
    ["now", /\b(today|right now|currently|at the moment|yesterday|last (week|month|year)|this (week|month|year)|eraring|loy yang|yallourn|bayswater|liddell|callide|gladstone|tarong|kogan creek|vales point|mt piper|agl|origin energy|energyaustralia|snowy hydro|stanwell|cs energy|alinta)\b|\b(?:(?:do we|does australia) (?:already |currently |still )?have|are there any|how many) (?:[a-z]+ ){0,3}(?:power stations?|power plants?|reactors?)\b/],
    ["places", /\b(western australia|northern territory|new zealand|united kingdom|britain|england|the us|the usa|united states|america|china|germany|france|japan|india|canada|korea|europe|the world)\b/],
  ];
  const MARK_WORDS = [[/\b(uae|barakah|emirates)\b/, "UAE"], [/\b(vogtle|the us|the usa|united states|america(n)?)\b/, "US"],
    [/\b(hinkley|the uk|britain|british|united kingdom)\b/, "UK"]];
  const VIEW = /\b(better|best|worse|worst|should|good idea|bad idea|worth it|which is (cheaper|dearer)|cheaper than|dearer than|vs\.?|versus|right choice|the answer to)\b/;

  function scan(t, list) {
    const out = [], used = [];
    const free = (a, b) => used.every(([x, y]) => b <= x || a >= y);
    for (const [kind, re, f] of list) {
      re.lastIndex = 0;
      let m;
      while ((m = re.exec(t)) !== null) {
        const a = m.index, b = m.index + m[0].length;
        if (!free(a, b)) continue;
        used.push([a, b]);
        out.push(Object.assign({ kind, start: a, end: b, text: m[0].trim() }, f ? f(m) : {}));
      }
    }
    return out.sort((x, y) => x.start - y.start);
  }

  // Which value kinds each slider takes, and into which slot.
  function accepts(lever, tok) {
    const k = tok.kind;
    switch (lever) {
      case "rate": return ["pct", "points", "change", "times", "csiro", "vague", "level"].includes(k) || (k === "bare" && tok.value >= 1 && tok.value <= 20) ? "value" : null;
      case "gas": return (k === "money" && (tok.unit === null || tok.unit === "gj")) || ["change", "times", "end", "csiro", "vague", "level"].includes(k)
        || (k === "bare" && tok.value >= 3 && tok.value <= 60) ? "value" : null;
      case "carbon": return (k === "money" && (tok.unit === null || tok.unit === "t")) || (k === "bare" && tok.value <= 2000) ? "value" : k === "no_rule" ? "norule" : null;
      case "rule": return k === "no_rule" ? "norule" : k === "csiro" ? "value" : null;
      case "life": return ["years", "realworld", "csiro"].includes(k) ? "value" : null;
      case "nuclear":
        if (k === "money" && (tok.unit === "kw" || tok.unit === "mw" || (tok.unit === null && tok.value >= 1000))) return "cost";
        if (k === "bare" && tok.value >= 1000) return "cost";
        if (k === "change" || k === "times") return "cost";
        if (k === "vague") return "vague";
        return /^nuc_/.test(k) ? "choice" : null;
      case "tx": return ["times", "change", "csiro", "vague", "level"].includes(k) ? "value" : null;
      case "renewables": return ["change", "end", "times", "csiro", "vague"].includes(k) ? "value" : null;
      case "wind_cap": return ["gwyear", "pace", "slow", "nolimit", "csiro"].includes(k) ? "value" : null;
      default: return null;
    }
  }

  function snap(v, lo, step) { return lo + Math.round((v - lo) / step) * step; }
  const round = (v, d) => Number(v.toFixed(d));

  // "No carbon price", and a carbon price of zero said any way ("zero carbon price", "$0 carbon price", "a carbon price of $0"):
  // CSIRO's settings already have none. Moving off CSIRO's 30% rule is "no 30% rule", or the slider.
  const NO_CARBON = /\b(?:do|does|did|wo|ca|is|would|should)n't (?:(?:ever|have|get|introduce|bring (?:in|back)|put|adopt|use|need|want|set|add|charge|pay) )+(?:a |any |the )?(?:carbon (?:price|tax|pricing)|price on (?:carbon|emissions))\b|\b(?:never (?:have|get|introduce|bring (?:in|back)|put|adopt)|rul(?:e|es|ed|ing) out|no need for|reject|avoid) (?:a |any |the )?(?:carbon (?:price|tax|pricing)|price on (?:carbon|emissions))\b|\bcarbon (?:price|tax|pricing) (?:is|does|will)?(?:n't| not| never) (?:(?:get|be|ever|come|comes) )*(?:introduced|in|happen|happens|brought in|adopted|added|charged)\b|\b(no|without( a| any)?|zero|scrap(ping)?( the)?|drop(ping)?( the)?) carbon (price|tax|pricing)\b|\bno price on (carbon|emissions)\b|(?<![\w$.,])\$ ?0(\.0+)?( a tonne)? carbon (price|tax|pricing)\b|(?<![\w$.,])0(\.0+)? (dollars? )?carbon (price|tax|pricing)\b|\bcarbon (price|tax|pricing)( of| at| is| set to| =)? (zero|nil|nothing|\$ ?0(\.0+)?(?![\d.,])|0(\.0+)?(?![\d.,]))/g;
  // A negative is read before what it's about, so "what if we don't build nuclear" never switches nuclear on and
  // "not $20 but $12" is $12. First nuclear, said any way, as plain forms: "no nuclear", and nuclear allowed (its ban lifted),
  // which isn't nuclear built: our own run with nuclear allowed and none required built none.
  const NOT = String.raw`(?:not|never|no longer|cannot|(?:do|does|did|wo|ca|is|are|was|were|would|should|could|has|have|had|ai)n't)`;
  const NUKE = String.raw`(?:new |the |any |more |large |big |first )*nuclear(?: (?:power|energy|plants?|reactors?|stations?|power (?:plants?|stations?)))*(?!'s|\w)`;
  const BANS = String.raw`(?:ban(?:s|ned|ning)?|prohibit\w*|prohibition|outlaw\w*|rul(?:e|es|ed|ing) out|exclud\w+)`;
  const ENDS = String.raw`(?:lift(?:s|ed|ing)?|end(?:s|ed|ing)?|remov\w+|repeal\w*|overturn\w*|scrap\w*|drop(?:s|ped|ping)?|axed?|revers\w+|goes|gone)`;
  const NUCLEAR_ALLOWED = [
    String.raw`\b${ENDS} (?:the |a |australia's |our )?(?:nuclear (?:power )?)?(?:ban|prohibition)(?: on ${NUKE})?`,
    String.raw`\b(?:the |a |australia's |our )?(?:nuclear (?:power )?)?(?:ban|prohibition)(?: on ${NUKE})? (?:(?:is|was|were|gets?|got|being|has|had|been|ever) )*${ENDS}\b`,
    String.raw`\b${NOT}(?: to)? ${BANS}(?: on)? ${NUKE}`,
    String.raw`\b${NUKE} (?:(?:is|are|was|were|be|being|been|power) )*(?:${NOT}|${NOT} (?:be )?|no longer) (?:be )?(?:banned|prohibited|illegal|ruled out|excluded|off the table)\b`,
    String.raw`\b${NUKE} (?:is |are |was |were |becomes? |made |to be |as )*(?:legal(?:ised|ized)?|unbanned|permitted|allowed(?: to (?:compete|run|operate|go ahead|be \w+))?|(?:an |one )?(?:available )?option|available|on the table)\b`,
    String.raw`(?<!${NOT} )\b(?:allow(?:s|ed|ing)?|permit(?:s|ted|ting)?|legali[sz]\w*)(?: (?:\w+ ){0,2}to (?:build|have|use|choose|pick))? ${NUKE}`,
    String.raw`(?<!${NOT} )\b(?:let|lets|letting) (?:[\w']+ ){1,3}(?:choose|decide on|decide|pick|consider|use|build|have) ${NUKE}`,
    String.raw`\b(?:would|will|does|can|could) (?:the |your |our |csiro's )?(?:model|grid|market) (?:ever |actually |still |even )?(?:build|choose|pick|use|want) ${NUKE}`,
  ].map((x) => new RegExp(x, "g"));
  // Allowed and built as well ("lift the ban and build it"), unless the building is what isn't asked for.
  const BUILT_TOO = new RegExp(String.raw`(?:\band|\bthen|,) (?:(?:then|we|they|someone|it|also|actually|start|get|gets|got|is|are|was|were|plants?|reactors?) )*(?:build|builds|building|built|goes ahead)\b`);
  const IF_CHEAPEST = /\b(?:only )?(?:if|when|where|wherever) (?:it|that|they)(?:'s| is| are|'re| was| were| turns out(?: to be)?) (?:the )?(?:cheap\w*(?: enough)?|lowest[- ]cost|worth it|competitive|economic\w*|needed|allowed|legal|permitted)\b/g;
  // "No premium", "not at a premium", "don't add a premium": no extra cost for being first.
  const NO_PREMIUM = new RegExp(String.raw`\b(?:no|zero|without|skip\w*|drop\w*|remov\w+|leav(?:e|ing) (?:out|off)|${NOT})(?: (?:at|with|add|adding|pay|paying|put|putting|charge|charging|include|including|have|having|apply|applying|use|using|on|for|any|a|an|the|extra|csiro's|nuclear|first[- ]of[- ]a[- ]kind|first[- ]plants?))* premium(?: (?:for being first|on (?:top|nuclear|it|them)))?|\bpremium (?:(?:is|was|of|at|set|to|being) )+(?:zero|nothing|nil|\$?0%?)(?![\w.])`, "g");
  // One plant, or any number but three: the model's first plants come as three, built together.
  const SOME_PLANTS = /(?<![\w$.,])(?:one|1|a single|single|two|2|four|4|five|5|six|6|seven|7|eight|8|nine|9|ten|10)(?: (?:new|more|extra|big|large|small))* (?:nuclear\b|reactors?\b)|\b(?:build|building|built|add|adding) (?:a|another)(?: (?:new|big|large))* (?:nuclear (?:power )?(?:plant|reactor|station)|reactor)\b/;
  const DO = "build|builds|building|built|use|uses|using|have|having|need|needs|want|wants|get|gets|getting|go|going|with|for|include|including|add|adding|allow|allowing|choose|choosing|pick|adopt|pursue|develop|bother|consider|approve|invest|in|to|put|ever|end|up|do|on|rely|bring|introduce|see|actually|even|one|a|single|another|let|letting|anyone|anybody|us";
  const NUCLEAR_OFF = [
    String.raw`\b(?:no need (?:for|of|to (?:build|have|use|add))|without|rul(?:e|es|ed|ing) out|exclud\w+|leav(?:e|es|ing) out|left out|leav(?:e|es|ing)|skip\w*|avoid\w*|scrap\w*|abandon\w*|reject\w*|cancel\w*|forget(?: about)?|sa(?:y|ys|ying|id) no to|oppos\w+|stop\w*|${BANS}(?: on)?)(?: (?:building|using|having|out))?(?: of)? ${NUKE}(?: out)?`,
    String.raw`\bno (?:new |more |large |first )*nuclear(?: (?:power|energy|plants?|reactors?|stations?|power (?:plants?|stations?)))*(?!'s|\w)(?: (?:is|are|gets?|ever|being|was|were) )?(?:built|allowed|needed)?`,
    String.raw`\b${NOT}(?: (?:${DO}))* ${NUKE}`,
    String.raw`\b${NUKE} (?:(?:is|are|was|were|does|do|will|gets?|ever|just|simply|power|plants?|really|still) )*${NOT}(?: (?:get|gets|be|ever|being|go|goes|come|comes|end|up|going|to|actually|even))* (?:built|build|allowed|happen\w*|ahead|included|needed|an option|used|approved|legal|permitted|possible|available|viable|in the mix|on the table|wanted|constructed|added)\b`,
    String.raw`\b${NUKE} (?:(?:is|are|was|were|stays?|remains?|still|kept|being|gets?) )*(?:banned|ruled out|off the table|excluded|left out|illegal|prohibited|cancelled|scrapped|abandoned|out|out of the (?:mix|question|picture))\b`,
    String.raw`\b(?:the |australia's )?nuclear (?:power )?(?:ban|prohibition)(?: (?:stays?|remains?|is kept|continues?|holds?|stands?))?(?: (?:in place|on))?(?!\w)`,
    String.raw`\b(?:ban|prohibition) on ${NUKE}`,
  ].map((x) => new RegExp(x, "g"));
  // Then every other value: "isn't cheap" is dear and "don't get cheaper" is GenCost's highest cost (always said back), and a
  // figure after a negative, "instead of" or "rather than" is the one not meant.
  const FILL = "be|been|being|get|gets|getting|become|becomes|come|comes|coming|go|goes|going|cost|costs|costing|as|so|that|very|any|much|really|actually|a|an|the|at|is|to|by|of|or|over|under|above|below|for|worth|up|down|just|only|about|around|quite|even|fall|falls|drop|drops|rise|rises|reach|reaches|hit|stay|stays|last|lasts|run|runs|set|priced|charged|paid|off|grow|grows|all";
  const NEGATED = new RegExp(String.raw`\b(?:${NOT}|stop(?:s|ped)?|fail(?:s|ed)?|instead of|rather than)(?: (?:${FILL}))* ?$`);
  const FLIPS = ["vague", "level", "end"], DROPS = ["money", "change", "points", "pct", "times", "years", "year", "bare", "gwyear", "pace", "slow", "realworld"];
  function negatives(t, tokens) {
    return tokens.filter((tok) => {
      const lead = t.slice(0, tok.start).match(NEGATED);
      if (!lead) return true;
      if (DROPS.includes(tok.kind)) return false;
      if (FLIPS.includes(tok.kind)) {
        if (/^(instead|rather)/.test(lead[0].trim())) return false;
        tok.value = -tok.value;
        tok.text = `${lead[0].trim()} ${tok.text}`;
        tok.negated = true;
      }
      return true;
    });
  }

  const between = (m, tok) => (tok.start >= m.end ? tok.start - m.end : m.start >= tok.end ? m.start - tok.end : 0);
  // "Only batteries get cheaper", "solar gets cheaper but wind doesn't": one of solar, wind and batteries asked for apart
  // from the others, which share a slider. Said, with the nearest reading, never moved without a word.
  const TECH = String.raw`(?:solar|wind|batter(?:y|ies)|storage)`, REST = String.raw`(?: (?:farms?|panels?|turbines?|power|pv|storage|costs?|prices?|and|or|${TECH}))*`;
  const STILL = String.raw`(?:(?:costs?|is|are|all|both|just) )*(?:stays?|staying|remains?|remaining|kept|keeps?|holds?|held|unchanged|the same|as (?:they|it) (?:is|are)|don't change|doesn't change|not changed?)`;
  const APART = [
    String.raw`\b(?:only|just) (?:the )?${TECH}\b`,
    String.raw`\b${TECH}${REST} (?:alone|only|on (?:its|their) own|by (?:itself|themselves))\b`,
    String.raw`\b${TECH}${REST} ${STILL}\b`, String.raw`\b(?:keep|leave|hold)(?:s|ing)? (?:the )?${TECH}\b`,
    String.raw`\b(?:but|while|whereas|though|yet|and)(?: the)? ${TECH}${REST} (?:${NOT}|does|do)(?= *(?:$|[,.;?!]| (?:change|move|and|but)\b))`,
    String.raw`\b(?:but )?not(?: for| the)* ${TECH}\b`, String.raw`\b(?:except|apart from|other than)(?: for| the)* ${TECH}\b`,
  ].map((x) => new RegExp(x));

  function read(text, C) {
    let t = normalise(text);
    t = t.replace(NO_PREMIUM, /\b(?:nuclear|reactors?)\b/.test(t) ? " nuclear no extra cost for being first " : " no extra cost for being first ");
    let allowed = false, several = false;
    t = t.replace(/(?<![\w$.,])3(?= (?:(?:new|more|extra|big|large) )*(?:nuclear|reactors?)\b)/, "three");
    t = t.replace(SOME_PLANTS, (m) => { several = true; return m.replace(/^\d+/, "several"); });
    for (const re of NUCLEAR_ALLOWED) t = t.replace(re, () => { allowed = true; return " nuclear "; });
    if (allowed) t = t.replace(IF_CHEAPEST, " ");
    for (const re of NUCLEAR_OFF) t = t.replace(re, " no nuclear ");
    t = t.replace(/\s+/g, " ");
    const noCarbon = NO_CARBON.test(t);
    NO_CARBON.lastIndex = 0;
    if (noCarbon) t = t.replace(NO_CARBON, (m) => " ".repeat(m.length));
    const r = { kind: "reading", settings: Object.assign({}, C.csiro), changed: [], outside: [], notes: [], unread: [], reply: null };
    const reply = (key) => Object.assign(r, { kind: "reply", reply: key, changed: [], outside: [], notes: [], unread: [] });
    if (!t.replace(/[^a-z0-9$%]/g, "")) return reply(noCarbon ? "nocarbon" : "empty");
    const mentions = scan(t, MENTIONS);
    // "Wind at 1.3 GW a year": a build pace, so "wind" names the wind build pace slider, not its cost.
    if (/\d\s?(?:gw|gigawatts?) (?:a|per|each|every) year/.test(t) && !mentions.some((m) => m.kind === "wind_cap"))
      for (const m of mentions) if (m.kind === "renewables" && /wind/.test(m.text)) m.kind = "wind_cap";
    const levers = new Set(mentions.map((m) => m.kind));
    let mark = null;
    if (levers.has("nuclear")) {
      for (const [re, lead] of MARK_WORDS) {
        if (!re.test(t)) continue;
        mark = C.marks.find((x) => x.label.startsWith(lead + " ")) || null;
        if (mark) break;
      }
    }
    let all = negatives(t, scan(t, TOKENS));
    // "Build nuclear with no premium": the kind of build stands, and "build" on its own adds nothing to it.
    if (all.some((tok) => /^nuc_(low|high|csiro)$/.test(tok.kind))) all = all.filter((tok) => tok.kind !== "nuc_built");
    for (const [key, re] of REFUSALS) {
      if (key === "places" && mark) continue;
      if (re.test(t)) return reply(key);
      if (key === "now" && !levers.has("weather") && all.some((tok) => tok.kind === "year" && tok.value !== 2050)) return reply("years");
    }
    if (mentions.some((m) => m.kind === "rule" && /^\d/.test(m.text) && !/^(30|70) ?%/.test(m.text))) return reply("target");

    // Values inside the name of the 30% rule are part of the name.
    const tokens = all.filter((tok) => tok.kind !== "year" && !mentions.some((m) => m.kind === "rule" && tok.start >= m.start && tok.end <= m.end));
    for (const m of mentions) m.got = {};
    for (const tok of tokens) {
      let best = null;
      for (const m of mentions) {
        const slot = accepts(m.kind, tok);
        if (!slot) continue;
        const gap = tok.start >= m.end ? tok.start - m.end : m.start >= tok.end ? m.start - tok.end : 0;
        const lo = Math.min(tok.start, m.start), hi = Math.max(tok.end, m.end);
        const crosses = mentions.some((o) => o !== m && o.kind !== m.kind && o.start >= lo && o.end <= hi
          && !(o.start <= tok.start && o.end >= tok.end) && !(o.start <= m.start && o.end >= m.end));
        const score = gap + (crosses ? 1000 : 0);
        if (!best || score < best.score) best = { m, slot, score };
      }
      if (!best) { if (!["csiro", "vague", "level"].includes(tok.kind)) r.unread.push(tok.text); continue; }
      const had = best.m.got[best.slot];
      if (!had || best.score < had.score) {
        if (had) r.unread.push(had.tok.text);
        best.m.got[best.slot] = { tok, score: best.score };
      } else r.unread.push(tok.text);
    }
    // One value per slider: the closest across all the places it's named.
    let valued = false;
    const pick = (lever, slot) => {
      let best = null;
      for (const m of mentions) if (m.kind === lever && m.got[slot] && (!best || m.got[slot].score < best.score)) best = m.got[slot];
      for (const m of mentions) if (m.kind === lever && m.got[slot] && m.got[slot] !== best) r.unread.push(m.got[slot].tok.text);
      if (best) valued = true;
      return best ? best.tok : null;
    };
    const s = r.settings, cs = C.csiro;
    const missing = [];
    let touched = false;
    const set = (key, v) => { touched = true; s[key] = v; if (!r.changed.includes(key)) r.changed.push(key); };

    if (levers.has("rate")) {
      const v = pick("rate", "value");
      if (!v) missing.push("rate");
      else if (v.kind === "pct" || v.kind === "bare") set("rate", v.value);
      else if (v.kind === "points") set("rate", cs.rate + v.value);
      else if (v.kind === "change") set("rate", cs.rate * (1 + v.value / 100));
      else if (v.kind === "times") set("rate", cs.rate * v.value);
      else if (v.kind === "vague" || v.kind === "level") {
        const [lo, hi] = C.range.rate;
        set("rate", v.value < 0 ? lo : hi);
        r.notes.push({ key: "rate", text: TEXT.vague(v.text, `${v.value < 0 ? "the lowest" : "the highest"} the slider reaches: ${v.value < 0 ? lo : hi}% a year`) });
      }
      else touched = true;
    }
    if (levers.has("gas")) {
      const v = pick("gas", "value");
      if (!v) missing.push("gas");
      else if (v.kind === "money" || v.kind === "bare") set("gas", v.value);
      else if (v.kind === "change") set("gas", cs.gas * (1 + v.value / 100));
      else if (v.kind === "times") set("gas", cs.gas * v.value);
      else if (v.kind === "end") set("gas", v.value < 0 ? GAS_LOW : GAS_HIGH);
      else if (v.kind === "vague" || v.kind === "level") {
        set("gas", v.value < 0 ? GAS_LOW : GAS_HIGH);
        r.notes.push({ key: "gas", text: TEXT.vague(v.text, `GenCost's ${v.value < 0 ? "low" : "high"} 2050 gas price, $${fmt(v.value < 0 ? GAS_LOW : GAS_HIGH, 2)} per GJ`) });
      }
      else touched = true;
    }
    if (levers.has("carbon") || levers.has("rule")) {
      const v = pick("carbon", "value"), nr = pick("carbon", "norule") || pick("rule", "norule"), keep = pick("rule", "value");
      if (v) set("carbon", v.value);
      else if (nr) set("carbon", 0);
      else if (keep) touched = true;
      else if (levers.has("carbon")) missing.push("carbon");
    }
    if (levers.has("life")) {
      const v = pick("life", "value");
      if (!v) missing.push("life");
      else if (v.kind === "realworld") set("life", "by_record");
      else if (v.kind === "csiro") touched = true;
      else if (v.kind === "years" && v.more && (v.value === 5 || v.value === 10)) set("life", v.value === 5 ? "plus5" : "plus10");
      else if (v.kind === "years" && !v.more && v.value === 25) set("life", "cap25");
      else { touched = true; r.outside.push({ key: "life", asked: v.text }); }
    }
    if (levers.has("nuclear")) {
      const c = pick("nuclear", "choice"), v = pick("nuclear", "cost");
      const choice = c ? { nuc_none: "none", nuc_low: "low", nuc_high: "high", nuc_csiro: "csiro", nuc_built: "csiro" }[c.kind] : "csiro";
      const g = pick("nuclear", "vague");
      const onlyAllowed = allowed && (!c || c.kind === "nuc_none") && !v && !mark && !g && !(BUILT_TOO.test(t) && !new RegExp(`${NOT}|\\b(?:force|require|make|making)`).test(t));
      if (onlyAllowed) { touched = true; r.notes.push({ key: "nuclear", text: TEXT.allowed }); }
      else if (allowed && choice !== "none" && (v || mark || g) && !(c && c.kind === "nuc_built") && !BUILT_TOO.test(t)) r.notes.push({ key: "nuclear", text: TEXT.allowedPriced });
      if (!onlyAllowed && choice !== "none" && several) r.notes.push({ key: "nuclear", text: TEXT.threePlants });
      if (onlyAllowed) { /* nothing to set: allowed isn't built */ } else
      if (choice !== "none" && !v && !mark && g) {
        // "Cheap nuclear" with no figure: the cheapest the sliders reach (no extra cost for being first, at the
        // lowest build cost); "expensive": the dearest. Said back, never chosen quietly.
        const lo = g.value < 0, [clo, chi] = C.range.nuclear_cost;
        const pickChoice = c ? choice : lo ? "low" : "high";
        set("nuclear", pickChoice);
        set("nuclear_cost", lo ? clo : chi);
        const what = `${lo ? "the cheapest" : "the dearest"} the sliders reach: ${NUC_SHORT[pickChoice]}, at $${fmt(lo ? clo : chi, 0)} per kW`;
        r.notes.push({ key: "nuclear", text: TEXT.vague(g.text, what) });
        valued = true;
      } else if (choice !== "none") {
        // A price in dollars is every large plant's, the first ones included, as the cards' cases read it: the extra cost
        // for being first goes on top only when it's asked for. ("Costs double" moves CSIRO's costs, extra cost and all.)
        const typed = v && (v.kind === "money" || v.kind === "bare"), asked = c && c.kind !== "nuc_built";
        set("nuclear", typed && !asked ? "low" : choice);
        if (typed && !asked) r.notes.push({ key: "nuclear", text: TEXT.typedPrice });
        if (v && v.kind === "money") set("nuclear_cost", v.unit === "mw" ? v.value / 1000 : v.value);
        else if (v && v.kind === "bare") set("nuclear_cost", v.value);
        else if (v && v.kind === "change") set("nuclear_cost", cs.nuclear_cost * (1 + v.value / 100));
        else if (v && v.kind === "times") set("nuclear_cost", cs.nuclear_cost * v.value);
        else if (mark) {
          set("nuclear_cost", mark.at);
          valued = true;
          r.notes.push({ key: "nuclear_cost", mark: mark.label });
          // A real build's cost has its first plants in it: no extra cost for being first goes on top, unless asked for.
          if (!c || c.kind === "nuc_built") { set("nuclear", "low"); r.notes.push({ key: "nuclear", text: mark.note }); }
        }
        // Its cost named but not given ("nuclear priced like a bargain"): no value read, rather than CSIRO's quietly.
        else if (!c && ((/\b(priced|pricing|bargain|cost(s|ing)?|price)\b/.test(t)
          && !(levers.has("gas") || levers.has("carbon") || levers.has("tx") || levers.has("renewables")))
          || /\bnuclear\b[^,.;]*\b(priced|bargain|cost(s|ing)?|price)\b/.test(t))) missing.push("nuclear_cost");
      } else {
        touched = true;
        r.notes.push({ key: "nuclear", text: TEXT.nonuclear });
        if (v) r.unread.push(v.text);
      }
    }
    if (levers.has("tx")) {
      const v = pick("tx", "value");
      if (!v) missing.push("tx");
      else if (v.kind === "times") set("tx", v.value);
      else if (v.kind === "change") set("tx", 1 + v.value / 100);
      else if (v.kind === "vague" || v.kind === "level") {
        const [lo, hi] = C.range.tx;
        set("tx", v.value < 0 ? lo : hi);
        r.notes.push({ key: "tx", text: TEXT.vague(v.text, `${v.value < 0 ? "the cheapest" : "the dearest"} the slider reaches: ${fmt(v.value < 0 ? lo : hi, 2)} times CSIRO's`) });
      }
      else touched = true;
    }
    if (levers.has("renewables")) {
      const v = pick("renewables", "value");
      const named = mentions.filter((m) => m.kind === "renewables").map((m) => m.text).join(" ");
      const tech = /solar|renewable/.test(named) || !/wind|batter|storage/.test(named) ? "SolLargePV" : /wind/.test(named) ? "WindOn" : "BattStor02";
      if (!v) missing.push("renewables");
      else if (v.kind === "end") set("renewables", v.value);
      else if (v.kind === "vague") {
        set("renewables", v.value);
        r.notes.push({ key: "renewables", text: TEXT.vague(v.text, v.value < 0 ? "GenCost's lowest costs" : "GenCost's highest costs") });
      }
      else if (v.kind === "csiro") touched = true;
      else {
        // The change in the named technology's cost, as a position on the slider (which moves all three together).
        const f = v.kind === "times" ? v.value - 1 : v.value / 100;
        const base = (C.D.gen[tech] || C.D.sto[tech]).capex, ren = C.D.levers.renewables[tech];
        set("renewables", (f * base) / Math.abs((f < 0 ? ren.low : ren.high) - base));
      }
      const ways = new Set(tokens.filter((tok) => ["vague", "end", "change"].includes(tok.kind)
        && mentions.reduce((a, b) => (between(b, tok) < between(a, tok) ? b : a)).kind === "renewables").map((tok) => Math.sign(tok.value)));
      if (r.changed.includes("renewables") && (ways.size > 1 || APART.some((re) => re.test(t)))) r.notes.push({ key: "renewables", text: TEXT.notApart });
      else if (r.changed.includes("renewables") && !(/renewable/.test(named) || (/solar/.test(named) && /wind/.test(named) && /batter|storage/.test(named))))
        r.notes.push({ key: "renewables", text: TEXT.sharedSlider });
    }

    if (levers.has("wind_cap")) {
      const v = pick("wind_cap", "value");
      if (!v) { missing.push("wind_cap"); touched = true; }
      else if (v.kind === "pace") set("wind_cap", 31200);
      else if (v.kind === "slow") {
        set("wind_cap", 31200);
        r.notes.push({ key: "wind_cap", text: TEXT.vague(v.text, "the slowest the slider goes: 1.3 GW a year") });
      }
      else if (v.kind === "gwyear") {
        const gw = v.value;
        if (gw >= 1.25 && gw <= 1.55) {
          const mw = Math.abs(gw - 1.3) <= Math.abs(gw - 1.5) ? 31200 : 36000;
          if (Math.abs(mw / 24000 - gw) > 1e-6) r.notes.push({ key: "wind_cap", rounded: true });
          set("wind_cap", mw);
        } else { touched = true; r.outside.push({ key: "wind_cap", value: gw, asked: v.text }); }
      } else touched = true;  // no limit, or CSIRO's: no change
    }
    if (levers.has("weather")) {
      const ys = all.filter((tok) => tok.kind === "year");
      const wm = mentions.filter((m) => m.kind === "weather");
      const dist = (tok) => Math.min(...wm.map((m) => (tok.start >= m.end ? tok.start - m.end : m.start >= tok.end ? m.start - tok.end : 0)));
      const y = ys.length ? ys.reduce((a, b) => (dist(b) < dist(a) ? b : a)) : null;
      for (const o of ys) if (o !== y) r.unread.push(o.text);
      touched = true;
      if (!y) r.notes.push({ key: "weather", text: TEXT.weatherWhich(2011, 2025) });
      else if (y.value >= 2011 && y.value <= 2025) set("weather", String(y.value));
      else r.outside.push({ key: "weather", value: y.value, range: ["2011", "2025"] });
    }
    if (noCarbon) { touched = true; if (!r.changed.includes("carbon")) r.notes.push({ key: "carbon", text: TEXT.nocarbon }); }
    // "CSIRO's settings" on its own asks for CSIRO's answer.
    if (tokens.some((tok) => tok.kind === "csiro" && /settings?|assumptions?|figures?/.test(tok.text))) touched = true;
    // A question about which option is better, with no settings given, is a view.
    if (VIEW.test(t) && !valued) return reply("view");
    if (!touched && !r.outside.length) return reply("unread");
    // Only "no carbon price", or only a weather year that isn't named: say so rather than show CSIRO's answer as read.
    const onlyNote = !r.changed.length && !r.outside.length && !missing.length;
    if (onlyNote && noCarbon && !levers.size) return reply("nocarbon");
    if (onlyNote && r.notes.some((n) => n.text === TEXT.allowed) && [...levers].every((k) => k === "nuclear")) return reply("allowed");
    if (onlyNote && r.notes.some((n) => n.text === TEXT.nonuclear) && [...levers].every((k) => k === "nuclear")) return reply("nonuclear");
    if (onlyNote && r.notes.some((n) => n.key === "weather" && n.text) && [...levers].every((k) => k === "weather")) return reply("weather");
    for (const k of missing) r.notes.push({ key: k, missing: true });
    return finish(r, C);
  }

  // A reading checked against the sliders (the fixed rules' or the AI's): each setting snapped to its slider's
  // steps; anything past a slider's ends is outside, never squeezed in; a slider not shown yet is refused.
  function finish(r, C) {
    const s = r.settings, cs = C.csiro;
    const reply = (key) => Object.assign(r, { kind: "reply", reply: key, changed: [], outside: [], notes: [], unread: [] });
    // Snap to each slider's steps; anything past a slider's ends is outside, never squeezed in.
    const fmtRange = { rate: (x) => `${x}%`, gas: (x) => `$${x.toFixed(2)} per GJ`, nuclear_cost: (x) => `$${Math.round(x).toLocaleString("en-AU")} per kW`,
      tx: (x) => `${x.toFixed(2)} times CSIRO's`, renewables: (x) => (x < 0 ? "GenCost's lowest" : "GenCost's highest") };
    for (const key of ["rate", "gas", "nuclear_cost", "tx", "renewables"]) {
      if (!r.changed.includes(key)) continue;
      const [lo, hi, step] = C.range[key];
      const v = s[key];
      if (key === "gas" && (Math.abs(v - GAS_LOW) < 1e-9 || Math.abs(v - GAS_HIGH) < 1e-9)) continue;  // GenCost's own ends
      if (v < lo - 1e-9 || v > hi + 1e-9) {
        r.outside.push({ key, value: v, range: [fmtRange[key](lo), fmtRange[key](hi)] });
        continue;
      }
      const sv = round(snap(v, lo, step), 6);
      if (key !== "gas" && Math.abs(sv - v) > 1e-6) r.notes.push({ key, rounded: true });
      s[key] = sv;
    }
    if (r.changed.includes("carbon")) {
      const c = s.carbon, top = C.carbon[C.carbon.length - 1];
      if (c < 0 || c > top) r.outside.push({ key: "carbon", value: c, range: ["$0 a tonne", `$${top} a tonne`] });
      else {
        const near = C.carbon.reduce((a, b) => (Math.abs(b - c) < Math.abs(a - c) ? b : a));
        if (near !== c) r.notes.push({ key: "carbon", rounded: true });
        s.carbon = near;
      }
    }
    if (r.changed.includes("life") && !C.life.includes(s.life)) r.outside.push({ key: "life", asked: s.life });
    for (const key of ["tx", "renewables", "wind_cap", "weather"]) if (r.changed.includes(key) && !C.ready[key]) return reply("hidden");
    // Settings at CSIRO's own values aren't changes.
    r.changed = r.changed.filter((k) => !same(k, s[k], cs[k]));
    if (s.nuclear === "none") r.changed = r.changed.filter((k) => k !== "nuclear_cost");
    return r;
  }

  // ------------------------------------------------------------ the AI's reading (worker/askread.js)
  // The AI is asked only when the fixed rules couldn't read the words, or left part of them unread or a slider
  // without a value. It can only pick slider settings (or one of the replies above); the page checks them against
  // the sliders as it does the rules' reading (finish), and answers only once the visitor confirms them.
  const AI_PATH = "/api/ask";
  const AI_WAIT_MS = 8000;  // after this the fixed rules' reading is shown, and says so
  const AI_POST = (question) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
  function needsAI(r) {
    return r.kind === "reply" ? r.reply === "unread" : r.unread.length > 0 || r.notes.some((n) => n.missing);
  }
  const AI_WIND = { "1.3": 31200, "1.5": 36000 };
  // Only what the rules left is filled from the AI: anything the rules read stands.
  function combine(rules, ai, C) {
    const ch = (ai && ai.ai && ai.choices) || {};
    const keys = Object.keys(ch).filter((k) => k !== "topic");
    if (!keys.length) {
      if (ch.topic && TEXT.reply[ch.topic] && (rules.kind === "reply" || !rules.changed.length))
        return Object.assign({}, rules, { kind: "reply", reply: ch.topic, changed: [], outside: [], notes: [], unread: [], settings: Object.assign({}, C.csiro) });
      return rules;
    }
    const r = rules.kind === "reading"
      ? Object.assign({}, rules, { settings: Object.assign({}, rules.settings), changed: rules.changed.slice(), outside: rules.outside.slice(), notes: rules.notes.slice() })
      : { kind: "reading", settings: Object.assign({}, C.csiro), changed: [], outside: [], notes: [], unread: [], reply: null };
    const has = (k) => r.changed.includes(k) || r.outside.some((o) => o.key === k);
    const set = (k, v) => { if (has(k)) return; r.settings[k] = v; r.changed.push(k); };
    for (const k of ["rate", "gas", "tx"]) if (ch[k] != null) set(k, ch[k]);
    // A carbon price of $0 from the AI is its way of saying "none", which is CSIRO's own setting: it never
    // swaps CSIRO's 30% rule for a $0 price (the rules still read "a $0 carbon price" when a question says so).
    if (ch.carbon != null && ch.carbon > 0) set("carbon", ch.carbon);
    if (ch.renewables === "lowest" || ch.renewables === "highest") set("renewables", ch.renewables === "lowest" ? -1 : 1);
    if (ch.life) set("life", ch.life);
    if (ch.nuclear && ch.nuclear !== "none") {
      set("nuclear", ch.nuclear);
      if (ch.nuclear_cost != null) set("nuclear_cost", ch.nuclear_cost);
    }
    if (AI_WIND[ch.wind_cap]) set("wind_cap", AI_WIND[ch.wind_cap]);
    if (ch.weather) set("weather", ch.weather);
    r.notes = r.notes.filter((n) => !(n.missing && r.changed.includes(n.key)) && !(n.key === "weather" && n.text && r.changed.includes("weather")));
    r.unread = [];
    r.ai = true;
    const done = finish(r, C);
    // Nothing changed (a weather year of 2011, say): the AI read nothing the sliders can show, so the rules' reading stands.
    if (done.kind === "reading" && !done.changed.some((k) => !(rules.changed || []).includes(k)) && !done.outside.length) return rules;
    return done;
  }

  function same(key, a, b) {
    if (key === "life" || key === "nuclear" || key === "weather") return a === b;
    if (a === null || b === null) return a === b;
    return Math.abs(a - b) <= (key === "gas" ? 0.005 : key === "nuclear_cost" ? 1 : 1e-9);
  }

  // ------------------------------------------------------------ settings, addresses and answers
  // The sliders' own address format (sliders.js toAddress and fromAddress).
  function toQuery(s, C) {
    const q = new URLSearchParams();
    const cs = C.csiro;
    if (!same("rate", s.rate, cs.rate)) q.set("rate", s.rate.toFixed(1));
    if (!same("gas", s.gas, cs.gas)) q.set("gas", s.gas.toFixed(2));
    if (s.life !== "csiro") q.set("life", s.life);
    if (s.carbon != null) q.set("carbon", String(s.carbon));
    if (s.nuclear !== "none") {
      q.set("nuclear", s.nuclear);
      if (!same("nuclear_cost", s.nuclear_cost, cs.nuclear_cost)) q.set("nuclear_cost", String(Math.round(s.nuclear_cost)));
    }
    if (C.ready.tx && !same("tx", s.tx, 1)) q.set("tx", s.tx.toFixed(2));
    if (C.ready.renewables && !same("renewables", s.renewables, 0)) q.set("renewables", s.renewables.toFixed(2));
    if (C.ready.wind_cap && s.wind_cap != null) q.set("wind", Object.keys(WIND_STEPS).find((k) => WIND_STEPS[k] === s.wind_cap));
    if (C.ready.weather && s.weather !== "2011") q.set("weather", s.weather);
    return q.toString();
  }

  function fromQuery(search, C) {
    const q = new URLSearchParams(search);
    const s = Object.assign({}, C.csiro);
    const n = (k) => (q.has(k) && Number.isFinite(Number(q.get(k))) ? Number(q.get(k)) : null);
    const clamp = (k, v) => Math.min(C.range[k][1], Math.max(C.range[k][0], v));
    if (n("rate") != null) s.rate = clamp("rate", n("rate"));
    if (n("gas") != null) s.gas = clamp("gas", n("gas"));
    if (q.has("life") && C.life.includes(q.get("life"))) s.life = q.get("life");
    if (n("carbon") != null) s.carbon = C.carbon.reduce((a, b) => (Math.abs(b - n("carbon")) < Math.abs(a - n("carbon")) ? b : a));
    if (["low", "csiro", "high"].includes(q.get("nuclear"))) {
      s.nuclear = q.get("nuclear");
      if (n("nuclear_cost") != null) s.nuclear_cost = clamp("nuclear_cost", n("nuclear_cost"));
    }
    if (C.ready.tx && n("tx") != null) s.tx = clamp("tx", n("tx"));
    if (C.ready.renewables && n("renewables") != null) s.renewables = clamp("renewables", n("renewables"));
    if (C.ready.wind_cap && WIND_STEPS[q.get("wind")]) s.wind_cap = WIND_STEPS[q.get("wind")];
    if (C.ready.weather && /^20(1[1-9]|2[0-5])$/.test(q.get("weather") || "")) s.weather = q.get("weather");
    return s;
  }

  function changedKeys(s, C) {
    return ["rate", "gas", "life", "carbon", "nuclear", "nuclear_cost", "tx", "renewables", "wind_cap", "weather"]
      .filter((k) => !same(k, s[k], C.csiro[k]) && !(k === "nuclear_cost" && s.nuclear === "none"));
  }

  // The estimator's own setting object, exactly as sliders.js builds it from the controls.
  function estSetting(s, C) {
    const e = {};
    if (Math.abs(s.rate - C.csiro.rate) > 1e-9) e.rate = s.rate / 100;
    if (Math.abs(s.gas - C.csiro.gas) > 0.005) e.gas = s.gas <= 9.34 ? GAS_LOW : s.gas >= 17.45 ? GAS_HIGH : s.gas;
    e.life = LIFE_VALUE[s.life];
    if (s.carbon != null) e.carbon = s.carbon;
    e.nuclear = s.nuclear === "none" ? null : s.nuclear;
    if (e.nuclear && Math.abs(s.nuclear_cost - C.csiro.nuclear_cost) > 1) e.nuclear_cost = s.nuclear_cost * 1000;
    if (C.ready.tx && Math.abs(s.tx - 1) > 1e-9) e.tx = s.tx;
    if (C.ready.renewables && Math.abs(s.renewables) > 1e-9) e.renewables = s.renewables;
    if (C.ready.wind_cap && s.wind_cap != null) e.wind_cap = s.wind_cap;
    if (C.ready.weather && s.weather && s.weather !== "2011") e.weather = s.weather;
    return e;
  }

  function answer(SE, C, s) {
    const D = C.D, e = estSetting(s, C), set = SE.setOf(e);
    if (D.sets_ready && D.sets_ready[set] === false) return { ready: false, set };
    const nsr = D.new_sets_ready || {};  // the newest sliders, ready by combination of limits
    if ((e.wind_cap != null && !(nsr.wind_cap || {})[set]) || (e.weather && !(nsr.weather || {})[set])) return { ready: false, set };
    if (e.wind_cap != null && e.weather && !(nsr["wind_cap+weather"] || {})[set]) return { ready: false, set };  // judged as a pair
    if (SE.weatherMeasured && !SE.weatherMeasured(D, e)) return { ready: false, set };  // a year not solved at every carbon price measured
    const beyond = SE.carbonBeyond ? SE.carbonBeyond(D, e) : null;
    if (beyond !== null) return { ready: false, set, why: SE.beyondWords(beyond, e) };  // above the carbon prices solved with this wind limit
    const est = SE.estimateReported(D, e);
    if (est.from === null) return { ready: false, set };
    const avg = C.base * est.reported / D.base_reported;
    // z: how far out this figure could be, in percent (0 for a full run), so each change is judged by its own.
    return { ready: true, set, avg, d: avg - C.base, pct: (est.reported / D.base_reported - 1) * 100, z: howSure(SE, C, s).z };
  }

  // How sure: the widest gap to full runs kept aside, for this combination and each slider with a check of its own
  // (sliders.js closeness, so the ask box, the sliders and the model module all give the same figure).
  function howSure(SE, C, s) {
    const e = estSetting(s, C);
    return SE.ranInFull(C.D, e) ? { kind: "full", z: 0 } : SE.closeness(C.D, e);
  }
  function sureWords(sure) {
    const z = sure.z == null ? null : fmt(sure.z, 1);
    return sure.kind === "full" ? TEXT.sureFull : sure.kind === "step" ? TEXT.sureStep(z) : sure.kind === "kind" ? TEXT.sure(z, sure.n) : sure.kind === "overall" ? TEXT.sureOverall(z)
      : sure.kind === "less" ? TEXT.lessSure(z) : TEXT.sureUnknown;
  }

  // Each change on its own, and the same distance the other side of CSIRO's setting (or the slider's end).
  function bothWays(SE, C, s) {
    const cs = C.csiro, out = [];
    const alone = (patch) => answer(SE, C, Object.assign({}, cs, patch));
    const keys = changedKeys(s, C);
    for (const k of ["rate", "gas", "tx", "renewables"]) {
      if (!keys.includes(k)) continue;
      const [lo, hi, step] = C.range[k];
      const mirror0 = 2 * cs[k] - s[k];
      const mirror = Math.min(hi, Math.max(lo, round(snap(mirror0, lo, step), 6)));
      const atEnd = mirror0 < lo - 1e-9 || mirror0 > hi + 1e-9;
      out.push({ key: k, value: s[k], effect: alone({ [k]: s[k] }), other: [{ value: k === "gas" && atEnd ? (mirror0 < lo ? GAS_LOW : GAS_HIGH) : mirror, end: atEnd,
        effect: alone({ [k]: k === "gas" && atEnd ? (mirror0 < lo ? GAS_LOW : GAS_HIGH) : mirror }) }] });
    }
    if (keys.includes("carbon")) {
      out.push({ key: "carbon", value: s.carbon, effect: alone({ carbon: s.carbon }),
        other: s.carbon > 0 ? [{ value: 0, effect: alone({ carbon: 0 }) }] : [] });
    }
    if (keys.includes("life")) {
      out.push({ key: "life", value: s.life, effect: alone({ life: s.life }),
        other: C.life.filter((x) => x !== s.life && x !== "csiro").map((x) => ({ value: x, effect: alone({ life: x }) })) });
    }
    if (keys.includes("nuclear")) {
      const cost = s.nuclear_cost;
      const other = ["low", "csiro", "high"].filter((x) => x !== s.nuclear).map((x) => ({ value: x, choice: true, effect: alone({ nuclear: x, nuclear_cost: cost }) }));
      if (!same("nuclear_cost", cost, cs.nuclear_cost)) {
        const [lo, hi] = C.range.nuclear_cost;
        const m0 = 2 * cs.nuclear_cost - cost, m = Math.min(hi, Math.max(lo, Math.round(m0)));
        other.unshift({ value: m, cost: true, end: m0 < lo || m0 > hi, effect: alone({ nuclear: s.nuclear, nuclear_cost: m }) });
      }
      out.push({ key: "nuclear", value: s.nuclear, cost, effect: alone({ nuclear: s.nuclear, nuclear_cost: cost }), other });
    }
    return out;
  }

  // ------------------------------------------------------------ words for settings
  const fmt = (x, d) => x.toLocaleString("en-AU", { minimumFractionDigits: d, maximumFractionDigits: d });
  function renWords(C, rx) {
    const D = C.D;
    const cost = (t) => {
      const base = (D.gen[t] || D.sto[t]).capex, ren = D.levers.renewables[t];
      return rx ? base + Math.abs(rx) * ((rx > 0 ? ren.high : ren.low) - base) : base;
    };
    const where = Math.abs(rx) < 1e-9 ? "CSIRO's" : rx <= -1 ? "GenCost's lowest" : rx >= 1 ? "GenCost's highest"
      : `${fmt(Math.abs(rx) * 100, 0)}% of the way to GenCost's ${rx < 0 ? "lowest" : "highest"}`;
    return `${where} (solar $${fmt(cost("SolLargePV") / 1000, 0)} and onshore wind $${fmt(cost("WindOn") / 1000, 0)} per kW; 2-hour batteries $${fmt(cost("BattStor02") / 1000, 0)} per kWh)`;
  }
  function valueWords(C, key, v, s) {
    switch (key) {
      case "rate": return `${fmt(v, 1)}% a year`;
      case "gas": return `$${fmt(v, 2)} per GJ`;
      case "life": return LIFE_WORDS[v];
      case "carbon": return v == null ? "CSIRO's rule: fossil fuels make 30% of power" : `No 30% rule; carbon price $${fmt(v, 0)} a tonne`;
      case "nuclear": return NUC_WORDS[v];
      case "nuclear_cost": return `$${fmt(v, 0)} per kW`;
      case "tx": return `${fmt(v, 2)} times CSIRO's`;
      case "renewables": return renWords(C, v);
      case "wind_cap": return v == null ? "No limit" : `${fmt(v / 24000, 1)} GW a year (${fmt(v / 1000, 1)} GW by 2050)`;
      case "weather": return `${v} weather`;
      default: return String(v);
    }
  }
  function csiroWords(C, key) {
    const cs = C.csiro;
    return { rate: `${fmt(cs.rate, 1)}%`, gas: `$${fmt(cs.gas, 2)}`, life: "20 to 40 years", carbon: "fossil fuels make 30% of power",
      nuclear: "not built", nuclear_cost: `$${fmt(cs.nuclear_cost, 0)}`, tx: "1.00 times",
      // CSIRO's own costs, without a second "CSIRO's" after the row's "CSIRO:".
      renewables: renWords(C, 0).replace(/^CSIRO's \((.*)\)$/, "$1"), wind_cap: "no limit", weather: "2011" }[key];
  }
  function lines(C, s, keys) {
    return keys.map((k) => ({ key: k, label: LABEL[k], value: valueWords(C, k, s[k], s), csiro: csiroWords(C, k) }));
  }

  const signed = (p) => `${p >= 0 ? "+" : "−"}${fmt(Math.abs(p), 1)}%`;
  function effectWords(a) {
    if (!a.ready) return "not on the sliders yet";
    if (a.z != null && Math.abs(a.pct) < a.z) return `${signed(a.pct)} (no clear change)`;
    return signed(a.pct);
  }

  // Whether the address's settings are no longer the ones an answer was shown for.
  function outOfDate(shown, address, C) {
    const canon = (q) => toQuery(fromQuery(q, C), C);
    return canon(address) !== canon(`?${toQuery(shown, C)}`);
  }

  const api = { TEXT, EXAMPLES, context, normalise, read, finish, needsAI, combine, AI_PATH, toQuery, fromQuery, outOfDate, changedKeys, estSetting, answer, howSure, sureWords, bothWays,
    lines, valueWords, csiroWords, effectWords, LABEL, LIFE_WORDS, NUC_WORDS, WIND_STEPS, carbonSteps };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  // ------------------------------------------------------------ the page
  const el = (id) => document.getElementById(id);
  const make = (tag, attrs = {}, text) => {
    const e = document.createElement(tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  };

  function box() {
    const wrap = make("div", { class: "ask", id: "ask", role: "region", "aria-labelledby": "ask-h" });
    wrap.append(make("h2", { id: "ask-h", class: "ask-h" }, TEXT.title));
    const form = make("form", { class: "ask-form", id: "ask-form", autocomplete: "off" });
    const label = make("label", { for: "ask-text", class: "ask-label" }, TEXT.label);
    const input = make("input", { type: "text", id: "ask-text", maxlength: "300", placeholder: TEXT.placeholder, spellcheck: "false", autocapitalize: "off" });
    const go = make("button", { type: "submit", class: "button" }, TEXT.read);
    const row = make("div", { class: "ask-row" });
    row.append(input, go);
    form.append(label, row);
    wrap.append(form);
    const eg = make("p", { class: "ask-eg" });
    eg.append(document.createTextNode(TEXT.examples + " "));
    EXAMPLES.forEach((x, i) => {
      if (i) eg.append(document.createTextNode(" · "));
      eg.append(make("button", { type: "button", class: "ask-ex", "data-ex": x }, `“${x}”`));
    });
    wrap.append(eg, make("p", { class: "ask-note" }, TEXT.privacy), make("div", { id: "ask-out", class: "ask-out", "aria-live": "polite" }));
    return wrap;
  }

  function setup(SE, D, site) {
    const C = context(D, site);
    const out = el("ask-out"), input = el("ask-text");

    function readingTable(rows) {
      const t = make("dl", { class: "ask-lines" });
      for (const r of rows) {
        const d = make("div", { class: "ask-line" });
        d.append(make("dt", {}, r.label), make("dd", { class: "ask-val" }, r.value), make("dd", { class: "ask-csiro" }, `CSIRO: ${r.csiro}`));
        t.append(d);
      }
      return t;
    }

    function showReply(key) {
      out.textContent = "";
      const said = TEXT.reply[key];
      const p = make("p", { class: "ask-reply" }, typeof said === "function" ? said(`$${fmt(C.base, 1)}`) : said);
      out.append(p);
      if (key === "untested" || key === "coal" || key === "retire") {
        const a = make("a", { href: "reality-check.html#coverage" }, TEXT.reply.untestedLink);
        const pa = make("p", { class: "ask-help" });
        pa.append(a);
        out.append(pa);
      }
      if (["unread", "view", "empty"].includes(key)) out.append(make("p", { class: "ask-help" }, `${TEXT.examples} ${EXAMPLES.slice(0, 3).map((x) => `“${x}”`).join(" · ")}`));
    }

    function showReading(r) {
      out.textContent = "";
      if (r.kind === "reply") return showReply(r.reply);
      out.append(make("h3", { class: "ask-h3" }, TEXT.heading));
      const rows = lines(C, r.settings, r.changed.filter((k) => !r.outside.some((o) => o.key === k)));
      const tbl = readingTable(rows);
      for (const o of r.outside) {
        const d = make("div", { class: "ask-line ask-outside" });
        d.append(make("dt", {}, LABEL[o.key]), make("dd", { class: "ask-val" }, o.range ? TEXT.outside(o.range[0], o.range[1]) : "not one of the slider's choices"),
          make("dd", { class: "ask-csiro" }, `CSIRO: ${csiroWords(C, o.key)}`));
        tbl.append(d);
      }
      if (rows.length || r.outside.length) out.append(tbl);
      out.append(make("p", { class: "ask-help" }, rows.length || r.outside.length ? TEXT.everythingElse : TEXT.nothingChanged));
      for (const n of r.notes) {
        if (n.text) out.append(make("p", { class: "ask-help" }, n.text));
        else if (n.rounded) out.append(make("p", { class: "ask-help" }, `${LABEL[n.key]}: ${TEXT.rounded}.`));
        else if (n.mark) out.append(make("p", { class: "ask-help" }, `${LABEL[n.key]}: the real-world mark “${n.mark}” on the sliders.`));
        else if (n.missing) out.append(make("p", { class: "ask-help" }, `${LABEL[n.key] || "A setting"}: we couldn't read a value for it.`));
      }
      if (r.unread.length) out.append(make("p", { class: "ask-help" }, TEXT.unread(r.unread.map((x) => `“${x}”`).join(", "))));
      if (r.ai) out.append(make("p", { class: "ask-help ask-ai" }, TEXT.aiRead));
      const btns = make("p", { class: "ask-btns" });
      if (!r.outside.length) {
        const yes = make("button", { type: "button", class: "button", id: "ask-yes" }, TEXT.yes);
        yes.addEventListener("click", () => go(r.settings, "1"));
        btns.append(yes);
      } else {
        const near = make("button", { type: "button", class: "button", id: "ask-near" }, TEXT.nearest);
        near.addEventListener("click", () => {
          const s = Object.assign({}, r.settings);
          for (const o of r.outside) {
            if (C.range[o.key]) s[o.key] = Math.min(C.range[o.key][1], Math.max(C.range[o.key][0], o.value));
            else if (o.key === "carbon") s.carbon = C.carbon[C.carbon.length - 1];
            else if (o.key === "life") s.life = "csiro";
            else if (o.key === "wind_cap") s.wind_cap = o.value > 1.5 ? 36000 : 31200;
            else if (o.key === "weather") s.weather = String(Math.min(2025, Math.max(2011, o.value)));
          }
          go(s, "nearest");
        });
        btns.append(near);
      }
      const no = make("button", { type: "button", class: "button button-alt", id: "ask-no" }, TEXT.notQuite);
      no.addEventListener("click", () => { out.textContent = ""; out.append(make("p", { class: "ask-help" }, TEXT.notQuiteHint)); input.focus(); });
      btns.append(no);
      out.append(btns);
    }

    // The confirmed settings go into the address in the sliders' own format; the page reloads at them.
    function go(s, how) {
      const q = toQuery(s, C);
      location.assign(`${location.pathname}?${q}${q ? "&" : ""}asked=${how}#ask`);
    }

    function showAnswer(s, how) {
      out.textContent = "";
      out.append(make("h3", { class: "ask-h3" }, how === "nearest" ? TEXT.askedNearest : TEXT.asked));
      const keys = changedKeys(s, C);
      if (keys.length) out.append(readingTable(lines(C, s, keys)));
      if (s.nuclear !== "none") {  // what the first nuclear plants cost at these settings, as the sliders say it
        const c = SE.firstPlants(C.D, estSetting(s, C)), kw = (k) => `$${fmt(c[k] / 1000, 0)}`;
        out.append(make("p", { class: "ask-help" }, TEXT.firstPlants(kw("NucLarge|CNSW"), kw("NucLarge|SEV"), kw("NucSMR|CSA"))));
      }
      out.append(make("p", { class: "ask-help" }, keys.length ? TEXT.everythingElse : TEXT.nothingChanged));
      const a = answer(SE, C, s);
      const sure = howSure(SE, C, s);
      if (!a.ready) { out.append(make("p", { class: "ask-answer" }, a.why || TEXT.notReady)); return; }
      const d = `$${fmt(Math.abs(a.d), 1)} ${a.d > 0 ? "more" : "less"}`;
      const p = make("p", { class: "ask-answer " + (Math.abs(a.d) < 0.05 ? "" : a.d > 0 ? "sl-up" : "sl-down") },
        TEXT.answer(`$${fmt(a.avg, 1)}`, d, `$${fmt(C.base, 1)}`, signed(a.pct)));
      out.append(p);
      if (sure.z != null && Math.abs(a.pct) < sure.z && Math.abs(a.d) >= 0.05) out.append(make("p", { class: "ask-help" }, TEXT.noClear(fmt(sure.z, 1))));
      const ways = bothWays(SE, C, s);
      if (ways.length) {
        out.append(make("h4", { class: "ask-h4" }, TEXT.eachWay));
        const ul = make("ul", { class: "ask-ways" });
        for (const w of ways) {
          const li = make("li");
          const head = w.key === "nuclear" ? `Nuclear built (${NUC_SHORT[w.value]}), $${fmt(w.cost, 0)} per kW`
            : w.key === "life" ? `${LABEL.life}: ${LIFE_SHORT[w.value]}`
            : w.key === "carbon" ? `No 30% rule and a carbon price of $${fmt(w.value, 0)} a tonne` : `${LABEL[w.key]} at ${valueWords(C, w.key, w.value, s)}`;
          li.append(make("span", { class: "ask-way" }, `${head}: ${effectWords(w.effect)}`));
          const bits = w.other.map((o) => {
            if (w.key === "carbon") return `with no 30% rule and no carbon price: ${effectWords(o.effect)}`;
            if (w.key === "life") return `${LIFE_SHORT[o.value]}: ${effectWords(o.effect)}`;
            if (o.choice) return `${NUC_SHORT[o.value]}: ${effectWords(o.effect)}`;
            const where = o.end ? "the slider's end" : "the same distance the other side of CSIRO's";
            const v = w.key === "nuclear" ? `$${fmt(o.value, 0)} per kW` : valueWords(C, w.key, o.value, s);
            return `${v}, ${where}: ${effectWords(o.effect)}`;
          });
          if (bits.length) li.append(make("span", { class: "ask-cmp" }, ` ${TEXT.forComparison} ${bits.join("; ")}`));
          ul.append(li);
        }
        out.append(ul);
      }
      out.append(make("p", { class: "ask-sure" }, sureWords(sure)));
      const again = make("button", { type: "button", class: "button button-alt", id: "ask-again" }, TEXT.again);
      again.addEventListener("click", () => { out.textContent = ""; input.value = ""; input.focus(); });
      const pb = make("p", { class: "ask-btns" });
      pb.append(again);
      out.append(pb);
      standing = { settings: s, at: pb };
    }

    // Any change to the settings afterwards (a slider, a real-world mark, the reset button) makes the answer on screen out
    // of date: say so rather than leave it standing. sliders.js says when it has written new settings to the address.
    let standing = null;
    document.addEventListener("sl-settings", () => {
      if (!standing || !standing.at.isConnected || !outOfDate(standing.settings, location.search, C)) return;
      standing = null;
      out.textContent = "";
      out.append(make("p", { class: "ask-help" }, TEXT.moved));
    });

    let asking = 0;
    async function readAndShow(text) {
      const r = read(text, C), mine = ++asking;
      if (!needsAI(r)) return showReading(r);
      out.textContent = "";
      out.append(make("p", { class: "ask-help" }, TEXT.reading));
      let ai = null, late = false;
      const stop = typeof AbortController === "function" ? new AbortController() : null;
      const timer = setTimeout(() => { late = true; if (stop) stop.abort(); }, AI_WAIT_MS);
      try {
        const res = await fetch(AI_PATH, Object.assign(AI_POST(text), stop ? { signal: stop.signal } : {}));
        if (res.ok && !late) ai = await res.json();
      } catch (err) { ai = null; }
      clearTimeout(timer);
      if (mine !== asking) return;
      const shown = combine(r, ai, C);
      showReading(shown);
      // Say when the AI couldn't help (too slow, too many questions from this address, switched off), so the
      // fixed rules' reading isn't taken for the AI's.
      if (!shown.ai && (late || !ai || ai.ai === false)) out.append(make("p", { class: "ask-help" }, late ? TEXT.aiLate : TEXT.aiOff));
    }
    el("ask-form").addEventListener("submit", (ev) => { ev.preventDefault(); readAndShow(input.value); });
    for (const b of document.querySelectorAll(".ask-ex")) b.addEventListener("click", () => { input.value = b.dataset.ex; readAndShow(input.value); });
    return { C, showAnswer };
  }

  // Read the flag before sliders.js rewrites the address (it drops anything that isn't a setting).
  const startSearch = location.search, startHash = location.hash;
  document.addEventListener("DOMContentLoaded", () => {
    const layout = document.querySelector(".sl-layout");
    if (!layout || !window.SliderEstimate) return;
    const b = box();
    layout.parentNode.insertBefore(b, layout);
    if (startHash === "#ask" || new URLSearchParams(startSearch).has("asked")) b.scrollIntoView();
    Promise.all([fetch("data/sliders.json").then((r) => r.json()), fetch("data/site.json").then((r) => r.json())])
      .then(([D, site]) => {
        const page = setup(window.SliderEstimate, D, site);
        const q = new URLSearchParams(startSearch);
        if (q.has("asked")) page.showAnswer(fromQuery(startSearch, page.C), q.get("asked"));
      })
      .catch((err) => { console.error(err); const out = el("ask-out"); if (out) out.textContent = "The settings data could not be loaded."; });
  });
})();
