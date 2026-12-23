"""Audit part A (scripts/display/audit.py): coverage, balance, limits, nulls and agreement over the public files."""
import json
import random
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import audit, build, stats  # noqa: E402


def day(d, price=None, gap=0.0):
    out = {g: [0.0] * 288 for g in build.GROUPS}
    out["coal"] = [900.0] * 288
    return {"date": d, "first_interval_end": f"{d}T00:05", "price": price or [50.0] * 288, "demand": [1000.0 - gap] * 288,
            "net_imports": [120.0] * 288, "charging": [-20.0] * 288, "output": out}


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        put("status.json", {"latest_day": "2010-11-03"})
        put("index.json", {"gaps": {}, "links": {"v-sa": {"id": "V-SA", "first": "2010-11-01", "last": "2010-11-02"}}})
        for r in ("nsw", "qld", "sa", "tas", "vic"):
            for d in ("2010-11-01", "2010-11-02", "2010-11-03"):
                if (r, d) == ("tas", "2010-11-02"):
                    continue  # a day unaccounted for
                p = [50.0] * 288
                if (r, d) == ("sa", "2010-11-03"):
                    p[10] = 99999.0  # above the cap
                put(f"day/{r}/{d}.json", day(d, p, gap=300.0 if (r, d) == ("vic", "2010-11-01") else 0.0))
            for m in ("2009-07",) + tuple(audit.months_between("2009-08", "2010-11")):
                put(f"price/{r}/{m}.json", {"first_day": f"{m}-01", "avg5": [50.0] * 31, "max5": [50.0] * 31, "min5": [50.0] * 31})
            put(f"summary/{r}/2010.json", {"dates": ["2010-11-01"], "price_avg": [50.0], "demand_avg": [1000.0], "below_0": [0], "caps": [["2010-07-01", 12500.0]]})
        put("price/sa/2010-11.json", {"first_day": "2010-11-01", "avg5": [50.0, 50.0, 49.0], "max5": [50.0] * 3, "min5": [50.0] * 3})
        put("link/v-sa/2010-11-01.json", {"flow": [100.0] * 287 + [600.0], "export_limit": [500.0] * 288, "import_limit": [-500.0] * 288})
        put("link/v-sa/2010-11-02.json", {"flow": [100.0] * 288, "export_limit": [500.0] * 288, "import_limit": [-500.0] * 288})
        put("record/curtailment.json", {"kinds": ["wind"], "by_year": {"2024": {"SA1": {"wind": {"curtailed_gwh": 1.0}}, "NEM": {"wind": {"curtailed_gwh": 1.0}}}}})
        put("record/built.json", {"units": [{"first_generated": "2011-04-05", "kind": "wind", "added_mw": 47.0}], "by_year": {"2011": {"wind": 50.0}}})
        cls.rec = audit.run(site, os.path.join(cls.tmp.name, "out"), mode="full", seed=1)
        cls.site = site

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_written_where_the_data_route_serves_it(self):
        for k in ("audit/latest.json", "audit/2010-11-03.json"):
            self.assertRegex(k, build.SITE_KEYS)
            self.assertTrue(self.site.get_bytes(k))

    def test_coverage(self):
        c = self.rec["checks"]["coverage"]
        self.assertEqual(c["regions"]["tas"]["missing"], ["2010-11-02"])
        self.assertFalse(c["pass"])

    def test_the_price_setters_are_there_and_the_live_answer_has_them(self):
        import random
        with tempfile.TemporaryDirectory() as tmp:
            site = r2.LocalBucket(tmp)
            put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
            for m in ("2026-10", "2026-11"):
                put(f"setters/day/sa/{m}.json", {"days": {f"{m}-{d:02d}": "02" * 280 + "--" * 5 + "00" * 3 for d in range(1, 31)}})
                put(f"setters/units/sa/{m}.json", {"days": {}})
            put("setters/index.json", {"newest": "2026-11"})
            put("setters/day/sa/2026-12.json", {"days": {"2026-12-01": "02" * 48 + "--" * 240}})   # the last trading day's end: not a month to ask about
            asked = []

            def ask(url, tool, q, n=283):
                asked.append((tool, q))
                first = (q["page"] - 1) * audit.SETTER_DAYS_A_PAGE + 1
                return {"answer": {"days": [{"date": f"{q['month']}-{d:02d}", "intervals": [0] * n} for d in range(first, first + 4)]}}
            check = lambda a, url="u": audit.price_setters(site, site.list(""), random.Random(3), url, a)  # noqa: E731
            r = check(ask)
            self.assertEqual((r["pass"], r["files"], r["missing"], [x["answered"] for x in r["asked"]]), (True, 2, 0, [283, 283]))
            self.assertEqual({t for t, _ in asked}, {"who_set_the_price"})
            self.assertEqual(asked[0][1]["month"], "2026-11", "the newest month, and one at random")
            self.assertFalse(check(lambda *a: ask(*a, n=0))["pass"], "an empty day")
            self.assertTrue(check(None, None)["pass"], "the files alone, where there is no server to ask")
            put("setters/day/vic/2026-10.json", {"days": {}})
            r = check(None, None)
            self.assertEqual((r["pass"], r["examples"]), (False, ["vic/2026-10.json"]), "a month without its unit file")

    def test_limits(self):
        lim = self.rec["checks"]["limits"]
        self.assertEqual(lim["prices"]["sa"]["prices_outside"], 1)
        self.assertEqual(lim["links"]["v-sa"]["beyond"], 1)
        self.assertEqual(lim["links"]["v-sa"]["most_over"], 100.0)
        self.assertFalse(lim["pass"], "a price above the cap fails; flows past limits are recorded only")

    def test_statistics_left_behind_by_the_bid_files_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = r2.LocalBucket(tmp)
            put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
            unit = {"slug": "pump1", "duid": "PUMP1", "station": "A Pump", "region": "QLD1", "type": "LOAD", "fuel": "hydro", "demand_response": False,
                    "first_day": "2020-10-01", "days": 31, "price_file": "/data/bids/price/qld/2020-10.json", "target": [-100.0] * 144 + [0.0] * 8784, "bids": {}}
            price = {"price": [40.0] * 8928, "trading_price": [40.0] * 1488}
            put("bids/unit/pump1/2020-10.json", unit)
            put("bids/price/qld/2020-10.json", price)
            put("bids/stats/index.json", {"months": ["2020-10"]})
            now = {k: v for k, v in stats.unit_stats(unit, price, None).items() if not k.startswith("_")}
            put("bids/stats/2020-10.json", {"units": [now]})
            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(now["revenue"], -48167)
                self.assertEqual({k: v for k, v in audit.statistics_check(site, random.Random(1), pool).items() if k != "examples"}, {"months": 1, "compared": 1, "differ": 0, "missing": 0, "pass": True})
                put("bids/stats/2020-10.json", {"units": [{**now, "demand_response": True, "energy_mwh": now["consumed_mwh"], "consumed_mwh": 0, "revenue": 48000}]})
                old = audit.statistics_check(site, random.Random(1), pool)
                self.assertFalse(old["pass"])
                self.assertEqual(old["examples"], [{"month": "2020-10", "unit": "PUMP1", "fields": ["demand_response", "energy_mwh", "consumed_mwh", "revenue"]}])
                site.delete(["bids/unit/pump1/2020-10.json"])
                self.assertEqual(audit.statistics_check(site, random.Random(1), pool)["missing"], 1)

    def test_balance(self):
        b = self.rec["checks"]["balance"]["spread_mw"]
        self.assertEqual(b["nsw"]["max"], 0.0, "900 + 120 - 20 - 1000")
        self.assertEqual(b["vic"]["max"], 300.0)
        self.assertEqual(self.rec["proposed_tolerance_mw"]["vic"], 300)

    def test_agreement(self):
        a = self.rec["checks"]["agreement"]
        self.assertIn(["2010-11-03", ["price file plain average", "price file highest or lowest"]], a["days"]["sa"])
        self.assertEqual(a["record"]["built"], ["2011 wind"])
        self.assertFalse(a["pass"])


if __name__ == "__main__":
    unittest.main()


class Recomputed(unittest.TestCase):
    """The build's own code run again on the raw tables gives the published files exactly; a changed file is caught."""

    def test_exact_match_and_a_change_caught(self):
        import random
        sys.path.insert(0, str(ROOT / "tests"))
        from test_display_build import NOW, make_raw

        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            rec = audit.recompute(raw, site, os.path.join(t, "audit"), random.Random(1), months_n=1, days_n=30, skip_newest=0)
            self.assertGreater(rec["compared"], 0)
            self.assertEqual(rec["fields"], {}, rec["differ"])
            self.assertTrue(rec["pass"])
            key = next(k for k in site.list("day/"))
            doc = json.loads(site.get_bytes(key))
            doc["price"][0] = (doc["price"][0] or 0) + 0.01
            site.put_bytes(key, json.dumps(doc).encode())
            rec = audit.recompute(raw, site, os.path.join(t, "audit"), random.Random(1), months_n=1, days_n=30, skip_newest=0)
            self.assertEqual(rec["fields"].get("price"), 1)
            self.assertEqual(rec["differ"][0][1]["price"]["positions"], 1)
            self.assertEqual(rec["differ"][0][1]["price"]["largest"], 0.01, "prices match to the cent")
            self.assertFalse(rec["pass"])

    def test_one_step_of_the_last_digit_is_the_same_figure(self):
        self.assertEqual(audit.differences({"output": {"coal": [100.1]}}, {"output": {"coal": [100.2]}}), [])
        self.assertEqual(audit.differences({"output": {"coal": [100.1]}}, {"output": {"coal": [100.3]}}), ["output"])
        self.assertEqual(audit.differences({"price": [50.01]}, {"price": [50.02]}), ["price"], "prices to the cent")
        self.assertEqual(audit.last_digit_steps({"output": {"coal": [1.0, 2.0]}}, {"output": {"coal": [1.1, 2.0]}}), 1)

    def test_a_field_added_later_counts_as_its_default(self):
        self.assertEqual(audit.differences({"price": [1]}, {"price": [1], "provisional": False}), [])
        self.assertEqual(audit.differences({"price": [1]}, {"price": [1], "provisional": True}), ["provisional"])
        self.assertEqual(audit.detail({"coal": [1, 2], "gas": [3]}, {"coal": [1, 5], "gas": [3]}), {"coal": {"positions": 1, "largest": 3, "length": [2, 2]}})


class Change(unittest.TestCase):
    def test_the_daily_records_are_summed_up(self):
        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            raw.put_bytes("runs/daily/2026-12/101.json", json.dumps({"market_date": "2026-12-18", "exit_code": 0, "surprises": [{"table": "DISPATCHLOAD"}], "problems": [1, 2],
                                                                     "monthly": [{"month": "2026-11", "summary": "2026-11: archive replaced daily files", "problems": []}]}).encode())
            raw.put_bytes("runs/daily/2026-12/102.json", json.dumps({"market_date": "2026-12-19", "exit_code": 3, "refused": {"code": 403}}).encode())
            raw.put_bytes("runs/daily/2026-10/50.json", json.dumps({"market_date": "2026-10-01", "exit_code": 3}).encode())
            c = audit.change(raw, today=date(2026, 12, 19))
            self.assertEqual((c["runs"], c["problems"]), (2, 2), "the October run is older than 31 days")
            self.assertEqual(c["surprises"], [["2026-12-18", "DISPATCHLOAD"]])
            self.assertEqual(c["refusals"], ["2026-12-19"])
            self.assertEqual(c["failed_runs"], [["2026-12-19", 3]])
            self.assertEqual(c["monthly"][0]["month"], "2026-11")
            self.assertTrue(c["pass"])


class Independent(unittest.TestCase):
    """The key prices recalculated by separate code match the published files; a wrong method is caught."""

    def test_recalculated_prices_match_and_a_wrong_one_is_caught(self):
        import random
        import duckdb
        from datetime import date as d_

        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            con = duckdb.connect()

            def write(sql, table):
                path = os.path.join(raw.root, "parquet", table, "version=1", "month=2026-11", "data.parquet")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

            ivals = "SELECT TIMESTAMP '2026-11-15 00:05:00' + INTERVAL (i * 5) MINUTE AS t, i FROM range(288) r(i)"
            regions = "(VALUES ('NSW1'), ('QLD1'), ('SA1'), ('TAS1'), ('VIC1')) v(reg)"
            write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0 AS INTERVENTION, CASE WHEN i < 10 THEN -5.0 WHEN i < 144 THEN 50.0 ELSE 100.0 END AS RRP FROM ({ivals}), {regions}", "DISPATCHPRICE")
            write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0 AS INTERVENTION, 500.0 AS TOTALDEMAND, CASE WHEN i < 144 THEN 2000.0 ELSE 1000.0 END AS INITIALSUPPLY, "
                  f"100.0 AS TOTALINTERMITTENTGENERATION FROM ({ivals}), {regions}", "DISPATCHREGIONSUM")
            site = r2.LocalBucket(os.path.join(t, "site"))
            files, _ = build.build_prices(raw.root, [d_(2026, 11, 15)], "test")
            for k, v in files.items():
                site.put_bytes(k, json.dumps(v).encode())
            rec = audit.independent(raw, site, os.path.join(t, "store"), random.Random(1), skip_newest=0)
            self.assertEqual((rec["region_days"], rec["differ"], rec["pass"]), (5, [], True))
            f = json.loads(site.get_bytes("price/nsw/2026-11.json"))
            f["weighted"][14] = round(f["weighted"][14] * 1.05, 2)  # weighted the old way would differ like this
            site.put_bytes("price/nsw/2026-11.json", json.dumps(f).encode())
            rec = audit.independent(raw, site, os.path.join(t, "store"), random.Random(1), skip_newest=0)
            self.assertEqual(rec["differ"], [["nsw 2026-11-15", ["weighted"]]])


class Qed(unittest.TestCase):
    def test_quarterly_figures_compared_fuel_by_fuel(self):
        with tempfile.TemporaryDirectory() as t:
            site = r2.LocalBucket(os.path.join(t, "site"))
            days = [f"2026-07-{i:02d}" for i in range(1, 32)] + [f"2026-08-{i:02d}" for i in range(1, 32)] + [f"2026-09-{i:02d}" for i in range(1, 31)]
            site.put_bytes("summary/sa/2026.json", json.dumps({"dates": days, "mwh": {"wind": [24 * 1000.0] * len(days)}}).encode())
            path = os.path.join(t, "qed.csv")
            with open(path, "w") as fh:
                fh.write("quarter,region,fuel,average_mw,source\n2026-Q3,SA,wind,1003,QED Q3 2026\n2026-Q3,SA,wind,1100,made up\n")
            rec = audit.qed_check(site, path)
            self.assertEqual(rec["compared"], 2)
            self.assertEqual(rec["outside"], [["2026-Q3", "SA", "wind", 1000.0, 1100.0]], "1,000 MW against 1,003 is within 0.5%")
            self.assertFalse(rec["pass"])
            self.assertTrue(audit.qed_check(site, os.path.join(t, "none.csv"))["pass"], "no figures yet: recorded only")


class LongPeriods(unittest.TestCase):
    """The monthly price files against the price files, and long periods asked of the MCP server against the days."""

    @classmethod
    def setUpClass(cls):
        from display import summary
        cls.tmp = tempfile.TemporaryDirectory()
        site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        for m in audit.months_between("2024-01", "2026-12"):
            n = (date.fromisoformat(f"{m}-01").replace(day=28) + __import__("datetime").timedelta(days=4)).replace(day=1)
            n = (n - date.fromisoformat(f"{m}-01")).days
            k = int(m[2:4]) * 13 + int(m[5:])
            put(f"price/sa/{m}.json", {"first_day": f"{m}-01", "days": n,
                                       "weighted": [round(50 + (k * 7 + i * 3) % 97 + 0.01 * ((k + i) % 100), 2) for i in range(n)],
                                       "energy": [round(1000 + (k * 11 + i * 5) % 300 + 0.1 * (i % 10), 1) for i in range(n)],
                                       "avg5": [round(40 + (k + i * 7) % 89 + 0.01 * (i % 100), 2) for i in range(n)],
                                       "max5": [300.0 + i for i in range(n)], "min5": [-10.0 - i for i in range(n)],
                                       "below_0": [i % 5 for i in range(n)], "at_or_below_0": [i % 6 for i in range(n)]})
        cls.latest = "2026-12-17"
        summary.write_monthly(site, cls.latest)
        cls.site, cls.summary = site, summary

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_monthly_file_matches_exactly(self):
        import random
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as pool:
            ok = audit.monthly_check(self.site, self.latest, pool)
            self.assertTrue(ok["pass"], ok)
            doc = json.loads(self.site.get_bytes("monthly/sa.json"))
            doc["exact"]["energy"][3] += 1
            self.site.put_bytes("monthly/sa.json", json.dumps(doc).encode())
            bad = audit.monthly_check(self.site, self.latest, pool)
            self.summary.write_monthly(self.site, self.latest)
            self.assertFalse(bad["pass"])
            self.assertEqual(bad["differing"], [["sa", ["exact"]]], "a tenth of a MWh out is caught")
            stale = audit.monthly_check(self.site, "2026-12-18", pool)
            self.assertIn("newest_complete_day", stale["differing"][0][1], "a file from before the newest day is caught")
            self.assertIsNotNone(random)

    def test_long_periods_against_the_days(self):
        import random
        from concurrent.futures import ThreadPoolExecutor
        prices = {k.split("/")[2][:-5]: json.loads(self.site.get_bytes(k)) for k in self.site.list("price/sa/")}
        mdoc = json.loads(self.site.get_bytes("monthly/sa.json"))

        def server(url, region, frm, to):  # the MCP server's way: whole months from the monthly file, the rest day by day
            months, we, e, a, days = set(), 0, 0, 0, 0
            for i, m in enumerate(mdoc["months"]):
                last = (date.fromisoformat(f"{m}-01").replace(day=28) + __import__("datetime").timedelta(days=4)).replace(day=1) - __import__("datetime").timedelta(days=1)
                if frm <= f"{m}-01" and to >= last.isoformat():
                    months.add(m)
                    we, e, a, days = we + mdoc["exact"]["weighted_energy"][i], e + mdoc["exact"]["energy"][i], a + mdoc["exact"]["average"][i], days + mdoc["days"][i]
            part = audit.expected_range({m: f for m, f in prices.items() if m not in months}, frm, to, self.latest)
            rest = {m: f for m, f in prices.items() if m not in months}
            for m, f in rest.items():
                for i in range(f["days"]):
                    d = (date.fromisoformat(f["first_day"]) + __import__("datetime").timedelta(days=i)).isoformat()
                    if frm <= d <= to and d <= self.latest:
                        we += self.summary.cents(f["weighted"][i]) * self.summary.tenths(f["energy"][i])
                        e += self.summary.tenths(f["energy"][i])
                        a += self.summary.cents(f["avg5"][i])
                        days += 1
            whole = dict(audit.expected_range(prices, frm, to, self.latest))
            whole.update(days=days, weighted=self.summary.js_round(we / e / 100, 2), average=self.summary.js_round(a / days / 100, 2))
            self.assertIsNotNone(part)
            return {"answer": {"rows_by": "month", "whole_period": [whole]}}
        with ThreadPoolExecutor(4) as pool:
            ok = audit.long_ranges(self.site, self.latest, random.Random(3), pool, "https://x/mcp", ask=server, per_region=4)
            self.assertTrue(ok["pass"], ok)
            self.assertEqual(len(ok["periods"]), 4)
            off = audit.long_ranges(self.site, self.latest, random.Random(3), pool, "https://x/mcp",
                                    ask=lambda *a: {"answer": {"whole_period": [{**server(*a)["answer"]["whole_period"][0], "weighted": 1.0}]}}, per_region=2)
            self.assertFalse(off["pass"])
            self.assertEqual(off["differing"][0][3], ["weighted"], "the fields named, never the figures")
            down = audit.long_ranges(self.site, self.latest, random.Random(3), pool, "https://x/mcp",
                                     ask=lambda *a: (_ for _ in ()).throw(OSError("unreachable")), per_region=1)
            self.assertFalse(down["pass"])
            without = audit.long_ranges(self.site, self.latest, random.Random(3), pool, "https://x/mcp", ask=lambda *a: {"answer": {"days": []}}, per_region=1)
            self.assertEqual((without["pass"], without["periods"], without["differing"][0][3]), (False, [], "the answer had no figures for the whole period"))


class Aer(unittest.TestCase):
    def test_monthly_weighted_prices_against_the_aer(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = r2.LocalBucket(os.path.join(tmp, "site"))
            site.put_bytes("monthly/sa.json", json.dumps({"months": ["2021-05", "2021-09"], "weighted": [82.54, 29.39]}).encode())
            ref = os.path.join(tmp, "aer.csv")
            with open(ref, "w") as fh:
                fh.write("month,region,weighted,source\n2021-05,sa,82.54,x\n2021-09,sa,29.55,x\n")
            r = audit.aer_check(site, ref)
            self.assertFalse(r["pass"])
            self.assertEqual(r["outside"], [["2021-09", "sa", "0.54%"]], "half-hourly weighting, 0.54% under: caught")
            self.assertEqual(r["largest_difference_pct"], 0.541)
            site.put_bytes("monthly/sa.json", json.dumps({"months": ["2021-05", "2021-09"], "weighted": [82.54, 29.55]}).encode())
            self.assertTrue(audit.aer_check(site, ref)["pass"])
        self.assertEqual(len(list(open(audit.AER))) - 1, 4, "the four months the independent test found outside 0.5%")
