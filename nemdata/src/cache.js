// What the Worker keeps, shared by the data route (src/index.js) and the MCP server (src/mcp.js).
//
// Edge copies of data files, keyed by the path, EDGE_VERSION and the data generation: generation.json, which
// each build writes as soon as its files are in (scripts/display/build.py site_bucket), so a rebuild or correction
// of past data is never served from an old copy. A few small index files are kept in the Worker's memory for a
// minute under the generation (remembered), so most requests don't wait on the bucket for them and a new
// generation reads them afresh. How stale the generation itself can be: see generation() below.

// Raising this drops every edge copy at once, for a change in how files are kept rather than in the data.
export const EDGE_VERSION = 3;

// Today's date in NEM time (AEST, no daylight saving), as YYYY-MM-DD.
export const nemDate = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 10);

// The month a file's name dates it to (YYYY-MM), or null for files that aren't dated.
export function fileMonth(key) {
  const m = /(?:^|\/)(\d{4}-\d{2})(?:-\d{2})?\.(?:json|csv)$/.exec(key);
  return m ? m[1] : null;
}

// Cache-Control for browsers and for the edge copy. A dated file is finished once its month ended more
// than 35 days ago; until then it can still be rebuilt (early figures, the monthly archive, the bid
// build's last two months). A finished file stays at the edge for an hour, keyed by the generation, so a rebuild
// shows at once at the edge. Browsers keep any file five minutes and then ask again (a 304 when it hasn't changed),
// so a correction reaches a returning visitor within five minutes.
export function cachePolicy(key, now = Date.now()) {
  if (key.startsWith("live/")) return null;
  const month = fileMonth(key);
  if (month) {
    const end = new Date(`${month}-01T00:00:00Z`);
    end.setUTCMonth(end.getUTCMonth() + 1);
    const finished = Date.parse(`${nemDate(now)}T00:00:00Z`) - end.getTime() > 35 * 864e5;
    if (finished) return { browser: "public, max-age=300", edge: "public, max-age=3600" };
  }
  return { browser: "public, max-age=300", edge: "public, max-age=300" };
}

const memory = new Map();
// A value kept in this Worker's memory for `ms`, loaded with `load` when missing or older.
export async function remembered(key, ms, load, now = Date.now()) {
  const m = memory.get(key);
  if (m && now - m.at < ms) return m.value;
  const value = await shared(key, load);
  if (memory.size > 256) memory.clear();  // entries under earlier generations would otherwise pile up
  memory.set(key, { at: now, value });
  return value;
}
export function forget() { memory.clear(); loading.clear(); }

// One read per key at a time in this instance: when many requests arrive at once on a fresh Worker, the first reads
// and the rest wait for what it gets, so a burst costs one read, not one each. The others wait on timers of their own
// and then pick the result up from the read's own note: Workers can't safely await a promise made by another request (it can
// be cancelled as never able to finish). If that read fails, or takes longer than waitMs, each reads for itself.
// Nothing is kept here once they have it: a file read can be megabytes, and a Worker has 128 MB for everything.
const loading = new Map();
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
export async function shared(key, load, waitMs = 2500) {
  const t = loading.get(key);
  if (t) {
    const until = Date.now() + waitMs;
    while (!t.over && Date.now() < until) await pause(5);
    if (t.over && t.got) return t.value;
  }
  const mine = { over: false, got: false, value: undefined };
  loading.set(key, mine);
  try {
    mine.value = await load();
    mine.got = true;
    return mine.value;
  } finally {
    mine.over = true;
    if (loading.get(key) === mine) loading.delete(key);
  }
}

// The data generation (generation.json): kept 55 seconds at the edge, which every Worker instance in a data centre
// shares, so a new instance doesn't wait on the bucket (on the far side of the world from some visitors) before it
// can look up a kept answer, and 5 seconds in this instance's memory. So a new generation shows everywhere within
// 60 seconds of a build writing it, at the most (and browsers keep files five minutes). The edge copy carries a
// Cache-Tag so a build could purge it everywhere (build.py purge_generation); that is switched off, with no purge token
// set. "0" before any build has written one.
// Edge copies are keyed by the site's own address, so the development site (same zone) never shares one with production.
export const PROD_ORIGIN = "https://nemdata.gencost2050.au", DEV_ORIGIN = "https://nemdata-dev.gencost2050.au";
export const edgeOrigin = (env) => (env && env.SITE_ENV === "dev" ? DEV_ORIGIN : PROD_ORIGIN);
export const generationEdge = (env) => `${edgeOrigin(env)}/data/generation.json?edge=generation`;
export const GENERATION_EDGE = generationEdge({});
export const GENERATION_TAG = "nemdata-generation";
export const GENERATION_MEMORY_MS = 5e3, GENERATION_EDGE_S = 55;
export async function generation(env, now = Date.now()) {
  if (!env.SITE) return "0";
  return remembered("generation.json", GENERATION_MEMORY_MS, async () => {
    const edge = typeof caches !== "undefined" ? caches.default : null;
    if (edge) {
      const hit = await edge.match(generationEdge(env));
      if (hit) return hit.text();
    }
    const o = await env.SITE.get("generation.json");
    let g = "0";
    if (o) { try { g = String(JSON.parse(await o.text()).generation || "0"); } catch { g = "0"; } }
    if (edge) await edge.put(generationEdge(env), new Response(g, { headers: { "Cache-Control": `public, max-age=${GENERATION_EDGE_S}`, "Cache-Tag": GENERATION_TAG } }));
    return g;
  }, now);
}

export const edgeKey = (origin, key, gen) => `${origin}/data/${key}?edge=${EDGE_VERSION}-${encodeURIComponent(gen)}`;
