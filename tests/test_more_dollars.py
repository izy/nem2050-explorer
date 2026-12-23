"""The consumer price index file (scripts/display/more/dollars.py) and the tool that uses it (nemdata/src/more/todays_dollars.js)."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import more  # noqa: E402
from display.more import dollars  # noqa: E402

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)


class Bucket:
    def __init__(self):
        self.m = {}

    def list(self, prefix=""):
        return {k: len(v) for k, v in self.m.items() if k.startswith(prefix)}

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v


def quarters(last="2026-Q3", first="2009-Q3"):
    out, q = {}, first
    while q <= last:
        out[q] = round(65 * 1.0068 ** len(out), 2)
        q = dollars.after(q)
    return out


def abs_csv(figures):
    head = "DATAFLOW,MEASURE: Measure,INDEX: Index,TSEST: Adjustment,REGION: Region,FREQ: Frequency,TIME_PERIOD: Time Period,OBS_VALUE"
    rows = [f"ABS:CPI_Q(1.0.0),1: Index Numbers,10001: All groups CPI,10: Original,50: Australia,Q: Quarterly,{q},{v}" for q, v in figures.items()]
    return "\n".join([head, "ABS:CPI_Q(1.0.0),2: Change,10001: All groups CPI,10: Original,50: Australia,Q: Quarterly,2026-Q3,1.3", *rows]) + "\n"


def rba_csv(figures):
    ends = {"1": "31/03", "2": "30/06", "3": "30/09", "4": "31/12"}
    rows = [f"{ends[q[-1]]}/{q[:4]},3.0,{v}" for q, v in figures.items()]
    return "\n".join(["G1 CONSUMER PRICE INFLATION", "Title,Year-ended inflation,Consumer price index", "", "Series ID,GCPIAGYP,GCPIAG", "30/06/1922,,1.93", *rows, "31/12/2026,,"]) + "\n"


class Index(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.b = Bucket()
        self.ctx = more.Context([], (0, 1), t.name, t.name, None, more.Site(self.b, dollars.PREFIX))

    def build(self, abs_says, rba_says, now=NOW):
        asked = []

        def fetch(url, accept=None):
            asked.append(url)
            says = abs_says if "abs.gov.au" in url else rba_says
            if isinstance(says, Exception):
                raise says
            return says
        with mock.patch.object(dollars, "fetch", fetch), mock.patch("builtins.print"):
            said = dollars.build(self.ctx, now)
        return said, len(asked), json.loads(self.b.m[dollars.KEY])

    def test_both_sources_give_the_same_file(self):
        q = quarters()
        _, asked, d = self.build(abs_csv(q), AssertionError("not asked"))
        self.assertEqual((asked, d["quarters"][0], d["newest_quarter"], len(d["index"]), d["index"][-1]), (1, "2009-Q3", "2026-Q3", 69, q["2026-Q3"]))
        self.b.m.clear()
        _, asked, r = self.build(dollars.Odd("HTTP 503"), rba_csv(q))
        self.assertEqual((asked, r["quarters"], r["index"]), (2, d["quarters"], d["index"]))
        self.assertIn("Reserve Bank", r["read_from"])

    def test_an_odd_answer_never_replaces_the_figures_held(self):
        self.build(abs_csv(quarters()), "")
        held = json.loads(self.b.m[dollars.KEY])
        gap, moved, short, future = quarters("2026-Q4"), {k: v * 1.01 for k, v in quarters("2026-Q4").items()}, quarters("2026-Q2"), quarters("2027-Q1")
        del gap["2015-Q2"]
        for odd in (gap, moved, short, future, {}, {**quarters("2026-Q3"), "2026-Q4": 200.0}):
            said, _, now = self.build(abs_csv(odd), "<html>not a table</html>")
            self.assertIn("kept", said)
            self.assertEqual({k: v for k, v in now.items() if k != "looked_at"}, {k: v for k, v in held.items() if k != "looked_at"})
        with self.assertRaises(RuntimeError), mock.patch("builtins.print"):   # three quarters on with nothing new: said loudly
            self.build("", "", NOW + timedelta(days=300))

    def test_a_new_quarter_is_added_and_looks_are_a_week_apart(self):
        self.build(abs_csv(quarters()), "")
        first = json.loads(self.b.m[dollars.KEY])
        with mock.patch.object(dollars, "build", side_effect=AssertionError("asked again too soon")):
            self.b.m[dollars.KEY] = json.dumps({**first, "looked_at": (datetime.now(timezone.utc) - timedelta(days=6)).isoformat()}).encode()
            self.assertIn("last looked", dollars.daily(self.ctx))
        _, _, same = self.build(abs_csv(quarters()), "", NOW + timedelta(days=8))
        self.assertEqual((same["built_at"], same["looked_at"][:10]), (first["built_at"], "2026-12-31"))
        _, _, d = self.build(abs_csv(quarters("2026-Q4")), "", NOW + timedelta(days=40))
        self.assertEqual((d["newest_quarter"], len(d["index"])), ("2026-Q4", 70))


if __name__ == "__main__":
    unittest.main()
