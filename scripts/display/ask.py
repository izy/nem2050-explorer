"""The question box's tables (the /ask page): worked out ahead of time, so a visitor's question is answered in
their own browser from a few small files, and nothing they choose reaches a database or leaves their browser.

Built from the data site's own files where they exist, so the answers match its charts:

  - ask/region/<region>/<year>.json, for each month:
      * from price/<region>/<month>.json: the days with a complete day of prices, the sum of their plain
        5-minute averages, and the sums for the price weighted by demand (settlement prices: half-hourly
        before 1 October 2021), as on the prices page;
      * from the day files (day/<region>/<day>.json, which begin in November 2010 and leave out incomplete
        days): the 5-minute intervals, the sum of their prices, and how many prices were below $0, above
        $300, or at the market price cap in force (AEMO's MARKET_PRICE_THRESHOLDS); the energy from each
        fuel and from rooftop solar (where AEMO's estimate is on hand for the day); and, in 1% steps, the
        intervals and the sum of their prices by wind farms', solar farms' and both together's output as a
        share of the region's demand and of their capacity on the day (ask/fleet.json, from record.py).
        Intervals with no output figures in AEMO's records are left out of the energy and the shares.
  - ask/link/<link>/<year>.json, for each month: each interconnector's energy each way and the intervals
    in which it was at its limit, from AEMO's interconnector results read as the link files read them
    (one copy of each interval, intervention runs left out).
  - ask/index.json: what's on hand, for the page's lists.
  - ask/stations/<year>.json and ask/fleet.json are written by record.py, from its reading of each unit's output.

A month is rebuilt whole; the other months already in a year's file are kept.

    rec = run(read_bucket, site_bucket, store_dir, out_dir, months)   # months None: every month on hand
"""
from __future__ import annotations

import bisect
import json
import math
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from . import build

SHARES = ("wind", "solar", "both")
BASES = ("demand", "capacity")
HIGH = 300.0          # "above $300 per MWh"
AT_LIMIT_MW = 1.0     # a flow within this of its limit counts as at the limit
THRESHOLDS = "MARKET_PRICE_THRESHOLDS"
LINK_TABLE = "DISPATCHINTERCONNECTORRES"
SOURCE = ("AEMO NEMWEB: DISPATCHPRICE, DISPATCHREGIONSUM, DISPATCH_UNIT_SCADA, ROOFTOP_PV_ACTUAL, MARKET_PRICE_THRESHOLDS; "
          "before 1 October 2021 also TRADINGPRICE, TRADINGREGIONSUM; registration: DUDETAILSUMMARY, DUALLOC, GENUNITS")
LINK_SOURCE = "AEMO NEMWEB: DISPATCHINTERCONNECTORRES"
LICENCE = ("Calculations: NEM 2050 explorer, CC BY 4.0, from AEMO's figures as published, used under AEMO's copyright permission.")
METHOD = (
    "For each month: pdays, p5: the days with a complete day of prices and the sum of their plain 5-minute averages; pe, e: the "
    "sum of the price weighted by demand times the demand, and of the demand (MWh), as on the prices page (half-hourly "
    "settlement prices before 1 October 2021). From the day files (complete days from November 2010): days; n, psum: the "
    "5-minute intervals and the sum of their prices; neg, high, cap: the intervals with a price below $0, above $300, and at "
    "the market price cap in force; nout: the intervals with output figures; mwh: the energy from each fuel; roof, rdays: "
    "rooftop solar's energy and the days AEMO's estimate is on hand for; share: for wind farms, solar farms and both, the "
    "intervals and the sum of their prices in 1% steps of their output as a share of the region's demand, and of their "
    "capacity on the day ([step, intervals, sum of prices]; step 100 is 100% or more). Demand is AEMO's dispatch demand, "
    "which leaves out rooftop solar.")
LINK_METHOD = (
    "For each month: n, the 5-minute intervals; fwd and back, the energy (MWh) carried from the first region to the second "
    "and back, from AEMO's dispatch target flow; at_fwd and at_back, the intervals in which it was carrying power that way "
    "and was within 1 MW of its limit that way. Intervention runs are left out.")


def standing(read_bucket, store_dir: str, table: str) -> bool:
    """Download a standing table's newest snapshot; False if there is none."""
    keys = [k for k in read_bucket.list(f"parquet/{table}/") if len(k.split("/")) == 5 and k.split("/")[3].startswith("snapshot=")]
    if not keys:
        return False
    snap = max(k.split("/")[3] for k in keys)
    for k in keys:
        if k.split("/")[3] == snap:
            read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
    return True


def price_caps(con, root: str) -> list[tuple[datetime, float]]:
    """The market price cap from each date it took effect (the newest version of each)."""
    src = f"read_parquet('{root}/parquet/{THRESHOLDS}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    rows = con.execute(f"""SELECT EFFECTIVEDATE, VOLL FROM {src}
                           QUALIFY row_number() OVER (PARTITION BY EFFECTIVEDATE ORDER BY VERSIONNO DESC) = 1
                           ORDER BY EFFECTIVEDATE""").fetchall()
    return [(t, float(v)) for t, v in rows if v is not None]


def cap_at(caps: list[tuple[datetime, float]], t: datetime) -> float | None:
    i = bisect.bisect_right([c[0] for c in caps], t) - 1
    return caps[i][1] if i >= 0 else None


def fleet_at(steps: list, day: str) -> float:
    """A fleet's capacity on a day, from ask/fleet.json's steps ([date, MW from that date])."""
    i = bisect.bisect_right([s[0] for s in steps], day) - 1
    return float(steps[i][1]) if i >= 0 else 0.0


def step(x: float, base: float) -> int:
    return max(0, min(100, math.floor(100 * x / base)))


def region_month(days: list[dict], price: dict | None, caps: list[tuple[datetime, float]], fleet: dict[str, list]) -> dict:
    """One region-month's sums from its day files and its price file."""
    rec: dict = {"pdays": 0, "p5": 0.0, "pe": 0.0, "e": 0.0}
    if price:
        for avg5, w, e in zip(price.get("avg5") or [], price.get("weighted") or [], price.get("energy") or []):
            if avg5 is not None:
                rec["pdays"] += 1
                rec["p5"] += avg5
            if w is not None and e is not None:
                rec["pe"] += w * e
                rec["e"] += e
    n = cents = neg = high = at_cap = nout = rdays = 0
    mwh = {g: 0.0 for g in build.GROUPS}
    roof = 0.0
    acc = {k: {b: defaultdict(lambda: [0, 0]) for b in BASES} for k in SHARES}
    for d in sorted(days, key=lambda x: x["date"]):
        start = datetime.fromisoformat(d["first_interval_end"])
        missing = set(d.get("output_missing") or [])
        cap_w, cap_s = fleet_at(fleet.get("wind", []), d["date"]), fleet_at(fleet.get("solar", []), d["date"])
        out = d["output"]
        for i, p in enumerate(d["price"]):
            if p is None:
                continue
            c = round(p * 100)
            n += 1
            cents += c
            neg += p < 0
            high += p > HIGH
            cap = cap_at(caps, start + timedelta(minutes=5 * i))
            at_cap += cap is not None and p >= cap - 0.005
            if i in missing or any(out[g][i] is None for g in build.GROUPS):
                continue
            nout += 1
            for g in build.GROUPS:
                mwh[g] += out[g][i] / 12
            w, s, dem = out["wind"][i], out["solar"][i], d["demand"][i]
            for k, x, capx in (("wind", w, cap_w), ("solar", s, cap_s), ("both", w + s, cap_w + cap_s)):
                for b, base in (("demand", dem), ("capacity", capx)):
                    if base and base > 0:
                        a = acc[k][b][step(x, base)]
                        a[0] += 1
                        a[1] += c
        rf = d.get("rooftop_solar")
        if rf and len(rf.get("mw") or []) == 48 and all(v is not None for v in rf["mw"]):
            rdays += 1
            roof += sum(rf["mw"]) / 2
    rec.update({"p5": round(rec["p5"], 2), "pe": round(rec["pe"], 1), "e": round(rec["e"], 1),
                "days": len(days), "n": n, "psum": round(cents / 100, 2), "neg": neg, "high": high, "cap": at_cap, "nout": nout,
                "mwh": {g: round(v, 1) for g, v in mwh.items()}, "roof": round(roof, 1), "rdays": rdays,
                "share": {k: {b: [[s, a[0], round(a[1] / 100, 2)] for s, a in sorted(acc[k][b].items())] for b in BASES} for k in SHARES}})
    return rec


def month_days(m: str) -> tuple[date, date]:
    first = date.fromisoformat(f"{m}-01")
    return first, (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def next_month(m: str) -> str:
    y, mo = map(int, m.split("-"))
    return f"{y + (mo == 12)}-{mo % 12 + 1:02d}"


def link_sql(root: str, parts: list[str], m: str) -> str:
    src = "read_parquet([" + ", ".join(f"'{root}/parquet/{LINK_TABLE}/*/month={p}/*.parquet'" for p in parts) + "], hive_partitioning=true, union_by_name=true)"
    first, last = month_days(m)
    return f"""
WITH ic AS (
  SELECT SETTLEMENTDATE AS t, INTERCONNECTORID AS id, MWFLOW AS flow, EXPORTLIMIT AS xl, IMPORTLIMIT AS il FROM {src}
  WHERE INTERVENTION = 0
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, INTERCONNECTORID {build.newest(root, LINK_TABLE)}) = 1)
SELECT id, count(*) AS n, sum(greatest(flow, 0)) / 12 AS fwd, -sum(least(flow, 0)) / 12 AS back,
       count(*) FILTER (WHERE flow > 0 AND flow >= xl - {AT_LIMIT_MW}) AS at_fwd,
       count(*) FILTER (WHERE flow < 0 AND flow <= il + {AT_LIMIT_MW}) AS at_back
FROM ic WHERE CAST(t - INTERVAL 1 MINUTE AS DATE) BETWEEN DATE '{first}' AND DATE '{last}'
GROUP BY id ORDER BY id"""


def get_json(bucket, key: str):
    try:
        return json.loads(bucket.get_bytes(key))
    except Exception:  # noqa: BLE001 - a file not there yet
        return None


def write_years(site_bucket, prefix: str, built: dict[str, dict], common: dict) -> tuple[list[str], int]:
    """Merge rebuilt months ({month: rec}) into <prefix>/<year>.json, keeping the year's other months."""
    keys, size = [], 0
    for y in sorted({m[:4] for m in built}):
        key = f"{prefix}/{y}.json"
        old = get_json(site_bucket, key) or {}
        months = dict(old.get("months") or {})
        months.update({m: v for m, v in built.items() if m[:4] == y})
        doc = {**common, "year": int(y), "months": {m: months[m] for m in sorted(months)}}
        blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(key, blob)
        keys.append(key)
        size += len(blob)
    return keys, size


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str] | None = None, now: datetime | None = None) -> dict:
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    con = duckdb.connect()
    caps = price_caps(con, root) if standing(read_bucket, root, THRESHOLDS) else []
    fleet = (get_json(site_bucket, "ask/fleet.json") or {}).get("fleet", {})
    index = get_json(site_bucket, "index.json") or {}
    day_keys = sorted(k for k in site_bucket.list("day/") if build.SITE_KEYS.match(k))
    price_keys = sorted(k for k in site_bucket.list("price/") if build.SITE_KEYS.match(k))
    on_hand = sorted({k.split("/")[2][:7] for k in day_keys} | {k.split("/")[2][:7] for k in price_keys})
    todo = [m for m in on_hand if months is None or m in months]
    rec = {"built_at": built_at, "months": todo, "region_files": 0, "link_files": 0, "bytes_written": 0, "caps": len(caps)}

    # Regions: each month's day files and price file.
    pool = ThreadPoolExecutor(32)
    for region_id, short in build.REGIONS.items():
        built: dict[str, dict] = {}
        for m in todo:
            keys = [k for k in day_keys if k.startswith(f"day/{short}/{m}-")]
            days = [d for d in pool.map(lambda k: get_json(site_bucket, k), keys) if d]
            pkey = f"price/{short}/{m}.json"
            price = get_json(site_bucket, pkey) if pkey in price_keys else None
            if days or price:
                built[m] = region_month(days, price, caps, fleet.get(region_id, {}))
        common = {"region": region_id, "time": build.TIME_NOTE, "units": "$/MWh, MWh and counts of 5-minute intervals",
                  "method": METHOD, "source": SOURCE, "credit": build.credit(now.year), "licence": LICENCE, "built_at": built_at}
        keys, size = write_years(site_bucket, f"ask/region/{short}", built, common)
        rec["region_files"] += len(keys)
        rec["bytes_written"] += size
        print(f"  {short}: {len(built)} months", flush=True)
    pool.shutdown()

    # Interconnectors: AEMO's results, a month at a time (with the next month's first file, for the last interval).
    listing = read_bucket.list(f"parquet/{LINK_TABLE}/")
    parts: dict[str, list[str]] = defaultdict(list)
    for k, size in listing.items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
            parts[p[3].removeprefix("month=")].append(k)
    links: dict[str, dict[str, dict]] = defaultdict(dict)
    got: set[str] = set()
    for m in [x for x in todo if x in parts]:
        want = [x for x in (m, next_month(m)) if x in parts]
        for x in want:
            if x not in got:
                for k in parts[x]:
                    read_bucket.download(k, os.path.join(root, *k.split("/")))
                got.add(x)
        for lid, n, fwd, back, at_fwd, at_back in con.execute(link_sql(root, want, m)).fetchall():
            links[lid][m] = {"n": n, "fwd": round(fwd or 0.0, 1), "back": round(back or 0.0, 1), "at_fwd": at_fwd, "at_back": at_back}
        for x in list(got):
            if x <= m:
                for k in parts[x]:
                    try:
                        os.remove(os.path.join(root, *k.split("/")))
                    except FileNotFoundError:
                        pass
                got.discard(x)
    ends = {lid: (v.get("from"), v.get("to")) for v in (index.get("links") or {}).values() for lid in [v.get("id")] if lid}
    for lid, built in sorted(links.items()):
        frm, to = ends.get(lid, (None, None))
        common = {"link": lid, "from": frm, "to": to, "time": build.TIME_NOTE, "units": "MWh and counts of 5-minute intervals",
                  "method": LINK_METHOD, "source": LINK_SOURCE, "credit": build.credit(now.year), "licence": LICENCE, "built_at": built_at}
        keys, size = write_years(site_bucket, f"ask/link/{build.link_key(lid)}", built, common)
        rec["link_files"] += len(keys)
        rec["bytes_written"] += size

    rec["index"] = write_index(site_bucket, index, caps, built_at)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "ask-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec


def write_index(site_bucket, index: dict, caps: list[tuple[datetime, float]], built_at: str) -> dict:
    """ask/index.json: the months on hand for each region and link, the station years, the price caps, and the
    newest day, from the files themselves."""
    keys = site_bucket.list("ask/")
    regions, links = {}, {}
    for k in sorted(keys):
        p = k.split("/")
        if len(p) == 4 and p[1] in ("region", "link") and build.SITE_KEYS.match(k):
            doc = get_json(site_bucket, k) or {}
            ms = doc.get("months") or {}
            if p[1] == "region":
                r = regions.setdefault(p[2], {"days": [], "prices": []})
                r["days"] += [m for m, v in ms.items() if v.get("days")]
                r["prices"] += [m for m, v in ms.items() if v.get("pdays")]
            else:
                lk = links.setdefault(p[2], {"id": doc.get("link"), "from": doc.get("from"), "to": doc.get("to"), "months": []})
                lk["months"] += sorted(ms)
    span = lambda ms: {"first": min(ms), "last": max(ms)} if ms else {"first": None, "last": None}  # noqa: E731
    doc = {"built_at": built_at, "time": build.TIME_NOTE,
           "newest_day": (get_json(site_bucket, "status.json") or {}).get("latest_day"),
           "regions": {r: {"days": span(v["days"]), "prices": span(v["prices"]),
                           "missing_days": sorted(set(month_range(span(v["days"]))) - set(v["days"])),
                           "missing_prices": sorted(set(month_range(span(v["prices"]))) - set(v["prices"]))}
                       for r, v in sorted(regions.items())},
           "links": {k: {"id": v["id"], "from": v["from"], "to": v["to"], **span(v["months"]),
                         "missing": sorted(set(month_range(span(v["months"]))) - set(v["months"]))} for k, v in sorted(links.items())},
           "stations": sorted(int(k.split("/")[2][:4]) for k in keys if k.startswith("ask/stations/") and build.SITE_KEYS.match(k)),
           "caps": [[t.date().isoformat(), v] for t, v in caps]}
    site_bucket.put_bytes("ask/index.json", (json.dumps(doc, separators=(",", ":")) + "\n").encode())
    return {"regions": len(doc["regions"]), "links": len(doc["links"]), "stations": len(doc["stations"])}


def month_range(s: dict) -> list[str]:
    if not s.get("first"):
        return []
    out, m = [], s["first"]
    while m <= s["last"]:
        out.append(m)
        m = next_month(m)
    return out
