"""The question box's tables (scripts/display/ask.py): sums worked out ahead of time from the data site's own
day and price files and AEMO's interconnector results, so the /ask page answers in the visitor's browser."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import ask, ask_check, build  # noqa: E402


def day_file(day: str, price, wind, solar, missing=(), rooftop=True) -> dict:
    out = {g: [0.0] * 288 for g in build.GROUPS}
    out["coal"] = [600.0] * 288
    out["wind"], out["solar"] = list(wind), list(solar)
    for i in missing:
        for g in build.GROUPS:
            out[g][i] = None
    d = {"region": "NSW1", "date": day, "first_interval_end": f"{day}T00:05", "price": list(price), "demand": [1000.0] * 288,
         "output": out, "rooftop_solar": {"mw": [100.0] * 48} if rooftop else None}
    if missing:
        d["output_missing"] = list(missing)
    return d


def make(tmp: str):
    import duckdb

    con = duckdb.connect()
    raw = os.path.join(tmp, "raw")

    def write(sql: str, table: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(raw, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    # The price cap: $17,500 from July 2024, $18,600 from July 2025 (an older version of that row said otherwise).
    write("""SELECT * FROM (VALUES (TIMESTAMP '2024-07-01', 1, 17500.0), (TIMESTAMP '2025-07-01', 1, 99999.0), (TIMESTAMP '2025-07-01', 2, 18600.0))
             v(EFFECTIVEDATE, VERSIONNO, VOLL)""", "MARKET_PRICE_THRESHOLDS", "snapshot=2025-08")
    # A link on 31 July 2025: 500 MW at its limit for the first 100 intervals, then 300 MW back at its limit; the last
    # interval (ending at midnight) is in August's file. An intervention run and an older copy don't count.
    t = "SELECT TIMESTAMP '2025-07-31 00:05:00' + INTERVAL (i * 5) MINUTE AS t, i FROM range(288) r(i)"
    rows = f"""SELECT t AS SETTLEMENTDATE, 'NSW1-QLD1' AS INTERCONNECTORID, 0 AS INTERVENTION,
                      CASE WHEN i < 100 THEN 500.0 ELSE -300.0 END AS MWFLOW, 500.5 AS EXPORTLIMIT,
                      CASE WHEN i < 100 THEN -1000.0 ELSE -300.0 END AS IMPORTLIMIT, TIMESTAMP '2025-08-02' AS LASTCHANGED FROM ({t})"""
    write(f"SELECT * FROM ({rows}) WHERE SETTLEMENTDATE < TIMESTAMP '2025-08-01'", "DISPATCHINTERCONNECTORRES", "month=2025-07")
    write(f"SELECT * FROM ({rows}) WHERE SETTLEMENTDATE >= TIMESTAMP '2025-08-01'", "DISPATCHINTERCONNECTORRES", "month=2025-08")
    write("""SELECT TIMESTAMP '2025-07-31 12:00:00' AS SETTLEMENTDATE, 'NSW1-QLD1' AS INTERCONNECTORID, 1 AS INTERVENTION, 9999.0 AS MWFLOW,
                    500.5 AS EXPORTLIMIT, -300.0 AS IMPORTLIMIT, TIMESTAMP '2025-08-03' AS LASTCHANGED
             UNION ALL SELECT TIMESTAMP '2025-07-31 12:00:00', 'NSW1-QLD1', 0, 9999.0, 500.5, -300.0, TIMESTAMP '2025-08-01'""",
          "DISPATCHINTERCONNECTORRES", "month=2025-07", "older.parquet")

    site = r2.LocalBucket(os.path.join(tmp, "site"))
    put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
    price = [-10.0] * 24 + [500.0] * 12 + [100.0] * 252
    price[100] = 18600.0
    put("day/nsw/2025-07-01.json", day_file("2025-07-01", price, [50.0] * 144 + [150.0] * 144,
                                            [0.0] * 72 + [200.0] * 144 + [0.0] * 72, missing=[287]))
    put("day/nsw/2025-08-01.json", day_file("2025-08-01", [80.0] * 288, [0.0] * 288, [0.0] * 288, rooftop=False))
    put("price/nsw/2025-07.json", {"avg5": [180.0, None, 120.0], "weighted": [200.0, 150.0, None], "energy": [10.0, 30.0, 5.0]})
    put("ask/fleet.json", {"fleet": {"NSW1": {"wind": [["2020-01-01", 1000.0]], "solar": [["2025-07-01", 400.0]]}}})
    put("index.json", {"links": {"nsw1-qld1": {"id": "NSW1-QLD1", "from": "NSW1", "to": "QLD1"}}})
    put("status.json", {"latest_day": "2025-08-01"})
    put("ask/stations/2025.json", {"year": 2025})
    return r2.LocalBucket(raw), site


class Ask(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        read, cls.site = make(cls.tmp.name)
        cls.rec = ask.run(read, cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))
        cls.files = {k: json.loads(cls.site.get_bytes(k)) for k in cls.site.list("ask/")}
        cls.jul = cls.files["ask/region/nsw/2025.json"]["months"]["2025-07"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_files_fit_the_data_route(self):
        self.assertEqual(sorted(self.files), ["ask/fleet.json", "ask/index.json", "ask/link/nsw1-qld1/2025.json", "ask/region/nsw/2025.json",
                                              "ask/stations/2025.json"])
        self.assertTrue(all(build.SITE_KEYS.match(k) for k in self.files))
        self.assertEqual(sorted(self.files["ask/region/nsw/2025.json"]["months"]), ["2025-07", "2025-08"])

    def test_prices_from_the_price_file(self):
        j = self.jul
        self.assertEqual((j["pdays"], j["p5"]), (2, 300.0), "complete days only")
        self.assertEqual((j["pe"], j["e"]), (200.0 * 10 + 150.0 * 30, 40.0), "weighted by demand, as on the prices page")

    def test_how_often_the_price_was_low_high_or_at_the_cap(self):
        j = self.jul
        self.assertEqual((j["days"], j["n"], j["neg"], j["high"], j["cap"]), (1, 288, 24, 13, 1),
                         "the cap in force is $18,600 (the newest version of July 2025's row)")
        self.assertEqual(j["psum"], round(-10 * 24 + 500 * 12 + 100 * 251 + 18600, 2))

    def test_energy_from_each_fuel(self):
        j = self.jul
        self.assertEqual(j["nout"], 287, "the interval with no output figures is left out")
        self.assertEqual((j["mwh"]["coal"], j["mwh"]["wind"], j["mwh"]["solar"]), (600 * 287 / 12, (50 * 144 + 150 * 143) / 12, 200 * 144 / 12))
        self.assertEqual((j["roof"], j["rdays"]), (2400.0, 1))
        aug = self.files["ask/region/nsw/2025.json"]["months"]["2025-08"]
        self.assertEqual((aug["rdays"], aug["roof"], aug["pdays"]), (0, 0.0, 0), "no rooftop estimate and no price file that month")

    def test_wind_and_solar_shares_in_one_percent_steps(self):
        s = self.jul["share"]
        self.assertEqual([x[:2] for x in s["wind"]["demand"]], [[5, 144], [15, 143]])
        self.assertEqual([x[:2] for x in s["wind"]["capacity"]], [[5, 144], [15, 143]], "1,000 MW of wind farms")
        self.assertEqual([x[:2] for x in s["solar"]["capacity"]], [[0, 143], [50, 144]], "400 MW of solar farms")
        self.assertEqual([x[:2] for x in s["both"]["demand"]], [[5, 72], [15, 71], [25, 72], [35, 72]])
        self.assertEqual(s["wind"]["demand"][0][2], round(-10 * 24 + 500 * 12 + 100 * 107 + 18600, 2), "the sum of the prices in that step")
        self.assertEqual(ask.step(1000.0, 1000.0), 100)
        self.assertEqual(ask.step(2500.0, 1000.0), 100, "100% or more")
        self.assertEqual(ask.step(99.99, 1000.0), 9)

    def test_interconnectors(self):
        f = self.files["ask/link/nsw1-qld1/2025.json"]
        self.assertEqual((f["link"], f["from"], f["to"]), ("NSW1-QLD1", "NSW1", "QLD1"))
        self.assertEqual(f["months"]["2025-07"], {"n": 288, "fwd": round(500 * 100 / 12, 1), "back": 300 * 188 / 12, "at_fwd": 100, "at_back": 188},
                         "with the midnight interval from August's file; the older copy and the intervention run don't count")
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "store", "parquet", "DISPATCHINTERCONNECTORRES", "version=1", "month=2025-07",
                                                     "data.parquet")), "removed once read")

    def test_the_index(self):
        i = self.files["ask/index.json"]
        self.assertEqual(i["regions"]["nsw"]["days"], {"first": "2025-07", "last": "2025-08"})
        self.assertEqual(i["regions"]["nsw"]["prices"], {"first": "2025-07", "last": "2025-07"})
        self.assertEqual((i["links"]["nsw1-qld1"]["first"], i["links"]["nsw1-qld1"]["from"]), ("2025-07", "NSW1"))
        self.assertEqual((i["stations"], i["newest_day"]), ([2025], "2025-08-01"))
        self.assertEqual(i["caps"], [["2024-07-01", 17500.0], ["2025-07-01", 18600.0]])

    def test_a_month_rebuilt_keeps_the_rest_of_the_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            read, site = make(tmp)
            ask.run(read, site, os.path.join(tmp, "s1"), os.path.join(tmp, "o"))
            site.put_bytes("day/nsw/2025-08-01.json", json.dumps(day_file("2025-08-01", [90.0] * 288, [0.0] * 288, [0.0] * 288)).encode())
            ask.run(read, site, os.path.join(tmp, "s2"), os.path.join(tmp, "o"), months=["2025-08"])
            ms = json.loads(site.get_bytes("ask/region/nsw/2025.json"))["months"]
            self.assertEqual((ms["2025-07"]["n"], ms["2025-08"]["psum"]), (288, 90.0 * 288))


class Check(unittest.TestCase):
    """The check runs the page's own code (ask-core.js, in Node) on the tables and compares it with DuckDB."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        read, cls.site = make(cls.tmp.name)
        ask.run(read, cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_page_code_answers_from_the_tables(self):
        qs = [{"type": "price", "region": "nsw", "from": "2025-07", "to": "2025-07"},
              {"type": "often", "region": "nsw", "from": "2025-07", "to": "2025-08"},
              {"type": "when", "region": "nsw", "from": "2025-07", "to": "2025-07", "source": "wind", "dir": "below", "pct": 10, "base": "capacity"},
              {"type": "mix", "region": "nsw", "from": "2025-07", "to": "2025-07"},
              {"type": "link", "link": "nsw1-qld1", "link_id": "NSW1-QLD1", "from": "2025-07", "to": "2025-07"},
              {"type": "price", "region": "nsw", "from": "2024-01", "to": "2024-01"}]
        got = ask_check.site_answers(qs, self.site)
        self.assertEqual((got[0]["numbers"]["avg"], got[0]["numbers"]["weighted"]), (150.0, 6500 / 40))
        self.assertEqual(got[0]["sentence"], "In New South Wales in July 2025, the wholesale price averaged $150.00 per MWh across every 5 minutes, "
                                             "and $162.50 per MWh weighted by the region's demand.")
        self.assertEqual((got[1]["numbers"]["n"], got[1]["numbers"]["neg"], got[1]["numbers"]["cap"]), (576, 24, 1), "both months")
        self.assertEqual((got[2]["numbers"]["n_when"], got[2]["numbers"]["n_all"]), (144, 287))
        self.assertEqual(round(got[3]["numbers"]["share"]["coal"], 6), round(100 * 14350 / (14350 + 2387.5 + 2400 + 2400), 6), "rooftop included")
        self.assertEqual((got[4]["numbers"]["n"], round(got[4]["numbers"]["at_fwd_pct"], 6)), (288, round(100 * 100 / 288, 6)))
        self.assertFalse(got[5]["ok"], "nothing on hand")
        self.assertEqual(got[5]["sentence"], "No price figures are on hand for that period.")

    def test_figures_agree_to_the_last_figure_shown(self):
        self.assertEqual(ask_check.compare({"avg": 118.424, "weighted": 120.0}, {"avg": 118.4249, "weighted": 120.004}), (True, True, []))
        same, within, why = ask_check.compare({"avg": 118.43}, {"avg": 118.42})
        self.assertEqual((same, within), (False, True), "a cent either way: the day files round each price")
        same, within, why = ask_check.compare({"avg": 118.45}, {"avg": 118.42})
        self.assertEqual((same, within, why), (False, False, ["avg: 118.45 against 118.42"]))
        self.assertEqual(ask_check.compare(None, None)[:2], (True, True), "nothing on hand on both sides")
        self.assertFalse(ask_check.compare(None, {"avg": 1.0})[1])
        self.assertTrue(ask_check.compare({"share": {"coal": 50.0, "roof": 0.0}, "gwh": {"coal": 1234.0}, "rooftop": False},
                                          {"share": {"coal": 50.04}, "gwh": {"coal": 1.23}, "rooftop": False})[1])

    def test_the_questions_cover_every_type_and_the_edges(self):
        import random

        index = {"regions": {r: {"days": {"first": "2010-11", "last": "2026-12"}, "prices": {"first": "2009-07", "last": "2026-12"}}
                             for r in ("nsw", "qld", "sa", "tas", "vic")},
                 "links": {"nsw1-qld1": {"id": "NSW1-QLD1", "first": "2009-07", "last": "2026-12"}}, "newest_day": "2026-12-18"}
        st = {"year": 2022, "stations": [{"id": "A", "n": 10}, {"id": "B", "n": 0}]}
        qs = ask_check.make_questions(random.Random(7), 50, index, st)
        self.assertEqual(len(qs), 50)
        self.assertEqual({q["type"] for q in qs}, {"price", "when", "often", "mix", "station", "link"})
        edges = {q.get("edge") for q in qs} - {None}
        self.assertEqual(len(edges), 5, edges)
        self.assertTrue(all(q["station"] == "A" for q in qs if q["type"] == "station"), "only stations with readings")
        scada = {(q["from"], q["to"]) for q in qs if q["type"] in ("when", "mix")}
        self.assertLessEqual(len(scada), 5, "a few shared months and one year of unit output")


if __name__ == "__main__":
    unittest.main()
