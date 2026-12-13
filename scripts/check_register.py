"""Check the assumptions register against CSIRO's input file and the published figures.

    python scripts/check_register.py                       # published figures only
    python scripts/check_register.py --gdx path/to/DataUpLoad2050.gdx

data/assumptions/sem-inputs.csv lists each SEM input with the value in DataUpLoad2050.gdx
(column `value`, in the file's own unit) and, where CSIRO publishes it, the published figure.

Two checks:
1. Published: where a row says `matches`, the published figure must equal the value (or the
   value as run, `as_run`, where SEM's code overrides the data) times `scale`, to the rounding
   of the published figure.
2. File (with --gdx): every `value` must equal what the .gdx holds, to 1e-9 relative. The .gdx is
   read with gdxdump (GAMS-dev/gdx, MIT; build it with scripts/build_gdx.sh), as the Pyomo port
   reads it. An element of `*` sums every record; `A|*` sums records whose first key is A.

Exit status 1 if any check fails.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "data" / "assumptions" / "sem-inputs.csv"
RANGES = ROOT / "data" / "assumptions" / "test-ranges.csv"
STATUSES = {"matches", "differs", "code overrides", "not published"}
NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")


def load(path: Path = INPUTS) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def published_check(row: dict) -> str | None:
    """None if there is nothing to compare, '' if it agrees, else the reason it does not."""
    pub, scale = row["published"].strip(), row["scale"].strip()
    if row["status"] not in ("matches", "code overrides") or not scale or not NUMBER.fullmatch(pub):
        return None
    base = float(row["as_run"]) if row["as_run"].strip() else float(row["value"])
    got = base * float(scale)
    decimals = len(pub.split(".")[1]) if "." in pub else 0
    if abs(got - float(pub)) <= 0.5 * 10 ** -decimals + 1e-9:
        return ""
    return f"published {pub} {row['published_unit']}, register gives {got:g}"


def element_value(data: dict, element: str) -> float:
    if element == "":
        return data.get(None, 0.0)  # gdxdump writes no record for a scalar that is 0
    if element == "*":
        return sum(data.values())
    if element.endswith("|*"):
        first = element[:-2]
        return sum(v for k, v in data.items() if isinstance(k, tuple) and k[0] == first)
    key = tuple(element.split("|")) if "|" in element else element
    return data.get(key, 0.0)


def gdx_check(rows: list[dict], gdx: Path) -> list[str]:
    sys.path.insert(0, str(ROOT / "models" / "pyomo"))
    from inputs import read_symbol  # noqa: E402  (gdxdump reader shared with the Pyomo port)

    cache: dict = {}
    errors = []
    for row in rows:
        name = row["symbol"]
        if name not in cache:
            cache[name] = read_symbol(gdx, name)
        got = element_value(cache[name], row["element"])
        want = float(row["value"])
        if abs(got - want) > 1e-9 * max(1.0, abs(want)):
            errors.append(f"{row['id']} {name}({row['element']}): .gdx holds {got!r}, register gives {want!r}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--gdx", type=Path, help="DataUpLoad2050.gdx from SEM version 5")
    args = ap.parse_args()
    rows = load()
    errors = []
    compared = 0
    for row in rows:
        if row["status"] not in STATUSES:
            errors.append(f"{row['id']}: unknown status {row['status']!r}")
        result = published_check(row)
        if result is not None:
            compared += 1
            if result:
                errors.append(f"{row['id']} {row['input']}: {result}")
    print(f"{len(rows)} inputs; {compared} compared with published figures")
    if args.gdx:
        errors += gdx_check(rows, args.gdx)
        print(f"{len(rows)} values compared with {args.gdx.name}")
    for e in errors:
        print("FAIL", e)
    print("all checks pass" if not errors else f"{len(errors)} failed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
