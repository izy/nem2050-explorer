"""The data site's Corrections list, from launch on: nemdata/public/corrections.html written from data/display/corrections.json.

    python3 -I scripts/display/corrections.py           # writes the page's list
    python3 -I scripts/display/corrections.py --check   # says whether the page is up to date
"""
from __future__ import annotations

import html
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "display" / "corrections.json"
PAGE = ROOT / "nemdata" / "public" / "corrections.html"
START, END = "<!-- corrections: written by scripts/display/corrections.py; edit data/display/corrections.json -->", "<!-- /corrections -->"
LEAD = "Fixes to published figures since launch on 24 December 2026, newest first."


def render(items: list[dict]) -> str:
    e = html.escape
    rows = []
    for c in sorted(items, key=lambda c: c["date"], reverse=True):
        d = date.fromisoformat(c["date"])
        rows.append(f'        <tr><th scope="row">{d.day} {d.strftime("%B %Y")}</th><td>{e(c["page"])}</td><td>{e(c["what"])}'
                    f'<br><span class="muted">Why: {e(c["why"])}</span></td></tr>')
    lead = f'    <p class="lead">{LEAD}{"" if rows else " None so far."}</p>\n'
    if not rows:
        return f"{START}\n{lead}{END}"
    body = "\n".join(rows)
    return (f"{START}\n{lead}    <div class=\"tablewrap\">\n    <table class=\"pointtable corrtable\">\n"
            "      <thead><tr><th scope=\"col\">Date</th><th scope=\"col\">Page</th><th scope=\"col\">What changed</th></tr></thead>\n"
            f"      <tbody>\n{body}\n      </tbody>\n    </table>\n    </div>\n{END}")


def main(argv: list[str]) -> int:
    items = json.loads(SOURCE.read_text(encoding="utf-8"))["corrections"]
    for c in items:
        date.fromisoformat(c["date"])
        assert all(c.get(k) for k in ("page", "what", "why")), c
    text = PAGE.read_text(encoding="utf-8")
    a, b = text.index(START), text.index(END) + len(END)
    new = text[:a] + render(items) + text[b:]
    if "--check" in argv:
        print("up to date: nothing to change" if new == text else "out of date: run scripts/display/corrections.py")
        return 0 if new == text else 1
    PAGE.write_text(new, encoding="utf-8")
    print(f"written: {PAGE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
