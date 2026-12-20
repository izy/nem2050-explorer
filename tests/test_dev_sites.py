"""The development sites (dev.gencost2050.au and nemdata-dev.gencost2050.au): the dev environments in both
wrangler.jsonc files, and the code that keeps development hidden and harmless (nemdata/src/dev.js): a banner and
noindex on every answer, robots.txt turning crawlers away, no timers, no private pages, a bucket it can't write,
its own rate-limit counts and usage dataset, and log rows tagged "dev". Production takes none of these paths.

Run with: python3 -m unittest discover -s tests
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def jsonc(path):
    return json.loads(re.sub(r"^\s*//.*$", "", path.read_text(encoding="utf-8"), flags=re.M))


class Configs(unittest.TestCase):
    def test_the_data_site_dev_environment(self):
        cfg = jsonc(ROOT / "nemdata" / "wrangler.jsonc")
        dev = cfg["env"]["dev"]
        self.assertEqual(dev["routes"], [{"pattern": "nemdata-dev.gencost2050.au", "custom_domain": True}])
        self.assertEqual(dev["vars"], {"SITE_ENV": "dev"})
        self.assertEqual(dev["triggers"], {"crons": []}, "no timers: development never collects data")
        self.assertEqual(dev["r2_buckets"], [{"binding": "SITE", "bucket_name": "nemdata-site"}, {"binding": "SITE_DEV", "bucket_name": "nemdata-site-dev"}])
        self.assertEqual(dev["d1_databases"], cfg["d1_databases"], "the same private log, so AI calls count under the same cap")
        self.assertEqual(dev["analytics_engine_datasets"], [{"binding": "USAGE", "dataset": "nemdata_requests_dev"}])
        self.assertEqual(dev["ai"], {"binding": "AI"})
        prod = {r["name"]: r for r in cfg["ratelimits"]}
        mine = {r["name"]: r for r in dev["ratelimits"]}
        self.assertEqual(set(mine), set(prod))
        for name, r in mine.items():
            self.assertEqual(r["simple"], prod[name]["simple"], name)
            self.assertNotEqual(r["namespace_id"], prod[name]["namespace_id"], f"{name}: its own counts")
        self.assertNotIn("vars", cfg, "production has no SITE_ENV")

    def test_the_2050_site_dev_environment(self):
        cfg = jsonc(ROOT / "wrangler.jsonc")
        dev = cfg["env"]["dev"]
        self.assertEqual(dev["routes"], [{"pattern": "dev.gencost2050.au", "custom_domain": True}])
        self.assertEqual(dev["vars"], {"SITE_ENV": "dev"})
        self.assertEqual(dev["triggers"], {"crons": []}, "no timers: development never starts workflows")
        self.assertIs(dev["assets"]["run_worker_first"], True, "every request gets the banner and noindex")
        self.assertEqual(dev["assets"]["directory"], "./site")
        self.assertNotIn("vars", cfg)


HARNESS = r"""
import nemdata from "%(nemdata)s";
import site from "%(site)s";
import { devBucket, markDev, devRobots, BANNER } from "%(dev)s";

const obj = (text, where) => ({ where, text: async () => text, body: text, httpMetadata: {}, etag: "e1", httpEtag: '"e1"', size: text.length,
  writeHttpMetadata(h) { h.set("Content-Type", "application/json"); } });
const bucket = (files, where) => ({
  reads: [], writes: [],
  async get(k) { this.reads.push(k); return files[k] ? obj(files[k], where) : null; },
  async head(k) { return files[k] ? obj(files[k], where) : null; },
  async put(k) { this.writes.push(k); }, async delete(k) { this.writes.push(k); },
  async list() { return { objects: Object.keys(files).map((key) => ({ key })) }; },
});

// The bucket wrapper: development's own file first, production's otherwise; writing throws.
const prod = bucket({ "a.json": "{\"from\":\"prod\"}", "b.json": "{\"b\":1}" }, "prod");
const devb = bucket({ "a.json": "{\"from\":\"dev\"}" }, "dev");
const both = devBucket(prod, devb);
const overlay = { a: (await both.get("a.json")).where, b: (await both.get("b.json")).where, none: await both.get("c.json"),
  headA: (await both.head("a.json")).where, list: (await both.list()).objects.length };
const refused = [];
for (const f of ["put", "delete", "createMultipartUpload"]) { try { await both[f]("a.json", "x"); refused.push([f, false]); } catch { refused.push([f, true]); } }

// markDev: noindex on everything; the banner only where HTMLRewriter exists (Cloudflare), so not here.
const marked = markDev(new Response("{}", { headers: { "Content-Type": "application/json" } }));
const robots = devRobots();

// The data site's Worker, with production and development settings.
const rows = [];
const LOG = { prepare(sql) { return { bind(...v) { return { run: async () => { rows.push({ sql, v }); } }; } }; } };
const limit = { limit: async () => ({ success: true }) };
const assets = { fetch: async (r) => new Response("<html><body><p>page</p></body></html>", { headers: { "Content-Type": "text/html; charset=utf-8" } }) };
const base = { ASSETS: assets, LOG, SCRAPE: limit, MCP_ADDRESS: limit, MCP_SESSION: limit, READ_LIMIT: limit, READ_ALL: limit, USAGE: { writeDataPoint() {} } };
const ctx = { waitUntil: (p) => p };
const go = async (env, path, init) => {
  const r = await nemdata.fetch(new Request("https://nemdata-dev.gencost2050.au" + path, init), env, ctx);
  await new Promise((s) => setTimeout(s, 20));
  return { status: r.status, robots: r.headers.get("X-Robots-Tag"), body: await r.text() };
};
const devEnv = { ...base, SITE_ENV: "dev", SITE: bucket({ "status.json": "{\"s\":\"prod\"}", "generation.json": "{\"generation\":\"g1\"}" }, "prod"),
  SITE_DEV: bucket({ "status.json": "{\"s\":\"dev\"}" }, "dev") };
const prodEnv = { ...base, SITE: bucket({ "status.json": "{\"s\":\"prod\"}", "generation.json": "{\"generation\":\"g1\"}" }, "prod") };
const d = {
  robots: await go(devEnv, "/robots.txt"),
  admin: await go(devEnv, "/admin/usage"),
  page: await go(devEnv, "/prices"),
  data: await go(devEnv, "/data/status.json"),
};
const devRow = rows.at(-1);
const p = { robots: await go(prodEnv, "/robots.txt"), page: await go(prodEnv, "/prices"), data: await go(prodEnv, "/data/status.json") };
const prodRow = rows.at(-1);
const col = (row) => { const cols = row.sql.match(/\(([^)]*)\)/)[1].split(", "); return row.v[cols.indexOf("env")]; };
let ticked = false;
await nemdata.scheduled({ scheduledTime: Date.UTC(2026, 11, 19, 17, 2) }, { ...devEnv, SITE: { ...devEnv.SITE, put: async () => { ticked = true; } } }, { waitUntil: (x) => { ticked = true; return x; } });

// The 2050 site's Worker.
const sassets = { fetch: async (r) => new URL(r.url).pathname === "/robots.txt" ? new Response("User-agent: *\nAllow: /\n") : new Response("<html><body>x</body></html>", { headers: { "Content-Type": "text/html" } }) };
const s = async (env, path) => { const r = await site.fetch(new Request("https://dev.gencost2050.au" + path), env); return { status: r.status, robots: r.headers.get("X-Robots-Tag"), body: await r.text() }; };
let started = false;
await site.scheduled({ cron: "41 20 * * *" }, { SITE_ENV: "dev", GH_AEMO_DISPATCH_TOKEN: "t" }, { waitUntil: () => { started = true; } });
const sv = { devRobots: await s({ ASSETS: sassets, SITE_ENV: "dev" }, "/robots.txt"), devPage: await s({ ASSETS: sassets, SITE_ENV: "dev" }, "/"),
  prodRobots: await s({ ASSETS: sassets }, "/robots.txt"), prodPage: await s({ ASSETS: sassets }, "/"), started };

process.stdout.write(JSON.stringify({ overlay, refused, devWrites: devb.writes.length + prod.writes.length, markedRobots: marked.headers.get("X-Robots-Tag"),
  robotsText: await robots.text(), BANNER, d, p, devRowEnv: col(devRow), prodRowEnv: col(prodRow), ticked, sv }));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class DevCode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = HARNESS % {"nemdata": (ROOT / "nemdata/src/index.js").as_uri(), "site": (ROOT / "worker/index.js").as_uri(),
                         "dev": (ROOT / "nemdata/src/dev.js").as_uri()}
        out = subprocess.run(["node", "--input-type=module", "-e", src], capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr[-3000:])
        cls.r = json.loads(out.stdout)

    def test_the_bucket_is_read_only_with_development_files_first(self):
        o = self.r["overlay"]
        self.assertEqual((o["a"], o["b"], o["none"], o["headA"], o["list"]), ("dev", "prod", None, "dev", 2))
        self.assertEqual(self.r["refused"], [["put", True], ["delete", True], ["createMultipartUpload", True]])
        self.assertEqual(self.r["devWrites"], 0)

    def test_noindex_and_robots(self):
        self.assertEqual(self.r["markedRobots"], "noindex, nofollow")
        self.assertEqual(self.r["robotsText"], "User-agent: *\nDisallow: /\n")
        self.assertEqual(self.r["BANNER"], "Development version: not checked yet")

    def test_the_data_site_in_development(self):
        d = self.r["d"]
        self.assertEqual((d["robots"]["status"], d["robots"]["body"]), (200, "User-agent: *\nDisallow: /\n"))
        self.assertEqual(d["admin"]["status"], 404, "no private pages on the development site")
        self.assertEqual(d["page"]["robots"], "noindex, nofollow", "pages too")
        self.assertEqual((d["data"]["status"], json.loads(d["data"]["body"])), (200, {"s": "dev"}), "a file built for development comes first")
        self.assertEqual(self.r["devRowEnv"], "dev", "its log rows are tagged")
        self.assertFalse(self.r["ticked"], "the timer does nothing in development")

    def test_production_is_unchanged(self):
        p = self.r["p"]
        self.assertIsNone(p["page"]["robots"], "production pages may be indexed")
        self.assertEqual(json.loads(p["data"]["body"]), {"s": "prod"})
        self.assertIsNone(self.r["prodRowEnv"])
        self.assertNotIn("Disallow: /\n", p["robots"]["body"].replace("Disallow: /data/", ""))

    def test_the_2050_site_in_development(self):
        sv = self.r["sv"]
        self.assertEqual(sv["devRobots"]["body"], "User-agent: *\nDisallow: /\n")
        self.assertEqual(sv["devPage"]["robots"], "noindex, nofollow")
        self.assertIsNone(sv["prodPage"]["robots"])
        self.assertEqual(sv["prodRobots"]["body"], "User-agent: *\nAllow: /\n")
        self.assertFalse(sv["started"], "no workflow started from development")


class DevelopmentBucket(unittest.TestCase):
    """The build's development target: reads take nemdata-site-dev's file first, else production's; every write and
    deletion goes to the development bucket only."""

    def test_overlay(self):
        import os
        import sys
        import tempfile
        sys.path.insert(0, str(ROOT / "scripts"))
        sys.path.insert(0, str(ROOT / "scripts" / "display"))
        import build
        from aemo import r2
        with tempfile.TemporaryDirectory() as t:
            dev, prod = r2.LocalBucket(os.path.join(t, "dev")), r2.LocalBucket(os.path.join(t, "prod"))
            prod.put_bytes("bids/units.json", b"prod")
            prod.put_bytes("bids/stats/2025-01.json", b"stats")
            dev.put_bytes("bids/units.json", b"dev")
            o = build.Overlay(dev, prod)
            self.assertEqual(o.get_bytes("bids/units.json"), b"dev")
            self.assertEqual(o.get_bytes("bids/stats/2025-01.json"), b"stats")
            self.assertEqual(sorted(o.list("bids/")), ["bids/stats/2025-01.json", "bids/units.json"])
            o.put_bytes("bids/stats/2025-01.json", b"new")
            self.assertEqual((prod.get_bytes("bids/stats/2025-01.json"), dev.get_bytes("bids/stats/2025-01.json")), (b"stats", b"new"))
            o.delete(["bids/units.json"])
            self.assertEqual(prod.get_bytes("bids/units.json"), b"prod", "production is never touched")
            out = os.path.join(t, "x.json")
            o.download("bids/units.json", out)
            self.assertEqual(open(out, "rb").read(), b"prod")
            os.environ["NEMDATA_TARGET"] = "elsewhere"
            try:
                with self.assertRaises(SystemExit):
                    build.site_bucket("k", "s")
            finally:
                del os.environ["NEMDATA_TARGET"]

    def test_a_development_build_uses_its_own_two_keys_and_never_productions_write_key(self):
        import os
        import sys
        from unittest import mock
        sys.path.insert(0, str(ROOT / "scripts"))
        sys.path.insert(0, str(ROOT / "scripts" / "display"))
        import build
        from aemo import r2
        made = []

        class Fake:
            def __init__(self, key, secret, account_id=None, bucket=None):
                made.append((key, secret, bucket))
                self.bucket = bucket
        dev = {"NEMDATA_TARGET": "development", "R2_SITE_DEV_ACCESS_KEY_ID": "dk", "R2_SITE_DEV_SECRET_ACCESS_KEY": "ds",
               "R2_SITE_READ_ACCESS_KEY_ID": "rk", "R2_SITE_READ_SECRET_ACCESS_KEY": "rs"}
        with mock.patch.dict(os.environ, dev, clear=False), mock.patch.object(r2, "R2Bucket", Fake):
            for k in ("R2_SITE_ACCESS_KEY_ID", "R2_SITE_SECRET_ACCESS_KEY"):
                os.environ.pop(k, None)
            self.assertEqual(build.site_keys(), ("", ""))
            b = build.site_bucket(*build.site_keys())
            self.assertEqual(made, [("dk", "ds", "nemdata-site-dev"), ("rk", "rs", "nemdata-site")], "writes with the development key, reads production with the read-only one")
            self.assertEqual(b.bucket, "nemdata-site-dev")
            os.environ["R2_SITE_ACCESS_KEY_ID"] = "production-write"
            with self.assertRaises(SystemExit) as e:
                build.site_keys()
            self.assertIn("must not hold production's write key", str(e.exception))
            del os.environ["R2_SITE_ACCESS_KEY_ID"]
            del os.environ["R2_SITE_READ_SECRET_ACCESS_KEY"]
            with self.assertRaises(SystemExit) as e:
                build.site_bucket("", "")
            self.assertIn("R2_SITE_READ_SECRET_ACCESS_KEY", str(e.exception))
        with mock.patch.dict(os.environ, {"NEMDATA_TARGET": "production", "R2_SITE_ACCESS_KEY_ID": "pk", "R2_SITE_SECRET_ACCESS_KEY": "ps"}):
            self.assertEqual(build.site_keys(), ("pk", "ps"), "production builds are unchanged")

    def test_productions_file_list_before_and_after(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import display_snapshot as snap
        before = snap.take(lambda: iter([("bids/units.json", "a", 10, "t1"), ("live/now.json", "x", 5, "t1"), ("day/sa/2026-12-19.json", "b", 7, "t1")]))
        same = snap.take(lambda: iter([("bids/units.json", "a", 10, "t1"), ("live/now.json", "y", 6, "t2"), ("day/sa/2026-12-19.json", "b", 7, "t1")]))
        self.assertTrue(snap.compare(before, same)["unchanged"], "live/ is rewritten every 5 minutes by the site itself and left out")
        moved = snap.take(lambda: iter([("bids/units.json", "c", 11, "t3"), ("day/sa/2026-12-20.json", "d", 7, "t3")]))
        r = snap.compare(before, moved)
        self.assertFalse(r["unchanged"])
        self.assertEqual((r["added"], r["removed"], r["changed"]), ([["day/sa/2026-12-20.json", "t3"]], ["day/sa/2026-12-19.json"], [["bids/units.json", "t3"]]))

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_development_generation_moves_with_either_bucket(self):
        src = """
import { devBucket } from "%s";
const obj = (t) => ({ text: async () => t, body: t });
const b = (files) => ({ get: async (k) => files[k] ? obj(files[k]) : null, head: async (k) => files[k] ? obj(files[k]) : null });
const both = devBucket(b({ "generation.json": JSON.stringify({ generation: "p7" }) }), b({ "generation.json": JSON.stringify({ generation: "d2" }) }));
const prodOnly = devBucket(b({ "generation.json": JSON.stringify({ generation: "p7" }) }), b({}));
process.stdout.write(JSON.stringify({ both: JSON.parse(await (await both.get("generation.json")).text()).generation,
  prod: JSON.parse(await (await prodOnly.get("generation.json")).text()).generation }));
""" % (ROOT / "nemdata/src/dev.js").as_uri()
        out = subprocess.run(["node", "--input-type=module", "-e", src], capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), {"both": "p7+dev.d2", "prod": "p7"})


if __name__ == "__main__":
    unittest.main()
