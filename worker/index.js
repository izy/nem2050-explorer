// The site's Worker. The site itself is the static files in site/, which Cloudflare serves before any
// code here runs. This code adds one thing, timers: GitHub has never started a scheduled run for this
// account, so Cloudflare crons (wrangler.jsonc) start workflows on main through GitHub's
// workflow_dispatch, log GitHub's answer, and do nothing else:
//   6:41 am Brisbane (20:41 UTC)   aemo-daily, the daily AEMO data update;
//   9:17 am Brisbane (23:17 UTC)   aemo-watchdog, which checks that update completed and the data site's
//                                  live panel is updating;
//   every 2 hours at 47 minutes    aemo-watchdog with live_only, the live panel alone.
//
// The token is a fine-grained GitHub token for this repository only, with Actions read and write and
// nothing else, kept in Cloudflare as the Worker secret GH_AEMO_DISPATCH_TOKEN (an exception to the
// keys rule, recorded in the ops repo).

const REPO = "izy/nem2050-explorer";
// Each timer: its workflow, or [workflow, inputs].
export const WORKFLOWS = {
  "41 20 * * *": "aemo-daily.yml",
  "17 23 * * *": "aemo-watchdog.yml",
  "47 */2 * * *": ["aemo-watchdog.yml", { live_only: "true" }],
};

export default {
  // With code present, a request that matches no file and isn't a page visit reaches the Worker.
  // Hand it straight back to the static files, which answer exactly as before (the 404 page).
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },

  async scheduled(controller, env, ctx) {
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
  const resp = await fetchImpl(`https://api.github.com/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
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
  const answer = (await resp.text()).slice(0, 300);
  Object.assign(record, { status: resp.status, answer: answer || (resp.status === 204 ? "started" : "") });
  console.log(JSON.stringify(record));
  return record;
}
