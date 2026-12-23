"""The frequency services' prices from July 2009 (scripts/display/more/frequency.py) and the tool that gives them, on made-up records."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, more  # noqa: E402
from display.more import frequency  # noqa: E402

NOW = datetime(2026, 12, 22, 22, tzinfo=timezone.utc)
OLD = [c for k, c in frequency.SERVICES.items() if not k.endswith("1_second")]


JS = r"""
import fs from "node:fs";
import { serveMcp } from "@/mcp.js";
const now = Date.parse("2026-12-22T23:07:00Z"), { objects, questions } = JSON.parse(fs.readFileSync(0, "utf8"));   // 9:07 am on 23 December 2026, NEM time
const env = { SITE: { async get(k) { const v = k in objects ? JSON.stringify(objects[k]) : null; return v && { text: async () => v, body: v }; }, async head(k) { return k in objects ? {} : null; } } };
const out = {};
for (const [k, name, args] of questions) {
  const r = await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: k, method: "tools/call", params: { name, arguments: args } }) }), env, now, {}, null);
  const c = (await r.json()).result;
  out[k] = c.structuredContent || JSON.parse(c.content[0].text);
}
process.stdout.write(JSON.stringify(out));
"""


def ask(objects: dict, questions: list) -> dict:
    """The tools' answers under Node, on a bucket of these files."""
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "t.mjs"
        f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
        r = subprocess.run(["node", str(f)], input=json.dumps({"objects": objects, "questions": questions}), capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout)


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(root, "parquet", "DISPATCHPRICE", "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    def month(first: str, days: int, cols: list[str], value: str = "i % 288", iv: int = 0, changed: str = "2026-12-01", where: str = "true", region: str = "SA1") -> str:
        return (f"SELECT TIMESTAMP '{first} 00:05:00' + INTERVAL (i * 5) MINUTE AS SETTLEMENTDATE, '{region}' AS REGIONID, {iv} AS INTERVENTION, 50.0 AS RRP, "
                f"{', '.join(f'CAST({value} AS DOUBLE) AS {c}' for c in cols)}, TIMESTAMP '{changed}' AS LASTCHANGED FROM range({days} * 288) r(i) WHERE {where}")

    # July 2009: no 1 second columns; an interval missing, one with an intervention run and one corrected later.
    write(" UNION ALL ".join([month("2009-07-01", 31, OLD, where="i <> 5"), month("2009-07-01", 31, OLD, "999", 1, where="i = 7"), month("2009-07-01", 31, OLD, "0.123456789", changed="2026-12-02", where="i = 9")]), "month=2009-07")
    # October 2023: the 1 second columns hold figures from before the services began.
    write(month("2023-10-01", 31, list(frequency.SERVICES.values())), "month=2023-10")
    # A month still going: two whole days from the day bundles, and an early copy of the third, which has no prices for the services.
    write(month("2026-12-01", 2, list(frequency.SERVICES.values())), "month=2026-12", "day-2026-12-01__x.parquet")
    write("SELECT TIMESTAMP '2026-12-03 00:05:00' AS SETTLEMENTDATE, 'SA1' AS REGIONID, 0 AS INTERVENTION, 50.0 AS RRP, TIMESTAMP '2027-01-01' AS LASTCHANGED", "month=2026-12", "day-2026-12-03__provisional__x.parquet")


class Frequency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.aemo, cls.bucket, cls.log = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(cls.tmp.name, "site")), io.StringIO()
        with redirect_stdout(cls.log):
            for words in (["build", "2009-07", "2009-07"], ["build", "2023-10"], ["build", "2026-12"]):
                frequency.run(cls.ctx(*words))
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words, shard=(0, 1)):
        return more.Context(list(words), shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, frequency.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_an_old_month(self):
        d = type(self).get("frequency/sa/2009-07.json")
        p = d["prices"]
        self.assertEqual((d["region"], d["days"], len(p), {len(v) for v in p.values()}), ("SA1", 31, 10, {31 * 288}))
        self.assertEqual(p["raise_6_second"][:10], [0, 1, 2, 3, 4, None, 6, 7, 8, 0.12346], "missing is null; the pricing run; the newest copy")
        self.assertEqual(p["raise_6_second"][287:289], [287, 0], "the 5 minutes ending midnight close the day")
        self.assertEqual(set(p["raise_1_second"]) | set(p["lower_1_second"]), {None})
        self.assertIn("lower_1_second 0", self.log.getvalue())

    def test_the_year_of_days(self):
        y = type(self).get("frequency/sa/2009.json")
        self.assertEqual((len(y["dates"]), y["held"]["raise_6_second"][:2], y["held"]["raise_1_second"][0]), (31, [287, 288], 0))
        self.assertEqual((y["average"]["lower_regulation"][1], y["highest"]["lower_regulation"][1], y["average"]["raise_1_second"][1]), (143.5, 287, None))

    def test_one_second_services_begin_in_october_2023(self):
        p = type(self).get("frequency/sa/2023-10.json")["prices"]
        self.assertEqual((p["raise_1_second"][8 * 288 - 1], p["raise_1_second"][8 * 288], p["raise_1_second"][8 * 288 + 1], p["raise_6_second"][1]), (None, 0, 1, 1))

    def test_a_month_still_going_stops_at_its_newest_full_record(self):
        d = type(self).get("frequency/sa/2026-12.json")
        self.assertEqual((d["days"], len(d["prices"]["raise_6_second"])), (2, 2 * 288))
        self.assertEqual(type(self).get("frequency/sa/2026.json")["dates"], ["2026-12-01", "2026-12-02"])

    def test_names_words_and_shares(self):
        for k in self.bucket.list(""):
            self.assertRegex(k, build.SITE_KEYS)
        for words in ([], ["look"], ["build", "2009"], ["build", "2009-07", "2009-08", "2009-09"]):
            with self.assertRaises(SystemExit):
                frequency.run(self.ctx(*words))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(frequency.run(self.ctx("build", shard=(17, 18))), "1 months", "the last share has the first year")

    def test_a_later_run_keeps_the_year_s_other_months(self):
        with tempfile.TemporaryDirectory() as t:
            site = r2.LocalBucket(t)
            foot, got = {}, lambda v: {f"2026-{v:02d}-01": {k: (1.0, 2.0, 288) for k in frequency.SERVICES}}
            ctx = more.Context([], (0, 1), t, t, None, more.Site(site, frequency.PREFIX))
            frequency.write_year(ctx, "sa", "2026", {"2026-01": got(1)}, foot)
            frequency.write_year(ctx, "sa", "2026", {"2026-02": got(2)}, foot)
            self.assertEqual(json.loads(site.get_bytes("frequency/sa/2026.json"))["dates"], ["2026-01-01", "2026-02-01"])


def files() -> dict:
    """Two regions' files: whole months of 2015 and 2016, and December 2026 to the 21st; the 22nd and 23rd as first published."""
    objects = {"status.json": {"latest_day": "2026-12-21"}, "version.json": {"version": "1"}}
    names = list(frequency.SERVICES)
    for r, base in (("sa", 100), ("vic", 10)):
        for m, days in (("2015-12", 31), ("2016-01", 31), ("2026-12", 21)):
            one = {k: [None if k.endswith("1_second") and m < "2023" else base + n + 0.004] * (days * 288) for n, k in enumerate(names)}
            one["raise_6_second"][288:300] = [None] * 12
            one["raise_regulation"][5] = 11000.06
            objects[f"frequency/{r}/{m}.json"] = {"first_day": f"{m}-01", "days": days, "prices": one}
            dates = [f"{m}-{d:02d}" for d in range(1, days + 1)]
            y = objects.setdefault(f"frequency/{r}/{m[:4]}.json", {"dates": dates, "average": {}, "highest": {}, "held": {}})
            for k, v in one.items():
                by = [[x for x in v[i * 288:(i + 1) * 288] if x is not None] for i in range(days)]
                y["average"][k], y["highest"][k], y["held"][k] = [sum(x) / len(x) if x else None for x in by], [max(x, default=None) for x in by], [len(x) for x in by]
    objects.update({k.replace("/sa/", "/nsw/"): v for k, v in objects.items() if len(k) == len("frequency/sa/2015.json")})
    live = lambda n: {r: [[v] * n + [None] * (288 - n)] * 10 for r, v in (("sa", 7), ("vic", 8))}  # noqa: E731
    objects["_collect/fcas/2026-12-22.json"] = {"date": "2026-12-22", "updated_at": "u", "regions": live(288)}
    objects["_collect/fcas/2026-12-23.json"] = {"date": "2026-12-23", "updated_at": "u", "regions": live(109)}
    return objects


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = lambda **a: ("frequency_prices", a)  # noqa: E731
        cls.r = ask(files(), [[k, *q] for k, q in {
            "today": f(region="sa"), "recent": f(region="sa", date="2026-12-22"), "old": f(region="sa, vic", date="2015-12-02"), "gap": f(region="sa", date="2014-05-01"),
            "period": f(region="sa", **{"from": "2026-12-20", "to": "2026-12-23"}), "period2": f(region="sa", **{"from": "2026-12-20", "to": "2026-12-23"}, page=2),
            "days": f(region="sa, vic", **{"from": "2015-12"}, detail="daily"), "months": f(region="sa", **{"from": "2015-12", "to": "2016-01"}, detail="monthly"),
            "now": f(region="sa", **{"from": "2026-12"}, detail="monthly"), "all": f(**{"from": "2009-07", "to": "2026-12"}, detail="monthly"), "early": f(region="sa", **{"from": "2009-01", "to": "2009-07"}),
            "e1": f(date="2009-06-30"), "e2": f(date="2027-01-01"), "e3": f(date="2015-12"), "e4": f(date="2015-12-01", **{"from": "2015-12-01"}), "e5": f(to="2015-12-01"), "e6": f(detail="daily"),
            "e7": f(**{"from": "2016-01", "to": "2015-12"}), "e8": f(region="sa", **{"from": "2026-12-22"}, detail="daily"), "e9": f(region="nz"), "e10": f(region="sa", page=2), "e11": f(**{"from": "2008-01", "to": "2008-02"}),
            "e12": f(region="sa", **{"from": "2014-05"}, detail="daily")}.items()])

    def test_a_recent_day_reads_as_it_did(self):
        for k, day, end in (("today", "2026-12-23", "09:05"), ("recent", "2026-12-22", "24:00")):
            a = self.r[k]["answer"]
            self.assertEqual(list(a), ["regions", "date", "so_far", "page", "pages", "next_page", "columns", "days"])
            self.assertEqual((a["date"], a["so_far"], a["days"][0]["newest"], a["days"][0]["intervals"][0]), (day, k == "today", end, ["00:05", *[7] * 10]))
            self.assertEqual(self.r[k]["data_version"]["days_with_first_figures"], [day])

    def test_an_old_day(self):
        a = self.r["old"]["answer"]
        self.assertEqual([(d["region"], d["date"], d["newest"], len(d["intervals"])) for d in a["days"]], [("South Australia", "2015-12-02", "24:00", 288), ("Victoria", "2015-12-02", "24:00", 288)])
        self.assertEqual(a["days"][0]["intervals"][0], ["00:05", None, None, 102, 103, 104, None, 106, 107, 108, 109], "null where there is no price, never zero")
        self.assertEqual((a["days"][0]["average"]["raise_1_second"], a["days"][0]["average"]["raise_6_second"], a["days"][0]["highest"]["lower_regulation"]), (None, 101, 109))
        self.assertNotIn("days_with_first_figures", self.r["old"]["data_version"])

    def test_a_period_day_by_day(self):
        a, b = self.r["period"]["answer"], self.r["period2"]["answer"]
        self.assertEqual((a["pages"], [d["date"] for d in a["days"]], [d["date"] for d in b["days"]], b["next_page"]), (2, ["2026-12-20", "2026-12-21"], ["2026-12-22", "2026-12-23"], None))
        self.assertEqual((a["days"][0]["intervals"][0][1], b["days"][0]["intervals"][0][1], b["days"][1]["newest"]), (100, 7, "09:05"), "the full records, then the first figures")
        self.assertLess(len(json.dumps(self.r["period"])), 62000)
        self.assertEqual(self.r["early"]["answer"]["from"], "2009-07-01")

    def test_rows_for_days_and_months(self):
        a = self.r["days"]["answer"]
        self.assertEqual((a["services"], a["pages"], len(a["rows"]), a["rows"][1]["region"]), (list(frequency.SERVICES), 1, 62, "Victoria"))
        self.assertEqual((a["rows"][0]["period"], a["rows"][0]["highest"][4], a["rows"][0]["average"][0]), ("2015-12-01", 11000.06, None))
        m = self.r["months"]["answer"]
        self.assertEqual([(x["period"], x["days"]) for x in m["rows"] + m["whole_period"]], [("2015-12", 31), ("2016-01", 31), ("whole period", 62)])
        self.assertEqual((m["rows"][0]["average"][4], m["rows"][0]["average"][1]), (round((104.004 * 8927 + 11000.06) / 8928, 2), 101))
        n = self.r["now"]["answer"]
        self.assertEqual((n["to"], n["rows"][0]["days"]), ("2026-12-21", 21), "to the newest day in the full records")
        z = self.r["all"]["answer"]
        self.assertEqual((z["whole_period"], z["next_page"]), (None, 2))
        self.assertLessEqual(len(self.r["all"]["data_version"]["files_read"]), 40)

    def test_what_cant_be_answered_says_why(self):
        for k, want in {"e1": "go back to 2009-07-01", "e2": "hasn't happened yet", "e3": "YYYY-MM-DD", "e4": "either date", "e5": "Give from as well", "e6": "goes with a period", "e7": "from no later than to",
                        "e8": "newest day on hand is 2026-12-21", "e9": "Unknown region", "e10": "There is 1 page", "e11": "go back to 2009-07-01", "e12": "no frequency service prices", "gap": "no frequency service prices for 2014-05-01"}.items():
            self.assertIn(want, self.r[k].get("error", ""), k)


if __name__ == "__main__":
    unittest.main()
