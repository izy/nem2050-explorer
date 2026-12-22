"""Power flows between states (nemdata/public/links.html): a limit in AEMO's records that no link could carry stays off the
chart and is said on the page, while an ordinary day is drawn as before. The real page, in headless Chrome, on made-up days."""
import functools
import html
import http.server
import json
import re
import shutil
import subprocess
import threading
import unittest
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "nemdata" / "public"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")
N = 288


def day(date, odd):
    d = {"link": "T-V-MNSP1", "from": "TAS1", "to": "VIC1", "date": date, "flow": [-478.0] * N, "export_limit": [594.0] * N,
         "import_limit": [-478.0] * N, "price_from": [50.0] * N, "price_to": [80.0] * N}
    for i in odd:
        d["export_limit"][i], d["import_limit"][i] = -478.0, 28818.72
    return d


FILES = {
    "/data/status.json": {"latest_day": "2025-01-12"},
    "/data/index.json": {"regions": {}, "links": {"t-v-mnsp1": {"from": "TAS1", "to": "VIC1", "first": "2009-07-01", "last": "2025-01-12", "missing": []}}},
    "/data/link/t-v-mnsp1/2025-01-10.json": day("2025-01-10", []),
    "/data/link/t-v-mnsp1/2025-01-11.json": day("2025-01-11", [0]),
    "/data/link/t-v-mnsp1/2025-01-12.json": day("2025-01-12", [0, 40, 41]),
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        body = FILES.get(self.path.split("?")[0])
        if body is None:
            return super().do_GET()
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


@unittest.skipUnless(CHROME, "needs Chrome")
class OddLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(PUBLIC)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pages = {d: cls.page(d) for d in ("2025-01-10", "2025-01-11", "2025-01-12")}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    @classmethod
    def page(cls, d):
        dom = subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-proxy-server", "--virtual-time-budget=10000",
                              "--dump-dom", f"http://127.0.0.1:{cls.server.server_address[1]}/links.html#t-v-mnsp1/{d}"],
                             capture_output=True, text=True, timeout=90).stdout
        ticks = [float(t.replace(",", "").replace("−", "-")) for t in re.findall(r'class="tick"[^>]*>([−\d,]+)<', dom)]
        note = re.search(r'<p class="datenote" id="oddnote"([^>]*)>(.*?)</p>', dom, re.S)
        rows = html.unescape(re.sub(r"<[^>]+>", " ", re.search(r'id="link-rows">(.*?)</tbody>', dom, re.S)[1]))
        return {"ticks": ticks, "hidden": "hidden" in note[1], "note": html.unescape(note[2]), "rows": rows, "csv": dom}

    def test_an_ordinary_day_says_nothing(self):
        p = self.pages["2025-01-10"]
        self.assertTrue(p["hidden"])
        self.assertIn("594 MW", p["rows"])

    def test_an_unbelievable_limit_never_stretches_the_chart(self):
        for d in ("2025-01-11", "2025-01-12"):
            self.assertLessEqual(max(map(abs, self.pages[d]["ticks"])), 1000, d)
            self.assertEqual(self.pages[d]["ticks"], self.pages["2025-01-10"]["ticks"], "the same scale as an ordinary day")

    def test_the_page_says_so(self):
        one, three = self.pages["2025-01-11"], self.pages["2025-01-12"]
        self.assertFalse(one["hidden"])
        self.assertIn("a limit of 28,819 MW for the 5 minutes to 12:05 am", one["note"])
        self.assertIn("The files keep AEMO's figure.", one["note"])
        self.assertIn("up to 28,819 MW in 3 of this day's 5-minute intervals", three["note"])
        self.assertIn("isn't believable", one["rows"], "the interval's own row says so too (the page opens on the first largest flow)")


if __name__ == "__main__":
    unittest.main()
