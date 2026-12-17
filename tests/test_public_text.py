"""This repository is public: its files say what changed and why, and name no one.

The check compares every word in every tracked text file against SHA-256 fingerprints of the words
kept out, so the words themselves never appear here. A few files are held for a later sweep (they
are read by runs in progress); once they are swept, HELD shrinks to nothing.

Run with: python3 -m unittest tests.test_public_text
"""
import hashlib
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# SHA-256 of each lower-case word kept out of the repository's files.
KEPT_OUT = {"1fd6227a465211891ddf2da7cd8b8f143097d5ebefa804e65afe3724ee127a20"}

# Held for a later sweep: run inputs and results read by runs in progress, and the model code
# (a change there changes the model version a batch records).
HELD = ("data/assumptions/test-scenarios.json", "data/sweeps/sweep-1.json", "data/sliders/pilot-1.json",
        "data/results/", "data/trials/", "models/")


def tracked_files() -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        return [f for f in out.decode().split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        return [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def fingerprints(text: str) -> set[str]:
    return {hashlib.sha256(w.encode()).hexdigest() for w in set(re.findall(r"[a-z]+", text.lower()))}


class PublicText(unittest.TestCase):
    def test_no_file_names_anyone(self):
        found = []
        for f in tracked_files():
            if f.startswith(HELD) or f == "tests/test_public_text.py":
                continue
            try:
                text = (ROOT / f).read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
                continue
            if fingerprints(text) & KEPT_OUT:
                found.append(f)
        self.assertEqual(found, [], "files that name someone: rewrite to say what the rule is, not who set it")

    def test_fingerprints_catch_a_word_in_any_case(self):
        # A made-up word stands in for the kept-out ones: found whatever its case or punctuation.
        made_up = {hashlib.sha256(b"zorblat").hexdigest()}
        self.assertTrue(fingerprints("a note (Zorblat, some day)") & made_up)
        self.assertFalse(fingerprints("a note (the rule, some day)") & made_up)


if __name__ == "__main__":
    unittest.main()
