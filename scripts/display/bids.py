"""Ready-made files for the data site's bid view, "a unit's day of bids" (display plan, phase 2, view 4).

For each month asked for and each unit that offered energy in it, one file, bids/unit/<slug>/<YYYY-MM>.json:
  - its final daily bids as AEMO records them (BIDDAYOFFER_D, BIDPEROFFER_D): the ten price bands of each
    trading day (AEMO's trading day starts at 4 am, so a calendar day spans two), and the MW offered in
    each band and the maximum availability for each 5-minute interval, kept as change points (a new
    entry only where something changes, or after an interval with no bid);
  - its dispatch target for each 5-minute interval (DISPATCHLOAD TOTALCLEARED, intervention runs left
    out), with consumption below zero: two-way units as AEMO signs them, loads turned round;
  - two-way units (batteries since 2024) and loads have their bids to consume under LOAD; a unit registered
    as a load that offers under GEN is a demand response unit, whose dispatch (the cut in use) stays above zero.
    AEMO's older bid tables have no DIRECTION column: there, row by row, a unit registered as a load bids to
    consume unless it is registered for demand response (DISPATCHSUBTYPE WDR), and every other unit offers to
    generate. It never depends on which other months are built beside it.
For each region and month, bids/price/<region>/<YYYY-MM>.json: the 5-minute regional price, and before
five-minute settlement the half-hourly trading price that estimated market revenue uses. And
bids/units.json lists the units on hand with their station, region, fuel, type, months and company.
For each region and day, bids/stack/<region>/<YYYY-MM-DD>.json: every unit in the region with bids that day, its
band prices for the two trading days the day spans, its bids' change points for the day and its dispatch target
for each 5-minute interval, with the regional price: everything a region's bid stack for any interval needs, in
one file, so the AI connection's bid_stack reads one file a day (stack_files).

Days run midnight to midnight in NEM time. AEMO's archive has no final bids for March 2021 to July 2024: the
store holds them rebuilt from AEMO's bid revisions (scripts/aemo/bidgap.py), and their files say so (rebuilt). Slugs are the DUID in lower case with any other characters
as "-" (no two of AEMO's units share one; a test keeps it so). Company names appear only in these data
files and the unit's details table, never in a headline or sentence (display plan, wording rules).
"""
from __future__ import annotations

import os
import re
from datetime import date, datetime, timedelta

BID_TABLES = ("BIDPEROFFER_D", "BIDDAYOFFER_D")  # partitioned by trading day: the month and the one before
DISPATCH_TABLES = ("DISPATCHLOAD", "DISPATCHPRICE", "TRADINGPRICE")
STANDING_TABLES = ("DUDETAILSUMMARY", "STATION", "PARTICIPANT", "DUALLOC", "GENUNITS")
REBUILT = ("2021-03", "2024-07")  # no final bids in AEMO's monthly archive: rebuilt from its bid revisions
REBUILT_NOTE = ("AEMO's monthly archive has no final bids for March 2021 to July 2024. For those months they are rebuilt here from "
                "AEMO's record of every bid and rebid.")
REBUILT_METHOD = (" rebuilt: AEMO's monthly archive has no final bids for this month, so they are worked out here from AEMO's record of "
                  "every bid and rebid (BIDDAYOFFER, BIDPEROFFER): for each interval, the unit's latest offer lodged at least 60 seconds "
                  "before it starts (20 seconds from 1 October 2021). For months with AEMO's own final bids the same working gives the same "
                  "offer for 99.98% of rows (February 2021) and 99.8% (August 2024).")
FIVE_MINUTE_SETTLEMENT = "2021-10"
REGIONS = {"NSW1": "nsw", "QLD1": "qld", "SA1": "sa", "TAS1": "tas", "VIC1": "vic"}
SOURCE = "AEMO NEMWEB: BIDDAYOFFER_D, BIDPEROFFER_D, DISPATCHLOAD, DISPATCHPRICE, TRADINGPRICE; registration: DUDETAILSUMMARY, STATION, PARTICIPANT"
WORDS = "This shows what was offered and dispatched, as AEMO records it. It says nothing about why."
TIME_NOTE = "NEM time (AEST, no daylight saving)"
LICENCE = ("Bids, dispatch targets and prices are AEMO's figures as published, under AEMO's copyright permission; "
           "the grouping into files is ours, under CC BY 4.0.")
UNIT_KEY = re.compile(r"^bids/unit/([a-z0-9][a-z0-9-]{0,40})/(\d{4}-\d{2})\.json$")


def slug(duid: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", duid.lower()).strip("-")


def rebuilt(month: str) -> bool:
    return REBUILT[0] <= month <= REBUILT[1]


def prev_month(m: str) -> str:
    y, mo = map(int, m.split("-"))
    return f"{y - 1}-12" if mo == 1 else f"{y:04d}-{mo - 1:02d}"


def bounds(m: str) -> tuple[datetime, datetime]:
    start = datetime.fromisoformat(m + "-01T00:00:00")
    nxt = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    return start, nxt


# Months built per batch of raw files (see run).
BATCH = 12

# Registration tables whose names are taken as they stood at the end of each month (a station or a
# company can be renamed, and a participant's name can change hands with it): from every monthly
# snapshot, the row last changed before the month ended. A month's own snapshot can't be used alone:
# AEMO makes it after the month ends, so it can hold a name that changed after the month (Bayswater's
# owner's new name, changed on 3 September 2014, is already in August 2014's). The rest come from the
# newest snapshot, whose dated rows already say who was registered when.
NAMED_AS_AT = ("STATION", "PARTICIPANT")


def as_at_order(has_lastchanged: bool, end: str) -> str:
    """ORDER BY that puts first the row as it stood just before `end`: the latest changed before it, else
    the earliest there is (a table without LASTCHANGED: the newest snapshot)."""
    if not has_lastchanged:
        return "ORDER BY snapshot DESC"
    lc = "coalesce(LASTCHANGED, TIMESTAMP '1900-01-01')"
    return (f"ORDER BY ({lc} < TIMESTAMP '{end}') DESC, CASE WHEN {lc} < TIMESTAMP '{end}' THEN {lc} END DESC NULLS LAST, "
            f"{lc} ASC, snapshot DESC")


def raw_keys(listing: dict[str, int], months: list[str]) -> dict[str, int]:
    """The raw files a bid build needs: bids for each month and the one before (its first morning belongs
    to the trading day before), dispatch and prices for each month, the standing tables' newest snapshot,
    and for station and company names every snapshot (see NAMED_AS_AT; they're small)."""
    bid_months = set(months) | {prev_month(m) for m in months}
    want, snaps = {}, {}
    for key, size in listing.items():
        parts = key.split("/")
        if len(parts) != 5 or parts[0] != "parquet" or not key.endswith(".parquet") or not size:
            continue
        month = parts[3].removeprefix("month=")
        if parts[1] in BID_TABLES and month in bid_months:
            want[key] = size
        elif parts[1] in DISPATCH_TABLES and month in months:
            if parts[1] == "TRADINGPRICE" and month >= FIVE_MINUTE_SETTLEMENT:
                continue
            want[key] = size
        elif parts[1] in STANDING_TABLES and parts[3].startswith("snapshot="):
            snaps.setdefault(parts[1], set()).add(parts[3].removeprefix("snapshot="))
    keep = {t: set(v) if t in NAMED_AS_AT else {max(v)} for t, v in snaps.items()}
    for key, size in listing.items():
        parts = key.split("/")
        if len(parts) == 5 and parts[1] in STANDING_TABLES and parts[3].removeprefix("snapshot=") in keep.get(parts[1], ()) and size:
            want[key] = size
    return want


def _p(root: str, table: str) -> str:
    return f"read_parquet('{root}/parquet/{table}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"


def _bands(prefix: str) -> str:
    return ", ".join(f"{prefix}{k}" for k in range(1, 11))


def loads_sql(root: str, m: str, has_subtype: bool) -> str:
    """The units registered at the end of the month as loads that bid to consume: demand response units left out."""
    _, e = bounds(m)
    sub = "upper(coalesce(CAST(DISPATCHSUBTYPE AS VARCHAR), ''))" if has_subtype else "''"
    return f"""
SELECT DUID FROM (SELECT DUID, upper(coalesce(DISPATCHTYPE, '')) AS kind, {sub} AS sub FROM {_p(root, 'DUDETAILSUMMARY')}
                  WHERE START_DATE < TIMESTAMP '{e}' QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1)
WHERE kind = 'LOAD' AND sub <> 'WDR'"""


def with_dir(root: str, table: str, has_dir: bool) -> str:
    """A bid table with each row's direction, dir: AEMO's DIRECTION where the row has one; else LOAD for a unit registered as
    a load that bids to consume (table loads), and GEN for the rest. The rebuilt months' files say GEN where AEMO's revision
    has no direction (standing offers years old, such as its reserve trader units'), so there GEN counts as none for a load."""
    given = "nullif(trim(CAST(r.DIRECTION AS VARCHAR)), '')" if has_dir else "NULL"
    if has_dir:
        last = bounds(REBUILT[1])[1] - timedelta(days=1)
        given = (f"CASE WHEN l.DUID IS NOT NULL AND r.DIRECTION = 'GEN' AND CAST(r.SETTLEMENTDATE AS DATE) BETWEEN DATE '{REBUILT[0]}-01' "
                 f"AND DATE '{last:%Y-%m-%d}' THEN NULL ELSE {given} END")
    return f"(SELECT r.*, coalesce({given}, CASE WHEN l.DUID IS NULL THEN 'GEN' ELSE 'LOAD' END) AS dir FROM {_p(root, table)} r LEFT JOIN loads l ON l.DUID = r.DUID)"


def newest_offer(root: str, table: str) -> str:
    """ORDER BY that keeps the offer in force, as AEMO does: the one for the latest trading day bid for, then the latest offer.
    The rebuilt months can hold two for a load: one of its old offers with no direction, and one that says LOAD. with_dir puts both
    under LOAD, and their LASTCHANGED is no guide."""
    from display import build

    have = build.columns(root, table)
    cols = [c for c in ("BIDSETTLEMENTDATE", "OFFERDATE", "LASTCHANGED", "VERSIONNO") if c in have]
    return "ORDER BY " + ", ".join(f"{c} DESC NULLS LAST" for c in cols) if cols else ""


def bids_sql(root: str, m: str, has_dir: bool, newest: str) -> str:
    """Change points of each unit's offer over the month's 5-minute intervals: (DUID, dir, i, mx, b1..b10),
    with a row of nulls where a run of intervals has no bid at all."""
    s, e = bounds(m)
    cols = ", ".join(f"BANDAVAIL{k} AS b{k}" for k in range(1, 11))
    vals = "list_value(mx, " + _bands("b") + ")"
    return f"""
WITH per AS (
  SELECT DUID, dir, INTERVAL_DATETIME AS t, MAXAVAIL AS mx, {cols}
  FROM {with_dir(root, 'BIDPEROFFER_D', has_dir)}
  WHERE BIDTYPE = 'ENERGY' AND INTERVAL_DATETIME > TIMESTAMP '{s}' AND INTERVAL_DATETIME <= TIMESTAMP '{e}'
  QUALIFY row_number() OVER (PARTITION BY DUID, dir, INTERVAL_DATETIME {newest}) = 1),
ch AS (
  SELECT *, lag({vals}) OVER w AS pv, lag(t) OVER w AS pt FROM per WINDOW w AS (PARTITION BY DUID, dir ORDER BY t))
SELECT DUID, dir, CAST(epoch(pt) - epoch(TIMESTAMP '{s}') AS BIGINT) // 300 AS i, NULL AS mx, {", ".join("NULL" for _ in range(10))}
  FROM ch WHERE pt IS NOT NULL AND t - pt > INTERVAL 5 MINUTE
UNION ALL
SELECT DUID, dir, CAST(epoch(t) - epoch(TIMESTAMP '{s}') AS BIGINT) // 300 - 1 AS i, mx, {_bands("b")}
  FROM ch WHERE pv IS NULL OR pv IS DISTINCT FROM {vals} OR t - pt > INTERVAL 5 MINUTE
ORDER BY 1, 2, 3
"""


def band_prices_sql(root: str, m: str, has_dir: bool, newest: str) -> str:
    s, e = bounds(m)
    cols = ", ".join(f"PRICEBAND{k}" for k in range(1, 11))
    return f"""
SELECT DUID, dir, strftime(SETTLEMENTDATE, '%Y-%m-%d') AS day, {cols}
FROM {with_dir(root, 'BIDDAYOFFER_D', has_dir)}
WHERE BIDTYPE = 'ENERGY' AND SETTLEMENTDATE >= TIMESTAMP '{s}' - INTERVAL 1 DAY AND SETTLEMENTDATE < TIMESTAMP '{e}'
QUALIFY row_number() OVER (PARTITION BY DUID, dir, SETTLEMENTDATE {newest}) = 1
ORDER BY 1, 2, 3
"""


def one_target(root: str) -> str:
    """ORDER BY for the one dispatch target that stands for a unit and interval: AEMO's physical run, then its newest row, then the
    later run. From February to June 2022 AEMO's own file holds up to four copies of some rows, alike in all of these but not in the
    target (2,613 readings, in 238 intervals); its regional totals fit the larger one best (360 of 543 region-intervals, against 253
    to 330 for the first, the last or the smaller), so that one is used, and a build always gives the same answer."""
    from display import build

    have = build.columns(root, "DISPATCHLOAD")
    return "ORDER BY INTERVENTION DESC" + "".join(f", {c} DESC NULLS LAST" for c in ("LASTCHANGED", "RUNNO") if c in have) + ", TOTALCLEARED DESC NULLS LAST"


def targets_sql(root: str, m: str) -> str:
    s, e = bounds(m)
    return f"""
WITH dl AS (
  SELECT DUID, CAST(epoch(SETTLEMENTDATE) - epoch(TIMESTAMP '{s}') AS BIGINT) // 300 - 1 AS i, TOTALCLEARED AS mw
  FROM {_p(root, 'DISPATCHLOAD')}
  WHERE INTERVENTION IN (0, 1) AND SETTLEMENTDATE > TIMESTAMP '{s}' AND SETTLEMENTDATE <= TIMESTAMP '{e}'
    AND DUID IN (SELECT DISTINCT DUID FROM bidders)
  QUALIFY row_number() OVER (PARTITION BY DUID, SETTLEMENTDATE {one_target(root)}) = 1)
SELECT DUID, list(i ORDER BY i), list(mw ORDER BY i) FROM dl GROUP BY DUID ORDER BY DUID
"""


def prices_sql(root: str, m: str, trading: bool, newest_dp: str, newest_tp: str) -> str:
    s, e = bounds(m)
    tp = f"""
, tp AS (
  SELECT REGIONID, CAST(epoch(SETTLEMENTDATE) - epoch(TIMESTAMP '{s}') AS BIGINT) // 1800 - 1 AS h, RRP
  FROM {_p(root, 'TRADINGPRICE')} WHERE SETTLEMENTDATE > TIMESTAMP '{s}' AND SETTLEMENTDATE <= TIMESTAMP '{e}'
  QUALIFY row_number() OVER (PARTITION BY REGIONID, SETTLEMENTDATE {newest_tp}) = 1)
SELECT 'tp', REGIONID, list(h ORDER BY h), list(RRP ORDER BY h) FROM tp GROUP BY REGIONID""" if trading else ""
    return f"""
WITH dp AS (
  SELECT REGIONID, CAST(epoch(SETTLEMENTDATE) - epoch(TIMESTAMP '{s}') AS BIGINT) // 300 - 1 AS i, RRP
  FROM {_p(root, 'DISPATCHPRICE')}
  WHERE INTERVENTION = 0 AND SETTLEMENTDATE > TIMESTAMP '{s}' AND SETTLEMENTDATE <= TIMESTAMP '{e}'
  QUALIFY row_number() OVER (PARTITION BY REGIONID, SETTLEMENTDATE {newest_dp}) = 1){tp}
{"UNION ALL" if trading else ""} SELECT 'dp', REGIONID, list(i ORDER BY i), list(RRP ORDER BY i) FROM dp GROUP BY REGIONID
"""


def units_sql(root: str, m: str, st_lastchanged: bool, pa_lastchanged: bool, fuel_expr: str) -> str:
    """Each unit's registration as it stood at the end of the month: who was registered from AEMO's dated
    rows, and the station's and company's names as they stood then (see NAMED_AS_AT)."""
    _, e = bounds(m)
    return f"""
WITH dds AS (
  SELECT DUID, REGIONID, DISPATCHTYPE, STATIONID, PARTICIPANTID FROM {_p(root, 'DUDETAILSUMMARY')}
  WHERE START_DATE < TIMESTAMP '{e}'
  QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1),
st AS (SELECT STATIONID, STATIONNAME FROM {_p(root, 'STATION')} QUALIFY row_number() OVER (PARTITION BY STATIONID {as_at_order(st_lastchanged, e)}) = 1),
pa AS (SELECT PARTICIPANTID, NAME FROM {_p(root, 'PARTICIPANT')} QUALIFY row_number() OVER (PARTITION BY PARTICIPANTID {as_at_order(pa_lastchanged, e)}) = 1),
gens AS (
  SELECT DUID, GENSETID FROM {_p(root, 'DUALLOC')}
  QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
fuel AS (
  SELECT DUID, {fuel_expr} AS grp
  FROM gens JOIN (SELECT DISTINCT GENSETID, CO2E_ENERGY_SOURCE FROM {_p(root, 'GENUNITS')}) g USING (GENSETID)
  GROUP BY DUID)
SELECT b.DUID, dds.REGIONID, dds.DISPATCHTYPE, st.STATIONNAME, dds.PARTICIPANTID, pa.NAME, coalesce(fuel.grp, 'other')
FROM (SELECT DISTINCT DUID FROM bidders) b
LEFT JOIN dds USING (DUID) LEFT JOIN st USING (STATIONID) LEFT JOIN pa USING (PARTICIPANTID) LEFT JOIN fuel USING (DUID)
ORDER BY 1
"""


def _num(v, nd=2):
    if v is None:
        return None
    v = round(float(v), nd)
    return int(v) if v == int(v) else v


def no_direction(con, root: str, m: str, has_dir: bool, two_way: set[str]) -> list[dict]:
    """Two-way units with bids this month on rows without a direction: which side each bid is for can't be told, so say so."""
    if not two_way:
        return []
    s, e = bounds(m)
    none = "nullif(trim(CAST(DIRECTION AS VARCHAR)), '') IS NULL" if has_dir else "true"
    rows = con.execute(f"""SELECT DUID, count(*) FROM {_p(root, 'BIDPEROFFER_D')} WHERE BIDTYPE = 'ENERGY' AND INTERVAL_DATETIME > TIMESTAMP '{s}'
        AND INTERVAL_DATETIME <= TIMESTAMP '{e}' AND {none} AND DUID IN ({", ".join("'" + d.replace("'", "''") + "'" for d in sorted(two_way))}) GROUP BY 1 ORDER BY 1""").fetchall()
    return [{"kind": "direction", "unit": d, "month": m, "rows": n, "why": "a two-way unit's bids without a direction"} for d, n in rows]


def build_month(store_dir: str, m: str, built_at: str, credit) -> tuple[dict[str, dict], dict[str, dict], list[dict], str | None]:
    """{key: file} for one month, the units' registration {slug: info}, what was left out and why, and
    the newest day with a dispatch target."""
    import duckdb

    from display import build  # the day build's helpers: columns, newest, fuel grouping, has_table

    root = os.path.abspath(store_dir)
    if not all(build.has_table(root, t) for t in ("BIDPEROFFER_D", "BIDDAYOFFER_D", "DISPATCHLOAD", "DISPATCHPRICE")):
        return {}, {}, [], None
    s, e = bounds(m)
    n = int((e - s).total_seconds() // 300)
    has_dir = {t: "DIRECTION" in build.columns(root, t) for t in BID_TABLES}
    con = duckdb.connect()
    con.execute("CREATE TEMP TABLE loads AS " + (loads_sql(root, m, "DISPATCHSUBTYPE" in build.columns(root, "DUDETAILSUMMARY"))
                                                 if build.has_table(root, "DUDETAILSUMMARY") else "SELECT NULL::VARCHAR AS DUID WHERE false"))
    con.execute(f"""CREATE TEMP TABLE bidders AS SELECT DISTINCT DUID FROM {_p(root, 'BIDPEROFFER_D')}
                    WHERE BIDTYPE = 'ENERGY' AND INTERVAL_DATETIME > TIMESTAMP '{s}' AND INTERVAL_DATETIME <= TIMESTAMP '{e}'""")
    runs = con.execute(bids_sql(root, m, has_dir["BIDPEROFFER_D"], newest_offer(root, "BIDPEROFFER_D"))).fetchall()
    bprices = con.execute(band_prices_sql(root, m, has_dir["BIDDAYOFFER_D"], newest_offer(root, "BIDDAYOFFER_D"))).fetchall()
    targets = {duid: (idx, mw) for duid, idx, mw in con.execute(targets_sql(root, m)).fetchall()}
    trading = m < FIVE_MINUTE_SETTLEMENT and build.has_table(root, "TRADINGPRICE")
    prices = con.execute(prices_sql(root, m, trading, build.newest(root, "DISPATCHPRICE"),
                                    build.newest(root, "TRADINGPRICE") if trading else "")).fetchall()
    info = {}
    if all(build.has_table(root, t) for t in ("DUDETAILSUMMARY", "STATION", "PARTICIPANT", "DUALLOC", "GENUNITS")):
        fuel_expr = build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
        for duid, reg, dtype, station, pid, pname, grp in con.execute(units_sql(
                root, m, "LASTCHANGED" in build.columns(root, "STATION"), "LASTCHANGED" in build.columns(root, "PARTICIPANT"),
                fuel_expr)).fetchall():
            info[duid] = {"region": reg, "type": (dtype or "GENERATOR").upper(), "station": station, "participant": pid,
                          "company": pname, "fuel": grp, "fuel_detail": build.fuel_detail(duid)}

    files, skipped = {}, no_direction(con, root, m, has_dir["BIDPEROFFER_D"], {d for d, i in info.items() if i["type"] == "BIDIRECTIONAL"})
    first_day = s.date().isoformat()
    days = n // 288
    # Regional prices, once per region.
    reg_prices = {}
    for kind, reg, idx, vals in prices:
        if reg not in REGIONS:
            continue
        r = reg_prices.setdefault(reg, {"price": [None] * n, "trading_price": [None] * (n // 6) if trading else None})
        arr = r["price"] if kind == "dp" else r["trading_price"]
        for i, v in zip(idx, vals):
            if 0 <= i < len(arr):
                arr[i] = _num(v)
    for reg, r in reg_prices.items():
        files[f"bids/price/{REGIONS[reg]}/{m}.json"] = {
            "region": reg, "month": m, "first_day": first_day, "days": days, "time": TIME_NOTE, "interval_minutes": 5,
            "first_interval_end": f"{first_day}T00:05", "price": r["price"],
            "trading_price": r["trading_price"], "units": "$/MWh",
            "method": ("price: AEMO's 5-minute regional price, intervention runs left out. trading_price (before 1 October "
                       "2021): AEMO's half-hourly settlement price, which estimated market revenue uses before five-minute settlement."),
            "source": "AEMO NEMWEB: DISPATCHPRICE" + ("; TRADINGPRICE" if trading else ""), "credit": credit(s.year),
            "licence": LICENCE, "built_at": built_at}
    # Each unit.
    by_unit: dict[str, dict] = {}
    for duid, dr, i, mx, *bands in runs:
        u = by_unit.setdefault(duid, {})
        u.setdefault(dr, {"prices": {}, "runs": []})["runs"].append([int(i), _num(mx, 1)] + [_num(b, 1) for b in bands])
    for duid, dr, day, *pb in bprices:
        if duid in by_unit:
            by_unit[duid].setdefault(dr, {"prices": {}, "runs": []})["prices"][day] = [_num(p) for p in pb]
    slugs = {}
    for duid, bids in sorted(by_unit.items()):
        meta = info.get(duid, {})
        reg = meta.get("region")
        if reg not in REGIONS:
            skipped.append({"kind": "bids", "unit": duid, "month": m, "why": "no region in AEMO's registration records"})
            continue
        sl = slug(duid)
        if sl in slugs and slugs[sl] != duid:
            raise SystemExit(f"two units share the slug {sl}: {slugs[sl]} and {duid}")
        slugs[sl] = duid
        # A unit registered as a load that offers under GEN is a demand response unit: it offers to cut a site's
        # use, like a generator offers output, so its dispatch target (the cut) stays above zero.
        demand_response = meta.get("type") == "LOAD" and "GEN" in bids and "LOAD" not in bids
        sign = -1 if meta.get("type") == "LOAD" and not demand_response else 1  # consumption below zero, like two-way units'
        target = [None] * n
        idx, mw = targets.get(duid, ([], []))
        for i, v in zip(idx, mw):
            if 0 <= i < n and v is not None:
                target[i] = _num(sign * v, 1) if v else 0
        files[f"bids/unit/{sl}/{m}.json"] = {
            "duid": duid, "slug": sl, "month": m, "first_day": first_day, "days": days, "time": TIME_NOTE,
            "interval_minutes": 5, "first_interval_end": f"{first_day}T00:05",
            "region": reg, "type": meta.get("type"), "fuel": meta.get("fuel"), "fuel_detail": meta.get("fuel_detail"), "station": meta.get("station"),
            "company": meta.get("company"), "participant": meta.get("participant"), "demand_response": demand_response,
            "bids": bids, "target": target,
            "price_file": f"/data/bids/price/{REGIONS[reg]}/{m}.json",
            "method": ("bids: for each direction (GEN offers to generate; LOAD bids to consume), prices maps each trading day "
                       "(AEMO's trading day runs from 4 am, so a calendar day uses two) to its ten band prices in $/MWh, and runs "
                       "lists change points [interval, maximum availability, MW in bands 1 to 10]: each holds from its interval "
                       "until the next, and a run of nulls marks intervals with no bid. Intervals count from 0, the 5 minutes "
                       "ending 00:05 on the first day. target: the dispatch target in MW for each interval (intervention runs left "
                       "out), consumption below zero. demand_response: true for a unit AEMO registers as a load that offers "
                       "under GEN, which is how a demand response unit offers to cut a site's use; its dispatch target, the "
                       "cut, stays above zero. company: the participant AEMO lists for the unit at the end of the month, "
                       "which may trade the unit for its owners." + (REBUILT_METHOD if rebuilt(m) else "")),
            **({"rebuilt": True} if rebuilt(m) else {}), "words": WORDS, "units": "MW, except prices in $/MWh", "source": SOURCE, "credit": credit(s.year),
            "licence": LICENCE, "built_at": built_at}
    files.update(stack_files(files, m, first_day, days, {r: v["price"] for r, v in reg_prices.items()}, built_at, credit(s.year)))
    units = {slug(d): {"duid": d, **{k: v for k, v in i.items() if k != "participant"}} for d, i in info.items() if d in by_unit}
    last = max((max(idx) for idx, _ in targets.values() if idx), default=None)
    latest = (s + timedelta(minutes=5 * last)).date().isoformat() if last is not None else None
    return files, units, skipped, latest


def index(listing: dict[str, int], units: dict[str, dict], previous: dict | None, built_at: str, latest: str | None = None) -> dict:
    """bids/units.json: each unit on hand with its months (first, last, and any missing in between) and its newest registration."""
    from display import build  # the fuel grouping from AEMO's registration list (build.OTHER_UNITS)

    months: dict[str, list[str]] = {}
    for k in listing:
        mt = UNIT_KEY.match(k)
        if mt:
            months.setdefault(mt.group(1), []).append(mt.group(2))
    known = {**((previous or {}).get("units") or {}), **units}
    out = {}
    for sl, ms in sorted(months.items()):
        ms.sort()
        y, mo = map(int, ms[0].split("-"))
        expect = []
        while f"{y:04d}-{mo:02d}" <= ms[-1]:
            expect.append(f"{y:04d}-{mo:02d}")
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
        meta = known.get(sl, {})
        row = {k: meta.get(k) for k in ("duid", "station", "region", "fuel", "type", "company")}
        # The grouping from AEMO's registration list (build.OTHER_UNITS) applies to every unit listed, built this time or not.
        if row["duid"] in build.FUEL_OVERRIDE:
            row["fuel"] = build.FUEL_OVERRIDE[row["duid"]]
        row["fuel_detail"] = build.fuel_detail(row["duid"])
        out[sl] = {**row, "first": ms[0], "last": ms[-1], "missing": [x for x in expect if x not in set(ms)]}
    latest = max(x for x in (latest, (previous or {}).get("latest_day")) if x) if (latest or (previous or {}).get("latest_day")) else None
    return {"built_at": built_at, "latest_day": latest, "units": out, "gap": [], "gap_note": "", "rebuilt": list(REBUILT), "rebuilt_note": REBUILT_NOTE, "words": WORDS,
            "note": "Each unit with bids on hand: its months, and its station, region, fuel, type and company from AEMO's "
                    "registration records as at its newest month.", "source": SOURCE}


STACK_METHOD = ("units: every unit in the region with bids that day, in unit order. For each: AEMO's unit code, station, company "
                "(the participant AEMO lists for it at the end of the month), fuel group, kind (AEMO's dispatch type) and, for each "
                "direction (GEN offers to generate; LOAD bids to consume), prices: the ten band prices in $/MWh for each trading day "
                "the day spans (AEMO's trading day runs from 4 am, so the intervals ending up to 04:00 use the earlier day's), and "
                "runs: change points [interval, maximum availability, MW in bands 1 to 10], each holding from its interval until the "
                "next (the first is the bid in force at midnight), a run of nulls marking intervals with no bid. target: the dispatch "
                "target in MW for each interval (intervention runs left out), consumption below zero. price: the regional price for "
                "each interval. Intervals count from 0, the 5 minutes ending 00:05. From the same records as bids/unit/ and bids/price/.")


def stack_files(files: dict, m: str, first_day: str, days: int, prices: dict, built_at: str, credit: str) -> dict:
    """bids/stack/<region>/<day>.json for each region and day of the month, from the month's unit files (already built)."""
    by_region: dict[str, list[dict]] = {}
    for k, f in files.items():
        if k.startswith("bids/unit/"):
            by_region.setdefault(f["region"], []).append(f)
    out = {}
    d0 = date.fromisoformat(first_day)
    for reg, docs in by_region.items():
        docs.sort(key=lambda f: f["duid"])
        for d in range(days):
            day = (d0 + timedelta(days=d)).isoformat()
            before = (d0 + timedelta(days=d - 1)).isoformat()
            i0 = d * 288
            units = []
            for f in docs:
                bids = {}
                for dr, bd in (f.get("bids") or {}).items():
                    held, day_runs = None, []
                    for r in bd.get("runs") or []:
                        if r[0] <= i0:
                            held = r
                        elif r[0] < i0 + 288:
                            day_runs.append([r[0] - i0] + r[1:])
                        else:
                            break
                    if held is not None and not (day_runs and day_runs[0][0] == 0):
                        day_runs.insert(0, [0] + held[1:])
                    pr = {t: bd["prices"][t] for t in (before, day) if t in (bd.get("prices") or {})}
                    if any(r[1] is not None for r in day_runs):
                        bids[dr] = {"prices": pr, "runs": day_runs}
                target = f["target"][i0:i0 + 288]
                if not bids and all(v is None for v in target):
                    continue
                units.append({"unit": f["duid"], "station": f.get("station"), "company": f.get("company"), "fuel": f.get("fuel"),
                              "fuel_detail": f.get("fuel_detail"), "kind": f.get("type"), "demand_response": f.get("demand_response", False),
                              "bids": bids, "target": target})
            if not units:
                continue
            out[f"bids/stack/{REGIONS[reg]}/{day}.json"] = {
                "region": reg, "date": day, "time": TIME_NOTE, "interval_minutes": 5, "first_interval_end": f"{day}T00:05",
                "price": (prices.get(reg) or [None] * (days * 288))[i0:i0 + 288], "units": units,
                "method": STACK_METHOD + (REBUILT_METHOD if rebuilt(m) else ""), **({"rebuilt": True} if rebuilt(m) else {}), "words": WORDS, "source": SOURCE, "credit": credit, "licence": LICENCE, "built_at": built_at}
    return out


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str], now: datetime | None = None) -> dict:
    """Builds the bid files for the months asked for, one month at a time, and rewrites bids/units.json."""
    import json
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timezone

    from display import build, fit

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    listing = {}
    for t in BID_TABLES + DISPATCH_TABLES + STANDING_TABLES:
        listing.update(read_bucket.list(f"parquet/{t}/"))
    rec = {"built_at": built_at, "months": months, "raw_files": 0, "raw_bytes": 0,
           "written": {"unit": 0, "price": 0, "stack": 0}, "bytes_written": 0, "skipped": []}
    units: dict[str, dict] = {}
    latest = None
    site_before = site_bucket.list("")
    total_before = sum(site_before.values())
    held = build.withheld()
    # A long history is built a batch of months at a time: each batch's raw files are fetched, its months
    # built, and its bid and dispatch files deleted, so the disk holds one batch and each month's queries
    # read only its own batch.
    for c in range(0, len(months), BATCH):
        part = months[c:c + BATCH]
        keys = {k: v for k, v in raw_keys(listing, part).items() if not os.path.exists(os.path.join(store_dir, *k.split("/")))}
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda k: read_bucket.download(k, os.path.join(store_dir, *k.split("/"))), sorted(keys)))
        rec["raw_files"] += len(keys)
        rec["raw_bytes"] += sum(keys.values())
        for m in part:
            files, u, skipped, newest_day = build_month(store_dir, m, built_at, build.credit)
            latest = max(x for x in (latest, newest_day) if x) if (latest or newest_day) else None
            files = {k: v for k, v in files.items() if k not in held}
            units.update(u)
            rec["skipped"] += skipped
            blobs = {k: (json.dumps(v, separators=(",", ":")) + "\n").encode() for k, v in files.items()}
            new_bytes = sum(len(b) for b in blobs.values()) - sum(site_before.get(k, 0) for k in blobs)
            if total_before + new_bytes > build.SITE_GUARD_BYTES:
                raise SystemExit(f"{m}: the public bucket would pass its {build.SITE_GUARD_BYTES / 1e9:.0f} GB guard; nothing more written")
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda kv: site_bucket.put_bytes(kv[0], kv[1]), blobs.items()))
            total_before += new_bytes
            rec["written"]["unit"] += sum(1 for k in blobs if k.startswith("bids/unit/"))
            rec["written"]["price"] += sum(1 for k in blobs if k.startswith("bids/price/"))
            rec["written"]["stack"] += sum(1 for k in blobs if k.startswith("bids/stack/"))
            rec["bytes_written"] += sum(len(b) for b in blobs.values())
            rec.setdefault("by_month", {})[m] = {"units": sum(1 for k in blobs if k.startswith("bids/unit/")),
                                                  "bytes": sum(len(b) for b in blobs.values())}
            # Offers against what the units were dispatched to do, which owes nothing to how an offer was chosen (fit.py).
            sums = {"GEN": [0, 0], "LOAD": [0, 0]}
            for k, f in files.items():
                if k.startswith("bids/unit/"):
                    for d, c in fit.count(f).items():
                        sums[d] = [x + y for x, y in zip(sums[d], c)]
            rec["by_month"][m]["above_offer_pct"] = {d: fit.share(c) for d, c in sums.items()}
            print(f"  {m}: {rec['by_month'][m]['units']} units, {rec['by_month'][m]['bytes'] / 1e6:.1f} MB; dispatched above the offer: generating {fit.share(sums['GEN'])}%, charging or pumping {fit.share(sums['LOAD'])}%", flush=True)
            if fit.faults({m: sums}):
                print(f"::warning::{m}: {fit.share(sums['LOAD'])}% of charging and pumping intervals are above the offer; its offers may be the wrong ones (scripts/display/fit.py)", flush=True)
        for k in raw_keys(listing, part):
            if k.split("/")[1] not in STANDING_TABLES:
                path = os.path.join(store_dir, *k.split("/"))
                if os.path.exists(path):
                    os.remove(path)
    listing = site_bucket.list("bids/")
    try:
        previous = json.loads(site_bucket.get_bytes("bids/units.json"))
    except Exception:  # noqa: BLE001 - none yet
        previous = None
    idx = index(listing, units, previous, built_at, latest)
    site_bucket.put_bytes("bids/units.json", (json.dumps(idx, separators=(",", ":")) + "\n").encode())
    rec["units_on_hand"] = len(idx["units"])
    rec["bucket_bytes"] = total_before
    rec["unit_files_on_hand"] = sum(1 for k in listing if UNIT_KEY.match(k))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record.json"), "w") as fh:
        json.dump(rec, fh, indent=1, default=str)
    extra = build.unexpected(site_bucket.list(""))
    if extra:
        raise SystemExit(f"the public bucket holds {len(extra)} file(s) the builds don't make: {extra[:10]}")
    return rec


def main(argv=None) -> int:
    import argparse
    import json

    from aemo import r2
    from display import build

    p = argparse.ArgumentParser(description="Build the data site's bid files (scripts/display/bids.py).")
    p.add_argument("--months", default="recent", help="recent, last13, YYYY-MM or YYYY-MM..YYYY-MM")
    p.add_argument("--check", type=int, default=0, help="check this many random unit-days against the raw tables instead of building")
    p.add_argument("--seed", type=int, default=0, help="the check's random seed (0: from the clock)")
    p.add_argument("--stats", action="store_true", help="build the unit and company statistics from the bid files instead")
    p.add_argument("--setters", action="store_true", help="add up who set the price (scripts/display/setters.py) instead")
    p.add_argument("--record", action="store_true", help="build the record for the reality check (scripts/display/record.py) instead")
    p.add_argument("--audit", choices=("daily", "full"), help="run audit part A (scripts/display/audit.py) instead")
    p.add_argument("--summary", action="store_true", help="build every year's daily summaries (scripts/display/summary.py) instead")
    p.add_argument("--curtail", action="store_true", help="add up wind and solar curtailment (scripts/display/curtail.py) instead")
    p.add_argument("--constraints", action="store_true", help="build the binding limits (scripts/display/constraints.py) for --months (or all) instead")
    p.add_argument("--emissions", action="store_true", help="estimate emissions (scripts/display/emissions.py) for --months (or all) instead")
    p.add_argument("--collected", metavar="DAY", help="compare a day the collectors gathered with the live panel's files, and with AEMO's records if the store has them (scripts/display/collected.py)")
    p.add_argument("--fit", action="store_true", help="how often units were dispatched above their published offers (scripts/display/fit.py) for --months (or all) instead; reads only")
    p.add_argument("--same", action="store_true", help="compare production's bid files for --months with development's (scripts/display/same.py) instead; reads only")
    p.add_argument("--ties", action="store_true", help="count rows of AEMO's that a build can't tell apart (scripts/display/ties.py) for --months (or all) instead, or with --record, in the bids, or with --setters, which copy of a dispatch target fits AEMO's own totals; reads only")
    p.add_argument("--rooftop", metavar="DAY..DAY", help="fill the collectors' rooftop solar files for past days from AEMO's weekly bundles and half-hour files (scripts/display/rooftop_fill.py), one file at a time")
    p.add_argument("--most", type=int, help="with --rooftop: stop after this many requests")
    p.add_argument("--rebids", metavar="DAY", help="build every rebid of a trading day from AEMO's file kept on a morning (YYYY-MM-DD, several separated by commas, or new: those not built yet; scripts/display/rebids.py)")
    p.add_argument("--look", action="store_true", help="with --rebids: only say what the file holds")
    p.add_argument("--ask", action="store_true", help="build the question box's tables (scripts/display/ask.py) instead; with --check, check them")
    p.add_argument("--store", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    read = r2.R2Bucket.from_env()
    if a.ties:
        from display import ties

        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        rec = ties.settle(read, a.store, months or []) if a.setters else ties.run_bids(read, a.store, months or []) if a.record else ties.run(read, a.store, months)
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "ties.json"), "w") as fh:
            json.dump(rec, fh, indent=1, default=str)
        return 0
    if a.rooftop:
        from display import rooftop_fill

        first, _, last = a.rooftop.partition("..")
        rec = rooftop_fill.run(build.site_bucket(*build.site_keys()), first, last or first, most=a.most)
        print(json.dumps(rec))
        return 3 if rec["refused"] else 0
    if a.rebids and a.look:
        from display import rebids

        rec = rebids.look(build.site_bucket(*build.site_keys()), a.rebids, a.store)
        for t in rec["tables"]:
            print(f"{t['report']},{t['subtype']} v{t['version']}: {t['rows']} rows; " + json.dumps({k: v for k, v in t.items() if k not in ("report", "subtype", "version", "rows")}))
        print(json.dumps({k: v for k, v in rec.items() if k != "tables"}))
        return 0
    if a.rebids:
        from display import rebids

        rec = rebids.run(build.site_bucket(*build.site_keys()), a.store, None if a.rebids == "new" else a.rebids.split(","))
        print(f"rebids: {len(rec)} trading day{'' if len(rec) == 1 else 's'} built")
        return 0
    if a.fit:
        from display import fit

        key, secret = build.site_keys()
        rec = fit.run(build.site_bucket(key, secret), None if a.months in ("", "all") else build.months_for(a.months, build.market_today()))
        print(f"fit: {len(rec)} months; offers that don't fit: {fit.faults(rec) or 'none'}")
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "fit.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        return 0
    if a.same:
        from display import same

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        rec = same.compare(site.prod, site.dev, build.months_for(a.months, build.market_today()))
        print("\n".join(same.words(rec)))
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "same.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        return 0
    if a.collected:
        from display import collected

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        rec = {"panel": collected.panel_day(site, a.collected), "report": collected.report_day(read, site, a.store, a.collected)}
        q = rec["panel"]
        print(f"collected {a.collected}: {q['held']['dispatch']} and {q['held']['scada']} intervals held, {q['from']} to {q['to']}")
        for side in ("the live panel's files", "the collectors' day file"):
            if side in q:
                print(f"against {side}: {'every figure agrees' if q[side]['pass'] else 'SHORT'}; intervals they have and the collectors lack: {q[side]['they_have_and_the_collectors_lack']}")
                print("\n".join(collected.words(side, q[side]["checks"])))
        r = rec["report"]
        print("against AEMO's records: none in the store for the day yet" if r is None else f"against AEMO's records, {r['records']}: {'every figure agrees' if r['pass'] else 'SHORT'}")
        if r:
            print("\n".join(collected.words("AEMO", r["checks"])))
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "collected.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
        return 0
    if a.audit:
        from display import audit

        key, secret = build.site_keys()
        rec = audit.run(build.site_bucket(key, secret), a.out, a.audit, read_bucket=read, store_dir=a.store,
                        mcp_url=os.environ.get("NEMDATA_MCP_URL", "https://nemdata.gencost2050.au/mcp"))
        for name, c in rec["checks"].items():
            print(f"audit {name}: {'pass' if c.get('pass') else 'FAIL'}")
        print(f"audit ({a.audit}): {'pass' if rec['pass'] else 'FAIL'}; proposed balance tolerances (MW): {rec['proposed_tolerance_mw']}")
        # The collectors' days against AEMO's finals (scripts/display/collected.py). Nothing uses their figures yet, so a
        # failure here is said, and never fails the audit.
        from display import collected

        try:
            res = collected.run(read, build.site_bucket(key, secret), os.path.join(a.store, "collected"))
            for d in res["compared"]:
                print("collected " + collected.line(d, res["days"][d]))
            print(f"collected: {len(res['compared'])} days compared, {len(res['waiting'])} waiting for AEMO's finals")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::the collectors' comparison failed: {type(e).__name__}: {e}")
        return 0
    if a.summary:
        from display import summary

        key, secret = build.site_keys()
        rec = summary.run(read, build.site_bucket(key, secret), a.store, a.out)
        print(f"summaries: {rec['files']} region-years ({rec['years'][0]} to {rec['years'][-1]}), {rec['bytes_written'] / 1e6:.2f} MB written")
        return 0
    if a.curtail:
        from display import curtail

        key, secret = build.site_keys()
        rec = curtail.run(read, build.site_bucket(key, secret), a.store, a.out)
        print(f"curtailment: {rec['months']} months of dispatch records read, {rec['months_with_forecast']} with AEMO's forecast; "
              f"{rec['bytes_written'] / 1e3:.0f} KB written")
        return 0
    if a.constraints:
        from display import constraints

        key, secret = build.site_keys()
        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        rec = constraints.run(read, build.site_bucket(key, secret), a.store, a.out, months)
        print(f"constraints: {len(rec['months'])} months, {rec['files']} files, {rec['bytes_written'] / 1e6:.1f} MB written; largest {rec['largest_file'] / 1e3:.0f} KB")
        return 0
    if a.emissions:
        from display import emissions

        key, secret = build.site_keys()
        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        rec = emissions.run(read, build.site_bucket(key, secret), a.store, a.out, months)
        print(f"emissions: {len(rec['months'])} months, {rec['files']} files, {rec['bytes_written'] / 1e6:.1f} MB written; factors {rec['snapshots']}")
        for k, v in rec["against_aemo"].items():
            print(f"  {k}: {v['ours_mt']} Mt, AEMO's report {v['aemo_mt']} Mt ({v['difference_pct']:+}%)")
        return 0
    if a.ask:
        from display import ask

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        if a.check:
            from display import ask_check

            seed = a.seed or int(datetime.now().timestamp())
            res = ask_check.check(read, site, a.store, a.check, seed)
            print(f"the question box: {res['checked']} random questions answered from the tables and from AEMO's raw tables (seed {seed}): "
                  f"{res['matched']} give the same answer" + (f"; differing: {', '.join(res['differing'])}" if res["differing"] else ""))
            os.makedirs(a.out, exist_ok=True)
            with open(os.path.join(a.out, "ask-check.json"), "w") as fh:
                json.dump(res, fh, indent=1)
            return 0 if res["checked"] and res["matched"] == res["checked"] else 2
        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        rec = ask.run(read, site, a.store, a.out, months)
        print(f"the question box: {len(rec['months'])} months; {rec['region_files']} region-years and {rec['link_files']} link-years written "
              f"({rec['bytes_written'] / 1e6:.2f} MB); {rec['caps']} price caps; index: {rec['index']}")
        return 0
    if a.check:
        from display import bids_check

        seed = a.seed or int(datetime.now().timestamp())
        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        res = bids_check.check(read, a.store, months, a.check, seed)
        print(f"checked {res['checked']} random unit-days against AEMO's raw tables (seed {seed}): {res['matched']} match in every "
              f"figure" + (f"; differing: {', '.join(f'{k} in {v}' for k, v in sorted(res['differing'].items()))}" if res["differing"] else ""))
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "check.json"), "w") as fh:
            json.dump(res, fh, indent=1)
        return 0 if res["checked"] and res["matched"] == res["checked"] else 2
    if a.record:
        from display import record

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        rec = record.run(read, site, a.store, a.out)
        print(f"the record: {rec['months']} months of unit output ({rec['complete_months']} complete), {rec['counts']['units']} generating units, "
              f"{rec['counts']['built']} first generating since December 2010 ({rec['counts']['took_over']} taking over from another), "
              f"{rec['counts']['stopped']} stopped; {rec['bytes_written'] / 1e3:.0f} KB written")
        return 0
    if a.setters:
        from display import setters

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        # "all", a month, a range, or a comma list of them (the price-setter load passes the months it loaded).
        months = None if a.months in ("", "all") else sorted({m for part in a.months.split(",") if part.strip()
                                                               for m in build.months_for(part.strip(), build.market_today())})
        rec = setters.run(read, site, a.store, a.out, months)
        print(f"who set the price: {len(rec['months'])} months built ({rec['bytes_written'] / 1e6:.2f} MB), {rec['on_hand']} on hand; "
              f"fuels for {rec['units_with_fuel']} registered units; months with units of no registered fuel: {len(rec['units_without_fuel'])}")
        return 0
    if a.stats:
        from display import stats

        key, secret = build.site_keys()
        site = build.site_bucket(key, secret)
        months = None if a.months in ("", "all") else build.months_for(a.months, build.market_today())
        rec = stats.run(read, site, a.store, a.out, months)
        print(f"statistics for {len(rec['months'])} months ({rec['bytes_written'] / 1e6:.1f} MB); {rec['on_hand']} months on hand; "
              f"registered capacity for {rec['units_with_capacity']} units")
        return 0
    months = build.months_for(a.months, build.market_today())
    key, secret = build.site_keys()
    site = build.site_bucket(key, secret)
    rec = run(read, site, a.store, a.out, months)
    print(f"months {', '.join(rec['months']) or '(none outside the archive gap)'}: read {rec['raw_files']} files "
          f"({rec['raw_bytes'] / 1e6:.0f} MB); wrote {rec['written']['unit']} unit-months and {rec['written']['price']} "
          f"region-months of prices ({rec['bytes_written'] / 1e6:.1f} MB); skipped {len(rec['skipped'])}; "
          f"on hand: {rec['units_on_hand']} units, {rec['unit_files_on_hand']} unit-months; public bucket "
          f"{rec['bucket_bytes'] / 1e9:.2f} GB of its {build.SITE_GUARD_BYTES / 1e9:.0f} GB guard")
    for s in rec["skipped"][:20]:
        print(f"  skipped {s['unit']} {s['month']}: {s['why']}")
    return 0
