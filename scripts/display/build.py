"""The data site's build: ready-made files for nemdata.gencost2050.au from the stored AEMO data.

For each region and market day it writes day/<region>/<YYYY-MM-DD>.json, the data behind "the latest
day on the grid":
- AEMO's 5-minute price, operational demand and net imports (AEMO's net interchange, sign turned round);
- output by fuel, summed from each unit's measured output (DISPATCH_UNIT_SCADA), with each unit's region
  and type taken from AEMO's registration data as at that time and its fuel from AEMO's genset data;
- storage charging and pumping, below zero;
- AEMO's half-hourly rooftop solar estimate (its measurement-based figure, else its satellite one).
A day is written only when every 5-minute interval of price, demand and unit output is present; other
days are listed as skipped. Rooftop solar arrives later (with AEMO's monthly archive), so a day without
all 48 half-hours of it is written with rooftop solar left empty and a note, and filled in by a later
build.
Then index.json (the days on hand, from the bucket itself) and status.json (when the build ran and the
newest complete day), which every page reads to show a banner when the data is old.

It reads the private bucket with the read-only key (R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY) and writes
only to the public bucket (R2_SITE_ACCESS_KEY_ID, R2_SITE_SECRET_ACCESS_KEY), behind a 5 GB guard.
Afterwards it lists the public bucket and fails if anything there isn't a file this build makes.
The log shows counts, dates and sizes only, never AEMO's figures: this repository is public.
"""
from __future__ import annotations

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

REGIONS = {"NSW1": "nsw", "QLD1": "qld", "SA1": "sa", "TAS1": "tas", "VIC1": "vic"}
GROUPS = ("coal", "gas", "hydro", "wind", "solar", "battery", "other")
FUEL_GROUP = {
    "black coal": "coal", "brown coal": "coal",
    "natural gas (pipeline)": "gas", "coal seam methane": "gas", "coal mine waste gas": "gas", "ethane": "gas",
    "hydro": "hydro", "wind": "wind", "solar": "solar", "battery storage": "battery",
}
INTERVAL_TABLES = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA", "ROOFTOP_PV_ACTUAL")
STANDING_TABLES = ("DUDETAILSUMMARY", "DUALLOC", "GENUNITS")
SITE_BUCKET = "nemdata-site"
SITE_GUARD_BYTES = 5 * 10**9
SITE_KEYS = re.compile(r"^(?:day/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json|index\.json|status\.json)$")
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
WITHHELD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "withheld.txt")
TIME_NOTE = "NEM time (AEST, no daylight saving)"
SOURCE = ("AEMO NEMWEB: DISPATCHPRICE, DISPATCHREGIONSUM, DISPATCH_UNIT_SCADA, ROOFTOP_PV_ACTUAL; "
          "registration: DUDETAILSUMMARY, DUALLOC, GENUNITS")
LICENCE = ("Price, demand, net imports and rooftop solar are AEMO's figures as published (net imports are "
           "AEMO's net interchange with its sign turned round). Output by fuel and charging are our sums of "
           "AEMO's unit data, under CC BY 4.0.")


def credit(year: int) -> str:
    return (f"Source data: Australian Energy Market Operator (AEMO), NEMWEB, {year}. © AEMO, used under AEMO's "
            "copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.")


def market_today(now: datetime | None = None) -> date:
    return ((now or datetime.now(timezone.utc)) + timedelta(hours=10)).date()


def months_for(spec: str, today: date) -> list[str]:
    """'recent': this market month and the one before; 'last13': the last 13; or YYYY-MM[..YYYY-MM]."""
    def back(d: date, n: int) -> str:
        y, m = d.year, d.month - n
        while m < 1:
            y, m = y - 1, m + 12
        return f"{y:04d}-{m:02d}"

    spec = (spec or "recent").strip()
    if spec == "recent":
        return [back(today, 1), back(today, 0)]
    if spec == "last13":
        return [back(today, n) for n in range(12, -1, -1)]
    a, _, b = spec.partition("..")
    b = b or a
    if not (MONTH.match(a) and MONTH.match(b)) or a > b:
        raise SystemExit(f"months: {spec!r} isn't recent, last13, YYYY-MM or YYYY-MM..YYYY-MM")
    out, (y, m) = [], map(int, a.split("-"))
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def raw_keys(listing: dict[str, int], months: list[str]) -> dict[str, int]:
    """The raw files a build needs: the interval tables for those months, the standing tables' latest snapshot."""
    want: dict[str, int] = {}
    snaps: dict[str, str] = {}
    for key, size in listing.items():
        parts = key.split("/")
        if len(parts) != 5 or parts[0] != "parquet" or not key.endswith(".parquet") or size == 0:
            continue
        if parts[1] in INTERVAL_TABLES and parts[3].removeprefix("month=") in months:
            want[key] = size
        elif parts[1] in STANDING_TABLES and parts[3].startswith("snapshot="):
            snaps[parts[1]] = max(snaps.get(parts[1], ""), parts[3])
    for key, size in listing.items():
        parts = key.split("/")
        if len(parts) == 5 and parts[1] in STANDING_TABLES and parts[3] == snaps.get(parts[1]) and size:
            want[key] = size
    return want


def withheld(path: str = WITHHELD) -> set[str]:
    """Files taken down and kept down (data/display/withheld.txt)."""
    try:
        with open(path, encoding="utf-8") as fh:
            return {ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")}
    except FileNotFoundError:
        return set()


def fuel_case(col: str) -> str:
    whens = " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in FUEL_GROUP.items())
    return f"CASE lower(trim(coalesce({col}, ''))) {whens} ELSE 'other' END"


def day_sql(root: str) -> str:
    """One row per region and 5-minute interval of the days asked for (table `days`)."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    fuel_expr = fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    return f"""
WITH price AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, RRP AS price FROM {p('DISPATCHPRICE')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID ORDER BY LASTCHANGED DESC) = 1),
rs AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, TOTALDEMAND AS demand, -NETINTERCHANGE AS net_imports
  FROM {p('DISPATCHREGIONSUM')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID ORDER BY LASTCHANGED DESC) = 1),
scada AS (
  SELECT SETTLEMENTDATE AS t, DUID, SCADAVALUE AS mw FROM {p('DISPATCH_UNIT_SCADA')}
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID ORDER BY LASTCHANGED DESC) = 1),
gens AS (
  SELECT DUID, GENSETID FROM {p('DUALLOC')}
  QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
fuel AS (
  SELECT DUID, {fuel_expr} AS grp
  FROM gens JOIN (SELECT DISTINCT GENSETID, CO2E_ENERGY_SOURCE FROM {p('GENUNITS')}) g USING (GENSETID)
  GROUP BY DUID),
units AS (
  SELECT s.t, s.mw, d.REGIONID AS region, d.DISPATCHTYPE AS dtype, coalesce(f.grp, 'other') AS grp
  FROM scada s
  JOIN {p('DUDETAILSUMMARY')} d ON d.DUID = s.DUID AND s.t >= d.START_DATE AND s.t < d.END_DATE
  LEFT JOIN fuel f ON f.DUID = s.DUID
  QUALIFY row_number() OVER (PARTITION BY s.t, s.DUID ORDER BY d.START_DATE DESC) = 1),
out AS (
  SELECT t, region,
         {", ".join(f"sum(CASE WHEN dtype <> 'LOAD' AND grp = '{g}' THEN greatest(mw, 0) ELSE 0 END) AS {g}" for g in GROUPS)},
         sum(CASE WHEN dtype = 'LOAD' THEN -greatest(mw, 0) WHEN dtype = 'BIDIRECTIONAL' THEN least(mw, 0) ELSE 0 END) AS charging,
         count(*) AS units
  FROM units GROUP BY 1, 2)
SELECT CAST(price.t - INTERVAL 1 MINUTE AS DATE) AS day, price.t, price.region, price.price, rs.demand, rs.net_imports,
       {", ".join(f"out.{g}" for g in GROUPS)}, out.charging, out.units
FROM price JOIN rs USING (t, region) LEFT JOIN out USING (t, region)
WHERE CAST(price.t - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days) AND price.region IN ({", ".join(f"'{r}'" for r in REGIONS)})
ORDER BY region, t
"""


def rooftop_sql(root: str) -> str:
    p = f"read_parquet('{root}/parquet/ROOFTOP_PV_ACTUAL/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    return f"""
SELECT CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) AS day, INTERVAL_DATETIME AS t, REGIONID AS region, POWER AS mw
FROM {p}
WHERE REGIONID IN ({", ".join(f"'{r}'" for r in REGIONS)})
  AND CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
QUALIFY row_number() OVER (PARTITION BY INTERVAL_DATETIME, REGIONID
                           ORDER BY (upper(TYPE) = 'MEASUREMENT') DESC, LASTCHANGED DESC) = 1
ORDER BY region, t
"""


def r1(v):
    return None if v is None else round(float(v), 1)


def build_days(store_dir: str, days: list[date], built_at: str) -> tuple[dict[str, dict], list[dict]]:
    """{key: file content} for every complete region-day, and the skipped ones with their reasons."""
    import duckdb

    con = duckdb.connect()
    con.execute("CREATE TABLE days (day DATE)")
    con.executemany("INSERT INTO days VALUES (?)", [(d,) for d in days])
    root = os.path.abspath(store_dir)
    rows = con.execute(day_sql(root)).fetchall()
    cols = [d[0] for d in con.description]
    roof = con.execute(rooftop_sql(root)).fetchall()
    by: dict[tuple, list] = {}
    for r in rows:
        rec = dict(zip(cols, r))
        by.setdefault((rec["region"], rec["day"]), []).append(rec)
    rby: dict[tuple, list] = {}
    for day, t, region, mw in roof:
        rby.setdefault((region, day), []).append((t, mw))
    files, skipped = {}, []
    for region, short in REGIONS.items():
        for day in days:
            recs = by.get((region, day), [])
            rf = rby.get((region, day), [])
            reasons = []
            if len(recs) != 288:
                reasons.append(f"{len(recs)} of 288 price and demand intervals")
            elif any(r["units"] is None for r in recs):
                reasons.append(f"unit output missing in {sum(r['units'] is None for r in recs)} intervals")
            if reasons:
                skipped.append({"region": short, "day": day.isoformat(), "why": "; ".join(reasons)})
                continue
            start = datetime.combine(day, datetime.min.time()) + timedelta(minutes=5)
            files[f"day/{short}/{day.isoformat()}.json"] = {
                "region": region, "date": day.isoformat(), "time": TIME_NOTE,
                "interval_minutes": 5, "first_interval_end": start.isoformat(timespec="minutes"),
                "price": [round(float(r["price"]), 2) for r in recs],
                "demand": [r1(r["demand"]) for r in recs],
                "net_imports": [r1(r["net_imports"]) for r in recs],
                "output": {g: [r1(r[g]) for r in recs] for g in GROUPS},
                "charging": [r1(r["charging"]) for r in recs],
                "rooftop_solar": ({"interval_minutes": 30, "first_interval_end": (start + timedelta(minutes=25)).isoformat(timespec="minutes"),
                                   "mw": [r1(mw) for _, mw in rf]} if len(rf) == 48 else None),
                "notes": [] if len(rf) == 48 else ["AEMO's rooftop solar estimate for this day isn't stored yet; it comes with AEMO's monthly archive."],
                "units": "MW, except price in $/MWh",
                "source": SOURCE, "credit": credit(day.year), "licence": LICENCE, "built_at": built_at,
            }
    return files, skipped


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str], now: datetime | None = None,
        held: set[str] | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    listing = {}
    for t in INTERVAL_TABLES + STANDING_TABLES:
        listing.update(read_bucket.list(f"parquet/{t}/"))
    keys = raw_keys(listing, months)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda k: read_bucket.download(k, os.path.join(store_dir, *k.split("/"))), sorted(keys)))
    first = date.fromisoformat(months[0] + "-01")
    days = [first + timedelta(days=i) for i in range((market_today(now) - first).days + 1)
            if (first + timedelta(days=i)).strftime("%Y-%m") in months]
    files, skipped = build_days(store_dir, days, built_at) if keys else ({}, [])
    held = withheld() if held is None else held
    files = {k: v for k, v in files.items() if k not in held}

    site_before = site_bucket.list("")
    blobs = {k: (json.dumps(v, separators=(",", ":")) + "\n").encode() for k, v in files.items()}
    new_bytes = sum(len(b) for b in blobs.values()) - sum(site_before.get(k, 0) for k in blobs)
    if sum(site_before.values()) + new_bytes > SITE_GUARD_BYTES:
        raise SystemExit("the public bucket would pass its 5 GB guard; nothing written")
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda kv: site_bucket.put_bytes(kv[0], kv[1]), blobs.items()))

    on_hand = sorted(k for k in site_bucket.list("day/") if SITE_KEYS.match(k))
    index = {r: [k.split("/")[2][:-5] for k in on_hand if k.split("/")[1] == r] for r in REGIONS.values()}
    complete = set.intersection(*(set(v) for v in index.values())) if all(index.values()) else set()
    status = {"built_at": built_at, "latest_day": max(complete) if complete else None, "time": TIME_NOTE,
              "days_written": len(files), "skipped": skipped[-50:], "skipped_count": len(skipped),
              "source": SOURCE, "credit": credit(market_today(now).year)}
    site_bucket.put_bytes("index.json", (json.dumps({"built_at": built_at, "regions": index}, separators=(",", ":")) + "\n").encode())
    site_bucket.put_bytes("status.json", (json.dumps(status, separators=(",", ":")) + "\n").encode())

    extra = sorted(k for k in site_bucket.list("") if not SITE_KEYS.match(k))
    record = {"built_at": built_at, "months": months, "raw_files": len(keys), "raw_bytes": sum(keys.values()),
              "days_written": len(files), "bytes_written": sum(len(b) for b in blobs.values()),
              "skipped": skipped, "latest_day": status["latest_day"], "days_on_hand": len(on_hand),
              "site_bytes_before": sum(site_before.values()), "extra_files": extra}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record.json"), "w") as fh:
        json.dump(record, fh, indent=1, default=str)
    if extra:
        raise SystemExit(f"the public bucket holds {len(extra)} file(s) the build doesn't make: {extra[:10]}")
    return record


def main(argv=None) -> int:
    import argparse

    from aemo import r2

    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--months", default="recent")
    p.add_argument("--store", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    months = months_for(a.months, market_today())
    read = r2.R2Bucket.from_env()
    key, secret = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not key or not secret:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    site = r2.R2Bucket(key, secret, bucket=SITE_BUCKET)
    rec = run(read, site, a.store, a.out, months)
    print(f"months {', '.join(months)}: read {rec['raw_files']} files ({rec['raw_bytes'] / 1e6:.1f} MB); "
          f"wrote {rec['days_written']} region-days ({rec['bytes_written'] / 1e6:.2f} MB); skipped {len(rec['skipped'])}; "
          f"latest complete day {rec['latest_day']}; {rec['days_on_hand']} region-days on hand")
    for s in rec["skipped"][-20:]:
        print(f"  skipped {s['region']} {s['day']}: {s['why']}")
    return 0
