// "Make a chart": reads a question typed in everyday words into the page's choices, by fixed wording rules only
// (no AI, nothing leaves the browser). read(text, today) returns { choices, matched, missed }: the choices the
// words set (measure, regions, period, time of day, grouping, chart type), the words each came from, and what
// it couldn't use. Anything the words don't set is left for the page's defaults. Used as window.ChartRead in the
// page and by tests/test_chart_read.js under Node.
(() => {
  const REGIONS = [
    ["nsw", /\b(nsw|new south wales|sydney)\b/], ["qld", /\b(qld|queensland|brisbane)\b/],
    ["sa", /\b(sa|s\.a\.|south australia(?:n)?|adelaide)\b/], ["tas", /\b(tas|tassie|tasmania(?:n)?|hobart)\b/],
    ["vic", /\b(vic|victoria(?:n)?|melbourne)\b/],
  ];
  const ALL_REGIONS = /\b(each|every|all|all the|by|across) (states?|regions?)\b|\bstate by state\b|\bcompare (the )?(states|regions)\b/;
  const NEM = /\b(nem|national(?: electricity market)?|australia(?:-wide)?|the (whole )?grid|east coast|all regions combined|overall)\b/;
  // Fuels: the summaries' keys, with the everyday words for each.
  const FUELS = [
    ["renewables", /\b(renewables?|renewable energy|clean energy|green energy)\b/],
    ["rooftop", /\b(rooftop|roof-top|home|household|small[- ]scale|residential) solar\b|\bsolar (on|from) (roofs|rooftops|homes)\b|\brooftop\b/],
    ["solar", /\b(solar farms?|grid[- ]scale solar|utility[- ]scale solar|large[- ]scale solar|solar)\b/],
    ["wind", /\bwind( farms?| power| generation| output)?\b/], ["coal", /\b(coal|black coal|brown coal)\b/],
    ["gas", /\b(gas|gas[- ]fired)\b/], ["hydro", /\b(hydro|hydroelectric(ity)?|snowy)\b/],
    ["battery", /\b(batter(y|ies)|big batter(y|ies)|storage)\b/],
  ];
  // Measures, most particular first: the first rule that matches wins.
  const MEASURES = [
    ["setters", /\b(set(s|ting)? the price|price[- ]setters?|who set|marginal (unit|generator|fuel)s?)\b/],
    ["built", /\b(built|new (capacity|plants?|farms?|generators?)|capacity added|installed|came online|commissioned|first sent power|how much .* (was|were|got|has been) (added|built))\b/],
    ["cap_share", /\b((hit|hits|reach|reached|hitting|at) the (market )?(price )?cap|market price cap|price cap)\b/],
    ["zero_share", /\b(at or below|zero or (below|less|negative)|or less than) (zero|\$?0)\b/],
    ["neg_share", /\b(negative|below (zero|\$?0)|under (zero|\$?0)|less than (zero|\$?0)|minus)\b/],
    // One spike asked for by its size ("the biggest price spike ever") is the highest price; spikes in general are how often.
    ["price_high", /\b(biggest|largest|highest|tallest|worst|record|top|max(imum)?|most (extreme|expensive)) (ever |all[- ]time |single |5[- ]minute |\w+ )?(price )?spikes?\b|\bspikes?( in (the )?prices?)? (record|peak)\b|\bhow (high|big) (did|was|were|has|have) .*\bspik(e|es|ed)\b/],
    ["high_share", /\b(above|over|more than) \$?300\b|\b(price )?spikes?\b|\bvery (high|expensive)\b/],
    ["price_high", /\b(highest|max(imum)?|(?<!(evening|morning|daily) )peak|top|record( high)?) (ever |all[- ]time )?(5[- ]minute )?prices?\b|\bprice (peaks?|records?)\b/],
    ["price_low", /\b(lowest|min(imum)?|record low) (ever |all[- ]time )?prices?\b/],
    ["price_avg", /\b(plain|simple|unweighted|straight) (average )?(prices?|average)\b/],
    ["demand_max", /\b(peak|highest|maximum|max|record( high)?) (ever |all[- ]time )?(demand|load|consumption)\b|\b(demand|load|consumption) (records?|peaks?)\b/],
    ["demand_mwh", /\b(energy|electricity|power) (used|consumed|use|consumption)\b|\bhow much (electricity|power|energy) (did|was|is|does)\b.*\b(use|used|consume)/],
    ["imports", /\b(import|export)(s|ed|ing|er|ers)?\b|\bnet imports?\b/],
    ["mix", /\b(mix|generation mix|fuel mix|energy mix|where .* (power|electricity) comes? from|sources? of (power|electricity)|by fuel|each fuel|every fuel|all fuels)\b/],
    ["demand_avg", /\b(demand|load|consumption|usage)\b/],
    ["price", /\b(prices?|cost(s|ly)?|wholesale|spot|expensive|cheap(er|est)?|\$\/mwh)\b/],
  ];
  // What Make a chart can't draw yet, and where on the site it is: named, nothing else is drawn in its place.
  const CANT = [
    [/\bcurtail(ed|ment|ing|s)?\b|\boffload(ed|ing)?\b|\bspill(ed|ing)?\b/, "curtailment", "What's built", "/record#curtailed"],
    [/\b(flow(s|ing|ed)? (between|from|to|into|across|out of)|interconnectors?|power flows?)\b/, "flows between states", "Power flows", "/links"],
  ];
  const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
  const MON = "(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)";
  const monthOf = (w) => MONTHS.findIndex((m) => m.startsWith(w.slice(0, 3))) + 1;
  const pad = (n) => String(n).padStart(2, "0");
  const iso = (y, m, d) => `${y}-${pad(m)}-${pad(d)}`;
  const lastDay = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();
  const addDays = (s, n) => new Date(Date.parse(s + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  const SEASONS = { summer: [12, 2], autumn: [3, 5], fall: [3, 5], winter: [6, 8], spring: [9, 11] };
  const HOLIDAYS = [[/\bchristmas eve\b/, 12, 24], [/\bchristmas(?: day)?\b/, 12, 25], [/\bboxing day\b/, 12, 26],
    [/\bnew year'?s eve\b/, 12, 31], [/\bnew year'?s(?: day)?\b/, 1, 1], [/\baustralia day\b/, 1, 26]];

  // A season: the newest whole one before `today`, or with "this", the one under way (to yesterday). Summer runs
  // December to February and is named by the year it ends in.
  function season(name, today, which) {
    const [m0, m1] = SEASONS[name], ty = Number(today.slice(0, 4));
    for (const endY of [ty + 1, ty, ty - 1, ty - 2]) {
      const from = iso(m0 > m1 ? endY - 1 : endY, m0, 1), to = iso(endY, m1, lastDay(endY, m1));
      if (from >= today) continue;
      if (to < today) return { from, to };
      if (which === "this") return { from, to: addDays(today, -1) };
    }
    return null;
  }

  // A period in the words, or null: { from, to, label } as dates in NEM time.
  function period(t, today) {
    const ty = Number(today.slice(0, 4)), tm = Number(today.slice(5, 7));
    const yesterday = addDays(today, -1);
    const fy = (y) => ({ from: iso(y - 1, 7, 1), to: iso(y, 6, 30) });
    const fyNow = tm >= 7 ? ty + 1 : ty;  // the financial year under way, by the year it ends in
    let m;
    // A season named with a split year ("summer 2024-25"): summer runs December to February, so the second year.
    if ((m = t.match(/\bsummer (?:of )?(20\d{2})[-–/](?:20)?(\d{2})\b/)) || (m = t.match(/\b(20\d{2})[-–/](?:20)?(\d{2}) summer\b/))) {
      const endY = 2000 + (Number(m[2]) % 100);
      return { from: iso(endY - 1, 12, 1), to: iso(endY, 2, lastDay(endY, 2)), label: m[0] };
    }
    if ((m = t.match(/\b(last|previous|this|current) (financial year|fy)\b/))) {
      if (m[1] === "last" || m[1] === "previous") return { ...fy(fyNow - 1), label: m[0] };
      return { from: fy(fyNow).from, to: yesterday, label: m[0] };
    }
    // A holiday: the year given, or the newest one before today.
    for (const [re, hm, hd] of HOLIDAYS) {
      const h = t.match(new RegExp(`${re.source}(?:,? (?:in |of )?(20\\d{2}))?`));
      if (!h) continue;
      let y = h[1] ? Number(h[1]) : ty;
      if (!h[1] && iso(y, hm, hd) >= today) y -= 1;
      return { from: iso(y, hm, hd), to: iso(y, hm, hd), label: h[0] };
    }
    // Two seasons named ("winter vs summer"): the newest whole one of each, month by month.
    const two = [...new Set((t.match(/\b(summer|autumn|fall|winter|spring)\b/g) || []))];
    if (two.length >= 2) {
      const got = two.map((n) => season(n, today, "last")).filter(Boolean);
      if (got.length >= 2) {
        return { from: got.map((g) => g.from).sort()[0], to: got.map((g) => g.to).sort().slice(-1)[0], label: two.join(" and "), group: "month" };
      }
    }
    // "now compared to 10 years ago": from that year to yesterday, year by year.
    if ((m = t.match(/\b(\d+|two|three|five|ten|twenty) years ago\b/))) {
      const n = { two: 2, three: 3, five: 5, ten: 10, twenty: 20 }[m[1]] || Number(m[1]);
      return { from: iso(ty - n, 1, 1), to: yesterday, label: m[0], group: "year" };
    }
    if ((m = t.match(/\b(?:fy|financial year)\s*(?:20)?(\d{2})[-–/](?:20)?(\d{2})\b/)) || (m = t.match(/\b(20\d{2})[-–/](\d{2})\b(?! ?\d)/))) {
      const end = 2000 + (Number(m[2]) % 100);
      return { ...fy(end), label: m[0] };
    }
    if ((m = t.match(/\bfy\s*(?:20)?(\d{2})\b/))) return { ...fy(2000 + Number(m[1])), label: m[0] };
    if ((m = t.match(/\b(?:from|between|since)\s+(20\d{2}|19\d{2})\s*(?:to|and|until|-|–)\s*(20\d{2})\b/))) {
      return { from: iso(Number(m[1]), 1, 1), to: iso(Number(m[2]), 12, 31) > today ? yesterday : iso(Number(m[2]), 12, 31), label: m[0] };
    }
    if ((m = t.match(/\b(20\d{2})\s*(?:to|until|through|-|–)\s*(20\d{2})\b/)) && Number(m[2]) > Number(m[1])) {
      return { from: iso(Number(m[1]), 1, 1), to: iso(Number(m[2]), 12, 31) > today ? yesterday : iso(Number(m[2]), 12, 31), label: m[0] };
    }
    if ((m = t.match(/\bsince\s+(20\d{2}|19\d{2})\b/))) return { from: iso(Number(m[1]), 1, 1), to: yesterday, label: m[0] };
    if ((m = t.match(new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)? ${MON},? (20\\d{2})\\b`))) || (m = t.match(/\b(20\d{2})-(\d{2})-(\d{2})\b/))) {
      const d = m[0].match(/^20\d{2}-/) ? m[0] : iso(Number(m[3]), monthOf(m[2]), Number(m[1]));
      return { from: d, to: d, label: m[0] };
    }
    if ((m = t.match(new RegExp(`\\b${MON} (20\\d{2})\\b`)))) {
      const y = Number(m[2]), mo = monthOf(m[1]);
      return { from: iso(y, mo, 1), to: iso(y, mo, lastDay(y, mo)), label: m[0] };
    }
    if ((m = t.match(/\b(this|last|past|previous) (summer|autumn|fall|winter|spring)\b/)) || (m = t.match(/\b()(summer|autumn|fall|winter|spring)\b/))) {
      const y = t.match(new RegExp(`\\b${m[2]} (?:of )?(20\\d{2})\\b`));
      if (y) {
        const [m0, m1] = SEASONS[m[2]], endY = Number(y[1]);
        return { from: iso(m0 > m1 ? endY - 1 : endY, m0, 1), to: iso(endY, m1, lastDay(endY, m1)), label: y[0] };
      }
      const got = season(m[2], today, m[1]);
      if (got) return { ...got, label: m[0].trim() };
    }
    if (/\btoday\b|\bright now\b|\bso far today\b/.test(t)) return { from: today, to: today, label: "today" };
    if (/\byesterday\b/.test(t)) return { from: yesterday, to: yesterday, label: "yesterday" };
    if ((m = t.match(/\b(?:the )?(?:last|past) (\d+|seven|thirty|7|30) days\b/))) {
      const n = { seven: 7, thirty: 30 }[m[1]] || Number(m[1]);
      return { from: addDays(today, -n), to: yesterday, label: m[0] };
    }
    if (/\b(last|past|previous) week\b/.test(t)) return { from: addDays(today, -7), to: yesterday, label: "the last 7 days" };
    if ((m = t.match(/\b(so far )?this week( so far)?\b/))) {
      const back = (new Date(`${today}T00:00:00Z`).getUTCDay() + 6) % 7;  // days since Monday
      return back ? { from: addDays(today, -back), to: yesterday, label: m[0] } : { from: today, to: today, label: m[0] };
    }
    if (/\bthis month\b/.test(t)) return { from: iso(ty, tm, 1), to: yesterday, label: "this month" };
    if (/\b(last|previous) month\b/.test(t)) {
      const y = tm === 1 ? ty - 1 : ty, mo = tm === 1 ? 12 : tm - 1;
      return { from: iso(y, mo, 1), to: iso(y, mo, lastDay(y, mo)), label: "last month" };
    }
    if (/\b(?:the )?(last|past) (12|twelve) months\b|\b(?:the )?past year\b/.test(t)) return { from: addDays(today, -365), to: yesterday, label: "the last 12 months" };
    if (/\bthis year\b/.test(t)) return { from: iso(ty, 1, 1), to: yesterday, label: "this year" };
    if (/\blast year\b/.test(t)) return { from: iso(ty - 1, 1, 1), to: iso(ty - 1, 12, 31), label: "last year" };
    if ((m = t.match(/\b(?:the )?(?:last|past) (\d+|five|ten|two|three) years\b/))) {
      const n = { two: 2, three: 3, five: 5, ten: 10 }[m[1]] || Number(m[1]);
      return { from: iso(ty - n, 1, 1), to: iso(ty - 1, 12, 31), label: m[0] };
    }
    if ((m = t.match(/\b(?:in|during|for|of)?\s*(20[0-2]\d|2009)\b/))) {
      const y = Number(m[1]);
      return { from: iso(y, 1, 1), to: iso(y, 12, 31) > today ? yesterday : iso(y, 12, 31), label: String(y) };
    }
    if ((m = t.match(/\b(ever|all[- ]time|all years|history|historically|over the years|since records began|since 2009|long[- ]term|every year|records?|record[- ](high|low|breaking))\b|\bwhen did\b.*\b(start|starts|started|begin|began|first)\b/))) return { from: "2009-07-01", to: yesterday, label: m[0] };
    return null;
  }

  const TIMES = [
    ["evening", /\b(evening(s)?( peak)?|peak (time|hours|period)|after work|dinner ?time|in the evenings?|5 ?(?:pm)? ?(?:to|-) ?9 ?pm)\b/],
    ["morning", /\b(morning(s)?( peak)?|breakfast)\b/], ["midday", /\b(midday|middle of the day|noon|lunch ?time|the afternoon|afternoons?)\b/],
    ["night", /\b(night(s|time)?|overnight|at night|small hours)\b/], ["daytime", /\b(day ?time|during the day|daylight)\b/],
  ];
  const GROUPS = [
    ["hour", /\b(by|each|every) hour\b|\bhour(ly| of (the )?day| by hour)\b|\b(through|over|across) the day\b|\btime of day\b|\bdaily (pattern|profile|shape)\b/],
    ["fy", /\b(each|every|by|per) financial year\b|\bfinancial years\b/],
    ["year", /\b(each|every|by|per) year\b|\byearly\b|\bannual(ly)?\b|\byear by year\b|\bover the years\b/],
    ["month", /\b(each|every|by|per) month\b|\bmonthly\b|\bmonth by month\b/],
    ["day", /\b(each|every|by|per) day\b|\bdaily\b|\bday by day\b/],
    ["fuel", /\b(by|each|every|per) fuel\b|\bby (source|technology|type)\b/],
    ["region", /\b(by|each|every|per) (state|region)\b/],
  ];
  const TYPES = [["hist", /\b(how often|distribution|histogram|spread|frequency)\b/], ["compare", /\b(compare|comparison|versus|vs\.?|against)\b/]];

  // Words that carry no choice of their own.
  const STOP = new Set(("a an the of in on at to for by from and or with is was were are be been do does did show me chart graph plot draw " +
    "what how much many which where who whats there it its this that these those i want see give tell about over during per each " +
    "every last past since than then all any some much more most less most often time times often between like as up down please " +
    "can could would has have had get got make made year years month months day days week weeks grid power electricity market " +
    "whole across total now output generation generate generates generated produce produced burn burns burned compared").split(" "));

  function read(text, today) {
    const t = ` ${String(text || "").toLowerCase().replace(/[’']/g, "'").replace(/\s+/g, " ").trim()} `;
    const matched = {}, choices = {};
    const hit = (key, value, words) => { choices[key] = value; matched[key] = words; };
    // Regions: every one named, or all of them; the NEM when named or when none is.
    const named = REGIONS.filter(([, re]) => re.test(t)).map(([k]) => k);
    if (ALL_REGIONS.test(t)) hit("regions", ["nsw", "qld", "sa", "tas", "vic"], t.match(ALL_REGIONS)[0]);
    else if (named.length) hit("regions", named, named.join(", "));
    else if (NEM.test(t)) hit("regions", ["nem"], t.match(NEM)[0]);
    // A fuel named turns a general measure into that fuel's output; a share asks for its share.
    const fuels = FUELS.filter(([, re]) => re.test(t)).map(([k]) => k);
    // "rooftop solar" names rooftop solar only, unless solar farms are named too.
    if (fuels.includes("rooftop") && fuels.includes("solar") && !/\b(solar farms?|grid[- ]scale solar|utility[- ]scale solar)\b/.test(t)) fuels.splice(fuels.indexOf("solar"), 1);
    const measure = MEASURES.find(([, re]) => re.test(t));
    const share = /\b(share|percent(age)?|proportion|%|how much of)\b/.test(t);
    if (measure && !(fuels.length && ["demand_avg", "mix", "price"].includes(measure[0]) && !/\b(price|cost)/.test(t))) {
      hit("measure", measure[0], t.match(measure[1])[0].trim());
      if (fuels.length && ["setters", "built"].includes(measure[0])) hit("fuels", fuels, fuels.join(", "));
    } else if (fuels.length) {
      hit("measure", share ? "fuel_share" : "fuel", fuels.join(", "));
      hit("fuels", fuels, fuels.join(", "));
    }
    const p = period(t, today);
    if (p) hit("period", { from: p.from, to: p.to }, p.label);
    if (p && p.group && !GROUPS.some(([, re]) => re.test(t))) hit("group", p.group, p.label);
    // One time of day narrows the chart to it; two or more (morning against evening) are compared through the
    // day, hour by hour, unless another grouping was asked for.
    const times = TIMES.filter(([, re]) => re.test(t));
    if (times.length === 1) hit("time", times[0][0], t.match(times[0][1])[0].trim());
    const group = GROUPS.find(([, re]) => re.test(t));
    if (group) hit("group", group[0], t.match(group[1])[0].trim());
    else if (times.length > 1) hit("group", "hour", times.map(([, re]) => t.match(re)[0].trim()).join(", "));
    const type = TYPES.find(([, re]) => re.test(t));
    // "How often" with a measure that is already how often (below $0, at the cap, who set the price) isn't a distribution.
    const often = ["neg_share", "zero_share", "high_share", "cap_share", "setters"].includes(choices.measure) && /\bhow often\b/.test(t);
    if (type && !(type[0] === "hist" && often)) hit("type", type[0], t.match(type[1])[0].trim());
    // A price threshold other than $300 ("above $1000"): prices above $300 are the nearest the page has.
    const over = t.match(/\b(above|over|more than|exceeding|higher than|beyond) \$ ?(\d[\d,]*)(\.\d+)?\b/);
    let near = null;
    if (over && Number(over[2].replace(/,/g, "")) > 0 && Number(over[2].replace(/,/g, "")) !== 300 && (!choices.measure || ["price", "high_share", "price_avg"].includes(choices.measure))) {
      hit("measure", "high_share", over[0]);
      near = { asked: `above $${Number(over[2].replace(/,/g, "")).toLocaleString("en-AU")}`, shown: "above $300" };
    }
    const cant = CANT.find(([re]) => re.test(t));
    // What wasn't used: conditions ("when the wind was low") can't be read by rules; places outside the NEM aren't in
    // AEMO's records here; and any other word left over once every matched phrase is taken out is listed.
    const missed = [];
    if (/\b(when|while|whenever|if) (the )?\w+ (was|were|is|are)\b/.test(t)) missed.push("conditions such as \"when the wind was low\"");
    if (/\bwhy\b/.test(t)) missed.push("reasons: a chart shows what AEMO's records say, not why");
    const outside = t.match(/\b(wa|western australia|perth|nt|northern territory|darwin|new zealand)\b/);
    // Leftover words, found twice: with the period's own words taken out before the other phrases and after them
    // (a period phrase can overlap one: "record low prices", "financial year 2023-24"); a word is unused only if both
    // ways leave it.
    const left = (periodFirst) => {
      let rest = t;
      if (periodFirst && matched.period) rest = rest.replace(String(matched.period).toLowerCase(), " ");
    const used = [...REGIONS.map(([, r]) => r), ALL_REGIONS, NEM, ...FUELS.map(([, r]) => r), ...MEASURES.map(([, r]) => r),
      ...TIMES.map(([, r]) => r), ...GROUPS.map(([, r]) => r), ...TYPES.map(([, r]) => r), ...CANT.map(([r]) => r), ...HOLIDAYS.map(([r]) => r),
      /\b(share|percent(age)?|proportion|%|how much of)\b/, /\b(\d+|two|three|five|ten|twenty) years ago\b/, /\b(financial year|fy)\b/,
      /\b(average|avg)\b/, ...(matched.period ? [/\b(summer|autumn|fall|winter|spring)\b/] : []), ...(choices.measure === "built" ? [/\bnew\b/] : []),
      ...(over && near ? [new RegExp(over[0].replace(/[$.]/g, "\\$&"))] : [])];
      for (const re of used) rest = rest.replace(new RegExp(re.source, "g"), " ");
      if (!periodFirst && matched.period) rest = rest.replace(String(matched.period).toLowerCase(), " ");
      return rest.replace(/[^a-z0-9$' -]/g, " ").split(/\s+/).filter((w) => w && !STOP.has(w) && !/^\d+$/.test(w));
    };
    const after = new Set(left(false)), unused = left(true).filter((w) => after.has(w));
    return { choices, matched, missed, unused: [...new Set(unused)], outside: outside ? outside[0] : null, near,
      times: times.length > 1 ? times.map(([k, re]) => [k, t.search(re)]).sort((x, y) => x[1] - y[1]).map(([k]) => k) : null,
      cant: cant ? { what: cant[1], page: cant[2], href: cant[3] } : null };
  }

  // Step 2: when the AI is asked, and how its reading is combined with the rules' (tests/chart_questions*.json).
  // The AI is asked only when the rules found no measure or left words unused, the question names nothing outside
  // the NEM or this page, and it is about electricity at all (otherwise the page says it couldn't tell what to chart).
  const ENERGY = /\b(electric\w*|power|energy|grid|prices?|pric(ey|ier|iest)|cost\w*|dear\w*|cheap\w*|spot|wholesale|demand|load|draw|consum\w*|use[ds]?|usage|gobbl\w*|generat\w*|output|produc\w*|mw|megawatts?|gw|gwh|mwh|kwh|kilowatts?|solar|sun\w*|rooftops?|panels?|wind(s|y|ier|iest|mills?|farms?)?|breez\w*|turbines?|juice|watts?|coal|gas|hydro|dams?|water|batter\w*|storage|renewabl\w*|green|fossil|imports?|exports?|borders?|bought|sold|buy|sell|interconnect\w*|built|capacity|curtail\w*|nem)\b/;
  function needsAI(got, text) {
    if (got.outside || got.cant) return false;
    if (got.choices.measure && !got.unused.length && !got.missed.length) return false;
    return ENERGY.test(String(text || "").toLowerCase());
  }
  // Only these fields come from the AI; and it may only fill what the rules left, or make a broad measure the rules
  // found more particular when the question's own words point that way. Dates, places and fuels the rules read stand.
  const FROM_AI = ["measure", "regions", "fuels", "period"];
  const NARROWER = {
    price: [["price_high", /\b(highest|dearest|max(imum)?|peak|top|most expensive)\b/], ["price_low", /\b(lowest|cheapest|min(imum)?|least expensive)\b/],
      ["neg_share", /\b(negative|below (zero|\$?0)|under (zero|\$?0))\b/], ["zero_share", /\b(free|zero|nothing|\$?0)\b/],
      ["high_share", /\b(over|above|more than) \$?300\b|\b(spikes?|through the roof|sky[- ]high)\b/], ["cap_share", /\b(cap|ceiling|limit)\b/]],
    demand_avg: [["demand_max", /\b(peak|highest|maximum|max|record|most|top)\b/], ["demand_mwh", /\b(energy|used|use|consum\w*|gobbl\w*|total|how much)\b/]],
    fuel: [["fuel_share", /\b(share|slice|fraction|portion|percent(age)?|proportion|part|how much of|green)\b/]],
    mix: [["fuel_share", /\b(share|slice|fraction|portion|percent(age)?|proportion|part|how much of|green)\b/], ["fuel", /./]],
  };
  function combine(rules, ai, text) {
    const t = String(text || "").toLowerCase(), out = { ...rules };
    for (const k of FROM_AI) if (ai[k] != null && out[k] == null) out[k] = ai[k];
    const ways = rules.measure && NARROWER[rules.measure];
    const way = ways && ai.measure && ways.find(([m, re]) => m === ai.measure && re.test(t));
    if (way) { out.measure = ai.measure; if (ai.fuels && !rules.fuels) out.fuels = ai.fuels; }
    return out;
  }

  const api = { read, period, needsAI, combine };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else window.ChartRead = api;
})();
