"""AEMO's past forecasts beside what happened (scripts/display/more/forecast_record.py, nemdata/src/more/forecast_record.js),
on a made-up archive: nothing here asks AEMO for anything."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import nemweb  # noqa: E402
from display import build, more  # noqa: E402
from display.more import forecast_record as F  # noqa: E402

ROOT_URL = "https://nemweb.com.au/Data_Archive/Wholesale_Electricity/MMSDM/"
BASE = "https://nemweb.com.au/Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/"


def listing(url, names):
    path = url[len("https://nemweb.com.au"):]
    return "".join(f'  Tuesday, December 15, 2026  9:0{i % 10} AM {"&lt;dir&gt;" if size is None else size} '
                   f'<A HREF="{path}{n.replace("#", "%23")}{"/" if size is None else ""}">{n}</A><br>'
                   for i, (n, size) in enumerate(names)).encode()


class Web:
    """A made-up NEMWEB: the folders asked for, in order, and a clock."""

    def __init__(self, folders, at="2026-12-23 22:00", refuse=None, files=None):
        self.files = files or {}
        self.folders, self.asked, self.waits, self.at, self.refuse = folders, [], [], datetime.fromisoformat(at), refuse

    def get(self, url):
        self.asked.append(url)
        if self.refuse == len(self.asked):
            raise nemweb.Refused(url, 403)
        return listing(url, self.folders[url])

    def download(self, url, path):
        self.get(url) if url in self.folders else self.asked.append(url)
        if self.refuse == len(self.asked):
            raise nemweb.Refused(url, 429)
        data = self.files[url.replace("%23", "#")]
        Path(path).write_bytes(data)
        return len(data)

    def archive(self):
        return F.Archive(self.get, self.download, lambda: self.at, self.waits.append)


class Bucket:
    def __init__(self, docs=None):
        self.m = {k: json.dumps(v).encode() for k, v in (docs or {}).items()}

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v


def go(web, words, shard=(0, 1), bucket=None):
    with tempfile.TemporaryDirectory() as t:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            said = F.run(more.Context(words, shard, t, t, None, more.Site(bucket or Bucket(), F.PREFIX)), web.archive())
        return said, out.getvalue()


def every_run(first, last, column, missing=(), parts=1):
    """A table of every run from first to last, each forecasting how many hours ahead of the half hour it is (in demand: plus
    1000), so a forecast at 4 hours ahead should say 4. With rows to leave out: an intervention's, and a first attempt."""
    lines, t, add = [], datetime.fromisoformat(first), 1000 if column == "TOTALDEMAND" else 0
    head = f"I,PREDISPATCH,X,1,PREDISPATCHSEQNO,RUNNO,REGIONID,PERIODID,INTERVENTION,{column},LASTCHANGED,DATETIME,OTHER"
    while t <= datetime.fromisoformat(last):
        if t not in missing:
            day = t - timedelta(hours=4)   # the trading day, from 4 am
            seq = f"{day:%Y%m%d}{(day.hour * 60 + day.minute) // 30 + 1:02d}"
            over = datetime(day.year, day.month, day.day, 4) + timedelta(days=1 if day.hour * 60 + day.minute < 510 else 2)   # tomorrow's offers from 12:30 pm
            for region in build.REGIONS:
                end = t + timedelta(minutes=30)
                while end <= over:
                    ahead = (end - t).total_seconds() / 3600 - 0.5
                    when = f'"{end:%Y/%m/%d %H:%M:%S}"'
                    lines.append(f'D,PREDISPATCH,X,1,"{seq}",2,{region},01,0,{ahead + add},"x",{when},')
                    if region == "SA1":
                        lines.append(f'D,PREDISPATCH,X,1,"{seq}",2,{region},01,1,9999,"x",{when},')
                        lines.append(f'D,PREDISPATCH,X,1,"{seq}",1,{region},01,0,8888,"x",{when},')
                    end += timedelta(minutes=30)
        t += timedelta(minutes=30)
    out, n = [], -(-len(lines) // parts)
    for i in range(parts):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("P.CSV", "\r\n".join(["C,NEMP.WORLD,x", "I,PREDISPATCH,OTHER,1,A,B", "D,PREDISPATCH,OTHER,1,1,2", head, *lines[i * n:(i + 1) * n], "C,END OF REPORT"]) + "\r\n")
        out.append(b.getvalue())
    return out


def month_of_archive(folders, files, month, first, last, missing=(), parts=1):
    y, m = month.split("-")
    url = f"{ROOT_URL}{y}/MMSDM_{y}_{m}/MMSDM_Historical_Data_SQLLoader/PREDISP_ALL_DATA/"
    names = [("PUBLIC_ARCHIVE#PREDISPATCHCONSTRAINT#ALL#FILE01#x.zip", 5)]
    for table, column in (("PREDISPATCHPRICE", "RRP"), ("PREDISPATCHREGIONSUM", "TOTALDEMAND")):
        for i, data in enumerate(every_run(first, last, column, missing, parts if column == "RRP" else 1)):
            name = f"PUBLIC_ARCHIVE#{table}#ALL#FILE0{i + 1}#{y}{m}010000.zip"
            names.append((name, len(data)))
            files[url + name] = data
    folders[url] = names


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


class Months(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folders, cls.files = {}, {}
        month_of_archive(cls.folders, cls.files, "2026-01", "2026-01-30T00:00", "2026-01-31T23:30")
        gone = [datetime(2026, 2, 2, 10, 0), datetime(2026, 2, 2, 10, 30)]
        month_of_archive(cls.folders, cls.files, "2026-02", "2026-02-01T00:00", "2026-02-03T23:30", gone, parts=2)
        five = [float(i // 6) for i in range(288)]
        day = {"price": [*five[:7], None, *five[8:]], "demand": [1000.0 + v for v in five]}
        cls.docs = {f"day/{r}/2026-02-0{d}.json": day for r in build.REGIONS.values() for d in (1, 2)}
        cls.web, cls.bucket = Web(cls.folders, files=cls.files), Bucket(cls.docs)
        cls.said, cls.log = go(cls.web, ["months", "2026-02..2026-02"], bucket=cls.bucket)
        cls.sa = json.loads(cls.bucket.m["forecasts/sa/2026-02.json"])

    def at(self, k, h, day, clock):
        """The forecast at h hours ahead for the half hour ending then (24:00 as 00:00 the next day)."""
        t = datetime.fromisoformat(f"2026-02-{day:02d}T{clock}")
        return self.sa[k]["forecast"][str(h)][int((t - datetime(2026, 2, 1)).total_seconds()) // 1800 - 1]

    def test_requests(self):
        self.assertEqual([u.split("/")[-1].split("%23")[1:4] for u in self.web.asked],
                         [[], ["PREDISPATCHPRICE", "ALL", "FILE01"], ["PREDISPATCHREGIONSUM", "ALL", "FILE01"],
                          [], ["PREDISPATCHPRICE", "ALL", "FILE01"], ["PREDISPATCHPRICE", "ALL", "FILE02"], ["PREDISPATCHREGIONSUM", "ALL", "FILE01"]])
        self.assertEqual(self.web.waits, [2.0] * 6)
        self.assertEqual(self.said, "1 months, 7 requests to AEMO")
        self.assertEqual(sorted(k for k in self.bucket.m if k.startswith("forecasts/")), [f"forecasts/{r}/2026-02.json" for r in sorted(build.REGIONS.values())])

    def test_each_forecast_is_from_the_run_that_long_before(self):
        self.assertEqual((self.sa["half_hours"], self.sa["hours_ahead"], len(self.sa["price"]["forecast"]["24"])), (1344, [1, 4, 12, 24], 1344))
        for h in (1, 4, 12, 24):
            self.assertEqual((self.at("price", h, 1, "18:00"), self.at("demand", h, 1, "18:00")), (h, 1000 + h))
        self.assertEqual([self.at("price", h, 1, "00:30") for h in (1, 4, 12, 24)], [1, 4, 12, 24], "the month's first half hour, from the month before")
        self.assertEqual([self.at("price", 24, 2, c) for c in ("04:00", "04:30", "12:30", "13:00")], [24, None, None, 24], "no run a day before covers the morning")
        self.assertEqual([self.at("price", 12, 2, c) for c in ("04:30", "12:00", "23:30")], [12, 12, 12])

    def test_a_missing_run(self):
        self.assertEqual([self.at("price", 1, 2, c) for c in ("11:00", "11:30", "12:00", "12:30")], [1, 1.5, 2, 1])
        self.assertEqual(self.sa["older_run_used"]["price"]["1"], 2 + 54, "the two without their run, and those starting 01:00 on the 4th to 03:30 on the 5th, after the last run held")

    def test_what_happened(self):
        self.assertEqual(self.sa["price"]["actual"][:4], [0, None, 2, 3], "one of six missing")
        self.assertEqual((self.sa["demand"]["actual"][47], self.sa["demand"]["actual"][96]), (1047, None))

    def test_the_next_month_needs_only_its_own_files(self):
        folders, files = {}, {}
        month_of_archive(folders, files, "2026-02", "2026-02-26T00:00", "2026-02-28T23:30")
        month_of_archive(folders, files, "2026-03", "2026-03-01T00:00", "2026-03-02T23:30")
        b = Bucket({**self.docs, **{k.replace("2026-02-", "2026-03-"): v for k, v in self.docs.items()}, **{f"forecasts/{r}/2026-01.json": {"next_month": {"price": {}, "demand": {}}} for r in build.REGIONS.values()}})
        web = Web(folders, files=files)
        go(web, ["months", "2026-02..2026-02"], bucket=b)
        self.assertEqual(len(web.asked), 3)
        go(web, ["months", "2026-03..2026-03"], bucket=b)
        self.assertEqual(len(web.asked), 6)
        d = json.loads(b.m["forecasts/nsw/2026-03.json"])
        self.assertEqual([d["price"]["forecast"][h][:2] for h in ("1", "4", "12", "24")], [[1, 1], [4, 4], [12, 12], [24, 24]])

    def test_a_refusal_writes_nothing_more(self):
        web, b = Web(self.folders, refuse=5, files=self.files), Bucket(self.docs)
        with self.assertRaisesRegex(SystemExit, "refused.*429"):
            go(web, ["months", "2026-02..2026-02"], bucket=b)
        self.assertEqual((len(web.asked), [k for k in b.m if k.startswith("forecasts/")]), (5, []))

    def test_words(self):
        for w in ("2026-02", "2026-02..2026-01", "2025-01..2026-12"):
            with self.assertRaises(SystemExit):
                go(Web({}), ["months", w])


if __name__ == "__main__":
    unittest.main()
