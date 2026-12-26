// The bot's own tools (OWN_TOOLS in bot.js, and calculate), offered beside the server's on the development site's MCP server only, for a
// writer that works through MCP to have what the others have. Production's list doesn't have them.
import { CALCULATE, OWN_TOOLS, sums } from "./bot.js";
import { runTool } from "./mcp.js";

const MORE = new Map([...[...OWN_TOOLS].map(([name, t]) => [name, t.tool.function]), ["calculate", CALCULATE.function]]);
const TITLES = { about_the_market: "How the market works", calculate: "A sum on the tools' numbers", right_now: "The newest figures", trading_day_prices: "A trading day's prices", fleet_capacity_factor: "A fleet's capacity factor", draw_chart: "Draw a chart", chart_stats: "Draw a chart of interval_stats", draw_table: "Draw a table" };
const answered = (body, isError = false) => ({ content: [{ type: "text", text: JSON.stringify(body) }], isError });

export const EXTRA = {
  has: (name) => MORE.has(name),
  list: () => [...MORE].map(([name, f]) => ({ name, title: TITLES[name] || name, description: f.description, inputSchema: f.parameters, annotations: { readOnlyHint: true, openWorldHint: false } })),
  // As the bot runs it, but for a picture, which stays here: what goes back says it was drawn, and what it shows.
  async run(env, name, args, now, ctx) {
    if (name === "calculate") { const r = sums(args); return answered(r, !!r.error); }
    const { chart, ...rest } = await OWN_TOOLS.get(name).run(args, (n, a) => runTool(env, n, a, now, ctx), now);
    return answered(rest, !!rest.error);
  },
};
