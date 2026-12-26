"""The colours of fuels and interconnectors on the data site: the NEM's standard ones, in one file (nemdata/public/assets/palette.js),
the same in the share pictures, and visible on the page's ground."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "nemdata" / "public" / "assets"
sys.path.insert(0, str(ROOT / "scripts"))
from display import images  # noqa: E402

FUELS = {"brown_coal": "#8B4513", "black_coal": "#666666", "gas": "#FFA500", "diesel": "#FF6600", "biomass": "#FFA500", "hydro": "#4682B4", "wind": "#008000",
         "solar": "#FFFF00", "rooftop": "#FFF799", "battery": "#00FFFF", "battery_charging": "#009999", "pumped_hydro": "#473593", "pumping": "#66C2C2", "load": "#06C2C2"}
LINKS = {"n-q-mnsp1": "#ff69b4", "nsw1-qld1": "#9f339f", "t-v-mnsp1": "#600060", "v-s-mnsp1": "#dd99dd", "v-sa": "#A050A0", "vic1-nsw1": "#C080C0", "nsw1-sa1": "#E6D6E6"}
DRAWS = {"index.html": ("daychart.js", "now.js"), "links.html": ("links.js",), "setters.html": ("setters.js",), "stats.html": ("stats.js",), "record.html": ("record.js",),
         "chart.html": ("chart.js",)}


def node(code: str, *files: str):
    js = "globalThis.window = globalThis;\n" + "".join((ASSETS / f).read_text(encoding="utf-8") for f in files) + code
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


class Palette(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_colours_are_exact(self):
        got = node("const P = window.Palette; console.log(JSON.stringify({ fuels: P.COLOUR, links: P.LINK }));", "palette.js")
        self.assertEqual({k: got["fuels"][k] for k in FUELS}, FUELS)
        self.assertEqual(got["links"], LINKS)
        self.assertEqual(set(got["fuels"]) - set(FUELS), {"basslink", "other"}, "Basslink as a price setter, and Other, which has no standard colour")
        self.assertEqual(got["fuels"]["basslink"], LINKS["t-v-mnsp1"])
        for k, colour in images.COLOUR.items():
            self.assertEqual(colour, got["fuels"][k], f"the share pictures: {k}")

    def test_every_page_that_draws_fuels_or_links_uses_them(self):
        for page, scripts in DRAWS.items():
            html = (ROOT / "nemdata" / "public" / page).read_text(encoding="utf-8")
            for f in scripts:
                self.assertLess(html.index("/assets/palette.js"), html.index(f"/assets/{f}"), f"{page}: the colours load first")
                js = (ASSETS / f).read_text(encoding="utf-8")
                self.assertIn("window.Palette", js, f)
                self.assertNotRegex(js, r'\["\w+", "[^"]+", "#', f"{f}: no fuel colours of its own")
        self.assertNotRegex((ASSETS / "style.css").read_text(encoding="utf-8"), r"\.fuel-|sw-charge|sw-loads|\.flow ")

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_what_a_regions_figure_is_made_of(self):
        got = node("""const P = window.Palette; console.log(JSON.stringify({ coal: ["NSW1", "qld", "VIC1", "SA1", "TAS1", undefined].map(P.coalIn),
  takes: [["NSW1", "2026-12-01"], ["NSW1", "2021-09-30"], ["QLD1", "2021-06-30"], ["QLD1", "2021-07-01"], ["VIC1", "2026-12-01"], ["sa", "2018-01-01"], ["TAS1", "2022-05-01"], [undefined, "2026-01-01"]].map((a) => P.takesIn(...a)),
  hydro: ["NSW1", "VIC1", undefined].map(P.hydroIn) }));""", "palette.js")
        self.assertEqual(got["coal"], ["black_coal", "black_coal", "brown_coal", "brown_coal", "coal", "coal"])
        self.assertEqual(got["takes"], ["charging", "pumping", "pumping", "charging", "battery_charging", "battery_charging", "load", "charging"])
        self.assertEqual(got["hydro"], ["Hydro (incl. pumped)", "Hydro", "Hydro (incl. pumped)"])
        # The same split of coal as the MCP server's fuel_types and the share pictures.
        coal = (ROOT / "nemdata" / "src" / "more" / "fuel_types.js").read_text(encoding="utf-8").split("const COAL = {")[1].split("}")[0]
        own = (ASSETS / "palette.js").read_text(encoding="utf-8").split("const COAL = {")[1].split("}")[0]
        pairs = lambda t: dict(re.findall(r'(\w+): "(\w+)"', t))  # noqa: E731
        self.assertEqual(pairs(own), pairs(coal))
        self.assertEqual(sorted(r[:-1].lower() for r in images.BROWN), sorted(k for k, v in pairs(own).items() if v == "brown_coal"))

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_dark_colours_get_an_edge(self):
        got = node("""const P = window.Palette, all = [...Object.keys(P.COLOUR), ...Object.keys(P.LINK)];
console.log(JSON.stringify({ dark: all.filter((k) => P.dark(k)), low: all.filter((k) => !P.dark(k) && P.contrast(P.colours(k)[0], P.GROUND) < 3), both: [P.colours("coal"), P.colours("charging")], own: P.colours("#338ced") }));""",
                   "palette.js")
        self.assertEqual(sorted(got["dark"]), ["basslink", "brown_coal", "pumped_hydro", "t-v-mnsp1"])
        self.assertEqual(got["low"], [], "every other colour is at least 3 to 1 against the ground")
        self.assertEqual(got["both"], [["#666666", "#8B4513"], ["#009999", "#66C2C2"]], "one figure for two kinds: both colours")
        self.assertEqual(got["own"], ["#338ced"], "a region's own colour stands")
        css = (ASSETS / "style.css").read_text(encoding="utf-8")
        for rule in (".edged { box-shadow:", ".daychart .area.edged { stroke:", ".daychart .edge { fill: none; stroke:"):
            self.assertIn(rule, css)
        self.assertIn("--surface-0: #0d0f10;", css, "the ground the edges are worked out for")

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_day_charts_names(self):
        got = node("""const C = window.DayChart, n = 288, all = (v) => new Array(n).fill(v);
const day = (region, date) => ({ region, date, price: all(50), demand: all(900), net_imports: all(0), charging: all(-20), output: Object.fromEntries(C.STACK.filter(([k]) => k !== "rooftop").map(([k]) => [k, all(k === "coal" || k === "battery" ? 100 : 0)])) });
console.log(JSON.stringify([["VIC1", "2026-12-01"], ["NSW1", "2026-12-01"], ["NSW1", "2015-07-15"], ["TAS1", "2022-05-15"]].map(([r, d]) => C.fuelsOf(day(r, d)).map((f) => [f.label, f.kind]))));""",
                   "palette.js", "daychart.js")
        self.assertEqual(got[0], [["Batteries generating", "battery"], ["Brown coal", "brown_coal"], ["Batteries charging", "battery_charging"]])
        self.assertEqual(got[1][1:], [["Black coal", "black_coal"], ["Charging and pumping", "charging"]])
        self.assertEqual(got[2][-1], ["Pumped hydro pumping", "pumping"], "before New South Wales had a battery")
        self.assertEqual(got[3][-1], ["Other loads", "load"], "Tasmania's was a data centre")

    def test_the_share_picture_splits_coal(self):
        def day(region, coal):
            out = {k: [0.0] * 288 for k, _ in images.STACK if k != "rooftop"}
            return {"region": region, "output": {**out, "coal": [coal] * 288}, "charging": [0.0] * 288, "rooftop_solar": None}
        nem = images.nem_day({r: day(r, c) for r, c in (("NSW1", 500.0), ("QLD1", 400.0), ("SA1", 0.0), ("TAS1", 0.0), ("VIC1", 300.0))})
        self.assertEqual((nem["out"]["coal"][0], nem["layers"]["black_coal"][0], nem["layers"]["brown_coal"][0]), (1200.0, 900.0, 300.0))


if __name__ == "__main__":
    unittest.main()
