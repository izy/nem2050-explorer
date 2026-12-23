"""AEMO's past forecasts beside what happened (scripts/display/more/forecast_record.py, nemdata/src/more/forecast_record.js),
on a made-up archive: nothing here asks AEMO for anything."""
import contextlib
import io
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import nemweb  # noqa: E402
from display import more  # noqa: E402
from display.more import forecast_record as F  # noqa: E402

BASE = "https://nemweb.com.au/Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/"


def listing(url, names):
    path = url[len("https://nemweb.com.au"):]
    return "".join(f'  Tuesday, December 15, 2026  9:0{i % 10} AM {"&lt;dir&gt;" if size is None else size} '
                   f'<A HREF="{path}{n.replace("#", "%23")}{"/" if size is None else ""}">{n}</A><br>'
                   for i, (n, size) in enumerate(names)).encode()


class Web:
    """A made-up NEMWEB: the folders asked for, in order, and a clock."""

    def __init__(self, folders, at="2026-12-23 22:00", refuse=None):
        self.folders, self.asked, self.waits, self.at, self.refuse = folders, [], [], datetime.fromisoformat(at), refuse

    def get(self, url):
        self.asked.append(url)
        if self.refuse == len(self.asked):
            raise nemweb.Refused(url, 403)
        return listing(url, self.folders[url])

    def archive(self):
        return F.Archive(self.get, None, lambda: self.at, self.waits.append)


def go(web, words, shard=(0, 1)):
    with tempfile.TemporaryDirectory() as t:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            said = F.run(more.Context(words, shard, t, t, None, more.Site(None, F.PREFIX)), web.archive())
        return said, out.getvalue()


FOLDERS = {BASE: [("CTL", None), ("DATA", None), ("INDEXES", None), ("PREDISP_ALL_DATA", None), ("readme.txt", 10)],
           BASE + "DATA/": [("PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip", 5), ("PUBLIC_ARCHIVE#PREDISPATCHPRICE_D#FILE01#202611010000.zip", 1234567)],
           BASE + "PREDISP_ALL_DATA/": [("PUBLIC_ARCHIVE#PREDISPATCHPRICE#FILE01#202611010000.zip", 45678901)]}


class Look(unittest.TestCase):
    def test_names_and_sizes_once_each(self):
        web = Web(FOLDERS)
        said, out = go(web, ["look", "2026-11"])
        self.assertEqual(web.asked, [BASE, BASE + "DATA/", BASE + "PREDISP_ALL_DATA/"])
        self.assertEqual(web.waits, [2.0, 2.0])
        self.assertIn("PUBLIC_ARCHIVE#PREDISPATCHPRICE#FILE01#202611010000.zip  45,678,901 bytes", out)
        self.assertNotIn("DISPATCHPRICE#FILE01", out.replace("PREDISPATCHPRICE", ""))
        self.assertEqual(said, "2 files of pre-dispatch listed, 3 requests")

    def test_a_refusal_and_the_quiet_hours_stop_it(self):
        web = Web(FOLDERS, refuse=2)
        with self.assertRaisesRegex(SystemExit, "refused.*403.*stopped"):
            go(web, ["look", "2026-11"])
        self.assertEqual(len(web.asked), 2)
        for at, asked in (("2026-12-24 00:45", 0), ("2026-12-24 03:44", 0), ("2026-12-24 07:00", 0), ("2026-12-24 03:45", 3), ("2026-12-24 00:29", 3)):
            web = Web(FOLDERS, at)
            try:
                go(web, ["look", "2026-11"])
            except SystemExit as e:
                self.assertIn("quiet hours", str(e))
            self.assertEqual(len(web.asked), asked, at)

    def test_one_job_only(self):
        web = Web(FOLDERS)
        for words, shard in ((["look", "2026-11"], (0, 2)), (["look"], (0, 1)), ([], (0, 1)), (["look", "2026-13"], (0, 1))):
            with self.assertRaises(SystemExit):
                go(web, words, shard)
        self.assertEqual(web.asked, [])


if __name__ == "__main__":
    unittest.main()
