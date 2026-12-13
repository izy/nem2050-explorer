"""Checks on the assumptions register (data/assumptions/ and docs/assumptions-register.md).

The .gdx comparison runs only when NEM_SEM_GDX names CSIRO's DataUpLoad2050.gdx and gdxdump
is available (scripts/build_gdx.sh); otherwise it is skipped.

Run with: python3 -m unittest discover -s tests
"""
import csv
import os
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_register as cr  # noqa: E402

DOC = ROOT / "docs" / "assumptions-register.md"


def ranges() -> list[dict]:
    with open(cr.RANGES, newline="") as f:
        return list(csv.DictReader(f))


class Inputs(unittest.TestCase):
    def setUp(self):
        self.rows = cr.load()

    def test_ids_unique_and_fields_filled(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            for field in ("input", "symbol", "value", "unit", "sem_source", "status", "cuts"):
                self.assertTrue(r[field].strip(), f"{r['id']} has no {field}")
            self.assertIn(r["status"], cr.STATUSES, r["id"])
            float(r["value"])

    def test_published_figures_agree(self):
        compared = 0
        for r in self.rows:
            result = cr.published_check(r)
            if result is not None:
                compared += 1
                self.assertEqual(result, "", f"{r['id']}: {result}")
        self.assertGreater(compared, 70)

    def test_matches_name_a_published_source(self):
        for r in self.rows:
            if r["status"] in ("matches", "differs", "code overrides"):
                self.assertTrue(r["published_source"].strip(), r["id"])

    def test_code_overrides_give_value_as_run(self):
        for r in self.rows:
            if r["status"] == "code overrides":
                self.assertTrue(r["as_run"].strip(), r["id"])

    def test_element_lookup(self):
        data = {("BattStor02", "NQ"): 1.0, ("BattStor02", "CQ"): 2.0, ("BattStor08", "NQ"): 4.0}
        self.assertEqual(cr.element_value(data, "BattStor02|*"), 3.0)
        self.assertEqual(cr.element_value(data, "*"), 7.0)
        self.assertEqual(cr.element_value(data, "BattStor08|NQ"), 4.0)
        self.assertEqual(cr.element_value({"USCBlack": 0.9}, "USCBlack"), 0.9)
        self.assertEqual(cr.element_value({}, ""), 0.0)

    @unittest.skipUnless(os.environ.get("NEM_SEM_GDX") and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")),
                         "set NEM_SEM_GDX (and gdxdump) to compare with CSIRO's .gdx")
    def test_values_equal_gdx(self):
        self.assertEqual(cr.gdx_check(self.rows, Path(os.environ["NEM_SEM_GDX"])), [])


class TestRanges(unittest.TestCase):
    def test_twenty_contested_assumptions_with_sources(self):
        rows = ranges()
        self.assertEqual([r["id"] for r in rows], [f"C{i:02d}" for i in range(1, 21)])
        for r in rows:
            for field in ("assumption", "csiro_default", "low_test", "high_test", "low_source", "high_source",
                          "source_status", "csiro_choice_cuts"):
                self.assertTrue(r[field].strip(), f"{r['id']} has no {field}")
            self.assertTrue(r["source_status"].startswith(("opened", "to confirm", "our assumption")), r["id"])
            if "our assumption" in r["source_status"]:  # say so where the value is used, with the reasoning
                self.assertIn("our assumption", (r["low_source"] + r["high_source"]).lower(), r["id"])


class Document(unittest.TestCase):
    def test_document_lists_every_id(self):
        text = DOC.read_text()
        for r in ranges():
            self.assertIn(f"| {r['id']} |", text, r["id"])
        for q in ("Q1", "Q2", "Q3", "Q4", "Q5"):
            self.assertIn(f"| {q} |", text, q)
        for a in ("A1", "A7"):
            self.assertIn(f"| {a} |", text, a)

    def test_no_judgement_words(self):
        text = DOC.read_text().lower()
        for word in ("error", "mistake", "wrong", "flaw", "bias", "misleading", "incorrect"):
            self.assertIsNone(re.search(rf"\b{word}", text), word)


if __name__ == "__main__":
    unittest.main()
