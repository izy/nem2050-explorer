// The hourly usage email: what the private usage page (src/admin.js) shows for the hour just gone, with the day so far beside
// it, sent on the hour from 6 am to 10 pm NEM time until HOURLY_UNTIL, through the same sender and to the same address as the
// alerts (src/alertmail.js). The 6 am one covers the night since 10 pm. Counts, pages, tools and the questions typed into Make a
// chart; never a visitor's address. Our own tests and checks are left out, as on the page.
import { deliver } from "./alertmail.js";
import { CAP_USD } from "./budget.js";
import { TAGGED, summary } from "./sources.js";

export const HOURLY_CRON = "0 0-12,20-23 * * *";  // wrangler.jsonc "triggers": 6 am to 10 pm NEM time, in UTC
export const HOURLY_UNTIL = "2026-12-29T12:00:00Z";  // the last one: 10 pm, Tuesday 29 December 2026
const HOUR = 3600e3, NEM = 10 * HOUR;
const NOT_CALLS = "('initialize', 'tools/list', 'ping', 'server/discover', 'batch')";

const num = (v) => Number(v || 0).toLocaleString("en-AU");
const many = (n, one, more = `${one}s`) => `${num(n)} ${Number(n) === 1 ? one : more}`;
const clock = (ms) => { const h = new Date(ms + NEM).getUTCHours(); return `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`; };
const dayName = (ms) => new Date(ms + NEM).toLocaleDateString("en-AU", { timeZone: "UTC", weekday: "short", day: "numeric", month: "short" }).replace(",", "");
const line = (v, n) => String(v == null ? "" : v).replace(/\s+/g, " ").trim().slice(0, n);
const parse = (j) => { try { return JSON.parse(j) || []; } catch { return []; } };
const site = (u) => { try { const h = new URL(u).hostname.replace(/^www\./, ""); return h === "t.co" || h === "x.com" ? "X" : h; } catch { return line(u, 40); } };

// The hour's lists, each from the same tagged rows as the usage page.
async function lists(env, start, end) {
  const arr = (cols, from) => `(SELECT json_group_array(json_object(${cols.map((c) => `'${c}', ${c}`).join(", ")})) FROM (${from}))`;
  const row = await env.LOG.prepare(`WITH t AS MATERIALIZED (${TAGGED}) SELECT
    ${arr(["path", "n"], "SELECT path, COUNT(*) AS n FROM t WHERE who = 'visitor' AND route = 'page' AND status < 400 GROUP BY path ORDER BY n DESC, path LIMIT 6")} AS pages,
    ${arr(["referrer", "n"], `SELECT referrer, COUNT(DISTINCT ip) AS n FROM t WHERE who = 'visitor' AND route = 'page' AND referrer IS NOT NULL
      AND referrer NOT LIKE 'https://gencost2050.au%' AND referrer NOT LIKE 'https://nemdata.gencost2050.au%' GROUP BY referrer ORDER BY n DESC LIMIT 40`)} AS came,
    ${arr(["via", "n"], `SELECT coalesce(replace(via, 'via ', ''), 'not named') AS via, COUNT(*) AS n FROM t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS} GROUP BY 1 ORDER BY n DESC LIMIT 8`)} AS agents,
    ${arr(["tool", "n"], `SELECT tool, COUNT(*) AS n FROM t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS} GROUP BY 1 ORDER BY n DESC, tool LIMIT 6`)} AS tools,
    ${arr(["question"], "SELECT question FROM t WHERE who <> 'ours' AND route = 'chart' AND changed = 0 ORDER BY ts LIMIT 25")} AS questions,
    ${arr(["tool", "n"], "SELECT coalesce(tool, path) AS tool, COUNT(*) AS n FROM t WHERE who <> 'ours' AND outcome = 'tool_error' GROUP BY 1 ORDER BY n DESC, tool LIMIT 6")} AS unanswered,
    ${arr(["what", "n"], "SELECT coalesce(tool, path) || ' (' || status || ')' AS what, COUNT(*) AS n FROM t WHERE who <> 'ours' AND (status >= 500 OR status = 429) GROUP BY 1 ORDER BY n DESC, what LIMIT 6")} AS wrong`)
    .bind(start, end).first();
  return Object.fromEntries(Object.entries(row || {}).map(([k, v]) => [k, parse(v)]));
}

// Every MCP tool call that isn't ours, in [start, end).
const toolCalls = (env, start, end) => env.LOG.prepare(`SELECT COUNT(*) AS n FROM (${TAGGED}) t WHERE who <> 'ours' AND route = 'mcp' AND tool IS NOT NULL AND tool NOT IN ${NOT_CALLS}`).bind(start, end).first("n");
const listed = (rows, name) => rows.map((r) => `${name(r)} ${num(r.n)}`).join(", ");

// The email: { subject, text }. h and d are summary() for the hour and for the day so far, with the day's tool calls as d.tools; l is lists() for the hour.
export function hourlyMail({ from, to, h, d, l, spend, last }) {
  const tools = (l.agents || []).reduce((n, r) => n + r.n, 0), wrong = h.errors_5xx + h.refused;
  const came = {};
  for (const r of l.came || []) came[site(r.referrer)] = (came[site(r.referrer)] || 0) + r.n;
  const cameRows = Object.entries(came).map(([k, n]) => ({ k, n })).sort((a, b) => b.n - a.n).slice(0, 6);
  const blocks = [
    [`${clock(from)} to ${clock(to)}, ${dayName(to)}. Today so far is in brackets.`],
    ["PEOPLE", `${many(h.visitors, "visitor")}, ${many(h.visitor_pages, "page")} (${num(d.visitors)} and ${num(d.visitor_pages)})`,
      cameRows.length ? `Came from: ${listed(cameRows, (r) => r.k)}` : "", (l.pages || []).length ? `Pages: ${listed(l.pages, (r) => r.path)}` : ""],
    ["AI AGENTS (MCP SERVER)", `${many(tools, "tool call")} (${num(d.tools)})`,
      tools ? `From: ${listed(l.agents, (r) => r.via)}` : "", tools ? `Tools: ${listed(l.tools, (r) => line(r.tool, 40))}` : "",
      h.tool_errors ? `Couldn't answer: ${num(h.tool_errors)} (${listed(l.unanswered || [], (r) => line(r.tool, 40))}). The agent was told why, and usually asks again.` : ""],
    ["MAKE A CHART", `${many(h.chart.asked, "question")} typed (${num(d.chart.asked)})`, ...(l.questions || []).map((q) => `- ${line(q.question, 200)}`)],
    ["PROBLEMS", wrong ? `${many(h.errors_5xx, "server error")}, ${num(h.refused)} turned away for too many requests` : "None",
      wrong ? listed(l.wrong || [], (r) => line(r.what, 80)) : ""],
    ["COST", `Make a chart's AI this month: US$${Number(spend || 0).toFixed(2)} of US$${CAP_USD}`],
    ["Everything: https://nemdata.gencost2050.au/admin/usage", last ? "This is the last hourly email." : ""],
  ];
  return { subject: `Usage to ${clock(to)}: ${many(h.visitors, "visitor")}, ${many(tools, "AI tool call")}, ${wrong ? many(wrong, "problem") : "no problems"}`,
    text: blocks.map((b) => b.filter(Boolean).join("\n")).join("\n\n") + "\n" };
}

// One email, for the hour ending at now (rounded down to the hour, except in a test). Returns what became of it, or null when none was due.
export async function hourly(env, now = Date.now(), { dev = false, test = false } = {}) {
  if (!env.LOG || (!test && now > Date.parse(HOURLY_UNTIL) + HOUR / 2)) return null;
  const to = Math.floor(now / HOUR) * HOUR, nem = new Date(to + NEM);
  const from = to - (nem.getUTCHours() === 6 ? 8 : 1) * HOUR;
  const midnight = Date.parse(`${new Date(to - 1 + NEM).toISOString().slice(0, 10)}T00:00:00Z`) - NEM;
  const iso = (ms) => new Date(ms).toISOString();
  const h = await summary(env, iso(from), iso(to)), d = await summary(env, iso(midnight), iso(to)), l = await lists(env, iso(from), iso(to));
  d.tools = await toolCalls(env, iso(midnight), iso(to));
  let spend = 0;
  try { spend = await env.LOG.prepare("SELECT usd FROM ai_spend WHERE month = ?1").bind(nem.toISOString().slice(0, 7)).first("usd"); } catch { /* no table yet */ }
  const mail = hourlyMail({ from, to, h, d, l, spend, last: to >= Date.parse(HOURLY_UNTIL) });
  if (test) mail.subject = `TEST: ${mail.subject}`;
  const [status, body] = await deliver(env, { state: test ? "test" : "sent", kind: "hourly_usage", mail }, { dev, now });
  return { status, ...body };
}
