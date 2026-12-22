"""Unit and company statistics for the data site (view 5), from the published bid files.

For each month, every unit's energy dispatched (and, for units that consume, energy consumed), how often it
ran, its capacity factor, the average price it received (and paid), its estimated market revenue, and the
megawatts it had on offer in each price range; and the same totals for each company AEMO lists for its
units that month. Everything is added up from the month's unit and price files in the public bucket, so the
statistics are exactly the published figures summed; only registered capacity comes from AEMO's
registration tables in the private store.

Writes bids/stats/<YYYY-MM>.json and bids/stats/index.json. It says what was offered and dispatched, as
AEMO records it, never why; companies appear in tables only, and the page sorts only as the visitor asks.
"""
from __future__ import annotations

import bisect
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from display import bids, build

RANGES = [(-float("inf"), 0.0, "Below $0"), (0.0, 50.0, "$0 to $50"), (50.0, 100.0, "$50 to $100"), (100.0, 300.0, "$100 to $300"),
          (300.0, 1000.0, "$300 to $1,000"), (1000.0, 5000.0, "$1,000 to $5,000"), (5000.0, float("inf"), "$5,000 and above")]
METHOD = ("Energy is AEMO's dispatch target for each 5-minute interval, a twelfth of an hour each (intervention pricing runs "
          "left out): above zero as energy dispatched, below zero as energy consumed. Ran: the share of the month's intervals "
          "with a dispatch target of 1 MW or more. Capacity factor: energy dispatched over the unit's registered capacity, as "
          "AEMO lists it now, for every hour of the month. Estimated market revenue: average output over each 5-minute interval "
          "(the dispatch targets at its start and its end, averaged) times the regional price (before 1 October 2021, the "
          "half-hourly trading price), less what energy consumed cost. Average price received: revenue from energy dispatched "
          "over that energy; average price paid likewise for energy consumed. Revenue is energy only, before loss factors, fees, "
          "frequency-service income and contracts; it is not a company's income. On offer: the average megawatts offered to "
          "generate in each price range over every interval of the month (none offered counts as zero), up to the maximum "
          "availability, cheapest first. Companies: the participant AEMO lists for each unit at the end of the month, which "
          "may trade the unit for its owners; their figures are their units' figures added up.")


def range_of(price: float) -> int:
    for k, (lo, hi, _) in enumerate(RANGES):
        if lo <= price < hi:
            return k
    return len(RANGES) - 1


def covered(files: list[dict]) -> tuple[int, int]:
    """How many of the month's 5-minute intervals the files cover, from its first: up to the last dispatch
    target in any unit's file, and up to the end of the last trading day with band prices (4 am the next
    day). A finished month covers all of them; the month in progress, up to its newest figures."""
    n = len(files[0]["target"]) if files else 0
    disp = max((max((i for i, t in enumerate(f["target"]) if t is not None), default=-1) + 1 for f in files), default=0)
    first = datetime.fromisoformat(files[0]["first_day"]) if files else None
    offers = 0
    for f in files:
        for b in (f.get("bids") or {}).values():
            if b.get("prices"):
                last = datetime.fromisoformat(max(b["prices"]))
                offers = max(offers, ((last - first).days + 1) * 288 + 48)
    return min(n, disp), min(n, offers)


def interval_end(first_day: str, i: int) -> str:
    """When the month's i-th interval counted from its first ends, as YYYY-MM-DDTHH:MM (NEM time)."""
    return (datetime.fromisoformat(first_day) + timedelta(minutes=5 * i)).strftime("%Y-%m-%dT%H:%M")


def offered(f: dict, n: int) -> list[list[float]]:
    """MW-intervals offered to generate in each price range, for each hour of the day (hour 0 is the
    intervals ending 12:05 to 1:00 am), cheapest first up to the maximum availability. Runs hold until the
    next change point; band prices change each trading day."""
    b = f.get("bids", {}).get("GEN")
    total = [[0.0] * len(RANGES) for _ in range(24)]
    if not b or not b["runs"]:
        return total
    first = datetime.fromisoformat(f["first_day"])
    # The first interval of each trading day (the 5 minutes ending 4:05 am), and of each hour.
    day_starts = [d * 288 + 48 for d in range(n // 288 + 1) if d * 288 + 48 < n]
    starts = [r[0] for r in b["runs"]]
    cuts = sorted({0, n, *[s for s in starts if 0 <= s < n], *day_starts, *range(0, n, 12)})
    for a, z in zip(cuts, cuts[1:]):
        k = bisect.bisect_right(starts, a) - 1
        if k < 0 or b["runs"][k][1] is None:
            continue
        run = b["runs"][k]
        t = first + timedelta(minutes=5 * (a + 1))
        prices = b["prices"].get((t - timedelta(minutes=245)).date().isoformat())
        if not prices:
            continue
        left = max(0.0, run[1])
        hour = (a % 288) // 12
        for p, mw in zip(prices, run[2:]):
            if mw and p is not None and left > 0:
                take = min(mw, left)
                total[hour][range_of(p)] += take * (z - a)
                left -= take
    return total


def on_offer(f: dict, n: int, offer_n: int | None = None) -> list[float]:
    """Average MW offered to generate in each price range over the intervals on hand (offer_n of the month's
    n; none offered counts as zero)."""
    by_hour = offered(f, n)
    k_n = offer_n or n
    return [round(sum(h[k] for h in by_hour) / k_n, 1) if k_n else 0.0 for k in range(len(RANGES))]


def across(target: list, i: int) -> tuple[float, float]:
    """Average MW dispatched and consumed over interval i. A dispatch target is for its interval's end, so the output across
    the interval is the mean of the target before it and its own (its own alone for the month's first interval, or where the
    one before isn't on hand). Each side is averaged on its own, so a battery's energy adds up as its targets do."""
    t = target[i]
    before = target[i - 1] if i and target[i - 1] is not None else t
    return (max(before, 0) + max(t, 0)) / 2, (max(-before, 0) + max(-t, 0)) / 2


def unit_stats(f: dict, p: dict, capacity: float | None, disp_n: int | None = None, offer_n: int | None = None) -> dict:
    """One unit's month. Averages and capacity factors are over the intervals on hand (disp_n for dispatch,
    offer_n for offers; a finished month: all of them)."""
    n = len(f["target"])
    tp = p.get("trading_price")
    gen = con = rev = rev_gen = cost_con = gen_across = con_across = 0.0
    ran = consumed = seen = 0
    for i, t in enumerate(f["target"]):
        if t is None:
            continue
        seen += 1
        settle = tp[i // 6] if tp else p["price"][i]
        if t >= 1:
            ran += 1
        if t <= -1:
            consumed += 1
        gen += max(t, 0) / 12
        con += max(-t, 0) / 12
        up, down = across(f["target"], i)
        gen_across += up / 12
        con_across += down / 12
        if settle is None:
            continue
        rev_gen += up * settle / 12
        cost_con += down * settle / 12
        rev += (up - down) * settle / 12
    hours = (disp_n or n) / 12
    cf = round(100 * gen / (capacity * hours), 1) if capacity and f.get("type") != "LOAD" and hours else None
    return {
        "slug": f["slug"], "duid": f["duid"], "station": f.get("station"), "region": f["region"], "fuel": build.FUEL_OVERRIDE.get(f["duid"], f.get("fuel")), "fuel_detail": build.fuel_detail(f["duid"]),
        "type": f.get("type"), "demand_response": bool(f.get("demand_response")), "company": f.get("company"),
        "participant": f.get("participant"),
        "energy_mwh": round(gen), "consumed_mwh": round(con), "ran_pct": round(100 * ran / seen, 1) if seen else None,
        "consumed_pct": round(100 * consumed / seen, 1) if seen else None,
        "capacity_mw": round(capacity, 1) if capacity else None, "capacity_factor_pct": cf,
        "avg_price_received": round(rev_gen / gen_across, 2) if gen_across >= 1 else None,
        "avg_price_paid": round(cost_con / con_across, 2) if con_across >= 1 else None,
        "revenue": round(rev), "_rev_gen": rev_gen, "_cost_con": cost_con, "_gen": gen, "_con": con, "_gen_across": gen_across, "_con_across": con_across,
        "offered_mw": on_offer(f, n, offer_n),
        "_by_hour": offered(f, n), "_n": n,
    }


def company_stats(units: list[dict]) -> list[dict]:
    by: dict[tuple, dict] = {}
    for u in units:
        key = (u.get("participant") or "", u.get("company") or "")
        c = by.setdefault(key, {"company": key[1] or None, "participant": key[0] or None, "units": 0, "_gen": 0.0, "_con": 0.0, "_gen_across": 0.0, "_con_across": 0.0,
                                "_rev_gen": 0.0, "_cost_con": 0.0, "revenue": 0, "offered_mw": [0.0] * len(RANGES), "regions": set(), "fuels": set()})
        c["units"] += 1
        for k in ("_gen", "_con", "_gen_across", "_con_across", "_rev_gen", "_cost_con"):
            c[k] += u[k]
        c["revenue"] += u["revenue"]
        c["offered_mw"] = [a + b for a, b in zip(c["offered_mw"], u["offered_mw"])]
        c["regions"].add(u["region"])
        if u.get("fuel"):
            c["fuels"].add(u["fuel"])
    out = []
    for c in by.values():
        out.append({"company": c["company"], "participant": c["participant"], "units": c["units"],
                    "regions": sorted(c["regions"]), "fuels": sorted(c["fuels"]),
                    "energy_mwh": round(c["_gen"]), "consumed_mwh": round(c["_con"]),
                    "avg_price_received": round(c["_rev_gen"] / c["_gen_across"], 2) if c["_gen_across"] >= 1 else None,
                    "avg_price_paid": round(c["_cost_con"] / c["_con_across"], 2) if c["_con_across"] >= 1 else None,
                    "revenue": c["revenue"], "offered_mw": [round(v, 1) for v in c["offered_mw"]]})
    return sorted(out, key=lambda c: (c["company"] or "", c["participant"] or ""))


def capacities(store_dir: str, read_bucket) -> dict[str, float]:
    """Each unit's registered capacity, MW: its generating units' registered capacity added up, from the
    newest registration snapshot (DUALLOC for which units make up each DUID, GENUNITS for their capacity)."""
    import duckdb

    from display import build

    listing = {}
    for t in ("DUALLOC", "GENUNITS"):
        listing.update(read_bucket.list(f"parquet/{t}/"))
    newest = {}
    for k in listing:
        parts = k.split("/")
        if len(parts) == 5 and parts[3].startswith("snapshot="):
            newest[parts[1]] = max(newest.get(parts[1], ""), parts[3])
    for k in listing:
        parts = k.split("/")
        if len(parts) == 5 and parts[3] == newest.get(parts[1]):
            read_bucket.download(k, os.path.join(store_dir, *parts))
    root = os.path.abspath(store_dir)
    if not all(build.has_table(root, t) for t in ("DUALLOC", "GENUNITS")) or "REGISTEREDCAPACITY" not in build.columns(root, "GENUNITS"):
        return {}
    rows = duckdb.connect().execute(f"""
WITH gens AS (SELECT DUID, GENSETID FROM {bids._p(root, 'DUALLOC')}
              QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
cap AS (SELECT GENSETID, REGISTEREDCAPACITY FROM {bids._p(root, 'GENUNITS')}
        QUALIFY row_number() OVER (PARTITION BY GENSETID {build.newest(root, 'GENUNITS')}) = 1)
SELECT DUID, sum(REGISTEREDCAPACITY) FROM gens JOIN cap USING (GENSETID) GROUP BY DUID""").fetchall()
    return {d: float(c) for d, c in rows if c}


def build_month(site_bucket, m: str, keys: list[str], caps: dict[str, float], built_at: str) -> dict | None:
    if not keys:
        return None
    with ThreadPoolExecutor(max_workers=16) as pool:
        files = list(pool.map(lambda k: json.loads(site_bucket.get_bytes(k)), keys))
    prices = {}
    for f in files:
        pf = f["price_file"].removeprefix("/data/")
        if pf not in prices:
            prices[pf] = json.loads(site_bucket.get_bytes(pf))
    disp_n, offer_n = covered(files)
    units = [unit_stats(f, prices[f["price_file"].removeprefix("/data/")], caps.get(f["duid"]), disp_n, offer_n) for f in files]
    companies = company_stats(units)
    # MW offered in each price range by hour of the day, averaged over that hour's intervals on hand, for
    # each region and fuel and for all regions together.
    per_hour = [0] * 24
    for i in range(offer_n):
        per_hour[(i % 288) // 12] += 1
    by_hour: dict[str, dict[str, list]] = {}
    for u in units:
        for reg in (u["region"], "all"):
            cell = by_hour.setdefault(reg, {}).setdefault(u.get("fuel") or "other", [[0.0] * len(RANGES) for _ in range(24)])
            for h in range(24):
                for k in range(len(RANGES)):
                    cell[h][k] += u["_by_hour"][h][k]
    for reg in by_hour.values():
        for fuel, cell in reg.items():
            reg[fuel] = [[round(v / per_hour[h], 1) if per_hour[h] else 0.0 for v in row] for h, row in enumerate(cell)]
    for u in units:
        for k in ("_rev_gen", "_cost_con", "_gen", "_con", "_gen_across", "_con_across", "participant", "_by_hour", "_n"):
            u.pop(k, None)
    first = files[0]
    return {"month": m, "first_day": first["first_day"], "days": first["days"], "time": first["time"],
            # The figures run to the end of these intervals: the month's end once it's over.
            "dispatch_to": interval_end(first["first_day"], disp_n), "offers_to": interval_end(first["first_day"], offer_n),
            "ranges": [r[2] for r in RANGES], "units": sorted(units, key=lambda u: (u["station"] or u["duid"], u["duid"])),
            "companies": companies, "offered_by_hour": by_hour, **({"rebuilt": True} if bids.rebuilt(m) else {}), "method": METHOD + (" " + bids.REBUILT_NOTE if bids.rebuilt(m) else ""), "words": bids.WORDS, "source": bids.SOURCE + "; registered capacity: DUALLOC, GENUNITS",
            "credit": first.get("credit"), "licence": first.get("licence"), "built_at": built_at}


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str] | None, now: datetime | None = None) -> dict:
    """Statistics for the months asked for (None: every month with bid files), then the index."""
    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    caps = capacities(store_dir, read_bucket)
    rec = {"built_at": built_at, "months": [], "units_with_capacity": len(caps), "bytes_written": 0}
    by_month: dict[str, list[str]] = {}
    for k in site_bucket.list("bids/unit/"):
        hit = bids.UNIT_KEY.match(k)
        if hit:
            by_month.setdefault(hit.group(2), []).append(k)
    for m in (sorted(by_month) if months is None else months):
        out = build_month(site_bucket, m, sorted(by_month.get(m, [])), caps, built_at)
        if not out:
            continue
        blob = (json.dumps(out, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(f"bids/stats/{m}.json", blob)
        rec["months"].append(m)
        rec["bytes_written"] += len(blob)
        print(f"  {m}: {len(out['units'])} units, {len(out['companies'])} companies, {len(blob) / 1e3:.0f} kB", flush=True)
    on_hand = sorted(k.split("/")[2][:-5] for k in site_bucket.list("bids/stats/") if k[len("bids/stats/"):-5][:4].isdigit())
    series = {}
    for m in on_hand:
        doc = json.loads(site_bucket.get_bytes(f"bids/stats/{m}.json"))
        cell = {}
        for u in doc["units"]:
            for reg in (u["region"], "all"):
                c = cell.setdefault(reg, {}).setdefault(u.get("fuel") or "other", {"offered_mw": [0.0] * len(RANGES), "energy_mwh": 0})
                c["offered_mw"] = [a + b for a, b in zip(c["offered_mw"], u["offered_mw"])]
                c["energy_mwh"] += u["energy_mwh"] or 0
        for reg in cell.values():
            for c in reg.values():
                c["offered_mw"] = [round(v, 1) for v in c["offered_mw"]]
        series[m] = cell
    # What the newest month covers, so the pages can say it is "so far", and to when.
    newest = json.loads(site_bucket.get_bytes(f"bids/stats/{on_hand[-1]}.json")) if on_hand else {}
    covers = {k: newest.get(k) for k in ("dispatch_to", "offers_to")}
    site_bucket.put_bytes("bids/stats/series.json", (json.dumps({"months": on_hand, "ranges": [r[2] for r in RANGES], "built_at": built_at,
                                                                "newest_covers": covers,
                                                                "gap": [], "gap_note": "", "rebuilt": list(bids.REBUILT), "rebuilt_note": bids.REBUILT_NOTE, "series": series},
                                                               separators=(",", ":")) + "\n").encode())
    site_bucket.put_bytes("bids/stats/index.json", (json.dumps({"months": on_hand, "built_at": built_at, "ranges": [r[2] for r in RANGES],
                                                                "newest_covers": covers, "rebuilt": list(bids.REBUILT), "rebuilt_note": bids.REBUILT_NOTE},
                                                               separators=(",", ":")) + "\n").encode())
    rec["on_hand"] = len(on_hand)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "stats-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec
