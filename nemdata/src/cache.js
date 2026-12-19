// What the Worker keeps, shared by the data route (src/index.js) and the MCP server (src/mcp.js).
//
// Edge copies of data files, keyed by the path, EDGE_VERSION and the data generation: generation.json, which
// each build writes after it writes anything (scripts/display/build.py site_bucket), so a rebuild or correction
// of past data is never served from an old copy. The generation itself, and a few small index files, are kept
// in the Worker's memory for a minute (remembered), so most requests don't wait on the bucket for them.

// Raising this drops every edge copy at once, for a change in how files are kept rather than in the data.
export const EDGE_VERSION = 2;

// Today's date in NEM time (AEST, no daylight saving), as YYYY-MM-DD.
export const nemDate = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 10);

// The month a file's name dates it to (YYYY-MM), or null for files that aren't dated.
export function fileMonth(key) {
  const m = /(?:^|\/)(\d{4}-\d{2})(?:-\d{2})?\.(?:json|csv)$/.exec(key);
  return m ? m[1] : null;
}

// Cache-Control for browsers and for the edge copy. A dated file is finished once its month ended more
// than 35 days ago; until then it can still be rebuilt (early figures, the monthly archive, the bid
// build's last two months). A finished file stays at the edge for an hour, browsers a week; the generation in
// the edge key means a rebuild shows at once at the edge.
export function cachePolicy(key, now = Date.now()) {
  if (key.startsWith("live/")) return null;
  const month = fileMonth(key);
  if (month) {
    const end = new Date(`${month}-01T00:00:00Z`);
    end.setUTCMonth(end.getUTCMonth() + 1);
    const finished = Date.parse(`${nemDate(now)}T00:00:00Z`) - end.getTime() > 35 * 864e5;
    if (finished) return { browser: "public, max-age=604800", edge: "public, max-age=3600" };
  }
  return { browser: "public, max-age=300", edge: "public, max-age=300" };
}

const memory = new Map();
// A value kept in this Worker's memory for `ms`, loaded with `load` when missing or older.
export async function remembered(key, ms, load, now = Date.now()) {
  const m = memory.get(key);
  if (m && now - m.at < ms) return m.value;
  const value = await load();
  memory.set(key, { at: now, value });
  return value;
}
export function forget() { memory.clear(); }

// The data generation (generation.json), kept a minute; "0" before any build has written one.
export async function generation(env, now = Date.now()) {
  if (!env.SITE) return "0";
  return remembered("generation.json", 60e3, async () => {
    const o = await env.SITE.get("generation.json");
    if (!o) return "0";
    try { return String(JSON.parse(await o.text()).generation || "0"); } catch { return "0"; }
  }, now);
}

export const edgeKey = (origin, key, gen) => `${origin}/data/${key}?edge=${EDGE_VERSION}-${encodeURIComponent(gen)}`;
