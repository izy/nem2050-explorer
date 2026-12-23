"""The binding limits of past months (scripts/display/more/limits.py) and the tool that gives them, on made-up records."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, constraints, more  # noqa: E402
from display.more import limits  # noqa: E402

DEFS = "SELECT * FROM (VALUES {}) v(GENCONID, EFFECTIVEDATE, VERSIONNO, DESCRIPTION, LIMITTYPE, REASON)"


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

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    # The oldest layout: no version and nothing on what was dispatched.
    write("""SELECT * FROM (VALUES (TIMESTAMP '2010-02-01 00:05:00', 'LINE_A', 0, 7.0, 3.0, 0.0), (TIMESTAMP '2010-02-01 00:05:00', 'LINE_A', 1, 9.0, 9.0, 0.0),
        (TIMESTAMP '2010-02-02 00:00:00', 'LATER', 0, 5.0, -2.0, 1.5), (TIMESTAMP '2010-02-20 12:00:00', 'LINE_A', 0, 7.0, 3.0, 0.0), (TIMESTAMP '2010-02-20 12:00:00', 'UNKNOWN', 0, 7.0, 1.0, 0.0))
        v(SETTLEMENTDATE, CONSTRAINTID, INTERVENTION, RHS, MARGINALVALUE, VIOLATIONDEGREE)""", "DISPATCHCONSTRAINT", "month=2010-02")
    write("""SELECT * FROM (VALUES (TIMESTAMP '2016-05-01 00:05:00', 'LINE_A', 0, 7.0, 6.0, 3.0, 0.0, TIMESTAMP '2010-02-15', 1), (TIMESTAMP '2016-05-01 00:05:00', 'NEW_ONE', 0, 0.0, 0.0, 9.0, 0.0, TIMESTAMP '2016-04-01', 3))
        v(SETTLEMENTDATE, CONSTRAINTID, INTERVENTION, RHS, LHS, MARGINALVALUE, VIOLATIONDEGREE, GENCONID_EFFECTIVEDATE, GENCONID_VERSIONNO)""", "DISPATCHCONSTRAINT", "month=2016-05")
    write(DEFS.format("('LINE_A', TIMESTAMP '2009-01-01', 1, 'First words', 'Thermal', 'Line A'), ('NEW_ONE', TIMESTAMP '2016-04-01', 2, 'The version before', 'FCAS', NULL)"), "GENCONDATA", "snapshot=2009-07")
    write(DEFS.format("('LINE_A', TIMESTAMP '2010-02-15', 1, 'Second words', 'Thermal', 'Line A')"), "GENCONDATA", "snapshot=2010-02")
    write(DEFS.format("('LINE_A', TIMESTAMP '2020-01-01', 1, 'The newest words', 'Thermal', 'Line A'), ('LATER', TIMESTAMP '2012-01-01', 1, 'Words from 2012', NULL, NULL), ('LATER', TIMESTAMP '2020-01-01', 1, 'Words from 2020', NULL, NULL)"),
          "GENCONDATA", "snapshot=2020-01")


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.aemo, cls.bucket, cls.log = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(cls.tmp.name, "site")), io.StringIO()
        cls.bucket.put_bytes("constraints/words.json", b'{"constraints":{"LINE_A":["The newest words","Thermal","Line A"]}}')
        cls.words = cls.bucket.get_bytes("constraints/words.json")
        with redirect_stdout(cls.log):
            cls.said = limits.run(cls.ctx("build"))
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words, shard=(0, 1)):
        return more.Context(list(words), shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, limits.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_only_the_days_are_written(self):
        self.assertEqual((self.said, self.bucket.get_bytes("constraints/words.json")), ("2 months, 3 days", self.words), "today's limits keep their words")
        self.assertEqual(sorted(self.bucket.list("")), ["constraints/2010-02-01.json", "constraints/2010-02-20.json", "constraints/2016-05-01.json", "constraints/words.json"])
        for k in self.bucket.list(""):
            self.assertRegex(k, build.SITE_KEYS)

    def test_the_words_in_force_on_the_day(self):
        first, later, named = (type(self).get(f"constraints/{d}.json") for d in ("2010-02-01", "2010-02-20", "2016-05-01"))
        self.assertEqual({c[0]: c[1] for c in first["constraints"]}, {"LINE_A": "First words", "LATER": "Words from 2012"}, "none in force is held for the second: the first one after")
        self.assertEqual((first["later_words"], "later_words" in later, "later_words" in named), (["LATER"], False, False))
        self.assertIn("The limits in later_words", first["method"])
        self.assertEqual({c[0]: c[1] for c in later["constraints"]}, {"LINE_A": "Second words", "UNKNOWN": None})
        self.assertEqual({c[0]: c[1] for c in named["constraints"]}, {"LINE_A": "Second words", "NEW_ONE": "The version before"})

    def test_what_was_dispatched_is_null_where_the_records_lack_it(self):
        old, new = type(self).get("constraints/2010-02-01.json"), type(self).get("constraints/2016-05-01.json")
        self.assertEqual((old["intervals"][0], old["intervals"][287]), ([[0, 3.0, 7.0]], [[1, -2.0, 5.0, None, 1.5]]), "the pricing run only; the day's last interval ends at midnight")
        self.assertEqual([r[1:] for r in new["intervals"][0]], [[9.0, 0.0, 0.0], [3.0, 7.0, 6.0]], "zero dispatched is zero, not missing")
        self.assertIn("don't say what was dispatched", old["method"])
        self.assertNotIn("don't say what was dispatched", new["method"])

    def test_the_same_file_as_the_daily_build_s(self):
        with tempfile.TemporaryDirectory() as t, redirect_stdout(io.StringIO()):
            site = r2.LocalBucket(t)
            constraints.run(self.aemo, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2016-05"])
            theirs, ours = json.loads(site.get_bytes("constraints/2016-05-01.json")), type(self).get("constraints/2016-05-01.json")
        self.assertEqual(list(theirs), list(ours))
        for k in ("intervals", "units", "time", "method", "words", "source"):
            self.assertEqual(theirs[k], ours[k])

    def test_words_and_shares(self):
        for words in ([], ["words"], ["build", "2010"]):
            with self.assertRaises(SystemExit):
                limits.run(self.ctx(*words))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(limits.run(self.ctx("build", "2010-02", "2010-02", shard=(1, 2))), "0 months")


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        words = {"words": "w", "method": "m"}
        full = [[[0, -20.5, 250.0, 0.0], [1, 3.0, 7.0]] for _ in range(288)]
        full[10], full[11] = [], [[1, 0.0, 10.0, 13.0, 3.0]]
        objects = {"version.json": {"version": "1"}, "status.json": {"latest_day": "2026-12-21"},
                   "constraints/words.json": {"constraints": {"LINE_A": ["Today's words", "Thermal", None]}},
                   "constraints/2010-11-05.json": {"date": "2010-11-05", "constraints": [["LINE_A", "Old words about Heywood", "Thermal", "Line A"], ["B", "Newer words", None, None]], "later_words": ["B"], "intervals": full, **words},
                   # One interval of a day whose full record hasn't come, and that day as first published.
                   "constraints/2026-12-22.json": {"date": "2026-12-22", "constraints": [["LINE_A", "x", None, None]], "intervals": [[[0, 1.0, 1.0, 1.0]]] + [[]] * 287, **words},
                   "_collect/limits/2026-12-22/08.json": {"updated_at": "u", "slots": {str(i): [["LINE_A", 5, 6, 7, 0]] for i in range(96, 108)}},
                   "_collect/limits/2026-12-23/08.json": {"updated_at": "u", "slots": {"100": [["LINE_A", 9, 6, 7, 0]]}},
                   # A spike in South Australia at 6 pm on the old day, for the tool that explains one.
                   "index.json": {"links": {}}, "day/sa/2010-11-05.json": {"date": "2010-11-05", "price": [12500.0 if i == 215 else 40.0 for i in range(288)], "demand": [2000.0] * 288}}
        f = lambda **a: ("network_limits", a)  # noqa: E731
        cls.r = ask(objects, [[k, *q] for k, q in {
            "today": f(), "recent": f(date="2026-12-22"), "old": f(date="2010-11-05"), "sum": f(date="2010-11-05", detail="constraints"), "part": f(date="2010-11-05", constraint="heywood", start="16:00", end="18:00"),
            "e1": f(date="2009-06-30"), "e2": f(date="2027-01-01"), "e3": f(date="2010"), "e4": f(date="2010-11-06"), "e5": f(date="2010-11-05", page=9), "e6": f(date="2010-11-05", start="25:00"),
            "e7": f(date="2026-12-20"), "spike": ("price_spike_detail", {"region": "sa", "date": "2010-11-05"})}.items()])

    def test_an_old_day(self):
        a = self.r["old"]["answer"]
        self.assertEqual((a["date"], a["so_far"], a["pages"], a["intervals_held"], a["intervals"][0]), ("2010-11-05", False, 1, 287, {"interval_ending": "00:05", "limits": [["LINE_A", -20.5, 250, 0, 0], ["B", 3, 7, None, 0]]}),
                         "zero dispatched is zero, and null where the records don't have it")
        self.assertEqual(a["intervals"][10], {"interval_ending": "01:00", "limits": [["B", 0, 10, 13, 3]]}, "the interval with no limit on record isn't listed")
        self.assertEqual(a["constraints"], {"LINE_A": {"description": "Old words about Heywood", "limit_type": "Thermal", "reason": "Line A"},
                                            "B": {"description": "Newer words", "limit_type": None, "reason": None, "words_from_later": True}})
        self.assertNotIn("days_with_first_figures", self.r["old"]["data_version"])
        s = self.r["sum"]["answer"]["constraints"]
        self.assertEqual([(x["constraint"], x["intervals_binding"], x["intervals_violated"]) for x in s], [("B", 287, 1), ("LINE_A", 286, 0)])
        self.assertEqual([len(x["limits"]) for x in self.r["part"]["answer"]["intervals"]], [1] * 24)

    def test_the_first_figures_until_the_full_record_comes(self):
        t, r = self.r["today"]["answer"], self.r["recent"]["answer"]
        self.assertEqual((t["so_far"], t["intervals"], t["constraints"]["LINE_A"]["description"]), (True, [{"interval_ending": "08:25", "limits": [["LINE_A", 9, 6, 7, 0]]}], "Today's words"))
        self.assertEqual((r["intervals_held"], r["intervals"][0]["interval_ending"]), (12, "08:05"))
        self.assertEqual(self.r["recent"]["data_version"]["days_with_first_figures"], ["2026-12-22"])

    def test_a_past_spike_shows_its_limits(self):
        a = self.r["spike"]["answer"]
        self.assertEqual([(x["constraint"], x["description"], x["dispatched"]) for x in a["spells"][0]["limits"]], [("LINE_A", "Old words about Heywood", 0), ("B", "Newer words", None)])
        self.assertFalse([n for n in a["notes"] if "Binding limits" in n])

    def test_what_cant_be_answered_says_why(self):
        for k, want in {"e1": "go back to 2009-07-01", "e2": "hasn't happened yet", "e3": "YYYY-MM-DD", "e4": "no binding limits for 2010-11-06", "e5": "There is 1 page", "e6": "HH:MM", "e7": "no binding limits for 2026-12-20"}.items():
            self.assertIn(want, self.r[k].get("error", ""), k)


if __name__ == "__main__":
    unittest.main()
