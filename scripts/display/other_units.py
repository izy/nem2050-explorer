#!/usr/bin/env python3
"""Writes data/display/other-units.csv: the units whose registered energy source doesn't put them in one of the site's
fuel groups, with the group and words AEMO's NEM Registration and Exemption List gives them (the copy saved
17 Dec 2026, the same copy behind gas-technology.csv), and AEMO's GENUNITS energy source for units no longer on it.

  - Batteries: the 23 charging ("L") units are the old load halves of batteries now registered as one bidirectional
    unit with Battery Storage as its fuel; each goes with its battery (same station).
  - Pumped hydro: KIDSPHL1 and 2 pump for KIDSPHG1 (Hydro, Pump Storage); SNOWYP is listed as Hydro; SHPUMP is a
    load with no fuel listed, so it takes its station's (Shoalhaven, hydro).
  - Bioenergy: generating units listed as "Renewable/ Biomass / Waste" (bagasse, landfill gas, sewage gas and biogas),
    and Tully Sugar Mill (bagasse and diesel); units no longer listed by their GENUNITS source.
  - Demand response: the list's "Wholesale Demand Response Units" sheet.
  - Liquid fuel: diesel or kerosene from the list for units still registered; GENUNITS for retired ones.
  - Redbank: only in the Ceasing Registration sheet, with no fuel; GENUNITS gives "Other solid fossil fuels".
  - Bell Bay (units 1 and 2): only in the Ceasing Registration sheet (closed 2009), with no fuel, and none in
    GENUNITS: "closed; fuel not recorded by AEMO".
Waste coal mine gas is listed as fossil and stays in gas (build.FUEL_OVERRIDE, gas-technology.csv).

    python3 scripts/display/other_units.py --list NEM_Registration_and_Exemption_List.xlsx \
        --genunits genunits.csv [--out data/display/other-units.csv]

genunits.csv: DUID and sources (each unit's GENUNITS CO2E_ENERGY_SOURCE through DUALLOC), from the private store.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIST_DATE = "2026-12-17"
# The charging halves and the battery each now belongs to (same station in AEMO's registration records).
CHARGING = {"ADPBA1L": "ADPBA1", "BALBL1": "BALB1", "BBATRYL1": "BBATTERY1", "BOWWBA1L": "BOWWBA1", "BULBESL1": "BULBES1",
            "CAPBES1L": "CAPBES1", "CBWWBA1L": "CBWWBA1", "CHBESSL1": "CHBESS1", "DALNTHL1": "DALNTH1", "DPNTBL1": "DPNTB1",
            "GANNBL1": "GANNB1", "HBESSL1": "HBESS1", "HPRL1": "HPR1", "HVWWBA1L": "HVWWBA1", "LBBL1": "LBB1", "PIBESSL1": "PIBESS1",
            "QBYNBL1": "QBYNB1", "RESS1L": "RESS1", "RIVNBL2": "RIVNB2", "TB2BL1": "TB2B1", "VBBL1": "VBB1", "WALGRVL1": "WALGRV1",
            "WDBESSL1": "WDBESS1 and WDBESS2"}
PUMPED = {"KIDSPHL1": ("pumping for KIDSPHG1 (Hydro, Pump Storage)", "list: KIDSPHG1"),
          "KIDSPHL2": ("pumping for KIDSPHG1 (Hydro, Pump Storage)", "list: KIDSPHG1"),
          "SNOWYP": ("pumping (listed as Hydro)", "list"),
          "SHPUMP": ("pumps at Shoalhaven (no fuel listed; its station is hydro)", "list: station")}
BIO_WORDS = {"landfill methane / landfill gas": "landfill gas", "bagasse": "bagasse", "sewerage / waste water": "sewage gas",
             "biogas - sludge": "biogas", "bagasse and diesel": "bagasse and diesel"}
GENUNITS_BIO = {"landfill biogas methane": "landfill gas", "bagasse": "bagasse", "biomass and industrial materials": "biomass",
                "primary solid biomass fuels": "biomass", "other biofuels": "biofuel"}
GENUNITS_LIQUID = {"diesel oil": "diesel", "kerosene - non aviation": "kerosene"}
CLOSED = {"REDBANK1": None, "BELLBAY1": "closed; fuel not recorded by AEMO", "BELLBAY2": "closed; fuel not recorded by AEMO"}


def read_list(path: str):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    rows = list(wb["PU and Scheduled Loads"].iter_rows(values_only=True))
    pu = {}
    for r in rows[1:]:
        row = dict(zip(rows[0], r))
        if row.get("DUID") and row["DUID"] != "-":
            pu[str(row["DUID"]).strip()] = row
    wr = list(wb["Wholesale Demand Response Units"].iter_rows(values_only=True))
    wdr = {str(r[3]).strip(): dict(zip(wr[0], r)) for r in wr[1:] if r and r[3]}
    return pu, wdr


def classify(pu: dict, wdr: dict, genunits: dict) -> list[dict]:
    out = []
    add = lambda duid, group, detail, source, aemo_fuel="": out.append(  # noqa: E731
        {"duid": duid, "group": group, "detail": detail, "source": source, "aemo_fuel": aemo_fuel, "list_date": LIST_DATE})
    for l, b in CHARGING.items():
        first = b.split(" and ")[0]
        fuel = (pu.get(first) or {}).get("Fuel Source - Primary") or ""
        assert str(fuel).strip() == "Battery Storage", (l, b, fuel)
        add(l, "battery", f"charging half of {b}, now one unit", f"list: {first}", "Battery Storage")
    for u, (detail, source) in PUMPED.items():
        add(u, "hydro", detail, source, str((pu.get(u) or {}).get("Fuel Source - Primary") or "").strip())
    for u, row in sorted(pu.items()):
        fp, fd = str(row.get("Fuel Source - Primary") or "").strip(), str(row.get("Fuel Source - Descriptor") or "").strip()
        gen = str(row.get("Dispatch Type") or "").startswith("Generat")
        if fp.startswith("Renewable/ Biomass") and gen:
            add(u, "other", f"bioenergy ({BIO_WORDS.get(fd.lower(), fd.lower())})", "list", f"{fp} / {fd}")
        elif fp == "Fossil" and fd in ("Diesel", "Kerosene") and gen:
            add(u, "other", f"liquid fuel ({fd.lower()})", "list", f"{fp} / {fd}")
    for u, row in sorted(wdr.items()):
        add(u, "other", "demand response", "list: Wholesale Demand Response Units", "")
    listed = {r["duid"] for r in out}
    for u, src in sorted(genunits.items()):
        if u in listed or u in pu or u in CLOSED:
            continue
        s = src.lower()
        if s in GENUNITS_BIO:
            add(u, "other", f"bioenergy ({GENUNITS_BIO[s]}); no longer listed", "GENUNITS", src)
        elif s in GENUNITS_LIQUID:
            add(u, "other", f"liquid fuel ({GENUNITS_LIQUID[s]}); no longer listed", "GENUNITS", src)
    for u, words in CLOSED.items():
        src = genunits.get(u, "")
        if words is None:
            assert src.lower() == "other solid fossil fuels", (u, src)
            add(u, "other", "other solid fossil fuels (closed 2015)", "GENUNITS; Ceasing Registration sheet", src)
        else:
            add(u, "other", words, "Ceasing Registration sheet (closed 2009)", src)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--genunits", required=True)
    ap.add_argument("--out", default=str(ROOT / "data" / "display" / "other-units.csv"))
    a = ap.parse_args(argv)
    pu, wdr = read_list(a.list)
    genunits = {}
    for r in csv.DictReader(open(a.genunits, encoding="utf-8")):
        srcs = [s.strip() for s in (r.get("sources") or "").split(";") if s.strip()]
        if len(srcs) == 1:
            genunits[r["DUID"]] = srcs[0]
    rows = classify(pu, wdr, genunits)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write("# Units outside the site's main fuel groups, with the group and words AEMO's NEM Registration and Exemption List gives them\n"
                "# (the copy dated 17 Dec 2026 on AEMO's registration page), or AEMO's GENUNITS energy source for units no longer listed.\n"
                "# Source: AEMO, used under AEMO's copyright permission. Written by scripts/display/other_units.py; used by scripts/display/build.py.\n")
        w = csv.DictWriter(f, fieldnames=["duid", "group", "detail", "source", "aemo_fuel", "list_date"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} units written to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
