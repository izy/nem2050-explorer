#!/usr/bin/env python3
"""Turns two workbooks AEMO publishes about every three months into data/aemo/projects.json, the small extract the data
site's list of expected closures and new projects is built from (scripts/display/more/projects.py).

    pip install openpyxl     # only for this script, so it isn't in requirements.txt
    python3 scripts/aemo_projects.py generation-information.xlsx closure-years.xlsx > data/aemo/projects.json

Run by hand. AEMO's website turns away automatic downloads, so save the newest two workbooks from a browser first: "NEM
Generation Information" and "Generating Unit Expected Closure Year", both on AEMO's Generation Information page. The
workbooks themselves aren't kept in this repository. Afterwards run the display-more workflow with the module `projects`.

One row a generating unit, in AEMO's words and with AEMO's figures. Kept: state, site, unit, unit code (DUID), technology
and fuel, dispatch type, capacity (nameplate, MW AC), storage (MWh), the site's maximum capacity, status, full commercial
use date, expected closure year, closure date and owner. Left out: survey numbers, custodians, contacts, company numbers and
the seasonal capacities. Codes for "&" and the like are turned back into the character, and stray spaces are dropped.

The two workbooks cover the same units. NEM Generation Information is used wherever it gives a figure; the closure workbook
fills its blanks (it leaves the closure year blank where the owner has given AEMO a closure date). Where both give a
figure and they differ, the first is used and the difference is listed under `differences`. Totals are checked against the
first workbook's own Summary sheet, and the script stops if they differ.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import sys

REGIONS = {"NSW1": "nsw", "QLD1": "qld", "SA1": "sa", "TAS1": "tas", "VIC1": "vic"}
# Our name for each column, and the workbook's.
COLUMNS = {"region": "Region", "station": "Site Name", "unit": "Unit Name", "duid": "DUID", "technology": "Technology Type",
           "technology_detail": "Technology Detail", "turbine_fuel": "Gas Turbine Fuel Type", "dispatch_type": "Dispatch Type",
           "mw": "Agg Nameplate Capacity (MW AC)", "mwh": "Agg Nameplate Storage Capacity (MWh)", "site_max_mw": "Max Site Capacity (AC)",
           "status": "Commitment Status", "full_use_date": "Full Commercial Use Date", "closure_year": "Expected Closure Year",
           "closure_date": "Closure Date", "owner": "Site Owner"}
SHARED = ("duid", "status", "closure_year", "closure_date")   # columns both workbooks give
KEY = "Gen Info Unit ID"   # joins the two workbooks; not kept
COMPANY_NUMBER = re.compile(r"\s*[(\[]?\b(?:ACN|ABN)\b:?\s*\d[\d ]*\d[)\]]?")


def clean(v):
    """A cell as it is kept: text tidied, dates as YYYY-MM-DD, whole numbers whole, blanks null."""
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float):
        v = round(v, 4)
        return int(v) if v == int(v) else v
    if isinstance(v, str):
        while html.unescape(v) != v:   # some are encoded several times over
            v = html.unescape(v)
        return re.sub(r"\s+", " ", v).strip() or None
    return v


def table(sheet, first: str) -> list[dict]:
    """A sheet's rows by column name, its header being the first row that begins with `first`."""
    rows = sheet.iter_rows(values_only=True)
    head = next((r for r in rows if r and r[0] == first), None)
    if head is None:
        raise SystemExit(f"{sheet.title}: no header row beginning with {first!r}: has AEMO changed the layout?")
    return [dict(zip(head, r)) for r in rows if any(c is not None for c in r)]


def need(rows: list[dict], names, where: str) -> None:
    missing = [n for n in names if not rows or n not in rows[0]]
    if missing:
        raise SystemExit(f"{where}: no column {', '.join(missing)}: has AEMO changed the layout?")


def extract(gen: list[dict], closures: list[dict], gen_published: str, closures_published: str) -> dict:
    need(gen, [KEY, *COLUMNS.values()], "Generator Information")
    need(closures, [KEY, *(COLUMNS[c] for c in SHARED)], "Expected Closure Year")
    other = {r[KEY]: r for r in closures}
    strangers = set(other) - {r[KEY] for r in gen}
    if strangers:
        raise SystemExit(f"{len(strangers)} units are only in the closure workbook: are the two from the same quarter?")
    units, differences = [], []
    for r in gen:
        u = {k: clean(r[c]) for k, c in COLUMNS.items()}
        u["region"], u["unit"] = REGIONS[u["region"]], str(u["unit"])
        u["owner"] = COMPANY_NUMBER.sub("", u["owner"] or "").strip() or None
        for k in SHARED:
            v = clean(other[r[KEY]][COLUMNS[k]]) if r[KEY] in other else None
            if u[k] is None:
                u[k] = v
            elif v is not None and v != u[k]:
                differences.append({"region": u["region"], "station": u["station"], "unit": u["unit"], "figure": k,
                                    "generation_information": u[k], "closure_list": v})
        units.append([u[k] for k in COLUMNS])
    order = [str(x) for x in COLUMNS]
    units.sort(key=lambda x: [str(x[order.index(k)] or "").lower() for k in ("region", "station", "unit", "technology", "duid")])
    differences.sort(key=lambda d: (d["region"], d["station"], d["unit"], d["figure"]))
    return {"source": "AEMO: NEM Generation Information, and Generating Unit Expected Closure Year",
            "credit": "© Australian Energy Market Operator (AEMO), used under AEMO's copyright permission. Not reviewed or endorsed by AEMO.",
            "published": {"generation_information": gen_published, "closure_list": closures_published},
            "columns": order, "differences": differences, "units": units}


def check(summary: list[tuple], doc: dict) -> int:
    """The extract's MW by status and technology against AEMO's own Summary sheet, which leaves out non-scheduled units.
    Returns how many figures were compared; stops if one is out by 1 MW or more."""
    at = {c: i for i, c in enumerate(doc["columns"])}
    rows = iter(summary)
    head = next((r for r in rows if "Commitment Status" in r), None)
    if head is None:
        raise SystemExit("Summary: no table headed Commitment Status: has AEMO changed the layout?")
    first, compared = head.index("Commitment Status"), 0
    for r in rows:
        if r[first] not in {u[at["status"]] for u in doc["units"]}:
            continue
        for tech, theirs in zip(head[first + 1:], r[first + 1:]):
            if tech is None or tech == "Total" or theirs is None:
                continue
            ours = sum(u[at["mw"]] or 0 for u in doc["units"] if u[at["status"]] == r[first] and u[at["technology"]] == tech and u[at["dispatch_type"]] != "Non-scheduled")
            if abs(ours - theirs) >= 1:
                raise SystemExit(f"{r[first]}, {tech}: {ours:.1f} MW here, {theirs:.1f} MW in AEMO's Summary sheet (is it set to NEM and operational generators?)")
            compared += 1
    return compared


def text(doc: dict) -> str:
    """The extract with a line for each unit, so a new quarter's changes are easy to read."""
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    head = "".join(f"{dump(k)}:{dump(v)},\n" for k, v in doc.items() if k != "units")
    return "{" + head + '"units":[\n' + ",\n".join(dump(u) for u in doc["units"]) + "\n]}\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit("usage: aemo_projects.py generation-information.xlsx closure-years.xlsx")
    import openpyxl
    g, c = (openpyxl.load_workbook(p, data_only=True, read_only=True) for p in argv)
    gen, closures = table(g["Generator Information"], "AEMO Survey ID"), table(c["Expected Closure Year"], "Region")
    # The first workbook gives its publication date only in its list of changes, the second on every row.
    published = max(r["Publication Date"] for r in table(g["Change Log"], "Publication Date") if r["Publication Date"])
    doc = extract(gen, closures, clean(published), clean(max(r["Publication Date"] for r in closures)))
    print(f"{check(list(g['Summary'].iter_rows(values_only=True)), doc)} figures agree with AEMO's Summary sheet", file=sys.stderr)
    sys.stdout.write(text(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
