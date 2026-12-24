"""One-off: how many energy offers AEMO's own monthly file holds for each trading day. One file, one request, nothing stored."""
import csv
import io
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import nemweb  # noqa: E402

folder, name = sys.argv[1], sys.argv[2].replace("~", "%23")
try:
    data = nemweb.get(nemweb.HOST + folder + name, tries=1)
except nemweb.Refused as e:
    print(f"REFUSED {e.code}: stopping")
    raise SystemExit(3)
print(f"{len(data)} bytes")
days, cols = Counter(), []
with zipfile.ZipFile(io.BytesIO(data)) as z:
    for n in z.namelist():
        with z.open(n) as fh:
            for row in csv.reader(io.TextIOWrapper(fh, "utf-8", "replace")):
                if row and row[0] == "I":
                    cols = row
                elif row and row[0] == "D" and cols:
                    r = dict(zip(cols, row))
                    if r.get("BIDTYPE", "").strip() == "ENERGY":
                        days[r["SETTLEMENTDATE"][:10]] += 1
print(f"{len(days)} trading days")
for d in sorted(days):
    print(f"day {d} {days[d]}")
