"""Checks on the reality check of CSIRO's assumptions (data/assumptions/reality-check.json).

Every published effect must match a checked result in site/data/site.json, every same-build
estimate must recompute from Renewable 70%'s stored costs, every record needs a link, and the
words stay neutral.

Run with: python3 -m unittest discover -s tests
"""
import csv
import json
import sys
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import reality_estimates  # noqa: E402
CHECK = ROOT / "data" / "assumptions" / "reality-check.json"
TESTS = ROOT / "data" / "assumptions" / "test-scenarios.json"
SITE = ROOT / "site" / "data" / "site.json"
REN70 = ROOT / "data" / "runs" / "pyomo-sem-12" / "Ren70" / "results.csv"

BANNED = re.compile(r"\b(wrong|lies?|lying|false|misleading|dishonest|cheat\w*)\b", re.I)


def crf(rate: float, life: float, build: float) -> float:
    """Annuity factor with interest during construction, as in CSIRO's LoadData2050.gms."""
    return (1 + rate) ** build * rate * (1 + rate) ** life / ((1 + rate) ** life - 1)


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


class RealityCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(CHECK.read_text())
        cls.by_id = {a["id"]: a for a in cls.doc["assumptions"]}
        cls.tests = json.loads(TESTS.read_text())["tests"]
        site = json.loads(SITE.read_text())
        cls.base = site["base"]["annual_cost_m"]
        cls.cases = {}
        for a in site["assumptions"]:
            for c in a["cases"]:
                cls.cases[f"{a['id']}/{c['case']}"] = c
        with open(REN70, newline="") as f:
            cls.cost = {r["item"]: float(r["value"]) for r in csv.DictReader(f)
                        if r["table"] == "annual_cost" and r["view"] == "csiro_reporting"}

    def test_every_test_once_in_order(self):
        self.assertEqual([a["id"] for a in self.doc["assumptions"]], list(self.tests))

    def test_verdicts_known(self):
        known = set(self.doc["verdicts"])
        for a in self.doc["assumptions"]:
            self.assertIn(a["verdict"], known, a["id"])
            self.assertTrue(a["verdict_text"].strip(), a["id"])
            for p in a.get("parts", []):
                self.assertIn(p["verdict"], known, f"{a['id']} {p['part']}")

    def test_links_and_sources(self):
        for a in self.doc["assumptions"]:
            self.assertRegex(a["csiro"]["link"], r"^https://", a["id"])
            self.assertTrue(a["csiro"]["source"].strip(), a["id"])
            for r in a["record"]:
                for field in ("what", "value", "kind", "source"):
                    self.assertTrue(r[field].strip(), f"{a['id']}: {field}")
                self.assertRegex(r["link"], r"^https://", a["id"])
                self.assertIsInstance(r["primary"], bool, a["id"])
            if a["verdict"] in ("in_line", "looks_lower", "looks_higher", "differs_unmeasured"):
                self.assertTrue(a["record"], f"{a['id']}: a verdict against the record needs a record")

    def test_published_effects_match_site(self):
        for a in self.doc["assumptions"]:
            for e in a["effect"]["published"]:
                case = self.cases.get(e["case"])
                self.assertIsNotNone(case, f"{a['id']}: {e['case']} is not on the site")
                self.assertEqual(case["confidence"], "checked", e["case"])
                self.assertAlmostEqual(case["change_pct"], e["change_pct"], places=3, msg=e["case"])
                on_top = (case.get("on_top_of") or {}).get("test_id")
                self.assertEqual(on_top, e.get("on_top_of"), f"{e['case']}: measured from")
                if on_top and (case.get("on_top_of") or {}).get("kind") == "first plants":
                    self.assertIn("first nuclear plants", a["measured_on"], a["id"])

    def test_bounds_recompute(self):
        n = 0
        for a in self.doc["assumptions"]:
            for b in a["effect"].get("bounds", []):
                n += 1
                if b["method"] == "scale":
                    change = sum(self.cost[c] for c in b["components"]) * (b["factor"] - 1)
                elif b["method"] == "annuity":
                    change = 0.0
                    for it in b["items"]:
                        if "life_from" in it:
                            old = crf(it["rate"], it["life_from"], it["build"])
                            new = crf(it["rate"], it["life_to"], it["build"])
                        else:
                            old = crf(it["rate_from"], it["life"], it["build"])
                            new = crf(it["rate_to"], it["life"], it["build"])
                        change += self.cost[it["component"]] * (new / old - 1)
                else:
                    self.fail(f"{a['id']}: unknown method {b['method']}")
                self.assertAlmostEqual(change, b["change_m"], delta=1.0, msg=f"{a['id']} {b['what']}")
                self.assertAlmostEqual(100 * change / self.base, b["change_pct"], delta=0.01,
                                       msg=f"{a['id']} {b['what']}")
                # Only costs change, so the published build stays allowed: a dearer input is an
                # upper bound ("at most"), a cheaper one a lower bound on the saving ("at least").
                self.assertEqual(b["direction"], "at most" if change > 0 else "at least", a["id"])
        self.assertGreater(n, 0)

    def test_sizes_come_from_published_results(self):
        # The size behind the page's order is stored as numbers, with its basis.
        basis_for = {"looks_lower": {"at_record", "not_measured"}, "looks_higher": {"at_record", "not_measured"},
                     "in_line": {"record_range"}, "no_record": {"gencost_range", "not_measured"},
                     "differs_unmeasured": {"not_measured"}}
        for a in self.doc["assumptions"]:
            z = a["size"]
            self.assertIn(z["basis"], basis_for[a["verdict"]], a["id"])
            if z["basis"] == "not_measured":
                self.assertIsNone(z["low_pct"], a["id"])
                self.assertIsNone(z["high_pct"], a["id"])
                continue
            vals = []
            for ref in z["cases"]:
                case = self.cases.get(ref)
                self.assertIsNotNone(case, ref)
                self.assertEqual(case["confidence"], "checked", ref)
                vals.append(round(case["change_pct"], 3))
            self.assertLessEqual(z["low_pct"], z["high_pct"], a["id"])
            ests = {e["pct"]: e for e in z.get("estimates", [])}
            for e in ests.values():
                # A slider estimate quoted until a run backs it: recomputed here.
                self.assertEqual(e["how"], "slider estimator", a["id"])
                self.assertAlmostEqual(reality_estimates.change_pct(e["setting"]), e["pct"], places=3, msg=a["id"])
                self.assertIn("estimate until a run backs it", z.get("note", ""), a["id"])
            for end in (z["low_pct"], z["high_pct"]):
                # Each end is a published result, a labelled estimate, or nil where the record sits at CSIRO's own value (said in a note).
                if end in ests:
                    continue
                if end not in vals:
                    self.assertEqual(end, 0.0, a["id"])
                    self.assertRegex(z.get("note", ""), r"(?i)\bnil\b", a["id"])
            for v in vals:
                self.assertTrue(z["low_pct"] <= v <= z["high_pct"], f"{a['id']}: {v}")
            self.assertEqual(bool(z.get("on_top_of_first_plants")),
                             any((self.cases[r].get("on_top_of") or {}).get("kind") == "first plants" for r in z["cases"]), a["id"])

    def test_record_costs_restated_in_2026_money(self):
        # Every record cost beside its 2026-money figure, with the index and source year named.
        idx = json.loads((ROOT / "data" / "assumptions" / "price-indices.json").read_text())
        n = 0
        for a in self.doc["assumptions"]:
            for it in a.get("in_2026_money", []):
                n += 1
                i = idx["indices"][it["index"]]
                f = i["latest"]["value"] / i["periods"][it["money_year"]]
                self.assertAlmostEqual(it["factor"], round(f, 4), places=4, msg=it["label"])
                rate = idx["rates_aud"][it["currency"]]
                self.assertAlmostEqual(it["aud_2026"], it["amount"] * f * rate / (it["per"] or 1), delta=0.01 + 1e-6 * it["aud_2026"], msg=it["label"])
                self.assertAlmostEqual(it["aud_then"], it["amount"] * rate / (it["per"] or 1), delta=0.01 + 1e-6 * it["aud_then"], msg=it["label"])
        self.assertGreaterEqual(n, 25)
        # Nuclear and storage cards carry their restated figures; a project still being built says so.
        for aid in ("C01", "C02", "C07", "C11", "C13", "C16", "C17"):
            self.assertTrue(self.by_id[aid].get("in_2026_money"), aid)
        for a in self.doc["assumptions"]:
            for text in [a["card"]["record_line"], a["record_summary"]] + [r["value"] for r in a["record"]]:
                if "Hinkley" in text and "31,000" in text:
                    self.assertIn("owner's estimate during construction", text, a["id"])

    def test_every_quoted_ratio_rebuilds_from_the_figures(self):
        # Every ratio quoted in the text must rebuild from the figures it comes from, so none can go stale.
        ratio = re.compile(r"\b(?:(?:about|a little over|more than|at least|nearly|almost|still|so still) )?(?:(?:\d+(?:\.\d+)? to )?\d+(?:\.\d+)? times"
                           r"|twice|three times|a (?:fifth|quarter|third) (?:above|below|more|less)|\d+(?:\.\d+)?% (?:above|below|dearer|cheaper)"
                           r"|\d+(?:\.\d+)?% of (?:that|the) pace|\d+(?:\.\d+)?% of Renewable 70%'s cost)", re.I)
        words = {"twice": (1.8, 2.3), "a little over twice": (2.0, 2.5), "about twice": (1.8, 2.3), "three times": (2.7, 3.3),
                 "about three times": (2.7, 3.3), "a fifth above": (1.15, 1.25), "about a fifth above": (1.15, 1.25)}
        for a in self.doc["assumptions"]:
            items = {it["key"]: it for it in a.get("in_2026_money", [])}
            for other in self.doc["assumptions"]:  # C02 quotes C01's figures
                for it in other.get("in_2026_money", []):
                    items.setdefault(it["key"], it)
            def value(ref):
                if not isinstance(ref, str):
                    return float(ref)
                expr = ref
                for key in sorted(items, key=len, reverse=True):
                    for tag, field in ((f"item:{key}@then", "aud_then"), (f"item:{key}", "aud_2026")):
                        expr = expr.replace(tag, repr(items[key][field]))
                self.assertNotIn("item:", expr, ref)
                return float(eval(expr, {"__builtins__": {}}))
            texts = [a.get("position"), a.get("record_summary"), a.get("verdict_text"), a["card"].get("record_line"),
                     a["card"].get("nearest_note"), a["effect"].get("summary"), a["size"].get("note"), a.get("tilt")]
            texts = [t for t in texts + [rec["value"] for rec in a["record"]] if isinstance(t, str)]
            declared = a.get("ratios", [])
            for t in texts:
                for m in ratio.finditer(t):
                    covering = [d for d in declared if d["quote"] in t and t.index(d["quote"]) <= m.start()
                                and m.end() <= t.index(d["quote"]) + len(d["quote"])]
                    self.assertTrue(covering, f"{a['id']}: '{m.group(0)}' in \"{t[max(0, m.start() - 40):m.end() + 20]}\" is not in its ratios")
            for d in declared:
                self.assertTrue(any(d["quote"] in t for t in texts), f"{a['id']}: '{d['quote']}' is not in the text")
                if d.get("source"):
                    continue
                got = [value(n) / value(den) for n, den in d["pairs"]]
                q = d["quote"]
                tm = re.search(r"(\d+(?:\.\d+)?)(?: to (\d+(?:\.\d+)?))? times", q)
                nums = [float(x) for x in tm.groups() if x] if tm else []
                pct_m = re.search(r"(\d+(?:\.\d+)?)% (above|below|dearer|cheaper|of)", q)
                word = next((w for w in sorted(words, key=len, reverse=True) if w in q), None)
                if q.startswith("more than") and nums:
                    self.assertTrue(all(g > nums[0] for g in got), q)
                elif nums:
                    places = len(tm.group(1).split(".")[1]) if "." in tm.group(1) else 0
                    want = nums if len(nums) == len(got) else nums * len(got)
                    for g, w in zip(got, want):
                        self.assertAlmostEqual(round(g, places), w, places=6, msg=f"{a['id']}: {q} -> {g:.4f}")
                elif pct_m:
                    n, kind = float(pct_m.group(1)), pct_m.group(2)
                    for g in got:
                        shown = g * 100 if kind == "of" else ((g - 1) * 100 if kind in ("above", "dearer") else (1 - g) * 100)
                        tol = 2.0 if q.startswith("about") else 0.5 * 10 ** -(len(pct_m.group(1).split(".")[1]) if "." in pct_m.group(1) else 0)
                        self.assertLessEqual(abs(shown - n), tol + 1e-9, f"{a['id']}: {q} -> {shown:.2f}%")
                elif word:
                    lo, hi = words[word]
                    for g in got:
                        self.assertTrue(lo <= g <= hi, f"{a['id']}: {q} -> {g:.3f}")
                else:
                    self.fail(f"{a['id']}: can't read the ratio in '{q}'")

    def test_biggest_mismatches_are_mismatches(self):
        verdict = {a["id"]: a["verdict"] for a in self.doc["assumptions"]}
        for m in self.doc["biggest_mismatches"]["ranked"] + self.doc["biggest_mismatches"]["next"]:
            self.assertIn(verdict[m["id"]], ("looks_lower", "looks_higher"), m["id"])
            self.assertEqual(verdict[m["id"]], m["direction"], m["id"])
        for m in self.doc["biggest_mismatches"]["largest_in_range"]:
            self.assertEqual(verdict[m["id"]], "in_line", m["id"])

    def test_summary_counts_match(self):
        """docs/reality-check.md states how many assumptions get each verdict."""
        text = (ROOT / "docs" / "reality-check.md").read_text()
        count = {}
        for a in self.doc["assumptions"]:
            count[a["verdict"]] = count.get(a["verdict"], 0) + 1
        differs = count.get("looks_lower", 0) + count.get("looks_higher", 0)
        self.assertIn(f"**{count['in_line']} are in line with the real-world record**", text)
        self.assertIn(f"**{differs} differ from it**", text)
        self.assertIn(f"{count['looks_lower']} make CSIRO's 2050 cost look lower", text)
        self.assertIn(f"{count['looks_higher']} make it look higher", text)
        self.assertIn(f"**{count.get('differs_unmeasured', 0)} differs in a way not yet measured**", text)
        self.assertIn(f"**{count['no_record']} have no record to compare**", text)

    def test_neutral_words(self):
        # The rules quote the word they ban; everything else must avoid it.
        for s in strings({k: v for k, v in self.doc.items() if k != "rules"}):
            self.assertIsNone(BANNED.search(s), s)


if __name__ == "__main__":
    unittest.main()
