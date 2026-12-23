"""Look inside NEMWEB report folders without storing anything: for each folder, how many files it holds
and their date range, and for the newest file matching a pattern, every table in it (AEMO's report,
sub-type and version, its columns, row count and time span). Polite: the project's User-Agent, 2 s
between requests, and the first refusal stops it. By hand, to choose a source before building on it.

    python3 -I scripts/aemo_peek.py Reports/Current/Daily_Reports/ '^PUBLIC_DAILY_' ...
"""
import csv
import io
import re
import sys
import time
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import nemweb  # noqa: E402


def tables_in(data: bytes, name: str) -> dict:
    out = {}

    def read_csv(text: str):
        cols = {}
        for row in csv.reader(io.StringIO(text)):
            if not row:
                continue
            if row[0] == "I":
                key = tuple(row[1:4])
                cols[key] = row[4:]
                out.setdefault(key, {"columns": row[4:], "rows": 0, "first": None, "last": None})
            elif row[0] == "D":
                key = tuple(row[1:4])
                t = out.setdefault(key, {"columns": cols.get(key, []), "rows": 0, "first": None, "last": None})
                t["rows"] += 1
                c = t["columns"]
                for timecol in ("SETTLEMENTDATE", "INTERVAL_DATETIME", "RUN_DATETIME"):
                    if timecol in c and len(row) > 4 + c.index(timecol):
                        v = row[4 + c.index(timecol)]
                        t["first"] = min(t["first"] or v, v)
                        t["last"] = max(t["last"] or v, v)
                        break

    def walk(blob: bytes, label: str):
        if blob[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                for n in z.namelist():
                    walk(z.read(n), n)
        else:
            read_csv(blob.decode("utf-8", "replace"))
    walk(data, name)
    return out


def main(argv) -> int:
    pairs = list(zip(argv[0::2], argv[1::2]))
    for folder, pattern in pairs:
        time.sleep(2)
        try:
            listing = [f for f in nemweb.list_folder(nemweb.HOST + folder, nemweb.get) if f.size is not None]
        except nemweb.Refused as e:
            print(f"REFUSED {e.code} {e.url}: stopping")
            return 3
        match = [f for f in listing if re.search(pattern, f.name)]
        print(f"\n== {folder}: {len(listing)} files, {len(match)} matching {pattern!r}")
        if match:
            print(f"   oldest {match[0].name} ({match[0].when}), newest {match[-1].name} ({match[-1].when}), "
                  f"newest {match[-1].size} bytes")
        if pattern.startswith("^PUBLIC_DISPATCH") and match:   # when each interval's file was posted, against the time in its name
            lags = Counter()
            for f in match:
                stamp = re.search(r"_(\d{12})_", f.name)
                if stamp:
                    lags[round((f.when - datetime.strptime(stamp.group(1), "%Y%m%d%H%M")).total_seconds() / 60)] += 1
            for i in range(0, len(match), 12):   # every file: the time in its name, AEMO's number for it, when it was posted
                print("   F " + " ".join(f"{f.name.split('_')[-2]}/{f.name.split('_')[-1].split('.')[0].lstrip('0')}/{f.when:%d%H%M}" for f in match[i:i + 12]))
            print("   posted, minutes after the time in the name:", ", ".join(f"{m:+d}: {n}" for m, n in sorted(lags.items())))
        if pattern.startswith("^PUBLIC_DISPATCH") or not match:
            continue  # listing only for the per-interval folders
        newest = sorted(match, key=lambda f: (f.when, f.name))[-1]
        time.sleep(2)
        try:
            data = nemweb.get(newest.url)
        except nemweb.Refused as e:
            print(f"REFUSED {e.code} {e.url}: stopping")
            return 3
        for (rep, sub, ver), t in sorted(tables_in(data, newest.name).items()):
            print(f"   {rep},{sub},{ver}: {t['rows']} rows, {t['first']} to {t['last']}")
            print(f"      columns: {','.join(t['columns'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
