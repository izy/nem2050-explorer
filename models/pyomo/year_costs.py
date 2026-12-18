"""CSIRO's year-dependent costs for a year other than 2050 (test C19's 2035 step).

SEM's data (ParameterData2050.xlsx) give capital, storage and transmission costs, fuel prices and
the inverter-based remediation cost for every year from 2024 or 2025 to 2055. LoadData2050.gms
reads them all and keeps the 2050 column (lines 450-487):

    ElecConvCapCost(GenTech)        = ElecConvCapCost_int(GenTech,'2050') * 1000
    ElecStoCapCost(ElecStoTech)     = ElecStoCapCost_int(ElecStoTech,'2050') * 1000
    TxCapCost(Region,Region_al)     = 0.5 * TxCapCost_int(Region,Region_al,'2050')
    FuelPrice(FuelGenTech)          = FuelPrice_int(FuelGenTech,'2050')
    IBRRemediationCost(VREGenTech)  = IBRRemediationCostVRE_int('2050') * 1000

costs(workbook, year) does the same for any year. check() rebuilds 2050 and compares it with
DataUpLoad2050.gdx, so a year taken this way is taken exactly as CSIRO takes 2050.

Source: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas
(2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04,
CC BY 4.0.
"""
from __future__ import annotations

from pathlib import Path

# (sheet, top-left, bottom-right, row dimensions) as LoadData2050.gms reads them.
RANGES = {
    "ElecConvCapCost": ("GenCapitalCost-GloNZEpost2050", "D5", "AJ27", 1),
    "ElecStoCapCost": ("StoCapitalCost-GloNZEpost2050", "C7", "AI13", 1),
    "TxCapCost": ("TxCost15Region", "B6", "AH38", 2),
    "FuelPrice": ("FuelCost_average", "C6", "AD19", 1),
}
IBR_RANGE = ("IBRRemediationCost", "C6", "D36")  # rows: year, value
VRE_TECHS = ("SolLargePV", "WindOn", "WindOffFix", "WindOffFloat")
SCALE = {"ElecConvCapCost": 1000.0, "ElecStoCapCost": 1000.0, "TxCapCost": 0.5, "FuelPrice": 1.0}
NAMES = tuple(RANGES) + ("IBRRemediationCost",)


class YearError(ValueError):
    pass


def _table(ws, top: str, bottom: str, dims: int) -> tuple[list, list]:
    rows = [[c.value for c in r] for r in ws[f"{top}:{bottom}"]]
    head = rows[0]
    years = [int(y) if y not in (None, "") else None for y in head[dims:]]
    return years, rows[1:]


def costs(workbook: Path | str, year: int, techs: dict | None = None) -> dict:
    """{name: {key: value}} for the year, keyed as DataUpLoad2050.gdx is. techs, if given, maps
    each name to the keys to keep (DataUpLoad2050.gdx's own keys), so blank and spare rows of the
    sheets are left out as GAMS leaves them."""
    import openpyxl
    wb = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    out = {}
    for name, (sheet, top, bottom, dims) in RANGES.items():
        years, rows = _table(wb[sheet], top, bottom, dims)
        if year not in years:
            raise YearError(f"{sheet}: no column for {year} (has {min(y for y in years if y)} to {max(y for y in years if y)})")
        j = dims + years.index(year)
        vals = {}
        for r in rows:
            key = tuple(str(x) for x in r[:dims]) if dims > 1 else (str(r[0]) if r[0] is not None else None)
            if key is None or (dims > 1 and "None" in key) or r[j] in (None, ""):
                continue
            vals[key] = float(r[j]) * SCALE[name]
        if techs is not None:
            vals = {k: vals.get(k, 0.0) for k in techs[name]}
        out[name] = vals
    ws = wb[IBR_RANGE[0]]
    ibr = {int(r[0].value): float(r[1].value or 0.0) for r in ws[f"{IBR_RANGE[1]}:{IBR_RANGE[2]}"]
           if r[0].value not in (None, "") and str(r[0].value).strip().isdigit()}
    if year not in ibr:
        raise YearError(f"{IBR_RANGE[0]}: no row for {year}")
    keys = techs["IBRRemediationCost"] if techs is not None else VRE_TECHS
    out["IBRRemediationCost"] = {t: ibr[year] * 1000.0 for t in keys}
    return out


def check(workbook: Path | str, gdx: Path | str, tol: float = 1e-12) -> list[str]:
    """Rebuild 2050 and compare with DataUpLoad2050.gdx: lines, one per parameter, each ending
    'ok' or 'FAIL'. Every key DataUpLoad2050.gdx holds must be rebuilt within tol (relative)."""
    import inputs
    ref = {n: inputs.read_symbol(Path(gdx), n) for n in NAMES}
    got = costs(workbook, 2050, techs={n: list(ref[n]) for n in NAMES})
    lines = []
    for n in NAMES:
        worst = max((abs(got[n].get(k, 0.0) - v) / max(1.0, abs(v)) for k, v in ref[n].items()), default=0.0)
        lines.append(f"{n}: {len(ref[n])} values, worst relative difference {worst:.1e} {'ok' if worst <= tol else 'FAIL'}")
    return lines
