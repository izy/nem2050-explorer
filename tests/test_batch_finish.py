"""scripts/batch_finish.py and scripts/automerge_scope.py on made-up run records, in a copy of this
repository: which cases go on the site without a person (passes, builders match, not a top-three
mover, on the site's list, not already shown, no hand-written note), that content.json changes only
in each case's result and confidence, and that the scope check refuses anything else (decision f,
15 December 2026)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import automerge_scope as sc  # noqa: E402
import batch_finish as bf  # noqa: E402
from test_compare_trial import write_run  # noqa: E402

BASE = 1e10
# case: (total cost change, change-record kind, builders match)
CASES = {
    "C06:high": (0.10, "time_steps:changed", True),       # the three biggest movers go for review
    "C06:low": (0.05, "time_steps:changed", True),
    "C14:high": (0.03, "data:swapped", True),
    "C14:low": (0.005, "data:swapped", True),             # publishes
    "C19:wind_cap_1_5": (0.004, "limit:tightened", True), # publishes
    "C08:multi_year": (0.001, "data:swapped", False),     # no builders match
    "C06:mean_2h": (-0.002, "data:swapped", True),        # has a hand-written note
    "C05:rate_5": (0.20, "data:swapped", True),           # slider data, not a card: listed, and not a mover
    "C05:tx_5": (-0.001, "cost:cheaper", True),           # publishes, and is on the reality-check page
}
# Shown cards re-solved: (case, the re-solve's total cost as a share of the published one).
SHOWN = {"C07:low": 1.0, "C07:high": 1.01}


def published_musd(test: str, case: str) -> float:
    pub = json.loads((ROOT / "data/results/batch-def/results.json").read_text())
    return next(c["total_cost_musd"] for e in pub["assumptions"] if e["test"] == test for c in e["cases"] if c["case"] == case)


def site_case(site: dict, test: str, case: str) -> dict:
    return next(c for a in site["assumptions"] if a["id"] == test for c in a["cases"] if c["case"] == case)


class BatchFinish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.repo = cls.tmp / "repo"
        shutil.copytree(ROOT, cls.repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        # The site's list changes as batches publish, so set the cases' starting states here: every case in
        # CASES not yet shown (C06 mean_2h with a hand-written note), then rebuild the pages to match.
        content_path = cls.repo / bf.CONTENT
        content = json.loads(content_path.read_text())
        for x in content["assumptions"]:
            for c in x["cases"]:
                k = f"{x['id']}:{c['case']}"
                if k in CASES:
                    c["confidence"] = "being_checked" if k == "C06:mean_2h" else "not_tested"
                    # made-up answers can't be measured from a real reference case (C14's forecasts are)
                    for f in ("result", "run", "base_run", "run_ref", "measured_from"):
                        c.pop(f, None)
                    if k == "C06:mean_2h":
                        c["note"] = c.get("note") or "A note written about an earlier answer."
        content_path.write_text(bf.dump(content, 2))
        bf.build_pages(cls.repo)
        nuc, rec, bld = cls.tmp / "nuc", cls.tmp / "records", cls.tmp / "builders"
        write_run(nuc / "Ren70", BASE)
        objectives = {k: BASE * (1 + v[0]) for k, v in CASES.items()}
        objectives.update({k: published_musd(*k.split(":")) * 1e6 * f for k, f in SHOWN.items()})
        kinds = {**{k: (v[1], v[2]) for k, v in CASES.items()}, **{k: ("data:swapped", True) for k in SHOWN}}
        for k, obj in objectives.items():
            kind, match = kinds[k]
            t, c = k.split(":")
            write_run(nuc / f"Ren70-{t}-{c}", obj)
            d = rec / f"change-record-Ren70-{t}-{c}"
            d.mkdir(parents=True)
            (d / "record.json").write_text(json.dumps({
                "items": [{"kind": kind, "text": f"{k} as the test says", "count": 1}], "model": {},
                "model_plain": ["1,234 coefficients differ"], "model_commit": "abc", "test_file_blob": "def"}))
            (d / "record.md").write_text(f"# {k}\n")
            b = bld / f"builders-1234567-Ren70-{t}-{c}"
            b.mkdir(parents=True)
            (b / "compare.json").write_text(json.dumps({"match": match}))
        cls.before = json.loads((cls.repo / bf.CONTENT).read_text())
        cls.summary_path = cls.tmp / "summary.json"
        bf.main(["--name", "test-batch", "--cases", "base," + ",".join(list(CASES) + list(SHOWN)), "--nuc", str(nuc), "--records", str(rec),
                 "--builders", str(bld), "--nuc-runs", "1111111", "--base-run", "", "--builders-run", "1234567",
                 "--change-records-run", "7654321", "--summary", str(cls.summary_path), "--root", str(cls.repo)])
        cls.summary = json.loads(cls.summary_path.read_text())
        cls.after = json.loads((cls.repo / bf.CONTENT).read_text())
        cls.site = json.loads((cls.repo / bf.SITE).read_text())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_only_passing_cases_off_the_people_lists_publish(self):
        self.assertEqual(sorted(self.summary["published"]), ["C05:tx_5", "C14:low", "C19:wind_cap_1_5"])
        for k in ("C14:low", "C19:wind_cap_1_5"):
            t, c = k.split(":")
            self.assertEqual(site_case(self.site, t, c)["confidence"], "checked")

    def test_top_three_movers_go_for_review(self):
        self.assertEqual([m["case"] for m in self.summary["for_review"]["biggest_movers"]],
                         ["C06:high", "C06:low", "C14:high"])
        self.assertEqual(site_case(self.site, "C06", "high")["confidence"], "not_tested")

    def test_no_builders_match_and_notes_go_to_a_chat(self):
        chat = self.summary["for_a_chat"]
        self.assertEqual(chat["builders_not_matched"], ["C08:multi_year"])
        self.assertEqual([x["case"] for x in chat["has_a_note"]], ["C06:mean_2h"])
        self.assertTrue(self.summary["needs_a_person"])

    def test_content_changes_only_result_and_confidence(self):
        self.assertEqual(sc.content_changes(self.before, self.after), [])
        c = site_case(self.after, "C14", "low")
        self.assertEqual(c["result"], "data/results/test-batch/results.json")

    def test_files_written(self):
        self.assertTrue((self.repo / "data/trials/test-batch.json").exists())
        self.assertTrue((self.repo / "data/results/test-batch/results.json").exists())
        self.assertTrue((self.repo / "data/results/test-batch/records/Ren70-C14-low/record.json").exists())
        trial = json.loads((self.repo / "data/trials/test-batch.json").read_text())
        self.assertEqual(sorted(trial["builders"]["matched"]), sorted([k for k, v in CASES.items() if v[2]] + list(SHOWN)))

    def test_slider_data_is_listed_not_a_mover(self):
        self.assertEqual([x["case"] for x in self.summary["for_a_chat"]["not_on_the_site_list"]], ["C05:rate_5"])
        self.assertNotIn("C05:rate_5", [m["case"] for m in self.summary["for_review"]["biggest_movers"]])

    def test_shown_cards_are_never_replaced_and_their_re_solves_are_compared(self):
        shown = {x["case"]: x for x in self.summary["for_a_chat"]["already_shown"]}
        self.assertEqual(sorted(shown), ["C07:high", "C07:low"])
        self.assertAlmostEqual(shown["C07:low"]["differs_pct"], 0.0, places=3)
        self.assertFalse(shown["C07:low"]["over_0_1pct"])
        self.assertAlmostEqual(shown["C07:high"]["differs_pct"], 1.0, places=2)
        self.assertEqual([x["case"] for x in self.summary["for_review"]["resolves_differ"]], ["C07:high"])
        for k in SHOWN:
            t, c = k.split(":")
            self.assertEqual(site_case(self.after, t, c), site_case(self.before, t, c))

    def test_every_page_built_from_the_pointers_is_current(self):
        import subprocess  # noqa: PLC0415
        if (self.repo / "site/data/reality.json").exists():
            page = json.loads((self.repo / "site/data/reality.json").read_text())
            tx5 = next(n for c in page["cards"] if c["id"] == "C05" for n in c["nearest"] if n["case"] == "tx_5")
            self.assertEqual(tx5["status"], "checked")
        for builder, out in [("build_site.py", "site.json"), ("build_reality.py", "reality.json")]:
            if not (self.repo / "scripts" / builder).exists():
                continue
            fresh = self.tmp / f"fresh-{out}"
            subprocess.run([sys.executable, "-I", str(self.repo / "scripts" / builder), "--out", str(fresh)],
                           check=True, capture_output=True, cwd=self.repo)
            self.assertEqual(json.loads(fresh.read_text()), json.loads((self.repo / "site/data" / out).read_text()), builder)

    def test_refuses_an_existing_name(self):
        with self.assertRaises(SystemExit):
            bf.main(["--name", "test-batch", "--cases", "C14:low", "--nuc", str(self.tmp / "nuc"),
                     "--nuc-runs", "1111111", "--root", str(self.repo)])


class Scope(unittest.TestCase):
    CONTENT = {"site": {"title": "x"}, "assumptions": [
        {"id": "C14", "title": "Demand", "cases": [{"case": "low", "label": "Lower demand", "confidence": "not_tested"}]}]}

    def check(self, changes, after):
        return sc.check(changes, lambda p: json.dumps(self.CONTENT), lambda p: json.dumps(after))

    def edited(self, **case):
        after = json.loads(json.dumps(self.CONTENT))
        after["assumptions"][0]["cases"][0].update(case)
        return after

    def test_results_and_pointers_are_in_scope(self):
        after = self.edited(confidence="checked", result="data/results/batch-x/results.json")
        self.assertEqual(self.check([("A", "data/results/batch-x/results.json"), ("A", "data/trials/batch-x.json"),
                                     ("M", "site/data/site.json"), ("M", "data/site/content.json")], after), [])

    def test_the_results_date_is_in_scope(self):
        # A batch judged after midnight moves the footer's results date (site/data/updated.json, generated and
        # checked current by tests/test_site.py): that alone mustn't stop its results merging.
        self.assertEqual(self.check([("M", "site/data/updated.json")], self.edited()), [])

    def test_words_are_out_of_scope(self):
        self.assertTrue(self.check([("M", "data/site/content.json")], self.edited(label="Much lower demand")))
        self.assertTrue(self.check([("M", "data/site/content.json")], self.edited(note="A new note")))

    def test_other_files_are_out_of_scope(self):
        for ch in [("M", "data/trials/batch-a.json"), ("M", "scripts/build_site.py"), ("D", "data/results/x/results.json"),
                   ("M", "site/index.html"), ("A", ".github/workflows/x.yml")]:
            self.assertTrue(self.check([ch], self.CONTENT), ch)

    def test_a_bad_result_path_or_confidence_is_out_of_scope(self):
        self.assertTrue(self.check([("M", "data/site/content.json")], self.edited(result="../elsewhere.json")))
        self.assertTrue(self.check([("M", "data/site/content.json")], self.edited(confidence="sure")))


if __name__ == "__main__":
    unittest.main()
