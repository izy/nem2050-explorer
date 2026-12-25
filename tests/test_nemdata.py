"""Checks on the data site's Worker (nemdata/): its settings, its static pages, and its two routes.

- Settings: the Worker is reachable only at its Custom Domain (no workers.dev or preview address),
  runs its code first for /health and /data/*, and has no binding to the private bucket of converted
  AEMO files. No Wrangler file in the repository may name that bucket, except one for named analysts.
- Pages: hidden from search engines until the site goes public, no scripts, no file at a code route.
- Routes (run with Node and a fake bucket; skipped where Node isn't installed): /health answers;
  /data/ serves only listed names with fixed content types and never asks the bucket for anything
  else, whatever the spelling of the path.

Run with: python3 -m unittest discover -s tests
"""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "nemdata"
PUBLIC = SITE / "public"
RAW_BUCKET = "nem2050-aemo"


def strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments outside strings, so JSONC parses as JSON."""
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def tracked_files() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        return [f for f in out.decode().split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        return [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


class Settings(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(strip_jsonc((SITE / "wrangler.jsonc").read_text(encoding="utf-8")))

    def test_one_way_in(self):
        c = self.cfg
        self.assertEqual(c["name"], "nemdata")
        self.assertIs(c.get("workers_dev"), False, "no workers.dev address")
        self.assertIs(c.get("preview_urls"), False, "no preview addresses")
        self.assertEqual(c["routes"], [{"pattern": "nemdata.gencost2050.au", "custom_domain": True}])
        self.assertNotIn("aemo", c["name"] + json.dumps(c["routes"]), "no 'aemo' in any address")

    def test_code_first_for_its_routes(self):
        a = self.cfg["assets"]
        self.assertEqual(a["directory"], "./public")
        self.assertIs(a["run_worker_first"], True, "the code runs first for every request, so each is counted and logged")
        self.assertTrue((SITE / self.cfg["main"]).is_file())

    def test_no_raw_bucket_binding(self):
        text = json.dumps(self.cfg)
        self.assertNotIn(RAW_BUCKET, text)
        self.assertEqual(self.cfg.get("r2_buckets"), [{"binding": "SITE", "bucket_name": "nemdata-site"}],
                         "the public bucket only")

    def test_live_panel_timer_and_processing_cap(self):
        self.assertEqual(self.cfg.get("triggers"), {"crons": ["2-59/5 * * * *", "3-59/5 * * * *", "0 0-12,20-23 * * *", "1-59/2 * * * *"]},
                         "two minutes after each 5-minute mark; the collectors a minute later, as a run of their own; the usage email on the hour; the X account")
        self.assertEqual(self.cfg.get("limits"), {"cpu_ms": 3000})

    def test_rate_limit_for_the_data_route(self):
        self.assertEqual(self.cfg.get("ratelimits"), [{"name": "SCRAPE", "namespace_id": "4201", "simple": {"limit": 120, "period": 60}},
                                                      {"name": "MCP_ADDRESS", "namespace_id": "4202", "simple": {"limit": 1200, "period": 60}},
                                                      {"name": "MCP_SESSION", "namespace_id": "4203", "simple": {"limit": 120, "period": 60}},
                                                      {"name": "READ_LIMIT", "namespace_id": "4204", "simple": {"limit": 10, "period": 60}},
                                                      {"name": "READ_ALL", "namespace_id": "4205", "simple": {"limit": 120, "period": 60}}])
        self.assertEqual(self.cfg.get("ai"), {"binding": "AI"}, "Workers AI, for Make a chart's reading; spending capped in src/budget.js")
        self.assertEqual(self.cfg.get("analytics_engine_datasets"), [{"binding": "USAGE", "dataset": "nemdata_requests"}], "counts")
        self.assertEqual(self.cfg.get("d1_databases"), [{"binding": "LOG", "database_name": "nemdata-log", "database_id": "669fb8ac-eda9-4725-934d-5db7692c7c25"}],
                         "the private request log")

    def test_no_wrangler_file_names_the_raw_bucket(self):
        names = ("wrangler.json", "wrangler.jsonc", "wrangler.toml")
        found = [f for f in tracked_files()
                 if f.rsplit("/", 1)[-1] in names and not f.startswith("nemdata-analyst/")
                 and RAW_BUCKET in (ROOT / f).read_text(encoding="utf-8")]
        self.assertEqual(found, [], "only the named analysts' Worker may bind the private bucket")


class Pages(unittest.TestCase):
    def test_open_to_search_engines_but_not_the_data_files(self):
        # The files are open to polite tools (an AI's web reader, say); they keep their noindex header, so search engines don't list them.
        self.assertEqual((PUBLIC / "robots.txt").read_text(encoding="utf-8").split(), ["User-agent:", "*", "Allow:", "/"])
        headers = (PUBLIC / "_headers").read_text(encoding="utf-8")
        self.assertNotIn("X-Robots-Tag", headers, "the pages may be indexed")
        self.assertIn('"X-Robots-Tag": "noindex, nofollow"', (SITE / "src" / "index.js").read_text(encoding="utf-8"), "the data files may not")
        self.assertIn("X-Content-Type-Options: nosniff", headers)
        self.assertIn("script-src 'self';", headers, "scripts from this site only, none inline")
        pages = sorted(PUBLIC.rglob("*.html"))
        self.assertEqual([p.name for p in pages], ["404.html", "bids.html", "chart.html", "connect.html", "corrections.html", "developers.html", "index.html", "links.html", "offers.html", "prices.html",
                                                   "publish.html", "record.html", "setters.html", "stats.html"])
        for p in pages:
            html = p.read_text(encoding="utf-8")
            # Corrections is linked from every footer but stays out of search results; every other page is open to them.
            if p.name == "corrections.html":
                self.assertIn('<meta name="robots" content="noindex">', html)
            else:
                self.assertNotIn('name="robots"', html, p.name)
            scripts = re.findall(r"<script[^>]*>", html)
            own = {"index.html": ["daychart.js", "now.js", "day.js"], "prices.html": ["prices.js"], "links.html": ["links.js"],
                   "bids.html": ["names.js", "bids.js"], "stats.html": ["names.js", "stats.js"], "offers.html": ["offers.js"],
                   "developers.html": ["copy.js"], "connect.html": ["connect.js"], "setters.html": ["setters.js"], "record.html": ["names.js", "record.js"], "chart.html": ["chart-read.js", "chart.js"]}.get(p.name, [])
            # Every page with a chart loads the "How to read this chart" helper before its own scripts.
            shared = ["nav.js", "chrome.js"] + (["howto.js"] if own and p.name not in ("developers.html", "connect.html") else [])
            self.assertEqual(scripts, [f'<script src="/assets/{s}" defer>' for s in shared + own], p.name)
            # Each chart has its note, closed, with a step the page fills with the chart's own figures.
            charts = len(re.findall(r'<svg id="[\w-]*chart"', html))
            self.assertEqual(html.count('<details class="howto"'), charts, p.name)
            self.assertEqual(html.count('class="howto-now"'), charts, p.name)
            # The explorer's phone menu: one Menu button that controls the site menu.
            self.assertIn('<button class="menu-button" type="button" aria-expanded="false" aria-controls="site-nav">', html, p.name)
            self.assertIn('<nav class="site-nav" id="site-nav" aria-label="Site">', html, p.name)
            self.assertNotIn("style=", html, p.name)
            self.assertIn('href="https://gencost2050.au/"', html, p.name)

    def test_the_explorers_phone_menu(self):
        self.assertEqual((PUBLIC / "assets" / "nav.js").read_text(encoding="utf-8"),
                         (ROOT / "site" / "assets" / "nav.js").read_text(encoding="utf-8"), "the same script as the explorer's")
        css = (PUBLIC / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 700px) {\n  .menu-js .topbar", css, "the explorer's breakpoint")
        # From 1180 px the menu is on one row beside the name, the same on both sites, with targets no smaller than before.
        site_css = (ROOT / "site" / "assets" / "style.css").read_text(encoding="utf-8")
        row = re.search(r"@media \(min-width: 1180px\) and \(max-width: 1499px\) \{.*?\n\}", css, re.S)[0]
        self.assertIn(row, site_css)
        self.assertIn("min-height: 44px; padding: 0 9px;", row)
        self.assertIn(".menu-js .site-nav.open a { display: block; min-height: 44px;", css, "links a thumb can hit")
        self.assertIn(".menu-button { display: none; align-items: center; gap: 10px; min-height: 44px;", css)

    def test_the_explorers_footer_word_for_word_at_the_bottom(self):
        explorer = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
        want = re.findall(r"<p>(?:Independent project|This project's results)[^\n]*</p>", explorer)
        self.assertEqual(len(want), 2)
        for p in sorted(PUBLIC.rglob("*.html")):
            html = p.read_text(encoding="utf-8")
            footer = html[html.index('<footer class="site-footer">'):]
            for line in want:
                self.assertIn(line, footer, p.name)
            self.assertGreater(html.index('<footer class="site-footer">'), html.index("</main>"), p.name)
            self.assertNotIn('id="credit"', html, p.name)

    def test_every_page_has_the_same_menu(self):
        """One menu on both sites (scripts/shared_chrome.py): the 2050 site's four items and Today's grid, here the current one,
        with today's grid's own row under it."""
        menu = ['href="https://gencost2050.au/"', 'href="https://gencost2050.au/sliders.html"', 'href="https://gencost2050.au/reality-check.html"',
                'href="https://nemdata.gencost2050.au/"', 'href="https://nemdata.gencost2050.au/chart"', 'href="https://nemdata.gencost2050.au/developers"',
                'href="https://gencost2050.au/#about"']
        labels = ["The 2050 answer", "Try it", "Against the real world", "Today's grid", "Make a chart", "Data for developers", "About"]
        current = {"chart.html": "Make a chart", "developers.html": "Data for developers", "connect.html": "Data for developers"}
        for p in sorted(PUBLIC.rglob("*.html")):
            html = p.read_text(encoding="utf-8")
            nav = html[html.index('<nav class="site-nav"'):html.index("</nav>")]
            self.assertEqual(re.findall(r'href="[^"]*"', nav), menu, p.name)
            self.assertEqual(re.findall(r'>([^<>]+)</a>', nav), labels, p.name)
            self.assertEqual(re.findall(r'<a [^>]*aria-current="page">([^<]+)</a>', nav), [current.get(p.name, "Today's grid")], p.name)
            grid = html[html.index('<nav class="grid-nav"'):]
            grid = grid[:grid.index("</nav>")]
            self.assertEqual(re.findall(r'>([^<>]+)</a>', grid), ["Right now", "Prices", "Power flows", "Bids", "What's built"], p.name)
            self.assertLessEqual(grid.count('aria-current="page"'), 1, p.name)
            self.assertNotIn("AEMO data", html[:html.index("</header>")], f"{p.name}: one name, no label under it")
            self.assertIn('<a class="brand" href="https://gencost2050.au/">NEM 2050 explorer</a>', html, p.name)

    def test_one_footer_and_link_previews_on_every_page(self):
        for p in sorted(PUBLIC.rglob("*.html")):
            html = p.read_text(encoding="utf-8")
            foot = html[html.index('<footer class="site-footer">'):html.index("</footer>")]
            self.assertIn('href="mailto:corrections@gencost2050.au"', foot, p.name)
            self.assertIn('Past fixes: <a href="https://nemdata.gencost2050.au/corrections">Corrections</a>.', foot, p.name)
            self.assertIn('<a href="https://gencost2050.au/#about">About</a>', foot, p.name)
            self.assertIn('<p class="updated" id="updated" data-src="/data/status.json" data-audit="/data/audit/latest.json"></p>', foot, p.name)
            self.assertIn("not affiliated with or endorsed by CSIRO or AEMO", foot, p.name)
            head = html[:html.index("</head>")]
            for tag in ('<meta name="description" content="', '<meta property="og:title" content="', '<meta property="og:image" content="https://',
                        '<meta name="twitter:card" content="summary_large_image">'):
                self.assertEqual(head.count(tag), 1, f"{p.name}: {tag}")
        subprocess.run([sys.executable, str(ROOT / "scripts" / "shared_chrome.py"), "--check"], check=True, capture_output=True)
        js = (PUBLIC / "assets" / "chrome.js").read_text(encoding="utf-8")
        self.assertIn('document.getElementById("updated")', js)
        self.assertIn("NEM time", js)

    def test_the_bid_pages_share_one_menu_item_and_their_own_tabs(self):
        """Today's grid's row has one item, "Bids", for all three, which have tabs."""
        for page in ("bids", "stats", "offers"):
            html = (PUBLIC / f"{page}.html").read_text(encoding="utf-8")
            grid = html[html.index('<nav class="grid-nav"'):]
            grid = grid[:grid.index("</nav>")]
            self.assertIn('<a href="/bids" aria-current="page">Bids</a>', grid, page)
            sub = html[html.index('<nav class="subnav" aria-label="Bids">'):]
            sub = sub[:sub.index("</nav>")]
            self.assertEqual(re.findall(r'href="([^"]+)"', sub), ["/bids", "/stats", "/offers"], page)
            self.assertEqual(re.findall(r'aria-current="page">([^<]+)<', sub), [{"bids": "A unit's bids", "stats": "Units and companies",
                                                                                  "offers": "How power is offered"}[page]], page)
            self.assertLess(html.index('class="subnav"'), html.index("<h1>"), page)

    def test_the_price_pages_share_one_menu_item_and_their_own_tabs(self):
        for page, current in (("prices", "Wholesale prices"), ("setters", "Who set the price")):
            html = (PUBLIC / f"{page}.html").read_text(encoding="utf-8")
            grid = html[html.index('<nav class="grid-nav"'):]
            grid = grid[:grid.index("</nav>")]
            self.assertIn('<a href="/prices" aria-current="page">Prices</a>', grid, page)
            sub = html[html.index('<nav class="subnav" aria-label="Prices">'):]
            sub = sub[:sub.index("</nav>")]
            self.assertEqual(re.findall(r'href="([^"]+)"', sub), ["/prices", "/setters"], page)
            self.assertEqual(re.findall(r'aria-current="page">([^<]+)<', sub), [current], page)
            self.assertLess(html.index('class="subnav"'), html.index("<h1>"), page)

    def test_who_set_the_price_says_what_not_why_and_names_no_company(self):
        motive = re.compile(r"\b(gaming|withholding|withhold|manipulat\w*|goug\w*|strategic\w*|exploit\w*|collu\w*|rorts?|"
                            r"profiteer\w*|suspicious|deliberately|in order to|to drive up prices)\b", re.I)
        html = (PUBLIC / "setters.html").read_text(encoding="utf-8")
        js = (PUBLIC / "assets" / "setters.js").read_text(encoding="utf-8")
        builder = (ROOT / "scripts" / "display" / "setters.py").read_text(encoding="utf-8")
        for name, text in (("setters.html", html), ("setters.js", js), ("setters.py", builder)):
            self.assertIsNone(motive.search(text), name)
        self.assertIn('<p class="muted bidwords">This shows which offers set the price, as AEMO records them. It says nothing about why.</p>', html)
        self.assertIn('<a href="mailto:corrections@gencost2050.au">corrections@gencost2050.au</a>', html)
        for word in ("company", "participant", "duid", "station", ".unit"):
            self.assertNotIn(word, js.lower(), "fuels and regions only: no company, station or unit")
        for word in ("pointermove", "mousemove", "mouseover", "onpointer"):
            self.assertNotIn(word, js, "no hover")
        self.assertIn("Basslink", html)
        self.assertIn('basslink: "the Basslink cable"', js, "the headline names the link as a cable, not by a name it shares with a company")
        self.assertIn("within one percentage point", html, "the cross-check with AEMO's own figures is stated")

    def test_the_record_page_links_to_the_reality_check_and_names_kinds_of_plant(self):
        html = (PUBLIC / "record.html").read_text(encoding="utf-8")
        js = (PUBLIC / "assets" / "record.js").read_text(encoding="utf-8")
        for anchor in ('id="built"', 'id="running"', 'id="stopped"'):
            self.assertIn(anchor, html, "the explorer's cards link to these")
        for card in ("https://gencost2050.au/reality-check#rc-C19", "https://gencost2050.au/reality-check#rc-C09"):
            self.assertIn(card, html, "and back")
        self.assertIn('<a href="mailto:corrections@gencost2050.au">corrections@gencost2050.au</a>', html)
        self.assertIn("lives can't be worked out", (ROOT / "scripts" / "display" / "record.py").read_text(encoding="utf-8"))
        headline = js[js.index("  function describe() {"):js.index("  function csv() {")]
        for word in ("company", "participant", "station"):
            self.assertNotIn(word, headline, "the headline names kinds of plant only")
        for word in ("pointermove", "mousemove", "mouseover", "onpointer"):
            self.assertNotIn(word, js, "no hover")

    def test_the_bid_pages_carry_the_corrections_address_and_their_plain_lines(self):
        for page in ("bids.html", "stats.html", "offers.html", "publish.html"):
            self.assertIn('<a href="mailto:corrections@gencost2050.au">corrections@gencost2050.au</a>', (PUBLIC / page).read_text(encoding="utf-8"), page)
        offers = (PUBLIC / "offers.html").read_text(encoding="utf-8")
        key = offers.index('<ul class="legend" id="key"></ul>')
        self.assertIn("Below $0: large units usually offer much of their output at or near the market floor, so they keep running; "
                      "they are paid the market price, not their offer.", offers[key:key + 400], "right where Below $0 first appears")
        self.assertIn("Band prices are as the unit bid them, at its own connection point, so a bid at the −$1,000 floor can show as",
                      (PUBLIC / "bids.html").read_text(encoding="utf-8"))

    def test_station_names_in_normal_case_and_the_month_so_far(self):
        js = (PUBLIC / "assets" / "names.js").read_text(encoding="utf-8")
        stats_js = (PUBLIC / "assets" / "stats.js").read_text(encoding="utf-8")
        months = stats_js[stats_js.index("  const fmtMonth"):stats_js.index("\n", stats_js.index("  const fmtMonth"))]
        months += stats_js[stats_js.index("  const inMonth = (m, to) => {"):stats_js.index("\n  };", stats_js.index("  const inMonth = (m, to) => {")) + 5]
        probe = js + "\n" + months + """
const N = window.NameCase.station;
process.stdout.write(JSON.stringify({
  names: ["LOY YANG A POWER STATION", "AGL KEMPS CREEK", "DR ENELX N1", "MCKAY POWER STATION", "Hornsdale Power Reserve",
          "MILLMERRAN PS", "YALLOURN 'W' POWER STATION", "AGL HALLET, SA", "PORT OF BRISBANE", "MURRAY1", ""].map(N),
  months: [["2026-12", "2026-12-19T04:00"], ["2026-12", "2026-12-19T00:00"], ["2026-11", "2026-12-01T00:00"], ["2026-11", undefined]].map(([m, t]) => inMonth(m, t)),
}));"""
        out = json.loads(subprocess.run(["node", "-e", "global.window = {};\n" + probe], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["names"], ["Loy Yang A Power Station", "AGL Kemps Creek", "DR ENELX N1", "McKay Power Station", "Hornsdale Power Reserve",
                                        "Millmerran PS", "Yallourn 'W' Power Station", "AGL Hallet, SA", "Port of Brisbane", "MURRAY1", ""])
        self.assertEqual(out["months"], ["So far in December 2026 (1 December to 4 am on 19 December)", "So far in December 2026 (1 to 18 December)",
                                         "In November 2026", "In November 2026"])
        for page in ("bids.js", "stats.js"):
            self.assertIn("NameCase.station(u.station)", (PUBLIC / "assets" / page).read_text(encoding="utf-8"), page)
        self.assertIn("inMonth(month, data && data.dispatch_to)", stats_js)
        self.assertIn("inMonth(month, doc && doc.offers_to)", (PUBLIC / "assets" / "offers.js").read_text(encoding="utf-8"))

    def test_the_bid_summary_gives_the_hours_on_offer_and_the_share_below_zero(self):
        js = (PUBLIC / "assets" / "bids.js").read_text(encoding="utf-8")
        helpers = js[js.index("  const num = "):js.index(");\n", js.index("  const num = ")) + 3]
        helpers += js[js.index("  const span = (intervals) => {"):js.index("\n  };", js.index("  const span = (intervals) => {")) + 5]
        fn = js[js.index("  function offerWords("):js.index("  // The automatic sentences")]
        # A gas unit's day like Swanbank E's on 13 Dec 2026: 385 MW on offer for 10.5 hours, 35% of it below $0,
        # nothing at $0 to $50, the rest higher; a unit on offer all day; one offering nothing below $50; one offering nothing.
        probe = helpers + "\n" + fn + """
const day = (n, mw, split) => Array.from({ length: 288 }, (_, i) => i < n ? split.map((f) => mw * f) : [0, 0, 0, 0, 0, 0, 0]);
process.stdout.write(JSON.stringify([
  offerWords(day(126, 385, [0.35, 0, 0, 0.65, 0, 0, 0]), "to generate", num, span),
  offerWords(day(288, 500, [0.6, 0.1, 0.3, 0, 0, 0, 0]), "to generate", num, span),
  offerWords(day(144, 100, [0, 0, 0, 0, 1, 0, 0]), "to reduce demand", num, span),
  offerWords(day(0, 0, [0, 0, 0, 0, 0, 0, 0]), "to generate", num, span),
]));"""
        out = json.loads(subprocess.run(["node", "-e", probe], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, [
            "had megawatts on offer to generate for 10.5 hours of the day, 385 MW on average in those hours (168 MW across the whole day), "
            "35% of it below $0",
            "had megawatts on offer to generate all day, 500 MW on average, 60% of it below $0 and 10% at $0 to $50 per MWh",
            "had megawatts on offer to reduce demand for 12 hours of the day, 100 MW on average in those hours (50 MW across the whole day), "
            "none of it under $50 per MWh",
            "had no megawatts on offer to generate"])
        headline = js[js.index("  function offerWords("):js.index("  function info() {")]
        for word in ("because", "in order to", "to drive", "strategic", "withh"):
            self.assertNotIn(word, headline, "what was offered, never why")

    def test_what_we_publish_and_the_developer_page(self):
        # The files are listed once, on Data for developers; What we publish points there (public pages short and plain).
        dev = (PUBLIC / "developers.html").read_text(encoding="utf-8")
        for name in ("/data/day/", "/data/price/", "/data/link/", "/data/live/now.json", "/data/live/day/", "/data/index.json", "/data/status.json",
                     "/data/bids/units.json", "/data/bids/unit/", "/data/bids/price/", "/data/bids/stack/", "/data/bids/stats/&lt;month&gt;.json", "/data/bids/stats/series.json",
                     "/data/setters/&lt;month&gt;.json", "/data/setters/series.json", "/data/record/built.json", "/data/record/running.json",
                     "/data/record/stopped.json", "https://nemdata.gencost2050.au/mcp"):
            self.assertIn(name, dev)
        self.assertIn("Fair use:</strong> up to about 120 requests a minute from each address. Past that you'll get a 'too many requests' reply; wait a minute "
                      "and try again. Please keep copies rather than downloading the same files again. For whole years or many regions, read the files "
                      "directly. <code>/data/generation.json</code> changes whenever anything is updated.", dev)
        self.assertEqual(dev.count("<li><code>"), 38, "the thirty-eight tools, a line each")
        for words in ("Changes that can break an older client", "hours_towards_to", "hours_VIC1_to_SA1", "the same rows as <code>power_flows</code>"):
            self.assertIn(words, dev, "renamed fields and changed shapes, for anyone with an older client")
        html = (PUBLIC / "publish.html").read_text(encoding="utf-8")
        self.assertIn('href="/developers"', html, "the file list is on Data for developers")
        for words in ("raw tables", "Bids", "no cookies", "120 requests a minute", "CC BY 4.0", "taken down"):
            self.assertIn(words, html)
        for page in ("developers.html", "publish.html", "corrections.html"):
            text = (PUBLIC / page).read_text(encoding="utf-8")
            for inside in ("Cloudflare", "a test from one address", "independent test", "independent review"):
                self.assertNotIn(inside, text, f"{page}: nothing about our testing or Cloudflare's internals")

    def test_a_date_not_on_hand_shows_the_nearest_with_a_note(self):
        for page, script in (("index.html", "day.js"), ("links.html", "links.js"), ("prices.html", "prices.js")):
            html = (PUBLIC / page).read_text(encoding="utf-8")
            self.assertIn('<p class="datenote" id="datenote" role="status" hidden></p>', html, page)
            self.assertIn('<figure class="daychart">', html[html.index('id="datenote"'):], f"{page}: the note sits above its chart")
            js = (PUBLIC / "assets" / script).read_text(encoding="utf-8")
            self.assertIn('$("datenote").hidden = !note;', js, script)
            self.assertIn("const asDay = ", js, script)
        for script in ("day.js", "links.js"):
            js = (PUBLIC / "assets" / script).read_text(encoding="utf-8")
            self.assertIn("This is the nearest complete day.", js, script)
            self.assertIn("const [d, note] = choose(", js, script)
            self.assertIn('if (v) show(', js, script)

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_day_view_choice_of_day(self):
        js = (PUBLIC / "assets" / "day.js").read_text(encoding="utf-8").splitlines()

        def block(start, end_line=None):
            i = next(n for n, line in enumerate(js) if line.startswith(start))
            j = i
            while not (js[j] == end_line if end_line else js[j].rstrip().endswith(";")):
                j += 1
            return "\n".join(js[i:j + 1])

        code = "\n".join([block("  const fmtDate = "), block("  const daysBetween = "), block("  const addDays = "),
                          block("  const asDay = "), block("  function span(", "  }"), block("  function has(", "  }"),
                          block("  function stepDay(", "  }"), block("  function choose(", "  }")])
        script = ('const REGIONS = { sa: "South Australia" };\n'
                  'const index = { regions: { sa: { first: "2010-11-01", last: "2026-12-17", missing: ["2024-09-05", "2024-11-19", "2025-03-04"] } },\n'
                  '  gaps: { "2025-03-04": "AEMO\'s own records have no output figures for one interval." } };\n'
                  + code + '\nconsole.log(JSON.stringify(["2024-09-05", "2024-11-19", "2005-01-01", "2030-01-01", "2016-02-30", '
                  '"2016-13-45", "x", null, "2020-01-01", "2025-03-04"].map((d) => choose("sa", d))));')
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
        got = json.loads(out)
        self.assertEqual(got[0], ["2024-09-04", "The figures for South Australia on Thursday 5 September 2024 are incomplete, "
                                                "so that day isn't shown. This is the nearest complete day."])
        self.assertEqual(got[1][0], "2024-11-18")
        self.assertEqual(got[2], ["2010-11-01", "This view begins on Monday 1 November 2010, when AEMO's 5-minute records "
                                                "of each power station's output start."])
        self.assertEqual(got[3:9], [["2026-12-17", ""], ["2016-03-01", ""], ["2026-12-17", ""], ["2026-12-17", ""],
                                    ["2026-12-17", ""], ["2020-01-01", ""]])
        # A day in AEMO's own known gaps says so.
        self.assertEqual(got[9], ["2025-03-03", "Tuesday 4 March 2025 isn't shown: AEMO's own records have no output "
                                                "figures for one interval. This is the nearest complete day."])

    def test_a_known_gap_is_left_blank_and_shaded(self):
        js = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        self.assertIn("d.output_missing", js)
        self.assertIn('class: "gapband"', js)
        self.assertIn("AEMO's records have no output figures for this interval.", js)
        self.assertIn("No figures in AEMO's records", (PUBLIC / "index.html").read_text(encoding="utf-8"))
        css = (PUBLIC / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertIn(".daychart .gapband {", css)
        self.assertIn("ticks(Math.min(0, ...prices), Math.max(1, ...prices), 3)", js, "round ticks, the top a step above the highest price")

    def test_no_hover_a_time_slider_and_a_table(self):
        html = (PUBLIC / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="readout"', html, "the one-sentence readout is gone")
        for prefix, last in (("day", "Latest"), ("today", "Now")):
            for part in ("t", "peak", "latest", "time", "rows", "price", "demand", "imports", "charging", "note"):
                self.assertIn(f'id="{prefix}-{part}"', html, prefix)
            self.assertIn(f'<label for="{prefix}-t">Time of day</label>', html)
            self.assertIn(f'<button type="button" id="{prefix}-latest">{last}</button>', html)
        self.assertEqual(html.count('class="legend linekey"'), 2, "a one-line key for the lines on both charts")
        for name in ("daychart.js", "day.js", "now.js"):
            js = (PUBLIC / "assets" / name).read_text(encoding="utf-8")
            if name == "now.js":   # the bars on the cards name the part pointed at or tapped (barTip); the chart under them doesn't
                js, tip = js.split("  function barTip(")[0] + js.split("  document.addEventListener(\"pointerdown\"")[1], js.split("  function barTip(")[1]
                for part in ('bar.addEventListener("pointermove", show);', 'bar.addEventListener("pointerdown", show);', 'if (e.pointerType === "mouse") hideTips();'):
                    self.assertIn(part, tip)
            for word in ("pointermove", "mousemove", "mouseover", "onpointer", "svg.onclick"):
                self.assertNotIn(word, js, f"{name}: no hover")
        day = (PUBLIC / "assets" / "day.js").read_text(encoding="utf-8")
        self.assertIn('chart.show(data, { open: "peak", setters: setby })', day, "the latest day opens on peak demand")
        now = (PUBLIC / "assets" / "now.js").read_text(encoding="utf-8")
        self.assertIn('today.show(d, { open: "latest", upTo })', now, "the live chart opens on the latest")
        self.assertIn("{ step: 3, back: 3, notYet: true }", now, "mix readings up to 15 minutes apart are joined: a gap filled later can leave one such step")
        self.assertIn('fetch(`/data/live/day/${region}/${date}.json`', now)
        self.assertIn("Filling in today's figures from midnight, back in a few minutes.", now)
        self.assertIn("count < 24", now, "no chart until 2 hours of readings, unless they reach back to midnight")
        self.assertIn('$("today-figure").hidden = filling;', now)

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_day_chart_figures(self):
        js = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        script = "globalThis.window = globalThis;\n" + js + r"""
const C = window.DayChart;
const n = 288, nul = () => new Array(n).fill(null);
// A live day: price at slots 0 to 9, output by fuel every other slot, nothing at slot 5 (a missed run).
const d = { price: nul(), demand: nul(), net_imports: nul(), charging: nul(), output: {} };
for (const [k] of C.STACK) if (k !== "rooftop") d.output[k] = nul();
for (let i = 0; i < 10; i += 1) {
  if (i === 5) continue;
  d.price[i] = 50 - i; d.demand[i] = 1000 + (i === 7 ? 500 : i); d.net_imports[i] = i === 3 ? -40 : 30;
  if (i % 2 === 0) { for (const k in d.output) d.output[k][i] = 0; d.output.coal[i] = 600; d.output.wind[i] = 300; d.output.solar[i] = 100; d.charging[i] = -20; }
}
const g = { ...d, output_missing: [4], output: Object.fromEntries(Object.entries(d.output).map(([k, v]) => [k, v.map((x, i) => (i === 4 ? null : x))])) };
console.log(JSON.stringify({
  groups: [C.groups([0, 2, 4, 8], 2), C.groups([0, 1, 2, 4], 1)],
  clock: [0, 11, 143, 155, 287].map(C.clock),
  at2: C.point(d, 2, 3), at3: C.point(d, 3, 3), at5: C.point(d, 5, 3), gap4: C.point(g, 4, 3), day3: C.point(d, 3, 0),
  back2: C.point({ ...d, output: Object.fromEntries(Object.entries(d.output).map(([k, v]) => [k, v.map((y, i) => (i === 8 ? null : y))])) }, 9, 3),
  back3: C.point({ ...d, output: Object.fromEntries(Object.entries(d.output).map(([k, v]) => [k, v.map((y, i) => (i === 8 ? null : y))])) }, 9, 2),
  peak: C.peakOf(d, 9), peakTo6: C.peakOf(d, 6), fuels: C.fuelsOf(d, 9).map((f) => f.key), fuelsTo1: C.fuelsOf(d, 1).length,
  money: [C.money(-46.77), C.money(3)], signed: [C.signed(-40), C.signed(30), C.signed(0)],
  ticks: [C.ticks(-54, 196, 3), C.ticks(0, 138, 3), C.ticks(0, 647.49, 8), C.ticks(-1200, 9800, 6), C.ticks(0, 600, 8)],
}));
"""
        out = json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["groups"], [[[0, 2, 4], [8]], [[0, 1, 2], [4]]])
        self.assertEqual(out["clock"], ["12:05 am", "1:00 am", "12:00 pm", "1:00 pm", "midnight"])
        a = out["at2"]
        self.assertEqual([r["label"] for r in a["rows"]], ["Solar farms", "Wind", "Batteries", "Other", "Hydro", "Gas", "Coal"],
                         "stacking order, top of the stack first")
        by = {r["label"]: r for r in a["rows"]}
        self.assertEqual([(by[k]["mw"], round(by[k]["share"])) for k in ("Coal", "Wind", "Solar farms")], [(600, 60), (300, 30), (100, 10)])
        self.assertEqual([by[k]["mw"] for k in ("Batteries", "Other", "Hydro", "Gas")], [0, 0, 0, 0], "sources at zero are kept")
        self.assertEqual(out["fuels"], ["solar", "wind", "coal", "charging"], "the key: the day's fuels, top of the stack first")
        self.assertEqual(out["fuelsTo1"], 4, "up to the slot asked for")
        self.assertNotIn("Rooftop solar", [r["label"] for r in a["rows"]], "no rooftop row without AEMO's estimate")
        self.assertEqual((a["price"], a["demand"], a["imports"], a["charging"], a["note"]), (48, 1002, 30, 20, ""))
        self.assertEqual(out["at3"]["note"], "Output by fuel as measured at 12:10 am.", "between readings, the one 5 minutes before")
        self.assertEqual(out["at3"]["imports"], -40)
        self.assertEqual((out["at5"]["price"], out["at5"]["rows"][-1]["mw"]), (None, 600), "a missed run: no price, never zero")
        self.assertEqual(out["back2"]["note"], "Output by fuel as measured at 12:30 am.", "the live chart looks up to 15 minutes back")
        self.assertEqual(out["back3"]["note"], "No reading of output by fuel for this time.", "never further back than asked")
        self.assertEqual(out["day3"]["note"], "No reading of output by fuel for this time.", "the latest day never looks back")
        gap = out["gap4"]
        self.assertEqual(gap["note"], "AEMO's records have no output figures for this interval.")
        self.assertTrue(all(r["mw"] is None for r in gap["rows"]))
        self.assertEqual((out["peak"], out["peakTo6"]), (7, 6))
        self.assertEqual(out["money"], ["−$46.77", "$3.00"])
        self.assertEqual(out["signed"], ["−40", "+30", "0"])
        t = out["ticks"]
        self.assertEqual(t[0], [-100, 0, 100, 200], "round steps that include zero, at most 3 on a price panel")
        self.assertEqual(t[1], [0, 50, 100, 150])
        self.assertEqual(t[2][-1], 700, "a year of prices to the next 100 above a peak of 647.49")
        self.assertEqual(t[3], [-2000, 0, 2000, 4000, 6000, 8000, 10000], "at most 6 on a main panel")
        self.assertEqual(t[4][-1], 700, "the step above the highest, even when the highest is on a step")

    def test_a_weighted_price_not_yet_in_is_pending_everywhere(self):
        prices = (PUBLIC / "assets" / "prices.js").read_text(encoding="utf-8")
        self.assertIn('wait ? "pending"', prices, "the prices page's table says pending, not a blank")
        self.assertIn("f.avg5[li] == null", prices, "the page runs to the newest day with prices")
        self.assertIn("find((r) => r.week != null)", prices, "its headline uses a day with a 7-day weighted price")
        chart = (PUBLIC / "assets" / "chart.js").read_text(encoding="utf-8")
        self.assertIn("is pending: AEMO's demand figures for it come", chart, "Make a chart says so")
        daychart = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        self.assertIn("rooftop_solar.mw.forEach((v, k) => { if (v == null)", daychart, "a rooftop gap is shaded and out of the shares")

    def test_prices_and_interconnectors_read_by_slider_not_hover(self):
        for page, script, ids in (("prices.html", "prices.js", ["price-t", "price-high", "price-latest", "price-day", "price-rows"]),
                                  ("links.html", "links.js", ["link-t", "link-largest", "link-latest", "link-time", "link-rows"])):
            html = (PUBLIC / page).read_text(encoding="utf-8")
            js = (PUBLIC / "assets" / script).read_text(encoding="utf-8")
            for word in ("pointermove", "mousemove", "mouseover", "onclick = pick", "readout"):
                self.assertNotIn(word, js, f"{script}: no hover")
                self.assertNotIn(word, html, page)
            for i in ids:
                self.assertIn(f'id="{i}"', html, page)
            self.assertIn('<div class="timepick">', html, page)
            self.assertIn('class: "pickline"', js, f"{script}: a dashed line at the chosen point")
        prices = (PUBLIC / "prices.html").read_text(encoding="utf-8")
        self.assertIn('<th scope="col" class="num">Cents a kWh</th>', prices)
        self.assertIn("sel = latest();", (PUBLIC / "assets" / "prices.js").read_text(encoding="utf-8"), "prices open on the latest day")
        self.assertIn("sel = largest();", (PUBLIC / "assets" / "links.js").read_text(encoding="utf-8"), "a link's day opens on its largest flow")

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_rooftop_solar_still_coming(self):
        js = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        script = "globalThis.window = globalThis;\n" + js + r"""
const C = window.DayChart, n = 288, all = (v) => new Array(n).fill(v);
const d = { date: "2026-12-23", price: all(50), demand: all(1000), net_imports: all(0), charging: all(0), output: Object.fromEntries(C.STACK.filter(([k]) => k !== "rooftop").map(([k]) => [k, all(k === "coal" ? 700 : 0)])),
  rooftop_solar: { interval_minutes: 30, mw: Array.from({ length: 48 }, (_, k) => (k < 20 ? 300 : null)), to: "2026-12-23T10:00" } };
const row = (p, k) => p.rows.find((r) => r.key === k), final = { ...d, rooftop_solar: { ...d.rooftop_solar, to: undefined } };
const a = C.point(d, 119), b = C.point(d, 120);
console.log(JSON.stringify({ gaps: [C.gapsOf(d).size, C.gapsOf(final).size], a: [row(a, "rooftop").share, row(a, "coal").share, a.note], b: [row(b, "rooftop").mw, row(b, "rooftop").share, row(b, "coal").share, b.note],
  csv: [C.csvOf(d)[1][119].at(-1), C.csvOf(d)[1][120].at(-1), C.csvOf(d)[1][120][4]], fuels: C.fuelsOf(d).map((f) => f.key) }));
"""
        out = json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["gaps"], [0, 168], "not out yet isn't a gap in AEMO's records; in a finished day it is")
        self.assertEqual(out["a"], [30, 70, ""])
        self.assertEqual(out["b"][:3], [None, None, 100], "never zero, and the shares are of the rest")
        self.assertIn("isn't out yet", out["b"][3])
        self.assertEqual((out["csv"], out["fuels"]), ([300, None, 700], ["rooftop", "coal"]))

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_day_csv(self):
        js = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        script = "globalThis.window = globalThis;\n" + js + r"""
const C = window.DayChart, n = 288, nul = () => new Array(n).fill(null);
const d = { date: "2026-12-17", price: nul(), demand: nul(), net_imports: nul(), charging: nul(), output: {}, output_missing: [1] };
for (const [k] of C.STACK) if (k !== "rooftop") d.output[k] = nul();
for (let i = 0; i < n; i += 1) { d.price[i] = 50; d.demand[i] = 1000; d.net_imports[i] = -5; for (const k in d.output) d.output[k][i] = k === "coal" ? 700 : 0; d.charging[i] = -20; }
const [head, rows] = C.csvOf(d);
console.log(JSON.stringify({ head, n: rows.length, first: rows[0], gap: rows[1], last: rows[287][0], live: C.csvOf(d, 9, "2026-12-18")[1].length }));
"""
        out = json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out["head"][:5], ["interval end (NEM time)", "price $/MWh", "demand MW", "net imports MW", "coal MW"])
        self.assertEqual(out["head"][-1], "charging and pumping MW (power used)", "no rooftop column without AEMO's estimate")
        self.assertEqual(out["n"], 288)
        self.assertEqual(out["first"][:5], ["2026-12-17 00:05", 50, 1000, -5, 700])
        self.assertEqual(out["first"][-1], 20, "charging as the power used")
        self.assertEqual(out["gap"][4:], [None] * 8, "a gap in AEMO's records stays empty, never zero")
        self.assertEqual(out["last"], "2026-12-18 00:00")
        self.assertEqual(out["live"], 10, "today so far: up to the latest reading")

    def test_fuel_colours_and_lines(self):
        js = (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8")
        css = (PUBLIC / "assets" / "style.css").read_text(encoding="utf-8")
        explorer = (ROOT / "site" / "assets" / "style.css").read_text(encoding="utf-8")
        fuels = {"coal": "#a6561c", "gas": "#6dd3bd", "hydro": "#178a4c", "other": "#8a8f93", "battery": "#5a64c8",
                 "wind": "#7fa6e3", "solar": "#eea23a", "rooftop": "#fff59e"}
        for k, colour in fuels.items():
            self.assertRegex(js, rf'\["{k}", "[^"]+", "{colour}"\]', k)
        for k in ("coal", "gas", "hydro", "wind", "solar"):
            self.assertIn(f"--mix-{k}: {fuels['battery' if k == 'battery' else k]};", explorer, "the same colours on both sites")
        self.assertIn("--mix-hydrogen: #ffc2f0;", explorer)
        for old in ("#e76624", "#00a888", "#0aac23", "#c9bff7", "#d28e05", "#f3cf6b"):
            self.assertNotIn(old, js + css + explorer, old)
        self.assertIn('fill: `url(#${stripes})`', js, "charging and pumping striped")
        self.assertIn("repeating-linear-gradient(45deg, #5a64c8 0 4px, #0d0f10 4px 6px)", css)
        self.assertIn('line(d.demand, my, "demand", "halo-demand")', js, "a dark edge under each line")
        self.assertIn('line(d.net_imports, my, "imports", "halo-imports")', js)
        self.assertIn(".daychart .demand { fill: none; stroke: #efefef; stroke-width: 1.5; }", css, "1.5 px lines")
        self.assertIn(".daychart .imports { fill: none; stroke: #a7b0b6; stroke-width: 1.5; stroke-dasharray: 5 4; }", css)
        for halo in ("halo-demand", "halo-imports", "casing"):
            self.assertRegex(css, rf"\.daychart \.{halo} {{ fill: none; stroke: var\(--surface-0\); stroke-width: 3\.5; stroke-opacity: \.5;",
                             f"{halo}: at most 1 px of dark edge each side, at half strength")
        self.assertNotIn("bandlabel", js + css, "nothing written on the chart: the key below names the fuels")
        self.assertNotIn("W >= 700", js)
        self.assertNotIn("tr.zero { opacity", css, "zero rows in grey text, not faded")

    def test_live_cards_fit_a_phone(self):
        css = (PUBLIC / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertIn(".now-cards { grid-template-columns: minmax(0, 1fr); gap: 10px; }", css, "one card a row on a phone")
        self.assertIn("@media (max-width: 360px)", css)
        page, js = (PUBLIC / "index.html").read_text(encoding="utf-8"), (PUBLIC / "assets" / "now.js").read_text(encoding="utf-8")
        for i in ("now-headline", "now-cards", "now-key", "now-pd-when"):
            self.assertIn(f'id="{i}"', page)
            self.assertIn(f'$("{i}")', js)
        for fuel, colour in re.findall(r'\["(\w+)", "[^"]+", "(#\w{6})"\]', (PUBLIC / "assets" / "daychart.js").read_text(encoding="utf-8").split("const CHARGE")[0]):
            if fuel != "rooftop":
                self.assertIn(f".fuel-{fuel} {{ background: {colour}; }}", css, "the same colours as the charts")
        self.assertIn("Rooftop solar isn't in them.", js)

    def test_the_mcp_server_comes_first_for_developers(self):
        dev = (PUBLIC / "developers.html").read_text(encoding="utf-8")
        self.assertLess(dev.index('id="ai"'), dev.index('id="basics"'))
        self.assertIn('<code id="mcp-address">https://nemdata.gencost2050.au/mcp</code>', dev)
        self.assertIn('href="/connect"', (PUBLIC / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="/connect"', dev)
        self.assertIn('id="mcp-copy" hidden>', dev, "shown only where the browser can copy")

    def test_the_connect_page(self):
        html = (PUBLIC / "connect.html").read_text(encoding="utf-8")
        address = "https://nemdata.gencost2050.au/mcp"
        self.assertIn("https://claude.ai/customize/connectors?modal=add-custom-connector&amp;connectorName=NEM%20data&amp;connectorUrl=" + address.replace(":", "%3A").replace("/", "%2F") + '"', html)
        apps = re.findall(r'data-app="(\w+)"', html)
        self.assertEqual(apps, ["claude", "chatgpt", "grok", "grokbot", "other"])
        self.assertEqual(re.findall(r'data-panel="(\w+)"', html), apps, "steps for each app")
        self.assertEqual(html.count('data-panel=') - 1, len(re.findall(r'data-panel="\w+" hidden', html)), "one app's steps show at a time")
        copies = re.findall(r'<button [^>]*data-copy="([^"]+)"([^>]*)>', html)
        self.assertTrue(all(rest.endswith("hidden") for _, rest in copies), "shown only where the browser can copy")
        for text, _ in copies:   # an app that isn't told to use the server may search the web instead
            self.assertTrue(text == address or text.startswith("Use NEM data: ") or address in text, text)

    def test_bid_page_says_what_not_why(self):
        motive = re.compile(r"\b(gaming|withholding|withhold|manipulat\w*|goug\w*|strategic\w*|exploit\w*|collu\w*|rorts?|"
                            r"profiteer\w*|suspicious|deliberately|in order to|to drive up prices)\b", re.I)
        html = (PUBLIC / "bids.html").read_text(encoding="utf-8")
        js = (PUBLIC / "assets" / "bids.js").read_text(encoding="utf-8")
        shtml = (PUBLIC / "stats.html").read_text(encoding="utf-8")
        sjs = (PUBLIC / "assets" / "stats.js").read_text(encoding="utf-8")
        ohtml = (PUBLIC / "offers.html").read_text(encoding="utf-8")
        ojs = (PUBLIC / "assets" / "offers.js").read_text(encoding="utf-8")
        for name, text in (("bids.html", html), ("bids.js", js), ("stats.html", shtml), ("stats.js", sjs), ("offers.html", ohtml), ("offers.js", ojs)):
            self.assertIsNone(motive.search(text), name)
        ohead = ojs[ojs.index("  function describe() {"):ojs.index("  function render() {")]
        self.assertNotIn(".company", ohead, "the offers headline never names a company")
        self.assertIn("This shows what was offered and dispatched, as AEMO records it. It says nothing about why.", ohtml)
        self.assertIn('if (!sortKey || !cols.some(([k]) => k === sortKey)) { sortKey = "company"; sortDir = 1; }', ojs, "companies A to Z until the visitor sorts")
        self.assertIn("This shows what was offered and dispatched, as AEMO records it. It says nothing about why.", shtml)
        self.assertIn("no final bids for March 2021 to July 2024", shtml)
        shead = sjs[sjs.index("  function describe(c) {"):sjs.index("  async function load(m) {")]
        self.assertNotIn("company", shead, "the statistics headline never names a company")
        self.assertIn("sortKey = cols[0][0]; sortDir = 1;", sjs, "no ranking until the visitor sorts: first column, A to Z")
        self.assertIn("This shows what was offered and dispatched, as AEMO records it. It says nothing about why.", html)
        self.assertIn("no final bids for March 2021 to July 2024", html)
        self.assertIn("It is not the company's income.", html)
        headline = js[js.index("  function describe(s) {"):js.index("  function info() {")]
        self.assertNotIn("company", headline, "headlines and sentences never name a company")
        for word in ("pointermove", "mousemove", "mouseover", "onpointer"):
            self.assertNotIn(word, js, "no hover")

    def test_no_static_file_at_a_code_route(self):
        files = [p.relative_to(PUBLIC).as_posix() for p in PUBLIC.rglob("*") if p.is_file()]
        self.assertEqual([f for f in files if f.startswith(("data/", "health"))], [])

    def test_only_page_files(self):
        icons = {"favicon.svg", "favicon-32.png"}
        kinds = {p.suffix for p in PUBLIC.rglob("*") if p.is_file() and p.name != "_headers" and p.name not in icons}
        self.assertLessEqual(kinds, {".html", ".css", ".js", ".txt", ".woff2"})
        self.assertEqual({p.name for p in PUBLIC.glob("*.svg")} | {p.name for p in PUBLIC.glob("*.png")}, icons, "the tab icon only")

    def test_tab_icon_csv_links_and_update_times(self):
        for site in (PUBLIC, ROOT / "site"):
            self.assertEqual((site / "favicon.svg").read_bytes(), (PUBLIC / "favicon.svg").read_bytes(), "the same icon on both sites")
            self.assertEqual((site / "favicon-32.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            for p in site.glob("*.html"):
                html = p.read_text(encoding="utf-8")
                self.assertIn('<link rel="icon" href="/favicon.svg" type="image/svg+xml">', html, p.name)
                self.assertIn('<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">', html, p.name)
        for p in PUBLIC.glob("*.html"):
            self.assertIn('<a class="brand" href="https://gencost2050.au/">', p.read_text(encoding="utf-8"),
                          f"{p.name}: one name for both sites, leading to the 2050 answer; Today's grid leads here")
        pages = {"index.html": ["day-csv", "today-csv"], "prices.html": ["price-csv"], "links.html": ["link-csv"], "bids.html": ["bid-csv"]}
        for page, ids in pages.items():
            html = (PUBLIC / page).read_text(encoding="utf-8")
            for i in ids:
                self.assertRegex(html, rf'<p class="download"><a id="{i}" href="#[a-z-]+">Download (this day|this year|today so far) \(CSV\)</a></p>', page)
        publish = (PUBLIC / "publish.html").read_text(encoding="utf-8")
        self.assertNotIn("usually two days old", publish)
        for words in ("Each day is up from midnight, as collected through the day", "11 to 28 days after the month ends",
                      "its full records, with the flows, about two days later", "The grid right now and today so far update every 5 minutes.",
                      "more than 3 days old"):  # What we publish, When they change
            self.assertIn(words, publish)
        css = (PUBLIC / "assets" / "style.css").read_text(encoding="utf-8")
        self.assertIn("--control: #56626a;", css, "control borders 3.1:1 against the page")
        for sel in (".tabs button, .daynav button {", ".timepick button {", ".pick input {", ".menu-button {", ".unitpick input {"):
            rule = css[css.index(sel):css.index("}", css.index(sel))]
            self.assertIn("border: 1.5px solid var(--control)", rule, sel)


HARNESS = r"""
import worker, { dataKey } from "%s";
// A file dated this month (NEM time), still being rebuilt, and one from a finished month.
const thisMonth = new Date(Date.now() + 36e6).toISOString().slice(0, 7);
const objects = {
  "status.json": "{\"ok\":true}", "day/nsw/2026-11-30.json": "{}", "img/a.png": "PNG",
  [`day/nsw/${thisMonth}-01.json`]: "{\"day\":1}", "bids/unit/bw01/2014-08.json": "{\"unit\":1}", "live/day/nsw/2026-12-19.json": "{}",
  "evil.html": "<script>alert(1)</script>", "x.svg": "<svg/>", "Status.json": "{}", "a.b.json": "{}",
  "live/now.json": JSON.stringify({ price_demand: { interval: "2020-01-01T00:05", regions: { nsw: { price: 50 } } } }),
};
const asked = [];
const SITE = {
  async get(k) { asked.push(k); return k in objects ? { body: objects[k], httpEtag: '"e1"', text: async () => objects[k] } : null; },
  async head(k) { asked.push(k); return k in objects ? { httpEtag: '"e1"' } : null; },
};
const passed = [];
const ASSETS = { fetch: async (r) => { passed.push(new URL(r.url).pathname); return new Response("the 404 page", { status: 404 }); } };
// Cloudflare's edge cache, as a map from address to response; a context that waits for its writes.
const edgeStore = new Map();
let lookups = 0;
globalThis.caches = { default: {
  async match(req) { lookups += 1; const r = edgeStore.get(typeof req === "string" ? req : req.url); return r ? r.clone() : undefined; },
  async put(req, res) { edgeStore.set(typeof req === "string" ? req : req.url, res.clone()); },
} };
const waits = [];
const ctx = { waitUntil: (p) => waits.push(p) };
async function call(path, method = "GET", env = { SITE, ASSETS }, headers = {}) {
  const res = await worker.fetch(new Request("https://nemdata.test" + path, { method, headers }), env, ctx);
  await Promise.all(waits);
  const h = (k) => res.headers.get(k);
  return { path, method, status: res.status, body: await res.text(), type: h("content-type"),
           nosniff: h("x-content-type-options"), csp: h("content-security-policy"), robots: h("x-robots-tag"),
           cache: h("cache-control"), etag: h("etag") };
}
const paths = ["/health", "/data/status.json", "/data/day/nsw/2026-11-30.json", "/data/img/a.png",
  "/data/evil.html", "/data/x.svg", "/data/Status.json", "/data/a.b.json", "/data//status.json",
  "/data/%%73tatus.json", "/data/status.json%%00", "/data/.status.json", "/data/", "/data",
  "/data/../evil.html", "/data/%%2e%%2e/evil.html", "/elsewhere"];
const results = [];
for (const p of paths) results.push(await call(p));
// Cross-site header: our two sites only.
async function from(origin) {
  const res = await worker.fetch(new Request("https://nemdata.test/data/status.json", { headers: { Origin: origin } }), { SITE, ASSETS });
  return { acao: res.headers.get("access-control-allow-origin"), vary: res.headers.get("vary") };
}
const origins = { explorer: await from("https://gencost2050.au"), itself: await from("https://nemdata.gencost2050.au"),
                  other: await from("https://example.com"), lookalike: await from("https://gencost2050.au.example.com") };
// Rate limit: a counter that refuses after two requests from one address, before the bucket is asked.
const counts = {};
const SCRAPE = { async limit({ key }) { counts[key] = (counts[key] || 0) + 1; return { success: counts[key] <= 2 }; } };
const before = asked.length + lookups;
const limited = [];
for (let i = 0; i < 3; i++) {
  const res = await worker.fetch(new Request("https://nemdata.test/data/status.json", { headers: { "CF-Connecting-IP": "203.0.113.9" } }), { SITE, ASSETS, SCRAPE });
  limited.push({ status: res.status, retry: res.headers.get("retry-after") });
}
const other = await worker.fetch(new Request("https://nemdata.test/data/status.json", { headers: { "CF-Connecting-IP": "203.0.113.10" } }), { SITE, ASSETS, SCRAPE });
const askedWhileLimited = asked.length + lookups - before;
results.push(await call("/data/status.json", "POST"));
results.push(await call("/data/status.json", "HEAD"));
results.push(await call("/health", "POST"));
const unbound = await call("/data/status.json", "GET", { ASSETS });
const live = await call("/data/live/now.json");
// Caching: a second read comes from the edge, not the bucket; If-None-Match with the ETag gets 304; the
// live panel's files are read from the bucket every time and never kept.
const caching = {};
for (const [name, path] of [["finished", "/data/bids/unit/bw01/2014-08.json"], ["current", `/data/day/nsw/${thisMonth}-01.json`],
                            ["index", "/data/status.json"], ["live", "/data/live/day/nsw/2026-12-19.json"]]) {
  const key = path.slice("/data/".length), n0 = asked.filter((k) => k === key).length;
  const first = await call(path), again = await call(path + "?bust=1");
  const fresh = await call(path, "GET", { SITE, ASSETS }, { "If-None-Match": first.etag });
  const weak = await call(path, "GET", { SITE, ASSETS }, { "If-None-Match": `"zz", W/${first.etag}` });
  const stale = await call(path, "GET", { SITE, ASSETS }, { "If-None-Match": '"old"' });
  const head = await call(path, "HEAD");
  caching[name] = { first: [first.status, first.cache, first.etag, first.body], again: [again.status, again.body],
    fresh: [fresh.status, fresh.body, fresh.cache, fresh.etag], weak: weak.status, stale: [stale.status, stale.body], head: [head.status, head.body],
    bucketReads: asked.filter((k) => k === key).length - n0, kept: edgeStore.has("https://nemdata.test" + path + "?edge=3-0"),
    edgeCache: (edgeStore.get("https://nemdata.test" + path + "?edge=3-0") || { headers: new Headers() }).headers.get("Cache-Control") };
}
process.stdout.write(JSON.stringify({ results, unbound, asked, passed, deep: dataKey("/data/" + "a/".repeat(7) + "b.json"),
  origins, limited, otherAddress: other.status, askedWhileLimited, live, caching, thisMonth }));
"""

SERVED = {"/data/status.json": "application/json; charset=utf-8",
          "/data/day/nsw/2026-11-30.json": "application/json; charset=utf-8",
          "/data/img/a.png": "image/png"}
REFUSED = ["/data/evil.html", "/data/x.svg", "/data/Status.json", "/data/a.b.json", "/data//status.json",
           "/data/%73tatus.json", "/data/status.json%00", "/data/.status.json", "/data/", "/data"]


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % (SITE / "src" / "index.js").as_uri()],
                             capture_output=True, text=True, timeout=60, check=True)
        cls.r = json.loads(out.stdout)
        cls.by = {(x["path"], x["method"]): x for x in cls.r["results"]}

    def test_health(self):
        h = self.by[("/health", "GET")]
        self.assertEqual(h["status"], 200)
        self.assertEqual(json.loads(h["body"]), {"ok": True, "site": "nemdata"})
        self.assertEqual(h["cache"], "no-store")
        self.assertEqual(self.by[("/health", "POST")]["status"], 405)

    def test_listed_files_served_with_fixed_types(self):
        for path, kind in SERVED.items():
            x = self.by[(path, "GET")]
            self.assertEqual((x["status"], x["type"]), (200, kind), path)
            self.assertEqual(x["nosniff"], "nosniff", path)
            self.assertEqual(x["csp"], "default-src 'none'; sandbox", path)
            self.assertTrue(x["robots"].startswith("noindex"), path)
            self.assertEqual(x["etag"], '"e1"', path)
            self.assertEqual(x["cache"], "public, max-age=300", path)

    def test_caching(self):
        c = self.r["caching"]
        # A finished month's file: five minutes in browsers, so a correction reaches them within five minutes; the
        # edge answers the second read and any query string; a matching ETag (strong, weak or in a list) gets 304.
        f = c["finished"]
        self.assertEqual(f["first"], [200, "public, max-age=300", '"e1"', '{"unit":1}'])
        self.assertEqual(f["again"], [200, '{"unit":1}'])
        self.assertEqual(f["fresh"], [304, "", "public, max-age=300", '"e1"'])
        self.assertEqual((f["weak"], f["stale"], f["head"]), (304, [200, '{"unit":1}'], [200, ""]))
        self.assertEqual(f["bucketReads"], 1, "read from the bucket once, then from the edge")
        self.assertTrue(f["kept"])
        self.assertEqual(f["edgeCache"], "public, max-age=3600", "an hour at the edge, keyed by the generation, so a rewrite shows at once")
        # This month's file and the indexes: 5 minutes, so the morning's rebuild shows quickly.
        for name in ("current", "index"):
            self.assertEqual(c[name]["first"][1], "public, max-age=300", name)
            self.assertEqual(c[name]["fresh"][0], 304, name)
            self.assertLessEqual(c[name]["bucketReads"], 1, name)  # the index was already at the edge from earlier reads
        # The live panel's files: never kept, read from the bucket every time.
        live = c["live"]
        self.assertEqual(live["first"][1], "no-store")
        self.assertFalse(live["kept"])
        self.assertEqual(live["bucketReads"], 6)

    def test_page_scripts_use_the_browser_cache(self):
        for js in sorted((PUBLIC / "assets").glob("*.js")):
            text = js.read_text(encoding="utf-8")
            self.assertNotIn('cache: "no-cache"', text, js.name)
            if js.name == "now.js":
                self.assertEqual(text.count('{ cache: "no-store" }'), 2, "the live panel's files are fetched fresh every time")

    def test_anything_else_refused_without_asking_the_bucket(self):
        for path in REFUSED:
            x = self.by[(path, "GET")]
            self.assertEqual((x["status"], x["type"]), (404, "text/plain; charset=utf-8"), path)
        ours = {k for k in self.r["asked"] if k.startswith("_collect/")}
        self.assertTrue(all(re.match(r"_collect/(day/\d{4}-\d\d-\d\d|present)\.json$", k) for k in ours), "the collectors' day files and their switch, for today's figures, and nothing else of theirs")
        self.assertEqual(sorted(set(self.r["asked"]) - ours), sorted(["bids/unit/bw01/2014-08.json", "day/nsw/2026-11-30.json", f"day/nsw/{self.r['thisMonth']}-01.json",
                                                              "generation.json", "img/a.png", "live/day/nsw/2026-12-19.json", "live/now.json", "live/status.json", "status.json"]),
                         "the listed files, and generation.json for the edge copies' key (kept a minute in memory)")
        self.assertIsNone(self.r["deep"], "no more than six folders deep")

    def test_dot_segments_leave_the_data_route(self):
        # A path with ".." (plain or encoded) resolves before the Worker sees it, so it falls to the
        # static files, never to the bucket.
        self.assertIn("/evil.html", self.r["passed"])
        self.assertNotIn("evil.html", self.r["asked"])

    def test_other_addresses_go_to_the_static_files(self):
        self.assertIn("/elsewhere", self.r["passed"])
        self.assertEqual(self.by[("/elsewhere", "GET")]["body"], "the 404 page")

    def test_methods(self):
        self.assertEqual(self.by[("/data/status.json", "POST")]["status"], 405)
        head = self.by[("/data/status.json", "HEAD")]
        self.assertEqual((head["status"], head["body"]), (200, ""))

    def test_no_bucket_yet_means_404(self):
        self.assertEqual(self.r["unbound"]["status"], 404)

    def test_any_site_may_read_the_files(self):
        # Open to other sites since launch (20 Dec 2026): the same header for every origin, so nothing varies by it.
        o = self.r["origins"]
        self.assertEqual({v["acao"] for v in o.values()}, {"*"})

    def test_live_figures_never_cached_and_old_ones_withheld(self):
        x = self.r["live"]
        self.assertEqual((x["status"], x["cache"]), (200, "no-store"))
        body = json.loads(x["body"])
        self.assertEqual(body["price_demand"], {"delayed": True, "last_good": "2020-01-01T00:05"}, "old figures become 'AEMO data delayed'")
        self.assertNotIn("50", json.dumps(body["price_demand"]))

    def test_rate_limit_slows_one_address(self):
        self.assertEqual([x["status"] for x in self.r["limited"]], [200, 200, 429])
        self.assertEqual(self.r["limited"][2]["retry"], "60")
        self.assertEqual(self.r["otherAddress"], 200, "another address isn't held up")
        self.assertEqual(self.r["askedWhileLimited"], 3, "the refused request never reaches the bucket")


if __name__ == "__main__":
    unittest.main()
