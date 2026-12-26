// The daily usage email: what the private usage page (src/admin.js) shows for yesterday, with the day before beside it, sent at 6 am
// NEM time through the same sender and to the same address as the alerts (src/alertmail.js). Counts, pages, tools and the questions
// typed into Make a chart; never a visitor's address. Our own tests and checks are left out, as on the page.
import { deliver } from "./alertmail.js";
import { capUsd } from "./budget.js";
import { TAGGED, summary } from "./sources.js";

export const USAGE_CRON = "0 20 * * *";  // wrangler.jsonc "triggers": 6 am NEM time, in UTC
const NEM = 10 * 3600e3, DAY = 24 * 3600e3;
const NOT_CALLS = "('initialize', 'tools/list', 'ping', 'server/discover', 'batch')";

const num = (v) => Number(v || 0).toLocaleString("en-AU");
const many = (n, one, more = `${one}s`) => `${num(n)} ${Number(n) === 1 ? one : more}`;
const dayName = (ms) => new Date(ms + NEM).toLocaleDateString("en-AU", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short" }).replace(",", "");
const line = (v, n) => String(v == null ? "" : v).replace(/\s+/g, " ").trim().slice(0, n);
const parse = (j) => { try { return JSON.parse(j) || []; } catch { return []; } };
const site = (u) => { try { const h = new URL(u).hostname.replace(/^www\./, ""); return h === "t.co" || h === "x.com" ? "X" : h; } catch { return line(u, 40); } };

// The day's lists, each from the same tagged rows as the usage page.
async function lists(env, start, end) {
  const arr = (cols, from) => `(SELECT json_group_array(json_object(${cols.map((c) => `'${c}', ${c}`).join(", ")})) FROM (${from}))`;
  const row = await env.LOG.prepare(`WITH t AS MATERIALIZED (${TAGGED}) SELECT
    ${arr(["path", "n"], "SELECT path, COUNT(*) AS n FROM t WHERE who = 'visitor' AND route = 'page' AND status < 400 GROUP BY path ORDER BY n DESC, path LIMIT 10")} AS pages,
    ${arr(["referrer", "n"], `SELECT referrer, COUNT(DISTINCT ip) AS n FROM t WHERE who = 'visitor' AND route = 'page' AND referrer IS NOT NULL
      AND referrer NOT LIKE 'https://gencost2050.au%' AND referrer NOT LIKE 'https://nemdata.gencost2050.au%' GROUP BY referrer ORDER BY n DESC LIMIT 40`)} AS came,
    ${arr(["via", "n"], `SELECT coalesce(replace(via, 'via ', ''), 'not named') AS via, COUNT(*) AS n FROM t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS} GROUP BY 1 ORDER BY n DESC LIMIT 8`)} AS agents,
    ${arr(["tool", "n"], `SELECT tool, COUNT(*) AS n FROM t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS} GROUP BY 1 ORDER BY n DESC, tool LIMIT 10`)} AS tools,
    ${arr(["question"], "SELECT question FROM t WHERE who <> 'ours' AND route = 'chart' AND changed = 0 ORDER BY ts LIMIT 40")} AS questions,
    ${arr(["tool", "n"], "SELECT coalesce(tool, path) AS tool, COUNT(*) AS n FROM t WHERE who <> 'ours' AND outcome = 'tool_error' GROUP BY 1 ORDER BY n DESC, tool LIMIT 6")} AS unanswered,
    ${arr(["what", "n"], "SELECT coalesce(tool, path) || ' (' || status || ')' AS what, COUNT(*) AS n FROM t WHERE who <> 'ours' AND (status >= 500 OR status = 429) GROUP BY 1 ORDER BY n DESC, what LIMIT 6")} AS wrong`)
    .bind(start, end).first();
  return Object.fromEntries(Object.entries(row || {}).map(([k, v]) => [k, parse(v)]));
}

// Every MCP tool call that isn't ours, in [start, end).
const toolCalls = (env, start, end) => env.LOG.prepare(`SELECT COUNT(*) AS n FROM (${TAGGED}) t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS}`).bind(start, end).first("n");
const listed = (rows, name) => rows.map((r) => `${name(r)} ${num(r.n)}`).join(", ");

// What the X account did in [start, end): posts read, replies sent, and drafts waiting now. Null where it was never connected.
async function onX(env, start, end) {
  try {
    const row = await env.LOG.prepare("SELECT coalesce(SUM(at >= ?1 AND at < ?2 AND status IN ('sent', 'draft', 'failed', 'unsure', 'skipped', 'queued', 'sending')), 0) AS asked, coalesce(SUM(at >= ?1 AND at < ?2 AND status = 'sent'), 0) AS sent, coalesce(SUM(status IN ('draft', 'failed', 'unsure')), 0) AS waiting FROM xbot_posts").bind(start, end).first();
    return row || null;
  } catch { return null; }
}

// The email: { subject, text }. d and b are summary() for the day and the day before, each with its tool calls as .tools; l is lists() for the day; x is onX().
export function usageMail({ from, d, b, l, x, spend, credit, now = from + DAY }) {
  const wrong = d.errors_5xx + d.refused, came = {};
  for (const r of l.came || []) came[site(r.referrer)] = (came[site(r.referrer)] || 0) + r.n;
  const cameRows = Object.entries(came).map(([k, n]) => ({ k, n })).sort((p, q) => q.n - p.n).slice(0, 8);
  const blocks = [
    [`${dayName(from)}, midnight to midnight. The day before is in brackets.`],
    ["PEOPLE", `${many(d.visitors, "visitor")}, ${many(d.visitor_pages, "page")} (${num(b.visitors)} and ${num(b.visitor_pages)})`,
      cameRows.length ? `Came from: ${listed(cameRows, (r) => r.k)}` : "", (l.pages || []).length ? `Pages: ${listed(l.pages, (r) => r.path)}` : ""],
    ["AI AGENTS (MCP SERVER)", `${many(d.tools, "tool call")} (${num(b.tools)})`,
      d.tools ? `From: ${listed(l.agents, (r) => r.via)}` : "", d.tools ? `Tools: ${listed(l.tools, (r) => line(r.tool, 40))}` : "",
      d.tool_errors ? `Couldn't answer: ${num(d.tool_errors)} (${listed(l.unanswered || [], (r) => line(r.tool, 40))}). The agent was told why, and usually asks again.` : ""],
    ["MAKE A CHART", `${many(d.chart.asked, "question")} typed (${num(b.chart.asked)})`, ...(l.questions || []).map((q) => `- ${line(q.question, 200)}`)],
    ...(x ? [["X BOT", `${many(x.asked, "question")}, ${num(x.sent)} answered; ${num(x.waiting)} waiting for you now`]] : []),
    ["PROBLEMS", wrong ? `${many(d.errors_5xx, "server error")}, ${num(d.refused)} turned away for too many requests` : "None",
      wrong ? listed(l.wrong || [], (r) => line(r.what, 80)) : ""],
    ["COST", `AI for charts and the X bot this month: US$${Number(spend || 0).toFixed(2)} of US$${capUsd(now)}`, credit == null ? "" : `Prepaid AI credit left: about US$${Math.max(0, Number(credit)).toFixed(2)}`],
    ["Everything: https://nemdata.gencost2050.au/admin/usage"],
  ];
  return { subject: `Usage, ${dayName(from)}: ${many(d.visitors, "visitor")}, ${many(d.tools, "AI tool call")}, ${wrong ? many(wrong, "problem") : "no problems"}`,
    text: blocks.map((k) => k.filter(Boolean).join("\n")).join("\n\n") + "\n" };
}

// One email, for the NEM day before now. Returns what became of it, or null when there is no log.
export async function dailyUsage(env, now = Date.now(), { dev = false, test = false } = {}) {
  if (!env.LOG) return null;
  const to = Date.parse(`${new Date(now + NEM).toISOString().slice(0, 10)}T00:00:00Z`) - NEM, from = to - DAY, iso = (ms) => new Date(ms).toISOString();
  const [d, b] = [await summary(env, iso(from), iso(to)), await summary(env, iso(from - DAY), iso(from))], l = await lists(env, iso(from), iso(to));
  d.tools = await toolCalls(env, iso(from), iso(to)); b.tools = await toolCalls(env, iso(from - DAY), iso(from));
  let spend = 0;
  try { spend = await env.LOG.prepare("SELECT usd FROM ai_spend WHERE month = ?1").bind(new Date(now + NEM).toISOString().slice(0, 7)).first("usd"); } catch { /* no table yet */ }
  const mail = usageMail({ from, now, d, b, l, x: await onX(env, from, to), spend, credit: await env.LOG.prepare("SELECT value FROM settings WHERE key = 'ai_credit'").first("value") });
  if (test) mail.subject = `TEST: ${mail.subject}`;
  const [status, body] = await deliver(env, { state: test ? "test" : "sent", kind: "daily_usage", mail }, { dev, now });
  return { status, ...body };
}
