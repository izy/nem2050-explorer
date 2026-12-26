// Who a logged request came from, worked out when the private usage page or a summary reads the log (so a new rule
// applies to old rows too), and the alerts and daily summary built on it.
//
//   ours     our own test tools (nemdata-* and nem2050-* user agents), anything sent with the X-Nemdata-Test header
//            (every chat's checks and every workflow send it; the log's test column), and the private list in the
//            log database's known_sources table: our addresses and the windows of past benchmark runs. That list
//            is kept only in the database, never here.
//   ai       a request through an AI service, named: via Claude, via Grok Bot, via Grok's sandbox, via ChatGPT ...
//   search   search engines' crawlers
//   scanner  an address that probed for secrets or admin pages (.env, .git, keys, wp-admin ...) in the range
//   program  not a person's browser on a home, work or phone network: a user agent that isn't a browser's or names itself
//            a bot, or any address on a cloud or hosting network (HOSTING). A person using a VPN can land here too
//   visitor  everyone else: real visitors, meant to be people
//
// The raw fields (address, network, user agent, city) stay in the log and on the page underneath.

import { UNSURE, UNSURE_HELD } from "./bot.js";
import { capUsd } from "./budget.js";

const quote = (s) => `'${String(s).replace(/'/g, "''")}'`;
const like = (col, pats) => pats.map((p) => `${col} LIKE ${quote(p)}`).join(" OR ");

// The AI services, first match wins.
export const SERVICES = [
  ["Grok Bot", like("r.user_agent", ["Cursor%GrokBot%", "Cursor/1.0.0%", "%GrokBot%"])],
  ["Grok", like("r.user_agent", ["%grok-connectors%"])],
  ["Grok's sandbox", "(r.network LIKE 'Fastly%' OR r.network = 'Private Customer' OR r.asn = 394192 OR r.network LIKE 'SpaceX Services%') AND r.user_agent LIKE 'curl/%'"],
  ["Claude", `r.network LIKE 'Anthropic%' OR ${like("r.user_agent", ["%Claude-User%", "%ClaudeBot%", "%Claude-SearchBot%", "%anthropic%"])}`],
  ["ChatGPT", `r.network LIKE '%OpenAI%' OR ${like("r.user_agent", ["%ChatGPT%", "%OAI-SearchBot%", "%GPTBot%", "%openai%"])}`],
  ["Gemini", like("r.user_agent", ["%Google-Extended%", "%GoogleOther%", "%Gemini%", "%Google-CloudVertexBot%"])],
  ["Perplexity", like("r.user_agent", ["%Perplexity%"])],
  ["Copilot", like("r.user_agent", ["%Copilot%", "%BingChat%"])],
  ["Mistral", like("r.user_agent", ["%MistralAI%"])],
  ["Meta AI", like("r.user_agent", ["%meta-externalagent%", "%Meta-ExternalFetcher%", "%FacebookBot%"])],
  ["DuckDuckGo AI", like("r.user_agent", ["%DuckAssistBot%"])],
  ["Amazon", like("r.user_agent", ["%Amazonbot%"])],
  ["ByteDance", like("r.user_agent", ["%Bytespider%"])],
  // A Google Cloud machine with a program's user agent, not a browser: most likely an AI's tool or sandbox.
  ["Google Cloud (a program)", "r.network LIKE 'Google%' AND NOT coalesce(r.user_agent, '') LIKE 'Mozilla%'"],
];
const SEARCH = like("r.user_agent", ["%Googlebot%", "%bingbot%", "%Applebot%", "%DuckDuckBot%", "%YandexBot%", "%Baiduspider%", "%Slurp%", "%SeznamBot%"]);
// Cloud and hosting networks: by number for the big ones, by name for the rest.
const HOSTING_ASN = [396982, 15169, 19527, 43515, 14618, 16509, 8987, 8075, 14061, 16276, 24940, 213230, 51167, 9009, 212238, 60068, 62240, 20473, 63949, 31898, 45102, 37963,
  132203, 45090, 55286, 211298, 218785, 42708, 51747, 199457, 54600, 154896, 18779, 203061, 62874, 398324, 398705, 398722, 6939];
const HOSTING_NAME = like("r.network", ["%Hosting%", "%Datacent%", "%Data Cent%", "%Datacamp%", "%Cloud Comput%", "%VPS%", "%Dedicated%", "%Colocation%", "%Server%"]);
// Cloudflare's, Akamai's and Fastly's networks also carry people using Apple's Private Relay, so Safari there is a visitor.
const RELAY = "(r.network LIKE 'Cloudflare%' OR r.network LIKE 'Akamai%' OR r.network LIKE 'Fastly%')";
const SAFARI = "(r.user_agent LIKE '%Version/%' AND r.user_agent LIKE '%Safari/%')";
const HOSTING = `(r.asn IN (${HOSTING_ASN.join(", ")}) OR ${HOSTING_NAME} OR (${RELAY} AND NOT ${SAFARI}))`;
const NOT_A_BROWSER = `(coalesce(r.user_agent, '') NOT LIKE 'Mozilla/%' OR r.user_agent = 'Mozilla/5.0' OR ${like("r.user_agent", ["%+http%", "%bot/%", "%crawler%", "%spider%", "%scrap%", "%checker%", "%HeadlessChrome%"])})`;
const PROGRAM = `(coalesce(${HOSTING}, 0) OR ${NOT_A_BROWSER})`;
const PROBES = like("p.path", ["/.env%", "%/.git%", "%.php%", "/wp-%", "%/wp-%", "%id_rsa%", "%.pem", "%.key", "%/.aws%", "%/.ssh%", "%.sql%",
  "%/config.json%", "%/.DS_Store%", "%/server-status%", "%/actuator%", "%.bak", "%/cgi-bin%", "%/phpmyadmin%"]);

const MATCH = `(k.ip IS NULL OR k.ip = r.ip) AND (k.network IS NULL OR r.network LIKE k.network)
  AND (k.user_agent IS NULL OR r.user_agent LIKE k.user_agent) AND (k.from_ts IS NULL OR r.ts >= k.from_ts) AND (k.to_ts IS NULL OR r.ts < k.to_ts)`;
const TOOLS_UA = "(r.user_agent LIKE 'nemdata-%' OR r.user_agent LIKE 'nem2050-%')";
export const OURS = `(r.test = 1 OR ${TOOLS_UA} OR EXISTS (SELECT 1 FROM known_sources k WHERE ${MATCH}))`;
const OURS_LABEL = `CASE WHEN r.test = 1 THEN 'checks (test header)' WHEN ${TOOLS_UA} THEN 'test tools and workflows'
  ELSE (SELECT k.label FROM known_sources k WHERE ${MATCH} LIMIT 1) END`;
export const VIA = `CASE ${SERVICES.map(([name, cond]) => `WHEN ${cond} THEN ${quote(`via ${name}`)}`).join(" ")} ELSE NULL END`;
const SCANNER = `r.ip IN (SELECT p.ip FROM requests p WHERE p.ts >= ?1 AND p.ts < ?2 AND (${PROBES}))`;
export const WHO = `CASE WHEN ${OURS} THEN 'ours' WHEN (${VIA}) IS NOT NULL THEN 'ai' WHEN ${SEARCH} THEN 'search' WHEN ${SCANNER} THEN 'scanner' WHEN ${PROGRAM} THEN 'program' ELSE 'visitor' END`;

// Every row in [?1, ?2) with who, via and (for ours) which of ours. Use it as a table: SELECT ... FROM (TAGGED) t.
export const TAGGED = `SELECT r.*, ${WHO} AS who, ${VIA} AS via, CASE WHEN ${OURS} THEN ${OURS_LABEL} END AS ours_label FROM requests r WHERE r.ts >= ?1 AND r.ts < ?2`;
// The same with only the columns the usage page and summary use (no MCP arguments), for a materialized CTE: the usage
// page and the summary tag each row once per load (WITH t AS MATERIALIZED), instead of once per section. Tagging is the
// costly part (the known-sources check per row), and doing it a dozen times at once overloaded the database.
export const TAGGED_SLIM = `SELECT r.ts, r.ip, r.route, r.method, r.path, r.tool, r.status, r.outcome, r.bytes, r.network, r.asn, r.country, r.city,
  r.user_agent, r.question, r.reading, r.changed, r.ai, ${WHO} AS who, ${VIA} AS via, CASE WHEN ${OURS} THEN ${OURS_LABEL} END AS ours_label
  FROM requests r WHERE r.ts >= ?1 AND r.ts < ?2`;
// The same with the range written in (for queries that need their own parameters); the instants are ours, never a visitor's.
const taggedFor = (start, end) => TAGGED.replace(/\?1/g, quote(start)).replace(/\?2/g, quote(end));

async function all(env, sql, ...args) {
  const r = await env.LOG.prepare(sql).bind(...args).all();
  return (r && r.results) || [];
}
const iso = (ms) => new Date(ms).toISOString();

// The daily summary (usage page, and STATUS through the ops repo's watchdog): real visitors, AI connection users by
// service, Make a chart questions with misreads and refusals, errors and refusals, and data sent, for [start, end).
export async function summary(env, start, end) {
  const [row] = await all(env, `WITH t AS MATERIALIZED (${TAGGED_SLIM}) SELECT
    (SELECT json_object('visitors', COUNT(DISTINCT CASE WHEN who = 'visitor' THEN ip END),
      'visitor_pages', coalesce(SUM(who = 'visitor' AND route = 'page'), 0), 'visitor_files', coalesce(SUM(who = 'visitor' AND route = 'data'), 0),
      'programs', COUNT(DISTINCT CASE WHEN who = 'program' THEN ip END), 'program_calls', coalesce(SUM(who = 'program'), 0), 'program_pages', coalesce(SUM(who = 'program' AND route = 'page'), 0),
      'our_addresses', COUNT(DISTINCT CASE WHEN who = 'ours' THEN ip END), 'our_calls', coalesce(SUM(who = 'ours'), 0),
      'search_calls', coalesce(SUM(who = 'search'), 0),
      'scanners', COUNT(DISTINCT CASE WHEN who = 'scanner' THEN ip END), 'scanner_calls', coalesce(SUM(who = 'scanner'), 0),
      'errors_5xx', coalesce(SUM(who <> 'ours' AND status >= 500), 0), 'tool_errors', coalesce(SUM(who <> 'ours' AND outcome = 'tool_error'), 0),
      'refused', coalesce(SUM(who <> 'ours' AND status = 429), 0), 'not_found', coalesce(SUM(who <> 'ours' AND status = 404), 0),
      'bytes_sent', coalesce(SUM(CASE WHEN who <> 'ours' THEN bytes END), 0), 'calls', COUNT(*)) FROM t) AS w,
    (SELECT json_group_array(json_object('via', via, 'calls', calls, 'mcp_calls', mcp_calls, 'files', files, 'addresses', addresses, 'bytes', bytes, 'tool_calls', tool_calls))
      FROM (SELECT via, COUNT(*) AS calls, coalesce(SUM(route = 'mcp'), 0) AS mcp_calls, coalesce(SUM(route = 'data'), 0) AS files,
        COUNT(DISTINCT ip) AS addresses, coalesce(SUM(CASE WHEN who <> 'ours' THEN bytes END), 0) AS bytes,
        coalesce(SUM(route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ('initialize', 'tools/list', 'ping', 'server/discover', 'batch')), 0) AS tool_calls
        FROM t WHERE who = 'ai' GROUP BY via ORDER BY calls DESC)) AS ai,
    (SELECT json_object('calls', COUNT(*), 'addresses', COUNT(DISTINCT ip)) FROM t WHERE who IN ('visitor', 'program', 'search', 'scanner') AND route = 'mcp') AS mcp_other,
    (SELECT json_group_array(json_object('reading', reading, 'changed', changed)) FROM t WHERE who <> 'ours' AND route = 'chart') AS q`, start, end);
  const parse = (j, empty) => { try { return JSON.parse(j) ?? empty; } catch { return empty; } };
  const w = parse(row && row.w, {}), ai = parse(row && row.ai, []), mcpOther = parse(row && row.mcp_other, null), q = parse(row && row.q, []);
  let asked = 0, changed = 0, refused = 0, noMeasure = 0;
  for (const x of q) {
    if (x.changed) { changed += 1; continue; }
    asked += 1;
    let r = null;
    try { r = JSON.parse(x.reading || "null"); } catch { r = null; }
    if (r && r.refused) { refused += 1; if (r.refused === "no measure") noMeasure += 1; }
  }
  return { from: start, to: end, ...w, ai_services: ai, mcp_other: mcpOther || { calls: 0, addresses: 0 },
    chart: { asked, misread: changed + noMeasure, changed_afterwards: changed, refused, no_measure: noMeasure } };
}

// Alerts, worked out from the log for the outside check (scripts/monitor.py), which opens a GitHub issue for each one
// that fires. Only the kind and a plain sentence go out (the /health/alerts route), never an address. Our own traffic
// is left out of every one, and so is the development site's (env dev).
// sourceMin: requests in an hour from one source. Ordinary downloads by AI services reach 600 to 12,000 an hour, so it is well above them.
export const ALERT_LIMITS = { errorsMin: 5, errorsTimes: 3, toolMin: 5, toolTimes: 3, sourceMin: 50000, sourceTimes: 10, aiShare: 0.5, tailMinutes: 30, creditUsd: 2, xbotMinutes: 30,
  xbotLast: 8, xbotNone: 5, xbotDays: 2 };
const USAGE_PAGE = "https://nemdata.gencost2050.au/admin/usage", X_PAGE = "https://nemdata.gencost2050.au/admin/x";
export async function alerts(env, now = Date.now(), L = ALERT_LIMITS) {
  const hour = iso(now - 3600e3), week = iso(now - 7 * 86400e3), end = iso(now);
  const t = `(${taggedFor(week, end)}) t`;
  const out = [];
  const perHour = (n) => (n || 0) / (7 * 24 - 1);
  const [e] = await all(env, `SELECT coalesce(SUM(ts >= ?1 AND status >= 500), 0) AS e1, coalesce(SUM(ts < ?1 AND status >= 500), 0) AS e7,
      coalesce(SUM(ts >= ?1 AND route = 'mcp' AND (outcome = 'tool_error' OR status >= 500)), 0) AS t1,
      coalesce(SUM(ts < ?1 AND route = 'mcp' AND (outcome = 'tool_error' OR status >= 500)), 0) AS t7
    FROM ${t} WHERE who <> 'ours' AND coalesce(env, '') <> 'dev'`, hour);
  if (e.e1 >= L.errorsMin && e.e1 > L.errorsTimes * perHour(e.e7) + 2)
    out.push({ kind: "errors", text: `Server errors (5xx) on the data site: ${e.e1} in the last hour, against about ${perHour(e.e7).toFixed(1)} an hour over the past week.`, page: USAGE_PAGE });
  if (e.t1 >= L.toolMin && e.t1 > L.toolTimes * perHour(e.t7) + 2)
    out.push({ kind: "tool_errors", text: `AI connection tool errors: ${e.t1} in the last hour, against about ${perHour(e.t7).toFixed(1)} an hour over the past week.`, page: USAGE_PAGE });
  // One source: a named AI service, or else a network and user agent together, so a sandbox spread over thousands of
  // addresses still counts as one.
  const src = await all(env, `SELECT coalesce(via, coalesce(network, '?') || ' · ' || coalesce(user_agent, '?')) AS source,
      coalesce(SUM(ts >= ?1), 0) AS h1, coalesce(SUM(ts < ?1), 0) AS h7 FROM ${t} WHERE who <> 'ours' GROUP BY source HAVING h1 >= ?2 ORDER BY h1 DESC LIMIT 5`, hour, L.sourceMin);
  const hot = src.find((s) => s.h1 > L.sourceTimes * Math.max(perHour(s.h7), 20));
  if (hot) out.push({ kind: "hot_source", text: `One source is far above its normal use: ${hot.h1.toLocaleString("en-AU")} requests in the last hour, against about ${Math.round(perHour(hot.h7))} an hour over the past week. The usage page names it.`, page: USAGE_PAGE });
  // Any uncaught error on the live site, ours included: in answering a request (the visitor got an error page) or in a
  // timer job. Each one is listed with its message on the usage page.
  const [x] = await all(env, "SELECT COUNT(*) AS n FROM requests WHERE ts >= ?1 AND outcome = 'exception' AND coalesce(env, '') <> 'dev'", hour);
  if (x && x.n > 0) out.push({ kind: "exceptions", text: `The data site's code failed ${x.n} time${x.n === 1 ? "" : "s"} in the last hour (an uncaught error, in answering a request or in a timer job). The usage page lists each one with its message.`, page: USAGE_PAGE });
  // Runs Cloudflare cut off for too much processing or memory (cutoff.js logs them), ours included: the live site's on the live
  // site, the development site's own on the development site. And on the live site, whether they are still being looked for: a run
  // of the timers is noted every 5 minutes.
  const dev = env.SITE_ENV === "dev" ? "dev" : "";
  const [c] = await all(env, `SELECT COUNT(*) AS n, coalesce(SUM(route = 'cron'), 0) AS timers, coalesce(SUM(error LIKE 'exceededMemory%'), 0) AS memory, group_concat(DISTINCT tool) AS tools
    FROM requests WHERE ts >= ?1 AND outcome = 'cut_off' AND coalesce(env, '') = ?2`, hour, dev);
  if (c && c.n > 0) {
    const what = c.memory === c.n ? "memory" : c.memory ? "processing or memory" : "processing", answers = c.n - c.timers;
    const parts = [answers ? `${answers} answer${answers === 1 ? "" : "s"}${c.tools ? ` (AI connection: ${c.tools.split(",").join(", ")})` : ""}` : "", c.timers ? `${c.timers} timer run${c.timers === 1 ? "" : "s"}` : ""].filter(Boolean).join(" and ");
    out.push({ kind: "cut_off", text: `Cloudflare cut off ${parts} on the data site in the last hour, for using too much ${what}. Whoever asked got an error. The usage page lists each one.`, page: USAGE_PAGE });
  } else if (!dev) {
    const [s] = await all(env, "SELECT value FROM settings WHERE key = 'tail_seen'");
    if (s && now - Date.parse(s.value) > L.tailMinutes * 60e3)
      out.push({ kind: "cut_off", text: `Nothing has been heard for ${Math.round((now - Date.parse(s.value)) / 60e3)} minutes from the watch for runs Cloudflare cuts off (it runs on the development site, nemdata-dev), which hears from the live site's timers every 5 minutes. Either the timers have stopped or the watch has.`, page: USAGE_PAGE });
  }
  const month = new Date(now + 10 * 3600e3).toISOString().slice(0, 7);
  let usd = 0;
  try { const s = await all(env, "SELECT usd FROM ai_spend WHERE month = ?1", month); usd = s.length ? Number(s[0].usd || 0) : 0; } catch { usd = 0; }
  const cap = capUsd(now);
  if (usd >= cap * L.aiShare) out.push({ kind: "ai_spend", text: `The AI spending on charts and the X account has passed half this month's cap: US$${usd.toFixed(2)} of US$${cap}.`, page: USAGE_PAGE });
  if (dev) return out;
  // The credit other makers' models are paid from (budget.js counts it down), and whether the X account is still being read: it
  // looks every two minutes while it's connected and not paused, and a run that can't reach X sends its own email (xbot.js).
  // Or whether, for most of the newest questions that needed a reply, it had none it trusts: nothing written, or the line that says so.
  const [k] = await all(env, "SELECT value FROM settings WHERE key = 'ai_credit'");
  if (k && Number(k.value) < L.creditUsd) out.push({ kind: "ai_credit", text: `The prepaid credit for the X bot's AI is down to about US$${Math.max(0, Number(k.value)).toFixed(2)}, by our own count. At nought the bot stops answering. Add credit in Cloudflare: AI Gateway, Credits.`, page: X_PAGE });
  try {
    const rows = Object.fromEntries((await all(env, "SELECT key, at FROM xbot_state WHERE key IN ('tokens', 'paused', 'read', 'misses')")).map((r) => [r.key, Number(r.at)]));
    const seen = Math.max(rows.read || 0, rows.misses || 0, rows.tokens || 0);
    if (rows.tokens && !rows.paused && seen && now - seen > L.xbotMinutes * 60e3) out.push({ kind: "x_bot", text: `The X bot hasn't looked for questions for ${Math.round((now - seen) / 60e3)} minutes. It should every two minutes, so its timer has stopped.`, page: X_PAGE });
    else if (rows.tokens && !rows.paused) {
      const [b] = await all(env, `SELECT COUNT(*) AS n, coalesce(SUM(none), 0) AS none FROM (SELECT reply IS NULL OR reply IN (?2, ?4) AS none FROM xbot_posts
        WHERE posted >= ?1 AND status IN ('draft', 'failed', 'queued', 'sending', 'sent', 'unsure', 'skipped') ORDER BY length(id) DESC, id DESC LIMIT ?3)`, iso(now - L.xbotDays * 864e5), UNSURE, L.xbotLast, UNSURE_HELD);
      if (b.none >= L.xbotNone) out.push({ kind: "x_bot", text: `The X bot couldn't write a reply it trusts to ${b.none} of the last ${b.n} questions. Its page has the ones waiting.`, page: X_PAGE });
    }
  } catch { /* the account was never connected: no table yet */ }
  return out;
}
