"""Every offer and rebid of past trading days, a file a region a day, as scripts/display/rebids.py makes them each morning for new
days (rebids/region/<region>/<trading day>.json), from AEMO's record of every daily offer and rebid since July 2009 (parquet/BIDREVISIONS,
one file a month, made from its monthly archive by scripts/aemo/bidgap.py).

    past_rebids 2009-07..2026-11       builds those months' days; the months are dealt out over the shards
    past_rebids look 2015-06 [...]     what a month of the record holds: columns, counts and sizes only; without a month, the months on hand
    past_rebids try 2015-06 [...]      builds a month without writing it: its sizes, and whether the offer in force at each interval is
                                       the one AEMO's own final bids name (parquet/BIDPEROFFER_D, BIDDAYOFFER_D)

A day the morning job made is never written: those have a file a unit too (rebids/unit/), which past days don't.

What the record doesn't keep: each interval's MW, and, for some months, any summary of what an offer changed. Those places are null and the
day's file says so (note). Where there is a summary it compares the whole trading day, not only the intervals still to come.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import bids, build, rebids

PREFIX = ("rebids/region/",)
TABLE, FINAL_DAY, FINAL_PER = "BIDREVISIONS", "BIDDAYOFFER_D", "BIDPEROFFER_D"
FIVE_MINUTE_FROM = date(2021, 10, 1)   # offers were by the half hour before this trading day
PER_DAY, HALF_HOURS = 288, 48
AT_ONCE = 16   # uploads side by side
PRICES = [f"PRICEBAND{k}" for k in range(1, 11)]
SOURCE = "AEMO NEMWEB monthly archive: BIDDAYOFFER, BIDPEROFFER (every version); registration: DUDETAILSUMMARY, STATION, PARTICIPANT, DUALLOC, GENUNITS"
METHOD = ("Every offer lodged for the trading day (4 am to 4 am, NEM time). at: when it was lodged. kind: DAILY, the offer for the day, or REBID, a change to "
          "it. reason and category: what the company gave AEMO with it, in its words and as it gave them; category: "
          + "; ".join(f"{k}, {v}" for k, v in rebids.CATEGORIES.items()) + " (the AER's rebidding guideline). units: as registered at the end of the month. prices: "
          "the ten band prices in $/MWh of the unit's last offer for the day. Intervals count from 1, the 5 minutes ending 04:05, to 288, the 5 minutes ending 04:00 "
          "the next day. An offer is compared with the unit's offer before it for the same day, over the whole day, intervals already past when it was lodged "
          "included. also changed: the band prices or the daily energy limit; this record keeps nothing else to compare.")
COLUMNS = ["at", "unit", "kind", "category", "reason (its place in reasons, from 0)",
           "for each direction: [direction, intervals changed, first, last, largest change in maximum availability (MW)], or [direction, null] where that isn't recorded",
           "also changed"]
NOTE_NONE = "What each offer changed isn't recorded for this day, so it is null."
NOTE_SOME = "What some of these offers changed isn't recorded; for those it is null."
NOTE_HALF_HOURS = "Offers were by the half hour before 1 October 2021; each half hour counts here as six 5-minute intervals."
NOTE_CATEGORY = "No offer for this day has a rebid category recorded."
NOTE_KIND = "AEMO's record doesn't say which offers for this day are rebids: those lodged after 12:30 pm the day before are given as rebids."


def months_in(words: list[str]) -> list[str]:
    out = []
    for w in words:
        for x in w.split(","):
            a, _, b = x.partition("..")
            b = b or a
            if not (build.MONTH.match(a) and build.MONTH.match(b) and a <= b):
                raise SystemExit(f"{x}: months are YYYY-MM or YYYY-MM..YYYY-MM")
            while a <= b:
                out.append(a)
                a = after(a)
    return sorted(set(out))


def after(m: str) -> str:
    y, k = int(m[:4]), int(m[5:7])
    return f"{y + k // 12}-{k % 12 + 1:02d}"


def _q(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def _path(ctx, key: str) -> str:
    return os.path.join(ctx.store, *key.split("/"))


def _month_keys(ctx, table: str) -> dict[str, dict[str, int]]:
    """{month: {key: bytes}} of a monthly table."""
    out: dict[str, dict[str, int]] = {}
    for k, size in ctx.aemo.list(f"parquet/{table}/").items():
        got = re.search(r"/month=(\d{4}-\d{2})/[^/]+\.parquet$", k)
        if got and size:
            out.setdefault(got[1], {})[k] = size
    return out


def _fetch(ctx, keys) -> list[str]:
    todo = [k for k in sorted(keys) if not os.path.exists(_path(ctx, k))]
    for k in todo:
        os.makedirs(os.path.dirname(_path(ctx, k)), exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda k: ctx.aemo.download(k, _path(ctx, k)), todo))
    return [_path(ctx, k) for k in sorted(keys)]


def _drop(ctx, table: str) -> None:
    shutil.rmtree(_path(ctx, f"parquet/{table}"), ignore_errors=True)


def _read(files: list[str]) -> str:
    return "read_parquet([" + ", ".join(map(_q, files)) + "], union_by_name=true, hive_partitioning=false)"


# ------------------------------------------------------------------ who each unit was

def standing(ctx) -> bool:
    """AEMO's registration tables: the newest of each, and every month's station and company names (bids.raw_keys)."""
    listing = {}
    for t in bids.STANDING_TABLES:
        listing.update(ctx.aemo.list(f"parquet/{t}/"))
    _fetch(ctx, bids.raw_keys(listing, []))
    return all(build.has_table(os.path.abspath(ctx.store), t) for t in bids.STANDING_TABLES)


def who(con, ctx, month: str, registered: bool, listed: dict) -> dict[str, dict]:
    """{unit code: region, station, company, fuel, type} as at the end of the month, for the units in the table energy, and the table loads:
    the units that bid to consume."""
    root, out = os.path.abspath(ctx.store), {}
    con.execute("CREATE OR REPLACE TEMP TABLE loads (DUID VARCHAR)")
    if registered:
        con.execute("CREATE OR REPLACE TEMP TABLE bidders AS SELECT DISTINCT DUID FROM energy")
        con.execute("INSERT INTO loads " + bids.loads_sql(root, month, "DISPATCHSUBTYPE" in build.columns(root, "DUDETAILSUMMARY")))
        for duid, reg, kind, station, _pid, company, fuel in con.execute(bids.units_sql(
                root, month, "LASTCHANGED" in build.columns(root, "STATION"), "LASTCHANGED" in build.columns(root, "PARTICIPANT"),
                build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))"))).fetchall():
            if reg in build.REGIONS:
                out[duid] = {"region": reg, "station": station, "company": company, "fuel": fuel, "type": (kind or "GENERATOR").upper()}
    for (duid,) in con.execute("SELECT DISTINCT DUID FROM energy").fetchall():
        u = listed.get(bids.slug(duid))
        if duid not in out and u and u.get("region") in build.REGIONS:
            out[duid] = {k: u.get(k) for k in ("region", "station", "company", "fuel", "type")}
    return out


# ------------------------------------------------------------------ a month's files

def load(con, files: list[str]) -> list[str]:
    """The table energy: the month's energy offers, one row a unit, direction, trading day and time lodged. Gives the record's columns."""
    have = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {_read(files)}").fetchall()]
    col = lambda c, as_: f'CAST("{c}" AS {as_})' if c in have else f"CAST(NULL AS {as_})"  # noqa: E731
    text = lambda c: f"nullif(trim({col(c, 'VARCHAR')}), '')"  # noqa: E731
    # From August 2024 the record keeps the times lodged as text, and its places for what an offer changed, all empty, as numbers.
    stamp = lambda c: f"CAST({col(c, 'VARCHAR')} AS TIMESTAMP)"  # noqa: E731
    con.execute(f"""CREATE OR REPLACE TEMP TABLE energy AS SELECT trim(DUID) AS DUID, coalesce({text('DIRECTION')}, 'GEN') AS dir, CAST(SETTLEMENTDATE AS DATE) AS day,
            {stamp('OFFERDATE')} AS lodged, upper({text('ENTRYTYPE')}) AS kind, {text('REBID_CATEGORY')} AS category, {text('REBIDEXPLANATION')} AS reason,
            {col('PERIODS', 'INTEGER')} AS periods, {col('INTERVALS_CHANGED', 'INTEGER')} AS n, {stamp('FIRST_INTERVAL_CHANGED')} AS a,
            {stamp('LAST_INTERVAL_CHANGED')} AS b, {col('MAXAVAIL_LARGEST_CHANGE_MW', 'DOUBLE')} AS mx, coalesce({col('DAILYENERGYCONSTRAINT', 'DOUBLE')}, 0) AS daily_limit,
            [{', '.join(col(p, 'DOUBLE') for p in PRICES)}] AS prices
        FROM {_read(files)} WHERE trim(BIDTYPE) = 'ENERGY' AND OFFERDATE IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY trim(DUID), dir, day, lodged ORDER BY {col('VERSIONNO', 'BIGINT')} DESC NULLS LAST) = 1""")
    return have


def changed(dr: str, day: date, periods, n, a, b, mx) -> list:
    """[direction, intervals changed, first, last, largest change in availability], in 5-minute intervals; [direction, null] where not recorded."""
    if periods is None:
        return [dr, None]
    each = 6 if periods <= HALF_HOURS else 1   # 5-minute intervals to a period
    if n is None:   # the first offer for the day: all of it
        whole = periods * each == PER_DAY
        return [dr, periods * each, 1 if whole else None, PER_DAY if whole else None, None]
    if not n or a is None or b is None:
        return [dr, 0, None, None, None]
    # The record names a period by its end, counted in half hours before 1 October 2021 and in 5 minutes from then.
    step, start = 300 if day >= FIVE_MINUTE_FROM else 1800, datetime.combine(day, datetime.min.time()) + timedelta(hours=4)
    first, last = (round((t - start).total_seconds() / step) for t in (a, b))
    return [dr, n * each, (first - 1) * each + 1, last * each, rebids._num(mx)]


def build_day(day: date, rows: list, info: dict, loads: set, built_at: str) -> tuple[dict[str, dict], Counter, set]:
    """The day's files, {key: file}, counts of what they hold, and the units left out for want of a region. rows: the table energy's for the
    day, by unit, then in the order lodged."""
    offers: dict[tuple, dict] = {}
    last: dict[tuple, tuple] = {}
    tally, homeless = Counter(), set()
    cut = datetime.combine(day - timedelta(days=1), datetime.min.time()) + timedelta(hours=12, minutes=30)
    for duid, dr, lodged, kind, category, reason, periods, n, a, b, mx, limit, prices in rows:
        if duid not in info:
            homeless.add(duid)
            continue
        dr = "LOAD" if duid in loads and dr == "GEN" else dr   # a unit that only bids to consume, on rows without a direction
        o = offers.setdefault((duid, lodged), {"kind": kind or ("REBID" if lodged > cut else "DAILY"), "said": kind is not None, "category": category, "reason": reason, "dirs": {}, "also": set()})
        if dr in o["dirs"]:
            continue
        o["dirs"][dr] = changed(dr, day, periods, n, a, b, mx)
        prices = [rebids._num(p, 2) for p in prices]
        was = last.get((duid, dr))
        if was and prices != was[0]:
            o["also"].add("band prices")
        if was and limit != was[1]:
            o["also"].add("daily energy limit")
        last[(duid, dr)] = (prices, limit)
    regions: dict[str, list] = {}
    for (duid, lodged), o in sorted(offers.items(), key=lambda x: (x[0][1].replace(microsecond=0), x[0][0], x[0][1])):
        regions.setdefault(info[duid]["region"], []).append((lodged, duid, o))
    files = {}
    for region, listed in regions.items():
        said: dict[str, int] = {}
        out = [[f"{lodged:%Y-%m-%dT%H:%M:%S}", duid, o["kind"], o["category"], None if o["reason"] is None else said.setdefault(o["reason"], len(said)),
                [o["dirs"][d] for d in sorted(o["dirs"])], *([sorted(o["also"])] if o["also"] else [])] for lodged, duid, o in listed]
        lacks = [any(d[1] is None for d in o["dirs"].values()) for _, _, o in listed]
        note = [NOTE_NONE] if all(lacks) else [NOTE_SOME] if any(lacks) else []
        note += [NOTE_HALF_HOURS] if day < FIVE_MINUTE_FROM and not all(lacks) else []
        note += [NOTE_CATEGORY] if not any(o["category"] for _, _, o in listed) else []
        note += [NOTE_KIND] if not all(o["said"] for _, _, o in listed) else []
        units = {u: {k: info[u][k] for k in ("station", "company", "fuel", "type")} | {"prices": {d: last[(u, d)][0] for d in ("GEN", "LOAD") if (u, d) in last}} for u in sorted({u for _, u, _ in listed})}
        files[f"rebids/region/{build.REGIONS[region]}/{day.isoformat()}.json"] = {
            "region": region, "trading_day": day.isoformat(), "time": build.TIME_NOTE, "interval_minutes": 5, "first_interval_end": f"{day.isoformat()}T04:05",
            "units": units, "reasons": list(said), "columns": COLUMNS, "offers": out, "words": rebids.WORDS, **({"note": " ".join(note)} if note else {}), "method": METHOD,
            "source": SOURCE, "credit": build.credit(day.year), "licence": "Calculations: CC BY 4.0", "built_at": built_at}
        tally["offers"] += len(out)
        tally["rebids"] += sum(o["kind"] == "REBID" for _, _, o in listed)
        tally["changes_not_recorded"] += sum(lacks)
        tally["no_category"] += sum(o["kind"] == "REBID" and not o["category"] for _, _, o in listed)
        tally["kind_not_recorded"] += sum(not o["said"] for _, _, o in listed)
    return files, tally, homeless


def days_of(con, info: dict, built_at: str, skip=lambda d: False):
    """(day, files, counts, units with no region) for each trading day of the table energy, one at a time."""
    loads = {r[0] for r in con.execute("SELECT DUID FROM loads").fetchall()}
    for (day,) in con.execute("SELECT DISTINCT day FROM energy ORDER BY 1").fetchall():
        if skip(day.isoformat()):
            continue
        rows = con.execute("SELECT DUID, dir, lodged, kind, category, reason, periods, n, a, b, mx, daily_limit, prices FROM energy WHERE day = ? ORDER BY DUID, lodged, dir", [day]).fetchall()
        yield day, *build_day(day, rows, info, loads, built_at)


def blob(doc: dict) -> bytes:
    return (json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


# ------------------------------------------------------------------ look and try

def look(ctx, months: list[str]) -> str:
    on_hand = _month_keys(ctx, TABLE)
    sizes = {m: sum(k.values()) for m, k in on_hand.items()}
    print(json.dumps({"months": len(sizes), "first": min(sizes, default=None), "last": max(sizes, default=None), "bytes": sum(sizes.values()),
                      "files_a_month": sorted({len(k) for k in on_hand.values()}), "bytes_a_year": dict(sorted(sum((Counter({m[:4]: b}) for m, b in sizes.items()), Counter()).items()))}), flush=True)
    import duckdb
    for m in months:
        if m not in on_hand:
            print(f"{m}: not in the record", flush=True)
            continue
        con, src = duckdb.connect(), _read(_fetch(ctx, on_hand[m]))
        cols = {r[0]: r[1] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
        one = lambda q: con.execute(q).fetchone()  # noqa: B023,E731
        count = lambda c, where="": {str(a): b for a, b in con.execute(f'SELECT "{c}", count(*) FROM {src} {where} GROUP BY 1 ORDER BY 2 DESC LIMIT 12').fetchall()} if c in cols else None  # noqa: B023,E731
        energy, filled = "WHERE trim(BIDTYPE) = 'ENERGY'", ", ".join(f'count("{c}")' for c in cols)
        print(json.dumps({"month": m, "bytes": sizes[m], "rows": one(f"SELECT count(*) FROM {src}")[0], "columns": cols,
                          "filled_energy_rows": dict(zip(cols, one(f"SELECT {filled} FROM {src} {energy}"))),
                          "bid_types": count("BIDTYPE"), "energy_rows": one(f"SELECT count(*) FROM {src} {energy}")[0], "units": one(f"SELECT count(DISTINCT DUID) FROM {src} {energy}")[0],
                          "trading_days": one(f"SELECT count(DISTINCT SETTLEMENTDATE) FROM {src} {energy}")[0], "directions": count("DIRECTION", energy), "kinds": count("ENTRYTYPE", energy),
                          "categories": count("REBID_CATEGORY", energy), "periods": count("PERIODS", energy),
                          "times_with_part_seconds": one(f"SELECT count(*) FROM {src} {energy} AND CAST(OFFERDATE AS TIMESTAMP) <> date_trunc('second', CAST(OFFERDATE AS TIMESTAMP))")[0]}), flush=True)
        con.close()
        _drop(ctx, TABLE)
    return f"looked at {len(months)} months"


def check(con, ctx, month: str, offers: list[tuple], prices: dict) -> dict:
    """The offer in force at each interval, as these files' offers give it, against the one AEMO's final bids for the month name, by its time. offers:
    (trading day, unit, direction, time lodged); prices: {(trading day, unit, direction): band prices}. Counts and unit codes only."""
    from aemo import bidgap

    root, out = os.path.abspath(ctx.store), {}
    keys = {t: _month_keys(ctx, t).get(month) for t in (FINAL_PER, FINAL_DAY)}
    if not all(keys.values()):
        return {"note": "AEMO's final bids for the month aren't in the store"}
    for k in keys.values():
        _fetch(ctx, k)
    path = _path(ctx, "offers.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([("day", "duid", "dir", "at"), *offers])
    con.execute(f"CREATE OR REPLACE TEMP TABLE ours AS SELECT * FROM read_csv({_q(path)}, header=true, columns={{'day': 'DATE', 'duid': 'VARCHAR', 'dir': 'VARCHAR', 'at': 'TIMESTAMP'}})")
    known = "DUID IN (SELECT duid FROM ours)"   # a unit with no offers here, for want of a region or an offer, is counted apart
    final = lambda t, what, by: (f"SELECT {what}, CAST(SETTLEMENTDATE AS DATE) AS day, CAST(BIDSETTLEMENTDATE AS DATE) AS for_day, date_trunc('second', CAST(OFFERDATE AS TIMESTAMP)) AS offer "  # noqa: E731
                                 f"FROM {bids.with_dir(root, t, 'DIRECTION' in build.columns(root, t))} WHERE BIDTYPE = 'ENERGY' "
                                 f"QUALIFY row_number() OVER (PARTITION BY DUID, dir, {by} {bids.newest_offer(root, t)}) = 1")
    con.execute(f"CREATE OR REPLACE TEMP TABLE theirs AS {final(FINAL_PER, 'DUID, dir, INTERVAL_DATETIME AS t', 'INTERVAL_DATETIME')}")
    lag = bidgap.LAG_BEFORE_5MS if month < f"{FIVE_MINUTE_FROM:%Y-%m}" else bidgap.LAG_5MS
    con.execute(f"""CREATE OR REPLACE TEMP TABLE pairs AS SELECT f.DUID, f.dir, f.for_day = f.day AS that_day, f.offer = o.at AS same, o.at IS NULL AS none
        FROM (SELECT *, t - INTERVAL 5 MINUTE - INTERVAL {lag} SECOND AS gate FROM theirs WHERE {known}) f
        ASOF LEFT JOIN ours o ON f.DUID = o.duid AND f.dir = o.dir AND f.day = o.day AND f.gate >= o.at""")
    agree = "((that_day AND coalesce(same, false)) OR (NOT that_day AND none))"
    n, same = con.execute(f"SELECT count(*), count(*) FILTER (WHERE {agree}) FROM pairs").fetchone()
    out.update({"intervals": n, "same": same, "same_pct": round(100 * same / n, 3) if n else None,
                "offer_from_an_earlier_day": con.execute("SELECT count(*) FROM pairs WHERE NOT that_day").fetchone()[0],
                "apart": {f"{u} {d}": k for u, d, k in con.execute(f"SELECT DUID, dir, count(*) FROM pairs WHERE NOT {agree} GROUP BY 1, 2 ORDER BY 3 DESC, 1 LIMIT 12").fetchall()},
                "units_not_here": [r[0] for r in con.execute(f"SELECT DISTINCT DUID FROM theirs WHERE NOT {known} ORDER BY 1 LIMIT 20").fetchall()]})
    rows = con.execute(final(FINAL_DAY, f"DUID, dir, [{', '.join(PRICES)}] AS prices", "SETTLEMENTDATE")).fetchall()
    mine = [(prices[(d.isoformat(), u, dr)], [rebids._num(x, 2) for x in p]) for u, dr, p, d, bd, _ in rows if d == bd and (d.isoformat(), u, dr) in prices]
    out.update({"band_price_days": len(mine), "band_prices_same_pct": round(100 * sum(a == b for a, b in mine) / len(mine), 3) if mine else None})
    if bids.rebuilt(month):
        out["note"] = "the final bids for this month were themselves rebuilt from the record, so this says little"
    for t in (FINAL_PER, FINAL_DAY):
        _drop(ctx, t)
    return out


def attempt(ctx, months: list[str], registered: bool, listed: dict) -> str:
    """Builds months without writing them, and says how big and how right they are."""
    import duckdb

    on_hand, said = _month_keys(ctx, TABLE), []
    for m in months:
        if m not in on_hand:
            raise SystemExit(f"{m}: not in the record")
        started, con = datetime.now(), duckdb.connect()
        load(con, _fetch(ctx, on_hand[m]))
        info = who(con, ctx, m, registered, listed)
        rec, offers, prices, odd = Counter(), [], {}, 0
        homeless, sizes, notes = set(), [], Counter()
        for day, files, tally, lost in days_of(con, info, "2026-01-01T00:00:00+00:00"):
            rec += tally
            homeless |= lost
            for doc in files.values():
                sizes.append(len(blob(doc)))
                notes[doc.get("note", "")] += 1
                for o in doc["offers"]:
                    for d in o[5]:
                        offers.append((day.isoformat(), o[1], d[0], o[0]))
                        odd += bool(d[1] and d[2] and not (1 <= d[2] <= d[3] <= PER_DAY and d[1] <= d[3] - d[2] + 1))
                for u, x in doc["units"].items():
                    prices.update({(day.isoformat(), u, d): p for d, p in x["prices"].items()})
        built = round((datetime.now() - started).total_seconds(), 1)
        c = check(con, ctx, m, offers, prices)
        con.close()
        _drop(ctx, TABLE)
        r = {"month": m, "files": len(sizes), "bytes": sum(sizes), "largest": max(sizes, default=0), "seconds_to_build": built, **rec, "units": len(info), "units_with_no_region": sorted(homeless),
             "summaries_that_do_not_add_up": odd, "notes": dict(notes), "check": c}
        print(json.dumps(r), flush=True)
        said.append(f"{m}: {r['bytes'] / 1e6:.1f} MB, {c.get('same_pct')}% of intervals as AEMO's final bids")
    return "; ".join(said)


# ------------------------------------------------------------------ the build

def run(ctx) -> str:
    import duckdb

    word, rest = (ctx.args[0], ctx.args[1:]) if ctx.args and ctx.args[0] in ("look", "try") else (None, ctx.args)
    months = months_in(rest)
    if word == "look":
        return look(ctx, ctx.mine(months))
    if not months:
        raise SystemExit("give a range of months, for example 2009-07..2026-11, or look or try and a month")
    listed = (ctx.site.get("bids/units.json") or {}).get("units") or {}
    registered = standing(ctx)
    if not registered:
        print("::warning::AEMO's registration isn't in the store: units are described as they are now", flush=True)
    if word == "try":
        return attempt(ctx, ctx.mine(months), registered, listed)
    on_hand = _month_keys(ctx, TABLE)
    months = ctx.mine([m for m in months if m in on_hand])
    # The morning job's days: they have a file a unit. None of them, nor any day after the first, is written here.
    made = {k.rsplit("/", 1)[-1][:10] for k in ctx.site.list("rebids/unit/")}
    until = min(made, default="9999")
    before = ctx.site.list("")
    room, held = build.SITE_GUARD_BYTES - sum(before.values()), {k: v for k, v in before.items() if k.startswith(PREFIX)}
    built_at, total, homeless, new, bad = datetime.now(timezone.utc).isoformat(timespec="seconds"), Counter(), set(), 0, []
    withheld = build.withheld()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for m in months:
            con, rec = duckdb.connect(), Counter()
            load(con, _fetch(ctx, on_hand[m]))
            info = who(con, ctx, m, registered, listed)
            for _day, files, tally, lost in days_of(con, info, built_at, skip=lambda d: d >= until or d in made):
                blobs = {k: blob(d) for k, d in files.items() if k not in withheld}
                new += sum(len(b) - held.get(k, 0) for k, b in blobs.items())
                if new * ctx.shard[1] > room:   # every shard adds about as much
                    raise SystemExit(f"{m}: the public bucket would pass its {build.SITE_GUARD_BYTES / 1e9:.0f} GB guard; nothing more written")
                list(pool.map(lambda kv: ctx.site.put(*kv), blobs.items()))
                homeless |= lost
                rec += tally + Counter({"days": 1, "files": len(blobs), "bytes": sum(map(len, blobs.values()))})
                total["largest"] = max(total["largest"], *map(len, blobs.values()), 0)
            con.close()
            _drop(ctx, TABLE)
            expected = sum(d < until and d not in made for d in ((date.fromisoformat(f"{m}-01") + timedelta(days=k)).isoformat() for k in range(31)) if d[:7] == m)
            if rec["days"] != expected:
                bad.append(m)
                print(f"::warning::{m}: {rec['days']} trading days of {expected}", flush=True)
            print(f"  {m}: {json.dumps(dict(rec))}", flush=True)
            total.update(rec)
    if homeless:
        print(f"units left out, with no region in AEMO's registration: {', '.join(sorted(homeless))}", flush=True)
    return json.dumps({"months": len(months), **total, "short_months": bad})
