// The development sites, dev.gencost2050.au and nemdata-dev.gencost2050.au: the same code as production, deployed
// from the dev branch by Workers Builds with `wrangler deploy --env dev` (wrangler.jsonc, env.dev, which sets
// SITE_ENV to "dev"). They are open but hidden: every page says "Development version: not checked yet" across the
// top, every answer carries a noindex header, and robots.txt turns every crawler away. They never collect data or
// start work: no timers, and the bucket can't be written. Production (no SITE_ENV) never takes these paths.

export const BANNER = "Development version: not checked yet";
export const isDev = (env) => !!env && env.SITE_ENV === "dev";

const NOINDEX = "noindex, nofollow";

export function devRobots() {
  return new Response("User-agent: *\nDisallow: /\n", {
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": NOINDEX },
  });
}

// Every answer gets the noindex header; a page also gets the banner as the first thing in its body.
export function markDev(res) {
  const headers = new Headers(res.headers);
  headers.set("X-Robots-Tag", NOINDEX);
  const html = (headers.get("Content-Type") || "").includes("text/html") && res.body;
  if (html) headers.delete("Content-Length");
  const out = new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  if (!html || typeof HTMLRewriter === "undefined") return out;
  return new HTMLRewriter()
    .on("body", { element(e) { e.prepend(`<p class="devbanner" role="note">${BANNER}</p>`, { html: true }); } })
    .transform(out);
}

// The production bucket, read-only, with the development bucket in front of it: a file built into nemdata-site-dev
// (a change to how figures are worked out, before the audit passes) is read first; everything else comes from
// production. Every way of writing throws, so development can never change what production serves.
// generation.json is the exception: when both buckets have one, the development site's is the two together, so it moves
// on when either does (a production update as well as a development build), and edge copies are never stale.
export function devBucket(prod, dev) {
  const refuse = async () => { throw new Error("The development site never writes to the bucket."); };
  return {
    async get(key, options) {
      if (key === "generation.json" && dev) {
        const [d, p] = await Promise.all([dev.get(key), prod.get(key)]);
        if (d && p) {
          let a = {}, b = {};
          try { a = JSON.parse(await d.text()); } catch { a = {}; }
          try { b = JSON.parse(await p.text()); } catch { b = {}; }
          const text = JSON.stringify({ ...b, generation: `${b.generation || "0"}+dev.${a.generation || "0"}`,
            note: "The development site's data generation: production's, then the development bucket's." }) + "\n";
          return { text: async () => text, json: async () => JSON.parse(text), body: new Response(text).body, size: text.length,
            httpEtag: `"gen-${text.length}-${(b.generation || "0")}-${a.generation || "0"}"`.replace(/[^\w"+.-]/g, ""),
            writeHttpMetadata(h) { (h.set ? h.set.bind(h) : (k, v) => { h[k] = v; })("Content-Type", "application/json; charset=utf-8"); } };
        }
        return d || p;
      }
      if (dev) { const o = await dev.get(key, options); if (o) return o; }
      return prod.get(key, options);
    },
    async head(key) {
      if (dev) { const o = await dev.head(key); if (o) return o; }
      return prod.head(key);
    },
    list: (options) => prod.list(options),
    put: refuse, delete: refuse, createMultipartUpload: refuse, resumeMultipartUpload: refuse,
  };
}
