"""Data for developers (scripts/display/catalogue.py and nemdata/public/developers.html): every kind of file the
build may publish has an entry, every entry is a file the build may publish, and the page matches the list."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import build, catalogue  # noqa: E402


def alternatives(pattern: str) -> list[str]:
    """The top-level alternatives of SITE_KEYS's ^(?:a|b|...)$."""
    body = pattern[len("^(?:"):-len(")$")]
    out, depth, cur = [], 0, ""
    for i, ch in enumerate(body):
        if ch == "(" and body[i - 1:i] != "\\":
            depth += 1
        elif ch == ")" and body[i - 1:i] != "\\":
            depth -= 1
        if ch == "|" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + [cur]


class Catalogue(unittest.TestCase):
    def test_every_kind_of_file_has_an_entry(self):
        examples = [e.removeprefix("/data/") for _g, _a, e, *_ in catalogue.FILES]
        alts = alternatives(build.SITE_KEYS.pattern)
        self.assertGreater(len(alts), 20)
        for alt in alts:
            rx = re.compile(f"^(?:{alt})$")
            missing = [x for x in re.findall(r"(?:live/\(\?:)([a-z|]+)\)", alt)]  # live/(?:now|status|units|off)
            if missing:
                for name in missing[0].split("|"):
                    self.assertIn(f"live/{name}.json", examples, f"live/{name}.json needs an entry")
            self.assertTrue(any(rx.match(x) for x in examples if x != "version.json") or alt.startswith(r"version"), f"no entry for {alt}")

    def test_every_entry_is_a_file_the_build_may_publish(self):
        for _g, a, e, *_ in catalogue.FILES:
            self.assertRegex(e.removeprefix("/data/"), build.SITE_KEYS, a)

    def test_the_page_matches_the_list(self):
        run = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/display/catalogue.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout)

    def test_version_file(self):
        doc = catalogue.version_doc()
        self.assertEqual(doc["version"], catalogue.CHANGELOG[-1][1])
        self.assertRegex("version.json", build.SITE_KEYS)
        self.assertNotIn("/data/ask/index.json", [f["address"] for f in doc["files"]], "held files aren't listed as published")


if __name__ == "__main__":
    unittest.main()


class Corrections(unittest.TestCase):
    def test_the_corrections_page_matches_its_list(self):
        run = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/display/corrections.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
