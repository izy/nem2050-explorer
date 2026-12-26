"""The one-day build (scripts/display/build.py run_days, summary.py update_days) gives the same files as a full build of the
month: the month built whole, against the month without a day and then that day on its own."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from aemo import r2  # noqa: E402
from display import build, summary  # noqa: E402
from test_display_build import DAY, make_raw  # noqa: E402

NOW = datetime(2026, 11, 18, 14, 0, tzinfo=timezone.utc)
LATER = {"SETTLEMENTDATE", "INTERVAL_DATETIME"}


def another_day(root: str, by: int, price: float) -> str:
    """The made-up day again, `by` days later, as daily files, with its own prices, output and demand. Returns the day."""
    import duckdb

    con = duckdb.connect()
    day = date.fromordinal(date.fromisoformat(DAY).toordinal() + by).isoformat()
    for t, change in (("DISPATCHPRICE", {"RRP": f"RRP + {price} + minute(SETTLEMENTDATE)"}), ("DISPATCHREGIONSUM", {"TOTALDEMAND": "TOTALDEMAND + 7 + hour(SETTLEMENTDATE)"}),
                      ("DISPATCH_UNIT_SCADA", {"SCADAVALUE": "SCADAVALUE * 1.5 + hour(SETTLEMENTDATE)"}), ("ROOFTOP_PV_ACTUAL", {"POWER": "POWER + 3"}),
                      ("DISPATCHINTERCONNECTORRES", {"MWFLOW": "MWFLOW - 20 * hour(SETTLEMENTDATE)"})):
        folder = os.path.join(root, "parquet", t, "version=1", "month=2026-11")
        ts = "INTERVAL_DATETIME" if t == "ROOFTOP_PV_ACTUAL" else "SETTLEMENTDATE"
        cols = ", ".join([f"{ts} + INTERVAL {by} DAY AS {ts}", *(f"{v} AS {k}" for k, v in change.items())])
        con.execute(f"""COPY (SELECT * REPLACE ({cols}) FROM read_parquet('{folder}/month__t.parquet')
            WHERE {ts} > TIMESTAMP '{DAY}' AND {ts} <= TIMESTAMP '{DAY}' + INTERVAL 1 DAY) TO '{folder}/day-{day}__x.parquet' (FORMAT parquet)""")
    return day


def files(site) -> dict:
    """Every file but the generation marker, without its build time; pictures as they are."""
    def strip(o):
        return {k: strip(v) for k, v in o.items() if k not in ("built_at", "days_written", "written", "skipped", "skipped_count")} if isinstance(o, dict) else o
    return {k: site.get_bytes(k) if k.endswith(".png") else strip(json.loads(site.get_bytes(k))) for k in site.list("") if k != "generation.json"}


class OneDay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = self.tmp.name
        self.raw = r2.LocalBucket(os.path.join(t, "raw"))
        make_raw(self.raw.root)

    def build(self, name: str, raw=None):
        t = self.tmp.name
        site = r2.LocalBucket(os.path.join(t, name))
        build.run(raw or self.raw, site, os.path.join(t, name + "-store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
        return site

    def without(self, day: str):
        """The raw store as it stood before the day's files came."""
        root = os.path.join(self.tmp.name, f"raw-before-{day}")
        shutil.copytree(self.raw.root, root, ignore=shutil.ignore_patterns(f"day-{day}__*"))
        return r2.LocalBucket(root)

    def same(self, whole, one):
        a, b = files(whole), files(one)
        self.assertEqual(sorted(a), sorted(b))
        for k in a:
            self.assertEqual(a[k], b[k], k)

    def one(self, site, days):
        return build.run_days(self.raw, site, os.path.join(self.tmp.name, f"one-{len(os.listdir(self.tmp.name))}"), os.path.join(self.tmp.name, "out"), days, NOW)

    def test_the_newest_day(self):
        prev, new = another_day(self.raw.root, 2, 10.0), another_day(self.raw.root, 3, 400.0)
        whole, site = self.build("whole"), self.build("one", self.without(new))
        self.assertEqual(json.loads(site.get_bytes("status.json"))["latest_day"], prev)
        rec = self.one(site, [new])
        self.same(whole, site)
        self.assertEqual((rec["latest_day"], rec["written"]), (new, {"day": 5, "price": 5, "link": 1}))
        doc = json.loads(site.get_bytes("summary/revenue/nsw/2026.json"))
        self.assertEqual(doc["dates"], [DAY, prev, new])
        self.assertEqual(json.loads(site.get_bytes("summary/spikes/nsw/2026.json"))["dates"], [new])

    def test_a_day_in_the_middle_and_a_day_done_again(self):
        early, late = another_day(self.raw.root, 2, 350.0), another_day(self.raw.root, 3, 10.0)
        whole, site = self.build("whole"), self.build("one", self.without(early))
        self.one(site, [early])
        self.same(whole, site)
        # The day's final files replace its early ones: prices no longer above $300, so no spike day.
        another_day(self.raw.root, 2, 5.0)
        self.one(site, [early])
        self.same(self.build("again"), site)
        self.assertEqual(json.loads(site.get_bytes("summary/spikes/nsw/2026.json"))["dates"], [])
        self.assertEqual(json.loads(site.get_bytes("index.json"))["regions"]["nsw"], {"first": DAY, "last": late, "missing": ["2026-11-16"]})

    def test_two_days_at_once(self):
        a, b = another_day(self.raw.root, 2, 20.0), another_day(self.raw.root, 3, 30.0)
        whole = self.build("whole")
        site = self.build("one", r2.LocalBucket(shutil.copytree(self.without(a).root, os.path.join(self.tmp.name, "neither"), ignore=shutil.ignore_patterns(f"day-{b}__*"))))
        self.one(site, [b, a])
        self.same(whole, site)

    def test_rooftop_solar_that_has_come_since(self):
        """A day of the month left without rooftop solar gets it from its day file, and is listed while it's AEMO's first estimate."""
        new = another_day(self.raw.root, 2, 10.0)
        site, key = self.build("one", self.without(new)), "summary/nsw/2026.json"
        day, year = (json.loads(site.get_bytes(k)) for k in (f"day/nsw/{DAY}.json", key))
        had = year["mwh"]["rooftop"][0]
        self.assertEqual((year["dates"], year["rooftop_first_published"], had > 0), ([DAY], [], True))
        day["rooftop_solar"]["first_published"], year["mwh"]["rooftop"] = True, [None]
        del year["rooftop_first_published"]   # as the files were before
        site.put_bytes(f"day/nsw/{DAY}.json", json.dumps(day).encode())
        site.put_bytes(key, json.dumps(year).encode())
        self.one(site, [new])
        year = json.loads(site.get_bytes(key))
        self.assertEqual((year["dates"], year["mwh"]["rooftop"][0], year["rooftop_first_published"]), ([DAY, new], had, [DAY]))
        self.one(site, [new])
        self.assertEqual(json.loads(site.get_bytes(key))["rooftop_first_published"], [DAY], "still listed the next time")
        self.one(site, [DAY, new])
        year = json.loads(site.get_bytes(key))
        self.assertEqual((year["mwh"]["rooftop"][0], year["rooftop_first_published"]), (had, []), "until AEMO's archive has it")

    def test_which_days_are_new(self):
        """The days just in: one the site lacks, one shown from the early report whose full records have come, one whose
        interconnectors have; and none once they are built."""
        today = datetime(2026, 11, 19, 22, 0, tzinfo=timezone.utc)   # 8 am on the 20th, NEM time
        site = self.build("site")
        self.assertEqual(build.new_days(self.raw, site, today), [], "a day only in the month's archive isn't new")
        new = another_day(self.raw.root, 3, 30.0)
        folder = lambda t: os.path.join(self.raw.root, "parquet", t, "version=1", "month=2026-11")  # noqa: E731
        for t in ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA"):
            os.rename(os.path.join(folder(t), f"day-{new}__x.parquet"), os.path.join(folder(t), f"day-{new}__provisional__x.parquet"))
        flows = os.path.join(folder("DISPATCHINTERCONNECTORRES"), f"day-{new}__x.parquet")
        os.rename(flows, flows + ".later")
        self.assertEqual(build.new_days(self.raw, site, today), [new], "AEMO's next-morning report")
        self.one(site, [new])
        self.assertTrue(json.loads(site.get_bytes(f"day/nsw/{new}.json"))["provisional"])
        self.assertEqual(build.new_days(self.raw, site, today), [], "the same files again change nothing")
        os.rename(flows + ".later", flows)
        self.assertEqual(build.new_days(self.raw, site, today), [new], "its interconnectors")
        self.one(site, [new])
        self.assertEqual(build.new_days(self.raw, site, today), [])
        for t in ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA"):
            os.rename(os.path.join(folder(t), f"day-{new}__provisional__x.parquet"), os.path.join(folder(t), f"day-{new}__x.parquet"))
        self.assertEqual(build.new_days(self.raw, site, today), [new], "AEMO's full records")
        self.one(site, [new])
        self.assertFalse(json.loads(site.get_bytes(f"day/nsw/{new}.json"))["provisional"])
        self.assertEqual(build.new_days(self.raw, site, today), [])
        self.assertEqual(build.new_days(self.raw, site, datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)), [], "not looked for after a week")

    def test_the_morning_runs_build_the_new_day_first(self):
        """The workflow: the new day on its own straight after the update, then the full build, which doesn't wait on its success."""
        import re
        daily = (ROOT / ".github/workflows/aemo-daily.yml").read_text(encoding="utf-8")
        job = lambda n: re.search(rf"\n  {n}:\n(.*?)(?=\n  [a-z]+:\n|\Z)", daily, re.S).group(1)  # noqa: E731
        self.assertRegex(job("newday"), r"uses: \./\.github/workflows/display-build\.yml\n    with:\n      days: new\n    secrets: inherit")
        self.assertIn("needs: [gate, update, newday]", job("display"))
        self.assertIn("!cancelled() && needs.gate.outputs.run == 'true' && needs.update.outputs.push_rc == '0'", job("display"))
        self.assertNotIn("inputs.early", job("newday") + job("display"), "the 4:31 run too")
        self.assertIn('${DAYS:+--days "$DAYS"}', (ROOT / ".github/workflows/display-build.yml").read_text(encoding="utf-8"))

    def test_only_the_days_own_raw_files_are_read(self):
        another_day(self.raw.root, 2, 20.0)
        new = another_day(self.raw.root, 3, 30.0)
        site = self.build("one", self.without(new))
        got = []
        real = self.raw.download
        self.raw.download = lambda k, path: (got.append(k), real(k, path))[1]
        self.one(site, [new])
        scada = [k.split("/")[-1] for k in got if "UNIT_SCADA" in k]
        self.assertEqual(sorted(scada), [f"day-{new}__x.parquet", "month__t.parquet"], "not the other days' daily files")
        self.assertEqual(sum("DISPATCHPRICE" in k for k in got), 3, "a month's price file needs the month's prices")


class Pieces(unittest.TestCase):
    def test_one_more_day_in_a_span(self):
        for have, day in ((["2026-11-01", "2026-11-02"], "2026-11-03"), (["2026-11-01"], "2026-11-04"), (["2026-11-01", "2026-11-04"], "2026-11-02"),
                          (["2026-11-03"], "2026-10-30"), (["2026-11-01", "2026-11-02"], "2026-11-02"), ([], "2026-11-02"), (["2026-12-30"], "2027-01-02")):
            self.assertEqual(build.in_span(build.spans(have), day), build.spans(sorted({*have, day})), (have, day))

    def test_days_replaced_in_a_years_file(self):
        old = {"dates": ["a", "b", "c"], "x": [1, 2, 3], "mwh": {"coal": [10, 20, 30]}, "caps": [["2025-07-01", 5]] * 3, "method": "old"}
        new = {"dates": ["b"], "x": [9], "mwh": {"coal": [90]}, "caps": [["2025-07-01", 6]], "method": "new"}
        self.assertEqual(summary.replace_days(old, new, {"b"}), {"dates": ["a", "b", "c"], "x": [1, 9, 3], "mwh": {"coal": [10, 90, 30]}, "caps": [["2025-07-01", 6]], "method": "new"})
        self.assertEqual(summary.replace_days(old, {"dates": [], "x": [], "mwh": {"coal": []}}, {"b"}), {"dates": ["a", "c"], "x": [1, 3], "mwh": {"coal": [10, 30]}})
        self.assertEqual(summary.replace_days(None, new, {"b"}), new)


if __name__ == "__main__":
    unittest.main()
