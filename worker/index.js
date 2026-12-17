// The site's Worker. The site itself is the static files in site/, which Cloudflare serves before any
// code here runs. This code adds one thing, a daily timer (Isaac, 17 Dec 2026, 10:55 am): GitHub has
// never started a scheduled run for this account, so a Cloudflare cron at 6:41 am Brisbane (20:41 UTC,
// wrangler.jsonc) starts aemo-daily on main through GitHub's workflow_dispatch, logs GitHub's answer,
// and does nothing else.
//
// The token is a fine-grained GitHub token for this repository only, with Actions read and write and
// nothing else, kept in Cloudflare as the Worker secret GH_AEMO_DISPATCH_TOKEN (an exception to the
// keys rule, Isaac's call; see the ops repo's DECISIONS.md, 17 Dec 2026).

const REPO = "izy/nem2050-explorer";
const WORKFLOW = "aemo-daily.yml";

export default {
  // With code present, a request that matches no file and isn't a page visit reaches the Worker.
  // Hand it straight back to the static files, which answer exactly as before (the 404 page).
  async fetch(request, env) {
    return env.ASSETS.fetch(request);
  },

  async scheduled(controller, env, ctx) {
    ctx.waitUntil(startAemoDaily(env, controller));
  },
};

async function readToken(env) {
  const t = env.GH_AEMO_DISPATCH_TOKEN;
  // A Worker secret is a string; a Secrets Store binding has get().
  return t && typeof t.get === "function" ? await t.get() : t;
}

export async function startAemoDaily(env, controller, fetchImpl = fetch) {
  const record = {
    job: "aemo-daily timer",
    cron: controller && controller.cron,
    scheduled: new Date((controller && controller.scheduledTime) || Date.now()).toISOString(),
  };
  const token = await readToken(env);
  if (!token) {
    Object.assign(record, { status: null, answer: "GH_AEMO_DISPATCH_TOKEN is not set" });
    console.log(JSON.stringify(record));
    return record;
  }
  const resp = await fetchImpl(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "nem2050-explorer-aemo-timer",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main" }),
  });
  const answer = (await resp.text()).slice(0, 300);
  Object.assign(record, { status: resp.status, answer: answer || (resp.status === 204 ? "started" : "") });
  console.log(JSON.stringify(record));
  return record;
}
