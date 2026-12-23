"""The runner of the MCP server's newer data files (scripts/display_more.py, scripts/display/more/)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import build, more  # noqa: E402
import display_more  # noqa: E402


class Bucket:
    def __init__(self):
        self.m = {}

    def list(self, prefix=""):
        return {k: len(v) for k, v in self.m.items() if k.startswith(prefix)}

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v


class More(unittest.TestCase):
    def test_a_module_writes_only_its_own_folder(self):
        with tempfile.TemporaryDirectory() as t:
            b = Bucket()
            ctx = more.Context([], (1, 3), t, t, None, more.Site(b, ("weather/",)))
            ctx.site.put("weather/sa/2026.json", {"a": None})
            self.assertEqual(json.loads(b.m["weather/sa/2026.json"]), {"a": None})
            for bad in ("price/sa/2026-01.json", "weather/wa/2026.json", "weather/../price/sa.json"):
                with self.assertRaises(SystemExit):
                    ctx.site.put(bad, {})
            self.assertEqual((ctx.site.get("weather/sa/2026.json"), ctx.site.get("weather/sa/2025.json")), ({"a": None}, None))
            self.assertEqual(ctx.mine(list("abcdefg")), ["b", "e"])

    def test_every_module_names_its_folders(self):
        import importlib
        for n in display_more.names():
            mod = importlib.import_module(f"display.more.{n}")
            self.assertIsInstance(mod.PREFIX, tuple, n)
            self.assertTrue(callable(mod.run), n)

    def test_the_workflow(self):
        y = (ROOT / ".github/workflows/display-more.yml").read_text(encoding="utf-8")
        live, dev = y.split("- name: Build for the live site")[1].split("- name: Build for the development site")
        self.assertNotIn("R2_SITE_WRITE", dev, "a development build never holds production's write key")
        self.assertIn("NEMDATA_TARGET: development", dev)
        self.assertNotIn("DEV", live)


if __name__ == "__main__":
    unittest.main()
