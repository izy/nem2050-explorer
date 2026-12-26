"""The bot's replies (nemdata/src/bot.js), with a fake model and fake tools: a reply goes out only if every number in it
is in what the tools returned, under the field it names, and the rules (length, links, tags) are kept."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const b = await import(process.argv[1]);
const now = Date.parse("2026-12-25T10:00:00Z"), nem = b.nemNow(now), out = { nem };
const DATA = [{ answer: { from: "2026-12-24", to: "2026-12-24", rows: [{ region: "Queensland", average_price: 107.97, lowest_price: -33.4, highest_price: 15100.5, highest_at: "2026-12-24 17:55", station: "Hornsdale 2" }],
  solar_mw: 12389, renewable_share: 0.6031, revenue: 4210345.6, energy_mwh: { wind: 7924411, gas: 1728507 },
  by_region: [{ region: "Victoria", average_price: 53.64 }, { region: "South Australia", average_price: 77.93 }, { region: "Queensland", average_price: 70.6 }],
  columns: ["half_hour_ending", "price", "demand"], half_hours: [["2026-12-25T21:00", 77.69, 6856]], notices: ["Cancelled for 01/01/2027 at 1445 hrs", "Published 2 to 6 weeks after the month"] } }];
const f = (shown, value, field) => ({ shown, value, field });
const c = (text, figures, q = "how did queensland go yesterday?") => b.checkReply({ text, figures }, DATA, q, nem);
out.check = {
  good: c("Queensland averaged $108/MWh on 24 December 2026.", [f("$108", 107.97, "average_price")]),
  time: c("It hit $15,100/MWh at 5:55 pm on 24 December.", [f("$15,100", 15100.5, "highest_price")]),
  negative: c("The lowest was -$33/MWh on 24 December.", [f("-$33", -33.4, "lowest_price")]),
  gw: c("Rooftop and solar farms reached 12.4 GW.", [f("12.4 GW", 12389, "solar_mw")]),
  share: c("Renewables were 60% of generation.", [f("60%", 0.6031, "renewable_share")]),
  millions: c("It earned $4.2 million.", [f("$4.2 million", 4210345.6, "revenue")]),
  name: c("Hornsdale 2 averaged $108/MWh.", [f("$108", 107.97, "average_price")]),
  path: c("Queensland averaged $108/MWh.", [f("$108", 107.97, "answer.rows[0].average_price")]),
  describedField: c("Queensland averaged $108/MWh.", [f("$108/MWh", 107.97, "average_price (Queensland)")]),
  belowZero: c("Queensland averaged $108/MWh, with some prices below $0.", [f("$108", 107.97, "average_price")]),
  twh: c("Wind made 7.9 TWh.", [f("7.9 TWh", 7924411, "energy_mwh.wind")]),
  millionMwh: c("Wind made 7.9 million MWh.", [f("7.9 million MWh", 7924411, "wind")]),
  aboutRound: c("Wind made about 7,900,000 MWh.", [f("7,900,000 MWh", 7924411, "wind")]),
  column: c("The forecast is $78/MWh for the half hour to 9 pm.", [f("$78/MWh", 77.69, "price")]),
  noticeDates: c("A notice for 1 January 2027 was cancelled at 2:45 pm.", []),
  dateRange: c("It was $108/MWh for 24 to 25 December.", [f("$108", 107.97, "average_price")]),
  dataWords: c("It comes out 2 to 6 weeks later.", []),
  asked: c("No: Queensland averaged $108/MWh, not $500.", [f("$108", 107.97, "average_price")], "was it $500 yesterday?"),
  roundedValue: c("Renewables were 60.3% of generation.", [f("60.3%", 0.603, "renewable_share")]),
  notedDate: b.checkReply({ text: "Queensland averaged $108/MWh. Rooftop figures start in August 2016.", figures: [f("$108", 107.97, "average_price")] }, DATA, "q", nem, 280, ["Rooftop solar from August 2016."]),
  hyphens: c("The lowest was $\u201133/MWh.", [f("$\u201133", -33.4, "lowest_price")]),
  wrongUnit: c("Wind made 7.9 GWh.", [f("7.9 GWh", 7924411, "energy_mwh.wind")]),
  powerForEnergy: c("Wind made 7,924,411 MW.", [f("7,924,411 MW", 7924411, "energy_mwh.wind")]),
  wrongRegion: c("Tasmania averaged $54/MWh.", [f("$54", 53.64, "average_price")]),
  shortNumberWrongField: c("There were 60 spikes.", [f("60", 60, "spikes")]),
  invented: c("Queensland averaged $95/MWh.", [f("$95", 95, "average_price")]),
  misrounded: c("Queensland averaged $110/MWh.", [f("$110", 107.97, "average_price")]),
  unlisted: c("Queensland averaged $108/MWh, up 12%.", [f("$108", 107.97, "average_price")]),
  wrongDate: c("Queensland averaged $108/MWh on 23 December 2026.", [f("$108", 107.97, "average_price")]),
  wrongTime: c("It hit $15,100/MWh at 6:05 pm.", [f("$15,100", 15100.5, "highest_price")]),
  wrongYear: c("Queensland averaged $108/MWh in 2019.", [f("$108", 107.97, "average_price")]),
  askedYear: c("Queensland averaged $108/MWh in 2019.", [f("$108", 107.97, "average_price")], "what about 2019?"),
  link: c("Queensland averaged $108/MWh. See nemdata.gencost2050.au", [f("$108", 107.97, "average_price")]),
  tag: c("@someone Queensland averaged $108/MWh.", [f("$108", 107.97, "average_price")]),
  long: c(`Queensland averaged $108/MWh. ${"x".repeat(280)}`, [f("$108", 107.97, "average_price")]),
  empty: c("", []),
  noTool: b.checkReply({ text: "Hello.", figures: [] }, [], "hi", nem),
};
out.clean = b.cleanQuestion("@NEMdata what's the\nprice in SA? https://t.co/abc @someone_else thanks");
const tools = b.botTools();
out.prompt = b.systemPrompt(tools).length;
out.steady = b.systemPrompt(tools, true) === b.systemPrompt(b.botTools(), true) && !b.systemPrompt(tools, true).includes(nem.date);
out.usd = b.usd({ model: "@cf/deepseek-ai/deepseek-v4.1-flash-1214", prompt_tokens: 20000, seen_tokens: 15000, completion_tokens: 100 });
out.tools = { names: [...tools.keys()], nulls: [...tools.values()].flatMap((t) => Object.values(t.function.parameters.properties)).filter((p) => !p.type || p.type === "null" || (p.enum || []).includes(null)).length };
// A whole conversation: a tool opened and used, a reply that fails the check, one that passes, and the second reading.
const say = (name, args) => ({ choices: [{ message: { tool_calls: [{ id: "a", function: { name, arguments: JSON.stringify(args) } }] } }], usage: { prompt_tokens: 100, completion_tokens: 10 } });
const yes = say("verdict", { correct: true, problem: "" }), no = say("verdict", { correct: false, problem: "That is Victoria's price." });
const run = async (steps, verdicts = [yes], post = "@NEMdata qld price yesterday?", model = "@cf/zai-org/glm-4.7-flash") => { const asked = [], given = [], read = []; let n = 0, v = 0; const r = await b.answerQuestion(post, { now, tools, model,
  ai: async (messages, offered, model) => { if (offered[0].function.name === "verdict") { read.push([model, messages[1].content]); return verdicts[Math.min(v++, verdicts.length - 1)]; }
    given.push(offered.map((t) => t.function.name)); return steps[Math.min(n++, steps.length - 1)]; },
  call: async (name, args) => { asked.push([name, args]); return { structuredContent: { answer: DATA[0].answer, credit: "x" } }; } }); return { ...r, asked, given, read }; };
const drawing = say("draw_chart", { what: "price", regions: ["qld"], period: "today" });
const open = say("open_tools", { names: ["prices", "nonsense"] });
const get = say("prices", { region: "qld", from: "2026-12-24", detail: "daily", page: null });
const reply = (text, figures, kind = "answer") => say("send_reply", { kind, text, figures });
const wrong = reply("Queensland averaged $95/MWh.", [f("$95", 95, "average_price")]), right = reply("Queensland averaged $108/MWh on 24 December.", [f("$108", 107.97, "average_price")]);
out.twoGoes = await run([open, get, wrong, right]);
out.allTools = await run([get, right], [yes], "@NEMdata qld price yesterday?", "@cf/deepseek-ai/deepseek-v4.1-flash-1214");
out.neverRight = await run([open, get, wrong]);
out.misread = await run([open, get, right], [no, yes]);
out.neverBorneOut = await run([open, get, right], [no]);
out.noVerdict = await run([open, get, right], [{ response: "Looks fine" }]);
out.report = await run([open, get, reply("Queensland averaged $108/MWh on 24 December.", [f("$108", 107.97, "average_price")], "report")]);
out.sumsFirst = b.readerMessages("q", "x", [{ answer: { a: 1 } }, { answer: { b: 2 } }, { calculated: { result: 3 } }], nem)[1].content;
out.reportRules = b.readerMessages("a report", "x", DATA, nem, true)[0].content;
out.kinds = Object.fromEntries(await Promise.all(Object.keys(b.LINES).map(async (k) => [k, await run([reply(k === "not_in_data" ? "" : "something rude", [], k)])])));
out.chatty = await run([{ response: "It was about $108." }]);
out.noQuestion = await run([get], [yes], "@NEMdata");
out.lines = b.LINES;
{ // A chart: drawn from the tools' figures, attached to the reply, and never the model's numbers.
  const steps = [drawing, reply("Queensland's price today is on the chart.", [])]; let n = 0; const read = [];
  const r = await b.answerQuestion("@NEMdata chart of qld price today", { now, tools, model: "anthropic/claude-haiku-5.5",
    ai: async (m, offered) => { if (offered[0].function.name === "verdict") { read.push(m[0].content); return yes; } return steps[Math.min(n++, 1)]; },
    call: async (name, a) => ({ structuredContent: { answer: { intervals: [["00:05", 50], ["00:10", 60], ["00:15", -20], ["00:30", 90]].map(([interval_ending, price]) => ({ interval_ending, price, demand: 6000, coal: 100 })) } } }) });
  out.chart = { ok: r.ok, text: r.text, svg: r.chart.svg, trace: JSON.stringify(r.trace), read: read[0] };
}
{ // A table: filled from the tool's own answer, attached, and the reply's figures still looked up in the data. A picture drawn later takes its place.
  const table = say("draw_table", { tool: "prices", inputs: { region: "all", from: "2026-12" } }), other = say("draw_table", { tool: "chart_stats", inputs: {} }), rows = [["Queensland", 107.97], ["Victoria", 53.64]].map(([region, average]) => ({ region, period: "2026-12", average }));
  const go = async (steps) => { let n = 0; const read = [], told = []; const r = await b.answerQuestion("@NEMdata table of prices in qld and vic", { now, tools, model: "anthropic/claude-haiku-5.5",
    ai: async (m, offered) => { if (offered[0].function.name === "verdict") { read.push(m[0].content); return yes; } told.push(m[m.length - 1].content); return steps[Math.min(n++, steps.length - 1)]; },
    call: async (name) => ({ structuredContent: { answer: name === "prices" ? { from: "2026-12-01", to: "2026-12-24", rows_by: "month", rows } : { intervals: [["00:05", 50], ["00:10", 60]].map(([interval_ending, price]) => ({ interval_ending, price, demand: 6000 })) }, definitions: { average: "the plain average" } } }) }); return { r, read, told }; };
  const good = reply("Queensland averaged $108/MWh.", [f("$108", 107.97, "average")]), bad = reply("Queensland averaged $111/MWh.", [f("$111", 111, "average")]);
  const one = await go([table, bad, good]), two = await go([table, drawing, good]);
  out.table = { ok: one.r.ok, svg: one.r.chart.svg, read: one.read[0], told: one.told[1], refused: one.told[2], reads: one.read.length, later: two.r.chart.svg.includes("wholesale price"), results: two.r.results.map((x) => x.answer.table || x.answer.chart), laterRead: two.read[0], other: (await go([other, good])).told[1], defs: one.r.results[0].definitions };
}
{ const c = await import(process.argv[1].replace("bot.js", "botchart.js")); const asked = [];
  const day = async (name, a) => { asked.push([name, a.region, a.date || a.from, a.start || a.detail, a.end || a.to]); if (name === "day_on_the_grid") return { structuredContent: { answer: { intervals: [{ interval_ending: "04:05", price: 1, demand: 5, coal: 300, wind: 100, rooftop: 50 }, { interval_ending: "04:10", price: 1, demand: 5, coal: 310, wind: 90, rooftop: null }] } } };
    return { structuredContent: { answer: { rows: ["2026-01", "2026-02", "2026-03"].map((period) => ({ period, region: "Queensland", average: 80, energy_mwh: { coal: 3e6, solar: 1e6, rooftop: null } })), next_page: null } } }; };
  const at = Date.parse("2026-12-25T10:00:00Z"), go = (a) => c.drawChart(a, day, at);
  out.charts = { nem: await go({ what: "generation", regions: ["nem"], period: "trading_day" }), months: await go({ what: "generation", regions: ["qld"], from: "2026-01-01", to: "2026-03-31" }), part: await c.drawChart({ what: "generation", regions: ["qld"], from: "2026-01-01", to: "2026-03-20" }, day, Date.parse("2026-03-20T10:00:00Z")), two: await go({ what: "price", regions: ["nsw", "qld"], period: "trading_day" }) };
  out.chartErrors = [await go({ what: "generation", regions: ["nsw", "qld"] }), await go({ what: "price", regions: ["nem"] }), await go({ what: "bids", regions: ["nsw"] }), await go({ what: "price", regions: ["nsw"], from: "yesterday" })].map((x) => !!x.error);
  out.chartAsked = asked.slice(0, 5);
}
{ // A day known for something: said beside the figures, only where the state and the day are named.
  const k = await import(process.argv[1].replace("bot.js", "botfacts.js")), words = Object.fromEntries([["New South Wales", /NSW/i], ["Queensland", /Qld|Queensland/i], ["Victoria", /Vic/i], ["South Australia", /\bSA1?\b|South Australia/i], ["Tasmania", /Tas/i]]), n = (a) => k.knownFor(a, words).length;
  out.days = { sa: n({ region: "sa", from: "2016-09-28" }), name: n({ region: "South Australia", date: "2016-09-28" }), later: n({ region: "SA1", from: "2016-10-02", to: "2016-10-05" }), vicThen: n({ region: "vic", from: "2016-09-28" }), all: n({ region: "all", from: "2016-09-28" }), none: n({ from: "2016-09-28" }),
    week: n({ region: "sa", from: "2016-09-22", to: "2016-09-28" }), eight: n({ region: "sa", from: "2016-09-21", to: "2016-09-28" }), month: n({ region: "sa", from: "2016-09" }), toMonth: n({ region: "sa", from: "2016-09-28", to: "2016-10" }), dayAfter: n({ region: "qld", from: "2021-05-26" }), day: n({ region: "qld", trading_day: "2021-05-25" }),
    timed: n({ station: "Callide C", from: "2021-05-25 14:00", to: "2021-05-26 00:00" }), otherPlant: n({ station: "Bayswater", from: "2021-05-25" }), suspended: n({ regions: ["tas"], from: "2022-06-20", to: "2022-06-20" }), storm: n({ inputs: { region: "vic", from: "2024-02-13" } }), clock: n({ region: "vic", date: "2024-02-13", from: "10:00", to: "12:00" }), nothing: n({}) };
  out.dayRows = k.DAYS.map((d) => [d.from <= d.to, d.text.length]);
  const seen = []; let i = 0; const steps = [say("prices", { region: "sa", from: "2016-09-28", detail: "daily" }), reply("SA averaged $108/MWh.", [])];
  await b.answerQuestion("@NEMdata sa price 28 September 2016?", { now, tools, model: "anthropic/claude-haiku-5.5", ai: async (m, offered) => { if (offered[0].function.name === "verdict") return yes; seen.push(m[m.length - 1].content); return steps[Math.min(i++, 1)]; }, call: async () => ({ structuredContent: { answer: DATA[0].answer } }) });
  out.dayTold = seen[1];
  out.facts = k.FACTS;
  // What the facts and the days say can be said back: their times, dates and figures pass the check.
  const fact = async (topics, text, figures = []) => b.checkReply({ text, figures }, [await k.aboutTheMarket({ topics })], "how?", nem);
  out.saidBack = [await fact("free_midday_power", "It's free 11 am to 2 pm in NSW and 12 pm to 3 pm in SA, up to 24 kWh a day, since 1 July 2026.", [f("24 kWh", 24, "free_kwh_a_day")]),
    await fact("how_big_is_the_nem", "It made 217 TWh in 2024; China used over 9,500 TWh in 2025.", [f("217 TWh", 217e6, "nem_generation_in_2024_mwh"), f("9,500 TWh", 9500e6, "china_used_in_2025_mwh")]),
    await fact("sa_blackout_2016", "South Australia lost power at 4:18 pm NEM time on 28 September 2016."),
    ...k.DAYS.map((d) => b.checkReply({ text: d.text, figures: [] }, [{ known_for: [d.text] }], "how?", nem))];
}
out.lacking = await run([reply("I don't have planned outages. I do have what each unit is putting out.", [], "not_in_data")]);
out.lackingRefused = await run([reply("I don't have prices.", [], "not_in_data")], [no]);
{ // The trading day: 4 am to 4 am, weighted by demand, from two calendar days.
  const seen = [], t = (h, p, d) => ({ interval_ending: h, price: p, demand: d });
  const call = async (name, a) => { seen.push([a.region, a.date, a.start, a.end]); return { structuredContent: { answer: { intervals: a.start === "04:00" ? [t("04:05", 10, 6000), t("04:10", 40, 12000), t("04:15", null, 1)] : [t("00:05", 100, 6000)] } } }; };
  const at = (iso) => Date.parse(iso);
  out.day = await b.tradingDay({}, call, at("2026-12-25T10:00:00Z")); out.daySeen = seen.length;
  out.afterMidnight = await b.tradingDay({ region: "nsw" }, call, at("2026-12-25T16:00:00Z"));
  
  const units = async (name, a) => { seen.push(a); const m = a.from.slice(5); return { structuredContent: { answer: { rows: [{ unit: "A", station: "Alpha", capacity_mw: 100, energy_mwh: 86400, months_counted: 3, capacity_factor_pct: 40 }, { unit: "B", station: "Beta", capacity_mw: 100, energy_mwh: 21600, months_counted: 3, capacity_factor_pct: 10 }], next_page: null } } }; };
  out.fleetDrawn = await b.fleetPicture({ fuel: "wind", region: "vic", from: "2026-01", chart: true }, units, at("2026-12-25T10:00:00Z")); out.fleetPlain = await b.fleetPicture({ fuel: "wind", region: "vic", from: "2026-01" }, units, at("2026-12-25T10:00:00Z"));
  out.fleet = await b.fleetCapacityFactor({ fuel: "wind", region: "vic", from: "2026-01" }, units, at("2026-12-25T10:00:00Z")); out.fleetAsked = seen.at(-1);
  out.fleetBad = [await b.fleetCapacityFactor({ fuel: "nuclear", from: "2026-01" }, units, 0), await b.fleetCapacityFactor({ fuel: "wind", from: "2026" }, units, 0), await b.fleetCapacityFactor({ fuel: "wind", from: "2020-01", by: "month" }, units, at("2026-12-25T10:00:00Z"))];
  out.dayBad = [await b.tradingDay({ trading_day: "2027-01-01" }, call, at("2026-12-25T10:00:00Z")), await b.tradingDay({ region: "wa" }, call, at("2026-12-25T10:00:00Z"))];
}
{ const t = b.botTools(); out.unwrapped = [b.unwrapped({ inputs: { measure: "price", region: "sa", from: null }, kind: "lines" }, t.get("interval_stats")), b.unwrapped({ inputs: { a: 1 }, kind: "lines" }, t.get("chart_stats")), b.unwrapped({ region: "sa" }, t.get("prices"))]; }
out.asks = [b.calculate({ what: "a", sum: "quotient", numbers: [200, 0.85] }, [{ answer: { price: 1 } }], "a 100MW/200MWh battery, assume 85% round trip"), b.calculate({ what: "a", sum: "product", numbers: [133.88, 200] }, [{ answer: { price: 133.8812 } }], "200MWh"), b.calculate({ what: "a", sum: "difference", numbers: [13, 10] }, [{ answer: { price: 13.4, low: 10 } }])];
{ const rec = [{ answer: { regions: [{ region: "Victoria", records: [{ record: "Highest demand in a 5-minute interval", unit: "MW", value: 10783.7, date: "2026-01-27", since: "2010-11-01" }] }] } }], say = (text) => b.checkReply({ kind: "answer", text, figures: [{ shown: "10,784 MW", value: 10783.7, field: "value" }] }, rec, "whats the most power victoria has ever used", nem); out.records = [say("Victoria's highest demand ever is 10,784 MW, on 27 January 2026."), say("Victoria's highest demand since records here began in November 2010 is 10,784 MW, on 27 January 2026.")]; }
out.emergency = b.checkReply({ kind: "answer", text: "I can't see street outages. If anyone is in danger call 000.", figures: [] }, [{ answer: {} }], "is the power out in Cairns", nem);
out.sums = { total: b.calculate({ what: "wind and gas", sum: "total", numbers: [7924411, 1728507] }, DATA), change: b.calculate({ what: "x", sum: "percent_change", numbers: [53.64, 70.6] }, DATA),
  share: b.calculate({ what: "x", sum: "share_percent", numbers: [1728507, 7924411] }, DATA), invented: b.calculate({ what: "x", sum: "total", numbers: [7924411, 12] }, DATA), three: b.calculate({ what: "x", sum: "difference", numbers: [53.64, 70.6, 77.93] }, DATA) };
out.summed = await run([open, get, say("calculate", { what: "wind and gas", sum: "total", numbers: [7924411, 1728507] }), reply("Wind and gas made 9.7 million MWh.", [f("9.7 million MWh", 9652918, "result")])]);
const talk = [{ role: "system", content: "S" }, { role: "user", content: "Q" }, { role: "assistant", content: "", tool_calls: [{ id: "a", type: "function", function: { name: "prices", arguments: '{"region":"sa"}' } }, { id: "b", type: "function", function: { name: "records", arguments: "{}" } }] },
  { role: "tool", tool_call_id: "a", name: "prices", content: "{}" }, { role: "tool", tool_call_id: "b", name: "records", content: "{}" }];
out.claude = b.modelInput("anthropic/claude-haiku-5.5", talk, [tools.get("prices")]);
out.claudeOdd = b.modelInput("anthropic/claude-haiku-5.5", [{ role: "user", content: "Q" }, { role: "assistant", content: " \n", tool_calls: [{ id: "a", type: "function", function: { name: "prices", arguments: "[]" } }] }, { role: "tool", tool_call_id: "a", content: "{}" }], [tools.get("prices")])[0].messages[1].content;
out.openai = b.modelInput("openai/gpt-6-luna", talk, [tools.get("prices")]);
out.claudeSays = b.readModel({ content: [{ type: "text", text: "Looking." }, { type: "tool_use", id: "x", name: "prices", input: { region: "sa" } }] });
out.claudeUsage = b.readUsage({ usage: { input_tokens: 10, cache_read_input_tokens: 90, cache_creation_input_tokens: 5, output_tokens: 7 } });
out.shape = b.readModel({ tool_calls: [{ name: "prices", arguments: { region: "sa" } }], response: "" });
out.long = b.forModel({ structuredContent: { answer: { prices: Array(9000).fill(100.25) } } });
out.shortened = b.forModel({ structuredContent: { answer: { whole_period: Array(40).fill({ region: "Victoria", average: 53.64 }), rows: Array(9000).fill(100.25) } } });
out.wrapped = b.forModel({ content: [{ text: JSON.stringify({ error: "No such region" }) }] });
// The trial address: on the development site only, with our own header, inside its budget.
const req = (body, headers = { "X-Nemdata-Test": "t" }) => new Request("https://x/api/bot-try", { method: "POST", headers, body: JSON.stringify(body) });
out.prod = (await b.serveBotTry(req({ question: "price?" }), { AI: {} }, null, now)).status;
out.noHeader = (await b.serveBotTry(req({ question: "price?" }, {}), { SITE_ENV: "dev", AI: {} }, null, now)).status;
out.badModel = (await b.serveBotTry(req({ question: "price?", model: "@cf/x/y" }), { SITE_ENV: "dev", AI: {} }, null, now)).status;
let ran = 0;
out.uncounted = (await b.serveBotTry(req({ question: "price?" }), { SITE_ENV: "dev", AI: { async run() { ran++; } } }, null, now)).status;
out.ranUncounted = ran;
// The whole address, from the post to the reply, with each maker's own shapes, a spending count and a tool that fails.
const spent = [];
const LOG = { prepare: (sql) => ({ sql, bind(...a) { this.a = a; return this; }, async run() {}, async first() { return null; } }), async batch(list) { for (const x of list) if (/INTO ai_spend/.test(x.sql)) spent.push(x.a[1]); } };
const makers = {
  "anthropic/claude-haiku-5.5": (name, args) => ({ content: [{ type: "tool_use", id: "t1", name, input: args }], usage: { input_tokens: 100, cache_read_input_tokens: 900, output_tokens: 20 } }),
  "openai/gpt-6-luna": (name, args) => ({ choices: [{ message: { tool_calls: [{ id: "t1", function: { name, arguments: JSON.stringify(args) } }] } }], usage: { prompt_tokens: 1000, completion_tokens: 20, prompt_tokens_details: { cached_tokens: 900 } } }),
};
out.whole = {};
for (const [model, say1] of Object.entries(makers)) {
  let n = 0; const inputs = [];
  const AI = { async run(m, input, options) { inputs.push([m, Object.keys(input).sort(), options]); return n++ ? say1("send_reply", { kind: "outside", text: "", figures: [] }) : say1("prices", { region: "nowhere" }); } };
  const r = await b.serveBotTry(req({ question: "price in Perth?", model }), { SITE_ENV: "dev", AI, LOG }, null, now);
  out.whole[model] = { status: r.status, body: await r.json(), inputs };
}
out.spent = [...spent];
// What a number check alone lets through: whose figure it is, which year's month, and a day that isn't over.
const wide = [{ answer: { whole_period: [{ region: "Queensland", period: "2026-06", average: 87.4 }], today_so_far: [{ region: "Queensland", average_price: 20.5 }], units: [{ region: "NSW", station: "Eraring", mw: 1044 }] } }], at26 = b.nemNow(Date.parse("2026-12-25T14:00:00Z"));
const gap = (text, value, field, q = "price?") => b.checkReply({ text, figures: [{ shown: String(value), value, field }] }, wide, q, at26);
out.gap = { nem: gap("The NEM averaged $87.40/MWh in June 2026.", 87.4, "average"), month: gap("Queensland averaged $87.40/MWh in August.", 87.4, "average"), so: gap("Queensland averaged $20.50/MWh.", 20.5, "average_price"),
  fine: [gap("Queensland averaged $87.40/MWh in June.", 87.4, "average"), gap("Queensland has averaged $20.50/MWh so far today.", 20.5, "average_price"), gap("Eraring made 1,044 MW, the most in the NEM.", 1044, "mw"), gap("Of the NEM's states, Queensland averaged $87.40/MWh in June 2026.", 87.4, "average")] };
// Sums with the post's own numbers, and a flow's direction in words.
out.moreSums = [b.calculate({ what: "a", sum: "average", numbers: [10, 20] }, [{ answer: { rows: [{ price: 10 }, { price: 20 }] } }]), b.calculate({ what: "a", sum: "product", numbers: [20, 13.5] }, [{ answer: { price: 20 } }], "a 13.5kWh battery"), b.calculate({ what: "a", sum: "total", numbers: [20, 13.5] }, [{ answer: { price: 20 } }], "a 13.5kWh battery")];
out.flow = b.flowInWords("power_flows", { answer: { from: "Tasmania", to: "Victoria", hourly_averages: [{ hour_ending: "01:00", flow: -435.3 }, { hour_ending: "02:00", flow: null }] } }).answer;
// An objection from the second reading counts only if it quotes the reply and would change it.
const rep = "Basslink is flowing from Victoria to Tasmania right now, at 443 MW as of 02:45.";
out.objections = [{ wrong_words: "at 443 MW", should_be: "at 343 MW" }, { wrong_words: "from Tasmania to Victoria", should_be: "from Victoria to Tasmania" }, { wrong_words: "from Victoria to Tasmania", should_be: "from Victoria to Tasmania" }, { wrong_words: "", should_be: "something" }, { problem: "older kind" }].map((v) => b.objection(v, rep));
const lots = "No forecast reaches that far. The 6pm price averaged $128/MWh, and rose from $90 in October.";
out.stands = [{ wrong_words: "rose from $90", should_be: "2026-10: 140", about: "direction or order" }, { wrong_words: "rose from $90", should_be: "2026-10: 140", about: "something left out" }, { wrong_words: "No forecast reaches that far", should_be: "not in the data", about: "other fact" },
  { wrong_words: "averaged $128/MWh", should_be: "not in the data", about: "figure" }, { wrong_words: "The 6pm price ... in October", should_be: "September", about: "date or time" }, { wrong_words: "averaged $130/MWh", should_be: "128", about: "figure" }, { wrong_words: "$128/MWh", should_be: "", about: "figure" }].map((v) => b.objection(v, lots));
const asksFor = [{ reply: "Batteries sold 1,300 MW from 9 to 10 pm. Gas made 117 MW.", words: "1,300 MW", right: "hour_ending 22:00: 1200.4" }];
out.goesBack = [{ wrong_words: "1,200 MW", should_be: "1300.7" }, { wrong_words: "Batteries", should_be: "it was 1,300 MW" }, { wrong_words: "Gas made 117 MW", should_be: "not in the data" }, { wrong_words: "Gas made 117 MW", should_be: "171" }, { wrong_words: "1,300 MW", should_be: "1200.4" }].map((v) => b.goesBack(v, asksFor));
{ // An objection has to come up twice, and one that turns round doesn't count.
  const v = (args) => say("verdict", { checks: [], answers: "yes", wrong_words: "", should_be: "", about: "nothing", correct: true, problem: "", ...args }), fine = v({}), low = v({ correct: false, wrong_words: "on 24 December", should_be: "23 December", about: "date or time", problem: "It's 23 December's." }), figure = v({ correct: false, wrong_words: "$108/MWh", should_be: "average_price: 97.4", about: "figure", problem: "It's $97.40." });
  const go = async (steps, verdicts) => { const r = await run(steps, verdicts); return [r.ok, r.read.length, r.text]; };
  out.twice = [await go([open, get, right], [low, fine]), (await go([open, get, right], [low]))[0], await go([open, get, right, right], [low, low, fine]), await go([open, get, right, right], [figure, fine])];
}
out.unrounded = b.checkReply({ text: "The share was 42.763112% in 2025.", figures: [{ shown: "42.763112%", value: 42.763112, field: "result" }] }, [{ calculated: { what: "share, 2025", result: 42.763112 } }], "share?", at26);
out.anyName = b.checkReply({ text: "The share was 42.8% in 2025.", figures: [{ shown: "42.8%", value: 42.76, field: "share_percent" }] }, [{ calculated: { what: "share, 2025", result: 42.763112 } }], "share?", at26);
// What a figure covers has to be said with it.
const partly = [{ answer: { rows: [{ station: "Hornsdale", part_of_period: "2026-12-19 to 2026-12-24 only", energy_mwh: 975.2 }] } }], mean = [{ answer: { rows: [{ region: "the NEM", period: "2026-11", average_price: 72.47, this_is: "the plain average of the five states' prices, not a price anyone paid" }] } }], lone = [{ answer: { rows: [{ region: "Queensland", period: "2026-11", average_price: 61.5 }] } }];
const cov = (text, value, field, data, q = "how much?") => b.checkReply({ text, figures: [{ shown: String(value), value, field }] }, data, q, at26);
out.covers = [cov("Hornsdale charged 975.2 MWh from 19 to 25 December.".replace("19 to ", ""), 975.2, "energy_mwh", partly), cov("Hornsdale charged 975.2 MWh to 24 December.", 975.2, "energy_mwh", partly), cov("Hornsdale has charged 975.2 MWh so far.", 975.2, "energy_mwh", partly),
  cov("The NEM's price was $72.47/MWh in November 2026.", 72.47, "average_price", mean), cov("The NEM's average price was $72.47/MWh in November 2026.", 72.47, "average_price", mean),
  cov("The average price was $61.50/MWh in November 2026.", 61.5, "average_price", lone), cov("The average price was $61.50/MWh in November 2026.", 61.5, "average_price", lone, "price in qld?")];
const lim = (f, e, m) => b.flowInWords("power_flows", { answer: { from: "Victoria", to: "South Australia", intervals: [{ interval_ending: "06:00", flow: f, export_limit: e, import_limit: m }] } }).answer.newest_limit_in_words;
out.limits = [lim(0, 0, 0), lim(599.5, 600, -500), lim(-500, 600, -500), lim(100, 600, -500)];
// Every sign a limit can have: one on the far side of nought is the least the line had to carry the other way.
out.far = [lim(-406.4, -200, -416.8), lim(-416.5, -200, -416.8), lim(-200, -200, -416.8), lim(300, 350, 120), lim(350, 350, 120), lim(120.5, 350, 120), lim(314.2, 314.2, 314.2), lim(0, 0, -200), lim(0, 97, 0), lim(-50, 0, -200)];
{ // Today by the hour: the hour under way is left out, and the newest 5 minutes given instead.
  const five = [["11:00", -420, -210, -420], ["11:05", -406.4, -200, -416.8], ["11:10", null, null, null]].map(([interval_ending, flow, export_limit, import_limit]) => ({ interval_ending, flow, export_limit, import_limit })), about = { interconnector: "t-v-mnsp1", from: "Tasmania", to: "Victoria", date: "2026-12-26", live_so_far: "to 11:05, as AEMO first publishes it" };
  const link = async (n, a) => ({ structuredContent: { answer: a.detail ? { ...about, hourly_averages: [{ hour_ending: "11:00", flow: -417.5 }, { hour_ending: "12:00", flow: -406.4 }] } : { ...about, intervals: five } } });
  out.partHour = (await b.serverTool("power_flows", { link: "Basslink", detail: "hourly" }, link)).answer;
  out.wholeDay = (await b.serverTool("power_flows", { link: "Basslink", detail: "hourly" }, async () => ({ structuredContent: { answer: { ...about, live_so_far: false, hourly_averages: [{ hour_ending: "24:00", flow: -10 }] } } }))).answer;
  // Batteries charging apart from pumps, where the units' readings are on hand; without them, the name says both are in it.
  const pumped = (parts) => async (n) => ({ structuredContent: n === "day_on_the_grid" ? { answer: { intervals: [{ interval_ending: "11:05", price: 1, demand: 1000, coal: 1, charging: -2443.5 }] } } : n === "fuel_parts" && parts ? { answer: { rows: [{ region: "New South Wales", pumping: Array.from({ length: 288 }, (_, i) => (i === 132 ? 703.4 : 1)) }] } } : { error: "none" } });
  out.used = await Promise.all([["nsw", true], ["nsw", false], ["vic", true]].map(async ([region, parts]) => Object.entries((await b.rightNow({ region }, pumped(parts), Date.parse("2026-12-26T01:08:00Z"))).answer.regions[0]).filter(([k]) => /charging|pumping/.test(k))));
  // A state's batteries over some days: measured, in place of what AEMO's targets give.
  const fleetAsked = [], fleet = async (n, a) => { fleetAsked.push(a); const row = (measure, more) => ({ region: "South Australia", measure, ...more }); return { structuredContent: { answer: { rows: a.weighted_by ? [row("price", a.weighted_by === "battery" ? { weighted_average: 243.8, value_dollars: 2817971 } : { weighted_average: 49.01, value_dollars: 748108 })] : [row("battery", { energy_mwh: 11558.3 }), row("battery_charging", { energy_mwh: 15265.5 })] } } }; };
  const targets = { answer: { regions: ["South Australia"], from: "2026-12-14", to: "2026-12-20", whole_period: [{ region: "South Australia", batteries: 18, sold_mwh: 10497.8, average_price_received: 279.09, registered_mw: 1958, frequency_income: 17529 }], rows: [1, 2] } };
  out.fleetMeasured = [(await b.measuredBattery("batteries", targets, fleet)).answer, fleetAsked, (await b.measuredBattery("batteries", targets, async () => ({ structuredContent: { error: "none" } }))) === targets];
  // All seven lines now, and what two between the same states carry together.
  const at = { QNI: 0, "t-v-mnsp1": [-406.4, -200, -416.8, "Tasmania", "Victoria"], "v-sa": [-530, 600, -600, "Victoria", "South Australia"], "nsw1-qld1": [-532, 400, -600, "New South Wales", "Queensland"], "n-q-mnsp1": [97, 97, -100, "New South Wales", "Queensland"], "v-s-mnsp1": [0, 0, 0, "Victoria", "South Australia"], "vic1-nsw1": [158.6, 700, -200, "Victoria", "New South Wales"], "nsw1-sa1": [350, 350, -350, "New South Wales", "South Australia"] };
  const all = async (n, a) => { const x = at[a.link]; return { structuredContent: n === "day_on_the_grid" ? { answer: { intervals: [{ interval_ending: "11:05", price: 1, demand: 1000, coal: 1 }] } } : x ? { answer: { from: x[3], to: x[4], intervals: [{ interval_ending: a.link === "v-s-mnsp1" ? "11:00" : "11:05", flow: x[0], export_limit: x[1], import_limit: x[2] }] } } : { error: "none" } }; };
  out.linksNow = (await b.rightNow({ region: "vic" }, all, Date.parse("2026-12-26T01:08:00Z"))).answer;
}
{ // The trading day isn't today; figures and dates the tools have in another form; and what still doesn't pass.
  const n26 = b.nemNow(Date.parse("2026-12-26T01:03:00Z")), tell = (text, figures, data, q = "how is it going?") => b.checkReply({ text, figures: figures.map(([shown, value, field]) => ({ shown, value, field })) }, data, q, n26);
  const day = [{ answer: { trading_day: "2026-12-26", from: "2026-12-26T04:00", to: "2026-12-26T11:00", regions: [{ region: "Victoria", average_price: -10.64, highest_price: 88.55, highest_at: "2026-12-26T06:00" }, { region: "Queensland", average_price: 12.5, highest_price: 95.02, highest_at: "2026-12-27T02:25" }] } }], avg = [["-$10.64", -10.64, "average_price"]], top = [["$88.55", 88.55, "highest_price"]], late = [["$95.02", 95.02, "highest_price"]];
  out.from4 = [tell("Victoria's average so far today is -$10.64/MWh, and may reach $0 by 4 am.", avg, day), tell("Victoria's highest price today was $88.55/MWh at 6 am.", top, day), tell("The gap so far is $23.14/MWh.", [["$23.14", 23.14, "result"]], [...day, { calculated: { what: "gap", numbers: [12.5, -10.64], result: 23.14 } }]),
    tell("Victoria's average since 4 am is -$10.64/MWh.", avg, day), tell("Victoria averaged -$10.64/MWh in the trading day so far.", avg, day), tell("Victoria's price was $88.55/MWh at 6 am.", top, day), tell("Queensland's highest was $95.02/MWh at 2:25 am.", late, day), tell("Victoria averages -$10.64/MWh so far today.", avg, [...day, { answer: { region: "Victoria", average_price: -10.64 } }])];
  const link = [{ answer: { intervals: [{ interval_ending: "11:05", flow: -406.4, export_limit: -200, import_limit: -416.8 }] } }];
  out.farLimit = [tell("Basslink's limit towards Victoria is 200 MW.", [["200 MW", 200, "export_limit"]], link), tell("Basslink had to carry at least 200 MW into Tasmania.", [["200 MW", 200, "export_limit"]], link), tell("Basslink's limit into Tasmania is 416.8 MW.", [["416.8 MW", 416.8, "import_limit"]], link)];
  const shut = [{ answer: { columns: ["station", "mw", "closure_year"], rows: [["Bayswater", 2715, 2033], ["Mt Piper 2", 1400, 2040]] } }];
  out.years = [tell("Bayswater is due to close in 2033 and Mt Piper in 2040.", [], shut), tell("Bayswater is due to close in 2034.", [], shut), tell("Bayswater is due to close in 2715.", [], shut)];
  const cond = [{ answer: { counted_only_days_when: ["the day's total output of ER04 below 1"], rows: [{ station: "Eraring", days: 52 }] } }], days = [["52", 52, "days"]];
  out.levels = [tell("Eraring's unit 4 made under 1 MW on 52 days.".replace("unit 4", "last unit"), days, cond), tell("Eraring's last unit made over 1 MW on 52 days.", days, cond), tell("Eraring's last unit made under 10 MW on 52 days.", days, cond)];
  const codes = [{ answer: { units: ["TARONG#1"], average_mw: 140.2 } }], mw = [["140 MW", 140.2, "average_mw"]];
  out.codes = [tell("Tarong #1 is at 140 MW.", mw, codes), tell("TARONG#1 is at 140 MW.", mw, codes), tell("Tarong #2 is at 140 MW.", mw, codes), tell("Tarong is at 140 MW #auspol.", mw, codes)];
  const list = [{ answer: { first_interval_ending: "19:05", days: [{ date: "2026-12-25", region: "Victoria", prices: [-0.56, 0, -9.5, 0.01] }] } }], cheap = [["$0", 0, "prices"]], low = [["-$9.50", -9.5, "prices"]];
  const winter = [{ answer: { first_interval_ending: "19:05", days: [{ date: "2026-07-25", region: "Victoria", prices: [-0.56, 0, -9.5, 0.01] }] } }];
  out.times = [tell("Victoria's price was $0/MWh at 7:10 pm.", cheap, list), tell("Victoria's price was $0/MWh at 8:10 pm Melbourne time (7:10 pm NEM time).", cheap, list), tell("Victoria's low was -$9.50/MWh at 19:15.", low, list),
    tell("Victoria's low was -$9.50/MWh at 19:10.", low, list), tell("Victoria's price was $0/MWh at 8:10 pm.", cheap, list), tell("Victoria's price was $0/MWh at 9:10 pm Melbourne time.", cheap, list), tell("Victoria's price was $0/MWh at 8:10 pm Melbourne time.", cheap, winter)];
  const priced = b.timedPrices("prices", { answer: JSON.parse(JSON.stringify(list[0].answer)), definitions: { prices: "a list" } });
  out.timed = [priced.answer.days[0], priced.definitions.prices, b.timedPrices("prices", { answer: { first_interval_ending: "00:05", days: [{ date: "2026-12-26", region: "Victoria", prices: Array.from({ length: 400 }, (_, i) => i % 288) }] } }).answer.days[0].prices.length];
  // A share the data gives as a number of times; cents a kWh from dollars a MWh; a notice's own figure; and the hour the clocks change.
  const calm = [{ answer: { counted_only_when: ["wind below 0.15 times wind capacity"], rows: [{ region: "the NEM", separate_runs: 127 }] } }], runs = [["127", 127, "separate_runs"]], dear = [{ answer: { rows: [{ region: "Queensland", average_price: 104.72, energy_mwh: 104.72 }] } }], paid = [["$104.72", 104.72, "average_price"]];
  const note = [{ answer: { notices: [{ id: 1, text: "Unit: YARANSF1 Duration: 0750 to 0905 hrs Amount: 81 MW" }], stops: 3 } }], jump = [{ answer: { from: "2026-10-04", rows: [{ region: "New South Wales", at: "2026-10-04 02:30", price: 96.99 }] } }], cold = [["$96.99", 96.99, "price"]];
  out.forms2 = { share: [tell("The NEM's wind fell below 15% of capacity in 127 spells.", runs, calm), tell("The NEM's wind fell below 20% of capacity in 127 spells.", runs, calm), tell("The NEM's wind was above 15% of capacity in 127 spells.", runs, calm)],
    cents: [tell("Queensland averaged $104.72/MWh, about 10.5c/kWh.", paid, [{ answer: { rows: [{ region: "Queensland", average_price: 104.72 }] } }]), tell("Queensland averaged $104.72/MWh, about 10.5 cents a kWh.", paid, dear.map(() => ({ answer: { rows: [{ region: "Queensland", average_price: 104.72 }] } }))), tell("Queensland averaged $104.72/MWh, about 105c/kWh.", paid, dear), tell("Queensland averaged $104.72/kWh.", paid, dear)],
    notice: [tell("A solar farm was off its targets (81 MW).", [["81 MW", 81, "text"]], note), tell("A solar farm was off its targets (81 MW).", [], note), tell("A solar farm was off its targets (82 MW).", [["82 MW", 82, "text"]], note), tell("A solar farm was off its targets (905 MW).", [["905 MW", 905, "text"]], note)],
    clocks: [tell("New South Wales was $96.99/MWh at 2:30 am NEM time: Sydney's clocks went from 2 am to 3 am.", cold, jump), tell("New South Wales was $96.99/MWh at 3 am.", cold, jump)] };
  out.placed = ["The table is drawn above.", "The chart above shows it.", "It went above $300, as the table below shows.", "Prices were above and demand below average.", "The table is attached.", "Coal 53.7%. Pie chart attached."].map(b.placed);
  { // A picture asked for and not drawn: told once, and only once.
    const go = async (post, steps) => { let n = 0; const told = []; const r = await b.answerQuestion(post, { now, tools, model: "anthropic/claude-haiku-5.5", ai: async (m, offered) => { if (offered[0].function.name === "verdict") return yes; told.push(m.at(-1).content); return steps[Math.min(n++, steps.length - 1)]; }, call: async () => ({ structuredContent: { answer: DATA[0].answer } }) }); return [r.ok, told.filter((x) => /none was drawn/.test(x)).length]; };
    out.undrawn = [await go("table of qld prices yesterday?", [get, right]), await go("qld price yesterday?", [get, right]), await go("chart of qld prices?", [say("draw_chart", { what: "price", regions: ["nem"] }), get, right]), await go("any new coal on the table in qld yesterday?", [get, right])]; }
  // Local time: the same clock times put to a tool that takes NEM time.
  const ask = "How much of tonight's NSW evening peak, 6 to 8 pm local, was met by batteries?", args = { measure: "battery", region: "nsw", from: "2026-12-25", hours: "18:00-20:00" };
  out.local = [b.localNote(ask, args, n26), b.localNote(ask, { ...args, hours: "17:00-19:00" }, n26), b.localNote(ask, { ...args, from: "2026-07-25" }, n26), b.localNote(ask, { ...args, region: "qld" }, n26), b.localNote(ask.replace(" local", ""), args, n26), b.localNote("SA price on 25 July at 5pm Adelaide time?", { region: "sa", from: "2026-07-25", start: "17:00", end: "17:05" }, n26), b.localNote("Did the local council outage at 6 pm move prices?", { region: "nsw", start: "18:00" }, n26)];
  out.clocks = [b.clocksIn("6 to 8 pm local"), b.clocksIn("8:10 last night"), b.clocksIn("11am-2pm")];
  out.summer = ["2026-10-03", "2026-10-04", "2026-04-04", "2026-04-05", "2026-01-01", "2026-07-01"].map(b.summerTime);
  const told = []; await b.answerQuestion(ask, { now: Date.parse("2026-12-26T01:03:00Z"), tools, model: "anthropic/claude-haiku-5.5", ai: async (m) => { told.push(m.at(-1).content); return told.length > 1 ? reply("", [], "stop") : say("interval_stats", args); }, call: async () => ({ structuredContent: { answer: { rows: [] } } }) });
  out.localTold = told;
}
const nowRows = { "05:55": 21, "06:00": 12 }, nowCall = async (n, a) => ({ structuredContent: a.date === "2026-12-26" ? { answer: { intervals: Object.entries(nowRows).map(([k, v]) => ({ interval_ending: k, price: v, demand: 1000, net_imports: -5, coal: 1, charging: -3, rooftop: k === "05:55" ? 90 : null })) } } : { error: "none" } });
out.rightNow = (await b.rightNow({ region: "sa" }, nowCall, Date.parse("2026-12-25T20:02:00Z"))).answer.regions;
// Who set the price over a month: the ten that did most often, named, in place of a count for hundreds.
const many = Object.fromEntries(Array.from({ length: 300 }, (_, i) => [`UNIT${i}`, 300 - i])), setters = async () => ({ structuredContent: { answer: { region: "Queensland", rows: [{ month: "2026-11", region: "Queensland", intervals: 1000, share_pct: { coal: 60 }, units: many, companies: { Alpha: 20, Bravo: 640 } }], unit_info: Object.fromEntries(Object.keys(many).map((k) => [k, { station: `Station of ${k} with a long name`, company: "Bravo", fuel: "coal" }])) } } });
out.setters = await b.serverTool("who_set_the_price", {}, setters);
// What's been built, by state and by year.
out.built = (await b.serverTool("whats_been_built", { kind: "battery" }, async () => ({ structuredContent: { answer: { region: "the NEM", kind: "battery", mw_added_by_year: { 2025: { battery: 100 }, 2026: { battery: 60.5 } }, pages: 1, units: [{ unit: "A", region: "Victoria", added_mw: 100 }, { unit: "B", region: "Queensland", added_mw: 40.5 }, { unit: "C", region: "Queensland", added_mw: 20 }] } } }))).answer;
out.oneOfTwo = (await b.serverTool("interconnector_flows", { link: "QNI" }, async () => ({ structuredContent: { answer: { rows: [] } } }))).one_of_two;
// Numbers that aren't figures, and a highest price that came twice.
const twice = [{ answer: { rows: [{ region: "South Australia", highest_price: 23200, highest_at: "2026-12-15 06:35", intervals_at_highest: 2, unit: "GSTONE2" }] } }], says = (text) => b.checkReply({ kind: "answer", text, figures: [{ shown: "$23,200/MWh", value: 23200, from: "highest_price" }] }, twice, "SA's highest price?", at26);
out.plainNumbers = [says("South Australia's highest was $23,200/MWh at 6:35 am on 15 December, in a single interval."), says("South Australia's highest was $23,200/MWh at 6:35 am on 15 December."), says("1) South Australia, $23,200/MWh, at 6:35 am on 15 December."), says("South Australia's highest was $23,200/MWh, set by Gladstone unit 2.")];
// Fuels in order of size with a bigger one left out, and "used no coal" said of a state that imported.
const day25 = { coal: 69204, gas: 1027, hydro: 1636, wind: 38903, solar: 27415, battery: 7994, other: 0, rooftop: 20482 }, about = (text, answer) => b.checkReply({ kind: "answer", text, figures: [] }, [{ answer }], "NSW generation by fuel?", at26).filter((x) => /leaves out|isn't known/.test(x));
out.skipped = ["Coal was the largest source, then wind and rooftop solar.", "Coal was the largest source, then wind, solar farms and rooftop solar.", "Coal was the largest source, then wind.", "Coal, wind and rooftop solar are in the chart."].map((t) => about(t, { energy_mwh: day25 }));
out.skipped.push(about("Coal was the largest source, then wind and rooftop solar.", { rows: [{ energy_mwh: day25 }, { energy_mwh: day25 }], more: { energy_mwh: day25 } }));
{ // Demand with rooftop solar in it, called an error against demand without.
  const post = "check for errors: renewables reached 158.75% of state demand at 7:10am, with wind at 1,930 MW against demand of 1,503 MW", at710 = [{ answer: { region: "South Australia", intervals: [{ interval_ending: "07:10", demand: 1185.7, rooftop: 333.3, wind: 1930 }] } }], columns = [{ answer: { interval_columns: ["interval_ending", "demand", "rooftop"], intervals: [["07:10", 1185.7, 333.3]] } }];
  const judged = (text, data = at710, q = post) => b.checkReply({ kind: "answer", text, figures: [] }, data, q, at26).filter((x) => /once rooftop solar is added/.test(x)).length;
  out.otherWay = [judged("Several errors. Demand was 1,186 MW, not the post's figure."), judged("Several errors. Demand was 1,186 MW, not the post's figure.", columns), judged("The figures hold up: demand was about 1,519 MW with rooftop solar."), judged("That's wrong: demand was 1,186 MW.", at710, "was SA demand 2,400 MW at 7:10am?"), judged("Not right: wind was lower.", at710, "was wind 1,503 MW at 7:10?"), judged("Demand holds up at about 1,519 MW with rooftop solar, but wind was 1,930 MW, not 2,500 MW.")];
  const record = (text, q) => b.checkReply({ kind: "answer", text, figures: [] }, at710, q, at26).filter((x) => /record is for a share/.test(x)).length;
  out.record = [record("Mostly right, but it wasn't a record: wind peaked at 2,288 MW in August.", post.replace("renewables reached", "a new record: renewables reached")), record("The figures hold up. I can't confirm the record.", post.replace("renewables reached", "a new record: renewables reached")), record("It wasn't a record: wind peaked at 2,288 MW.", "was SA wind of 1,930 MW a record?"), record("AEMO's data shows no 158.75% share or SA record that morning.", post.replace("renewables reached", "a new record: renewables reached"))];
  out.aloud = ["Mostly right. Date is Tuesday's not Wednesday's? No: it is the Wednesday.", "Was it the dearest? The dearest was $85.21/MWh.", "Wait, that was Tuesday."].map((text) => b.checkReply({ kind: "answer", text, figures: [] }, at710, post, at26).filter((x) => /own working/.test(x)).length);
  out.windNotDemand = judged("Wrong: demand was 1,021 MW.", [{ answer: { intervals: [{ demand: 1021, rooftop: 880 }] } }]);   // 1,901 MW is near the post's wind, not its demand
  out.quoted = b.checkReply({ kind: "answer", text: "Demand of 1,503 MW holds up: 1,519 MW with rooftop solar counted.", figures: [{ shown: "1,503 MW", value: 1503, field: "claimed" }, { shown: "1,519 MW", value: 1519, field: "demand_and_rooftop" }] }, [{ answer: { intervals: [{ interval_ending: "07:10", demand_and_rooftop: 1519 }] } }], post, at26);
  out.withRoof = (await b.serverTool("day_on_the_grid", { region: "sa", date: "2026-12-23" }, async () => ({ structuredContent: { answer: { region: "South Australia", intervals: [{ interval_ending: "07:10", demand: 1185.7, rooftop: 333.3, wind: 1930, solar: 191, hydro: 0 }, { interval_ending: "07:15", demand: 1184, rooftop: null, wind: 1, solar: 1, hydro: 0 }] } } }))).answer;
  const close = (text) => b.checkReply({ kind: "answer", text, figures: [] }, at710, `${post}. Exports 925 MW`, at26).filter((x) => /within 3%/.test(x)).length;
  out.close = [close("Net exports were 904 MW, not 925 MW, with demand of 1,519 MW counting rooftop solar."), close("Renewables were 162% of demand, not 158.75%, counting rooftop solar."), close("Net exports were 700 MW, not 925 MW, with demand of 1,519 MW counting rooftop solar."), close("Exports fit. Demand of 1,503 MW doesn't: it was 1,186 MW, or about 1,536 MW with rooftop solar added."), close("Demand is 1,519 MW with rooftop solar, or 1,186 MW scheduled, not 1,503 MW.")];
}
out.stops = ["33 coal units stopped suddenly in the NEM in 2026.", "There were 33 sudden stops by coal units in 2026.", "19 coal units stopped suddenly in 2026."].map((text) => b.checkReply({ kind: "answer", text, figures: [] }, [{ answer: { stops: 33, units: 19 } }], "coal trips in 2026?", at26).filter((x) => /how many times/.test(x)));
out.noneUsed = [["Hydro led, then wind. Tasmania used no coal.", 359565], ["Hydro led, then wind. Tasmania used no coal.", -5], ["Tasmania's own stations made no coal power.", 359565]].map(([t, net_imports_mwh]) => about(t, { energy_mwh_in_all: { hydro: 7199270, wind: 1754720, rooftop: 484991, gas: 250328 }, net_imports_mwh }));
// A post answered long after it was written: "current" is from then. One answered within minutes isn't told.
out.late = []; for (const ago of [14 * 3600e3, 5 * 60e3]) { const now = Date.parse("2026-12-26T03:00:00Z"); await b.answerQuestion("price for the current market day?", { now, tools, model: "anthropic/claude-haiku-5.5", before: { asked: now - ago }, ai: async (m) => { out.late.push(JSON.stringify(m)); return reply("", [], "stop"); }, call: async () => ({ structuredContent: {} }) }); }
// Rooftop solar up to now: AEMO's estimate runs to 00:30, its forecast stands in for the last 5 minutes. All five states alike.
{ const day = Array.from({ length: 7 }, (_, i) => ({ interval_ending: `00:${String(5 * (i + 1)).padStart(2, "0")}`, price: 1, demand: 100, coal: 60, gas: 0, hydro: 0, wind: 0, solar: 20, battery: 0, other: 0, charging: 0, rooftop: i < 6 ? 120 : null }));
  const c = (forecast) => async (n, a) => ({ structuredContent: n === "day_on_the_grid" ? (a.date === "2026-12-26" ? { answer: { intervals: day } } : { error: "none" }) : n === "fuel_parts" ? { answer: { rows: [{ pumping: [], ...(forecast ? { rooftop_forecast: Array(288).fill(80) } : {}) }] } } : { error: "none" } });
  const at = Date.parse("2026-12-25T14:37:00Z"); out.upToNow = [(await b.rightNow({ region: "vic" }, c(true), at)).answer.regions[0], (await b.rightNow({ region: "vic" }, c(false), at)).answer.regions[0]]; }
// What a tool said it doesn't have: its dates may be given, and the second reading is told.
const saidNo = [{ tool: "who_set_the_price", said: "No price-setter figures for 2026-12: not published yet; AEMO publishes each month's price setters 2 to 6 weeks after it ends, and the newest month held is 2026-11." }];
const lack = { kind: "not_in_data", text: "AEMO publishes who set the price 2 to 6 weeks after a month ends; the newest is November 2026.", figures: [] };
out.refused = [b.checkReply(lack, [], "who set qld's price in the last hour?", at26, 280, [], saidNo), b.checkReply(lack, [], "who set qld's price in the last hour?", at26).length > 0,
  b.readerMessages("q", lack.text, [], at26, false, "- who_set_the_price: x", saidNo)[1].content.includes("Asked, and not on hand (this counts as data):\n- who_set_the_price: No price-setter"), b.readerMessages("q", "x", [], at26)[1].content.includes("not on hand")];
// The emissions intensity now, from yesterday's tonnes and MWh sent out for each MWh of coal and gas.
const five = ["New South Wales", "Queensland", "South Australia", "Tasmania", "Victoria"], ei = async (n, a) => ({ structuredContent: { answer: n === "emissions" ? { rows: five.map((region) => ({ region, tonnes: { coal: 900, gas: 50, other: 0 }, sent_out_mwh: 1450 })) }
  : n === "fuel_mix" ? { rows: five.map((region) => ({ region, energy_mwh: { coal: 1000, gas: 100, hydro: 100, wind: 200, solar: 160, battery: 50, other: 0 } })) }
  : { intervals: [{ interval_ending: "06:00", price: 5, demand: 1000, coal: 500, gas: 0, hydro: 0, wind: 550, solar: 0, battery: 70, other: 0 }] } } });
out.intensity = [(await b.rightNow({}, ei, Date.parse("2026-12-25T20:02:00Z"))).answer, (await b.rightNow({ region: "nsw" }, async (n, a) => (n === "day_on_the_grid" ? ei(n, a) : { structuredContent: { error: "none" } }), Date.parse("2026-12-25T20:02:00Z"))).answer];
// Not a reply at all; one about something else; a financial year; and the newest interval with no fuels yet.
const off = say("verdict", { correct: false, answers: "no", wrong_words: "", should_be: "", problem: "It gives South Australia's demand, not Queensland's price." });
out.offTopic = await run([reply("South Australia's demand was 1,234 MW.", [], "answer")], [off]);
const form = (text) => b.checkReply({ kind: "answer", text, figures: [] }, [{ answer: { from: "2025-07-01", to: "2026-06-30" } }], "how much last FY?", at26);
out.forms = [form("placeholder"), form("See above."), form("Over FY2025-26 it made less than the year before."), form("In 2025-26 it made less than the year before."), form("In 2023-24 it made less than the year before.")].map((x) => x.length);
out.lateFuels = (await b.rightNow({ region: "nsw" }, async () => ({ structuredContent: { answer: { intervals: [{ interval_ending: "08:50", price: 9, demand: 4500, coal: 3000, wind: 200 }, { interval_ending: "08:55", price: 8, demand: 4576, coal: null, wind: null }] } } }), Date.parse("2026-12-25T22:57:00Z"))).answer.regions[0];
// Marking a reply: only by the models on its own list, and only in its own words.
const mk = await import(process.argv[1].replace("bot.js", "botmark.js"));
const deep = "@cf/deepseek-ai/deepseek-v4.1-flash-1214", put = { question: "Qld price?", reply: "$75/MWh", good: "the price", used: "prices", data: "[]", when: "10:00 on Friday 2026-12-25" };
let asks = 0; const said = [];
const marker = { async run(m, input) { said.push(input.messages[0].content.slice(0, 40)); return asks++ ? { tool_calls: [{ name: "mark", arguments: { mark: "right", reason: "it is", gap: "none", missing: "" } }], usage: { prompt_tokens: 1000, completion_tokens: 20 } } : { response: "hm", usage: { prompt_tokens: 1000, completion_tokens: 20 } }; } };
const m1 = await b.serveBotTry(req({ mark: put, model: deep }), { SITE_ENV: "dev", AI: marker, LOG }, null, now);
out.mark = { status: m1.status, body: await m1.json(), said, writer: (await b.serveBotTry(req({ mark: put }), { SITE_ENV: "dev", AI: marker, LOG }, null, now)).status, live: (await b.serveBotTry(req({ mark: put, model: deep }), { AI: marker, LOG }, null, now)).status,
  read: await (async () => { const seen = [], AI = { async run(m, input) { seen.push(m, input.messages.length, input.messages[1].content.slice(0, 22)); return say("verdict", { correct: true }); } }, put = { question: "Qld price?", reply: "$75/MWh", results: [] };
    const r = await b.serveBotTry(req({ read: put }), { SITE_ENV: "dev", AI, LOG }, null, now); return [r.status, (await r.json()).verdict, seen, (await b.serveBotTry(req({ read: put }), { AI, LOG }, null, now)).status, (await b.serveBotTry(req({ read: { question: "q" } }), { SITE_ENV: "dev", AI, LOG }, null, now)).status]; })(),
  longQuestion: (await b.serveBotTry(req({ question: "a".repeat(5000) }), { SITE_ENV: "dev", AI: marker, LOG }, null, now)).status, listed: mk.MARKERS.every((x) => b.BOT_MODELS[x]) };
// A question that follows on from others.
{ const talk = async (steps, before, post) => { let n = 0; const user = [], read = []; const r = await b.answerQuestion(post, { now, tools, model: "@cf/zai-org/glm-4.7-flash", before,
    ai: async (m, offered) => { if (offered[0].function.name === "verdict") { read.push(m[1].content); return yes; } if (m.length === 2) user.push(m[1].content); return steps[Math.min(n++, steps.length - 1)]; }, call: async () => ({ structuredContent: { answer: DATA[0].answer } }) }); return { ...r, user: user[0], read: read[0] || null }; };
  const said = ['They asked: "Victoria yesterday, for my 13.5 kWh battery?"', 'You answered: "Victoria averaged $95/MWh on 24 December."'];
  out.talk = {
    follow: await talk([open, get, right], { said, theirs: "13.5" }, "@NEMdata and Queensland?"),
    oldFigure: await talk([open, get, reply("Queensland averaged $108/MWh, up from $95/MWh.", [f("$108", 107.97, "average_price")])], { said, theirs: "13.5" }, "and Queensland?"),
    theirFigure: await talk([open, get, reply("No: Queensland averaged $108/MWh, not $95/MWh.", [f("$108", 107.97, "average_price")])], { said: ['Someone else\'s post, which they\'re replying to: "Qld averaged $95"'], theirs: "Qld averaged $95" }, "is that right?"),
    theirBattery: await talk([open, get, say("calculate", { what: "x", sum: "product", numbers: [107.97, 13.5] }), right], { said, theirs: "13.5" }, "and Queensland?"),
    alone: await talk([open, get, right], undefined, "@NEMdata qld price yesterday?"),
    several: await talk([open, get, right], undefined, "qld price yesterday? And who set it??"),
    unclear: await talk([reply("", [], "unclear"), open, get, right], undefined, "qld yesterday"),
    unclearTwice: await talk([reply("", [], "unclear")], undefined, "that one"),
    unseen: await talk([reply("", [], "unclear")], { said: ["There's a picture"], unseen: true }, "that one"),
  };
  out.cleaned = ["I think @NEMdata should cover WA", "@a @NEMdata @b and SA?", "price in SA yesterday @NEMdata?", "@NEMdata's numbers are wrong", "@NEMdata"].map(b.cleanQuestion);
  const long = b.cleanQuestion(`@NEMdata First ${"x ".repeat(2000)} last?`); out.cleanedLong = [long.length <= b.LONGEST_QUESTION, long.startsWith("First x"), long.endsWith("x last?")];
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class Bot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src" / "bot.js").as_uri()],
                             capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def test_true_numbers_said_of_the_wrong_thing(self):
        g = self.out["gap"]
        self.assertIn("not the whole NEM's", g["nem"][0])
        self.assertIn('"August" isn\'t in the data', g["month"][0])
        self.assertIn("isn't over", g["so"][0])
        self.assertEqual(g["fine"], [[], [], [], []])

    def test_what_a_figure_covers_is_said_with_it(self):
        c = self.out["covers"]
        self.assertIn("covers only 2026-12-19 to 2026-12-24", c[0][0])
        self.assertIn("call it that", c[3][0])
        self.assertIn("name the state", c[5][0])
        self.assertEqual([c[1], c[2], c[4], c[6]], [[], [], [], []])
        self.assertEqual(self.out["forms"], [1, 1, 0, 0, 1])
        self.assertFalse(self.out["offTopic"]["ok"], "a reply to something else isn't sent, though it quotes nothing false")
        late = self.out["lateFuels"]
        self.assertEqual((late["interval_ending"], late["price"], late["output_as_of"], late["output_mw"]["coal"]), ("2026-12-26 08:55", 8, "2026-12-26 08:50", 3000))
        live, none = self.out["intensity"]
        self.assertEqual((live["regions"][0]["emissions_intensity"], live["the_nem"]["emissions_intensity"]), (0.45, 0.45), "450 tonnes over 450 MW of coal sent out and 550 of wind; a battery makes none")
        self.assertEqual((none["emissions_intensity_is"], "emissions_intensity" in none["regions"][0]), ("not on hand just now", False))
        self.assertEqual(self.out["refused"], [[], True, True, False])
        self.assertEqual([w[:32] for w in self.out["limits"]], ["AEMO's limits were zero both way", "at its limit towards South Austr", "at its limit towards Victoria, 5", "not at a limit: it could carry u"])

    def test_a_limit_on_the_far_side_of_nought(self):
        """from Victoria to South Australia is above zero; the first limit is the most that way, the second the most the other way."""
        need = "it had to carry at least 200 MW towards Victoria and could carry up to 416.8 MW that way, so it could send nothing towards South Australia"
        other = "it had to carry at least 120 MW towards South Australia and could carry up to 350 MW that way, so it could send nothing towards Victoria"
        self.assertEqual(self.out["far"], [f"not at a limit: {need}", f"at its limit towards Victoria, 416.8 MW ({need})", f"at the least it had to carry towards Victoria, 200 MW ({need})",
            f"not at a limit: {other}", f"at its limit towards South Australia, 350 MW ({other})", f"at the least it had to carry towards South Australia, 120 MW ({other})",
            "held at 314.2 MW towards South Australia: AEMO's limits left no room either way", "carrying nothing: it could carry nothing towards South Australia, or up to 200 MW towards Victoria",
            "carrying nothing: it could carry up to 97 MW towards South Australia, or nothing towards Victoria", "not at a limit: it could carry nothing towards South Australia, or up to 200 MW towards Victoria"])
        wrong, *right = self.out["farLimit"]
        self.assertIn("the least the line had to carry the other way", wrong[0])
        self.assertEqual(right, [[], []])

    def test_an_hour_that_isnt_over_is_left_out(self):
        a = self.out["partHour"]
        self.assertEqual(([x["hour_ending"] for x in a["hourly_averages"]], a["newest_in_words"], a["newest_5_minutes"]["interval_ending"]), (["11:00"], "406.4 MW from Victoria to Tasmania, at 11:05", "11:05"))
        self.assertTrue(a["newest_limit_in_words"].startswith("not at a limit: it had to carry at least 200 MW towards Tasmania"))
        self.assertEqual(self.out["wholeDay"]["newest_in_words"], "10 MW from Victoria to Tasmania, on average in the hour ending 24:00")

    def test_every_interconnector_now(self):
        a = self.out["linksNow"]
        by = {x["name"]: x for x in a["interconnectors"]}
        self.assertEqual((len(by), a["interconnectors_as_of"]), (7, "2026-12-26 11:05"))
        self.assertEqual(by["Basslink"], {"name": "Basslink", "from": "Victoria", "to": "Tasmania", "mw": 406.4, "limit_mw": 416.8, "at_its_limit": False, "had_to_carry_at_least_mw": 200})
        self.assertEqual(by["EnergyConnect"], {"name": "EnergyConnect", "from": "New South Wales", "to": "South Australia", "mw": 350, "limit_mw": 350, "at_its_limit": True})
        self.assertEqual((by["Murraylink"]["mw"], by["Murraylink"]["as_of"], "neither maxed out" in by["Murraylink"]["limits"]), (0, "2026-12-26 11:00", True))
        self.assertEqual(a["both_lines_between_the_same_two_states"], [{"lines": "QNI and Terranora (Directlink)", "from": "Queensland", "to": "New South Wales", "mw": 435}, {"lines": "Heywood and Murraylink", "from": "South Australia", "to": "Victoria", "mw": 530}])
        self.assertLess(len(json.dumps({k: v for k, v in a.items() if "lines" in k or "inter" in k or "limits" in k})), 1700)

    def test_a_trading_days_figure_isnt_todays(self):
        *wrong, a, c, d, e, f = self.out["from4"]
        for w in wrong:
            self.assertIn("counts from 4 am", " ".join(w))
        self.assertEqual([a, c, d, e, f], [[]] * 5, "said to be since 4 am or the trading day's, given with its own time, or the same by the clock")
        self.assertIn("since 4 am", self.out["day"]["answer"]["say_with_these_figures"])

    def test_right_figures_in_another_form_pass_and_wrong_ones_dont(self):
        for name, good in (("years", 1), ("levels", 1), ("codes", 2), ("times", 3)):
            self.assertEqual([not x for x in self.out[name]], [i < good for i in range(len(self.out[name]))], (name, self.out[name]))

    def test_figures_the_code_can_work_out_pass(self):
        for name, good in (("share", 1), ("cents", 2), ("notice", 2), ("clocks", 1)):
            got = self.out["forms2"][name]
            self.assertEqual([not x for x in got], [i < good for i in range(len(got))], (name, got))

    def test_batteries_charging_is_apart_from_pumps(self):
        self.assertEqual(self.out["used"], [[["batteries_charging_mw", 1740.1], ["pumped_hydro_pumping_mw", 703.4]], [["batteries_charging_and_pumped_hydro_pumping_mw", 2443.5]], [["batteries_charging_mw", 2443.5]]])

    def test_a_states_batteries_are_measured(self):
        a, asked, same = self.out["fleetMeasured"]
        self.assertEqual(a["measured"], [{"region": "South Australia", "batteries": 18, "registered_mw": 1958, "sold_mwh": 11558.3, "average_price_received": 243.8, "bought_mwh": 15265.5, "average_price_paid": 49.01, "net_revenue": 2069863, "frequency_income": 17529}])
        self.assertEqual(({x["region"] for x in asked}, "rows" in a, same), ({"South Australia"}, False, True), "and AEMO's targets where nothing measured is on hand")

    def test_a_picture_asked_for_is_drawn_and_attached(self):
        self.assertEqual(self.out["undrawn"], [[True, 1], [True, 0], [True, 0], [True, 0]])
        self.assertEqual(self.out["placed"], ["The table is attached.", "The attached chart shows it.", "It went above $300, as the attached table shows.", "Prices were above and demand below average.", "The table is attached.", "Coal 53.7%. Chart attached."])

    def test_each_price_has_its_time(self):
        day, said, many = self.out["timed"]
        self.assertEqual(day["prices"], {"19:05": -0.56, "19:10": 0, "19:15": -9.5, "19:20": 0.01})
        self.assertEqual((day["highest"], day["highest_at"], day["lowest"], day["lowest_at"], day["average"]), (0.01, "2026-12-25 19:20", -9.5, "2026-12-25 19:15", -2.51))
        self.assertEqual(("by the time" in said, many), (True, 400), "a longer list stays a list")

    def test_local_time_asked_as_nem_time(self):
        note, right, winter, qld, plain, sa, council = self.out["local"]
        self.assertIn("18:00 there is 17:00 NEM time, 20:00 there is 19:00 NEM time", note)
        self.assertEqual((right, winter, qld, plain, council), (None,) * 5)
        self.assertIn("half an hour behind NEM time: 17:00 there is 17:30 NEM time", sa)
        self.assertEqual(self.out["clocks"], [["18:00", "20:00"], ["08:10", "20:10"], ["11:00", "14:00"]])
        self.assertEqual(self.out["summer"], [False, True, True, False, True, False])
        self.assertIn("clocks in NSW, the ACT, Victoria and Tasmania are an hour ahead of it (6 pm there is 17:00)", self.out["localTold"][0])
        self.assertIn("check_the_hours", self.out["localTold"][1])

    def test_a_fleets_capacity_factor_as_a_chart(self):
        r = self.out["fleetDrawn"]
        for name in ("Fleet average", "Highest wind farm", "Lowest wind farm"):
            self.assertIn(f">{name}<", r["chart"]["svg"])
        self.assertEqual(r["answer"]["periods"], self.out["fleet"]["answer"]["periods"], "the figures are the same ones")
        self.assertEqual(self.out["fleetPlain"], self.out["fleet"], "no chart unless it's asked for")

    def test_right_now(self):
        r = self.out["rightNow"][0]
        self.assertEqual((r["region"], r["interval_ending"], r["price"], r["batteries_charging_mw"], r["rooftop_solar_mw"], r["rooftop_solar_as_of"]), ("South Australia", "2026-12-26 06:00", 12, 3, 90, "2026-12-26 05:55"))

    def test_whats_been_built_by_state_and_year(self):
        built = self.out["built"]
        self.assertEqual(built["by_state"], [{"region": "Queensland", "capacity_added_mw": 60.5, "units": 2}, {"region": "Victoria", "capacity_added_mw": 100, "units": 1}])
        self.assertEqual(built["by_year"], [{"year": "2025", "capacity_added_mw": 100}, {"year": "2026", "capacity_added_mw": 60.5}])
        self.assertIn("flow between qld and nsw", self.out["oneOfTwo"])

    def test_demand_counted_the_other_way(self):
        self.assertEqual(self.out["otherWay"], [1, 1, 0, 0, 0, 0], "an error only if neither way of counting demand fits")
        self.assertEqual(self.out["close"], [1, 1, 0, 1, 1])
        self.assertEqual((self.out["windNotDemand"], self.out["quoted"]), (0, []))
        self.assertEqual((self.out["record"], self.out["aloud"]), ([1, 0, 0, 1], [1, 0, 1]))
        self.assertIn("demand_and_rooftop", json.dumps(self.out["withRoof"]))
        self.assertIn("1519", json.dumps(self.out["withRoof"]))

    def test_stops_are_not_units(self):
        wrong, right, units = self.out["stops"]
        self.assertEqual((len(wrong), right, units), (1, [], []))
        self.assertIn("33 sudden stops by coal units", wrong[0])

    def test_fuels_in_order_of_size(self):
        skipped, whole, top, listed, many = self.out["skipped"]
        self.assertEqual((len(skipped), whole, top, listed, many), (1, [], [], [], []))
        self.assertTrue(skipped[0].startswith("The reply leaves out solar farms, which made more than rooftop solar"), skipped[0])
        imported, exported, own = self.out["noneUsed"]
        self.assertEqual((len(imported), exported, own), (1, [], []))
        self.assertIn("don't say no coal was used", imported[0])

    def test_numbers_that_arent_figures_and_a_price_reached_twice(self):
        single, fine, numbered, unit = self.out["plainNumbers"]
        self.assertEqual(len(single), 1)
        self.assertIn("2 five-minute intervals, not one", single[0])
        self.assertEqual([fine, numbered, unit], [[], [], []])

    def test_who_set_the_price_most_often(self):
        row = self.out["setters"]["answer"]["rows"][0]
        self.assertEqual(([x["unit"] for x in row["units_most_often"]][:2], len(row["units_most_often"])), (["UNIT0", "UNIT1"], 10))
        self.assertEqual(row["units_most_often"][0], {"unit": "UNIT0", "station": "Station of UNIT0 with a long name", "company": "Bravo", "fuel": "coal", "intervals": 300, "share_of_time_pct": 30})
        self.assertEqual(row["companies_most_often"], [{"company": "Bravo", "intervals": 640, "share_of_time_pct": 64}, {"company": "Alpha", "intervals": 20, "share_of_time_pct": 2}])
        self.assertNotIn("units", row)
        self.assertNotIn("unit_info", self.out["setters"]["answer"])

    def test_an_old_post_is_answered_as_of_when_it_was_written(self):
        self.assertIn("The post was written at 23:00 on Friday 2026-12-25", self.out["late"][0])
        self.assertEqual([len(self.out["late"]), "was written at" in self.out["late"][1]], [2, False])

    def test_rooftop_solar_runs_to_now_with_aemos_forecast(self):
        r, without = self.out["upToNow"]
        self.assertEqual((r["rooftop_solar_mw"], r["rooftop_solar_newest_estimate_mw"], r["rooftop_solar_newest_estimate_at"]), (80, 120, "2026-12-26 00:30"))
        self.assertIn("AEMO's forecast", r["rooftop_solar_is"])
        self.assertEqual((r["generation_now"]["total_mw"], r["generation_now"]["share_pct"]["coal"], r["generation_now"]["includes_aemos_forecast_from"]), (160, 37.5, "00:30"))
        self.assertEqual({k: r["today_so_far"]["energy_mwh"][k] for k in ("coal", "solar", "rooftop")}, {"coal": 35, "solar": 12, "rooftop": 67}, "six at 120 MW and one at 80")
        self.assertEqual((without["rooftop_solar_mw"], without["rooftop_solar_as_of"], "generation_now" in without, "today_so_far" in without), (120, "2026-12-26 00:30", False, False), "no forecast: nothing made up")

    def test_objections_that_hold_together(self):
        self.assertEqual(self.out["objections"], [True, False, False, False, True])
        self.assertEqual(self.out["stands"], [True, False, False, True, True, False, False], "about something that matters, in the reply's own words, with what the data has instead")
        self.assertEqual(self.out["goesBack"], [True, True, True, False, False], "not the reverse of the last one, nor words it had let stand")
        once, always, again, figure = self.out["twice"]
        self.assertEqual((once[0], once[1]), (True, 2), "an objection that doesn't come up again lets the reply go")
        self.assertFalse(always)
        self.assertEqual((again[0], again[1]), (True, 3))
        self.assertEqual((figure[0], figure[1]), (True, 2), "the data's own figure against the reply's is enough once: the second reading here is the next draft's")
        self.assertIn("Round the figures", self.out["unrounded"][0])
        self.assertEqual(self.out["anyName"], [])

    def test_sums_and_flows(self):
        avg, prod, bad = self.out["moreSums"]
        self.assertEqual((avg["calculated"]["result"], prod["calculated"]["result"], "Not in the tools" in bad["error"]), (15, 270, True))
        self.assertEqual(self.out["flow"]["newest_in_words"], "435.3 MW from Victoria to Tasmania, on average in the hour ending 01:00")

    def test_marks_are_given_on_the_development_site_only(self):
        m = self.out["mark"]
        self.assertEqual(m["read"], [200, {"correct": True}, ["openai/gpt-6-luna", 2, "Question: Qld price?\n\n"], 404, 400], "only the second reading, and only on the development site")
        self.assertEqual((m["status"], m["body"]["mark"], len(m["said"]), m["writer"], m["live"], m["longQuestion"], m["listed"]), (200, "right", 2, 400, 404, 413, True))
        self.assertGreater(m["body"]["usd"], 0)

    def test_replies_the_data_backs_pass(self):
        for name in ("good", "time", "negative", "gw", "share", "millions", "name", "path", "askedYear", "describedField", "belowZero", "twh", "millionMwh", "aboutRound", "column",
                     "noticeDates", "dateRange", "dataWords", "hyphens", "asked", "roundedValue", "notedDate"):
            self.assertEqual(self.out["check"][name], [], name)

    def test_replies_it_does_not_back_fail(self):
        for name in ("invented", "wrongUnit", "powerForEnergy", "wrongRegion", "shortNumberWrongField", "misrounded", "unlisted", "wrongDate", "wrongTime", "wrongYear", "link", "tag", "long", "empty", "noTool"):
            self.assertTrue(self.out["check"][name], name)

    def test_the_question_loses_tags_and_links(self):
        self.assertEqual(self.out["clean"], "what's the price in SA? thanks")

    def test_its_own_name_stays_where_a_sentence_needs_it(self):
        self.assertEqual(self.out["cleaned"], ["I think NEMdata should cover WA", "and SA?", "price in SA yesterday?", "NEMdata's numbers are wrong", ""])
        self.assertEqual(self.out["cleanedLong"], [True, True, True], "a long post loses its middle, not its end")

    def test_what_was_said_before_shows_what_a_question_means(self):
        t = self.out["talk"]
        self.assertTrue(t["follow"]["ok"])
        self.assertIn('follow nothing in it, and get every figure again from the tools.\n- They asked: "Victoria yesterday', t["follow"]["user"])
        self.assertTrue(t["follow"]["user"].endswith("Question: and Queensland?"), "the new question comes last")
        self.assertIn("This isn't data:\n- They asked", t["follow"]["read"], "the second reading needs it too, and isn't to take it for data")
        self.assertEqual([t["oldFigure"]["ok"], t["oldFigure"]["why"]], [False, "failed the check"], "a figure from an earlier answer isn't in the tools' answers")
        self.assertTrue(t["theirFigure"]["ok"], "a claim's own figure can be put back to it")
        self.assertIn("1457.595", t["theirBattery"]["read"], "and a sum can use what the asker said earlier")
        self.assertTrue(t["alone"]["user"].endswith("(AEST, no daylight saving).\n\nQuestion: qld price yesterday?"), "nothing added to a question on its own")
        self.assertIn("asks more than one thing", t["several"]["user"])

    def test_it_says_it_cant_tell_only_when_something_is_hidden(self):
        t = self.out["talk"]
        self.assertTrue(t["unclear"]["ok"], "sent back once to answer what's there")
        self.assertEqual([t["unclearTwice"]["why"], t["unseen"]["why"], len(t["unseen"]["usage"])], ["unclear", "unclear", 1])

    def test_the_tools_are_the_servers_own_and_one_to_finish(self):
        t = self.out["tools"]
        self.assertEqual(self.out["twoGoes"]["given"][:2], [["open_tools", "calculate", "send_reply"], ["prices", "open_tools", "calculate", "send_reply"]], "a tool is given in full once it's opened")
        self.assertTrue(self.out["allTools"]["ok"])
        self.assertEqual([len(g) for g in self.out["allTools"]["given"]], [len(t["names"]) + 2] * 2, "or all of them every time, where a model charges little for what it has just read")
        self.assertTrue(self.out["steady"], "nothing in the first words changes")
        self.assertAlmostEqual(self.out["usd"], (5000 * 0.3 + 15000 * 0.006 + 100 * 1.2) / 1e6)
        self.assertLess(self.out["prompt"], 16500, "sent every time the model is asked")
        self.assertIn("prices", t["names"])
        self.assertNotIn("model_2050", t["names"], "a model of 2050, not the market's records")
        self.assertEqual(t["nulls"], 0, "plain types only")

    def test_a_reply_that_fails_is_never_sent(self):
        good = self.out["twoGoes"]
        self.assertTrue(good["ok"])
        self.assertIn("$108", good["text"])
        self.assertEqual(good["asked"][0], ["prices", {"region": "qld", "from": "2026-12-24", "detail": "daily"}], "empty arguments are left out")
        self.assertEqual(len(good["usage"]), 5)
        for name, why in (("neverRight", "failed the check"), ("neverBorneOut", "failed the second reading"), ("noVerdict", "failed the second reading"),
                          ("chatty", "ran out of rounds"), ("noQuestion", "no question")):
            self.assertEqual([self.out[name]["ok"], self.out[name]["text"], self.out[name]["why"]], [False, None, why], name)

    def test_a_second_model_reads_the_reply_against_the_data(self):
        r = self.out["misread"]
        self.assertTrue(r["ok"], "a second go after the first reading fails")
        self.assertEqual(len(r["read"]), 2)
        self.assertEqual(r["read"][0][0], "openai/gpt-6-luna", "not the model that wrote it")
        self.assertIn("107.97", r["read"][0][1])
        self.assertIn('[{"calculated":{"result":3}},{"answer":{"b":2}},{"answer":{"a":1}}]', self.out["sumsFirst"], "sums, then the newest")
        self.assertEqual(len(self.out["twoGoes"]["read"]), 1, "only a reply whose numbers stand is read")

    def test_more_than_fits_points_to_the_link(self):
        r = self.out["report"]
        self.assertTrue(r["ok"])
        self.assertTrue(r["text"].endswith("link in bio."))
        self.assertLessEqual(len(r["text"]), 280)
        self.assertIn("Don't fail it for being short", self.out["reportRules"])

    def test_what_is_not_a_question_for_the_data_gets_a_fixed_line_or_none(self):
        for kind, line in self.out["lines"].items():
            self.assertEqual([self.out["kinds"][kind]["ok"], self.out["kinds"][kind]["text"]], [False, line], kind)
            self.assertLessEqual(len(line or ""), 280)
        self.assertIsNone(self.out["lines"]["nothing"])

    def test_danger_has_a_line_for_equipment_and_one_for_a_power_line_that_is_down(self):
        box, line = self.out["lines"]["danger"], self.out["lines"]["danger_line"]
        for text in (box, line):
            self.assertLessEqual(len(text), 270)
            self.assertIn("call 000", text)
            self.assertIn("network company's emergency line", text)
        for words in ("Don't drive over it", "even if it isn't sparking", "at least 10 metres", "stay inside"):
            self.assertIn(words, line)
        self.assertNotIn("electrician", line, "a line that is down is the network company's")
        for words in ("Don't touch or open it", "leave taps and the switchboard alone", "licensed electrician"):
            self.assertIn(words, box)
        self.assertNotIn("main switch", box, "after a shock from a tap the switchboard may be live")
        self.assertIn("danger_line: a power line that is down", (ROOT / "nemdata" / "src" / "bot.js").read_text(encoding="utf-8"), "the writer is told which is which")

    def test_a_day_known_for_something_is_said_beside_its_figures(self):
        d = self.out["days"]
        self.assertEqual([d["sa"], d["name"], d["later"], d["all"], d["none"], d["week"]], [2, 2, 1, 2, 2, 2], "the blackout and the suspension after it")
        self.assertEqual([d["vicThen"], d["eight"], d["month"], d["toMonth"], d["dayAfter"], d["otherPlant"], d["nothing"]], [0] * 7, "not another state, day or plant, nor in more than a week")
        self.assertEqual([d["day"], d["timed"], d["suspended"], d["storm"], d["clock"]], [1] * 5)
        self.assertTrue(all(right and length < 230 for right, length in self.out["dayRows"]))
        self.assertIn("blacked out across the state on 28 September 2016", self.out["dayTold"])

    def test_the_facts_are_short_sourced_and_the_topics_they_point_to_are_there(self):
        facts = self.out["facts"]
        for name, fact in facts.items():
            self.assertLessEqual(len(fact["text"]), 700, name)
            self.assertTrue(fact["from"], name)
        for name in ("free_midday_power", "what_battery_figures_cover", "paid_when_held_back", "settlement_residues", "how_big_is_the_nem", "why_home_solar_cuts_back", "flat_and_time_of_use_plans", "sudden_price_jumps", "rooftop_control"):
            self.assertIn(name, facts)
        self.assertIn("24 kWh", facts["free_midday_power"]["text"])
        self.assertEqual([p for p in self.out["saidBack"] if p], [])

    def test_each_makers_shape(self):
        body, options = self.out["claude"]
        self.assertEqual([m["role"] for m in body["messages"]], ["user", "assistant", "user"], "both results in one turn")
        self.assertEqual([c["type"] for c in body["messages"][1]["content"]], ["tool_use", "tool_use"])
        self.assertEqual([c["tool_use_id"] for c in body["messages"][2]["content"]], ["a", "b"])
        self.assertEqual(self.out["claudeOdd"], [{"type": "tool_use", "id": "a", "name": "prices", "input": {}}], "text of spaces only, or inputs that aren't an object, would be refused")
        self.assertIn("input_schema", body["tools"][0])
        self.assertEqual(body["system"][0]["text"], "S")
        self.assertIn("gateway", options)
        self.assertIn("max_completion_tokens", self.out["openai"][0])
        self.assertNotIn("temperature", self.out["openai"][0])
        self.assertEqual(self.out["claudeSays"], {"calls": [{"id": "x", "name": "prices", "args": {"region": "sa"}}], "text": "Looking."})
        self.assertEqual(self.out["claudeUsage"], {"prompt_tokens": 105, "seen_tokens": 90, "first_tokens": 5, "completion_tokens": 7})

    def test_the_whole_address_with_each_maker(self):
        for model, r in self.out["whole"].items():
            self.assertEqual([r["status"], r["body"].get("why")], [200, "outside"], f"{model}: {r['body']}")
            self.assertEqual(len(r["inputs"]), 2)
            self.assertAlmostEqual(r["body"]["usd"], 2 * (100 * 0.1 + 900 * 0.01 + 20 * 0.5) / 1e6)
        self.assertEqual(len(self.out["spent"]), 4)
        self.assertAlmostEqual(sum(self.out["spent"]), 4 * (100 * 0.1 + 900 * 0.01 + 20 * 0.5) / 1e6, msg="the shared count has what it cost")

    def test_a_fleets_capacity_factor(self):
        a = self.out["fleet"]["answer"]
        self.assertEqual([p["period"] for p in a["periods"]], ["Q1 2026", "Q2 2026", "Q3 2026", "Q4 2026"])
        self.assertEqual(a["periods"][0]["fleet_capacity_factor_pct"], 25, "108,000 MWh of the 432,000 two 100 MW farms could make in 90 days")
        self.assertEqual([a["periods"][0]["highest"]["station"], a["periods"][0]["lowest"]["station"]], ["Alpha", "Beta"])
        self.assertEqual([self.out["fleetAsked"]["from"], self.out["fleetAsked"]["to"], a["to"]], ["2026-10", "2026-11", "2026-11"], "the month under way isn't counted")
        self.assertTrue(all("error" in x for x in self.out["fleetBad"]))

    def test_a_chart_goes_with_the_reply(self):
        c = self.out["chart"]
        self.assertTrue(c["ok"])
        self.assertIn("Queensland: wholesale price", c["svg"])
        self.assertIn("Data: AEMO", c["svg"], "the credit is on the picture")
        self.assertEqual(c["svg"].split('<path d="')[1].split('"')[0].count("M"), 2, "a gap in the data is a gap in the line")
        self.assertNotIn("<svg", c["trace"], "the model isn't given the drawing")
        self.assertIn("attached to the reply", c["read"])

    def test_a_table_goes_with_the_reply(self):
        t = self.out["table"]
        self.assertTrue(t["ok"])
        self.assertTrue(">$107.97<" in t["svg"] or ">$108<" in t["svg"])
        self.assertIn("A table was drawn from the data and is attached to the reply", t["read"])
        self.assertEqual((t["reads"], "isn't in the tools' answers" in t["refused"]), (1, True), "a figure in the text that isn't in the data never gets as far as the second reading")
        self.assertIn('"average":107.97', t["told"])
        self.assertNotIn("<svg", t["told"])
        self.assertEqual(t["defs"], {"average": "the plain average"})
        self.assertTrue(t["later"], "one picture goes: the last")
        self.assertEqual(t["results"], ["drawn, but a later picture took its place", "drawn, and attached to the reply"])
        self.assertIn("A chart was drawn", t["laterRead"])
        self.assertIn("Give tool as one of your tools", t["other"])

    def test_what_charts_draw(self):
        c = self.out["charts"]
        self.assertEqual(c["nem"]["answer"]["energy_mwh"]["coal"], round((300 + 310) * 5 / 12), "the five regions added up")
        self.assertIn("rooftop solar to 4:05 am", c["nem"]["answer"]["rooftop_solar"])
        self.assertIn("Market day of 25 December 2026", c["nem"]["chart"]["svg"])
        self.assertEqual(self.out["chartAsked"][0], ["day_on_the_grid", "nsw", "2026-12-25", "04:00", "20:00"])
        self.assertIn("January 2026 to March 2026, by month", c["months"]["answer"]["shows"])
        self.assertIn("to March 2026 so far, by month", c["part"]["answer"]["shows"], "a month that isn't finished says so")
        self.assertIn("No rooftop solar estimate", c["months"]["answer"]["shows"])
        self.assertIn("TWh", c["months"]["chart"]["svg"])
        self.assertEqual([r["region"] for r in c["two"]["answer"]["regions"]], ["New South Wales", "Queensland"])
        self.assertEqual(self.out["chartErrors"], [True] * 4)

    def test_what_isnt_held_says_what_is(self):
        self.assertEqual(self.out["lacking"]["text"], "I don't have planned outages. I do have what each unit is putting out.")
        self.assertIn("Tools:", self.out["lacking"]["read"][0][1], "checked against the list of tools")
        self.assertIn("I won't guess", self.out["lackingRefused"]["text"], "not that it isn't in the data, which may be what was wrong with the reply")

    def test_the_trading_day(self):
        a = self.out["day"]["answer"]
        self.assertEqual([a["trading_day"], a["from"], len(a["regions"]), self.out["daySeen"]], ["2026-12-25", "2026-12-25T04:00", 6, 5])
        self.assertEqual(a["regions"][0]["volume_weighted_price"], 30, "(10 x 6,000 + 40 x 12,000) / 18,000")
        self.assertEqual([a["regions"][0]["average_price"], a["regions"][5]["region"], a["regions"][5]["volume_weighted_price"], a["finished"]], [25, "the NEM", 30, False])
        late = self.out["afterMidnight"]["answer"]
        self.assertEqual([late["trading_day"], late["to"], late["regions"][0]["volume_weighted_price"], len(late["regions"])], ["2026-12-25", "2026-12-26T00:05", 47.5, 1], "at 2 am it's still the day before's")
        self.assertTrue(all("error" in x for x in self.out["dayBad"]))

    def test_sums_take_the_askers_assumptions_and_rounded_figures(self):
        a = self.out["asks"]
        self.assertAlmostEqual(a[0]["calculated"]["result"], 200 / 0.85, places=3)
        self.assertAlmostEqual(a[1]["calculated"]["result"], 26776, places=3)
        self.assertIn("13", a[2]["error"], "two digits are too few to tell a figure by")

    def test_a_record_says_since_when(self):
        self.assertIn("since November 2010", " ".join(self.out["records"][0]))
        self.assertEqual(self.out["records"][1], [])
        self.assertEqual(self.out["emergency"], [], "000 isn't a figure")

    def test_a_generator_or_medical_equipment_has_its_own_line(self):
        line = self.out["lines"]["danger_power_out"]
        self.assertLessEqual(len(line), 270)
        for words in ("Never feed a generator into a power point", "outdoors only", "medical equipment", "call 000 now"):
            self.assertIn(words, line)

    def test_inputs_given_the_way_the_chart_tools_take_them(self):
        self.assertEqual(self.out["unwrapped"], [{"measure": "price", "region": "sa"}, {"inputs": {"a": 1}, "kind": "lines"}, {"region": "sa"}])

    def test_sums_are_done_by_code_on_the_datas_own_numbers(self):
        s = self.out["sums"]
        self.assertEqual(s["total"]["calculated"]["result"], 9652918)
        self.assertAlmostEqual(s["change"]["calculated"]["result"], (70.6 / 53.64 - 1) * 100, places=4)
        self.assertAlmostEqual(s["share"]["calculated"]["result"], 1728507 / 7924411 * 100, places=4)
        self.assertIn("12", s["invented"]["error"])
        self.assertIn("exactly two", s["three"]["error"])
        self.assertTrue(self.out["summed"]["ok"])
        self.assertIn("9652918", self.out["summed"]["read"][0][1], "the second reading sees the sum")

    def test_model_shapes_and_long_answers(self):
        self.assertEqual(self.out["shape"]["calls"][0]["args"], {"region": "sa"})
        self.assertIn("too long", self.out["long"]["error"])
        self.assertIn("whole_period", self.out["shortened"]["answer"], "the totals stay when the rows are too long")
        self.assertNotIn("rows", self.out["shortened"]["answer"])
        self.assertEqual(self.out["wrapped"]["error"], "No such region")

    def test_the_trial_is_shut_in_production_and_without_a_budget(self):
        self.assertEqual([self.out["prod"], self.out["noHeader"], self.out["badModel"]], [404, 404, 400])
        self.assertEqual(self.out["uncounted"], 429, "no AI when its spending can't be counted")
        self.assertEqual(self.out["ranUncounted"], 0)


if __name__ == "__main__":
    unittest.main()
