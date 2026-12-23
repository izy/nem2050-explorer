"""Which generating units are expected to close and when, and which new projects are committed, under way or proposed:
projects/nem.json, for the MCP server's projects_and_closures.

AEMO's two lists come from workbooks saved by hand about every three months; scripts/aemo_projects.py turns them into the
extract read here, data/aemo/projects.json, and says how. This adds the site's fuel names and checks that every technology
and status is one the tool knows, so a new word of AEMO's stops the build instead of dropping out of the totals.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

PREFIX = ("projects/",)
EXTRACT = Path(__file__).resolve().parents[3] / "data" / "aemo" / "projects.json"
FUEL = {"Coal": "coal", "Gas Turbine": "gas", "Hydro": "hydro", "Wind": "wind", "Solar PV": "solar", "Battery Storage": "battery", "Other": "other"}
STATUSES = ("In Service", "Announced Withdrawal", "Withdrawn", "In Commissioning", "Committed", "Committed*", "Anticipated", "Publicly Announced")
WORDS = ("What owners and developers have told AEMO, as AEMO lists it. AEMO can't guarantee it's accurate or complete, and plans change. "
         "Not reviewed or endorsed by AEMO.")


def build_file(extract: dict, built_at: str) -> dict:
    col = {c: i for i, c in enumerate(extract["columns"])}
    units, seen = [], set()
    for u in extract["units"]:
        fuel, status = FUEL.get(u[col["technology"]]), u[col["status"]]
        if fuel is None or status not in STATUSES:
            raise SystemExit(f"a technology or status the tool doesn't know: {u[col['technology']]!r}, {status!r}")
        key = tuple(u[col[c]] for c in ("region", "station", "unit", "technology", "duid"))
        if key in seen:
            raise SystemExit(f"listed twice: {key}")
        seen.add(key)
        units.append([fuel, *u])
    if not units:
        raise SystemExit("no units in the extract")
    return {"source": extract["source"], "words": WORDS, "credit": extract["credit"], "published": extract["published"], "built_at": built_at,
            "columns": ["fuel", *extract["columns"]], "differences": extract["differences"], "units": units}


def run(ctx) -> str:
    doc = build_file(json.loads(EXTRACT.read_text(encoding="utf-8")), datetime.now(timezone.utc).isoformat(timespec="seconds"))
    ctx.site.put("projects/nem.json", doc)
    return f"{len(doc['units'])} units, from AEMO's lists of {doc['published']['generation_information']}"
