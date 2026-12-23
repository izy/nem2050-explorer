#!/usr/bin/env python3
"""The 2050 site's link-preview image (1200 x 630): the question and the two headline figures, drawn by a
headless Chrome from a small page in the site's own fonts and colours. It writes site/img/preview.png and
site/img/preview.json (the figures drawn); tests/test_site.py checks those figures against site.json, so the
image is redrawn whenever they change.

    python3 scripts/build_preview.py        # needs Playwright and Chrome
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def figures() -> dict:
    d = json.loads((SITE / "data" / "site.json").read_text())
    c = d["combined"]
    mid = c["years"][d["site"]["what_matters"]["combined"]["middle_year"]]  # the same figures in a middle year's weather
    return {"base": round(d["base"]["average_cost"], 1), "real_world": round(c["average_cost"], 1),
            "real_world_middle_year": round(mid["average_cost"], 1)}


def page(f: dict) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: M; font-weight: 300; src: url("file://{SITE}/assets/fonts/montserrat-latin-300-normal.woff2"); }}
@font-face {{ font-family: M; font-weight: 600; src: url("file://{SITE}/assets/fonts/montserrat-latin-600-normal.woff2"); }}
html, body {{ margin: 0; width: 1200px; height: 630px; }}
body {{ background: linear-gradient(135deg, #1b2b37 0%, #222d35 100%); color: #f1f3f4; font-family: M, sans-serif; box-sizing: border-box; padding: 64px 72px; }}
.brand {{ font-weight: 600; font-size: 30px; letter-spacing: .01em; }}
h1 {{ font-weight: 300; font-size: 54px; line-height: 1.15; margin: 34px 0 40px; max-width: 980px; }}
.row {{ display: flex; gap: 70px; border-left: 5px solid #f5b841; padding-left: 26px; }}
.k {{ font-size: 21px; letter-spacing: .06em; text-transform: uppercase; color: #a7b0b6; }}
.v {{ font-weight: 300; font-size: 72px; color: #f5b841; line-height: 1.1; }}
.v small {{ font-size: 30px; color: #f1f3f4; }}
.pair {{ display: flex; gap: 44px; }}
.w {{ font-size: 25px; color: #f1f3f4; margin-top: 4px; }}
</style></head><body>
<div class="brand">NEM 2050 explorer</div>
<h1>What could Australia's main power grid cost in 2050?</h1>
<div class="row"><div><div class="k">CSIRO's answer</div><div class="v">${f["base"]:.1f}</div><div class="w">per MWh</div></div>
<div><div class="k">Real-world figures</div><div class="pair"><div><div class="v">${f["real_world"]:.1f}</div><div class="w">in 2011's weather</div></div>
<div><div class="v">${f["real_world_middle_year"]:.1f}</div><div class="w">in a middle year's</div></div></div></div></div>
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
        pg.screenshot(path=str(SITE / "img" / "preview.png"))
        b.close()
    (SITE / "img" / "preview.json").write_text(json.dumps(f, indent=1) + "\n")
    print("wrote site/img/preview.png", f)


if __name__ == "__main__":
    main()
