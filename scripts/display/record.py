"""The record, for the explorer's reality check: what has been built each year, how often each kind of
plant runs, and which units have stopped, from AEMO's registration and each unit's measured output
(DISPATCH_UNIT_SCADA, which begins in November 2010).

  - Built: a unit counts in the calendar year it first sent power to the grid (its first 5-minute
    reading of 1 MW or more), at its registered capacity (the unit's own in DUDETAIL; capacity_sql says what
    stands in where it has none). Only units AEMO first registered from November 2010 count
    (the earliest START_DATE in DUDETAILSUMMARY): an older unit that first ran later, such as a peaker
    idle that month, was already there. (Every unit registered from mid-2009 to October 2010 had sent
    power by November 2010, so none is lost at the edge.) A unit that takes over from another at the
    same station (a battery re-registered as one two-way unit in 2024, or Laverton North's gas units
    re-registered in 2015: the old unit stopped within 120 days of the new one starting) counts only for
    any capacity it adds. Generators and two-way units only; loads and demand response aren't counted.
  - How often it runs: for each kind of plant and year, the energy sent out over the registered
    capacity times the hours (the capacity factor), and the share of 5-minute intervals in which it sent
    out 1 MW or more. Only a unit's full months of operation count: from the month after it first
    generated to the month before it last did (to the last complete month if it is still running), so
    commissioning and closure months don't pull the figures down. By calendar year and by financial year.
  - Stopped: units that last sent power more than 92 days before the newest reading and weren't taken
    over by another unit: the station, the kind of plant, the capacity and the last reading.

Kinds of plant follow AEMO's registered fuel (CO2E_ENERGY_SOURCE), with coal split into black and brown
and every gas technology together (AEMO's registration tables don't say which units are combined-cycle).
Each month's raw files are downloaded, read and removed in turn.

For the question box (scripts/display/ask.py and the /ask page) it also writes, from the same reading:
  - ask/stations/<year>.json: each power station's 5-minute intervals in the year with its units together
    sending out 1 MW or more, how many intervals it has readings for, and its energy sent out;
  - ask/fleet.json: each region's capacity of each kind of plant from day to day, counting a unit from
    the day it first sent out 1 MW or more until it stopped or a unit taking over from it started.

    rec = run(read_bucket, site_bucket, store_dir, out_dir)
"""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import build

TABLE = "DISPATCH_UNIT_SCADA"
STANDING = ("DUDETAIL", "DUALLOC", "GENUNITS", "DUDETAILSUMMARY", "STATION")
CAPACITY_TABLES = ("DUDETAIL", "DUALLOC", "GENUNITS")   # what capacity_sql reads
KINDS = ("black_coal", "brown_coal", "gas", "hydro", "wind", "solar", "battery", "other")
LABELS = {"black_coal": "Black coal", "brown_coal": "Brown coal", "gas": "Gas", "hydro": "Hydro", "wind": "Wind",
          "solar": "Solar farms", "battery": "Batteries", "other": "Other"}
SOURCE_KIND = {"black coal": "black_coal", "brown coal": "brown_coal", "natural gas (pipeline)": "gas", "coal seam methane": "gas",
               "coal mine waste gas": "gas", "ethane": "gas", "hydro": "hydro", "wind": "wind", "solar": "solar",
               "battery storage": "battery"}
ON_MW = 1.0          # a reading of at least this counts as sending power to the grid
TAKEOVER_DAYS = 120  # a unit taking over from another at the same station starts within this of the old one stopping
STOPPED_DAYS = 92    # a unit with no reading of ON_MW for this long before the newest reading has stopped
FIRST_MONTH = "2010-11"
SOURCE = "AEMO NEMWEB: DISPATCH_UNIT_SCADA; registration: DUDETAIL, DUALLOC, GENUNITS, DUDETAILSUMMARY, STATION"
WORDS = "From AEMO's records of each unit's registration and measured output. Not reviewed or endorsed by AEMO."


def kind_of(source: str | None, duid: str | None = None) -> str:
    if duid in build.FUEL_OVERRIDE:
        return build.FUEL_OVERRIDE[duid]
    return SOURCE_KIND.get((source or "").strip().lower(), "other")


def capacity_sql(root: str) -> str:
    """Each unit's registered capacity in MW, as (DUID, cap): the unit's own, from its newest registration in force (DUDETAIL),
    or its generating sets' added up (GENUNITS through DUALLOC) where it has none. The sets come second because AEMO's list of a
    unit's sets can name the same one twice (Sapphire Wind Farm's add up to 540 MW, not 270) or leave some out (Bulgana's wind
    farm: 98 MW, not 204). A unit with no sets (demand response, most reserve trader units) has no capacity here."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    return f"""
WITH own AS (SELECT DUID, CAST(REGISTEREDCAPACITY AS DOUBLE) AS cap FROM {p('DUDETAIL')} WHERE EFFECTIVEDATE <= CAST(now() AS TIMESTAMP)
             QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
gens AS (SELECT DISTINCT DUID, GENSETID FROM {p('DUALLOC')}
         QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
gu AS (SELECT GENSETID, max(CAST(REGISTEREDCAPACITY AS DOUBLE)) AS cap FROM {p('GENUNITS')} GROUP BY GENSETID),
sets AS (SELECT DUID, sum(gu.cap) AS cap FROM gens JOIN gu USING (GENSETID) GROUP BY DUID)
SELECT DUID, coalesce(nullif(own.cap, 0), sets.cap) AS cap FROM sets LEFT JOIN own USING (DUID)"""


def registration(con, root: str) -> dict[str, dict]:
    """Each unit's station, region, dispatch type, kind of plant and registered capacity, from the
    standing tables' newest snapshot."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    st_order = "ORDER BY LASTCHANGED DESC" if "LASTCHANGED" in build.columns(root, "STATION") else ""
    start = "upper(CAST(STARTTYPE AS VARCHAR))" if "STARTTYPE" in build.columns(root, "DUDETAILSUMMARY") else "NULL"
    rows = con.execute(f"""
WITH gens AS (SELECT DUID, GENSETID FROM {p('DUALLOC')}
              QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
gu AS (SELECT GENSETID, any_value(CO2E_ENERGY_SOURCE) AS src FROM {p('GENUNITS')} GROUP BY GENSETID),
units AS (SELECT DUID, mode(nullif(trim(gu.src), '')) AS src FROM gens JOIN gu USING (GENSETID) GROUP BY DUID),
caps AS ({capacity_sql(root)}),
dds AS (SELECT DUID, REGIONID, STATIONID, DISPATCHTYPE, DISPATCHSUBTYPE, {start} AS start, min(START_DATE) OVER (PARTITION BY DUID) AS first_reg
        FROM {p('DUDETAILSUMMARY')}
        QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1),
st AS (SELECT STATIONID, STATIONNAME FROM {p('STATION')} QUALIFY row_number() OVER (PARTITION BY STATIONID {st_order}) = 1)
SELECT dds.DUID, dds.REGIONID, dds.STATIONID, st.STATIONNAME, upper(coalesce(dds.DISPATCHTYPE, 'GENERATOR')),
       upper(coalesce(CAST(dds.DISPATCHSUBTYPE AS VARCHAR), '')), units.src, caps.cap, dds.first_reg, dds.start
FROM dds LEFT JOIN units USING (DUID) LEFT JOIN caps USING (DUID) LEFT JOIN st USING (STATIONID)""").fetchall()
    return {d: {"region": r, "station_id": sid, "station": name or sid, "type": dt, "subtype": sub, "kind": kind_of(src, d),
                "capacity_mw": float(cap) if cap is not None else None, "first_registered": first_reg, "start": start_type}
            for d, r, sid, name, dt, sub, src, cap, first_reg, start_type in rows}


def month_sql(root: str, m: str) -> str:
    """Each unit's month: energy out and in (MWh), its first and last reading of ON_MW or more, how many
    intervals it sent out ON_MW or more, and how many it has readings for. One copy of each reading."""
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    return f"""
SELECT DUID, sum(greatest(v, 0)) / 12 AS mwh_out, -sum(least(v, 0)) / 12 AS mwh_in,
       min(t) FILTER (WHERE v >= {ON_MW}) AS first_on, max(t) FILTER (WHERE v >= {ON_MW}) AS last_on,
       count(*) FILTER (WHERE v >= {ON_MW}) AS n_on, count(*) AS n
FROM (SELECT SETTLEMENTDATE AS t, DUID, CAST(SCADAVALUE AS DOUBLE) AS v FROM {src}
      QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.newest(root, TABLE)}) = 1)
GROUP BY DUID"""


def station_sql(root: str, m: str) -> str:
    """Each power station's month (table smap: its generating units): intervals in which its units together sent
    out ON_MW or more, intervals with readings, and its energy sent out (MWh)."""
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    return f"""
SELECT station, count(*) FILTER (WHERE v >= {ON_MW}) AS n_on, count(*) AS n, sum(v) / 12 AS mwh
FROM (SELECT r.t, s.station, sum(greatest(r.v, 0)) AS v
      FROM (SELECT SETTLEMENTDATE AS t, DUID, CAST(SCADAVALUE AS DOUBLE) AS v FROM {src}
            QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.newest(root, TABLE)}) = 1) r
      JOIN smap s USING (DUID) GROUP BY 1, 2)
GROUP BY station"""


def month_hours(m: str) -> float:
    first = date.fromisoformat(f"{m}-01")
    return ((first.replace(day=28) + timedelta(days=4)).replace(day=1) - first).days * 24.0


def fy(m: str) -> str:
    """The financial year a month falls in, as '2024-25'."""
    y, mo = map(int, m.split("-"))
    start = y if mo >= 7 else y - 1
    return f"{start}-{(start + 1) % 100:02d}"


GAS_TECH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "gas-technology.csv")
GAS_KINDS = ("combined_cycle", "open_cycle", "steam", "engine", "fast_start", "not_listed")
GAS_LABELS = {"combined_cycle": "Combined cycle", "open_cycle": "Open cycle (peaking)", "steam": "Gas-fired steam", "engine": "Gas engines",
              "fast_start": "Fast-start, not in AEMO's lists", "not_listed": "Other, not in AEMO's lists"}


def gas_kind(duid: str, unit: dict, tech: dict[str, str]) -> str:
    """A gas unit's technology: from AEMO's registration list where it's there; otherwise from AEMO's registration
    tables, "fast_start" where its start type is FAST (50 of the list's 51 open-cycle units are; of its 54 fast-start
    units, 50 are open cycle, 3 combined cycle and 1 an engine), else "not_listed"."""
    t = tech.get(duid.upper())
    if t:
        return t
    return "fast_start" if (unit.get("start") or "").upper() == "FAST" else "not_listed"


def gas_technology(path: str = GAS_TECH) -> dict[str, str]:
    """Each gas unit's technology, from AEMO's registration list (data/display/gas-technology.csv)."""
    import csv

    if not os.path.exists(path):
        return {}
    with open(path, newline="") as fh:
        return {r["duid"].upper(): r["technology"] for r in csv.DictReader(line for line in fh if not line.startswith("#"))}


def add_up(units: dict[str, dict], months: dict[str, dict[str, tuple]], newest: datetime, complete: set[str],
           tech: dict[str, str] | None = None) -> dict:
    """The three tables from each unit's months: months[m][duid] = (mwh_out, mwh_in, first_on, last_on, n_on, n). tech: each
    gas unit's technology (gas_technology()), for the same figures for each gas technology."""
    tech = tech or {}
    ms = sorted(months)
    first_on, last_on = {}, {}
    for m in ms:
        for duid, (_o, _i, f, last, _non, _n) in months[m].items():
            if f is not None and duid not in first_on:
                first_on[duid] = f
            if last is not None:
                last_on[duid] = last
    gens = {d for d in first_on if units.get(d, {}).get("type") in ("GENERATOR", "BIDIRECTIONAL") and units[d]["subtype"] != "WDR"}

    # Take-overs: a unit starting within TAKEOVER_DAYS of another of the same kind at the same station stopping
    # (the same window either side). With every unit to December 2026, the longest such gap is 118 days
    # (Laverton North, 2015); the next, 307 days, is a second stage at a station whose first unit still runs.
    took_over: dict[str, list[str]] = {}
    for d in gens:
        u = units[d]
        before = [p for p in gens if p != d and units[p]["station_id"] == u["station_id"] and units[p]["kind"] == u["kind"]
                  and first_on[p] < first_on[d] and abs((last_on[p] - first_on[d]).days) <= TAKEOVER_DAYS]
        if before:
            took_over[d] = sorted(before)
    replaced = {p for ps in took_over.values() for p in ps}

    # Built each year: units first registered from November 2010.
    start = datetime.fromisoformat(f"{FIRST_MONTH}-01")
    is_new = lambda d: units[d].get("first_registered") is not None and units[d]["first_registered"] >= start  # noqa: E731
    built: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    built_units = []
    for d in sorted(gens, key=lambda x: first_on[x]):
        if not is_new(d):
            continue
        u = units[d]
        cap = u["capacity_mw"] or 0.0
        added = max(0.0, cap - sum(units[p]["capacity_mw"] or 0.0 for p in took_over.get(d, [])))
        y = str(first_on[d].year)
        built[y][u["kind"]] += added
        built_units.append({"duid": d, "station": u["station"], "region": u["region"], "kind": u["kind"], "capacity_mw": round(cap, 1),
                            "added_mw": round(added, 1), "first_generated": first_on[d].date().isoformat(),
                            **({"takes_over_from": took_over[d]} if d in took_over else {})})

    # How often each kind runs: full months of operation only.
    stopped_before = newest - timedelta(days=STOPPED_DAYS)
    def full_months(d):
        f, last = first_on[d], last_on[d]
        still = last >= stopped_before and d not in replaced
        lo = f"{f.year:04d}-{f.month:02d}"
        hi = None if still else f"{last.year:04d}-{last.month:02d}"
        return [m for m in ms if m > lo and (hi is None or m < hi) and m in complete]
    acc = {per: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0, 0, set()])) for per in ("year", "fy")}
    gas_acc = {per: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0, 0, set()])) for per in ("year", "fy")}
    months_in = {per: defaultdict(set) for per in ("year", "fy")}  # the complete months each period covers
    for d in gens:
        u = units[d]
        cap = u["capacity_mw"] or 0.0
        if cap <= 0:
            continue
        for m in full_months(d):
            row = months[m].get(d)
            mwh_out, n_on, n = (row[0], row[4], row[5]) if row else (0.0, 0, 0)
            hours = month_hours(m)
            for per, key in (("year", m[:4]), ("fy", fy(m))):
                months_in[per][key].add(m)
                targets = [acc[per][key][u["kind"]]]
                if u["kind"] == "gas":
                    targets.append(gas_acc[per][key][gas_kind(d, u, tech)])
                for a in targets:
                    a[0] += mwh_out
                    a[1] += cap * hours
                    a[2] += n_on
                    a[3] += int(hours * 12)
                    a[4].add(d)
    running = {}
    for per in ("year", "fy"):
        running[per] = {}
        for key in sorted(acc[per]):
            hours = sum(month_hours(m) for m in months_in[per][key])
            running[per][key] = {k: {"capacity_factor_pct": round(100 * a[0] / a[1], 1) if a[1] else None,
                                     "share_of_time_generating_pct": round(100 * a[2] / a[3], 1) if a[3] else None,
                                     "energy_gwh": round(a[0] / 1000, 1),
                                     "average_capacity_mw": round(a[1] / hours, 1) if hours else None,  # the fleet's, over the period
                                     "units": len(a[4])}
                                 for k, a in sorted(acc[per][key].items(), key=lambda kv: KINDS.index(kv[0]))}
            running[per][key]["_months"] = len(months_in[per][key])
    gas_running = {}
    for per in ("year", "fy"):
        gas_running[per] = {}
        for key in sorted(gas_acc[per]):
            hours = sum(month_hours(m) for m in months_in[per][key])
            gas_running[per][key] = {k: {"capacity_factor_pct": round(100 * a[0] / a[1], 1) if a[1] else None,
                                         "share_of_time_generating_pct": round(100 * a[2] / a[3], 1) if a[3] else None,
                                         "energy_gwh": round(a[0] / 1000, 1),
                                         "average_capacity_mw": round(a[1] / hours, 1) if hours else None,
                                         "units": len(a[4])}
                                     for k, a in sorted(gas_acc[per][key].items(), key=lambda kv: GAS_KINDS.index(kv[0]))}
            gas_running[per][key]["_months"] = len(months_in[per][key])

    # The fleet from day to day (the question box's "share of capacity"): each unit from the day it first sent out
    # ON_MW or more until the day after it last did if it has stopped, or until a unit taking over from it starts.
    successor = {}
    for d, ps in took_over.items():
        for p in ps:
            successor[p] = min(successor.get(p, first_on[d]), first_on[d])
    changes: dict[tuple, dict] = defaultdict(lambda: defaultdict(float))
    for d in gens:
        u = units[d]
        cap = u["capacity_mw"] or 0.0
        if cap <= 0:
            continue
        begin = first_on[d].date()
        end = successor[d].date() if d in successor else (last_on[d].date() + timedelta(days=1) if last_on[d] < stopped_before else None)
        if end is not None and end <= begin:
            continue
        changes[(u["region"], u["kind"])][begin] += cap
        if end is not None:
            changes[(u["region"], u["kind"])][end] -= cap
    fleet: dict[str, dict[str, list]] = defaultdict(dict)
    for (region, kind), by_day in sorted(changes.items()):
        total, steps = 0.0, []
        for day in sorted(by_day):
            total += by_day[day]
            if steps and steps[-1][0] == day.isoformat():
                steps[-1][1] = round(total, 1)
            elif not steps or steps[-1][1] != round(total, 1):
                steps.append([day.isoformat(), round(total, 1)])
        fleet[region][kind] = steps

    # Units that have stopped.
    stopped = []
    for d in sorted(gens, key=lambda x: last_on[x]):
        if last_on[d] >= stopped_before or d in replaced:
            continue
        u = units[d]
        stopped.append({"duid": d, "station": u["station"], "region": u["region"], "kind": u["kind"], "capacity_mw": u["capacity_mw"],
                        "last_generated": last_on[d].date().isoformat(),
                        **({"first_generated": first_on[d].date().isoformat()} if is_new(d) else {})})
    return {"built": {y: {k: round(v, 1) for k, v in sorted(by.items(), key=lambda kv: KINDS.index(kv[0])) if v > 0}
                      for y, by in sorted(built.items())},
            "built_units": built_units, "running": running, "gas_running": gas_running, "stopped": stopped, "fleet": dict(fleet),
            "counts": {"units": len(gens), "took_over": len(took_over), "built": len(built_units), "stopped": len(stopped)}}


def station_years(units: dict[str, dict], stations: dict[str, dict[str, tuple]], intervals: dict[str, int], complete: set[str],
                  common: dict, fleet: dict) -> dict[str, dict]:
    """The question box's files: ask/stations/<year>.json and ask/fleet.json."""
    info: dict[str, dict] = {}
    for u in units.values():
        sid = u["station_id"]
        if not sid:
            continue
        i = info.setdefault(sid, {"name": u["station"], "regions": set(), "kinds": set()})
        i["regions"].add(u["region"])
        i["kinds"].add(u["kind"])
    files = {}
    for y in sorted({m[:4] for m in stations}):
        ms = sorted(m for m in stations if m[:4] == y)
        acc: dict[str, list] = defaultdict(lambda: [0, 0, 0.0])
        for m in ms:
            for sid, (non, n, mwh) in stations[m].items():
                a = acc[sid]
                a[0] += non
                a[1] += n
                a[2] += mwh
        rows = []
        for sid in sorted(acc, key=lambda x: (info.get(x, {}).get("name") or x).lower()):
            i = info.get(sid, {"name": sid, "regions": set(), "kinds": set()})
            n_on, n, mwh = acc[sid]
            rows.append({"id": sid, "name": i["name"], "region": sorted(i["regions"])[0] if i["regions"] else None,
                         "kinds": [k for k in KINDS if k in i["kinds"]], "n_on": n_on, "n": n, "gwh": round(mwh / 1000, 3)})
        files[f"ask/stations/{y}.json"] = {**common, "method": (
            "For each power station (its generating units together, as AEMO registers them), the 5-minute intervals in the "
            "year in which its units together sent out 1 MW or more (n_on), the intervals with readings for it (n), and the "
            "energy it sent out. intervals: the intervals in the year with any reading."),
            "year": int(y), "months": ms, "complete": all(m in complete for m in ms) and len(ms) == (12 if y != "2010" else 2),
            "intervals": sum(intervals[m] for m in ms), "stations": rows}
    files["ask/fleet.json"] = {**common, "method": (
        "Each region's registered capacity of each kind of plant from the date given until the next: a unit counts from the day "
        "it first sent out 1 MW or more until the day after it last did, if it has stopped, or until a unit taking over from it "
        "started. Generators and two-way units only."), "fleet": {r: fleet[r] for r in sorted(fleet)}}
    return files


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, now: datetime | None = None) -> dict:
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    for t in STANDING:   # the registration's newest snapshot
        keys = [k for k in read_bucket.list(f"parquet/{t}/") if len(k.split("/")) == 5 and k.split("/")[3].startswith("snapshot=")]
        if not keys:
            raise SystemExit(f"no {t} snapshot in the bucket")
        newest_snap = max(k.split("/")[3] for k in keys)
        for k in keys:
            if k.split("/")[3] == newest_snap:
                read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
    con = duckdb.connect()
    units = registration(con, store_dir)
    gen_units = {d: u for d, u in units.items() if u["type"] in ("GENERATOR", "BIDIRECTIONAL") and u["subtype"] != "WDR"}
    con.execute("CREATE TABLE smap (DUID VARCHAR, station VARCHAR)")
    con.executemany("INSERT INTO smap VALUES (?, ?)", [(d, u["station_id"]) for d, u in gen_units.items() if u["station_id"]])
    listing = read_bucket.list(f"parquet/{TABLE}/")
    by_month: dict[str, list[str]] = defaultdict(list)
    for k, size in listing.items():
        parts = k.split("/")
        if len(parts) == 5 and parts[3].startswith("month=") and k.endswith(".parquet") and size:
            by_month[parts[3].removeprefix("month=")].append(k)
    months: dict[str, dict[str, tuple]] = {}
    stations: dict[str, dict[str, tuple]] = {}
    intervals: dict[str, int] = {}
    newest = None
    for m in sorted(x for x in by_month if x >= FIRST_MONTH):
        for k in by_month[m]:
            read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
        rows = con.execute(month_sql(store_dir, m)).fetchall()
        months[m] = {d: (o or 0.0, i or 0.0, f, last, non, n) for d, o, i, f, last, non, n in rows}
        stations[m] = {sid: (non, n, mwh or 0.0) for sid, non, n, mwh in con.execute(station_sql(store_dir, m)).fetchall()}
        intervals[m] = con.execute(f"SELECT count(DISTINCT SETTLEMENTDATE) FROM read_parquet('{store_dir}/parquet/{TABLE}/*/month={m}/*.parquet', "
                                   "hive_partitioning=true, union_by_name=true)").fetchone()[0]
        top = con.execute(f"SELECT max(SETTLEMENTDATE) FROM read_parquet('{store_dir}/parquet/{TABLE}/*/month={m}/*.parquet', "
                          "hive_partitioning=true, union_by_name=true)").fetchone()[0]
        newest = max(newest, top) if newest and top else (top or newest)
        shutil.rmtree(os.path.join(store_dir, "parquet", TABLE), ignore_errors=True)
        print(f"  {m}: {len(rows)} units", flush=True)
    # A month is complete when the newest reading is past its end.
    complete = {m for m in months if newest and datetime.fromisoformat(f"{m}-01") + timedelta(hours=month_hours(m)) <= newest}
    out = add_up(units, months, newest, complete, gas_technology())
    first_full = min(complete) if complete else None
    common = {"source": SOURCE, "words": WORDS, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0",
              "time": "NEM time (AEST, no daylight saving)", "kinds": list(KINDS), "labels": LABELS, "built_at": built_at,
              "newest_reading": newest.isoformat(timespec="minutes") if newest else None}
    files = {
        "record/built.json": {**common, "method": (
            "A unit counts in the calendar year it first sent 1 MW or more to the grid, at its registered capacity. Only units "
            "AEMO first registered from November 2010, when its records of each unit's output begin, are counted. A unit that "
            "takes over from another at the same station counts only for any capacity it adds. Generators and two-way units only."),
            "first_year": 2011, "by_year": out["built"], "units": out["built_units"]},
        "record/running.json": {**common, "method": (
            "Capacity factor: the energy each kind of plant sent out over its registered capacity times the hours. Share of the "
            "time generating: the share of 5-minute intervals in which a unit sent out 1 MW or more. Only full months of operation "
            "count, from the month after a unit first generated to the month before it last did. Gas is every gas technology "
            "together; gas_by_technology splits it by each unit's technology in AEMO's registration list (the copy dated 17 Dec "
            "2026, and for units closed before then the copy last saved on 20 Dec 2024). Units in neither are grouped from AEMO's "
            "registration tables: 'fast-start' where their start type is FAST (in the 2024 copy, 50 of 51 open-cycle units are "
            "fast-start, and of its 54 fast-start units 50 are open cycle), otherwise 'other'."),
            "first_full_month": first_full, "by_year": out["running"]["year"], "by_financial_year": out["running"]["fy"],
            "gas_by_technology": {"labels": GAS_LABELS, "kinds": list(GAS_KINDS), "source": "AEMO, NEM Registration and Exemption List",
                                  "by_year": out["gas_running"]["year"], "by_financial_year": out["gas_running"]["fy"]}},
        "record/stopped.json": {**common, "method": (
            f"Units that last sent 1 MW or more to the grid more than {STOPPED_DAYS} days before the newest reading and weren't "
            "taken over by another unit. A unit may be stored away rather than closed. AEMO's records don't say when a plant was "
            "built if that was before November 2010, so lives can't be worked out from them alone."), "units": out["stopped"]},
    }
    files.update(station_years(gen_units, stations, intervals, complete, common, out["fleet"]))
    rec = {"built_at": built_at, "months": len(months), "complete_months": len(complete), "units_registered": len(units),
           "counts": out["counts"], "bytes_written": 0}
    for key, doc in files.items():
        blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(key, blob)
        rec["bytes_written"] += len(blob)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec
