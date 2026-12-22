"""Estimated emissions from the grid's power stations, by region and fuel, every 5 minutes.

For each generating unit and 5-minute interval: AEMO's measured output (DISPATCH_UNIT_SCADA, which begins in
November 2010) times the unit's emission factor in AEMO's registration tables (GENUNITS, CO2E_EMISSIONS_FACTOR,
tonnes of CO2-e per MWh), added up by region and fuel. The factor is the one in the registration snapshot in force
for the month, or the earliest held for months before AEMO's tables carry them (June 2011). A unit made of several generating sets
takes their factors weighted by registered capacity. Batteries and charging have none; rooftop solar isn't counted.

AEMO's factors are per MWh sent out, and its measured output is at the generator for coal and gas units, before the
power a station uses itself, so an estimate made this way sits a little above AEMO's own published totals. QED below
holds AEMO's totals (Quarterly Energy Dynamics) and every build compares the quarters it has whole.

  emissions/<region>/<month>.json           tonnes an hour by fuel, every 5 minutes
  summary/emissions/<region>/<year>.json    each day's tonnes by fuel and the energy they came with

    rec = run(read_bucket, site_bucket, store_dir, out_dir, months)   # months None: every month on hand
"""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import build

TABLE = "DISPATCH_UNIT_SCADA"
STANDING = ("DUALLOC", "DUDETAILSUMMARY")
FACTORS = "GENUNITS"
FIRST_MONTH = "2010-12"     # the first whole month of AEMO's measured output for each unit
FUELS = ("coal", "gas", "other")
PER_DAY = 288
# AEMO's published NEM totals, million tonnes CO2-e, from its Quarterly Energy Dynamics reports.
QED = {"2025-Q1": 27.4, "2025-Q3": 28.1, "2025-Q4": 23.4, "2026-Q1": 26.0, "2026-Q2": 27.1}
SOURCE = "AEMO NEMWEB: DISPATCH_UNIT_SCADA; registration: GENUNITS (CO2E_EMISSIONS_FACTOR), DUALLOC, DUDETAILSUMMARY"
METHOD = ("An estimate: each unit's measured output, every 5 minutes, times its emission factor in AEMO's registration tables "
          "(tonnes of CO2-e per MWh, the factor in force that month{early}), added up by region and fuel. Rooftop solar, batteries "
          "and power brought in from other regions aren't counted. AEMO's factors are for power sent out, and AEMO measures "
          "coal and gas units before the power the station uses itself, so these come out a little above AEMO's own totals.")


EARLY = "; before {}, the earliest AEMO's tables carry"


def snapshots(read_bucket) -> dict[str, list[str]]:
    """The registration snapshots of the factors: {YYYY-MM: keys}."""
    out: dict[str, list[str]] = defaultdict(list)
    for k, size in read_bucket.list(f"parquet/{FACTORS}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("snapshot=") and k.endswith(".parquet") and size:
            out[p[3].removeprefix("snapshot=")[:7]].append(k)
    return dict(sorted(out.items()))


def snapshot_order(month: str, have: list[str]) -> list[str]:
    """The snapshots in the order to try them for a month: the newest no later than it and back, then the ones after it.
    (AEMO's earliest snapshots have no factors, so the first with any is used.)"""
    return [s for s in reversed(have) if s <= month] + [s for s in have if s > month]


def count_factors(con, root: str) -> int:
    src = f"read_parquet('{root}/parquet/{FACTORS}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
    if not {"CO2E_EMISSIONS_FACTOR", "CO2E_ENERGY_SOURCE"} <= cols:
        return 0
    return con.execute(f"SELECT count(*) FROM {src} WHERE try_cast(CO2E_EMISSIONS_FACTOR AS DOUBLE) > 0").fetchone()[0]


def quarter(month: str) -> str:
    return f"{month[:4]}-Q{(int(month[5:7]) + 2) // 3}"


def month_sql(root: str, m: str) -> str:
    """One row per region and interval: tonnes an hour by fuel, the output that came with a factor, and the output of
    coal, gas and other units with none."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    fuel = build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    grp = "CASE WHEN f.grp IN ('coal', 'gas') THEN f.grp ELSE 'other' END"
    return f"""
WITH scada AS (
  SELECT SETTLEMENTDATE AS t, DUID, greatest(CAST(SCADAVALUE AS DOUBLE), 0) AS mw FROM {src}
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.newest(root, TABLE)}) = 1),
gens AS (
  SELECT DUID, GENSETID FROM {p('DUALLOC')} QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
gu AS (
  SELECT GENSETID, any_value(CO2E_ENERGY_SOURCE) AS CO2E_ENERGY_SOURCE, max(try_cast(CO2E_EMISSIONS_FACTOR AS DOUBLE)) AS factor,
         max(coalesce(try_cast(REGISTEREDCAPACITY AS DOUBLE), 0)) AS cap FROM {p(FACTORS)} GROUP BY GENSETID),
f AS (
  SELECT DUID, {fuel} AS grp,
         CASE WHEN sum(cap) FILTER (WHERE factor IS NOT NULL) > 0
              THEN sum(factor * cap) FILTER (WHERE factor IS NOT NULL) / sum(cap) FILTER (WHERE factor IS NOT NULL) ELSE avg(factor) END AS factor
  FROM gens JOIN gu g USING (GENSETID) GROUP BY DUID),
units AS (
  SELECT s.t, s.DUID, s.mw, d.REGIONID AS region, f.factor, f.grp AS kind, {grp} AS grp
  FROM scada s JOIN {p('DUDETAILSUMMARY')} d ON d.DUID = s.DUID AND s.t >= d.START_DATE AND s.t < d.END_DATE
  LEFT JOIN f ON f.DUID = s.DUID
  WHERE coalesce(d.DISPATCHTYPE, 'GENERATOR') <> 'LOAD' AND coalesce(f.grp, 'other') <> 'battery'
  QUALIFY row_number() OVER (PARTITION BY s.t, s.DUID ORDER BY d.START_DATE DESC) = 1)
SELECT region, t, {", ".join(f"sum(CASE WHEN grp = '{g}' THEN mw * coalesce(factor, 0) ELSE 0 END) AS {g}" for g in FUELS)},
       sum(mw) AS mw, sum(CASE WHEN factor IS NULL AND kind IN ('coal', 'gas') THEN mw ELSE 0 END) AS mw_no_factor
FROM units GROUP BY region, t ORDER BY region, t"""


def month_days(m: str) -> int:
    first = date.fromisoformat(f"{m}-01")
    return ((first.replace(day=28) + timedelta(days=4)).replace(day=1) - first).days


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str] | None = None, now: datetime | None = None) -> dict:
    import duckdb

    from .ask import standing

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    for t in STANDING:
        if not standing(read_bucket, root, t):
            raise SystemExit(f"no {t} snapshot in the bucket")
    snaps = snapshots(read_bucket)
    if not snaps:
        raise SystemExit(f"no {FACTORS} snapshot in the bucket")
    parts: dict[str, list[str]] = defaultdict(list)
    for k, size in read_bucket.list(f"parquet/{TABLE}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
            parts[p[3].removeprefix("month=")].append(k)
    todo = sorted(m for m in parts if m >= FIRST_MONTH and (months is None or m in months))
    rec = {"built_at": built_at, "without_factors": [], "months": [], "files": 0, "bytes_written": 0, "snapshots": [min(snaps), max(snaps), len(snaps)]}
    days: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)   # (region, year) -> day -> figures
    held = None
    foot = {"source": SOURCE, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": built_at}

    def put(key: str, doc: dict) -> None:
        blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(key, blob)
        rec["files"] += 1
        rec["bytes_written"] += len(blob)

    con = duckdb.connect()
    empty: set[str] = set()   # snapshots found without factors
    used: dict[str, str] = {}  # each month's snapshot
    for m in todo:
        for snap in snapshot_order(m, list(snaps)):
            if snap in empty:
                continue
            if snap != held:
                shutil.rmtree(os.path.join(root, "parquet", FACTORS), ignore_errors=True)
                for k in snaps[snap]:
                    read_bucket.download(k, os.path.join(root, *k.split("/")))
                held = snap
                if not count_factors(con, root):
                    empty.add(snap)
                    continue
            break
        else:
            raise SystemExit("no snapshot with emission factors in the bucket")
        used[m] = snap
        for k in parts[m]:
            read_bucket.download(k, os.path.join(root, *k.split("/")))
        rows = con.execute(month_sql(root, m)).fetchall()
        shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
        method = METHOD.format(early=EARLY.format(snap) if snap > m else "")
        first = datetime.fromisoformat(f"{m}-01")
        n = month_days(m) * PER_DAY
        by_region: dict[str, dict] = {}
        for region, t, *vals in rows:
            i = round((t - first).total_seconds() / 300) - 1
            if region not in build.REGIONS or not 0 <= i < n:
                continue
            b = by_region.setdefault(region, {k: [None] * n for k in (*FUELS, "mw", "no_factor")})
            for k, v in zip((*FUELS, "mw", "no_factor"), vals):
                b[k][i] = v
        tot = {"month": m, "factors_from": snap, "tonnes": 0.0, "mwh": 0.0, "mwh_no_factor": 0.0, "intervals": 0}
        for region, b in sorted(by_region.items()):
            short = build.REGIONS[region]
            put(f"emissions/{short}/{m}.json", {
                "region": region, "month": m, "time": build.TIME_NOTE, "interval_minutes": 5, "units": "tonnes of CO2-e an hour",
                "factors_from": snap, **{k: [None if v is None else round(v, 1) for v in b[k]] for k in FUELS}, "method": method, **foot})
            for d in range(month_days(m)):
                s = slice(d * PER_DAY, (d + 1) * PER_DAY)
                have = sum(1 for v in b["mw"][s] if v is not None)
                if not have:
                    continue
                add = lambda k: sum(v for v in b[k][s] if v is not None) / 12  # noqa: E731
                f = {k: add(k) for k in (*FUELS, "mw", "no_factor")}
                days[(short, m[:4])][(first + timedelta(days=d)).date().isoformat()] = {**f, "intervals": have}
                tot["tonnes"] += sum(f[k] for k in FUELS)
                tot["mwh"] += f["mw"]
                tot["mwh_no_factor"] += f["no_factor"]
                tot["intervals"] += have
        rec["months"].append({k: round(v) if isinstance(v, float) else v for k, v in tot.items()})
        print(f"  {m}: {tot['tonnes'] / 1e6:.2f} Mt, {tot['mwh'] / 1e6:.2f} TWh, {tot['tonnes'] / max(tot['mwh'], 1):.3f} t/MWh, "
              f"{tot['mwh_no_factor']:.0f} MWh of coal and gas without a factor; factors {snap}", flush=True)
    for (short, y), dd in sorted(days.items()):
        key = f"summary/emissions/{short}/{y}.json"
        old, froms = {}, {m: s for m, s in used.items() if m[:4] == y}
        if months is not None and key in site_bucket.list(key):   # a part of a year: the other months keep the days they had
            was = json.loads(site_bucket.get_bytes(key))           # a failed read stops the build, so no month is lost
            old = {d: {"coal": was["coal_t"][i], "gas": was["gas_t"][i], "other": was["other_t"][i], "mw": was["generation_mwh"][i],
                       "intervals": was["intervals"][i]} for i, d in enumerate(was["dates"]) if d[:7] not in todo}
            froms = {**was["factors_from"], **froms}
        whole = {**old, **dd}
        order = sorted(whole)
        put(key, {"region": short, "year": int(y), "time": build.TIME_NOTE, "units": "tonnes of CO2-e; MWh", "dates": order,
                  **{f"{k}_t": [round(whole[d][k]) for d in order] for k in FUELS}, "generation_mwh": [round(whole[d]["mw"]) for d in order],
                  "intervals": [whole[d]["intervals"] for d in order],
                  "factors_from": dict(sorted(froms.items())),
                  "method": METHOD.format(early=EARLY.format(max(froms.values())) if any(s > m for m, s in froms.items()) else ""), **foot})
    rec["without_factors"] = sorted(empty)
    # Against AEMO's published quarters, where all three months were built.
    q: dict[str, list] = defaultdict(list)
    for t in rec["months"]:
        q[quarter(t["month"])].append(t)
    rec["against_aemo"] = {k: {"ours_mt": round(sum(t["tonnes"] for t in v) / 1e6, 2), "aemo_mt": QED[k],
                               "difference_pct": round(100 * (sum(t["tonnes"] for t in v) / 1e6 / QED[k] - 1), 1)}
                           for k, v in sorted(q.items()) if k in QED and len(v) == 3}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "emissions-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec
