#!/usr/bin/env python3
"""The 2050 site's link-preview image (1200 x 630): the question and the headline figures, drawn by a
headless Chrome from a small page in the site's own fonts and colours. It writes site/img/preview-2.png and
site/img/preview.json (the figures drawn); tests/test_site.py checks those figures against site.json, so the
image is redrawn whenever they change. Apps keep a picture by its address, so a changed picture gets a new name
(NAMES[0], and MAIN_IMAGE in scripts/shared_chrome.py); the old names get the same picture, for links already kept.

    python3 scripts/build_preview.py        # needs Playwright and Chrome
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
NAMES = ["preview-2.png", "preview.png"]


def figures() -> dict:
    """Two pairs, each in one year's weather: the grid at CSIRO's settings, and with real-world figures swapped in."""
    d = json.loads((SITE / "data" / "site.json").read_text())
    c = d["combined"]
    mid = c["years"][d["site"]["what_matters"]["combined"]["middle_year"]]
    return {"base": round(d["base"]["average_cost"], 1), "real_world": round(c["average_cost"], 1),
            "middle_year_before": round(mid["before"], 1), "middle_year_real_world": round(mid["average_cost"], 1)}


def page(f: dict) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: M; font-weight: 300; src: url("file://{SITE}/assets/fonts/montserrat-latin-300-normal.woff2"); }}
@font-face {{ font-family: M; font-weight: 600; src: url("file://{SITE}/assets/fonts/montserrat-latin-600-normal.woff2"); }}
html, body {{ margin: 0; width: 1200px; height: 630px; }}
body {{ background: linear-gradient(135deg, #1b2b37 0%, #222d35 100%); color: #f1f3f4; font-family: M, sans-serif; box-sizing: border-box; padding: 54px 72px; }}
.brand {{ font-weight: 600; font-size: 30px; letter-spacing: .01em; }}
h1 {{ font-weight: 300; font-size: 50px; line-height: 1.15; margin: 24px 0 34px; max-width: 980px; }}
table {{ border-collapse: collapse; border-left: 5px solid #f5b841; }}
th, td {{ text-align: left; font-weight: 300; padding: 0 56px 0 28px; vertical-align: middle; }}
thead th {{ font-size: 27px; color: #c3cace; padding-bottom: 8px; }}
tbody th {{ font-size: 28px; line-height: 1.2; width: 270px; padding-right: 20px; }}
td {{ font-size: 80px; line-height: 1.25; color: #f5b841; }}
.mid td {{ font-size: 58px; line-height: 1.5; }}
</style></head><body>
<div class="brand">NEM 2050 explorer</div>
<h1>What could Australia's main power grid cost in 2050?</h1>
<table><thead><tr><th>$ per MWh</th><th>CSIRO's settings</th><th>Real-world figures swapped in</th></tr></thead>
<tbody><tr><th>In 2011's weather, CSIRO's year</th><td>${f["base"]:.1f}</td><td>${f["real_world"]:.1f}</td></tr>
<tr class="mid"><th>In a middle year's weather</th><td>${f["middle_year_before"]:.1f}</td><td>${f["middle_year_real_world"]:.1f}</td></tr></tbody></table>
</body></html>"""


def main() -> None:
    from playwright.sync_api import sync_playwright
    f = figures()
    tmp = ROOT / "build" / "preview.html"
    tmp.parent.mkdir(exist_ok=True)
    tmp.write_text(page(f))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(500)
        shot = pg.screenshot()
        b.close()
    for name in NAMES:
        (SITE / "img" / name).write_bytes(shot)
    (SITE / "img" / "preview.json").write_text(json.dumps(f, indent=1) + "\n")
    print("wrote", ", ".join(f"site/img/{n}" for n in NAMES), f)


if __name__ == "__main__":
    main()
