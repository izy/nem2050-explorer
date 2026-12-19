"""The reality-check page (site/reality-check.html, site/assets/reality.js, site/data/reality.json).

Only double-checked results carry numbers, never an estimate; every card's record line has a source a
reader can open; every verdict looks the same whichever way it leans; and the page is linked from the
menu.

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
        # A project still being built is "the owner's estimate during construction": that phrase is
        # about the record, not ours, and is allowed.
        # A slider estimate may stand in for a run at a record value, labelled
        # "an estimate until a run backs it", and only on a card whose size has an estimated end.
        page = json.loads((SITE / "data" / "reality.json").read_text())
        parts = [json.dumps({k: v for k, v in page.items() if k != "cards"})]
        for c in page["cards"]:
            t = json.dumps(c)
            if c["size"].get("about_ends"):
                self.assertIn("an estimate until a run backs it", t, c["id"])
                t = t.replace("an estimate until a run backs it", "")
            parts.append(t)
        text = " ".join(parts).lower().replace("owner's estimate", "owner's figure")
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
            # No direction is shown where the effect is nil or not yet worked out.
            lo, hi = c["size"]["low_pct"], c["size"]["high_pct"]
            if lo is None or round(max(abs(lo), abs(hi)), 1) == 0:
                self.assertEqual(c["arrow"], "", c["id"])
            else:
                self.assertTrue(c["arrow"].startswith("Going by the record would"), c["id"])

    def test_linked_from_the_menu_and_open_to_search_engines(self):
        # The page is linked from the menu.
        index = (SITE / "index.html").read_text()
        self.assertIn('<li><a href="https://gencost2050.au/reality-check.html">Against the real world</a></li>', index)  # the shared menu
        self.assertIn('<li><a href="reality-check.html">', index)  # the jump bar
        self.assertNotIn('name="robots"', (SITE / "reality-check.html").read_text())

    def test_order_comes_from_the_sizes(self):
        # Biggest effect first whichever way; nuclear on its own; under 1% in small
        # effects at the bottom; not measured yet last and never as zero; verdict groups in the same order.
        rank = self.check["ranking"]
        small, nuclear = rank["small_under_pct"], set(rank["nuclear"])
        size = {a["id"]: a["size"] for a in self.check["assumptions"]}
        mag = lambda i: None if size[i]["low_pct"] is None else max(abs(size[i]["low_pct"]), abs(size[i]["high_pct"]))
        secs = {sec["key"]: sec["ids"] for sec in self.page["sections"]}
        self.assertEqual([sec["key"] for sec in self.page["sections"]], ["main", "nuclear", "small", "unmeasured"])
        order = [i for sec in self.page["sections"] for i in sec["ids"]]
        self.assertEqual(sorted(order), sorted(size))
        self.assertEqual([c["id"] for c in self.page["cards"]], order)
        for key in ("main", "nuclear", "small"):
            ids = secs[key]
            self.assertEqual([mag(i) for i in ids], sorted((mag(i) for i in ids), reverse=True), key)
        self.assertTrue(all(i not in nuclear and mag(i) >= small for i in secs["main"]))
        self.assertEqual(set(secs["nuclear"]), nuclear)
        self.assertTrue(all(i not in nuclear and mag(i) < small for i in secs["small"]))
        self.assertTrue(all(mag(i) is None for i in secs["unmeasured"]))
        self.assertTrue(all(mag(i) is not None for k in ("main", "nuclear", "small") for i in secs[k]))
        for g in self.page["groups"]:
            self.assertEqual(g["ids"], [i for i in order if i in g["ids"]], g["title"])
        for c in self.page["cards"]:
            self.assertRegex(c["size_text"], r"^(about )?(no change|[+\u2212]\d+\.\d%)( to (about )?([+\u2212]\d+\.\d%))?$|^not yet compared$", c["id"])
            # "about" marks a slider estimate, and only an estimated end carries it.
            self.assertEqual(c["size_text"].count("about "), len(c["size"]["about_ends"]), c["id"])
            self.assertTrue(c["verdict_label"], c["id"])

    def test_home_page_ranks_by_the_same_data(self):
        # The home page's first tab is ranked by this page's sizes, from this page's data.
        index = (SITE / "index.html").read_text()
        app = (SITE / "assets" / "app.js").read_text()
        self.assertNotIn("Ranked by our widest tests", index)
        self.assertIn("rw.sections.map", app)
        self.assertIn('fetch("data/reality.json"', app)

    def test_plain_words_for_the_public(self):
        text = json.dumps(self.page) + (SITE / "reality-check.html").read_text()
        for word in ("pyomo", "linopy", "HiGHS", "GAMS", "batch R", "run_ref", "REZTx", "TxCap"):
            self.assertNotIn(word, text)
        self.assertNotRegex(text, r"\b(wrong|lies|misleading)\b")


if __name__ == "__main__":
    unittest.main()
