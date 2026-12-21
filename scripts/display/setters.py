"""Who set the price: AEMO's price-setter records added up by fuel and region, for the data site's view.

AEMO's dispatch engine records, for each 5-minute interval and region, the offers that set the energy
price (NEMWEB's NEMDE archive; stored as parquet/PRICESETTER/, see scripts/aemo/pricesetter.py). We count
them the way the Australian Energy Regulator does (Wholesale electricity market performance report,
methods, "Price setter by fuel type"):

  - energy offers only: a generator's offer (ENOF), a two-way unit's offer to generate (BDOF,GEN), a
    load's bid (LDOF) and a two-way unit's bid to consume (BDOF,LOAD). Frequency-service offers that
    move the energy price through co-optimisation, the dispatch engine's tie-break helpers (tbslack) and
    network constraints have no fuel and are left out;
  - each group among a region-interval's price-setting offers counts once (two coal units count once; a
    coal unit and a gas unit count once each), and each group's share is its count over all the counts,
    so a region's shares add to 100%.

Two differences from the AER, both shown in the page's method note: loads are shown as their own groups
("Charging and pumping" for batteries and pumped hydro taking power, "Other loads" for the rest), as AEMO's
Quarterly Energy Dynamics shows battery charging; and Basslink, the Victoria-Tasmania link, which made
energy offers like a generator until it became a regulated link on 1 July 2026 (AEMO's records name no
Basslink offer after June 2026), is its own group where the AER leaves interconnectors out. The whole NEM
is the five regions' shares averaged, each region weighing the same, as AEMO's quarterly figures do.

Where AEMO re-ran a region's interval because its constraints couldn't all be met (an over-constrained
re-run, OCD), the re-run's price setters are used for that region. As the AER does, region-intervals whose
price wasn't the one the offers set are left out and counted: where AEMO's DISPATCHPRICE flags the price as
changed after dispatch (APCFLAG: administered pricing, the market price cap or floor, or a price set by
hand) or the market as suspended (MARKETSUSPENDEDFLAG), in its pricing run (INTERVENTION 0). A unit's fuel comes from AEMO's
registration (GENUNITS' CO2E_ENERGY_SOURCE through DUALLOC, the newest snapshot), grouped as on the rest
of the site; a unit with no registered fuel counts as "Other". Loads are registered with no fuel, so a load
counts as charging or pumping when it or a unit at its station (DUDETAILSUMMARY's STATIONID) is a battery
or hydro: before two-way units began in June 2024, a battery's charging side was a load of its own
(HPRL1 beside HPRG1), and pumps are loads at their hydro stations (SHPUMP at Shoalhaven); Tumut 3's
pumps (SNOWYP), at a station of their own, are named in PUMPS. Any other load is "Other loads".

For each month (trading days, 4:05 am on the 1st to 4 am on the next month's 1st, as AEMO's files run)
and region, and the whole NEM: the shares; the shares in each hour of the day (hour 0 is the intervals
ending 12:05 to 1:00 am, NEM time); the average price of the offers that set the price, for each group
(the offer as AEMO refers it to the region, RRNBANDPRICE, as the AER and AEMO report it); and how many
region-intervals were counted, had no energy offer recorded as setting the price, were left out as
adjusted or suspended, or are missing.

For the day view, each region-day's setters too: setters/day/<region>/<YYYY-MM>.json for each market
month (days midnight to midnight, NEM time, as the day files run), one string a day of 288 two-character
codes, one for each 5-minute interval: the groups that set the price as a bitmask in GROUPS order, written
in base 32 ("01" coal alone, "03" coal and gas); "00" no energy offer recorded as setting it; "zz" left out
as adjusted or suspended; "--" not in the records built. A trading month runs to 4 am on the next month's
1st, so a market month is finished by two trading months; each build merges its intervals into the file.

And which units: each month file also counts, for each region and the whole NEM, the region-intervals in which each
unit's offer was among those that set the price (units) and the same for each company, counting a company once a
region-interval however many of its units set it (companies); names come from that month's unit statistics
(bids/stats/<month>.json: the station and the company AEMO listed for the unit at the end of the month), else the
unit list. And setters/units/<region>/<YYYY-MM>.json for each market month: for each day, each 5-minute interval's
price-setting energy offers as [unit, offer price at the region ($/MWh), "gen" or "load"], "adjusted" where the
interval is left out, or null where it isn't in the records built; units maps each unit to [station, company, fuel].

    rec = run(read_bucket, site_bucket, store_dir, out_dir, months)   # months None: every month stored
"""
from __future__ import annotations

import glob
import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import build

TABLE = "PRICESETTER"
GEN = ("ENOF", "BDOF,GEN")      # offers to generate
LOAD = ("LDOF", "BDOF,LOAD")    # bids to consume
FUELS = ("coal", "gas", "hydro", "other", "battery", "wind", "solar")   # the site's fuel groups
# Every group, in the order the charts stack them (the day chart's fuel order, then the rest).
GROUPS = (*FUELS, "basslink", "charging", "loads")
LABELS = {"coal": "Coal", "gas": "Gas", "hydro": "Hydro", "other": "Other", "battery": "Batteries", "wind": "Wind",
          "solar": "Solar farms", "basslink": "Basslink", "charging": "Charging and pumping", "loads": "Other loads"}
REGIONS = ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")
INTERVALS_PER_DAY = 288
B32 = "0123456789abcdefghijklmnopqrstuv"
ADJUSTED, UNKNOWN = "zz", "--"
# Tumut 3's pumps: registered at a station of their own (SNOWY) with no unit of any fuel, so the station
# rule can't place them; they pump water for the hydro station.
PUMPS = ("SNOWYP",)
WORDS = "This shows which offers set the price, as AEMO records them. It says nothing about why."
METHOD = ("From AEMO's records of the offers that set each region's energy price every 5 minutes, counted as the "
          "Australian Energy Regulator counts them: energy offers only (frequency-service offers, the dispatch "
          "engine's tie-break helpers and network constraints are left out); each fuel among an interval's "
          "price-setting offers counts once; each fuel's share is its count over all the counts. Unlike the AER, "
          "batteries charging and pumped hydro pumping are shown as their own group, as are other loads, and "
          "Basslink, the Victoria-Tasmania link, which made offers like a generator until it became a regulated "
          "link on 1 July 2026. The whole NEM is the five "
          "regions' shares averaged. Where AEMO re-ran a region's interval because its constraints couldn't all "
          "be met, the re-run's price setters are used. Intervals whose price AEMO changed after dispatch "
          "(administered pricing, the market price cap or floor) or in which the market was suspended are left "
          "out, as the AER leaves them out. A unit's fuel is from AEMO's registration. The average "
          "offer is the price of the offers that set the price, as AEMO refers them to the region.")
UNIT_METHOD = (" units: the region-intervals in which each unit's offer was among those that set the price (a unit "
               "setting it jointly with others counts in each); companies: the same for each company, counted once a "
               "region-interval however many of its units set it, by the company AEMO listed for the unit at the end of the "
               "month; the whole NEM adds the regions' counts. unit_info: each unit's station, company and fuel.")
SOURCE = ("AEMO NEMWEB, NEMDE archive (NemPriceSetter files); price flags: DISPATCHPRICE; "
          "registration: DUALLOC, GENUNITS, DUDETAILSUMMARY")


def is_basslink(duid: str) -> bool:
    """Basslink is registered as a market network service (T-V-MNSP1), the only one since 2006."""
    return duid.upper().endswith("-MNSP1")


def group_of(dm: str, duid: str, fuel_of: dict[str, str], storage: set[str] = frozenset()) -> str | None:
    """The group a price-setting row counts for, or None if it isn't an energy offer. `storage`: the loads
    at battery or hydro stations (see fuels)."""
    if dm in GEN:
        if is_basslink(duid):
            return "basslink"
        f = fuel_of.get(duid, "other")
        return f if f in FUELS else "other"
    if dm in LOAD:
        return "charging" if duid in storage or fuel_of.get(duid) in ("battery", "hydro") else "loads"
    return None


def duid_of(unit: str | None) -> str:
    """AEMO's UNIT field names the unit first: "BW01"; Basslink's is "T-V-MNSP1,TAS1" (the link and the
    region of its offer). Joint lists ("UNIT,MARKET,BAND,...") appear only on tie-break rows, left out."""
    return (unit or "").split(",")[0].strip()


def fuels(con, root: str) -> tuple[dict[str, str], set[str]]:
    """Each unit's fuel group, from AEMO's registration (the standing tables' newest snapshot), and the
    units whose station has a battery or hydro unit (for loads, which are registered with no fuel)."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    fuel_expr = build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    con.execute(f"""
CREATE OR REPLACE TEMP TABLE unit_fuel AS
WITH gens AS (
  SELECT DUID, GENSETID FROM {p('DUALLOC')}
  QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1)
SELECT DUID, {fuel_expr} AS grp
FROM gens JOIN (SELECT DISTINCT GENSETID, CO2E_ENERGY_SOURCE FROM {p('GENUNITS')}) g USING (GENSETID)
GROUP BY DUID""")
    fuel_of = {d: g for d, g in con.execute("SELECT DUID, grp FROM unit_fuel").fetchall()}
    storage = {d for (d,) in con.execute(f"""
WITH dds AS (SELECT DUID, STATIONID FROM {p('DUDETAILSUMMARY')}
             QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1)
SELECT DISTINCT d.DUID FROM dds d JOIN dds s ON s.STATIONID = d.STATIONID JOIN unit_fuel f ON f.DUID = s.DUID
WHERE f.grp IN ('battery', 'hydro')""").fetchall()}
    return fuel_of, storage | set(PUMPS)


def month_rows(con, root: str, m: str) -> list[tuple]:
    """The month's energy-market price-setting rows: (interval end, region, unit, dispatched market,
    offer price at the region, adjusted), with a region's over-constrained re-run in place of its first run;
    `adjusted` is true where DISPATCHPRICE flags the region-interval's price as changed after dispatch or
    the market as suspended (False where the store has no DISPATCHPRICE for it)."""
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    if build.has_table(root, "DISPATCHPRICE"):
        dp = f"""SELECT SETTLEMENTDATE AS t, REGIONID AS region,
                        coalesce(CAST(APCFLAG AS INTEGER), 0) <> 0 OR coalesce(CAST(MARKETSUSPENDEDFLAG AS INTEGER), 0) <> 0 AS adjusted
                 FROM read_parquet('{root}/parquet/DISPATCHPRICE/*/*/*.parquet', hive_partitioning=true, union_by_name=true)
                 WHERE INTERVENTION = 0
                 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {build.newest(root, 'DISPATCHPRICE')}) = 1"""
    else:
        dp = "SELECT NULL::TIMESTAMP AS t, NULL::VARCHAR AS region, false AS adjusted WHERE false"
    return con.execute(f"""
WITH ps AS (SELECT PERIODID AS t, REGIONID AS region, UNIT AS unit, DISPATCHEDMARKET AS dm, CAST(RRNBANDPRICE AS DOUBLE) AS offer,
                   RUNTYPE AS rt
            FROM {src} WHERE MARKET = 'Energy'),
ocd AS (SELECT DISTINCT t, region FROM ps WHERE rt = 'OCD'),
dp AS ({dp})
SELECT ps.t, ps.region, ps.unit, ps.dm, ps.offer, coalesce(dp.adjusted, false)
FROM ps LEFT JOIN ocd o ON o.t = ps.t AND o.region = ps.region LEFT JOIN dp ON dp.t = ps.t AND dp.region = ps.region
WHERE (o.t IS NULL AND ps.rt = 'DISPATCH') OR (o.t IS NOT NULL AND ps.rt = 'OCD')""").fetchall()


def add_up(rows, fuel_of: dict[str, str], days: int, storage: set[str] = frozenset()) -> tuple[dict, dict]:
    """Each region's shares, shares by hour, average offer when setting the price and counts, and the
    whole NEM's (the regions averaged). Returns (regions, info)."""
    setters: dict[tuple, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    by_unit: dict[tuple, list] = defaultdict(list)   # (t, region) -> [[unit, offer, side], ...]
    seen: set = set()
    adjusted: set = set()
    unknown: set = set()
    for t, region, unit, dm, offer, *flag in rows:
        if region not in REGIONS:
            continue
        key = (t, region)
        seen.add(key)
        if flag and flag[0]:
            adjusted.add(key)
            continue
        duid = duid_of(unit)
        g = group_of(dm, duid, fuel_of, storage)
        if g is None:
            continue
        if g in FUELS and duid not in fuel_of:
            unknown.add(duid)
        offers = setters[key][g]
        if offer is not None:
            offers.append(offer)
        by_unit[key].append([duid, None if offer is None else round(float(offer), 2), "load" if dm in LOAD else "gen"])
    out = {}
    for reg in REGIONS:
        keys = [k for k in seen if k[1] == reg]
        left_out = sum(1 for k in keys if k in adjusted)
        counted = [k for k in keys if k not in adjusted and setters.get(k)]
        occ, price_sum, price_n = defaultdict(int), defaultdict(float), defaultdict(int)
        by_hour, hour_total = defaultdict(lambda: [0] * 24), [0] * 24
        for k in counted:
            h = (k[0] - timedelta(minutes=5)).hour
            for g, offers in setters[k].items():
                occ[g] += 1
                by_hour[g][h] += 1
                hour_total[h] += 1
                if offers:
                    price_sum[g] += sum(offers) / len(offers)
                    price_n[g] += 1
        total = sum(occ.values())
        out[reg] = {
            "intervals": len(counted), "no_offer": len(keys) - len(counted) - left_out, "adjusted": left_out,
            "missing": max(0, days * INTERVALS_PER_DAY - len(keys)),
            "share": {g: round(100 * occ[g] / total, 2) for g in GROUPS if occ[g]},
            "by_hour": {g: [round(100 * by_hour[g][h] / hour_total[h], 1) if hour_total[h] else 0.0 for h in range(24)]
                        for g in GROUPS if occ[g]},
            "avg_offer": {g: round(price_sum[g] / price_n[g], 2) for g in GROUPS if price_n[g]},
            "_sum": dict(price_sum), "_n": dict(price_n),
        }
    regs = [out[r] for r in REGIONS if out[r]["share"]]
    n = len(regs) or 1
    share = {g: round(sum(r["share"].get(g, 0) for r in regs) / n, 2) for g in GROUPS}
    by_hour = {g: [round(sum(r["by_hour"].get(g, [0] * 24)[h] for r in regs) / n, 1) for h in range(24)] for g in GROUPS}
    psum = {g: sum(r["_sum"].get(g, 0) for r in regs) for g in GROUPS}
    pn = {g: sum(r["_n"].get(g, 0) for r in regs) for g in GROUPS}
    out["all"] = {
        "intervals": sum(out[r]["intervals"] for r in REGIONS), "no_offer": sum(out[r]["no_offer"] for r in REGIONS),
        "adjusted": sum(out[r]["adjusted"] for r in REGIONS), "missing": sum(out[r]["missing"] for r in REGIONS),
        "share": {g: v for g, v in share.items() if v > 0},
        "by_hour": {g: v for g, v in by_hour.items() if share[g] > 0},
        "avg_offer": {g: round(psum[g] / pn[g], 2) for g in GROUPS if pn[g]},
    }
    for r in REGIONS:
        out[r].pop("_sum"), out[r].pop("_n")
    codes = {k: ADJUSTED if k in adjusted else code_of(setters.get(k, {})) for k in seen}
    offers = {k: ("adjusted" if k in adjusted else sorted({tuple(x) for x in by_unit.get(k, [])}, key=lambda x: (x[0], x[2]))) for k in seen}
    return out, {"unknown_units": sorted(unknown), "rows": len(rows), "codes": codes, "offers": offers}


def unit_counts(offers: dict, company_of) -> dict:
    """For each region and the whole NEM: the region-intervals each unit's offer was among those setting the price
    (units), and the same for each company, counted once a region-interval however many of its units set it."""
    out = {r: {"units": defaultdict(int), "companies": defaultdict(int)} for r in (*REGIONS, "all")}
    for (t, region), lst in offers.items():
        if region not in REGIONS or lst == "adjusted" or not lst:
            continue
        units = {u for u, _p, _s in lst}
        for u in units:
            out[region]["units"][u] += 1
            out["all"]["units"][u] += 1
        for c in {company_of(u) for u in units}:
            out[region]["companies"][c] += 1
            out["all"]["companies"][c] += 1
    return {r: {"units": dict(sorted(v["units"].items())), "companies": dict(sorted(v["companies"].items()))} for r, v in out.items()}


def code_of(groups) -> str:
    """Two base-32 characters for the set of groups that set an interval's price (GROUPS order, bit 0 first)."""
    v = sum(1 << GROUPS.index(g) for g in groups)
    return B32[v >> 5] + B32[v & 31]


def groups_of(code: str) -> list[str] | None:
    """The groups in a code, or None for "zz" (adjusted) and "--" (not in the records built)."""
    if code in (ADJUSTED, UNKNOWN):
        return None
    v = B32.index(code[0]) * 32 + B32.index(code[1])
    return [g for i, g in enumerate(GROUPS) if v >> i & 1]


def day_slot(t: datetime) -> tuple[str, int]:
    """An interval's market day and its slot: the interval ending 00:05 is slot 0, ending midnight slot 287."""
    start = t - timedelta(minutes=5)
    return start.date().isoformat(), start.hour * 12 + start.minute // 5


def next_month(m: str) -> str:
    y, mo = map(int, m.split("-"))
    return f"{y + (mo == 12):04d}-{mo % 12 + 1:02d}"


def month_days(m: str) -> int:
    first = date.fromisoformat(f"{m}-01")
    return ((first.replace(day=28) + timedelta(days=4)).replace(day=1) - first).days


def build_month(con, root: str, m: str, fuel_of: dict[str, str], built_at: str, storage: set[str] = frozenset()) -> tuple[dict | None, dict]:
    rows = month_rows(con, root, m)
    if not rows:
        return None, {"rows": 0, "unknown_units": []}
    days = month_days(m)
    regions, info = add_up(rows, fuel_of, days, storage)
    doc = {"month": m, "days": days, "time": "NEM time (AEST, no daylight saving)", "groups": list(GROUPS), "labels": LABELS,
           "regions": regions, "words": WORDS, "method": METHOD + UNIT_METHOD, "source": SOURCE, "credit": build.credit(int(m[:4])),
           "licence": "Calculations: CC BY 4.0", "built_at": built_at}
    return doc, info


def stored_months(listing: dict[str, int]) -> list[str]:
    out = set()
    for k in listing:
        parts = k.split("/")
        if len(parts) == 5 and parts[1] == TABLE and parts[3].startswith("month=") and k.endswith(".parquet"):
            out.add(parts[3].removeprefix("month="))
    return sorted(out)


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str] | None, now: datetime | None = None) -> dict:
    """Who set the price for the months asked for (None: every month stored), then the index and series
    from every month on hand. Each month's raw files are downloaded, read and removed in turn."""
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    listing = read_bucket.list(f"parquet/{TABLE}/")
    stored = stored_months(listing)
    todo = stored if months is None else [m for m in months if m in stored]
    for t in ("DUALLOC", "GENUNITS", "DUDETAILSUMMARY"):   # the registration's newest snapshot
        keys = [k for k in read_bucket.list(f"parquet/{t}/") if len(k.split("/")) == 5 and k.split("/")[3].startswith("snapshot=")]
        if not keys:
            raise SystemExit(f"no {t} snapshot in the bucket")
        newest = max(k.split("/")[3] for k in keys)
        for k in keys:
            if k.split("/")[3] == newest:
                read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
    dp_listing = read_bucket.list("parquet/DISPATCHPRICE/")
    dp_by_month: dict[str, list[str]] = defaultdict(list)
    for k, size in dp_listing.items():
        parts = k.split("/")
        if len(parts) == 5 and parts[3].startswith("month=") and k.endswith(".parquet") and size:
            dp_by_month[parts[3].removeprefix("month=")].append(k)
    con = duckdb.connect()
    fuel_of, storage = fuels(con, store_dir)
    pending: dict[tuple[str, str], dict[str, list]] = {}   # (region, market month) -> day -> 288 codes or None
    pending_units: dict[tuple[str, str], dict[str, list]] = {}   # (region, market month) -> day -> 288 offer lists or None
    try:
        latest_names = {u["duid"]: [u.get("station"), u.get("company"), u.get("fuel")] for u in json.loads(site_bucket.get_bytes("bids/units.json"))["units"].values()}
    except Exception:  # noqa: BLE001 - no unit list yet
        latest_names = {}

    def names_for(m: str) -> dict:
        """Each unit's [station, company, fuel] as the month's unit statistics give them (the company AEMO listed at
        the month's end), else the unit list's newest."""
        try:
            st = json.loads(site_bucket.get_bytes(f"bids/stats/{m}.json"))
            month = {u["duid"]: [u.get("station"), u.get("company"), u.get("fuel")] for u in st.get("units", [])}
        except Exception:  # noqa: BLE001 - no statistics for the month
            month = {}
        return {**latest_names, **month}

    def flush_units(key):
        """Merge a market month's price-setting offers into setters/units/<region>/<month>.json."""
        reg, mm = key
        path = f"setters/units/{build.REGIONS[reg]}/{mm}.json"
        doc = json.loads(site_bucket.get_bytes(path)) if path in site_bucket.list(path) else {"days": {}, "units": {}}
        names = names_for(mm)
        for d, slots in sorted(pending_units.pop(key).items()):
            old = doc["days"].get(d) or [None] * INTERVALS_PER_DAY
            doc["days"][d] = [new if new is not None else old[i] for i, new in enumerate(slots)]
        used = {u for day in doc["days"].values() for slot in day if isinstance(slot, list) for u, _p, _s in slot}
        doc["units"] = {u: names.get(u) or doc["units"].get(u) or (["Basslink", None, "basslink"] if is_basslink(u) else [None, None, fuel_of.get(u)]) for u in sorted(used)}
        doc.update({"region": reg, "month": mm, "time": "NEM time (AEST, no daylight saving)", "words": WORDS,
                    "slots": "For each day, one entry for each 5-minute interval, the interval ending 00:05 first: the energy offers "
                             "that set the region's price, each [unit, offer price at the region in $/MWh, gen or load]; [] none "
                             "recorded; \"adjusted\" left out (price changed after dispatch, or market suspended); null not in the records built.",
                    "source": SOURCE, "credit": build.credit(int(mm[:4])), "licence": "Calculations: CC BY 4.0", "built_at": built_at})
        blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(path, blob)
        rec["bytes_written"] += len(blob)
        rec["unit_files"] += 1

    def flush(key):
        """Merge a market month's codes into its file in the public bucket."""
        reg, mm = key
        path = f"setters/day/{build.REGIONS[reg]}/{mm}.json"
        doc = json.loads(site_bucket.get_bytes(path)) if path in site_bucket.list(path) else {"days": {}}
        for d, slots in sorted(pending.pop(key).items()):
            old = doc["days"].get(d, UNKNOWN * INTERVALS_PER_DAY)
            doc["days"][d] = "".join(c if c is not None else old[2 * i:2 * i + 2] for i, c in enumerate(slots))
        doc.update({"region": reg, "month": mm, "groups": list(GROUPS), "labels": LABELS, "words": WORDS,
                    "codes": "Two characters for each 5-minute interval of the day, the interval ending 00:05 first: the groups that "
                             "set the price, as a base-32 bitmask in the order of groups; 00 none recorded; zz left out as adjusted or "
                             "suspended; -- not in the records built.", "time": "NEM time (AEST, no daylight saving)", "built_at": built_at})
        blob = (json.dumps(doc, separators=(",", ":"), sort_keys=False) + "\n").encode()
        site_bucket.put_bytes(path, blob)
        rec["bytes_written"] += len(blob)
        rec["day_files"] += 1

    rec = {"built_at": built_at, "months": [], "stored": len(stored), "units_with_fuel": len(fuel_of), "day_files": 0, "unit_files": 0,
           "units_at_storage_stations": len(storage), "units_without_fuel": {}, "months_without_price_flags": [], "bytes_written": 0}
    for m in todo:
        for k in (k for k in listing if f"/month={m}/" in k):
            read_bucket.download(k, os.path.join(store_dir, *k.split("/")))
        # The price flags for the month's trading days: the month and the next one's first 4 hours.
        dp_dir = os.path.join(store_dir, "parquet", "DISPATCHPRICE")
        for dm in (m, next_month(m)):
            for k in dp_by_month.get(dm, []):
                dest = os.path.join(store_dir, *k.split("/"))
                if not os.path.exists(dest):
                    read_bucket.download(k, dest)
        doc, info = build_month(con, store_dir, m, fuel_of, built_at, storage)
        shutil.rmtree(os.path.join(store_dir, "parquet", TABLE), ignore_errors=True)
        for folder in glob.glob(os.path.join(dp_dir, "*", f"month={m}")):
            shutil.rmtree(folder, ignore_errors=True)
        if not dp_by_month.get(m):
            rec["months_without_price_flags"].append(m)
        if not doc:
            continue
        for (t, reg), c in info["codes"].items():
            d, slot = day_slot(t)
            pending.setdefault((reg, d[:7]), {}).setdefault(d, [None] * INTERVALS_PER_DAY)[slot] = c
        for (t, reg), lst in info["offers"].items():
            if reg not in REGIONS:
                continue
            d, slot = day_slot(t)
            pending_units.setdefault((reg, d[:7]), {}).setdefault(d, [None] * INTERVALS_PER_DAY)[slot] = lst if lst == "adjusted" else [list(x) for x in lst]
        names = names_for(m)
        company_of = lambda u: (names.get(u) or [None, None])[1] or ("Basslink" if is_basslink(u) else "not recorded")  # noqa: E731
        for reg, v in unit_counts(info["offers"], company_of).items():
            doc["regions"][reg].update(v)
        doc["unit_info"] = {u: names.get(u) or (["Basslink", None, "basslink"] if is_basslink(u) else [None, None, fuel_of.get(u)])
                            for u in sorted(doc["regions"]["all"]["units"])}
        for key in [k for k in pending if k[1] <= m]:   # market months this trading month finishes
            flush(key)
        for key in [k for k in pending_units if k[1] <= m]:
            flush_units(key)
        blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
        site_bucket.put_bytes(f"setters/{m}.json", blob)
        rec["months"].append(m)
        rec["bytes_written"] += len(blob)
        if info["unknown_units"]:
            rec["units_without_fuel"][m] = len(info["unknown_units"])
        a = doc["regions"]["all"]
        print(f"  {m}: {a['intervals']} region-intervals counted, {a['no_offer']} with no energy offer recorded as setting "
              f"the price, {a['adjusted']} left out as adjusted or suspended, {a['missing']} missing; "
              f"{len(info['unknown_units'])} units without a registered fuel", flush=True)
    for key in list(pending):   # the next month's first hours
        flush(key)
    for key in list(pending_units):
        flush_units(key)
    on_hand = sorted(k[len("setters/"):-5] for k in site_bucket.list("setters/") if build.MONTH.match(k[len("setters/"):-5]))
    series = {}
    for m in on_hand:
        d = json.loads(site_bucket.get_bytes(f"setters/{m}.json"))
        series[m] = {reg: v["share"] for reg, v in d["regions"].items()}
    site_bucket.put_bytes("setters/series.json", (json.dumps({"months": on_hand, "groups": list(GROUPS), "labels": LABELS, "series": series,
                                                              "words": WORDS, "built_at": built_at}, separators=(",", ":")) + "\n").encode())
    site_bucket.put_bytes("setters/index.json", (json.dumps({"months": on_hand, "newest": on_hand[-1] if on_hand else None,
                                                             "built_at": built_at}, separators=(",", ":")) + "\n").encode())
    rec["on_hand"] = len(on_hand)
    rec["images"] = month_images(site_bucket, [m for m in rec["months"] if m in on_hand], on_hand[-1] if on_hand else None)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "setters-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec


def month_images(site_bucket, months: list[str], newest: str | None) -> str:
    """img/setters/<month>.png for each month built, and img/setters/latest.png for the newest on hand, for
    sharing (scripts/display/images.py). Returns what happened; a failure here never stops the build."""
    try:
        from . import images

        made = 0
        for m in sorted(set(months) | ({newest} if newest else set())):
            doc = json.loads(site_bucket.get_bytes(f"setters/{m}.json"))
            png, _headline = images.setters_image(doc)
            site_bucket.put_bytes(f"img/setters/{m}.png", png)
            if m == newest:
                site_bucket.put_bytes("img/setters/latest.png", png)
            made += 1
        return f"{made} images"
    except Exception as e:  # noqa: BLE001 - the images are a nicety; the month files are what matter
        return f"no images: {type(e).__name__}"
