#!/usr/bin/env python3
"""Whether display-more may run the dev branch's code against the live site's files.

    python3 -I scripts/display_guard.py MODULE DEV_CHECKOUT

Run from main's checkout. The live site's files are written by main's code. The one exception is a new kind of file, built
before its tool is released: a module main doesn't have yet, writing only to top folders that main's daily build knows
(SITE_KEYS in build.py: it stops at files it doesn't know, and the steps after it are skipped) and that nothing on main reads
or lists, so no live page or tool can be using them. Anything else belongs on the development site until it is on main. Exits 1
with the reason when it may not.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def prefixes(source: str) -> tuple[str, ...]:
    """A module's PREFIX, read without running it."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PREFIX" for t in node.targets):
            try:
                got = ast.literal_eval(node.value)
            except ValueError:
                return ()
            return got if isinstance(got, tuple) and all(isinstance(p, str) for p in got) else ()
    return ()


def refusal(module: str, dev: Path, main: Path = HERE) -> str | None:
    """Why the dev branch's module may not write the live site's files, or None if it may."""
    if module == "daily" or not re.fullmatch(r"[a-z_]{1,40}", module):
        return "only one named module may run from dev on the live files; build it with target dev"
    if (main / f"scripts/display/more/{module}.py").exists():
        return f"{module} is on main: run it with ref main"
    theirs = dev / f"scripts/display/more/{module}.py"
    if not theirs.is_file():
        return f"dev has no module {module}"
    folders = prefixes(theirs.read_text(encoding="utf-8"))
    if not folders:
        return f"{module} doesn't say plainly which folders it writes (PREFIX); build it with target dev"
    known = (main / "scripts/display/build.py").read_text(encoding="utf-8")
    listed = (main / "scripts/display/catalogue.py").read_text(encoding="utf-8")
    code = [p for d, end in (("nemdata/src", "*.js"), ("scripts/display", "*.py")) for p in sorted((main / d).rglob(end)) if p.name not in ("build.py", "catalogue.py")]
    for p in folders:
        top = p.split("/")[0]
        if not re.fullmatch(r"[a-z][a-z0-9-]*", top) or not p.endswith("/"):
            return f"{p!r} isn't a folder"
        named = re.compile(rf"(?<![a-z0-9/-]){re.escape(top)}/")
        user = next((f for f in code if named.search(f.read_text(encoding="utf-8"))), None)
        if user or re.search(rf'"/data/{re.escape(top)}/[^\n]*(?:\n[^\n]*)?, True\),', listed) or named.search(known.replace(f"|{top}/", "|")):
            return f"the live site already has a folder {top}/; build it with target dev"
        if f"|{top}/" not in known:
            return f"main's daily build would stop at {top}/, which it doesn't know: first release the folder in SITE_KEYS (build.py) and the catalogue, unlisted"
    return None


def main(argv=None) -> int:
    module, dev = (argv or sys.argv[1:])
    why = refusal(module, Path(dev))
    print(f"::error::{why}" if why else f"{module}: a new folder, so dev's code may write it", flush=True)
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main())
