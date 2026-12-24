#!/usr/bin/env python3
"""One header, footer and set of link-preview tags for both sites, written into every page from here.

The two sites keep their addresses (gencost2050.au for the 2050 answer; nemdata.gencost2050.au for today's
grid) and share one name, "NEM 2050 explorer", one menu and one footer, in the 2050 site's style:

  - the menu: The 2050 answer, Try it, Against the real world, Today's grid (nemdata), About; on
    nemdata's pages a second row for today's grid: Right now, Prices, Power flows, Bids, What's built;
  - the footer on every page: the corrections address, when the data was last updated (filled in by
    assets/chrome.js from the JSON file the footer names), the disclaimer and the licences;
  - in each page's head: a search description and link-preview (Open Graph) tags.

Each block sits between marker comments ("shared header", "shared footer", "shared meta"); this script
replaces what is between them, so edit the blocks here, never in a page. A page joins by carrying the
markers. nemdata's pages carry them; the 2050 site's pages join when that site adopts the shared header.

    python3 scripts/shared_chrome.py           # rewrite the pages
    python3 scripts/shared_chrome.py --check   # fail if any page is out of date (the tests run this)
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN, DATA = "https://gencost2050.au", "https://nemdata.gencost2050.au"
NAME = "NEM 2050 explorer"
SITES = {"main": ROOT / "site", "data": ROOT / "nemdata" / "public"}
CHROME_JS = ROOT / "nemdata" / "public" / "assets" / "chrome.js"

# The menu: label, address, and which pages it is the current item for.
MENU = [("The 2050 answer", f"{MAIN}/", {("main", "index.html")}),
        ("Try it", f"{MAIN}/sliders.html", {("main", "sliders.html")}),
        ("Against the real world", f"{MAIN}/reality-check.html", {("main", "reality-check.html")}),
        ("Today's grid", f"{DATA}/", {("data", p) for p in ("index.html", "prices.html", "setters.html", "links.html", "bids.html",
                                                            "stats.html", "offers.html", "record.html", "publish.html", "corrections.html", "404.html")}),
        ("Make a chart", f"{DATA}/chart", {("data", "chart.html")}),
        ("Data for developers", f"{DATA}/developers", {("data", "developers.html"), ("data", "connect.html")}),
        ("About", f"{MAIN}/#about", set())]
# Today's grid, on nemdata's pages.
GRID = [("Right now", "/", {"index.html"}), ("Prices", "/prices", {"prices.html", "setters.html"}), ("Power flows", "/links", {"links.html"}),
        ("Bids", "/bids", {"bids.html", "stats.html", "offers.html"}), ("What's built", "/record", {"record.html"})]

# Each page's title for link previews, its description for search results and previews, and its preview image.
DAY_IMAGE, SETTERS_IMAGE = f"{DATA}/data/img/day/latest.png", f"{DATA}/data/img/setters/latest.png"
DAY_ALT = "Output by fuel across the NEM on the latest complete day, from AEMO's records"
MAIN_IMAGE = f"{MAIN}/img/preview-2.png"  # drawn by scripts/build_preview.py; a changed picture gets a new name
MAIN_ALT = "The cost of a 2050 grid with 70% renewables at CSIRO's settings and with real-world figures swapped in, in 2011's weather and in a middle year's"
PAGES = {
    ("data", "index.html"): ("The grid right now", "Each region's wholesale price and demand now, and a day on Australia's main grid: output by fuel, prices and which fuel set the price every 5 minutes, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "prices.html"): ("Wholesale prices", "Each region's wholesale electricity price, day by day and weighted by demand as the AER does, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "setters.html"): ("Who set the price", "Which fuel's offers set the wholesale price in each region, month by month and hour by hour, from AEMO's records.", SETTERS_IMAGE, "Which fuel's offers set the price across the NEM in the latest month on hand, from AEMO's records"),
    ("data", "links.html"): ("Power flows between states", "How much power each interconnector carried between states every 5 minutes, its limits and the price at each end, live today, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "bids.html"): ("A unit's bids", "What one power station unit offered at each price, what AEMO dispatched and the price, every 5 minutes, from AEMO's records. What was offered, never why.", DAY_IMAGE, DAY_ALT),
    ("data", "stats.html"): ("Units and companies", "Each unit's and company's energy dispatched, average price received and capacity on offer by price range, month by month, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "offers.html"): ("How power is offered", "How much generating capacity was offered at each price, by fuel and region, through the day and month by month, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "record.html"): ("What's built and how it runs", "How much wind, solar, batteries and other plant has been built each year since 2011, how hard each kind runs, and what has stopped, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "publish.html"): ("What we publish", "What the data site publishes from AEMO's figures, when it updates, and the licences.", DAY_IMAGE, DAY_ALT),
    ("main", "index.html"): ("What could Australia's main power grid cost in 2050?", "CSIRO's 2026-27 draft puts a 2050 grid with 70% renewables at $127.4 per MWh, the lowest cost its model finds with the limits and assumptions it was given. Change them and see the number move, up or down.", MAIN_IMAGE, MAIN_ALT),
    ("main", "sliders.html"): ("Try your own settings", "Change CSIRO's assumptions for a 2050 grid with 70% renewables, or ask in your own words, and see what it would cost and how sure the answer is.", MAIN_IMAGE, MAIN_ALT),
    ("main", "reality-check.html"): ("How CSIRO's assumptions compare with the real world", "For each assumption the site tests: what CSIRO assumed, what has actually happened, and whether the two line up, with sources.", MAIN_IMAGE, MAIN_ALT),
    ("main", "404.html"): ("Page not found", "What could Australia's main power grid cost in 2050, and how much does the answer depend on assumptions?", MAIN_IMAGE, MAIN_ALT),
    ("data", "chart.html"): ("Make a chart", "Make your own chart of Australia's main grid: prices, demand, output by fuel, who set the price and what's built, from AEMO's records.", DAY_IMAGE, DAY_ALT),
    ("data", "connect.html"): ("Connect your AI agent", "Ask Claude, ChatGPT or Grok about Australia's power market in plain English, and get answers from AEMO's own records. Free, with no sign-up.", DAY_IMAGE, DAY_ALT),
    ("data", "developers.html"): ("Data for developers", "Ready-made files of AEMO's figures for Australia's main grid, and an MCP server for AI agents: what each holds and how to use it.", DAY_IMAGE, DAY_ALT),
    ("data", "corrections.html"): ("Corrections", "Fixes to figures the data site has published, newest first.", DAY_IMAGE, DAY_ALT),
    ("data", "404.html"): ("Page not found", "Today's grid: prices, power flows, bids and what's being built on Australia's main grid, from AEMO's records.", DAY_IMAGE, DAY_ALT),
}

DISCLAIMER = ("Independent project; not affiliated with or endorsed by CSIRO or AEMO. CSIRO material under CC BY 4.0; "
              "AEMO material under AEMO's copyright permissions.")
UPDATED_SRC = {"data": "/data/status.json", "main": "/data/updated.json"}


def text(s: str) -> str:
    """Text for a page: &, < and > escaped; apostrophes left as they are."""
    return html.escape(s, quote=False)


def header(site: str, page: str) -> str:
    cur = lambda here: ' aria-current="page"' if here else ""  # noqa: E731
    items = "\n".join(f'          <li><a href="{href}"{cur((site, page) in pages)}>{text(label)}</a></li>' for label, href, pages in MENU)
    grid = ""
    if site == "data":
        g = "\n".join(f'        <li><a href="{href}"{cur(page in pages)}>{text(label)}</a></li>' for label, href, pages in GRID)
        grid = f"""
  <nav class="grid-nav" aria-label="Today's grid">
    <ul class="wrap">
{g}
    </ul>
  </nav>"""
    return f"""<header class="site-header">
  <div class="wrap topbar">
    <a class="brand" href="{MAIN}/">{NAME}</a>
    <div class="nav-block">
      <button class="menu-button" type="button" aria-expanded="false" aria-controls="site-nav"><svg viewBox="0 0 20 14" width="20" height="14" aria-hidden="true"><path d="M0 1h20M0 7h20M0 13h20" stroke="currentColor" stroke-width="2"/></svg><span>Menu</span></button>
      <nav class="site-nav" id="site-nav" aria-label="Site">
        <ul>
{items}
        </ul>
      </nav>
    </div>
  </div>{grid}
</header>"""


def footer(site: str) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap">
    <p>Spotted a mistake? Email <a href="mailto:corrections@gencost2050.au">corrections@gencost2050.au</a>. Past fixes: <a href="{DATA}/corrections">Corrections</a>.</p>
    <p class="updated" id="updated" data-src="{UPDATED_SRC[site]}"{' data-audit="/data/audit/latest.json"' if site == "data" else ""}></p>
    <p>{DISCLAIMER}</p>
    <p>This project's results, data and text are licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; its code under the <a href="https://github.com/izy/nem2050-explorer/blob/main/LICENSE">MIT licence</a>.</p>
    <p><a href="{MAIN}/#about">About</a> · <a href="https://github.com/izy/nem2050-explorer">The repository</a> · <a href="{DATA}/publish">What the data site publishes</a></p>
  </div>
</footer>"""


def meta(site: str, page: str) -> str:
    title, desc, image, alt = PAGES[(site, page)]
    url = (DATA if site == "data" else MAIN) + ("/" if page == "index.html" else f"/{page[:-5]}" if site == "data" else f"/{page}")
    e = lambda s: text(s).replace('"', "&quot;")  # noqa: E731
    return "\n".join([
        f'<meta name="description" content="{e(desc)}">',
        f'<meta property="og:site_name" content="{NAME}">',
        f'<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{e(title)} · {NAME}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{e(alt)}">',
        '<meta name="twitter:card" content="summary_large_image">'])


BLOCKS = {"header": ("<!-- shared header: written by scripts/shared_chrome.py; edit it there -->", "<!-- /shared header -->"),
          "footer": ("<!-- shared footer: written by scripts/shared_chrome.py; edit it there -->", "<!-- /shared footer -->"),
          "meta": ("<!-- shared meta: written by scripts/shared_chrome.py; edit it there -->", "<!-- /shared meta -->")}


def render(site: str, page: str, text: str) -> str:
    for name, (start, end) in BLOCKS.items():
        if start not in text:
            continue
        body = header(site, page) if name == "header" else footer(site) if name == "footer" else meta(site, page)
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _m: f"{start}\n{body}\n{end}", text, flags=re.S)
    return text


def pages():
    for site, folder in SITES.items():
        for p in sorted(folder.glob("*.html")):
            if BLOCKS["header"][0] in p.read_text(encoding="utf-8"):
                yield site, p


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("--check", action="store_true")
    args = a.parse_args(argv)
    stale = []
    for site, p in pages():
        old = p.read_text(encoding="utf-8")
        new = render(site, p.name, old)
        if new != old:
            stale.append(str(p.relative_to(ROOT)))
            if not args.check:
                p.write_text(new, encoding="utf-8")
    # The script that fills in "last updated" goes to each site that has joined.
    for site, folder in SITES.items():
        target = folder / "assets" / "chrome.js"
        if site != "data" and any(s == site for s, _ in pages()) and (not target.exists() or target.read_bytes() != CHROME_JS.read_bytes()):
            stale.append(str(target.relative_to(ROOT)))
            if not args.check:
                shutil.copyfile(CHROME_JS, target)
    if args.check and stale:
        print("out of date (run python3 scripts/shared_chrome.py): " + ", ".join(stale))
        return 1
    print(("up to date: " if args.check else "written: ") + (", ".join(stale) or "nothing to change"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
