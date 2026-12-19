"""The data site's images for sharing (scripts/display/images.py): a headline, the date, NEM time and AEMO's
credit in the image; fuels and regions only."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, images, setters  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n"


def day(region: str, coal: float, wind: float, roof=True) -> dict:
    out = {g: [0.0] * 288 for g in build.GROUPS}
    out["coal"], out["wind"] = [coal] * 288, [wind] * 288
    return {"region": region, "date": "2026-11-04", "output": out, "charging": [-10.0] * 288,
            "rooftop_solar": {"mw": [50.0] * 48} if roof else None}


class Images(unittest.TestCase):
    def test_the_days_image_and_its_headline(self):
        days = {r: day(r, 600.0, 300.0) for r in build.REGIONS}
        png, headline = images.day_image(days)
        self.assertTrue(png.startswith(PNG))
        self.assertEqual(headline, "Coal made 63% and wind and solar (rooftops included) 37% of the power generated in the NEM on "
                                   "Wednesday 4 November 2026.")
        days["SA1"] = day("SA1", 600.0, 300.0, roof=False)
        self.assertIn("wind and solar farms 33%", images.day_image(days)[1], "rooftop solar left out unless every region has it")

    def test_the_months_image_names_fuels_not_companies(self):
        doc = {"month": "2026-11", "regions": {"all": {"share": {"battery": 27.31, "coal": 17.4, "charging": 23.3, "other": 0.02}}}}
        png, headline = images.setters_image(doc)
        self.assertTrue(png.startswith(PNG))
        self.assertEqual(headline, "Battery offers set the price most often across the NEM in November 2026: in 27.3% of 5-minute "
                                   "intervals, on average over the five regions.")
        doc["regions"]["all"]["share"] = {"charging": 40.0, "coal": 10.0}
        self.assertTrue(images.setters_headline(doc).startswith("Offers to charge batteries or pump water set the price most often"))
        for w in ("gaming", "withholding", "strategic", "because"):
            self.assertNotIn(w, (ROOT / "scripts" / "display" / "images.py").read_text(encoding="utf-8").lower())

    def test_the_images_fit_the_data_route(self):
        for k in ("img/day/latest.png", "img/setters/latest.png", "img/setters/2026-11.png"):
            self.assertRegex(k, build.SITE_KEYS)
        self.assertNotRegex("img/day/2026-11-04.png", build.SITE_KEYS, "only the latest day")

    def test_the_month_images_are_written_for_the_months_built(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = r2.LocalBucket(os.path.join(tmp, "site"))
            for m in ("2026-10", "2026-11"):
                site.put_bytes(f"setters/{m}.json", json.dumps({"month": m, "regions": {"all": {"share": {"coal": 50.0}}}}).encode())
            self.assertEqual(setters.month_images(site, ["2026-10"], "2026-11"), "2 images")
            self.assertEqual(sorted(site.list("img/")), ["img/setters/2026-10.png", "img/setters/2026-11.png", "img/setters/latest.png"])
            self.assertEqual(site.get_bytes("img/setters/latest.png"), site.get_bytes("img/setters/2026-11.png"))


if __name__ == "__main__":
    unittest.main()
