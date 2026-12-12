"""Read SEM's input data into the dictionaries CSIRO's Pyomo code expects.

CSIRO's July 2026 Pyomo code loads `DataUpload2050_Python.pkl`, written by
`LoadData2050_Python.py` with the GAMS Python API. That pickle holds the 2025-26
inputs. For the 2026-27 model we read the file the GAMS model itself loads,
`GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx` (SEM
version 5), so the Pyomo model gets exactly the numbers the GAMS reference run used.

The .gdx file is read with `gdxdump` from GAMS's open-source GDX library
(github.com/GAMS-dev/gdx, MIT licence), built at the commit pinned in
`GDX_COMMIT` (see the Dockerfile and `scripts/build_gdx.sh`). No GAMS installation
or licence is involved, and the library is used only to read input files.

Output has the same shape as CSIRO's pickle:

    scalar_values: {"dt": 2.0, "DiscountRate": 0.07, ...}
    param_data:    {"FuelPrice": {"USCBlack": 3.69, ...},
                    "DdProf2050": {("2011", "NQ", "1"): 1121.4, ...}, ...}

Set elements stay strings, as in the pickle (weather years and periods too).
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import shutil
import subprocess
from pathlib import Path

GDX_REPO = "https://github.com/GAMS-dev/gdx"
GDX_COMMIT = "ed834e7e3829df7d38bf31394a0d70fc9463bb9f"  # 5 December 2026, MIT licence

# Zero-dimensional parameters in DataUpLoad2050.gdx. CSIRO's pickle keeps these
# in scalar_values rather than param_data.
SCALARS = (
    "dt", "DiscountRate", "GJperMWh", "EmissionIntensity", "TxEconomicLife_Yrs",
    "TxConstructPeriod_Yrs", "ImportElecTxLossFactor", "HomeElecTxLossFactor",
    "TxCapCostConversion", "ElectricityDemand2050",
)

SPECIAL = {"EPS": 0.0, "+INF": float("inf"), "-INF": float("-inf"), "INF": float("inf")}


def gdxdump_path() -> str:
    exe = os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")
    if not exe:
        raise RuntimeError(
            "gdxdump not found. Build it with scripts/build_gdx.sh (GAMS-dev/gdx, MIT) "
            "and put it on PATH or set NEM_GDXDUMP.")
    return exe


def _run(args: list[str]) -> str:
    # gdxdump loads libgdxcclib64.so at run time; scripts/build_gdx.sh puts it beside gdxdump.
    env = dict(os.environ)
    here = str(Path(args[0]).resolve().parent)
    env["LD_LIBRARY_PATH"] = here + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    return subprocess.run(args, check=True, capture_output=True, text=True, env=env).stdout


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def list_symbols(gdx: Path) -> list[tuple[str, int, str]]:
    """(name, dimension, type) for every symbol in the file."""
    out = []
    for line in _run([gdxdump_path(), str(gdx), "symbols"]).splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[0].isdigit():
            out.append((parts[1], int(parts[2]), parts[3]))
    return out


def _num(s: str) -> float:
    u = s.strip().upper()
    return SPECIAL[u] if u in SPECIAL else float(s)


def read_symbol(gdx: Path, name: str) -> dict:
    """One parameter as {key: value}; a 1-dimensional key is a bare string."""
    text = _run([gdxdump_path(), str(gdx), f"symb={name}", "format=csv"])
    rows = csv.reader(io.StringIO(text))
    next(rows, None)  # header, e.g. "w","Region","h","Val"
    data = {}
    for row in rows:
        if not row:
            continue
        *keys, val = row
        key = keys[0] if len(keys) == 1 else tuple(keys)
        data[key if keys else None] = _num(val)
    return data


def load_gdx(gdx: Path | str) -> tuple[dict, dict, dict]:
    """Read every parameter in DataUpLoad2050.gdx.

    Returns (scalar_values, param_data, provenance)."""
    gdx = Path(gdx)
    scalar_values: dict = {}
    param_data: dict = {}
    for name, dim, typ in list_symbols(gdx):
        if typ != "Par":
            continue
        values = read_symbol(gdx, name)
        if dim == 0:
            scalar_values[name] = values.get(None, 0.0)
        else:
            param_data[name] = values
    for name in SCALARS:  # gdxdump writes no record for a scalar that is 0
        scalar_values.setdefault(name, 0.0)
    provenance = {
        "file": gdx.name,
        "sha256": sha256_of(gdx),
        "reader": f"gdxdump from {GDX_REPO} at {GDX_COMMIT} (MIT)",
    }
    return scalar_values, param_data, provenance
