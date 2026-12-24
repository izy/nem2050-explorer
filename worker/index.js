// The site's Worker. The site itself is the static files in site/, which Cloudflare serves before any
// code here runs. This code adds one thing, timers: GitHub has never started a scheduled run for this
// account, so Cloudflare crons (wrangler.jsonc) start workflows on main through GitHub's
// workflow_dispatch, log GitHub's answer, and do nothing else:
//   4:31 am Brisbane (18:31 UTC)   aemo-daily, early: yesterday's prices, demand, flows and output, soon after AEMO's
//                                  next-morning report lands (4:07 to 4:26 am);
//   5:08 am Brisbane (19:08 UTC)   aemo-daily, the whole update, soon after the final bids land (4:59 to 5:04 am);
//   6:41 am Brisbane (20:41 UTC)   aemo-daily again, for anything that landed late;
//   7:21 am Brisbane (21:21 UTC)   display-more, daily: the data files of the MCP server's newer tools;
//   9:17 am Brisbane (23:17 UTC)   aemo-watchdog, which checks that update completed and the data site's
//                                  live panel is updating;
//   every 2 hours at 47 minutes    aemo-watchdog with live_only, the live panel alone;
//   every 10 minutes (4, 14 ... 54) monitor, the outside check of both sites and the AI connection, which opens an
//                                  alert issue (an email to the owner) for anything wrong.
//
// The token is a fine-grained GitHub token for this repository only, with Actions read and write and
// nothing else, kept in Cloudflare as the Worker secret GH_AEMO_DISPATCH_TOKEN (an exception to the
// keys rule, recorded in the ops repo).

import { isDev, devRobots, markDev } from "../nemdata/src/dev.js";
import SliderEstimate from "../site/assets/sliders.js";
import Ask from "../site/assets/ask.js";
import { ASK_MODEL, ASK_PATH, serveAsk } from "./askread.js";
import { budget } from "../nemdata/src/budget.js";

const REPO = "izy/nem2050-explorer";
// Each timer: its workflow, or [workflow, inputs].
export const WORKFLOWS = {
  // early skips the bids, which AEMO hasn't published yet; force, because the run before it counts as the day's update
  "31 18 * * *": ["aemo-daily.yml", { early: "true", force: "true" }],
  "8 19 * * *": ["aemo-daily.yml", { force: "true" }],
  "41 20 * * *": ["aemo-daily.yml", { force: "true" }],
  "21 21 * * *": ["display-more.yml", { module: "daily" }],
  "17 23 * * *": "aemo-watchdog.yml",
  "47 */2 * * *": ["aemo-watchdog.yml", { live_only: "true" }],
  "4-59/10 * * * *": "monitor.yml",
};

export default {
  // With code present, a request that matches no file and isn't a page visit reaches the Worker, as does
  // the sliders page (run_worker_first in wrangler.jsonc). Everything is handed straight back to the
  // static files, which answer exactly as before; a sliders link with settings in its address gets
  // link-preview tags that give its answer (settingsPreview).
  // On the development site (env.dev in wrangler.jsonc) every request comes here: the same answer, marked as
  // development and kept out of search engines (nemdata/src/dev.js).
  async fetch(request, env) {
    const url = new URL(request.url);
    if (isDev(env) && url.pathname === "/robots.txt") return devRobots();
    // The ask box's AI reader (worker/askread.js); without the AI binding (gencost2050.au itself) it says so and
    // the page's fixed rules' reading stands. Its spending counts in the data site's AI budget.
    if (url.pathname === ASK_PATH) return serveAsk(request, env, Date.now(),
      { model: ASK_MODEL, budgetFor: (model) => budget(request.headers.get("CF-Connecting-IP"), { model }) });
    const res = /^\/sliders(\.html)?$/.test(url.pathname) && url.search ? await settingsPreview(request, env) : await env.ASSETS.fetch(request);
    return isDev(env) ? markDev(res) : res;
  },

  async scheduled(controller, env, ctx) {
    if (isDev(env)) return;  // the development site never starts workflows (it has no timers either)
    ctx.waitUntil(startWorkflow(env, controller));
  },
};

async function readToken(env) {
  const t = env.GH_AEMO_DISPATCH_TOKEN;
  // A Worker secret is a string; a Secrets Store binding has get().
  return t && typeof t.get === "function" ? await t.get() : t;
}

export async function startWorkflow(env, controller, fetchImpl = fetch) {
  const cron = controller && controller.cron;
  const entry = WORKFLOWS[cron];
  const [workflow, inputs] = Array.isArray(entry) ? entry : [entry, null];
  const record = {
    job: `${workflow ? workflow.replace(".yml", "") : "unknown"} timer`,
    cron,
    scheduled: new Date((controller && controller.scheduledTime) || Date.now()).toISOString(),
  };
  if (!workflow) {
    Object.assign(record, { status: null, answer: "no workflow for this timer" });
    console.log(JSON.stringify(record));
    return record;
  }
  const token = await readToken(env);
  if (!token) {
    Object.assign(record, { status: null, answer: "GH_AEMO_DISPATCH_TOKEN is not set" });
    console.log(JSON.stringify(record));
    return record;
  }
  let resp, answer;
  try {
    resp = await fetchImpl(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "nem2050-explorer-aemo-timer",
        "Content-Type": "application/json",
      },
      body: JSON.stringify(inputs ? { ref: "main", inputs } : { ref: "main" }),
    });
    answer = (await resp.text()).slice(0, 300);
  } catch (e) {  // GitHub couldn't be reached: logged like any other answer
    Object.assign(record, { status: null, answer: `GitHub couldn't be reached: ${String((e && e.message) || e).slice(0, 200)}` });
    console.error(JSON.stringify(record));
    return record;
  }
  Object.assign(record, { status: resp.status, answer: answer || (resp.status === 204 ? "started" : "") });
  console.log(JSON.stringify(record));
  return record;
}

// A shared settings link's preview: the page's own link-preview tags, with the title, description and
// address saying what those settings give, worked out by the sliders' own estimator (sliders.js) and
// read with the ask box's own words (ask.js), from the page's own data files. Anything unexpected (no
// change, settings still being checked, a data file missing) leaves the page exactly as it is.
const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
export async function settingsPreview(request, env) {
  const res = await env.ASSETS.fetch(request);
  if (res.status !== 200 || !(res.headers.get("content-type") || "").includes("text/html")) return res;
  const html = await res.text();
  const plain = () => new Response(html, { status: res.status, headers: res.headers });
  try {
    const url = new URL(request.url);
    const get = async (p) => { const r = await env.ASSETS.fetch(new Request(new URL(p, url))); if (!r.ok) throw new Error(p); return r.json(); };
    const [D, site] = await Promise.all([get("/data/sliders.json"), get("/data/site.json")]);
    const C = Ask.context(D, site);
    const s = Ask.fromQuery(url.search, C);
    const keys = Ask.changedKeys(s, C);
    if (!keys.length) return plain();
    const a = Ask.answer(SliderEstimate, C, s);
    if (!a.ready) return plain();
    const money = (x) => `$${x.toFixed(1)}`;
    const pct = `${a.pct >= 0 ? "+" : "\u2212"}${Math.abs(a.pct).toFixed(1)}%`;
    const title = `${money(a.avg)} per MWh with these settings`;
    const words = Ask.lines(C, s, keys).map((l) => `${l.label}: ${l.value}`).join("; ");
    const desc = `${words}. CSIRO's answer is ${money(C.base)} per MWh; this is ${pct} on it, an estimate from the grids our model has worked out in full.`;
    // Replacer functions, so a "$" in the text is never read as a pattern.
    const put = (t, attr, value) => t.replace(new RegExp(`(<meta ${attr}=")[^"]*(")`), (m, a, b) => a + esc(value) + b);
    let out = put(html, 'property="og:title" content', `${title} · NEM 2050 explorer`);
    out = put(out, 'property="og:description" content', desc);
    out = put(out, 'name="description" content', desc);
    out = put(out, 'property="og:url" content', url.origin + url.pathname + url.search);
    const h = new Headers(res.headers);
    h.delete("content-length");
    return new Response(out, { status: 200, headers: h });
  } catch (err) {
    return plain();
  }
}
