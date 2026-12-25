"""The slider estimator (scripts/slider_estimate.py, site/assets/sliders.js) and its page.

- Each stored system priced at its own setting gives its solved total cost.
- The page's sums give the same cost as pricing row by row.
- The estimate at a stored setting is that run's answer, within the solver's tolerance.
- The page's JavaScript gives the same estimate as the Python, at random settings.
- The page is linked from the menu only once the held-back check is under 1%.

Run with: python3 -m unittest discover -s tests
"""
import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import slider_estimate as se  # noqa: E402

HAVE = se.BOOK.exists() and se.SYSTEMS.exists()


def random_setting(rng: random.Random) -> dict:
    s = {}
    if rng.random() < .7:
        s["rate"] = rng.choice([3, 3.5, 4, 5, 6, 6.5, 7, 7.5, 8, 9, 10]) / 100
    if rng.random() < .6:
        s["gas"] = round(rng.uniform(9.34, 17.45), 2)
    s["life"] = rng.choice(["csiro", "cap25", {"plus": 5}, {"plus": 10}])
    if rng.random() < .5:
        s["carbon"] = float(rng.choice([0, 10, 35, 40, 100, 150, 250, 316, 400, 517]))
    if rng.random() < .4:
        s["tx"] = rng.choice([0.75, 0.9, 1.25, 1.5, 2.0])
    if rng.random() < .4:
        s["renewables"] = rng.choice([-1.0, -0.6, -0.25, 0.3, 0.75, 1.0])
    if rng.random() < .5:
        s["nuclear"] = rng.choice(["low", "csiro", "high"])
        if rng.random() < .6:
            s["nuclear_cost"] = float(rng.randrange(6700, 24001, 100)) * 1000
    if rng.random() < .3:
        s["wind_cap"] = rng.choice([31200.0, 36000.0])
    if rng.random() < .3:
        s["weather"] = rng.choice(["2012", "2015", "2019", "2025"])
    return s


@unittest.skipUnless(HAVE, "needs data/sliders/prices.json and systems.json")
class Estimator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book, data = se.load()
        cls.systems = data["systems"]

    def stored(self):
        return {k: v for k, v in self.systems.items() if v["role"] == "stored" and v.get("setting") is not None}

    def test_repricing_a_stored_run_at_its_own_prices_gives_its_solved_cost(self):
        for cid, sy in self.stored().items():
            rows = se.read_quantities(se.DIR / sy["quantities"])
            got = se.price_rows(self.book, sy["setting"], rows)
            self.assertAlmostEqual(got / sy["objective"], 1.0, delta=1e-6, msg=cid)

    def test_reported_cost_matches_the_run(self):
        # The cards' basis (csiro_reporting): each stored run's re-priced reported cost is its results.csv figure.
        for cid, sy in self.stored().items():
            rows = se.read_quantities(se.DIR / sy["quantities"])
            tot = se.price_rows(self.book, sy["setting"], rows)
            self.assertAlmostEqual(se.reported(self.book, sy["setting"], sy["sums"], tot) / sy.get("reported_yearly", sy["reported"]), 1.0, delta=1e-6, msg=cid)

    def test_first_plants_cost_what_the_page_says(self):
        """Each of the first three plants: its own technology's cost (a large one's at the slider's figure), the premium
        for being first and its connection. CSIRO's step gives the workbook's own costs."""
        import slider_prices as sp
        at = lambda st: {k: round(v / 1000) for k, v in sp.foak_unit_costs(self.book, st).items()}  # noqa: E731
        self.assertEqual({k: round(f["cost"] / 1000) for k, f in self.book["foak"].items()}, at({"nuclear": "csiro"}))
        self.assertEqual(at({"nuclear": "low"}), {"NucSMR|CSA": 12074, "NucLarge|CNSW": 9708, "NucLarge|SEV": 9684})
        self.assertEqual(at({"nuclear": "high"}), {"NucSMR|CSA": 26738, "NucLarge|CNSW": 25077, "NucLarge|SEV": 17369})
        self.assertEqual(at({"nuclear": "low", "nuclear_cost": 25e6}), {"NucSMR|CSA": 12074, "NucLarge|CNSW": 25102, "NucLarge|SEV": 25078})
        self.assertEqual(at({"nuclear": "csiro", "nuclear_cost": 25e6})["NucLarge|CNSW"], 55102)

    def test_the_cards_and_the_sliders_agree_on_nuclear(self):
        # C01's and C02's published cases, against the page's figure at the same settings.
        site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
        cases = {(a["id"], c["case"]): c for a in site["assumptions"] for c in a["cases"]}
        for (t, c), st in {("C01", "low"): {"nuclear": "low"}, ("C01", "csiro"): {"nuclear": "csiro"}, ("C01", "high"): {"nuclear": "high"},
                           ("C02", "low"): {"nuclear": "low", "nuclear_cost": 6.7e6}, ("C02", "high"): {"nuclear": "low", "nuclear_cost": 24e6},
                           ("C02", "cost_9060"): {"nuclear": "low", "nuclear_cost": 9060370.0}}.items():
            _, rep, _ = se.estimate_reported(self.book, self.systems, st)
            self.assertAlmostEqual((rep / self.systems["base"]["reported"] - 1) * 100, cases[t, c]["change_pct"], delta=0.02, msg=(t, c))

    def test_weather_is_on_the_cost_per_mwh(self):
        """Another year's weather brings another year's demand. The page shows a cost per MWh, so every weather table is
        on that basis: a run's own yearly cost over its own year's demand."""
        demand = se.weather_demand()
        page = json.loads(se.PAGE.read_text()) if hasattr(se, "PAGE") else json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        for cid, key in {"C19:wind_1_3_w2024": "31200"}.items():
            sy = self.systems[cid]
            _, ref, _ = se.estimate_reported(self.book, self.systems, {"wind_cap": float(key)})
            self.assertAlmostEqual(page["weather_wind"]["reported"][key]["2024"], sy["reported_yearly"] / demand["2024"] / ref - 1, places=5)

    def test_a_weather_years_mix_is_its_own_run(self):
        page = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
        c08 = {c["case"]: c for a in site["assumptions"] if a["id"] == "C08" for c in a["cases"]}
        got = {m["setting"]["weather"]: m["mix"] for m in page["weather_mixes"] if set(m["setting"]) == {"weather"}}
        self.assertEqual(len(got), 14)
        for y, mix in got.items():
            for k, v in mix.items():
                self.assertAlmostEqual(v, c08[y]["mix_share_pct"][k], delta=0.06, msg=(y, k))

    def test_page_shows_csiro_figure_at_csiro_settings(self):
        tot, rep, which = se.estimate_reported(self.book, self.systems, {})
        self.assertAlmostEqual(rep / self.systems["base"]["reported"], 1.0, delta=1e-4)

    def test_sums_price_the_same_as_rows(self):
        rng = random.Random(7)
        for cid, sy in self.systems.items():
            if sy["role"] != "stored":
                continue
            rows = se.read_quantities(se.DIR / sy["quantities"])
            for _ in range(5):
                s = random_setting(rng)
                if se.set_of(s) not in se.CANDIDATE_SETS or sy["set"] not in se.CANDIDATE_SETS[se.set_of(s)]:
                    continue
                a, b = se.price_rows(self.book, s, rows), se.price_sums(self.book, s, sy["sums"])
                self.assertAlmostEqual(a / b, 1.0, delta=1e-9, msg=f"{cid} {s}")

    def test_estimate_is_exact_at_stored_runs(self):
        # The run itself is a candidate, so the estimate is at most its answer; a cheaper candidate
        # would mean the solve stopped short of the optimum by more than its tolerance.
        for cid, sy in self.stored().items():
            if se.weather_grid(sy):
                # A grid solved in another year's weather is never a candidate: it sets that year's change at
                # its carbon price, so the estimate there comes back to its own answer (to the change's rounding).
                est, rep, which = se.estimate_reported(self.book, self.systems, sy["setting"])
                self.assertAlmostEqual(est / sy["objective"], 1.0, delta=2e-6, msg=cid)
                self.assertAlmostEqual(rep / sy["reported"], 1.0, delta=2e-6, msg=cid)
                continue
            est, which = se.estimate(self.book, self.systems, sy["setting"])
            self.assertLessEqual(est, sy["objective"] * (1 + 1e-6), cid)
            self.assertGreaterEqual(est, sy["objective"] * (1 - 1e-4), f"{cid}: {which} is cheaper")

    def test_held_back_runs_are_never_candidates(self):
        for cid, sy in self.systems.items():
            if sy["role"] != "stored":
                est, which = se.estimate(self.book, self.systems, sy["setting"])
                self.assertNotEqual(which, cid)
                self.assertEqual(self.systems[which]["role"], "stored", cid)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_page_script_agrees_with_python(self):
        page = ROOT / "site" / "data" / "sliders.json"
        self.assertTrue(page.exists(), "run scripts/slider_estimate.py page")
        rng = random.Random(11)
        settings = [random_setting(rng) for _ in range(200)] + [{}]
        # Weather years, with and without a carbon price (the weather change runs through the measured prices).
        settings += [({"weather": y} | ({"carbon": c} if c is not None else {}) | ({"rate": 0.05} if y == "2019" else {}))
                     for y in ("2012", "2013", "2019", "2025") for c in (None, 0.0, 25.0, 50.0, 100.0, 150.0)]
        # And with the first nuclear plants (each year's change measured with them).
        settings += [{"weather": y, "nuclear": n} | ({"rate": 0.05} if n == "low" else {}) for y in ("2012", "2017", "2025") for n in ("csiro", "low", "high")]
        # And with a wind build limit (each year's change measured with each limit).
        settings += [{"weather": y, "wind_cap": w} | ({"rate": 0.05} if y == "2017" else {}) for y in ("2012", "2017", "2025") for w in (31200.0, 36000.0)]
        # And with both a carbon price and nuclear (a straight line from nuclear alone to both at $100).
        settings += [{"weather": y, "nuclear": "csiro", "carbon": c} for y in ("2012", "2019", "2025") for c in (0.0, 50.0, 100.0, 175.0)]
        # And with a wind build limit and a carbon price.
        settings += [{"weather": y, "wind_cap": w, "carbon": c} for y in ("2012", "2019") for w in (31200.0, 36000.0) for c in (0.0, 50.0, 100.0, 175.0)]
        # And with a wind build limit and the first nuclear plants (each year's change measured with both, P28).
        settings += [{"weather": y, "wind_cap": w, "nuclear": n} | ({"rate": 0.05} if y == "2023" else {})
                     for y in ("2012", "2019", "2023") for w in (31200.0, 36000.0) for n in ("csiro", "high")]
        # And with a wind build limit, nuclear and a carbon price (all three measured, P29).
        settings += [{"weather": y, "wind_cap": w, "nuclear": "csiro", "carbon": c}
                     for y in ("2012", "2019") for w in (31200.0, 36000.0) for c in (0.0, 25.0, 50.0, 100.0)]
        # And between two solved prices, where the cost shown comes from how fast the total rises.
        between = [w | n | {"carbon": c} | m for w in ({}, {"weather": "2014"}, {"wind_cap": 36000.0}, {"weather": "2020", "wind_cap": 31200.0})
                   for n in ({}, {"nuclear": "csiro"}) for c in (110.0, 330.0, 375.0, 480.0) for m in ({}, {"rate": 0.09})]
        self.assertGreater(sum(se.prices_beside(self.systems, s) is not None for s in between), 40)
        settings += between
        js = ("const api = require(process.argv[1]); const D = require(process.argv[2]); const S = JSON.parse(process.argv[3]);"
              "console.log(JSON.stringify(S.map((s) => api.estimateReported(D, s))));")
        out = subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(page), json.dumps(settings)],
                             capture_output=True, text=True, check=True).stdout
        for s, r in zip(settings, json.loads(out)):
            est, rep, which = se.estimate_reported(self.book, self.systems, s)
            if which is None:  # no stored grid stands under this wind limit: neither gives a figure
                self.assertIsNone(r["from"], str(s))
                continue
            self.assertAlmostEqual(r["cost"] / est, 1.0, delta=1e-12, msg=str(s))
            self.assertAlmostEqual(r["reported"] / rep, 1.0, delta=1e-12, msg=str(s))
            self.assertEqual(r["from"], which, str(s))

    def test_the_cost_shown_between_two_solved_prices(self):
        """Between two solved prices the cost shown meets the full runs at both ends, never falls as the price rises, and lands
        within 1% of every run kept aside there; the emissions behind it average out to the total's own rise."""
        for key, prices in se.solved_prices(self.systems).items():
            cap, year, nuc = key.split("|")
            st = ({"wind_cap": float(cap)} if cap else {}) | ({"weather": year} if year != "2011" else {}) | ({"nuclear": "csiro"} if nuc == "1" else {})
            for p1, p2 in zip(prices, prices[1:]):
                shown = [se.estimate_reported(self.book, self.systems, dict(st, carbon=p1 + (p2 - p1) * t))[1] for t in (0, 1e-6, .25, .5, .75, 1 - 1e-6, 1)]
                self.assertLess(max(abs(shown[1] / shown[0] - 1), abs(shown[-2] / shown[-1] - 1)), 2e-3, (key, p1, p2))
                if shown[-1] >= shown[0]:
                    self.assertTrue(all(b >= a * (1 - 1e-9) for a, b in zip(shown, shown[1:])), (key, p1, p2, shown))
        tested = 0
        for cid, sy in self.systems.items():
            st = sy.get("setting") or {}
            if sy["role"] == "held_back" and se.prices_beside(self.systems, st) and not se.others_moved(st):
                tested += 1
                self.assertLess(abs(se.estimate_reported(self.book, self.systems, st)[1] / sy["reported"] - 1), se.BETWEEN_TOP, cid)
        self.assertGreaterEqual(tested, 35)
        # A made-up case with a known answer: emissions falling in a straight line from 20 to 10 between $100 and $200.
        total = lambda p: 1000 + 30 * p - 0.05 * p * p
        end = lambda p: (p, total(p), total(p) - p * (30 - 0.1 * p), 0.0)
        for p in (100.001, 120.0, 150.0, 190.0):
            self.assertAlmostEqual(se.between_prices(p, end(100.0), end(200.0), 1.0), total(p) - p * (30 - 0.1 * p), places=6)

    def test_how_close_the_page_says_it_is(self):
        """The page's own closeness covers every run kept aside to test the estimate, those stored since included
        (each batch left out as it was then), and the page's script gives the same step as Python."""
        acc = json.loads((se.DIR / "accuracy-1.json").read_text())
        aside = {k for k, v in self.systems.items() if v["role"] in ("held_back", "held_back_published") or v.get("kept_aside_first")}
        self.assertEqual({x["system"] for x in acc["closeness"]}, aside)
        self.assertEqual([x["system"] for x in acc["closeness"] if not x["covered"]], [])
        self.assertGreaterEqual(sum(x["stored_since"] for x in acc["closeness"]), 6)
        since = acc["stored_since"]  # every run stored since it was kept aside counts, with the error recorded then
        self.assertTrue(all(self.systems[k]["role"] == "stored" for k in since))
        self.assertLessEqual({k for k, v in self.systems.items() if v.get("kept_aside_first")}, set(since))
        self.assertGreaterEqual(len(since), 14)
        gaps = [abs(x["error_reported"]) for x in acc["closeness"] if not x["stored_since"]] + [abs(e) for e in since.values()]
        self.assertEqual((acc["summary"]["aside_count"], acc["summary"]["aside_within_1pct"], acc["summary"]["aside_worst"]),
                         (len(gaps), sum(g < 0.01 for g in gaps), max(gaps)))
        rng = random.Random(5)
        settings = [random_setting(rng) for _ in range(120)] + [{}, {"nuclear": "csiro", "carbon": 350.0}, {"carbon": 420.0, "wind_cap": 36000.0},
                                                                      {"carbon": 390.0, "nuclear": "csiro", "rate": 0.09}, {"carbon": 300.0, "gas": 13.0},
                                                                      {"carbon": 375.0, "wind_cap": 31200.0, "weather": "2020"}, {"carbon": 330.0, "weather": "2014"}]
        js = ("const api = require(process.argv[1]); const D = require(process.argv[2]); const S = JSON.parse(process.argv[3]);"
              "console.log(JSON.stringify(S.map((s) => [api.marginStep(D, s), api.closeness(D, s)])));")
        out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(ROOT / "site/data/sliders.json"),
                                         json.dumps(settings)], capture_output=True, text=True, check=True).stdout)
        for s, (step, said) in zip(settings, out):
            self.assertAlmostEqual(step, se.margin_step(self.book, self.systems, s), delta=1e-9, msg=str(s))
            self.assertGreaterEqual(said["z"] / 100 + 1e-9, step, str(s))
            gap = se.kept_aside_gap(acc, s)
            self.assertGreaterEqual(said["z"] / 100 + 1e-9, gap if gap is not None else acc["summary"]["shown_worst"], str(s))

    def test_every_weather_year_has_an_answer_up_to_the_highest_price_shown(self):
        """A year shows an answer only once it is solved at every price the others are, so a run left aside at one of those
        prices would take the whole year off the page: none may."""
        D = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        S = [{"weather": str(y)} | w | n | ({} if c is None else {"carbon": c}) for y in range(2012, 2026) for w in ({}, {"wind_cap": 36000}, {"wind_cap": 31200})
             for n in ({}, {"nuclear": "csiro"}) for c in (None, 0, 50, 150, 300, 450, 517)]
        js = ("const api = require(process.argv[1]); const D = require(process.argv[2]); const S = JSON.parse(process.argv[3]);"
              "console.log(JSON.stringify(S.map((s) => [api.weatherMeasured(D, s), api.carbonBeyond(D, s)])));")
        out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(ROOT / "site/data/sliders.json"),
                                         json.dumps(S)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual([s for s, (ok, beyond) in zip(S, out) if beyond is None and not ok], [])
        self.assertGreater(sum(beyond is None for _, beyond in out), 14 * 6 * 4)

    def test_no_answer_above_the_prices_solved_with_another_weather_year(self):
        D = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        solved = [v["setting"] for v in self.systems.values() if v.get("setting") and v["setting"].get("carbon") is not None
                  and str(v["setting"].get("weather") or "2011") != "2011"]
        top = max(s["carbon"] for s in solved if s.get("wind_cap") is None)
        self.assertEqual(D["weather_carbon_top"], top)
        # With a wind limit as well: the highest solved with that limit, with and without nuclear; at least the 150 shown before.
        for cap, tops in D["weather_wind_tops"].items():
            for k, nuc in (("none", False), ("nuclear", True)):
                best = max((s["carbon"] for s in solved if s.get("wind_cap") == float(cap) and bool(s.get("nuclear")) == nuc), default=0)
                self.assertEqual(tops[k], max(best, 150.0), (cap, k))
        self.assertEqual(set(D["weather_wind_tops"]), {"31200", "36000"})
        w = D["weather_wind_tops"]
        cases, want = [({"weather": "2019", "carbon": top}), {"weather": "2019", "carbon": top + 1}, {"weather": "2011", "carbon": top + 1}], [None, top, None]
        for cap in w:
            for k, nuc in (("none", {}), ("nuclear", {"nuclear": "csiro"})):
                for over in (0, 1):
                    cases.append(dict({"weather": "2019", "wind_cap": float(cap), "carbon": w[cap][k] + over}, **nuc))
                    want.append(w[cap][k] if over else None)
        js = ("const api = require(process.argv[1]); const D = require(process.argv[2]);"
              "console.log(JSON.stringify(JSON.parse(process.argv[3]).map((s) => api.carbonBeyond(D, s))"
              ".concat(api.beyondWords(150, { weather: '2019', nuclear: 'csiro', wind_cap: 36000 }))));")
        r = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(ROOT / "site/data/sliders.json"), json.dumps(cases)],
                                      capture_output=True, text=True, check=True).stdout)
        self.assertEqual(r[:-1], want)
        self.assertIn("another weather year, this wind build pace and the first nuclear plants", r[-1])

    def test_another_weather_year_with_other_sliders_moved_stops_where_full_runs_missed(self):
        """Runs with another weather year, a carbon price above $150 and another slider moved are judged on their own: while
        any is over 1% out, the page stops at $150 there, and the same price with nothing else moved still has an answer."""
        D = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        acc = json.loads((se.DIR / "accuracy-1.json").read_text())
        errs = {x["system"]: max(abs(x["error"]), abs(x["error_reported"])) for x in acc["held_back"]}
        far = [e for k, e in errs.items() if se.weather_moved(self.systems[k]["setting"])]
        self.assertGreaterEqual(len(far), 10)
        self.assertEqual((acc["weather_moved"]["count"], acc["weather_moved"]["worst"], acc["weather_moved"]["ready"]), (len(far), max(far), max(far) < 0.01))
        self.assertEqual(D["weather_moved_top"], None if max(far) < 0.01 else se.WEATHER_MOVED_TOP)
        near = [e for k, e in errs.items() if self.systems[k]["setting"].get("weather") and not se.weather_moved(self.systems[k]["setting"])]
        self.assertLess(max(near), 0.01)
        w = {"weather": "2014", "carbon": 160.0}
        moved = [{"rate": 0.1}, {"gas": 15.0}, {"tx": 1.5}, {"renewables": -0.5}, {"life": "by_record"}, {"nuclear": "low"}, {"nuclear": "csiro", "nuclear_cost": 25e6}]
        settings = [w, w | {"nuclear": "csiro"}, {"carbon": 160.0, "rate": 0.1}] + [w | m for m in moved] + [w | m | {"carbon": 150.0} for m in moved]
        js = ("const api = require(process.argv[1]); const D = require(process.argv[2]); const S = JSON.parse(process.argv[3]);"
              "console.log(JSON.stringify(S.map((s) => { const b = api.carbonBeyond(D, s); return [b, b === null ? '' : api.beyondWords(b, s)]; })));")
        out = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(ROOT / "site/data/sliders.json"),
                                         json.dumps(settings)], capture_output=True, text=True, check=True).stdout)
        for s, (beyond, words) in zip(settings, out):
            self.assertEqual(beyond, D["weather_moved_top"] if se.weather_moved(s) else None, str(s))
            self.assertEqual("other settings at CSIRO's" in words, se.weather_moved(s) and beyond is not None, str(s))

    def test_no_answer_above_the_prices_solved_with_a_wind_limit(self):
        D = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        for cap in (36000.0, 31200.0):
            for nuc in (None, "csiro"):
                sets = [v["setting"] for v in D["systems"].values() if v["setting"]]
                top = max(x["carbon"] for x in sets if x.get("wind_cap") == cap and bool(x.get("nuclear")) == bool(nuc) and x.get("carbon") is not None)
                js = ("const api = require(process.argv[1]); const D = require(process.argv[2]); const s = JSON.parse(process.argv[3]);"
                      "console.log(JSON.stringify([0, 1].map((x) => api.carbonBeyond(D, { ...s, carbon: s.carbon + x }))));")
                r = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "site/assets/sliders.js"), str(ROOT / "site/data/sliders.json"),
                                               json.dumps({"wind_cap": cap, "nuclear": nuc, "carbon": top})], capture_output=True, text=True, check=True).stdout)
                self.assertEqual(r, [None, top], (cap, nuc))

    def test_page_data_is_current(self):
        page = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        stored = {k for k, v in self.systems.items() if v["role"] == "stored" and not se.weather_grid(v)}
        self.assertEqual(set(page["systems"]), stored)
        self.assertEqual(page["weather_carbon"], se.weather_carbon(self.book, self.systems))
        self.assertEqual(page["weather_nuclear"], se.weather_nuclear(self.book, self.systems))
        self.assertEqual(page["weather_wind"], se.weather_wind(self.book, self.systems))
        self.assertEqual(page["weather_both"], se.weather_both(self.book, self.systems))
        self.assertEqual(page["weather_wind_carbon"], se.weather_wind_carbon(self.book, self.systems))
        self.assertEqual(page["weather_wind_nuclear"], se.weather_wind_nuclear(self.book, self.systems))
        self.assertEqual(page["weather_wind_both"], se.weather_wind_both(self.book, self.systems))
        self.assertEqual(page["base_objective"], self.systems["base"]["objective"])


class Page(unittest.TestCase):
    def test_sliders_7_and_8_hidden_until_checked(self):
        # Transmission and solar, wind and battery costs show only after their own check.
        html = (ROOT / "site" / "sliders.html").read_text()
        self.assertIn('id="sl-tx-row" hidden', html)
        self.assertIn('id="sl-ren-row" hidden', html)
        # .sl-row sets display: grid, which beats the hidden attribute unless the stylesheet says otherwise
        self.assertIn(".sl-row[hidden] { display: none; }", (ROOT / "site" / "assets" / "style.css").read_text())
        page = ROOT / "site" / "data" / "sliders.json"
        if page.exists():
            ready = json.loads(page.read_text()).get("ready", {})
            acc = se.DIR / "accuracy-1.json"
            levers = json.loads(acc.read_text()).get("levers", {}) if acc.exists() else {}
            for lev in ("tx", "renewables"):
                if ready.get(lev):
                    self.assertLess(levers[lev]["worst"], 0.01)
                    self.assertGreater(levers[lev]["count"], 0)

    def test_says_it_can_be_either_side(self):
        # On the cards' basis (no carbon payments) the estimate can be a little below a full run (C20 low_upper:
        # -0.5%), so the page doesn't claim "never below" (Claude's call, 16 Dec, 11:50 pm).
        js = (ROOT / "site" / "assets" / "sliders.js").read_text()
        self.assertIn("It can come out above or below a full run of the model", js)
        self.assertNotIn("never below", js)

    def test_unchecked_combinations_are_not_shown(self):
        acc = se.DIR / "accuracy-1.json"
        page = ROOT / "site" / "data" / "sliders.json"
        if acc.exists() and page.exists():
            sets = json.loads(acc.read_text())["sets"]
            ready = json.loads(page.read_text())["sets_ready"]
            for k, v in sets.items():
                self.assertEqual(ready[k], v["worst"] < 0.01, k)

    def test_linked_from_the_menu_only_once_accurate(self):
        index = (ROOT / "site" / "index.html").read_text()
        acc = se.DIR / "accuracy-1.json"
        passed = acc.exists() and json.loads(acc.read_text())["summary"].get("page_ok") is True
        if not passed:
            self.assertNotIn("sliders.html", index)

    def test_plain_words(self):
        for path in (ROOT / "site" / "sliders.html", ROOT / "site" / "assets" / "sliders.js"):
            text = path.read_text()
            for word in ("pyomo", "linopy", "HiGHS", "GAMS", "pyomo-sem", "run_id"):
                self.assertNotIn(word, text, path.name)

    def test_every_control_marks_csiro(self):
        html = (ROOT / "site" / "sliders.html").read_text()
        inputs = html.count('type="range"')
        self.assertEqual(inputs, 9)  # the first nuclear plants are three buttons
        self.assertEqual(html.count('class="sl-mark"'), inputs)
        self.assertEqual(html.count('name="sl-nuc"'), 4)  # premium both ways
        self.assertIn('Not built <em class="sl-tag">CSIRO</em>', html)

    def test_marks_set_their_slider_and_the_sources_are_listed(self):
        # A mark is a button that moves its slider; where each figure comes from is in "How this is worked out".
        html, js = (se.ROOT / "site" / "sliders.html").read_text(), (se.ROOT / "site" / "assets" / "sliders.js").read_text()
        self.assertEqual(html.count('class="sl-mark"'), html.count('<button type="button" class="sl-mark"'))
        self.assertIn('id="sl-sources"', html)
        marks = js[js.index("function placeMarks()"):js.index("Where each real-world mark comes from")]
        self.assertNotIn('make("a"', marks)

    def test_real_world_marks_come_from_the_reality_check(self):
        # Each mark names a record in the reality check and opens its source; only a pinned mark, which names no
        # position, may sit on a card without a record to place a figure by.
        rc = {x["id"]: x for x in json.loads((ROOT / "data/assumptions/reality-check.json").read_text())["assumptions"]}
        for m in se.real_world_marks():
            recs = {r["what"]: r for r in rc[m.get("source_card", m["card"])]["record"]}
            self.assertIn(m["record"], recs, m)
            rec = recs[m["record"]]
            self.assertNotEqual(rec["kind"], "none", m)
            if rc[m["card"]]["verdict"] == "no_record":
                self.assertTrue(m.get("pin"), m)
            self.assertEqual(m["link"], m.get("link") if m["slider"] == "sl-weather" else rec["link"])
            self.assertTrue(m["link"].startswith("https://") or m["link"].startswith("./#a-"), m)
            self.assertEqual(m["src"], rec["source"])
            self.assertLessEqual(len(m["label"]), 18, m)  # short, to fit at 390 px
            self.assertNotIn("clamp", m)

    def test_new_records_say_when_and_on_what_basis(self):
        rc = {x["id"]: x for x in json.loads((ROOT / "data/assumptions/reality-check.json").read_text())["assumptions"]}
        for m in se.real_world_marks():
            if m["label"] in ("Mkt est. 7–8.5%", "ACCU $38", "EU $139", "Today: above max"):
                rec = next(r for r in rc[m["card"]]["record"] if r["what"] == m["record"])
                self.assertTrue(rec.get("date") and rec.get("basis"), m["label"])

    def test_carbon_marks_wait_for_their_runs(self):
        marks = [m for m in se.real_world_marks() if m["slider"] == "sl-emis" and m.get("carbon")]
        self.assertEqual({m["carbon"] for m in marks}, {38, 140})
        ranges = se.slider_ranges()
        # $140 is already a stop; $38 isn't, so its mark waits for the run at exactly $38.
        self.assertEqual([m["label"] for m in se.shown_marks(marks, ranges, [], set())], ["EU $140"])
        need = {n for m in marks for n in m.get("needs", [])}
        self.assertEqual(need, {"C20:price_38"})
        self.assertEqual(len(se.shown_marks(marks, ranges, [], need)), 2)
        stops = set(range(0, 511, 10)) | {35, 40, 316, 517}
        for m in marks:
            self.assertEqual("needs" in m, m["carbon"] not in stops, m["label"])
        page = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        stored = {cid for cid, sy in json.loads(se.SYSTEMS.read_text())["systems"].items() if sy["role"] == "stored"}
        for m in page["real_world"]:
            self.assertLessEqual(set(m.get("needs", [])), stored, m)

    def test_no_vni_west_mark(self):
        # Interconnectors at 1.12 times: not a stop on the transmission slider, and not on its basis.
        self.assertFalse([m for m in se.real_world_marks() if m["slider"] == "sl-tx" and m.get("at") != 2.0])

    def test_every_shown_mark_is_a_position_the_slider_reaches(self):
        # If a mark names a figure, the slider must be able to reach that exact position.
        page = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        ranges = se.slider_ranges()
        ranges["sl-nuccost"] = (page["nuclear_cost_range"][0], page["nuclear_cost_range"][1], ranges["sl-nuccost"][2])
        for m in page["real_world"]:
            if m["slider"] == "sl-life":
                self.assertEqual(page["life_steps"][m["at"]], m["step"])
            elif m["slider"] == "sl-nuc":
                self.assertIn(m["step"], ("none", "low", "csiro", "high"))
            elif m.get("pin"):
                self.assertFalse([k for k in ("at", "from", "to") if k in m], m)
            elif m["slider"] != "sl-emis":
                lo, hi, step = ranges[m["slider"]]
                for v in [m[k] for k in ("at", "from", "to") if k in m]:
                    self.assertTrue(se.reachable(v, lo, hi, step), m)
        stored = {cid for cid, sy in json.loads(se.SYSTEMS.read_text())["systems"].items() if sy["role"] == "stored"}
        self.assertEqual(page["real_world"], se.shown_marks(se.real_world_marks(), ranges, page["life_steps"], stored))
        # and nothing past a stored end
        stored = [sy["setting"].get("nuclear_cost", 9606000.0) / 1000 for sy in json.loads(se.SYSTEMS.read_text())["systems"].values()
                  if sy["role"] == "stored" and sy.get("setting") and sy["setting"].get("nuclear")]
        self.assertGreaterEqual(page["nuclear_cost_range"][0], min(stored))
        self.assertLessEqual(page["nuclear_cost_range"][1], max(stored))

    def test_life_marks_name_their_step(self):
        for m in se.real_world_marks():
            if m["slider"] == "sl-life":
                self.assertEqual(m["step"], "by_record")

    def test_each_grid_has_its_mix(self):
        page = json.loads((ROOT / "site" / "data" / "sliders.json").read_text())
        site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
        groups = {g["name"] for g in site["mix_groups"]}
        for cid, sy in page["systems"].items():
            self.assertEqual(set(sy["mix"]), groups, cid)
        base, home = page["systems"]["base"]["mix"], site["base"]["mix_gwh"]
        for g in groups:  # the stored base against the home page's starting point, to 1% of the total
            self.assertLess(abs(base[g] - home[g]), 0.01 * sum(home.values()), g)


if __name__ == "__main__":
    unittest.main()
