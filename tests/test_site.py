"""The public website (site/): its data file is current, every number has a source, and it stays
independent of CSIRO and AEMO in name while crediting both."""
import csv
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site as b  # noqa: E402

SITE = ROOT / "site"


class DataFile(unittest.TestCase):
    def test_committed_site_json_is_current(self):
        committed = (SITE / "data/site.json").read_text()
        self.assertEqual(committed, b.dumps(b.build()),
                         "site/data/site.json is stale: run python3 scripts/build_site.py")

    def test_every_assumption_appears_once(self):
        content = json.loads(b.CONTENT.read_text())
        ids = [a["id"] for a in content["assumptions"]]
        with open(b.RANGES, newline="") as f:
            register = [r["id"] for r in csv.DictReader(f)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids) - set(register), set(), "site lists an assumption not in test-ranges.csv")
        missing = set(register) - set(ids)
        self.assertEqual(missing, set(), f"assumptions in test-ranges.csv not on the site: {missing}")

    def test_results_come_from_stored_runs(self):
        content = json.loads(b.CONTENT.read_text())
        for a in content["assumptions"]:
            for c in a["cases"]:
                self.assertIn(c["confidence"], b.CONFIDENCE, (a["id"], c["case"]))
                if c["confidence"] == "not_tested":
                    self.assertNotIn("run", c, (a["id"], c["case"]))
                    continue
                if c["confidence"] == "checked" and "result" in c:
                    # A trial-batch case: shown only if the batch marks it for publishing.
                    trial = json.loads((ROOT / c["result"]).read_text())
                    t = next(x for x in trial["assumptions"] if x["test"] == a["id"])
                    tc = next(x for x in t["cases"] if x["case"] == c["case"])
                    # Whether it is shown is decided by the build (InputChecks); here, that it exists.
                    self.assertTrue("gpu_checks" in tc or "checks" in tc, (a["id"], c["case"]))
                    self.assertEqual(trial["scenario"], content["base"]["scenario"])
                    continue
                if c["confidence"] == "checked":
                    self.assertIn("run", c, (a["id"], c["case"]))
                if "run" not in c:
                    self.assertIn("run_ref", c, (a["id"], c["case"]))
                    continue
                for key in ("run", "base_run"):
                    folder = ROOT / c[key]
                    self.assertTrue((folder / "results.csv").is_file(), folder)
                    self.assertTrue((folder / "run-record.json").is_file(), folder)
                    rec = json.loads((folder / "run-record.json").read_text())
                    self.assertEqual(rec.get("result", {}).get("model_status"), "Optimal", folder)
                    for k in ("model_commit", "solve_seconds", "peak_mem_mb", "solver", "inputs"):
                        self.assertIn(k, rec, f"{folder}: run record lacks {k}")

    def test_changes_are_against_a_base_of_the_same_scenario(self):
        content = json.loads(b.CONTENT.read_text())
        base = content["base"]["scenario"]
        for a in content["assumptions"]:
            for c in a["cases"]:
                if "run" not in c:
                    continue
                case_rec = json.loads((ROOT / c["run"] / "run-record.json").read_text())
                base_rec = json.loads((ROOT / c["base_run"] / "run-record.json").read_text())
                self.assertEqual(case_rec["scenario"], base)
                self.assertEqual(base_rec["scenario"], base)
                self.assertNotIn("test", base_rec, f"{c['base_run']} is not a base run")
                self.assertEqual((case_rec["test"]["test"], case_rec["test"]["case"]), (a["id"], c["case"]))

    def test_only_double_checked_results_carry_numbers(self):
        for a in b.build()["assumptions"]:
            for c in a["cases"]:
                shown = c["confidence"] == "checked"
                self.assertEqual("change_pct" in c, shown, (a["id"], c["case"]))
                self.assertEqual("run" in c, shown, (a["id"], c["case"]))

    def test_case_names_match_the_test_file(self):
        content = json.loads(b.CONTENT.read_text())
        tests = json.loads((ROOT / "data/assumptions/test-scenarios.json").read_text())["tests"]
        for a in content["assumptions"]:
            if a["id"] not in tests:
                continue
            for c in a["cases"]:
                self.assertIn(c["case"], tests[a["id"]]["cases"], (a["id"], c["case"]))

    def test_nuclear_reads_as_built_not_allowed(self):
        content = json.loads(b.CONTENT.read_text())
        c01 = next(a for a in content["assumptions"] if a["id"] == "C01")
        text = " ".join([c01["title"], c01["csiro"]] + [c["label"] for c in c01["cases"]])
        self.assertNotIn("allowed", text.lower())
        self.assertIn("built", text)

    def test_published_starting_point(self):
        data = b.build()
        self.assertEqual(data["base"]["id"], "Ren70")
        self.assertAlmostEqual(data["base"]["average_cost"], 127.4, places=1)
        costs = {s["id"]: s["average_cost"] for s in data["scenarios"]}
        self.assertEqual(min(costs, key=costs.get), "Ren70", "the starting point is the lowest-cost mix")
        pts = dict((int(x), y) for x, y in data["curve"]["points"])
        for s in data["scenarios"]:
            self.assertAlmostEqual(pts[s["renewable_share"]], s["average_cost"], places=2)


class InputChecks(unittest.TestCase):
    """Intent before the run, change record after, gate, tracing, mix wording."""

    def trial(self, **case_fields):
        import copy
        import tempfile
        trial = copy.deepcopy(json.loads((ROOT / "data/results/trial-1/results.json").read_text()))
        c = next(x for x in next(a for a in trial["assumptions"] if a["test"] == "C05")["cases"] if x["case"] == "low")
        c.update(case_fields)
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, dir=ROOT / "data/results")
        json.dump(trial, f)
        f.close()
        self.addCleanup(Path(f.name).unlink)
        return Path(f.name)

    def case(self, path):
        base = {"average_cost": 127.4}
        return b.trial_case(path, "C05", "low", base, ["Coal", "Gas", "Hydrogen", "Nuclear", "Hydro", "Wind", "Solar"])

    def test_intent_record_and_trace_are_carried(self):
        out = self.case(self.trial(
            intent={"label": "Borrowing costs 3% a year instead of 7%", "expected_cost": "down"},
            change_record={"items": [{"kind": "cost scaling", "text": "discount rate 7% to 3% for every technology"}], "structural": False},
            trace={"test_id": "C05/low", "test_file_version": "abc1234", "model_version": "def5678"}))
        self.assertEqual(out["intent"]["expected_cost"], "down")
        self.assertEqual(out["change_record"]["items"][0]["kind"], "cost scaling")
        self.assertEqual(out["trace"], {"test_id": "C05/low", "test_file_version": "abc1234", "model_version": "def5678"})

    def test_cost_against_the_expected_direction_is_held(self):
        # C05 low lowers total cost; a case expected to raise it must not reach the page.
        with self.assertRaisesRegex(b.NotPublishable, "against the expected up"):
            self.case(self.trial(intent={"label": "x", "expected_cost": "up"}))
        self.case(self.trial(intent={"label": "x", "expected_cost": "either"}))

    def test_held_cases_are_refused(self):
        with self.assertRaisesRegex(b.NotPublishable, "held"):
            self.case(self.trial(gate="held", held_reason="record forces a build the label does not mention"))

    def test_a_move_under_1e4_counts_as_no_move(self):
        path = self.trial(intent={"label": "x", "expected_cost": "up"})
        trial = json.loads(path.read_text())
        c = next(x for x in next(a for a in trial["assumptions"] if a["test"] == "C05")["cases"] if x["case"] == "low")
        c["change_vs_base"]["total_cost_pct"] = -0.005
        path.write_text(json.dumps(trial))
        self.case(path)

    def test_direction_uses_total_cost_when_given(self):
        path = self.trial(intent={"label": "x", "expected_cost": "down"})
        trial = json.loads(path.read_text())
        c = next(x for x in next(a for a in trial["assumptions"] if a["test"] == "C05")["cases"] if x["case"] == "low")
        c["change_vs_base"]["total_cost_pct"] = 2.0
        path.write_text(json.dumps(trial))
        with self.assertRaises(b.NotPublishable):
            self.case(path)

    def test_cases_not_yet_published_show_as_being_checked(self):
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        for sub in ("data/site", "data/results", "data/targets", "data/runs", "data/surrogate"):
            src = ROOT / sub
            if src.exists():
                shutil.copytree(src, tmp / sub)
        trial = json.loads((tmp / "data/results/trial-1/results.json").read_text())
        c = next(x for x in next(a for a in trial["assumptions"] if a["test"] == "C05")["cases"] if x["case"] == "high")
        c["publish"] = "waiting for the NUC sample"
        (tmp / "data/results/trial-1/results.json").write_text(json.dumps(trial))
        out = b.build(tmp / "data/site/content.json", b.TARGETS, root=tmp)
        c05 = next(a for a in out["assumptions"] if a["id"] == "C05")
        high = next(c for c in c05["cases"] if c["case"] == "high")
        self.assertEqual(high["confidence"], "being_checked")
        self.assertNotIn("change_pct", high)

    def test_mix_changes_within_the_solver_gap_are_not_stated(self):
        trial = json.loads((ROOT / "data/results/trial-1/results.json").read_text())
        thr = b.mix_thresholds(trial)
        for a in b.build()["assumptions"]:
            for c in a["cases"]:
                for tech, pp in c.get("mix_moves", []):
                    self.assertGreater(abs(pp), thr[tech], (a["id"], c["case"], tech))

    def test_every_published_trial_result_carries_its_test_id(self):
        for a in b.build()["assumptions"]:
            for c in a["cases"]:
                if c["confidence"] == "checked" and "#" in c.get("run", ""):
                    self.assertEqual(c["trace"]["test_id"], f"{a['id']}/{c['case']}")


class WhatMattersMost(unittest.TestCase):
    """The answer at the top and one ranked chart: what moves CSIRO's figure, ranked by the real-world comparison."""

    def setUp(self):
        self.site = json.loads((SITE / "data" / "site.json").read_text())
        self.wm = self.site["site"]["what_matters"]
        self.html = (SITE / "index.html").read_text()
        self.app = (SITE / "assets" / "app.js").read_text()

    def test_the_answer_comes_first(self):
        hero = self.html[self.html.index('<div class="wrap hero-band">'):self.html.index("<main")]
        order = [hero.index(k) for k in ("CSIRO's answer", "With real-world figures swapped in", 'id="answer-swings"')]
        self.assertEqual(order, sorted(order))
        # The two biggest single swings come from the reality check's own ranking, not from a list kept by hand.
        rc = json.loads((SITE / "data" / "reality.json").read_text())
        main = next(x for x in rc["sections"] if x["key"] == "main")
        self.assertEqual(main["ids"][:2], ["C11", "C08"])
        self.assertIn('rw.sections.find((x) => x.key === "main")', self.app)

    def test_one_ranked_chart(self):
        self.assertNotIn('role="tablist"', self.html)
        self.assertNotIn('id="matters-chart"', self.html)
        section = self.html[self.html.index('<section id="assumptions"'):self.html.index('<section id="start"')]
        self.assertIn('id="cards"', section)
        self.assertIn('id="matters"', section)  # old links to #matters still land here
        self.assertIn("what has really happened", section)  # "the record" explained once, in plain words
        for jargon in ("at the record", "across the record's range", "GenCost's own range", "on top of first plants"):
            self.assertNotIn(jargon, self.html + self.app)

    def test_not_like_for_like_is_flagged_on_the_bar(self):
        flagged = {(a["id"], c["case"]) for a in self.site["assumptions"] for c in a["cases"] if c.get("flag")}
        self.assertEqual(flagged, {("C19", "pathway_2050_after_target"), ("C19", "pathway_2050_after_line"),
                                   ("C19", "high"), ("C19", "pathway5_2050_uncapped")})
        self.assertIn('"not like for like"', self.app)
        self.assertIn("filter((c) => !c.flag)", self.app)  # left out of the grey range

    def test_the_combined_answer(self):
        # Every measured real-world assumption at once, at CSIRO's own weather year (2011, the base's year), so it
        # compares like for like with the base; other years' weather is on lines of its own.
        sys.path.insert(0, str(ROOT / "models" / "pyomo"))
        import overrides as ov
        tests = ov.load()["tests"]
        cm = self.wm["combined"]
        self.assertEqual(cm["case"]["case"], "C11:real_world_2011")
        self.assertNotIn("weather_year", tests["C11"]["cases"]["real_world_2011"])
        # The same figures in other years' weather: shown only once each run has passed, with the year said.
        self.assertEqual({y: v["case"] for y, v in cm["years"].items()}, {str(y): f"C11:real_world_{y}" for y in range(2012, 2026)})
        for y, v in cm["years"].items():
            self.assertEqual(tests["C11"]["cases"][f"real_world_{y}"]["weather_year"], y)
            self.assertIn(f"Weather year {y} instead of 2011", tests["C11"]["cases"][f"real_world_{y}"]["intent"]["label"])
            self.assertIn("swapping data", tests["C11"]["cases"][f"real_world_{y}"]["intent"]["kinds"])
            self.assertEqual(bool(v["result"]), y in self.site["combined"]["years"])
        # 2012 is the middle of the 15 years on record, and 2019 the cheapest, by the weather year's own published changes.
        order = sorted(range(2011, 2026), key=lambda y: {"2011": 0.0}.get(str(y), next((c["change_pct"] for x in self.site["assumptions"]
                                                                                       if x["id"] == "C08" for c in x["cases"] if c["case"] == str(y)), None)))
        self.assertEqual((order[7], order[0]), (2012, 2019))
        self.assertEqual(cm["middle_year"], "2012")
        res = self.site["combined"]
        # A middle year's figure is only ever shown as a pair, from CSIRO's settings in that same year's weather.
        for y, v in res["years"].items():
            own = next(c["change_pct"] for x in self.site["assumptions"] if x["id"] == "C08" for c in x["cases"] if c["case"] == y)
            self.assertAlmostEqual(v["before"], self.site["base"]["average_cost"] * (1 + own / 100), places=3)
            self.assertGreater(v["average_cost"], v["before"])
        mid, low = res["years"]["2012"], res["years"]["2019"]
        self.assertEqual(res["middle"], f"In a middle year's weather, the same swap takes ${mid['before']:.1f} to ${mid['average_cost']:.1f}.")
        self.assertIn(f"the middle of the 15, the same swap takes ${mid['before']:.1f} to ${mid['average_cost']:.1f}.", res["what"])
        self.assertIn(f"In 2019's, the cheapest at CSIRO's settings, the same swap takes ${low['before']:.1f} to ${low['average_cost']:.1f}.", res["weather"])
        rises = sorted([res["average_cost"] - self.site["base"]["average_cost"]] + [v["average_cost"] - v["before"] for v in res["years"].values()])
        if len(rises) == 15:
            self.assertIn(f"The swap raises the cost in all 15 years, by ${rises[0]:.1f} to ${rises[-1]:.1f} per MWh; the middle rise is ${rises[7]:.1f}.", res["weather"])
        else:
            self.assertNotIn("all 15 years", res["weather"])
        for v in (mid, low):  # shown to one decimal, a browser and Python must round the same way
            for k in ("before", "average_cost"):
                self.assertNotIn(round(v[k] * 1000) % 100, (49, 50, 51), (k, v[k]))
        self.assertEqual(len(cm["included"]), 7)
        self.assertIn("with seven assumptions that differ from the real-world record", res["what"])
        cards = {f"{a['id']}/{c['case']}": c.get("change_pct") for a in self.site["assumptions"] for c in a["cases"]}
        years = [cards[f"C08/{y}"] for y in range(2012, 2026)]
        self.assertIn(f"comes out {abs(max(years)):.1f}% to {abs(min(years)):.1f}% cheaper than 2011", res["weather"])
        if not cm["case"].get("result"):
            self.assertEqual(res["status"], "being_worked_out")
            return
        self.assertEqual(res["status"], "worked_out")
        run = json.loads((ROOT / cm["case"]["result"]).read_text())
        c = [x for a in run["assumptions"] for x in a["cases"] if x.get("case") == "real_world_2011"][0]
        self.assertEqual(c["publish"], "yes")
        ch = c["change_vs_base"]
        pct = ch["average_cost_per_mwh"] / (c["result"]["average_cost_per_mwh"] - ch["average_cost_per_mwh"]) * 100
        self.assertAlmostEqual(res["change_pct"], round(pct, 3), places=3)
        self.assertAlmostEqual(res["average_cost"], round(self.site["base"]["average_cost"] * (1 + pct / 100), 2), places=2)
        # Each number in the explanation is the named card's, as the page shows it.
        for key in re.findall(r"\{([A-Z0-9]+/[a-z0-9_]+)\}", cm["why"]):
            v = cards[key]
            self.assertIn(("\u2212" if v < 0 else "+") + f"{abs(v):.1f}%", res["why"], key)
        self.assertIn(f"move the cost by +{res['change_pct']:.1f}%", res["why"])

    def test_the_combined_answer_needs_its_run_to_pass(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_site as bs
        content = json.loads((ROOT / "data" / "site" / "content.json").read_text())
        content["site"]["what_matters"]["combined"]["case"]["result"] = "x/results.json"
        assumptions = self.site["assumptions"]
        real = bs.trial_case
        try:
            bs.trial_case = lambda *a: {"change_pct": 0.473, "average_cost_from_published": 128.0, "run": "x"}
            got = bs.combined_case(content, {"average_cost": 127.4}, ROOT, [], assumptions)
            self.assertEqual((got["status"], got["average_cost"]), ("worked_out", 128.0))
            def held(*a):
                raise bs.NotPublishable("held")
            bs.trial_case = held
            got = bs.combined_case(content, {"average_cost": 127.4}, ROOT, [], assumptions)
            self.assertEqual(got["status"], "being_worked_out")
            self.assertIn("cheaper than 2011", got["weather"])  # the weather line stands on its own
        finally:
            bs.trial_case = real

    def test_how_we_know_and_the_second_button(self):
        html = (SITE / "index.html").read_text()
        hero = html[html.index('class="wrap hero-band"'):html.index("<main")]
        self.assertIn("How it's checked:", hero)
        self.assertIn("46 checks on each", hero)
        self.assertIn('href="https://github.com/izy/nem2050-explorer"', hero)
        self.assertIn('href="sliders.html">Try your own settings</a>', hero)

    def test_first_page_claims_no_more_than_was_done(self):
        """No "right", no "early version" once every assumption has results, and the not-peer-reviewed line near the top."""
        html = (SITE / "index.html").read_text()
        self.assertNotIn("it's right", html)
        site = json.loads((SITE / "data" / "site.json").read_text())["site"]
        self.assertIn("Not peer-reviewed", site["notice"])
        self.assertNotIn("Early version", site["notice"])
        self.assertIn("Biggest swings from real-world figures, without nuclear", (SITE / "assets" / "app.js").read_text())

    def test_the_chart_is_on_the_page(self):
        html = (SITE / "index.html").read_text()
        self.assertIn('id="cards"', html)
        self.assertIn('href="#mixes">Why start at 70%?', html)


class Page(unittest.TestCase):
    def setUp(self):
        self.html = (SITE / "index.html").read_text()

    def test_independent_name(self):
        title = re.search(r"<title>(.*?)</title>", self.html, re.S).group(1)
        for word in ("GenCost", "CSIRO", "AEMO"):
            self.assertNotIn(word, title)
        site = json.loads(b.CONTENT.read_text())["site"]
        for word in ("GenCost", "CSIRO", "AEMO"):
            self.assertNotIn(word, site["title"])

    def test_credits(self):
        self.assertIn("not affiliated with or endorsed by CSIRO or AEMO", self.html)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", self.html)
        self.assertIn("https://doi.org/10.25919/hzm1-sj46", self.html)
        self.assertIn("https://doi.org/10.25919/kqv8-7m04", self.html)
        self.assertIn("https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions", self.html)

    def test_licence_line(self):
        footer = self.html[self.html.index('<footer'):]
        self.assertIn("results, data and text are licensed under", footer)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", footer)
        self.assertTrue((ROOT / "LICENSE").read_text().startswith("MIT License"))
        self.assertIn("CC BY 4.0", (ROOT / "LICENSE-results.md").read_text())

    def test_generation_basis_note_holds(self):
        gb = b.build()["generation_basis"]
        # The bar's renewable share is above the target because generation exceeds the target's base.
        self.assertGreaterEqual(gb["renewable_pct_of_generation"], gb["target_renewable_pct"])
        self.assertAlmostEqual(gb["renewable_pct_of_generation"] + gb["fossil_pct_of_generation"], 100, places=1)

    def test_no_technical_run_references_on_the_page(self):
        # The site is for the general public: run names and links stay in the data files and repo.
        js = (SITE / "assets/app.js").read_text()
        for word in ("run_ref", "c.run", "tree/main", "pyomo", "Confidence:"):
            self.assertNotIn(word, js)
        for word in ("pyomo", "linopy", "HiGHS", "GAMS", "PCHIP"):
            self.assertNotIn(word, self.html)

    def test_stylesheet_braces_balance(self):
        # An unclosed rule swallows everything after it (17 Dec 2026: a merge dropped one brace).
        css = re.sub(r"/\*.*?\*/", "", (SITE / "assets/style.css").read_text(), flags=re.S)
        depth = 0
        for ch in css:
            depth += (ch == "{") - (ch == "}")
            self.assertGreaterEqual(depth, 0)
        self.assertEqual(depth, 0)

    def test_every_page_has_the_same_menu(self):
        # The same header and menu on every page, one Menu button on phones.
        labels = None
        for path in sorted(SITE.glob("*.html")):
            text = path.read_text()
            nav = re.search(r'<nav class="site-nav" id="site-nav"[^>]*>(.*?)</nav>', text, re.S)
            self.assertIsNotNone(nav, path.name)
            these = re.findall(r"<a [^>]*>([^<]+)</a>", nav.group(1))
            labels = labels or these
            self.assertEqual(these, labels, path.name)
            self.assertIn('class="menu-button"', text, path.name)
            self.assertRegex(text, r'<script src="/?assets/nav\.js" defer></script>', path.name)
        # The shared menu (scripts/shared_chrome.py), the same on both sites.
        self.assertEqual(labels, ["The 2050 answer", "Try it", "Against the real world", "Today&#x27;s grid", "Make a chart", "Data for developers", "About"]
                         if "&#x27;" in labels[3] else ["The 2050 answer", "Try it", "Against the real world", "Today's grid", "Make a chart", "Data for developers", "About"])

    def test_shared_header_footer_and_previews_are_current(self):
        import subprocess
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "shared_chrome.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for path in sorted(SITE.glob("*.html")):
            text = path.read_text()
            for marker in ("shared meta", "shared header", "shared footer"):
                self.assertIn(f"<!-- {marker}:", text, f"{path.name}: {marker}")
            self.assertIn('property="og:image"', text, path.name)
            self.assertIn("corrections@gencost2050.au", text, path.name)
        upd = json.loads((SITE / "data" / "updated.json").read_text())
        self.assertEqual(upd, json.loads(b.dumps(b.updated())))

    def test_preview_image_shows_the_current_figures(self):
        drawn = json.loads((SITE / "img" / "preview.json").read_text())
        d = json.loads((SITE / "data" / "site.json").read_text())
        self.assertEqual(drawn, {"base": round(d["base"]["average_cost"], 1), "real_world": round(d["combined"]["average_cost"], 1),
                                 "middle_year_before": round(d["combined"]["years"]["2012"]["before"], 1),
                                 "middle_year_real_world": round(d["combined"]["years"]["2012"]["average_cost"], 1)},
                         "the share picture is stale: run python3 scripts/build_preview.py")
        # Every page names the new picture, and links kept from before get the same one.
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_preview
        for path in sorted(SITE.glob("*.html")):
            self.assertIn(f'content="https://gencost2050.au/img/{build_preview.NAMES[0]}"', path.read_text(), path.name)
        self.assertEqual(len({(SITE / "img" / n).read_bytes() for n in build_preview.NAMES}), 1)

    def test_rows_and_reality_cards_link_both_ways(self):
        app = (SITE / "assets/app.js").read_text()
        self.assertIn("reality-check.html#rc-${id}", app)
        self.assertIn('fetch("data/reality.json"', app)
        self.assertIn("./#a-${c.id}", (SITE / "assets/reality.js").read_text())
        reality = json.loads((SITE / "data/reality.json").read_text())
        site = json.loads((SITE / "data/site.json").read_text())
        self.assertEqual(sorted(c["id"] for c in reality["cards"]), sorted(a["id"] for a in site["assumptions"]))

    def test_model_internals_sit_behind_technical_details(self):
        # What changed in the model, coefficients and the run line behind a closed toggle.
        js = (SITE / "assets/app.js").read_text()
        body = js[js.index("function caseResult("):js.index("// Open the assumption a link points at.")]
        tech = body.index('"Technical details"')
        for words in ('"What changed in the model"', '"From the built model"', "`Test ${t.test_id}`"):
            self.assertGreater(body.index(words), tech, words)
        self.assertNotIn("open: ", body[tech - 120:tech])

    def test_plain_labels(self):
        # Plain titles, and the wind case named for what it is.
        content = json.loads(b.CONTENT.read_text())
        short = {a["id"]: a.get("short_title") for a in content["assumptions"]}
        self.assertEqual(short["C20"], "How emissions are limited")
        self.assertEqual(short["C04"], "How long plants are paid off over")
        self.assertEqual(short["C17"], "Hydrogen and long-term storage")
        text = json.dumps(content)
        self.assertNotIn("2025 pace", text)
        self.assertIn("results across", (SITE / "assets/app.js").read_text())

    def test_everyday_terms_match_what_the_model_counts(self):
        # The line under $127.4 names what the cost covers; it must match CSIRO's published cost parts.
        html = (SITE / "index.html").read_text()
        line = re.search(r'<p class="everyday">(.*?)</p>', html, re.S).group(1)
        self.assertIn('data-fill="base-cents"', line)
        parts = set()
        with open(ROOT / "data/targets/gencost-2026-27-draft-slcoe.csv") as f:
            for row in csv.DictReader(f):
                if row["table"] == "annual_cost" and row["scenario"] == "Ren70" and row["item"] != "Total":
                    parts.add(row["item"])
        self.assertEqual(parts, {"VRECapitalCost", "PeakingCapitalCost", "BLFossilCapitalCost", "NuclearCapitalCost",
                                 "StorageCost", "OandMCost", "IBRCost", "ConnectCost", "FuelCost", "CCSCost",
                                 "REZTranCost", "OtherTranCost"})  # no network, retail or rooftop solar part
        for words in ("existing network", "poles and wires", "retailers", "aren't counted"):
            self.assertIn(words, line)

    def test_progress_line_never_says_all_checked_while_some_are_being_checked(self):
        js = (SITE / "assets/app.js").read_text()
        line = js[js.index("function progress(rows)"):js.index("function progress(rows)") + 700]
        self.assertIn("waiting ?", line)
        self.assertIn("all checked", line[line.index(":", line.index("waiting ?")):])

    def test_no_third_party_scripts_or_styles(self):
        for path in SITE.rglob("*.html"):
            text = path.read_text()
            for m in re.finditer(r'<(?:script|link)\b[^>]*(?:src|href)="([^"]+)"', text):
                self.assertFalse(re.match(r"(https?:)?//", m.group(1)), f"{path}: {m.group(0)}")

    def test_every_assumption_has_a_cartoon_without_numbers(self):
        js = (SITE / "assets/scenes.js").read_text()
        ids = [a["id"] for a in json.loads(b.CONTENT.read_text())["assumptions"]]
        for aid in ids:
            m = re.search(rf'^    {aid}: \["([^"]+)",', js, re.M)
            self.assertIsNotNone(m, f"no scene for {aid}")
            self.assertNotRegex(m.group(1), r"\d", f"{aid}: scene caption shows a number")
        # Words drawn inside the scenes carry no numbers either (results appear only once checked).
        for t in re.findall(r'label\(\d+, \d+, "([^"]*)"', js) + re.findall(r">([^<>{}$\n]*)</text>", js):
            self.assertNotRegex(t, r"\d", t)
        css = (SITE / "assets/style.css").read_text()
        self.assertIn("prefers-reduced-motion: reduce", css)

    def test_hosting_config_points_at_the_site(self):
        text = (ROOT / "wrangler.jsonc").read_text()
        cfg = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
        self.assertEqual(Path(cfg["assets"]["directory"]).resolve(), SITE.resolve())
        # Since 17 Dec 2026 the Worker has code for one daily timer (aemo-daily, worker/index.js); it hands
        # every other request back to the static files through the ASSETS binding.
        self.assertEqual(cfg.get("main"), "worker/index.js")
        self.assertEqual(cfg["assets"].get("binding"), "ASSETS")
        self.assertEqual(cfg.get("triggers", {}).get("crons"), ["31 18 * * *", "8 19 * * *", "41 20 * * *", "21 21 * * *", "17 23 * * *", "47 */2 * * *", "4-59/10 * * * *"])
        self.assertIn("env.ASSETS.fetch(request)", (ROOT / "worker" / "index.js").read_text())



class AboutText(unittest.TestCase):
    def test_the_about_text_word_for_word(self):
        import html as h
        text = (SITE / "index.html").read_text(encoding="utf-8")
        start = text.index('<section id="about"')
        about = text[start:text.index("</section>", start)]
        plain = h.unescape(re.sub(r"<[^>]+>", "", about))
        self.assertIn("An independent one-person project, built with AI tools. Figures are checked against CSIRO's, AEMO's and the AER's "
                      "published numbers; the work isn't peer-reviewed. Mistakes found after launch are listed on the Corrections page. The data site keeps a "
                      "private log of requests, including addresses and questions typed into it, for 12 months, to run and improve the site. "
                      "No cookies or tracking.", plain)
        self.assertIn('<a href="https://nemdata.gencost2050.au/corrections">Corrections page</a>', about)


if __name__ == "__main__":
    unittest.main()
