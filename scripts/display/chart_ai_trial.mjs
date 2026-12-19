// Run from the repository root: node scripts/display/chart_ai_trial.mjs nemdata/public/assets/chart-read.js tests/chart_questions.json tests/chart_questions_hard.json <model,model,...>
// Make a chart, step 2 trial: the rules alone, then rules plus each candidate model, on the 50 sample questions and
// the 25 unseen ones. Two ways of combining: the AI fills only what the rules left (gaps), or the AI's values win (ai).
import { createRequire } from "node:module";
import fs from "node:fs";
const require = createRequire(import.meta.url);
const R = require(process.argv[2]);
const sets = process.argv.slice(3, 5).map((f) => JSON.parse(fs.readFileSync(f, "utf8")));
const models = (process.argv[5] || "").split(",").filter(Boolean);
const U = "https://nemdata.gencost2050.au/api/read";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const norm = (x) => JSON.stringify(Array.isArray(x) ? [...x].sort() : x);
function score(want, c, refused) {
  if (want.refuse) return refused || !c.measure ? [] : [`drew ${c.measure} instead of refusing`];
  if (refused) return ["refused"];
  const wrong = [];
  for (const [k, v] of Object.entries(want)) {
    const g = k === "period" ? (c.period ? [c.period.from, c.period.to] : null) : c[k];
    if (norm(g) !== norm(v)) wrong.push(`${k}: got ${JSON.stringify(g)}, want ${JSON.stringify(v)}`);
  }
  return wrong;
}
// The AI may only make a broad measure the rules found more particular (never touching dates or places the rules read).
const NARROWER = { price: ["price_high", "price_low", "neg_share", "zero_share", "high_share", "cap_share"], demand_avg: ["demand_max", "demand_mwh"],
  fuel: ["fuel_share"], mix: ["fuel_share", "fuel"] };
function mixed(rules, ai) {
  const out = { ...ai, ...rules };
  if (ai.measure && rules.measure && (NARROWER[rules.measure] || []).includes(ai.measure)) {
    out.measure = ai.measure;
    if (ai.fuels && !rules.fuels) out.fuels = ai.fuels;
  }
  return out;
}
const results = {};
const asks = [];
for (const [si, set] of sets.entries()) for (const [text, want] of set.questions) {
  const r = R.read(text, set.today), refused = !!(r.outside || r.cant);
  const need = !refused && (!r.choices.measure || r.unused.length > 0 || r.missed.length > 0);
  asks.push({ set: si ? "unseen" : "sample", text, want, rules: r.choices, refused, need, today: set.today });
}
results.rules = { sample: 0, unseen: 0, wrong: [] };
for (const a of asks) { const w = score(a.want, a.rules, a.refused); if (!w.length) results.rules[a.set] += 1; else results.rules.wrong.push([a.set, a.text, w]); }
results.needAI = asks.filter((a) => a.need).map((a) => a.text);
for (const model of models) {
  const res = { gaps: { sample: 0, unseen: 0, wrong: [] }, ai: { sample: 0, unseen: 0, wrong: [] }, mixed: { sample: 0, unseen: 0, wrong: [] }, calls: 0, failures: 0, ms: [] };
  for (const a of asks) {
    let aiChoices = {};
    if (a.need) {
      const t0 = Date.now();
      let body = null;
      for (let tries = 0; tries < 3 && !body; tries++) {
        const r = await fetch(U, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: a.text, model, today: a.today }) });
        if (r.status === 429) { await sleep(8000); continue; }
        body = await r.json();
      }
      res.ms.push(Date.now() - t0); res.calls += 1;
      if (!body || !body.ai) res.failures += 1; else aiChoices = body.choices;
      a[model] = aiChoices;
      await sleep(700);
    }
    for (const [name, merged] of [["gaps", { ...aiChoices, ...a.rules }], ["ai", { ...a.rules, ...aiChoices }], ["mixed", mixed(a.rules, aiChoices)]]) {
      const w = score(a.want, merged, a.refused);
      if (!w.length) res[name][a.set] += 1; else res[name].wrong.push([a.set, a.text, w]);
    }
  }
  res.msMedian = res.ms.sort((x, y) => x - y)[Math.floor(res.ms.length / 2)];
  delete res.ms;
  results[model] = res;
}
fs.writeFileSync(process.env.TRIAL_OUT || "chart-ai-trial.json", JSON.stringify({ results, asks }, null, 1));
const n = { sample: asks.filter((a) => a.set === "sample").length, unseen: asks.filter((a) => a.set === "unseen").length };
console.log(`rules alone: sample ${results.rules.sample}/${n.sample}, unseen ${results.rules.unseen}/${n.unseen}; questions sent to the AI: ${results.needAI.length}`);
for (const m of models) { const r = results[m]; console.log(`${m}: gaps ${r.gaps.sample}/${n.sample} and ${r.gaps.unseen}/${n.unseen}; ai-wins ${r.ai.sample}/${n.sample} and ${r.ai.unseen}/${n.unseen}; narrower ${r.mixed.sample}/${n.sample} and ${r.mixed.unseen}/${n.unseen}; calls ${r.calls}, failures ${r.failures}, median ${r.msMedian} ms`); }
