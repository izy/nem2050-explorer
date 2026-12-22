"""An independent check of the published bid files against AEMO's raw tables.

It picks unit-days at random from the bid index on the public site, reads each unit's month file and its
region's price file from the site as a visitor would, and works out the same day again straight from the
raw tables in the private store, one row per interval with no change points: each band's megawatts and
price, the maximum availability, the dispatch target, the price, and the day's running revenue. The log
says how many unit-days matched and which kinds of figure differed, never the figures themselves, because
the repository is public.
"""
from __future__ import annotations

import json
import os
import random
import urllib.request
from datetime import datetime, timedelta

from display import bids

# A development build (NEMDATA_TARGET) is checked on the development site, which serves its files.
SITE = "https://nemdata-dev.gencost2050.au" if os.environ.get("NEMDATA_TARGET") == "development" else "https://nemdata.gencost2050.au"
UA = "nem2050-explorer bid check (https://gencost2050.au)"
TOL = {"mw": 0.051, "price": 0.0051, "target": 0.051}


def fetch(path: str) -> dict:
    req = urllib.request.Request(SITE + path, headers={"User-Agent": UA, "X-Nemdata-Test": "bids-check"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def unit_months(index: dict, months: set[str] | None) -> list[tuple[str, str]]:
    """Every (unit, month) the index says is on hand, within `months` if given."""
    out = []
    for sl, u in sorted(index["units"].items()):
        y, m = map(int, u["first"].split("-"))
        while f"{y}-{m:02d}" <= u["last"]:
            k = f"{y}-{m:02d}"
            if k not in u.get("missing", []) and (not months or k in months):
                out.append((sl, k))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def from_file(f: dict, p: dict, day_index: int) -> dict:
    """The day's figures as the page reads them from the published files."""
    first = datetime.fromisoformat(f["first_day"])
    out = {}
    for j in range(288):
        i = day_index * 288 + j
        t = first + timedelta(minutes=5 * (i + 1))
        tday = (t - timedelta(minutes=245)).date().isoformat()
        row = {"target": f["target"][i], "price": p["price"][i],
               "tp": p["trading_price"][i // 6] if p.get("trading_price") else None, "dirs": {}}
        for d, b in f["bids"].items():
            run = None
            for r in b["runs"]:
                if r[0] <= i:
                    run = r
                else:
                    break
            if run and run[1] is not None and tday in b["prices"]:
                row["dirs"][d] = (run[1], run[2:], b["prices"][tday])
        out[t.strftime("%Y-%m-%d %H:%M")] = row
    return out


def from_raw(con, root: str, duid: str, region: str, day: str, has_dir: bool, trading: bool) -> dict:
    """The same day straight from the raw tables: one row per interval, newest copy of each row."""
    from display import build

    p = lambda t: bids._p(root, t)  # noqa: E731
    nw = lambda t: build.newest(root, t)  # noqa: E731
    s = datetime.fromisoformat(day)
    lo, hi = s.strftime("%Y-%m-%d %H:%M:%S"), (s + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    d_col = "nullif(trim(DIRECTION), '')" if has_dir else "CAST(NULL AS VARCHAR)"
    bands = ", ".join(f"BANDAVAIL{k}" for k in range(1, 11))
    pbands = ", ".join(f"PRICEBAND{k}" for k in range(1, 11))
    # When each offer was made: with no direction and with LOAD, a load can have two for an interval, and the later one is in force.
    since = lambda t: "[" + ", ".join(f"CAST({c} AS VARCHAR)" for c in ("BIDSETTLEMENTDATE", "OFFERDATE") if c in build.columns(root, t)) + "]"  # noqa: E731
    offers = con.execute(f"""
WITH po AS (
  SELECT {d_col} AS dir, INTERVAL_DATETIME AS t, CAST(SETTLEMENTDATE AS DATE) AS tday, MAXAVAIL, {bands}, {since('BIDPEROFFER_D')} AS since
  FROM {p('BIDPEROFFER_D')} WHERE DUID = ? AND BIDTYPE = 'ENERGY' AND INTERVAL_DATETIME > TIMESTAMP '{lo}' AND INTERVAL_DATETIME <= TIMESTAMP '{hi}'
  QUALIFY row_number() OVER (PARTITION BY {d_col}, INTERVAL_DATETIME {nw('BIDPEROFFER_D')}) = 1),
pd AS (
  SELECT {d_col} AS dir, CAST(SETTLEMENTDATE AS DATE) AS tday, {pbands}
  FROM {p('BIDDAYOFFER_D')} WHERE DUID = ? AND BIDTYPE = 'ENERGY'
  QUALIFY row_number() OVER (PARTITION BY {d_col}, CAST(SETTLEMENTDATE AS DATE) {nw('BIDDAYOFFER_D')}) = 1)
SELECT po.dir, strftime(po.t, '%Y-%m-%d %H:%M'), po.MAXAVAIL, list_value({bands}), list_value({', '.join('pd.' + c for c in pbands.split(', '))}), po.since
FROM po LEFT JOIN pd ON pd.dir IS NOT DISTINCT FROM po.dir AND pd.tday = po.tday""", [duid, duid]).fetchall()
    target = dict(con.execute(f"""SELECT strftime(SETTLEMENTDATE, '%Y-%m-%d %H:%M'), TOTALCLEARED FROM {p('DISPATCHLOAD')}
        WHERE DUID = ? AND INTERVENTION IN (0, 1) AND SETTLEMENTDATE > TIMESTAMP '{lo}' AND SETTLEMENTDATE <= TIMESTAMP '{hi}'
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE ORDER BY INTERVENTION DESC{nw('DISPATCHLOAD').replace("ORDER BY", ",")}) = 1""", [duid]).fetchall())
    price = dict(con.execute(f"""SELECT strftime(SETTLEMENTDATE, '%Y-%m-%d %H:%M'), RRP FROM {p('DISPATCHPRICE')}
        WHERE REGIONID = ? AND INTERVENTION = 0 AND SETTLEMENTDATE > TIMESTAMP '{lo}' AND SETTLEMENTDATE <= TIMESTAMP '{hi}'
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {nw('DISPATCHPRICE')}) = 1""", [region]).fetchall())
    tp = {}
    if trading:
        tp = dict(con.execute(f"""SELECT strftime(SETTLEMENTDATE, '%Y-%m-%d %H:%M'), RRP FROM {p('TRADINGPRICE')}
            WHERE REGIONID = ? AND SETTLEMENTDATE > TIMESTAMP '{lo}' AND SETTLEMENTDATE <= TIMESTAMP '{hi}'
            QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {nw('TRADINGPRICE')}) = 1""", [region]).fetchall())
    f = lambda v: None if v is None else float(v)  # noqa: E731
    # Rows without a direction (AEMO's older tables): what the unit is registered as says which side its bids are for.
    kind = sub = ""
    if build.has_table(root, "DUDETAILSUMMARY"):
        sub_col = "upper(coalesce(CAST(DISPATCHSUBTYPE AS VARCHAR), ''))" if "DISPATCHSUBTYPE" in build.columns(root, "DUDETAILSUMMARY") else "''"
        month_end = bids.bounds(day[:7])[1]
        kind, sub = con.execute(f"""SELECT upper(coalesce(DISPATCHTYPE, '')), {sub_col} FROM {p('DUDETAILSUMMARY')}
            WHERE DUID = ? AND START_DATE < TIMESTAMP '{month_end}' ORDER BY START_DATE DESC LIMIT 1""", [duid]).fetchone() or ("", "")
    undirected = "LOAD" if kind == "LOAD" and sub != "WDR" else "GEN"
    # The rebuilt months' files say GEN where AEMO's revision has no direction.
    unsaid = lambda d, t: not d or (d == "GEN" and bids.rebuilt((datetime.fromisoformat(t) - timedelta(minutes=245)).strftime("%Y-%m")))  # noqa: E731
    offers = [(undirected if unsaid(d, t) else d, t, *rest) for d, t, *rest in offers]
    offers = [x[:-1] for x in sorted(offers, key=lambda x: (x[1], x[0], [str(v or "") for v in x[-1]]))]   # the later offer last: it stands
    return {"offers": [(d, t, f(mx), [f(x) for x in b], [f(x) for x in pr] if pr is not None else [None] * 10) for d, t, mx, b, pr in offers],
            "target": {k: f(v) for k, v in target.items()}, "price": {k: f(v) for k, v in price.items()}, "tp": {k: f(v) for k, v in tp.items()}}


def compare(f: dict, file_day: dict, raw: dict) -> dict[str, int]:
    """Counts of intervals where each kind of figure differs ("direction": the day's whole classing as a
    demand response unit, from the raw rows, not from the file's own flag)."""
    bad = {"bands": 0, "band_prices": 0, "max_availability": 0, "target": 0, "price": 0, "revenue": 0, "direction": 0}
    raw_d = {d for d, *_ in raw["offers"]}
    # A load offering only under GEN is a demand response unit: it offers a cut.
    demand_response = f["type"] == "LOAD" and "GEN" in raw_d and "LOAD" not in raw_d
    if raw_d and bool(f.get("demand_response")) != demand_response:
        bad["direction"] += 1
    sign = -1 if f["type"] == "LOAD" and not (demand_response if raw_d else f.get("demand_response")) else 1
    raw_dirs: dict[str, dict] = {}
    for d, t, mx, bands_, prices_ in raw["offers"]:
        raw_dirs.setdefault(t, {})[d] = (mx, bands_, prices_)
    rev_file = rev_raw = 0.0
    last_file = last_raw = None
    for t, row in file_day.items():
        got, want = row["dirs"], raw_dirs.get(t, {})
        if set(got) != set(want):
            bad["bands"] += 1
        for d in set(got) & set(want):
            fm, fb, fp = got[d]
            rm, rb, rp = want[d]
            if rm is None or abs(fm - rm) > TOL["mw"]:
                bad["max_availability"] += 1
            if any(r is None or abs((x or 0) - r) > TOL["mw"] for x, r in zip(fb, rb)):
                bad["bands"] += 1
            if any(r is None or abs(x - r) > TOL["price"] for x, r in zip(fp, rp)):
                bad["band_prices"] += 1
        rt = raw["target"].get(t)
        if (rt is None) != (row["target"] is None) or (rt is not None and abs(row["target"] - sign * rt) > TOL["target"]):
            bad["target"] += 1
        rp_ = raw["price"].get(t)
        if (rp_ is None) != (row["price"] is None) or (rp_ is not None and abs(row["price"] - rp_) > TOL["price"]):
            bad["price"] += 1
        # Running revenue: the average of the targets at the interval's start and end (its own alone for the first)
        # times the price that settled it (the half-hourly trading price before October 2021), energy only, a
        # twelfth of an hour each.
        half = (datetime.fromisoformat(t) - timedelta(minutes=5)).replace(second=0)
        half_end = half + timedelta(minutes=30 - half.minute % 30)
        raw_settle = raw["tp"].get(half_end.strftime("%Y-%m-%d %H:%M")) if raw["tp"] else rp_
        file_settle = row["tp"] if row["tp"] is not None else row["price"]
        if rt is not None and raw_settle is not None:
            # as published: targets to a tenth of a MW, prices to the cent
            now_raw = round(sign * rt, 1)
            rev_raw += ((now_raw if last_raw is None else last_raw) + now_raw) / 2 * round(raw_settle, 2) / 12
        if row["target"] is not None and file_settle is not None:
            rev_file += ((row["target"] if last_file is None else last_file) + row["target"]) / 2 * file_settle / 12
        last_raw, last_file = None if rt is None else round(sign * rt, 1), row["target"]
    if abs(rev_file - rev_raw) > 0.01:
        bad["revenue"] += 1
    return bad


def check(read_bucket, store_dir: str, months: list[str] | None, n: int, seed: int) -> dict:
    import duckdb

    from display import build

    index = fetch("/data/bids/units.json")
    pairs = unit_months(index, set(months) if months else None)
    rng = random.Random(seed)
    picks = rng.sample(pairs, min(n, len(pairs)))
    listing = {}
    for t in bids.BID_TABLES + bids.DISPATCH_TABLES + bids.STANDING_TABLES:
        listing.update(read_bucket.list(f"parquet/{t}/"))
    root = os.path.abspath(store_dir)
    result = {"checked": 0, "matched": 0, "differing": {}, "seed": seed}
    for m in sorted({m for _, m in picks}):
        keys = bids.raw_keys(listing, [m])
        for k in sorted(keys):
            read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
        con = duckdb.connect()
        has_dir = "DIRECTION" in build.columns(root, "BIDPEROFFER_D")
        trading = m < bids.FIVE_MINUTE_SETTLEMENT and build.has_table(root, "TRADINGPRICE")
        for sl, _ in [x for x in picks if x[1] == m]:
            f = fetch(f"/data/bids/unit/{sl}/{m}.json")
            p = fetch(f["price_file"])
            day_index = rng.randrange(f["days"])
            day = (datetime.fromisoformat(f["first_day"]) + timedelta(days=day_index)).date().isoformat()
            bad = compare(f, from_file(f, p, day_index), from_raw(con, root, f["duid"], f["region"], day, has_dir, trading))
            result["checked"] += 1
            if not any(bad.values()):
                result["matched"] += 1
            for k, v in bad.items():
                if v:
                    result["differing"][k] = result["differing"].get(k, 0) + 1
        con.close()
        for k in keys:
            path = os.path.join(store_dir, *k.split("/"))
            if os.path.exists(path):
                os.remove(path)
    return result
