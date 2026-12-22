"""The one-off job that fills rooftop solar for days before the collectors kept it (scripts/display/rooftop_fill.py)."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from aemo import nemweb, r2  # noqa: E402
from display import build, rooftop_fill as rf  # noqa: E402

REG = ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")


def zipped(name, data):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, data)
    return b.getvalue()


def half(end, kind="MEASUREMENT", blank=()):
    v = lambda r: "" if r in blank else str(end.day * 100 + end.hour + end.minute / 60 + (0.5 if kind == "SATELLITE" else 0))  # noqa: E731
    rows = [f'D,ROOFTOP,ACTUAL,2,"{end:%Y/%m/%d %H:%M}:00",{r},{v(r)},1,{kind},"x"' for r in REG]
    return zipped("R.CSV", "\r\n".join(["C,X", "I,ROOFTOP,ACTUAL,2,INTERVAL_DATETIME,REGIONID,POWER,QI,TYPE,LASTCHANGED", *rows, "C,END"]))


class Fill(unittest.TestCase):
    """1 to 4 December: a bundle whose week ends on the 2nd at 11 pm, then half-hour files."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.site = r2.LocalBucket(self.tmp.name)
        put = lambda k, d: self.site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        put("live/status.json", {"off": False, "paused": None}), put("_collect/status.json", {"stopped": None}), put("status.json", {})
        buf, first = io.BytesIO(), datetime(2026, 11, 26)
        with zipfile.ZipFile(buf, "w") as z:
            for k in range(336):
                at = first + timedelta(minutes=30 * k)
                z.writestr(f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{at:%Y%m%d%H%M%S}_{k:016d}.zip", half(at - timedelta(minutes=30)))
        self.files = {rf.WEEKS + "PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_20261126.zip": buf.getvalue(), rf.WEEKS + "PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_20261119.zip": b"not wanted"}
        end = datetime(2026, 12, 2, 23, 30)
        while end <= datetime(2026, 12, 5):
            for kind in ("MEASUREMENT", "SATELLITE"):
                self.files[f"{rf.FOLDER}PUBLIC_ROOFTOP_PV_ACTUAL_{kind}_{end + timedelta(minutes=30):%Y%m%d%H%M%S}_0000000555000001.zip"] = half(end, kind, ("SA1",) if kind == "MEASUREMENT" and end == datetime(2026, 12, 3, 12) else ())
            end += timedelta(minutes=30)
        self.clock, self.asked, self.writes = [datetime(2026, 12, 22, 21, 3, 20, tzinfo=timezone.utc)], [], []
        write = self.site.put_bytes
        self.site.put_bytes = lambda k, d: (self.writes.append(self.clock[0].timestamp() % 300), write(k, d))[1]

    def sleep(self, s):
        self.clock[0] += timedelta(seconds=s)

    def fetch(self, url, refuse=None, fail=()):
        self.asked.append((self.clock[0], url))
        self.clock[0] += timedelta(seconds=0.4)
        if refuse is not None and len(self.asked) == refuse:
            raise nemweb.Refused(url, 403)
        if len(self.asked) in fail:
            raise RuntimeError("timed out")
        if url.endswith("/"):
            return "".join(f'Wednesday, December 23, 2026  5:33 AM        552 <A HREF="/{u.removeprefix(nemweb.HOST)}">{u.rsplit("/", 1)[-1]}</A><br>' for u in sorted(self.files) if u.startswith(url)).encode()
        return self.files[url]

    def run_it(self, **kw):
        f = {k: kw.pop(k) for k in ("refuse", "fail") if k in kw}
        return rf.run(self.site, "2026-12-01", "2026-12-04", fetch=lambda u: self.fetch(u, **f), sleep=self.sleep, now=lambda: self.clock[0], **kw)

    def doc(self, d):
        return json.loads(self.site.get_bytes(f"_collect/rooftop/2026-12-0{d}.json"))

    def test_every_half_hour_in_its_place(self):
        rec = self.run_it()
        self.assertEqual((rec["missing_before"], rec["missing_after"], rec["bundles"], rec["refused"], rec["failed"], len(rec["whole_days"])), (192, 0, 1, None, [], 4))
        self.assertEqual(rec["requests"], 2 + 1 + 98 + 1, "two listings, one bundle, a file each for what it lacks, and one satellite file")
        self.assertEqual(self.doc(1)["measurement"]["nsw"][:2] + self.doc(1)["measurement"]["nsw"][-1:], [100.5, 101.0, 200.0], "the half hour ending at midnight is the day's last")
        three = self.doc(3)
        self.assertEqual((three["measurement"]["sa"][23], three["satellite"]["sa"][23], three["measurement"]["vic"][23], three["satellite"]["sa"][22]), (None, 312.5, 312.0, None), "the satellite estimate for the blank only")
        got = build.collected_rooftop(self.site, [date(2026, 12, d) for d in range(1, 5)])
        self.assertEqual((len(got), got[("sa", date(2026, 12, 3))][23]), (20, 312.5), "the builds find all four days whole")

    def test_one_at_a_time_with_a_pause_and_clear_of_the_collectors(self):
        self.run_it()
        gaps = [(b[0] - a[0]).total_seconds() for a, b in zip(self.asked, self.asked[1:])]
        self.assertGreaterEqual(min(gaps), 2.0)
        self.assertTrue(self.writes and all(rf.SAFE[0] <= s <= rf.SAFE[1] for s in self.writes), self.writes)

    def test_a_figure_that_is_there_stays(self):
        d = rf.blank(date(2026, 12, 4))
        d["measurement"]["qld"][47] = 9.9
        self.site.put_bytes("_collect/rooftop/2026-12-04.json", json.dumps(d).encode())
        rec = self.run_it()
        self.assertEqual((self.doc(4)["measurement"]["qld"][47], rec["differ_from_held"], rec["missing_after"]), (9.9, 1, 0))

    def test_a_refusal_stops_it_and_keeps_what_it_has(self):
        rec = self.run_it(refuse=10)
        self.assertEqual((len(self.asked), rec["refused"]["code"], rec["stopped"]), (10, 403, "AEMO refused a request"))
        self.assertGreater(rec["filled"], 0)
        self.assertEqual(self.doc(1)["measurement"]["nsw"][0], 100.5)

    def test_failures_and_limits(self):
        rec = self.run_it(fail=(7, 20))
        self.assertEqual((len(rec["failed"]), rec["missing_after"], len(self.asked)), (2, 2, 102), "a file that fails is left, not asked for again")
        self.asked.clear()
        rec = self.run_it(fail=range(3, 99))
        self.assertEqual((len(self.asked), rec["stopped"]), (2 + 2, None), "only what is still missing is asked for")

    def test_five_failures_in_a_row(self):
        rec = self.run_it(fail=range(4, 200))
        self.assertEqual((len(self.asked), rec["stopped"]), (8, "after failures in a row"))
        self.asked.clear()
        self.assertEqual((self.run_it(most=6)["stopped"], len(self.asked)), ("at the number of requests allowed", 6))

    def test_nothing_while_switched_off_or_refused(self):
        for k, d in (("live/status.json", {"paused": "x"}), ("_collect/status.json", {"stopped": {"status": 403}}), ("status.json", {"aemo_refusal": {"code": 403}}), ("_collect/off.json", {"off": True})):
            was = self.site.get_bytes(k) if k in self.site.list(k) else None
            self.site.put_bytes(k, json.dumps(d).encode())
            self.assertEqual((self.run_it()["requests"], self.asked), (0, []), k)
            self.site.put_bytes(k, was or b"{}")


if __name__ == "__main__":
    unittest.main()
