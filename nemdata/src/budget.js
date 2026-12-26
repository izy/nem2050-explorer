// Make a chart's AI budget (docs/chart-generator-plan.md, "Models and cost"; audit part B requirement 6): a hard cap
// of US$10 a month (US$50 for December 2026) by our own counter, which fails closed (no AI once the counter can't be read), with daily limits
// per address and overall; Cloudflare-side, the READ_LIMIT and READ_ALL rate limits (wrangler.jsonc) and the account's
// US$5 and US$10 spending alerts. Past any of these the Worker doesn't call the AI and the fixed rules carry on.
// The X account's replies (xbot.js) count towards the same cap, and wait once it's reached.
//
// The counter lives in the private D1 database nemdata-log (bound as LOG), table ai_spend: one row a month (NEM
// time) with the dollars and calls so far. Other makers' models are paid from credit bought ahead: what's left of it, as last
// read from Cloudflare, is in settings (ai_credit) and each of their calls is taken off it, for an alert (sources.js) before it runs out. Each call's cost is worked out from the tokens Workers AI reports and the
// model's published prices per million tokens (PRICES; checked when the model is chosen or changed).

import { MODELS } from "./chartread.js";

export const CAP_USD = 10;
export const MONTH_CAPS = { "2026-12": 50 };   // a month with a cap of its own
export const PER_ADDRESS_DAY = 40;   // AI readings an address can ask for in a day
export const OVERALL_DAY = 3000;     // AI readings in a day, everyone together
// US dollars per million tokens, in and out, for the model the Worker uses (nemdata/src/chartread.js).
export const PRICES = Object.fromEntries(Object.entries(MODELS).map(([m, p]) => [m, { in: p.in, out: p.out }]));

const month = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 7);
const day = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 10);
export const capUsd = (now) => MONTH_CAPS[month(now)] ?? CAP_USD;
let made = false;
async function table(db) {
  if (made) return;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_spend (month TEXT PRIMARY KEY, usd REAL NOT NULL DEFAULT 0, calls INTEGER NOT NULL DEFAULT 0)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_calls (day TEXT NOT NULL, ip TEXT NOT NULL, calls INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, ip))").run();
  made = true;
}

export function cost(model, usage, prices = PRICES) {
  const p = prices[model];
  if (!p || !usage) return null;
  return ((usage.prompt_tokens || 0) * p.in + (usage.completion_tokens || 0) * p.out) / 1e6;
}

// A budget for one request (the address it came from), with the limits above; options override them. cap can only be lower than the month's own.
// With no daily limits (perAddress and overall Infinity), only the money counts: its calls don't use up everyone's daily number either.
export function budget(ip, { cap = Infinity, perAddress = PER_ADDRESS_DAY, overall = OVERALL_DAY, prices = PRICES, model = null } = {}) {
  const closed = (why) => ({ ok: false, why: `${why}: the fixed rules' reading stands.` }), daily = perAddress < Infinity || overall < Infinity;
  return {
    async allow(env, now) {
      if (!env.LOG) return closed("The AI's spending can't be counted");
      if (env.READ_ALL) {
        const { success } = await env.READ_ALL.limit({ key: "all" });
        if (!success) return closed("The AI is busy");
      }
      try {
        await table(env.LOG);
        const spent = await env.LOG.prepare("SELECT usd FROM ai_spend WHERE month = ?").bind(month(now)).first();
        if ((spent ? spent.usd : 0) >= Math.min(cap, capUsd(now))) return closed("This month's AI budget is used");
        if (!daily) return { ok: true };
        const mine = await env.LOG.prepare("SELECT calls FROM ai_calls WHERE day = ? AND ip = ?").bind(day(now), ip || "unknown").first();
        if ((mine ? mine.calls : 0) >= perAddress) return closed("Today's AI readings for this address are used");
        const all = await env.LOG.prepare("SELECT COALESCE(SUM(calls), 0) AS n FROM ai_calls WHERE day = ?").bind(day(now)).first();
        if ((all ? all.n : 0) >= overall) return closed("Today's AI readings are used");
        return { ok: true };
      } catch {
        return closed("The AI's spending can't be counted");  // fails closed
      }
    },
    async spend(env, now, usage) {
      if (!env.LOG) return;
      // A model without a price, or a reply without token counts, is counted at the cap's own rate: a whole dollar,
      // so that an unpriced model can't run up costs unseen.
      const usd = cost(model, usage, prices);
      try {
        await table(env.LOG);
        await env.LOG.batch([
          env.LOG.prepare("INSERT INTO ai_spend (month, usd, calls) VALUES (?, ?, 1) ON CONFLICT (month) DO UPDATE SET usd = usd + excluded.usd, calls = calls + 1")
            .bind(month(now), usd == null ? 1 : usd),
          ...(daily ? [env.LOG.prepare("INSERT INTO ai_calls (day, ip, calls) VALUES (?, ?, 1) ON CONFLICT (day, ip) DO UPDATE SET calls = calls + 1").bind(day(now), ip || "unknown")] : []),
          ...(usd && model && !model.startsWith("@cf/") ? [env.LOG.prepare("UPDATE settings SET value = CAST(CAST(value AS REAL) - ? AS TEXT) WHERE key = 'ai_credit'").bind(usd)] : []),
          env.LOG.prepare("DELETE FROM ai_calls WHERE day < ?").bind(day(now - 2 * 864e5)),
        ]);
      } catch {
        // A count that can't be written: the next allow() fails closed if the table can't be read.
      }
    },
  };
}

export function resetForTests() { made = false; }
