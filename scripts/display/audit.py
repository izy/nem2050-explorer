"""Audit part A: automatic checks of the data site's public files (docs: the ops repo's audit-part-a.md).

Reads the public bucket and writes audit/latest.json and audit/<date>.json there: each check, pass or fail, counts
and the tolerance used. The log and the files hold counts, dates and pass or fail, never AEMO's figures.

  coverage    every day (regions from 1 Nov 2010; prices and links from July 2009 or a link's first day) has a file
              or is one of AEMO's own gaps; nulls inside the day files counted against AEMO's listed gaps
  balance     output by fuel + net imports + charging (negative) against demand, each region-interval sampled;
              the gap's spread per region, and the intervals beyond the published tolerance
              (data/display/audit-tolerances.json, set from the full history's 99.9th percentile)
  limits      prices between the market floor and the cap in force; flows within their limits (within 1 MW)
  agreement   the summaries against the price and day files; price files against day files; curtailment's and
              the record's totals against their own parts
  recomputed  random region-days, link-days and region-months of prices rebuilt from AEMO's raw tables with the
              build's own code (build.py), against the published files: exact match, field by field
  monthly     each region's monthly price file (monthly/<region>.json, for long periods) against the months worked
              out afresh from every price file: exact match, field by field
  long_periods  random periods of two months to fifteen years asked of the live MCP server (whole months from the
              monthly files), against the same periods worked out day by day from the price files: exact match
  rebids      the newest trading day with rebids is no more than a day behind, and the offers in force worked out from it agree with
              AEMO's own final bids
  statistics  two random units of every month: their published statistics against the same sums worked out now from
              their bid files and the month's prices, so statistics left behind by a rebuild of the bid files show up
  qed, aer    the summaries against AEMO's quarterly figures, and the monthly price files against the AER's monthly
              prices weighted by demand (data/display/qed-reference.csv, aer-reference.csv): within 0.5%
  change      what the daily update recorded over the last 31 days (runs/daily/ in the private bucket): AEMO
              refusals, format surprises, late or missing files, and the monthly archive's differences from the
              daily files (AEMO's revisions). Recorded, not a pass or fail; counts and summaries only.

    rec = run(site_bucket, out_dir, mode="daily" | "full")
"""
from __future__ import annotations

import json
import math
import os
import random
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from . import build

FLOOR = -1000.0                # the market price floor, $/MWh, throughout the period
LIMIT_MW = 1.0                 # a flow within this of its limit is within it
SAMPLE_RECENT, SAMPLE_PAST = 31, 40
TOLERANCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "audit-tolerances.json")
BALANCE_SHARE = 0.005          # balance passes while under 0.5% of intervals are beyond the tolerance


def get_json(bucket, key: str):
    try:
        return json.loads(bucket.get_bytes(key))
    except Exception:  # noqa: BLE001 - a missing file is counted where it matters
        return None


def days_between(a: str, b: str) -> list[str]:
    d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
    return [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]


def months_between(a: str, b: str) -> list[str]:
    out, y, m = [], int(a[:4]), int(a[5:7])
    while f"{y}-{m:02d}" <= b[:7]:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


# ---- coverage ----
def coverage(listing: dict, index: dict, latest: str) -> dict:
    gaps = set((index.get("gaps") or {}).keys())
    out = {"regions": {}, "prices": {}, "links": {}, "unaccounted": 0}
    for short in build.REGIONS.values():
        have = {k.split("/")[2][:-5] for k in listing if k.startswith(f"day/{short}/") and build.SITE_KEYS.match(k)}
        want = days_between("2010-11-01", latest)
        miss = [d for d in want if d not in have]
        out["regions"][short] = {"expected": len(want), "present": len(have & set(want)), "missing": miss[:20], "missing_count": len(miss)}
        out["unaccounted"] += len(miss)
        pm = {k.split("/")[2][:-5] for k in listing if k.startswith(f"price/{short}/") and build.SITE_KEYS.match(k)}
        wantm = months_between("2009-07", latest[:7])
        missm = [m for m in wantm if m not in pm]
        out["prices"][short] = {"expected": len(wantm), "present": len(pm & set(wantm)), "missing": missm[:20]}
        out["unaccounted"] += len(missm)
    for key, v in (index.get("links") or {}).items():
        have = {k.split("/")[2][:-5] for k in listing if k.startswith(f"link/{key}/") and build.SITE_KEYS.match(k)}
        first, last = v.get("first"), v.get("last")
        if not first:
            continue
        want = days_between(first, last)
        miss = [d for d in want if d not in have]
        out["links"][key] = {"expected": len(want), "present": len(have & set(want)), "missing": miss[:20], "missing_count": len(miss)}
        out["unaccounted"] += len(miss)
    out["known_gap_days"] = sorted(gaps)
    out["pass"] = out["unaccounted"] == 0
    return out


# ---- one day file ----
def cap_on(caps: list, day: str) -> float | None:
    c = None
    for frm, v in caps:
        if frm <= day:
            c = v
    return c


def day_checks(d: dict, caps: list, gap_days: set) -> dict:
    """Nulls, prices outside the floor and cap, and the balance gap for each interval with every figure."""
    price, dem, imp, chg, out = d["price"], d["demand"], d.get("net_imports") or [], d.get("charging") or [], d["output"]
    cap = cap_on(caps, d["date"])
    nulls = {"price": sum(v is None for v in price), "demand": sum(v is None for v in dem)}
    missing = set(d.get("output_missing") or [])
    nulls["output"] = len(missing)
    nulls["output_unlisted"] = len(missing) if missing and d["date"] not in gap_days else 0
    outside = sum(1 for p in price if p is not None and (p < FLOOR - 0.005 or (cap is not None and p > cap + 0.005)))
    gaps = []
    for i in range(len(price)):
        if i in missing or dem[i] is None or i >= len(imp) or imp[i] is None or any(out[g][i] is None for g in build.GROUPS):
            continue
        c = chg[i] if i < len(chg) and chg[i] is not None else 0.0
        gaps.append(sum(out[g][i] for g in build.GROUPS) + imp[i] + c - dem[i])
    return {"nulls": nulls, "price_outside": outside, "gaps": gaps, "capped": cap is not None}


def link_checks(f: dict) -> dict:
    flow, ex, im = f.get("flow") or [], f.get("export_limit") or [], f.get("import_limit") or []
    beyond = beyond10 = n = 0
    most = 0.0
    for i, v in enumerate(flow):
        if v is None or i >= len(ex) or ex[i] is None or im[i] is None:
            continue
        n += 1
        over = max(v - ex[i], im[i] - v)
        if over > LIMIT_MW:
            beyond += 1
            beyond10 += over > 10
            most = max(most, over)
    return {"intervals": n, "beyond": beyond, "beyond_10": beyond10, "most_over": round(most, 1), "nulls": sum(v is None for v in flow)}


def spread(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    s = sorted(abs(v) for v in values)
    q = lambda p: s[min(len(s) - 1, int(p * len(s)))]  # noqa: E731
    return {"n": len(s), "median": round(q(0.5), 1), "p99": round(q(0.99), 1), "p999": round(q(0.999), 1), "max": round(s[-1], 1),
            "mean_signed": round(sum(values) / len(values), 1)}


# ---- agreement ----
def agree_day(day: dict, pfile: dict, srow: dict | None) -> list[str]:
    """Differences between one day file, its month's price file and its summary row; [] when they agree."""
    out = []
    i = (date.fromisoformat(day["date"]) - date.fromisoformat(pfile["first_day"])).days
    prices = [p for p in day["price"] if p is not None]
    if 0 <= i < len(pfile.get("avg5") or []) and pfile["avg5"][i] is not None and len(prices) == 288:
        if abs(sum(prices) / 288 - pfile["avg5"][i]) > 0.011:  # both to the cent: their averages can differ by a cent
            out.append("price file plain average")
        if abs(max(prices) - pfile["max5"][i]) > 0.0051 or abs(min(prices) - pfile["min5"][i]) > 0.0051:
            out.append("price file highest or lowest")
    if srow:
        if 0 <= i < len(pfile.get("avg5") or []) and srow.get("price_avg") != (round(pfile["avg5"][i], 2) if pfile["avg5"][i] is not None else None):
            out.append("summary plain average")
        dem = [v for v in day["demand"] if v is not None]
        if dem and srow.get("demand_avg") != round(sum(dem) / len(dem), 1):
            out.append("summary demand")
        b0 = (pfile.get("below_0") or [None] * (i + 1))[i] if 0 <= i else None
        want = b0 if b0 is not None else sum(1 for p in prices if p < 0)
        if srow.get("below_0") is not None and srow["below_0"] != want:
            out.append("summary prices below $0")
    return out


def agree_curtailment(doc: dict) -> list[str]:
    out = []
    for per in ("by_year", "by_financial_year"):
        for key, regions in (doc.get(per) or {}).items():
            for kind in doc.get("kinds") or []:
                parts = [r[kind]["curtailed_gwh"] for name, r in regions.items() if name not in ("NEM", "_months", "_to") and kind in r]
                nem = (regions.get("NEM") or {}).get(kind)
                if nem and abs(sum(parts) - nem["curtailed_gwh"]) > 0.05 * max(1, len(parts)):
                    out.append(f"{per} {key} {kind}")
    return out


def agree_built(doc: dict) -> list[str]:
    sums = defaultdict(float)
    for u in doc.get("units") or []:
        sums[(u["first_generated"][:4], u["kind"])] += u.get("added_mw") or 0.0
    out = []
    for y, kinds in (doc.get("by_year") or {}).items():
        for k, v in kinds.items():
            if abs(sums.get((y, k), 0.0) - v) > 1.0:
                out.append(f"{y} {k}")
    return out


# ---- recomputed from AEMO's raw tables ----
# Fields added to the build after some files were written, with the value an older file means by leaving them out.
ADDED_LATER = {"provisional": False, "output_timing": build.OUTPUT_TIMING}


STEP = 0.1  # the last digit the output and energy figures show (MW, MWh); prices show cents


def same(a, b) -> bool:
    """Equal, or numbers within one step of the last digit shown: adding up many units' output in a different order
    can land a total either side of a rounding boundary (floating-point sums), which is not a different figure."""
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= STEP + 1e-9
    return a == b


PRICE_FIELDS = {"price", "price_from", "price_to", "avg5", "max5", "min5", "weighted", "trading_price"}


def differences(published: dict | None, rebuilt: dict) -> list[str]:
    """The top-level fields that differ, leaving out when each was built (a field added later counts as its default)."""
    if published is None:
        return ["not published"]
    skip = {"built_at", "credit"}
    keys = (set(published) | set(rebuilt)) - skip
    get = lambda d, k: d.get(k, ADDED_LATER.get(k))  # noqa: E731
    exact = lambda x, y: json.dumps(x, sort_keys=True) == json.dumps(y, sort_keys=True)  # noqa: E731
    return sorted(k for k in keys if not (exact if k in PRICE_FIELDS else same)(get(published, k), get(rebuilt, k)))


def last_digit_steps(published: dict | None, rebuilt: dict) -> int:
    """How many numbers differ by exactly one step of the last digit (counted, not a difference)."""
    def count(a, b):
        if isinstance(a, list) and isinstance(b, list):
            return sum(count(x, y) for x, y in zip(a, b))
        if isinstance(a, dict) and isinstance(b, dict):
            return sum(count(a[k], b[k]) for k in a if k in b)
        return int(isinstance(a, (int, float)) and isinstance(b, (int, float)) and a != b)
    return 0 if published is None else sum(count(published.get(k), rebuilt.get(k)) for k in rebuilt if k not in ("built_at", "credit"))


def detail(a, b) -> dict | None:
    """How two values differ: for lists of numbers, how many positions and by how much at most; for a dict of
    lists, the same for each key that differs. Counts and sizes only, never the figures themselves."""
    def lists(x, y):
        if not isinstance(x, list) or not isinstance(y, list):
            return {"kind": "value"}
        n = sum(1 for u, v in zip(x, y) if u != v) + abs(len(x) - len(y))
        gaps = [abs(u - v) for u, v in zip(x, y) if isinstance(u, (int, float)) and isinstance(v, (int, float)) and u != v]
        return {"positions": n, "largest": round(max(gaps), 3) if gaps else None, "length": [len(x), len(y)]}
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: lists(a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
    return lists(a, b)


def recompute(read_bucket, site_bucket, store_dir: str, rng: random.Random, months_n: int = 2, days_n: int = 3, skip_newest: int = 2) -> dict:
    """Rebuilds a few random region-days, link-days and region-months from the raw tables and compares."""
    import shutil

    listing: dict[str, int] = {}
    for t in build.INTERVAL_TABLES + build.STANDING_TABLES:
        listing.update(read_bucket.list(f"parquet/{t}/"))
    months_on_hand = sorted({k.split("/")[3].removeprefix("month=") for k in listing if k.split("/")[1:2] == ["DISPATCH_UNIT_SCADA"]
                             and len(k.split("/")) == 5 and k.split("/")[3].startswith("month=")})
    # Whole months only, not the newest two (their days can still be replaced by AEMO's monthly archive).
    months = [m for m in months_on_hand if m >= "2010-11"]
    months = months[:len(months) - skip_newest]
    out = {"months": [], "compared": 0, "differ": [], "fields": defaultdict(int)}
    for m in rng.sample(months, min(months_n, len(months))):
        root = os.path.join(store_dir, m)
        keys = build.raw_keys(listing, [m])
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda k: read_bucket.download(k, os.path.join(root, *k.split("/"))), sorted(keys)))
        first = date.fromisoformat(m + "-01")
        all_days = [first + timedelta(days=i) for i in range(31) if (first + timedelta(days=i)).strftime("%Y-%m") == m]
        days = sorted(rng.sample(all_days[:-1], min(days_n, len(all_days) - 1)))
        files, _ = build.build_days(root, days, "audit", build.collected_rooftop(site_bucket, days))
        lfiles, _ = build.build_links(root, days, "audit")
        pfiles, _ = build.build_prices(root, all_days, "audit")
        out["months"].append(m)
        for key, doc in {**files, **lfiles, **pfiles}.items():
            pub, new = get_json(site_bucket, key), json.loads(json.dumps(doc))
            diff = differences(pub, new)
            out["compared"] += 1
            out["last_digit"] = out.get("last_digit", 0) + (last_digit_steps(pub, new) if not diff else 0)
            if diff:
                out["differ"].append([key, {f: detail((pub or {}).get(f), new.get(f)) for f in diff}])
                for f in diff:
                    out["fields"][f] += 1
        shutil.rmtree(root, ignore_errors=True)
        print(f"  recomputed {m}: {len(files)} region-days, {len(lfiles)} link-days, {len(pfiles)} region-months", flush=True)
    out["fields"] = dict(out["fields"])
    out["differ"] = out["differ"][:40]
    out["pass"] = out["compared"] > 0 and not out["fields"]
    return out


# ---- recalculated independently: the key price figures from AEMO's raw tables by separate code ----
INDEPENDENT_SQL = """
WITH p AS (
  SELECT SETTLEMENTDATE AS ts, REGIONID AS reg, RRP AS rrp, row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID ORDER BY {p_order}) AS k
  FROM read_parquet('{root}/parquet/DISPATCHPRICE/*/*/*.parquet', union_by_name=true) WHERE INTERVENTION = 0),
r AS (
  SELECT SETTLEMENTDATE AS ts, REGIONID AS reg, INITIALSUPPLY + coalesce(TOTALINTERMITTENTGENERATION, 0) AS nd,
         row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID ORDER BY {r_order}) AS k
  FROM read_parquet('{root}/parquet/DISPATCHREGIONSUM/*/*/*.parquet', union_by_name=true) WHERE INTERVENTION = 0)
SELECT p.reg, CAST(p.ts - INTERVAL 5 MINUTE AS DATE) AS d,
       sum(p.rrp * r.nd) / sum(r.nd) AS vwap, avg(p.rrp) AS mean, sum(CASE WHEN p.rrp < 0 THEN 1 ELSE 0 END) AS neg, count(*) AS n
FROM p JOIN r ON p.ts = r.ts AND p.reg = r.reg AND r.k = 1
WHERE p.k = 1
GROUP BY 1, 2
"""
SHORT = {"NSW1": "nsw", "QLD1": "qld", "SA1": "sa", "TAS1": "tas", "VIC1": "vic"}


def independent(read_bucket, site_bucket, store_dir: str, rng: random.Random, skip_newest: int = 2) -> dict:
    """For one random month since five-minute settlement, each region's daily price weighted by native demand, plain
    average and count below $0, worked out here from the raw tables with code written apart from the build's, against
    the published price files (to the cent; counts exactly). A method error in the build shows here; the recomputation
    with the build's own code can't catch one."""
    import shutil

    import duckdb

    listing = {}
    for t in ("DISPATCHPRICE", "DISPATCHREGIONSUM"):
        listing.update(read_bucket.list(f"parquet/{t}/"))
    months = sorted({k.split("/")[3].removeprefix("month=") for k in listing if len(k.split("/")) == 5 and k.split("/")[3].startswith("month=")})
    months = [m for m in months if m >= "2021-10"]
    months = months[:len(months) - skip_newest]
    if not months:
        return {"pass": True, "note": "no whole month on hand to recalculate"}
    m = rng.choice(months)
    root = os.path.join(store_dir, "independent")
    for k, size in listing.items():
        if f"/month={m}/" in k and size:
            read_bucket.download(k, os.path.join(root, *k.split("/")))
    con = duckdb.connect()
    def order(table):
        cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{root}/parquet/{table}/*/*/*.parquet', union_by_name=true)").fetchall()}
        return "LASTCHANGED DESC" if "LASTCHANGED" in cols else "SETTLEMENTDATE"
    rows = con.execute(INDEPENDENT_SQL.format(root=root, p_order=order("DISPATCHPRICE"), r_order=order("DISPATCHREGIONSUM"))).fetchall()
    shutil.rmtree(root, ignore_errors=True)
    out = {"month": m, "region_days": 0, "differ": []}
    files = {}
    for reg, d, vwap, mean, neg, n in rows:
        if d.strftime("%Y-%m") != m or n != 288 or reg not in SHORT:
            continue
        key = f"price/{SHORT[reg]}/{m}.json"
        if key not in files:
            files[key] = get_json(site_bucket, key)
        f = files[key]
        if not f:
            continue
        i = d.day - 1
        out["region_days"] += 1
        got = (f["weighted"][i], f["avg5"][i], (f.get("below_0") or [None] * 31)[i])
        bad = []
        if got[0] is None or abs(got[0] - vwap) > 0.006:
            bad.append("weighted")
        if got[1] is None or abs(got[1] - mean) > 0.006:
            bad.append("plain average")
        if got[2] is not None and got[2] != neg:
            bad.append("below $0")
        if bad:
            out["differ"].append([f"{SHORT[reg]} {d.isoformat()}", bad])
    out["differ"] = out["differ"][:20]
    out["pass"] = out["region_days"] > 0 and not out["differ"]
    return out


# ---- AEMO's quarterly report: fuel by fuel ----
QED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "qed-reference.csv")


def qed_check(site_bucket, path: str = QED, tolerance: float = 0.005) -> dict:
    """Each quarter's average output by fuel and region from the summaries against AEMO's Quarterly Energy Dynamics
    figures written into data/display/qed-reference.csv (quarter, region, fuel, average_mw, source). Passes when every
    figure is within 0.5% or 1 MW. Recorded only while the file holds no figures."""
    import csv

    try:
        refs = list(csv.DictReader(open(path, newline="")))
    except FileNotFoundError:
        refs = []
    refs = [r for r in refs if r.get("average_mw")]
    if not refs:
        return {"pass": True, "note": "no QED figures written in yet", "compared": 0}
    out = {"compared": 0, "outside": []}
    cache = {}
    for r in refs:
        y, q = int(r["quarter"][:4]), int(r["quarter"][-1])
        months = [f"{y}-{mm:02d}" for mm in range(3 * q - 2, 3 * q + 1)]
        regions = list(SHORT.values()) if r["region"].lower() == "nem" else [r["region"].lower()]
        total_mwh, hours = 0.0, 0
        for reg in regions:
            key = f"summary/{reg}/{y}.json"
            if key not in cache:
                cache[key] = get_json(site_bucket, key)
            sdoc = cache[key]
            if not sdoc:
                continue
            for i, d in enumerate(sdoc["dates"]):
                if d[:7] in months:
                    v = (sdoc["mwh"].get(r["fuel"]) or [None] * (i + 1))[i]
                    total_mwh += v or 0.0
                    if reg == regions[0]:
                        hours += 24
        ours = total_mwh / hours if hours else None
        out["compared"] += 1
        want = float(r["average_mw"])
        if ours is None or abs(ours - want) > max(1.0, tolerance * abs(want)):
            out["outside"].append([r["quarter"], r["region"], r["fuel"], round(ours, 1) if ours is not None else None, want])
    out["pass"] = not out["outside"]
    return out


AER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "aer-reference.csv")


def aer_check(site_bucket, path: str = AER, tolerance: float = 0.005) -> dict:
    """Months' prices weighted by demand (the monthly price files) against the AER's monthly figures written into
    data/display/aer-reference.csv (month, region, weighted, source). Passes when every one is within 0.5%, the launch
    rule; records the largest difference as a percentage, and the months outside, never the figures."""
    import csv

    try:
        refs = [r for r in csv.DictReader(open(path, newline="")) if r.get("weighted")]
    except FileNotFoundError:
        refs = []
    if not refs:
        return {"pass": True, "note": "no AER figures written in yet", "compared": 0}
    docs, out, worst = {}, {"compared": 0, "outside": []}, 0.0
    for r in refs:
        reg = r["region"].lower()
        if reg not in docs:
            docs[reg] = get_json(site_bucket, f"monthly/{reg}.json")
        d = docs[reg]
        ours = d["weighted"][d["months"].index(r["month"])] if d and r["month"] in d.get("months", []) else None
        want = float(r["weighted"])
        out["compared"] += 1
        if ours is None:
            out["outside"].append([r["month"], reg, "missing"])
            continue
        diff = abs(ours - want) / abs(want)
        worst = max(worst, diff)
        if diff > tolerance:
            out["outside"].append([r["month"], reg, f"{100 * diff:.2f}%"])
    out["largest_difference_pct"] = round(100 * worst, 3)
    out["pass"] = not out["outside"]
    return out


# ---- what changed: the daily update's own records ----
def change(read_bucket, days: int = 31, today: date | None = None) -> dict:
    """The daily update's records (runs/daily/<YYYY-MM>/<run id>.json) for runs whose market day is in the last `days`."""
    keys = [k for k in read_bucket.list("runs/daily/") if k.endswith(".json") and len(k.split("/")) == 4]
    order = lambda k: (k.split("/")[2], int(re.sub(r"\D", "", k.split("/")[3]) or 0))  # noqa: E731
    keys = sorted(keys, key=order)[-4 * days:]  # a few runs a day at most
    today = today or (datetime.now(timezone.utc) + timedelta(hours=10)).date()
    since = (today - timedelta(days=days)).isoformat()
    out = {"days": days, "runs": 0, "failed_runs": [], "refusals": [], "surprises": [], "problems": 0, "monthly": []}
    for k in keys:
        r = get_json(read_bucket, k)
        if not isinstance(r, dict):
            continue
        day = r.get("market_date") or k.split("/")[2]
        if day < since:
            continue
        out["runs"] += 1
        if r.get("exit_code") not in (0, None):
            out["failed_runs"].append([day, r.get("exit_code")])
        if r.get("refused"):
            out["refusals"].append(day)
        for sp in r.get("surprises") or []:
            out["surprises"].append([day, sp.get("table") if isinstance(sp, dict) else str(sp)[:80]])
        out["problems"] += len(r.get("problems") or [])
        for m in r.get("monthly") or []:
            if m.get("skipped"):
                continue
            out["monthly"].append({"day": day, "month": m.get("month"), "summary": (m.get("summary") or "")[:200],
                                   "problems": len(m.get("problems") or []), "surprises": len(m.get("surprises") or [])})
    out["pass"] = True
    out["note"] = "What AEMO's files did, as the daily update recorded it: recorded, not a pass or fail."
    return out


# ---- the run ----
def monthly_check(site_bucket, latest: str | None, pool) -> dict:
    """Each region's monthly price file against the same months worked out afresh from every price file's daily figures
    (which the agreement check ties to the day files): every field must match exactly."""
    from . import summary
    out, bad = {}, []
    keys = sorted(k for k in site_bucket.list("price/") if build.SITE_KEYS.match(k))
    for region_id, short in build.REGIONS.items():
        pk = [k for k in keys if k.startswith(f"price/{short}/")]
        if not pk:
            continue
        prices = {k.split("/")[2][:-5]: p for k, p in zip(pk, pool.map(lambda k: get_json(site_bucket, k), pk)) if p}
        doc = get_json(site_bucket, f"monthly/{short}.json")
        if not doc:
            bad.append([short, "no monthly file"])
            continue
        want = summary.monthly(prices, latest)
        diff = [k for k in summary.MONTHLY_FIELDS if doc.get(k) != want.get(k)]
        if doc.get("newest_complete_day") != latest:
            diff.append("newest_complete_day")
        months = [m for i, m in enumerate(want["months"])
                  if any((doc.get(k) or [None] * (i + 1))[i:i + 1] != want[k][i:i + 1] for k in ("days", "weighted", "average", "highest", "lowest", "below_0"))]
        out[short] = {"months": len(want["months"]), "fields_differing": diff, "months_differing": months[:12]}
        if diff:
            bad.append([short, diff])
    return {"by_region": out, "differing": bad, "pass": bool(out) and not bad,
            "note": "Each region's monthly/<region>.json against the months worked out afresh from every price file: an exact match is required."}


PER_DAY = 288


def expected_range(prices: dict[str, dict], frm: str, to: str, newest: str | None) -> dict:
    """A period's price figures worked out day by day from the price files, as the MCP server works them out (whole
    numbers of cents and tenths of a MWh, JavaScript rounding)."""
    from . import summary
    we = e10 = a100 = days = below = counted = 0
    hi, lo, pending = None, None, []
    for m in sorted(prices):
        f = prices[m]
        first = date.fromisoformat(f["first_day"])
        for i in range(f["days"]):
            d = (first + timedelta(days=i)).isoformat()
            if d < frm or d > to or f["avg5"][i] is None or (newest and d > newest):
                continue
            days += 1
            a100 += summary.cents(f["avg5"][i])
            hi = f["max5"][i] if hi is None else max(hi, f["max5"][i])
            lo = f["min5"][i] if lo is None else min(lo, f["min5"][i])
            if f["weighted"][i] is not None and f["energy"][i]:
                we += summary.cents(f["weighted"][i]) * summary.tenths(f["energy"][i])
                e10 += summary.tenths(f["energy"][i])
            else:
                pending.append(d)
            if f.get("below_0") and f["below_0"][i] is not None:
                below += f["below_0"][i]
                counted += 1
    r2 = lambda v: summary.js_round(v, 2)  # noqa: E731
    out = {"days": days, "weighted": r2(we / e10 / 100) if e10 else None, "average": r2(a100 / days / 100) if days else None,
           "highest": hi, "lowest": lo, "below_0_share_pct": r2(100 * below / (counted * PER_DAY)) if counted else None,
           "native_demand_mwh": summary.js_round(e10 / 10, 1) if e10 else None}
    if pending:
        out["weighted_pending"] = pending
    return out


def period_question(region: str, frm: str, to: str) -> dict:
    """What the prices tool is asked for one period: by the month, whose answer carries the whole period's figures (the tool's
    own default is every 5-minute price, which carries none)."""
    return {"region": region, "from": frm, "to": to, "detail": "monthly"}


def whole_period(answer: dict | None) -> dict:
    """The whole period's figures in a prices answer (one row a region)."""
    whole = (answer or {}).get("whole_period") or [{}]
    return whole[0] if len(whole) == 1 else {}


def mcp_prices(url: str, region: str, frm: str, to: str) -> dict:
    """The live MCP server's prices answer (structuredContent) for one period."""
    return mcp_tool(url, "prices", period_question(region, frm, to))


def mcp_tool(url: str, name: str, arguments: dict) -> dict:
    """The live MCP server's answer (structuredContent) to one question; an answer that is an error raises."""
    import urllib.request
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                                          "User-Agent": "nemdata-audit", "X-Nemdata-Test": "audit"})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()
    if text.lstrip().startswith("event:") or text.lstrip().startswith("data:"):
        text = next(line[5:] for line in text.splitlines() if line.startswith("data:"))
    res = json.loads(text).get("result") or {}
    if res.get("isError"):
        raise RuntimeError((res.get("content") or [{}])[0].get("text", "an error"))
    return res.get("structuredContent") or {}


LONG_FIELDS = ("days", "weighted", "average", "highest", "lowest", "below_0_share_pct", "native_demand_mwh", "weighted_pending")


def long_ranges(site_bucket, latest: str | None, rng: random.Random, pool, url: str | None, ask=mcp_prices, per_region: int = 2) -> dict:
    """Periods of two months to fifteen years, starting and ending part way through a month, asked of the live MCP server
    (whole months from the monthly files) and worked out day by day from the price files: they must match exactly."""
    if not url or not latest:
        return {"pass": True, "note": "not run here (no MCP address or no newest day)", "periods": []}
    keys = sorted(k for k in site_bucket.list("price/") if build.SITE_KEYS.match(k))
    periods, bad = [], []
    for short in build.REGIONS.values():
        pk = [k for k in keys if k.startswith(f"price/{short}/")]
        if len(pk) < 3:
            continue
        prices = {k.split("/")[2][:-5]: p for k, p in zip(pk, pool.map(lambda k: get_json(site_bucket, k), pk)) if p}
        first, last = date.fromisoformat(min(prices) + "-01"), date.fromisoformat(latest)
        for n in range(per_region):
            span_days = rng.choice((62, 365, 1830, 5500)) if n else rng.randint(40, 400)
            end = last - timedelta(days=rng.randint(0, 60))
            start = max(first, end - timedelta(days=span_days))
            frm, to = (start + timedelta(days=rng.randint(1, 12))).isoformat(), end.isoformat()
            want = expected_range(prices, frm, to, latest)
            try:
                got = ask(url, short, frm, to)
            except Exception:  # noqa: BLE001 - once more after a pause, for a passing network fault
                import time
                time.sleep(5)
                try:
                    got = ask(url, short, frm, to)
                except Exception as e:  # noqa: BLE001
                    bad.append([short, frm, to, f"no answer: {type(e).__name__}: {e}"])
                    continue
            whole = whole_period(got.get("answer"))
            if not whole:   # an answer with no whole-period figures is the check's own fault, not a wrong figure: say which
                bad.append([short, frm, to, "the answer had no figures for the whole period"])
                continue
            diff = [k for k in LONG_FIELDS if whole.get(k) != want.get(k)]  # the fields, never the figures
            periods.append({"region": short, "from": frm, "to": to, "rows_by": (got.get("answer") or {}).get("rows_by"), "differing": diff})
            if diff:
                bad.append([short, frm, to, diff])
    return {"periods": periods, "differing": bad, "pass": bool(periods) and not bad,
            "note": "Long periods asked of the live MCP server against the same periods worked out day by day from the price files: an exact match is required."}


# ---- the 5-minute price setters: a file for every month, and the live answer for a day of the newest month and of another ----
SETTER_DAYS_A_PAGE = 4   # nemdata/src/mcp.js SETTER_DAYS_PER_PAGE


def price_setters(site_bucket, listing, rng: random.Random, url: str | None, ask=mcp_tool) -> dict:
    """setters/units/ (which units' offers set the price) has every month setters/day/ (which fuels' did) has; and, asked of the live
    MCP server, a day in the newest month and one in a month picked at random come back with every interval the records have."""
    held = {tuple(k.split("/")[2:]) for k in listing if k.startswith("setters/units/")}
    # Up to the newest month AEMO has published: the month after it has its first four hours, from the last trading day.
    newest = (get_json(site_bucket, "setters/index.json") or {}).get("newest") or "9999"
    days = sorted(x for x in (tuple(k.split("/")[2:]) for k in listing if k.startswith("setters/day/")) if x[1][:7] <= newest)
    missing = ["/".join(x) for x in days if x not in held]
    out = {"files": len(held), "missing": len(missing), "examples": missing[:5], "asked": []}
    if not days:
        return {**out, "pass": True, "note": "no price setters on hand"}
    newest = max(f for _, f in days)   # its file's name
    bad = 0
    for region, name in (rng.choice([x for x in days if x[1] == newest]), rng.choice(days)) if url else ():
        codes = (get_json(site_bucket, f"setters/day/{region}/{name}") or {}).get("days") or {}
        listed = sorted(codes)
        day = rng.choice(listed)
        want = sum(codes[day][i:i + 2] != "--" for i in range(0, len(codes[day]), 2))
        q = {"month": name[:7], "region": region, "page": (int(day[8:]) - 1) // SETTER_DAYS_A_PAGE + 1}
        got, why = None, None
        for n in range(2):   # once more after a pause, for a passing network fault
            try:
                got = next((len(x["intervals"]) for x in (ask(url, "who_set_the_price", q).get("answer") or {}).get("days") or [] if x["date"] == day), 0)
                break
            except Exception as e:  # noqa: BLE001
                why = f"{type(e).__name__}: {e}"[:200]
                if n == 0:
                    import time
                    time.sleep(5)
        out["asked"].append({"region": region, "day": day, "intervals": want, "answered": got, **({"error": why} if got is None else {})})
        bad += got != want
    return {**out, "pass": not missing and not bad}


# ---- every rebid: the newest day on hand, and whether it gives AEMO's own final bids ----

def rebids_check(site_bucket, latest: str) -> dict:
    """The newest trading day with rebids is at most a day behind the newest day (AEMO's file lands after the first morning run), and
    the offers in force worked out from it agree with AEMO's final bids (scripts/display/rebids.py)."""
    from . import rebids

    days = (get_json(site_bucket, "rebids/index.json") or {}).get("trading_days") or []
    if not days:
        return {"pass": True, "note": "no rebids on hand yet"}
    same = (get_json(site_bucket, rebids.CHECKED) or {}).get(days[-1])
    behind = (date.fromisoformat(latest) - date.fromisoformat(days[-1])).days
    return {"pass": behind <= 1 and (same is None or same >= rebids.SAME_LEAST), "newest": days[-1], "days": len(days), "same_as_final_bids_pct": same}


# ---- unit statistics against the bid files they come from ----
STATS_FIELDS = ("type", "demand_response", "energy_mwh", "consumed_mwh", "ran_pct", "consumed_pct", "avg_price_received", "avg_price_paid", "revenue")


def statistics_check(site_bucket, rng: random.Random, pool, per_month: int = 2) -> dict:
    """Random units of every month: published statistics against the same sums done now from their bid files."""
    from . import stats

    months = (get_json(site_bucket, "bids/stats/index.json") or {}).get("months") or []
    docs = dict(zip(months, pool.map(lambda m: get_json(site_bucket, f"bids/stats/{m}.json"), months)))
    picks = [(m, u) for m in months if docs[m] for u in rng.sample(docs[m]["units"], min(per_month, len(docs[m]["units"])))]
    files = list(pool.map(lambda x: get_json(site_bucket, f"bids/unit/{x[1]['slug']}/{x[0]}.json"), picks))
    wanted = sorted({f["price_file"].removeprefix("/data/") for f in files if f})
    prices = dict(zip(wanted, pool.map(lambda k: get_json(site_bucket, k), wanted)))
    out = {"months": len(months), "compared": 0, "differ": 0, "missing": sum(1 for m in months if not docs[m]), "examples": []}
    for (m, u), f in zip(picks, files):
        p = prices.get(f["price_file"].removeprefix("/data/")) if f else None
        if not p:
            out["missing"] += 1
            continue
        now = stats.unit_stats(f, p, None)
        fields = [k for k in STATS_FIELDS if u.get(k) != now[k]]
        out["compared"] += 1
        if fields:
            out["differ"] += 1
            out["examples"].append({"month": m, "unit": u["duid"], "fields": fields})
    out["examples"] = out["examples"][:20]
    out["pass"] = out["differ"] == 0 and out["missing"] == 0
    return out


def run(site_bucket, out_dir: str | None = None, mode: str = "daily", now: datetime | None = None, seed: int | None = None,
        read_bucket=None, store_dir: str | None = None, mcp_url: str | None = None, ask=mcp_prices, ask_tool=mcp_tool) -> dict:
    now = now or datetime.now(timezone.utc)
    rng = random.Random(seed if seed is not None else now.date().toordinal())
    listing = site_bucket.list("")
    index = get_json(site_bucket, "index.json") or {}
    status = get_json(site_bucket, "status.json") or {}
    latest = status.get("latest_day") or (now + timedelta(hours=10)).date().isoformat()
    gap_days = set((index.get("gaps") or {}).keys())
    rec: dict = {"built_at": now.isoformat(timespec="seconds"), "mode": mode, "latest_day": latest, "checks": {}}
    rec["checks"]["coverage"] = coverage(listing, index, latest)

    # Which day and link files to read: all of them, or the last 31 days and 40 random others for each.
    def pick(keys: list[str]) -> list[str]:
        if mode == "full":
            return keys
        keys = sorted(keys)
        return keys[-SAMPLE_RECENT:] + rng.sample(keys[:-SAMPLE_RECENT], min(SAMPLE_PAST, max(0, len(keys) - SAMPLE_RECENT)))

    pool = ThreadPoolExecutor(32)
    try:
        tol = json.load(open(TOLERANCES))
    except (FileNotFoundError, ValueError):
        tol = {}
    caps_by_region: dict[str, list] = {}
    balance, limits_p, nulls, agree, beyond_tol = {}, {}, {}, defaultdict(list), {}
    for short in build.REGIONS.values():
        keys = pick([k for k in listing if k.startswith(f"day/{short}/") and build.SITE_KEYS.match(k)])
        years = sorted({k.split("/")[2][:4] for k in keys})
        summaries = {y: get_json(site_bucket, f"summary/{short}/{y}.json") for y in years}
        caps = next((s["caps"] for s in summaries.values() if s and s.get("caps")), [])
        caps_by_region[short] = caps
        months = sorted({k.split("/")[2][:7] for k in keys})
        pfiles = dict(zip(months, pool.map(lambda m: get_json(site_bucket, f"price/{short}/{m}.json"), months)))
        gaps_all, n_out, n_capped, nul, by_year = [], 0, 0, defaultdict(int), defaultdict(list)
        t = (tol.get("balance_mw") or {}).get(short)
        over = 0
        for k, d in zip(keys, pool.map(lambda k: get_json(site_bucket, k), keys)):
            if not d:
                continue
            c = day_checks(d, caps, gap_days)
            gaps_all += c["gaps"]
            by_year[d["date"][:4]] += c["gaps"]
            n_out += c["price_outside"]
            n_capped += c["capped"]
            for kk, v in c["nulls"].items():
                nul[kk] += v
            if t is not None:
                over += sum(1 for g in c["gaps"] if abs(g) > t)
            s = summaries.get(d["date"][:4])
            row = None
            if s and d["date"] in s["dates"]:
                j = s["dates"].index(d["date"])
                row = {c2: (s[c2][j] if c2 in s else None) for c2 in ("price_avg", "demand_avg", "below_0")}
            if pfiles.get(d["date"][:7]):
                diff = agree_day(d, pfiles[d["date"][:7]], row)
                if diff:
                    agree[short].append([d["date"], diff])
        balance[short] = spread(gaps_all)
        balance[short]["by_year"] = {y: {k: v for k, v in spread(g).items() if k in ("n", "mean_signed", "p99", "p999")} for y, g in sorted(by_year.items())}
        if t is not None:
            beyond_tol[short] = {"tolerance_mw": t, "beyond": over, "share": round(over / max(1, len(gaps_all)), 5)}
        limits_p[short] = {"days": len(keys), "days_with_cap": n_capped, "prices_outside": n_out}
        nulls[short] = dict(nul)
        print(f"  {short}: {len(keys)} days checked", flush=True)
    links = {}
    for key in sorted((index.get("links") or {}).keys()):
        keys = pick([k for k in listing if k.startswith(f"link/{key}/") and build.SITE_KEYS.match(k)])
        tot = {"days": len(keys), "intervals": 0, "beyond": 0, "beyond_10": 0, "most_over": 0.0, "nulls": 0}
        for f in pool.map(lambda k: get_json(site_bucket, k), keys):
            if f:
                c = link_checks(f)
                for kk in ("intervals", "beyond", "beyond_10", "nulls"):
                    tot[kk] += c[kk]
                tot["most_over"] = max(tot["most_over"], c["most_over"])
        tot["share"] = round(tot["beyond"] / max(1, tot["intervals"]), 5)
        links[key] = tot
    pool.shutdown()
    curt = get_json(site_bucket, "record/curtailment.json")
    built = get_json(site_bucket, "record/built.json")
    agree_rec = {"curtailment": agree_curtailment(curt) if curt else ["missing"], "built": agree_built(built) if built else ["missing"]}

    unlisted = sum(v.get("output_unlisted", 0) for v in nulls.values())
    rec["checks"]["balance"] = {"spread_mw": balance, "beyond_tolerance": beyond_tol,
                                "pass": bool(beyond_tol) and all(v["share"] < BALANCE_SHARE for v in beyond_tol.values()),
                                "note": "Output by fuel + net imports + charging − demand, MW, per region-interval; rooftop solar left out."
                                        + ("" if beyond_tol else " No tolerance set yet: the full run's 99.9th percentiles propose one.")}
    # AEMO's own dispatch figures show a link's flow past its stated limit in some intervals (0.15% to 0.27% over the
    # full history, up to about 0.8% in recent months), so flows are recorded, not passed or failed: whether the files
    # match AEMO's figures is the recomputation's check.
    rec["checks"]["limits"] = {"prices": limits_p, "links": links,
                               "note": "Prices between the market floor and the cap in force (passes when none are outside). Flows past the stated limit by more than 1 MW, as AEMO's dispatch figures record them: recorded for each link, not a pass or fail.",
                               "pass": all(v["prices_outside"] == 0 for v in limits_p.values())}
    rec["checks"]["nulls"] = {"by_region": nulls, "output_gaps_not_listed": unlisted, "pass": unlisted == 0}
    rec["checks"]["agreement"] = {"days": {k: v[:20] for k, v in agree.items()}, "days_disagreeing": sum(len(v) for v in agree.values()),
                                  "record": agree_rec, "pass": not agree and not any(agree_rec.values())}
    if read_bucket is not None and store_dir:
        rec["checks"]["recomputed"] = recompute(read_bucket, site_bucket, store_dir, rng)
        rec["checks"]["independent"] = independent(read_bucket, site_bucket, store_dir, rng)
        try:
            rec["checks"]["change"] = change(read_bucket)
        except Exception as e:  # noqa: BLE001 - the record is a nicety; the checks above are what pass or fail
            rec["checks"]["change"] = {"pass": True, "note": f"no record read: {type(e).__name__}"}
    with ThreadPoolExecutor(16) as mpool:
        rec["checks"]["monthly"] = monthly_check(site_bucket, status.get("latest_day"), mpool)
        rec["checks"]["statistics"] = statistics_check(site_bucket, rng, mpool)
        rec["checks"]["long_periods"] = long_ranges(site_bucket, status.get("latest_day"), rng, mpool, mcp_url, ask)
    rec["checks"]["price_setters"] = price_setters(site_bucket, listing, rng, mcp_url, ask_tool)
    rec["checks"]["rebids"] = rebids_check(site_bucket, latest)
    rec["checks"]["qed"] = qed_check(site_bucket)
    rec["checks"]["aer"] = aer_check(site_bucket)
    rec["pass"] = all(c.get("pass") for c in rec["checks"].values())
    rec["proposed_tolerance_mw"] = {r: int(math.ceil(v["p999"] / 50.0) * 50) for r, v in balance.items() if v.get("n")}
    blob = (json.dumps(rec, separators=(",", ":")) + "\n").encode()
    site_bucket.put_bytes("audit/latest.json", blob)
    site_bucket.put_bytes(f"audit/{latest}.json", blob)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "audit-record.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
    return rec
