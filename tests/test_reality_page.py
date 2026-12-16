"""The reality-check preview page (site/reality-check.html, site/assets/reality.js, site/data/reality.json).

Only double-checked results carry numbers, never an estimate; every card's record line has a source a
reader can open; every verdict looks the same whichever way it leans; and the page is not linked from
the site until Isaac has seen it.

Run with: python3 -m unittest discover -s tests
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_reality as br  # noqa: E402

SITE = ROOT / "site"


class RealityPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = json.loads((SITE / "data" / "reality.json").read_text())
        cls.site = json.loads((SITE / "data" / "site.json").read_text())
        cls.check = json.loads((ROOT / "data" / "assumptions" / "reality-check.json").read_text())

    def test_committed_page_data_is_current(self):
        self.assertEqual(br.build(), self.page, "run scripts/build_reality.py")

    def test_every_assumption_once(self):
        self.assertEqual(sorted(c["id"] for c in self.page["cards"]), sorted(a["id"] for a in self.check["assumptions"]))
        ids = [i for g in self.page["groups"] for i in g["ids"]]
        self.assertEqual(sorted(ids), sorted(c["id"] for c in self.page["cards"]))

    def test_numbers_only_from_double_checked_results(self):
        cases = {f"{a['id']}/{c['case']}": c for a in self.site["assumptions"] for c in a["cases"]}
        for card in self.page["cards"]:
            for n in card["nearest"]:
                c = cases[f"{card['id']}/{n['case']}"]
                if c["confidence"] == "checked":
                    self.assertEqual(n["status"], "checked")
                    self.assertAlmostEqual(n["change_pct"], c["change_pct"], places=3)
                else:
                    self.assertEqual(n["status"], "not_run")
                    self.assertNotIn("change_pct", n)

    def test_no_estimates_on_the_page(self):
        # Estimates are worded "at most +x%" or "at least -x%" in the repo; none may reach the page.
        text = (SITE / "data" / "reality.json").read_text().lower()
        for word in ("estimate", "bound", "same-build", "same build"):
            self.assertNotIn(word, text, msg=word)
        self.assertIsNone(re.search(r"at (most|least) [+\u2212-]\d", text))
        self.assertNotIn("bounds", (SITE / "assets" / "reality.js").read_text())

    def test_every_record_line_has_a_source_a_reader_can_open(self):
        for card in self.page["cards"]:
            self.assertTrue(card["record"].strip(), card["id"])
            self.assertTrue(card["sources"], card["id"])
            for s in card["sources"]:
                self.assertRegex(s["link"], r"^https://", card["id"])
                self.assertTrue(s["name"].strip(), card["id"])

    def test_same_look_both_ways(self):
        # One badge class for every verdict; no colour or class tied to a direction.
        css = (SITE / "assets" / "style.css").read_text()
        self.assertIn(".rc-badge {", css)
        self.assertNotRegex(css, r"\.rc-badge[-.][a-z]")
        js = (SITE / "assets" / "reality.js").read_text()
        self.assertEqual(js.count("rc-badge"), 1)
        self.assertNotRegex(js, r"--(up|down)\b")
        lower = [c for c in self.page["cards"] if c["verdict"] == "looks_lower"]
        higher = [c for c in self.page["cards"] if c["verdict"] == "looks_higher"]
        self.assertTrue(lower and higher)
        for c in lower + higher:
            self.assertTrue(c["arrow"].startswith("Going by the record would"), c["id"])

    def test_not_linked_and_not_indexed(self):
        html = (SITE / "reality-check.html").read_text()
        self.assertIn('<meta name="robots" content="noindex">', html)
        for path in SITE.rglob("*.html"):
            if path.name != "reality-check.html":
                self.assertNotIn("reality-check", path.read_text(), path.name)
        for path in (SITE / "assets").glob("*.js"):
            if path.name != "reality.js":
                self.assertNotIn("reality-check", path.read_text(), path.name)

    def test_plain_words_for_the_public(self):
        text = json.dumps(self.page) + (SITE / "reality-check.html").read_text()
        for word in ("pyomo", "linopy", "HiGHS", "GAMS", "batch R", "run_ref", "REZTx", "TxCap"):
            self.assertNotIn(word, text)
        self.assertNotRegex(text, r"\b(wrong|lies|misleading)\b")


if __name__ == "__main__":
    unittest.main()
