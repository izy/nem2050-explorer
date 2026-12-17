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
    """Isaac, 14 December 2026: intent before the run, change record after, gate, tracing, mix wording."""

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
    """The home page's three lines name what moves the cost most and least; they must match the results."""

    def setUp(self):
        self.site = json.loads((SITE / "data" / "site.json").read_text())
        self.wm = self.site["site"]["what_matters"]
        self.size = {}
        for a in self.site["assumptions"]:
            shown = [abs(c["change_pct"]) for c in a["cases"] if c["confidence"] == "checked"]
            if shown:
                self.size[a["id"]] = max(shown)

    def test_the_named_biggest_are_the_biggest(self):
        # Nuclear (C01 to C03) counts as one: the line names it once.
        group = lambda i: "nuclear" if i in ("C01", "C02", "C03") else i
        by_group = {}
        for i, v in self.size.items():
            by_group[group(i)] = max(v, by_group.get(group(i), 0))
        named = {group(i) for i in self.wm["most"]["ids"]}
        top = sorted(by_group, key=by_group.get, reverse=True)[:len(named)]
        self.assertEqual(set(top), named)
        for g in named:
            self.assertGreaterEqual(by_group[g], 20.0, g)  # "a fifth or more"

    def test_the_named_smallest_moved_it_least(self):
        # Isaac, 17 Dec 2026, 11:15 am: nothing is said to "barely matter" unless it has been measured against the
        # record; the tests tab names what moved it least in our tests, leaving out what isn't measured yet (C06).
        rc = json.loads((SITE / "data" / "reality.json").read_text())
        unmeasured = {c["id"] for c in rc["cards"] if c["size"]["basis"] == "not_measured"}
        small = {i for i, v in self.size.items() if v <= 1.2} - unmeasured  # "about 1% or less"
        self.assertEqual(small, set(self.wm["least"]["ids"]))
        self.assertIn("C06", unmeasured)
        html = (SITE / "index.html").read_text()
        section = html[html.index('<section id="matters"'):html.index('<section id="start"')]
        self.assertNotIn("barely", (json.dumps(self.wm) + section).lower())

    def test_two_tabs_real_world_first(self):
        html = (SITE / "index.html").read_text()
        section = html[html.index('<section id="matters"'):html.index('<section id="start"')]
        self.assertNotIn("Ranked by our widest tests", html)
        tabs = self.wm["tabs"]
        self.assertIn(f'aria-selected="true">{tabs["real_world"]}</button>', section)
        self.assertIn(f'aria-selected="false" tabindex="-1">{tabs["tests"]}</button>', section)
        rw, tests = section.index('id="panel-rw"'), section.index('id="panel-tests"')
        self.assertLess(rw, tests)
        self.assertIn('id="rw-matters"', section[rw:tests])
        self.assertIn('id="matters-chart"', section[tests:])
        self.assertIn('id="key-lines"', section[tests:])
        self.assertIn("hidden>", section[tests:section.index(">", tests) + 8])
        # The combined answer comes before both tabs.
        self.assertLess(section.index('id="combined"'), section.index('role="tablist"'))

    def test_the_combined_answer(self):
        # Isaac, 17 Dec 2026, 11:15 am: the combined case at a middle weather year (2015), with 2019 and CSIRO's 2011 for
        # the range; "being worked out" until all three pass the checks.
        sys.path.insert(0, str(ROOT / "models" / "pyomo"))
        import overrides as ov
        tests = ov.load()["tests"]
        cm = self.wm["combined"]
        self.assertEqual({k: (c["case"], c["weather_year"]) for k, c in cm["cases"].items()},
                         {"main": ("C11:real_world_2015", "2015"), "low": ("C11:real_world_2019", "2019"), "high": ("C11:real_world_2011", "2011")})
        for c in cm["cases"].values():
            t, k = c["case"].split(":")
            self.assertEqual(tests[t]["cases"][k].get("weather_year", "2011"), c["weather_year"])
        res = self.site["combined"]
        if not all(c.get("result") for c in cm["cases"].values()):
            self.assertEqual(res, {"status": "being_worked_out"})
        if res["status"] == "worked_out":
            costs = [res[k]["average_cost"] for k in ("main", "low", "high")]
            self.assertEqual(res["range"], [min(costs), max(costs)])
        self.assertEqual(cm["pending"], "being worked out")

    def test_the_combined_answer_needs_all_three_to_pass(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_site as bs
        content = json.loads((ROOT / "data" / "site" / "content.json").read_text())
        spec = content["site"]["what_matters"]["combined"]["cases"]
        for c, pct in zip(spec.values(), (3.0, 1.0, 5.0)):
            c["result"] = f"x/{c['weather_year']}.json"
        base = {"average_cost": 100.0}
        def fake(path, test, case, base_, names, fail=None):
            if fail and case == fail:
                raise bs.NotPublishable("held")
            pct = {"real_world_2015": 3.0, "real_world_2019": 1.0, "real_world_2011": 5.0}[case]
            return {"change_pct": pct, "average_cost_from_published": 100.0 + pct, "run": f"{path}#{test}/{case}"}
        real = bs.trial_case
        try:
            bs.trial_case = fake
            got = bs.combined_case(content, base, ROOT, [])
            self.assertEqual(got["status"], "worked_out")
            self.assertEqual((got["main"]["average_cost"], got["range"]), (103.0, [101.0, 105.0]))
            bs.trial_case = lambda *a: fake(*a, fail="real_world_2019")
            self.assertEqual(bs.combined_case(content, base, ROOT, []), {"status": "being_worked_out"})
        finally:
            bs.trial_case = real

    def test_how_we_know_and_the_second_button(self):
        html = (SITE / "index.html").read_text()
        hero = html[html.index('class="wrap hero-band"'):html.index("</header>")]
        self.assertIn("How we know it's right:", hero)
        self.assertIn("46 checks on each", hero)
        self.assertIn('href="https://github.com/izy/nem2050-explorer"', hero)
        self.assertIn('href="sliders.html">Try your own settings</a>', hero)

    def test_the_chart_is_on_the_page(self):
        html = (SITE / "index.html").read_text()
        self.assertIn('id="matters-chart"', html)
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
        # Isaac, 17 Dec 2026: the same header and menu on every page, one Menu button on phones.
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
        self.assertEqual(len(labels), 6)

    def test_every_header_says_it_is_independent(self):
        # Isaac, 17 Dec 2026, 11:25 am: "Independent: not CSIRO or AEMO" in the header on every page, visible on
        # phones without opening the menu (so outside the nav), linking to the About section.
        for path in sorted(SITE.glob("*.html")):
            text = path.read_text()
            header = text[text.index("<header"):text.index("</header>")]
            nav = re.search(r'<nav class="site-nav".*?</nav>', header, re.S).group(0)
            m = re.search(r'<a class="indep" href="([^"]+)">([^<]+)</a>', header)
            self.assertEqual(html.unescape(m.group(2)).replace("\xa0", " "), "Independent: not CSIRO or AEMO", path.name)
            self.assertIsNotNone(m, path.name)
            self.assertNotIn("indep", nav, path.name)
            self.assertTrue(m.group(1).endswith("#about"), path.name)
            about = re.search(r'<a href="([^"]*#about)">About</a>', nav).group(1)
            self.assertEqual(m.group(1), about, path.name)

    def test_rows_and_reality_cards_link_both_ways(self):
        app = (SITE / "assets/app.js").read_text()
        self.assertIn("reality-check.html#rc-${id}", app)
        self.assertIn('fetch("data/reality.json"', app)
        self.assertIn("./#a-${c.id}", (SITE / "assets/reality.js").read_text())
        reality = json.loads((SITE / "data/reality.json").read_text())
        site = json.loads((SITE / "data/site.json").read_text())
        self.assertEqual(sorted(c["id"] for c in reality["cards"]), sorted(a["id"] for a in site["assumptions"]))

    def test_model_internals_sit_behind_technical_details(self):
        # Isaac, 17 Dec 2026: what changed in the model, coefficients and the run line behind a closed toggle.
        js = (SITE / "assets/app.js").read_text()
        body = js[js.index("function caseResult("):js.index("// Open the assumption a link points at.")]
        tech = body.index('"Technical details"')
        for words in ('"What changed in the model"', '"From the built model"', "`Test ${t.test_id}`"):
            self.assertGreater(body.index(words), tech, words)
        self.assertNotIn("open: ", body[tech - 120:tech])

    def test_plain_labels(self):
        # Isaac, 17 Dec 2026: plain titles, and the wind case named for what it is.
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

    def test_phone_rows_name_their_two_biggest_results(self):
        js = (SITE / "assets/app.js").read_text()
        self.assertIn(".slice(0, 2)", js[js.index("const named"):js.index("const named") + 200])
        self.assertIn('class: `tname', js)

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
        self.assertEqual(cfg.get("triggers", {}).get("crons"), ["41 20 * * *"])
        self.assertIn("env.ASSETS.fetch(request)", (ROOT / "worker" / "index.js").read_text())


if __name__ == "__main__":
    unittest.main()
