"""The data site's build: ready-made files for nemdata.gencost2050.au from the stored AEMO data.

Three kinds of ready-made file, each built only from complete data:
- day/<region>/<YYYY-MM-DD>.json: a region's market day, from November 2010 (when unit output begins);
- price/<region>/<YYYY-MM>.json: a region's month of daily price figures, from July 2009;
- link/<interconnector>/<YYYY-MM-DD>.json: an interconnector's market day, from July 2009.

For each region and market day it writes day/<region>/<YYYY-MM-DD>.json, the data behind "the latest
day on the grid":
- AEMO's 5-minute price, operational demand and net imports (AEMO's net interchange, sign turned round);
- output by fuel, summed from each unit's measured output (DISPATCH_UNIT_SCADA), with each unit's region
  and type taken from AEMO's registration data as at that time and its fuel from AEMO's genset data;
- storage charging and pumping, below zero;
- AEMO's half-hourly rooftop solar estimate (its measurement-based figure, else its satellite one, where the first is missing or blank).
A day is written only when every 5-minute interval of price, demand and unit output is present; other
days are listed as skipped. An interval where fewer than half the day's usual number of units report
counts as missing unit output in every region, so a gap is never drawn as a fall in output. Such a day
is left out, except where data/aemo/known-gaps.csv records that AEMO's own records lack those intervals
(three days): then the day is written with output by fuel and charging left blank (null) in them, the
intervals listed in output_missing and the file's note naming them (index.json also carries the notes). Until AEMO's day bundles arrive (about two days after the day), the newest
day's figures come early from AEMO's next-morning daily report (scripts/aemo/provisional.py: unit
output there is each unit's measured output as dispatch recorded it); such a day is marked
"provisional" with a note, and the next build after the bundles arrive rewrites it from them.
Rooftop solar in AEMO's monthly archive arrives later; until then a day has the estimates as AEMO first published them, where
the data site's collectors have the whole day (collected_rooftop). A day without
all 48 half-hours of it is written with rooftop solar left empty and a note, and filled in by a later
build.
For each region and month it writes price/<region>/<YYYY-MM>.json, the data behind "prices weighted by
demand": for each day, the plain average, highest and lowest 5-minute price, and the day's price weighted
by demand with the energy it weights by. The weighted price uses the price the market settled on: the
half-hourly trading price weighted by half-hourly demand before five-minute settlement began on
1 October 2021, and the 5-minute price weighted by 5-minute demand from then on. Summing price times
energy and energy over any run of days gives that run's weighted price.
For each interconnector and market day it writes link/<id>/<YYYY-MM-DD>.json: AEMO's 5-minute flow
(the dispatch target; positive from the "from" region to the "to" region), its export and import
limits, and the price at each end.
Then index.json (the days and months on hand, from the bucket itself, as first, last and missing) and
status.json (when the build ran and the newest complete day), which every page reads to show a banner
when the data is old.

It reads the private bucket with the read-only key (R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY) and writes
only to the public bucket (R2_SITE_ACCESS_KEY_ID, R2_SITE_SECRET_ACCESS_KEY), behind a 40 GB guard.
Afterwards it lists the public bucket and fails if anything there isn't a file this build makes.
The log shows counts, dates and sizes only, never AEMO's figures: this repository is public.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

REGIONS = {"NSW1": "nsw", "QLD1": "qld", "SA1": "sa", "TAS1": "tas", "VIC1": "vic"}
OUTPUT_TIMING = "Output is AEMO's reading at the start of each 5-minute interval; dispatch targets are for its end."
GROUPS = ("coal", "gas", "hydro", "wind", "solar", "battery", "other")
FUEL_GROUP = {
    "black coal": "coal", "brown coal": "coal",
    "natural gas (pipeline)": "gas", "coal seam methane": "gas", "coal mine waste gas": "gas", "ethane": "gas",
    "hydro": "hydro", "wind": "wind", "solar": "solar", "battery storage": "battery",
}
# Units counted under another group than their genset record's energy source gives, with why. German Creek
# (Queensland, 44 MW): its genset record says landfill biogas methane, but AEMO's NEM Registration and Exemption List
# (data/display/gas-technology.csv) gives waste coal mine gas, and AEMO's Quarterly Energy Dynamics counts it as gas
# (its gas figures for Q2 and Q3 2026 match ours to within 2 MW only with it counted there).
# Units outside the main groups by their genset record (data/display/other-units.csv, from AEMO's NEM Registration and
# Exemption List of 17 Dec 2026 and, for units no longer listed, GENUNITS): the batteries' old charging halves go with
# their batteries and the pumped hydro loads with hydro; the rest stay in "other", each with AEMO's words for it
# (bioenergy, demand response, liquid fuel, closed), shown wherever a unit's fuel is (fuel_detail).
OTHER_UNITS_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "other-units.csv")


def _other_units() -> dict[str, dict]:
    with open(OTHER_UNITS_CSV, encoding="utf-8") as f:
        return {r["duid"]: r for r in csv.DictReader(line for line in f if not line.startswith("#"))}


OTHER_UNITS = _other_units()
FUEL_OVERRIDE = {"GERMCRK": "gas", **{d: r["group"] for d, r in OTHER_UNITS.items() if r["group"] != "other"}}
FUEL_DETAIL = {d: r["detail"] for d, r in OTHER_UNITS.items() if r["detail"]}
# AEMO's own market units, registered to the participant AEMO Reserve Trader and not on the Registration and Exemption
# List: the RT_ units of the Reliability and Emergency Reserve Trader, and a dummy generator in each region (DG_). They
# stay in "other", named in AEMO's words.
AEMO_UNITS = (("RT_", "Reliability and Emergency Reserve Trader (AEMO's emergency reserves)"),
              ("DG_", "Dummy Generator (AEMO Reserve Trader)"))


def fuel_detail(duid: str | None) -> str | None:
    """AEMO's words for a unit outside the main fuel groups (FUEL_DETAIL, then AEMO's own units), or None."""
    if not duid:
        return None
    if duid in FUEL_DETAIL:
        return FUEL_DETAIL[duid]
    return next((words for prefix, words in AEMO_UNITS if duid.startswith(prefix)), None)
INTERVAL_TABLES = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA", "ROOFTOP_PV_ACTUAL",
                   "DISPATCHINTERCONNECTORRES", "TRADINGPRICE", "TRADINGREGIONSUM")
TRADING_TABLES = ("TRADINGPRICE", "TRADINGREGIONSUM")  # needed only before five-minute settlement
STANDING_TABLES = ("DUDETAILSUMMARY", "DUALLOC", "GENUNITS", "INTERCONNECTOR")
FIVE_MINUTE_SETTLEMENT = date(2021, 10, 1)
ROOFTOP_FROM = "2016-08"  # AEMO's rooftop solar estimates begin here
SITE_BUCKET = "nemdata-site"
# Development (NEMDATA_TARGET=development, set by the build workflows' target input): files go to nemdata-site-dev,
# which the development site reads before production's copy; reads fall back to production for everything else.
# A change to how figures are worked out is built there first and copied to production only after the audit passes.
DEV_SITE_BUCKET = "nemdata-site-dev"
# 40 GB: the bid stacks for every day with final bids take the public bucket past 5 GB; R2 storage at that size costs
# well under US$1 a month.
SITE_GUARD_BYTES = 40 * 10**9
SITE_KEYS = re.compile(r"^(?:generation\.json"
                       r"|day/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json"
                       r"|summary/(?:nsw|qld|sa|tas|vic)/\d{4}\.json"
                       r"|summary/link/[a-z0-9][a-z0-9-]{0,40}/\d{4}\.json"
                       r"|summary/used/\d{4}\.json"
                       r"|services/(?:days/(?:nsw|qld|sa|tas|vic)/)?\d{4}\.json"
                       r"|summary/(?:spikes|revenue)/(?:nsw|qld|sa|tas|vic)/\d{4}\.json"
                       r"|constraints/\d{4}-\d{2}-\d{2}\.json|constraints/words\.json"
                       r"|summary/emissions/(?:nsw|qld|sa|tas|vic)/\d{4}\.json|emissions/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|monthly/(?:nsw|qld|sa|tas|vic)\.json"
                       r"|price/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|link/[a-z0-9][a-z0-9-]{0,40}/\d{4}-\d{2}-\d{2}\.json"
                       r"|live/(?:now|status|units|off)\.json|live/forecast/(?:nsw|qld|sa|tas|vic)\.json"
                       r"|live/day/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json"
                       r"|live/link/[a-z0-9][a-z0-9-]{0,40}/\d{4}-\d{2}-\d{2}\.json"
                       r"|live/units/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json|live/frequency/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json|live/notices/\d{4}-\d{2}-\d{2}\.json|live/limits/\d{4}-\d{2}-\d{2}\.json"  # put together as asked for (nemdata/src/recent.js)
                       r"|bids/unit/[a-z0-9][a-z0-9-]{0,40}/\d{4}-\d{2}\.json|bids/price/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|bids/stack/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json"
                       r"|bids/units\.json|bids/stats/\d{4}-\d{2}\.json|bids/stats/(?:index|series)\.json"
                       r"|rebids/unit/[a-z0-9][a-z0-9-]{0,40}/\d{4}-\d{2}-\d{2}\.json|rebids/region/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json|rebids/index\.json"
                       r"|setters/\d{4}-\d{2}\.json|setters/(?:index|series)\.json"
                       r"|setters/day/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|setters/units/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|record/(?:built|running|stopped|curtailment)\.json"
                       r"|img/day/latest\.png|img/setters/(?:latest|\d{4}-\d{2})\.png"
                       r"|ask/(?:region/(?:nsw|qld|sa|tas|vic)|link/[a-z0-9][a-z0-9-]{0,40}|stations)/\d{4}\.json|ask/(?:fleet|index)\.json"
                       r"|audit/(?:latest|\d{4}-\d{2}-\d{2})\.json"
                       r"|records/(?:nsw|qld|sa|tas|vic)\.json|curtailed/(?:nsw|qld|sa|tas|vic)/\d{4}(?:-\d{2})?\.json|dollars/cpi\.json|weather/(?:nsw|qld|sa|tas|vic)/\d{4}\.json"  # scripts/display/more/
                       r"|forecasts/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json|projects/nem\.json|frequency/(?:nsw|qld|sa|tas|vic)/\d{4}(?:-\d{2})?\.json"
                       r"|units/output/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}-\d{2}\.json|units/output/month/(?:nsw|qld|sa|tas|vic)/\d{4}-\d{2}\.json"
                       r"|fives/(?:(?:nsw|qld|sa|tas|vic|nem)/[a-z_]{2,20}|link/[a-z0-9][a-z0-9-]{0,40})/\d{4}\.json|fives/unit/[a-z0-9][a-z0-9-]{0,40}/\d{4}-\d{2}\.json"
                       r"|limits/\d{4}-\d{2}\.json|farms/\d{4}-\d{2}\.json|losses/factors\.json|stops/\d{4}\.json|outages/planned\.json|opdemand/(?:nsw|qld|sa|tas|vic|nem)/\d{4}\.json"
                       r"|index\.json|status\.json|version\.json)$")
# The collectors' own files (nemdata/src/collect.js), written by the data site's Worker beside the builds' and served to no
# one: the data route refuses a name that starts with an underscore.
COLLECTED = "_collect/"


def unexpected(keys) -> list[str]:
    """The files in the public bucket that neither the builds nor the data site's timers make."""
    return sorted(k for k in keys if not SITE_KEYS.match(k) and not k.startswith(COLLECTED))

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
WITHHELD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "display", "withheld.txt")
TIME_NOTE = "NEM time (AEST, no daylight saving)"
SOURCE = ("AEMO NEMWEB: DISPATCHPRICE, DISPATCHREGIONSUM, DISPATCH_UNIT_SCADA, ROOFTOP_PV_ACTUAL; "
          "registration: DUDETAILSUMMARY, DUALLOC, GENUNITS")
PRICE_SOURCE = "AEMO NEMWEB: DISPATCHPRICE, DISPATCHREGIONSUM"
LINK_SOURCE = "AEMO NEMWEB: DISPATCHINTERCONNECTORRES, DISPATCHPRICE; MARKET_CONFIG INTERCONNECTOR"
PRICE_LICENCE = ("Prices and demand are AEMO's figures as published; the daily averages and the prices weighted by "
                 "demand are our sums of them, under CC BY 4.0.")
LINK_LICENCE = "Flows, limits and prices are AEMO's figures as published, under AEMO's copyright permission."
LICENCE = ("Price, demand, net imports and rooftop solar are AEMO's figures as published (net imports are "
           "AEMO's net interchange with its sign turned round). Output by fuel and charging are our sums of "
           "AEMO's unit data, under CC BY 4.0.")


# One credit wording everywhere: the files, the images, the live panel and the developer page.
CREDIT = ("Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. "
          "Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.")


def credit(year: int | None = None) -> str:
    """The credit (the year argument is kept for older callers; the wording is the same every year)."""
    return CREDIT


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
        month = parts[3].removeprefix("month=")
        if parts[1] in INTERVAL_TABLES and month in months:
            if parts[1] in TRADING_TABLES and month >= FIVE_MINUTE_SETTLEMENT.strftime("%Y-%m"):
                continue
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


_COLUMNS: dict[tuple, set[str]] = {}


def columns(root: str, table: str) -> set[str]:
    """The columns of a stored table, across every version of its files. Kept for each set of files, so a
    build that swaps files in and out (the bid build's batches of months: the oldest bids have no
    DIRECTION column, the newest do) reads each set's own columns."""
    if not has_table(root, table):
        return set()
    files = sorted(glob.glob(os.path.join(root, "parquet", table, "*", "*", "*.parquet")))
    key = (root, table, tuple((f, os.stat(f).st_mtime_ns, os.stat(f).st_size) for f in files))
    if key not in _COLUMNS:
        import duckdb

        rows = duckdb.connect().execute(f"DESCRIBE SELECT * FROM read_parquet('{root}/parquet/{table}/*/*/*.parquet', "
                                        "hive_partitioning=true, union_by_name=true)").fetchall()
        _COLUMNS[key] = {r[0] for r in rows}
    return _COLUMNS[key]


def physical(root: str, table: str) -> str:
    """ORDER BY that keeps AEMO's physical run of an interval: during an intervention AEMO runs dispatch twice, the
    pricing run (INTERVENTION 0) setting prices and the physical (intervention, outturn) run (INTERVENTION 1) setting
    what plant and links actually did; without an intervention both are INTERVENTION 0 (AEMO's MMS data model).
    Physical quantities (net imports, flows, limits, dispatch targets) come from the physical run; prices from the
    pricing run. Then the newest copy, as newest()."""
    rest = ", LASTCHANGED DESC" if "LASTCHANGED" in columns(root, table) else ""
    return f"ORDER BY INTERVENTION DESC{rest}"


def newest(root: str, table: str) -> str:
    """ORDER BY for keeping the newest copy of a row: by LASTCHANGED where the files have it (some older ones don't)."""
    return "ORDER BY LASTCHANGED DESC" if "LASTCHANGED" in columns(root, table) else ""


def fuel_case(col: str, duid: str = "DUID") -> str:
    """A unit's fuel group from its registered energy source (col), with FUEL_OVERRIDE first; used where rows are
    grouped by unit, so `duid` names the unit."""
    whens = " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in FUEL_GROUP.items())
    over = " ".join(f"WHEN {duid} = '{d}' THEN '{g}'" for d, g in FUEL_OVERRIDE.items())
    return f"CASE {over} ELSE (CASE lower(trim(coalesce({col}, ''))) {whens} ELSE 'other' END) END"


def day_sql(root: str) -> str:
    """One row per region and 5-minute interval of the days asked for (table `days`)."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    fuel_expr = fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    return f"""
WITH price AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, RRP AS price FROM {p('DISPATCHPRICE')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'DISPATCHPRICE')}) = 1),
rs AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, TOTALDEMAND AS demand, -NETINTERCHANGE AS net_imports
  FROM {p('DISPATCHREGIONSUM')}
  WHERE INTERVENTION IN (0, 1) QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {physical(root, 'DISPATCHREGIONSUM')}) = 1),
scada AS (
  SELECT SETTLEMENTDATE AS t, DUID, SCADAVALUE AS mw FROM {p('DISPATCH_UNIT_SCADA')}
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {newest(root, 'DISPATCH_UNIT_SCADA')}) = 1),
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
nem AS (SELECT t, count(*) AS nem_units FROM scada GROUP BY t),
out AS (
  SELECT t, region,
         {", ".join(f"sum(CASE WHEN dtype <> 'LOAD' AND grp = '{g}' THEN greatest(mw, 0) ELSE 0 END) AS {g}" for g in GROUPS)},
         sum(CASE WHEN dtype = 'LOAD' THEN -greatest(mw, 0) WHEN dtype = 'BIDIRECTIONAL' THEN least(mw, 0) ELSE 0 END) AS charging,
         count(*) AS units
  FROM units GROUP BY 1, 2)
SELECT CAST(price.t - INTERVAL 1 MINUTE AS DATE) AS day, price.t, price.region, price.price, rs.demand, rs.net_imports,
       {", ".join(f"out.{g}" for g in GROUPS)}, out.charging, out.units, nem.nem_units
FROM price JOIN rs USING (t, region) LEFT JOIN out USING (t, region) LEFT JOIN nem USING (t)
WHERE CAST(price.t - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days) AND price.region IN ({", ".join(f"'{r}'" for r in REGIONS)})
ORDER BY region, t
"""


def rooftop_slots(day: date, rf: list) -> list:
    """The day's 48 half-hours of rooftop solar, None where AEMO's records have no estimate (a known gap)."""
    by = {(t.strftime("%H:%M") if hasattr(t, "strftime") else str(t)[11:16]): mw for t, mw in rf}
    slots = [(datetime.combine(day, datetime.min.time()) + timedelta(minutes=30 * k)).strftime("%H:%M") for k in range(1, 49)]
    return [r1(by[t]) if t in by else None for t in slots]


def rooftop_note(day: date, rf: list, built_at: str) -> str:
    """Why a day has no rooftop solar: before AEMO's estimates began; not yet stored (a recent day, before AEMO's
    monthly archive); or AEMO's records lack it, whole or in part (the half-hours missing named)."""
    if day.strftime("%Y-%m") < ROOFTOP_FROM:
        return "AEMO's rooftop solar estimates begin in August 2016."
    if rf:
        got = {t.strftime("%H:%M") if hasattr(t, "strftime") else str(t)[11:16] for t, _ in rf}
        want = [(datetime.combine(day, datetime.min.time()) + timedelta(minutes=30 * k)).strftime("%H:%M") for k in range(1, 49)]
        missing = [("24:00" if w == "00:00" else w) for w in want if w not in got]
        names = ", ".join(missing[:-1]) + (" and " if len(missing) > 1 else "") + missing[-1] if missing else ""
        return (f"AEMO's rooftop solar estimate for this day is missing the half-hour{'s' if len(missing) > 1 else ''} ending {names}, "
                "so rooftop solar isn't included.")
    try:
        built = datetime.fromisoformat(str(built_at).replace("Z", "+00:00")).date()
    except ValueError:
        built = date.today()
    if (built - day).days <= 60:
        return "AEMO's rooftop solar estimate for this day isn't stored yet; it comes with AEMO's monthly archive."
    return "AEMO's records have no rooftop solar estimate for this day, so rooftop solar isn't included."


ROOF_FIRST_NOTE = "Rooftop solar is AEMO's estimate as it first published it, half hour by half hour; its monthly archive replaces it."


def collected_rooftop(site_bucket, days: list[date]) -> dict[tuple[str, date], list[float]]:
    """The 48 half-hours of rooftop solar the data site's collectors kept as AEMO published them (nemdata/src/collect.js), for
    each region and day they have in full: AEMO's measurement-based estimate, else its satellite one. AEMO's monthly archive has
    these days weeks later, and stands as soon as it is in (build_days)."""
    prefix, out = f"{COLLECTED}rooftop/", {}
    held = set(site_bucket.list(prefix)) if site_bucket is not None else set()
    for day in days:
        key = f"{prefix}{day.isoformat()}.json"
        if key not in held:
            continue
        doc = json.loads(site_bucket.get_bytes(key))
        for short in REGIONS.values():
            first, second = ((doc.get(k) or {}).get(short) or [None] * 48 for k in ("measurement", "satellite"))
            mw = [r1(a if a is not None else b) for a, b in zip(first, second)]
            if len(mw) == 48 and None not in mw:
                out[(short, day)] = mw
    return out


def rooftop_sql(root: str) -> str:
    p = f"read_parquet('{root}/parquet/ROOFTOP_PV_ACTUAL/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    return f"""
SELECT CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) AS day, INTERVAL_DATETIME AS t, REGIONID AS region, POWER AS mw
FROM {p}
WHERE REGIONID IN ({", ".join(f"'{r}'" for r in REGIONS)})
  AND CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
  AND POWER IS NOT NULL  -- a measurement row with no figure falls back to the satellite estimate, as a missing row does
QUALIFY row_number() OVER (PARTITION BY INTERVAL_DATETIME, REGIONID
                           ORDER BY (upper(TYPE) = 'MEASUREMENT') DESC{", LASTCHANGED DESC" if "LASTCHANGED" in columns(root, "ROOFTOP_PV_ACTUAL") else ""}) = 1
ORDER BY region, t
"""


PROVISIONAL_NOTE = ("Early figures from AEMO's next-morning report, which leaves out some smaller generators, so output by "
                    "fuel is low, Victoria's wind most of all. AEMO's full records replace them about two days after the day.")
WHOLE_UNITS_NOTE = ("Early figures: prices, demand and net imports from AEMO's next-morning report, and output as AEMO published every unit's "
                    "through the day. AEMO's full records replace them about two days after the day.")
PROVISIONAL_TABLES = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA")


def provisional_days(root: str) -> set[str]:
    """Days whose price, demand or unit output still comes from the early files."""
    out = set()
    for t in PROVISIONAL_TABLES:
        for f in glob.glob(os.path.join(root, "parquet", t, "version=*", "month=*", "day-*__provisional__*.parquet")):
            out.add(os.path.basename(f)[4:14])
    return out


WHOLE = 288   # the intervals the collectors must hold for a day's unit output to be theirs


def whole_units(store_dir: str, site_bucket) -> list[str]:
    """AEMO's next-morning report has only the units it dispatches; its 5-minute files, which the data site's collectors keep
    (nemdata/src/collect.js), have every unit it reads. For each early day in the local store that the collectors hold in full, puts
    their readings in place of the report's (the same figures for the units both have), so everything worked out from unit output
    counts the smaller generators too. Changes the local copy only; a day it can't do keeps the report's. The days done."""
    root = os.path.join(os.path.abspath(store_dir), "parquet", "DISPATCH_UNIT_SCADA")
    early: dict[str, list[str]] = {}
    for f in glob.glob(os.path.join(root, "version=*", "month=*", "day-*__provisional__*.parquet")):
        if not f.endswith("__provisional__collected.parquet"):
            early.setdefault(os.path.basename(f)[4:14], []).append(f)
    if not early or site_bucket is None:
        return []
    done = []
    for day, files in sorted(early.items()):
        try:
            if collected_units(root, site_bucket, day, files):
                done.append(day)
        except Exception as e:  # noqa: BLE001 - the morning's build goes on with the report's figures, as before
            print(f"::warning::{day}: unit output is the next-morning report's, as the 5-minute readings couldn't be used: {type(e).__name__}: {e}", flush=True)
    return done


def collected_units(root: str, site_bucket, day: str, files: list[str]) -> bool:
    """One day of whole_units: the collectors' readings, and the report's for any unit and interval they lack, in one file in
    place of the report's. False when the collectors hold too few of the day's intervals."""
    import csv
    import duckdb

    key = f"{COLLECTED}day/{day}.json"
    if key not in set(site_bucket.list(key)) or json.loads(site_bucket.get_bytes(key))["held"]["scada"].count("1") < WHOLE:
        return False
    keys = sorted(k for k in site_bucket.list(f"{COLLECTED}units/{day}/") if k.endswith(".json"))
    with ThreadPoolExecutor(8) as pool:
        hours = list(pool.map(lambda k: json.loads(site_bucket.get_bytes(k)), keys))
    start, tmp, n = datetime.fromisoformat(f"{day}T00:05:00"), os.path.join(root, f"collected-{day}.csv"), 0
    with open(tmp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t", "duid", "mw"])
        for doc in hours:
            for duid, mw in doc["units"].items():
                rows = [((start + timedelta(minutes=5 * (doc["hour"] * 12 + i))).isoformat(sep=" "), duid, v) for i, v in enumerate(mw) if v is not None]
                w.writerows(rows)
                n += len(rows)
    out = os.path.join(os.path.dirname(files[0]), f"day-{day}__provisional__collected.parquet")
    con = duckdb.connect()
    con.execute(f"""CREATE TABLE ours AS SELECT * FROM read_csv('{tmp}', header=true, columns={{'t': 'TIMESTAMP', 'duid': 'VARCHAR', 'mw': 'DOUBLE'}});
        CREATE TABLE rest AS SELECT CAST(SETTLEMENTDATE AS TIMESTAMP) AS t, DUID AS duid, CAST(SCADAVALUE AS DOUBLE) AS mw FROM read_parquet({files!r}, union_by_name=true) r
            WHERE NOT EXISTS (SELECT 1 FROM ours o WHERE o.t = CAST(r.SETTLEMENTDATE AS TIMESTAMP) AND o.duid = r.DUID)""")
    con.execute(f"""COPY (SELECT t AS SETTLEMENTDATE, duid AS DUID, mw AS SCADAVALUE, NULL::TIMESTAMP AS LASTCHANGED FROM (FROM ours UNION ALL FROM rest)) TO '{out}' (FORMAT parquet)""")
    added = con.execute(f"SELECT count(DISTINCT duid) FROM ours WHERE duid NOT IN (SELECT DUID FROM read_parquet({files!r}, union_by_name=true))").fetchone()[0]
    print(f"{day}: unit output from the 5-minute files, {n} readings; {added} units the next-morning report leaves out; {con.execute('SELECT count(*) FROM rest').fetchone()[0]} readings only it has", flush=True)
    con.close()
    os.remove(tmp)
    for f in files:
        os.remove(f)
    return True


def whole_unit_days(root: str) -> set[str]:
    """The early days whose unit output is the collectors' (whole_units)."""
    return {os.path.basename(f)[4:14] for f in glob.glob(os.path.join(root, "parquet", "DISPATCH_UNIT_SCADA", "version=*", "month=*", "day-*__provisional__collected.parquet"))}


KNOWN_GAPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "aemo", "known-gaps.csv")
THIN_SHARE = 0.5  # an interval where fewer than half the day's usual number of units report has no complete unit output


def unit_output_gaps(path: str = KNOWN_GAPS, table: str = "DISPATCH_UNIT_SCADA") -> dict[str, str]:
    """{day: the site's note} for the days AEMO's own records lack part of a table (known-gaps.csv): unit output by
    default, or ROOFTOP_PV_ACTUAL for rooftop solar."""
    import csv
    try:
        with open(path, newline="") as fh:
            return {r["day"]: r["site_note"] for r in csv.DictReader(fh)
                    if r.get("table") == table and r.get("site_note")}
    except FileNotFoundError:
        return {}


def known_gaps(path: str = KNOWN_GAPS) -> dict[str, str]:
    """Every day with a gap in AEMO's records the pages show, for index.json: unit output and rooftop solar."""
    out = dict(unit_output_gaps(path))
    for day, note in unit_output_gaps(path, "ROOFTOP_PV_ACTUAL").items():
        out[day] = f"{out[day]} {note}" if day in out else note
    return out


def thin_intervals(rows: list, cols: list[str]) -> dict:
    """{day: set of interval times} where fewer than THIN_SHARE of the day's usual number of units report
    output across the NEM. In such an interval AEMO's unit table holds only a few units (three such days in
    2024 and 2025), so every region's output by fuel would be far too low there."""
    i_day, i_t, i_n = cols.index("day"), cols.index("t"), cols.index("nem_units")
    per: dict = {}
    for r in rows:
        per.setdefault(r[i_day], {})[r[i_t]] = r[i_n] or 0
    out = {}
    for day, by_t in per.items():
        counts = sorted(by_t.values())
        usual = counts[len(counts) // 2]
        few = {t for t, c in by_t.items() if c < THIN_SHARE * usual}
        if few:
            out[day] = few
    return out


def has_table(root: str, table: str) -> bool:
    folder = os.path.join(root, "parquet", table)
    return os.path.isdir(folder) and any(n.endswith(".parquet") for _, _, ns in os.walk(folder) for n in ns)


GENERATION_KEY = "generation.json"


def site_bucket(key: str, secret: str):
    """The public bucket, counting what a run writes. generation.json gets a new value as soon as a run's files are in
    (bucket.bump(), called by the build after its main writes) and again at the end of any run that wrote more. The
    Worker puts it in the keys of its kept answers and edge copies, so a rebuild or correction of past data is never
    answered from an old copy. The Worker keeps the generation 5 seconds in memory and 55 at the edge, so a new one
    shows within a minute. purge_generation can drop the edge copy at once, but it is switched off: no purge token is
    set, so it says so and the minute stands (Corrections process in data/display/corrections.json)."""
    from aemo import r2
    if target() == "development":  # key and secret are unused: the development keys come from the environment
        (dk, ds), (rk, rs) = development_keys()
        return counting(Overlay(r2.R2Bucket(dk, ds, bucket=DEV_SITE_BUCKET), r2.R2Bucket(rk, rs, bucket=SITE_BUCKET)))
    return counting(r2.R2Bucket(key, secret, bucket=SITE_BUCKET))


def target() -> str:
    """production (the default) or development (NEMDATA_TARGET), anything else refused."""
    t = os.environ.get("NEMDATA_TARGET", "production") or "production"
    if t not in ("production", "development"):
        raise SystemExit(f"NEMDATA_TARGET must be production or development, not {t!r}")
    return t


def site_keys() -> tuple[str, str]:
    """The site bucket's keys, from the environment (GitHub secrets). Production: R2_SITE_ACCESS_KEY_ID and
    R2_SITE_SECRET_ACCESS_KEY, which read and write the public bucket. A development build gets none of those (see
    development_keys) and returns empty ones, which site_bucket doesn't use."""
    if target() == "development":
        development_keys()
        return "", ""
    key, secret = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not key or not secret:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    return key, secret


DEV_KEYS = ("R2_SITE_DEV_ACCESS_KEY_ID", "R2_SITE_DEV_SECRET_ACCESS_KEY", "R2_SITE_READ_ACCESS_KEY_ID", "R2_SITE_READ_SECRET_ACCESS_KEY")


def development_keys() -> tuple[tuple[str, str], tuple[str, str]]:
    """A development build's two keys: R2_SITE_DEV_* (read and write on nemdata-site-dev only) and R2_SITE_READ_* (read
    only on production's bucket). It must not hold production's write key, so it refuses to run if that is set: even a
    fault in the development code can't change what production serves."""
    if os.environ.get("R2_SITE_ACCESS_KEY_ID") or os.environ.get("R2_SITE_SECRET_ACCESS_KEY"):
        raise SystemExit("a development build must not hold production's write key (R2_SITE_ACCESS_KEY_ID): it uses R2_SITE_DEV_* and R2_SITE_READ_*")
    missing = [k for k in DEV_KEYS if not os.environ.get(k)]
    if missing:
        raise SystemExit(f"a development build needs {', '.join(missing)} (from GitHub secrets)")
    e = os.environ
    return (e["R2_SITE_DEV_ACCESS_KEY_ID"], e["R2_SITE_DEV_SECRET_ACCESS_KEY"]), (e["R2_SITE_READ_ACCESS_KEY_ID"], e["R2_SITE_READ_SECRET_ACCESS_KEY"])


def _missing(e: Exception) -> bool:
    code = str(getattr(e, "response", {}).get("Error", {}).get("Code", "")) if hasattr(e, "response") else ""
    return isinstance(e, (FileNotFoundError, KeyError)) or code in ("NoSuchKey", "404", "NotFound")


class Overlay:
    """The development bucket in front of production's: reads take development's file if it has one, else
    production's; lists are the two together; every write and deletion goes to development only, so a development
    build can never change what production serves."""

    def __init__(self, dev, prod):
        self.dev, self.prod = dev, prod
        self.bucket = getattr(dev, "bucket", "development")

    def list(self, prefix: str = "") -> dict[str, int]:
        return {**self.prod.list(prefix), **self.dev.list(prefix)}

    def get_bytes(self, key: str) -> bytes:
        try:
            return self.dev.get_bytes(key)
        except Exception as e:  # noqa: BLE001
            if not _missing(e):
                raise
        return self.prod.get_bytes(key)

    def download(self, key: str, path: str) -> None:
        try:
            return self.dev.download(key, path)
        except Exception as e:  # noqa: BLE001
            if not _missing(e):
                raise
        return self.prod.download(key, path)

    def put_bytes(self, key: str, data: bytes) -> None:
        self.dev.put_bytes(key, data)

    def upload(self, path: str, key: str) -> None:
        self.dev.upload(path, key)

    def delete(self, keys: list[str]) -> None:
        self.dev.delete([k for k in keys if k in self.dev.list(k)])


def clear_rehearsal(since: str, expect: int, bucket=None) -> list[str]:
    """Development only: deletes the files written to nemdata-site-dev since a time (UTC, YYYY-MM-DDTHHMM), so the development site
    reads production's again. A rehearsal's copies would otherwise stand in front of each new day's. Refuses unless there are
    exactly as many as expected. It uses the development store alone, so it can't touch production's."""
    if target() != "development":
        raise SystemExit("--clear is for the development store only")
    if bucket is None:
        from aemo import r2
        (key, secret), _ = development_keys()
        bucket = r2.R2Bucket(key, secret, bucket=DEV_SITE_BUCKET)
    if bucket.bucket != DEV_SITE_BUCKET:
        raise SystemExit(f"--clear is for {DEV_SITE_BUCKET} only")
    start = datetime.strptime(since, "%Y-%m-%dT%H%M").replace(tzinfo=timezone.utc)
    keys = sorted(k for k, at in bucket.written().items() if at >= start)
    if len(keys) != expect:
        raise SystemExit(f"{len(keys)} files were written since {since} UTC, not {expect}: nothing deleted")
    bucket.delete(keys)
    now = bucket.written()   # the whole list takes half a minute, so once
    left = [k for k in keys if k in now]
    print(f"deleted {len(keys) - len(left)} files from {DEV_SITE_BUCKET}, written since {since} UTC: {', '.join(keys)}", flush=True)
    if left:
        raise SystemExit(f"{len(left)} are still there")
    return keys


def counting(bucket):
    """Wrap a bucket so that what a run writes moves the data generation on (see site_bucket)."""
    import atexit

    put, wrote = bucket.put_bytes, {"n": 0, "since": 0}

    def counted(k: str, data: bytes) -> None:
        put(k, data)
        if k != GENERATION_KEY:
            wrote["n"] += 1
            wrote["since"] += 1
    bucket.put_bytes = counted
    remove = getattr(bucket, "delete", None)
    if remove:
        def removed(k, *a, **kw):
            out = remove(k, *a, **kw)
            wrote["n"] += 1
            wrote["since"] += 1
            return out
        bucket.delete = removed

    def bump() -> str | None:
        """A new generation now, if anything was written since the last one; purged from the edge. Returns what happened."""
        if not wrote["since"]:
            return None
        put(GENERATION_KEY, generation_doc(wrote["n"]))
        wrote["since"] = 0
        said = purge_generation()
        print(f"  data generation moved on ({wrote['n']} files written); {said}", flush=True)
        return said
    bucket.bump = bump
    atexit.register(bump)
    return bucket


GENERATION_TAG = "nemdata-generation"  # the Cache-Tag on the Worker's edge copy of generation.json (nemdata/src/cache.js)


def purge_generation(token: str | None = None, zone: str = "gencost2050.au", post=None) -> str:
    """Drop the Worker's edge copies of the generation in every Cloudflare data centre (purge by Cache-Tag), twice, three
    seconds apart, in case a copy read just before the new value was written is put back after the first. Needs a token
    with Cache Purge (and Zone Read, to find the zone) in CF_CACHE_PURGE_TOKEN. Without one, or if Cloudflare refuses,
    says so: the Worker still picks the new generation up within a minute."""
    import time
    import urllib.request

    token = token if token is not None else os.environ.get("CF_CACHE_PURGE_TOKEN", "")
    if not token:
        return "not purged (no CF_CACHE_PURGE_TOKEN): shows within a minute"

    def call(url: str, body: dict | None = None) -> dict:
        if post:
            return post(url, body)
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                                     method="POST" if body is not None else "GET")
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    try:
        zones = call(f"https://api.cloudflare.com/client/v4/zones?name={zone}").get("result") or []
        if not zones:
            return f"not purged: the token can't see the {zone} zone (it needs Zone Read on it): shows within a minute"
        url = f"https://api.cloudflare.com/client/v4/zones/{zones[0]['id']}/purge_cache"
        for n in range(2):
            if n:
                time.sleep(3)
            r = call(url, {"tags": [GENERATION_TAG]})
            if not r.get("success"):
                return f"not purged: Cloudflare said {(r.get('errors') or [{}])[0].get('message', 'no')}: shows within a minute"
        return "purged from the edge"
    except Exception as e:  # noqa: BLE001 - the generation is written; the purge only makes it show sooner
        return f"not purged ({type(e).__name__}{': ' + str(getattr(e, 'code', '')) if getattr(e, 'code', None) else ''}): shows within a minute"


def generation_doc(files: int) -> bytes:
    now = datetime.now(timezone.utc)
    run = os.environ.get("GITHUB_RUN_ID", "local")
    return (json.dumps({"generation": f"{now.strftime('%Y%m%dT%H%M%SZ')}-{run}", "at": now.isoformat(timespec="seconds"),
                        "files_written": files}, separators=(",", ":")) + "\n").encode()


def native(root: str, table: str) -> str:
    """Native demand, the weight the AER and AEMO use for a price weighted by demand: INITIALSUPPLY plus
    TOTALINTERMITTENTGENERATION (AER, wholesale price methods; AEMO QED). Falls back to TOTALDEMAND only where a
    stored table lacks those columns."""
    c = columns(root, table)
    if "INITIALSUPPLY" in c:
        return "INITIALSUPPLY + COALESCE(TOTALINTERMITTENTGENERATION, 0)" if "TOTALINTERMITTENTGENERATION" in c else "INITIALSUPPLY"
    return "TOTALDEMAND"


def price_sql(root: str, trading: bool) -> str:
    """One row per region and day: the 5-minute price's plain average, high and low, how many 5-minute prices were
    below $0 and at or below $0 (on the prices as AEMO publishes them, before any rounding), and the sums for the
    price weighted by native demand (settlement prices: half-hourly before five-minute settlement)."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    half = f"""
,tp AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, RRP AS price FROM {p('TRADINGPRICE')}
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'TRADINGPRICE')}) = 1),
trs AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, {native(root, 'TRADINGREGIONSUM')} AS demand FROM {p('TRADINGREGIONSUM')}
  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'TRADINGREGIONSUM')}) = 1),
d30 AS (
  SELECT CAST(tp.t - INTERVAL 1 MINUTE AS DATE) AS day, tp.region, count(*) AS n30,
         sum(tp.price * trs.demand) / 2 AS pe30, sum(trs.demand) / 2 AS e30
  FROM tp JOIN trs USING (t, region)
  WHERE tp.t <= TIMESTAMP '{FIVE_MINUTE_SETTLEMENT.isoformat()} 00:00:00'
  GROUP BY 1, 2)""" if trading else ""
    join = "LEFT JOIN d30 USING (day, region)" if trading else ""
    cols = "d30.n30, d30.pe30, d30.e30" if trading else "NULL AS n30, NULL AS pe30, NULL AS e30"
    return f"""
WITH price AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, RRP AS price FROM {p('DISPATCHPRICE')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'DISPATCHPRICE')}) = 1),
rs AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, {native(root, 'DISPATCHREGIONSUM')} AS demand FROM {p('DISPATCHREGIONSUM')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'DISPATCHREGIONSUM')}) = 1),
d5 AS (
  SELECT CAST(price.t - INTERVAL 1 MINUTE AS DATE) AS day, price.region, count(*) AS n5,
         avg(price.price) AS avg5, max(price.price) AS max5, min(price.price) AS min5,
         count(*) FILTER (WHERE price.price < 0) AS below0, count(*) FILTER (WHERE price.price <= 0) AS atbelow0,
         sum(price.price * rs.demand) / 12 AS pe5, sum(rs.demand) / 12 AS e5
  FROM price JOIN rs USING (t, region) GROUP BY 1, 2){half}
SELECT d5.day, d5.region, d5.n5, d5.avg5, d5.max5, d5.min5, d5.below0, d5.atbelow0, d5.pe5, d5.e5, {cols}
FROM d5 {join}
WHERE d5.day IN (SELECT day FROM days) AND d5.region IN ({", ".join(f"'{r}'" for r in REGIONS)})
ORDER BY d5.region, d5.day
"""


def link_sql(root: str) -> str:
    """One row per interconnector and 5-minute interval: flow, limits and the price at each end."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    return f"""
WITH ic AS (
  SELECT SETTLEMENTDATE AS t, INTERCONNECTORID AS id, MWFLOW AS flow, EXPORTLIMIT AS export_limit, IMPORTLIMIT AS import_limit
  FROM {p('DISPATCHINTERCONNECTORRES')}
  WHERE INTERVENTION IN (0, 1) QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, INTERCONNECTORID {physical(root, 'DISPATCHINTERCONNECTORRES')}) = 1),
ends AS (
  SELECT INTERCONNECTORID AS id, REGIONFROM AS rfrom, REGIONTO AS rto FROM {p('INTERCONNECTOR')}
  QUALIFY row_number() OVER (PARTITION BY INTERCONNECTORID {newest(root, 'INTERCONNECTOR')}) = 1),
price AS (
  SELECT SETTLEMENTDATE AS t, REGIONID AS region, RRP AS price FROM {p('DISPATCHPRICE')}
  WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {newest(root, 'DISPATCHPRICE')}) = 1)
SELECT CAST(ic.t - INTERVAL 1 MINUTE AS DATE) AS day, ic.t, ic.id, e.rfrom, e.rto, ic.flow, ic.export_limit, ic.import_limit,
       pf.price AS price_from, pt.price AS price_to
FROM ic JOIN ends e USING (id)
LEFT JOIN price pf ON pf.t = ic.t AND pf.region = e.rfrom
LEFT JOIN price pt ON pt.t = ic.t AND pt.region = e.rto
WHERE CAST(ic.t - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
ORDER BY ic.id, ic.t
"""


def link_ends(root: str) -> dict[str, tuple[str, str]]:
    """Each interconnector's "from" and "to" regions, from AEMO's interconnector table."""
    import duckdb

    if not has_table(root, "INTERCONNECTOR"):
        return {}
    con = duckdb.connect()
    rows = con.execute(f"""SELECT INTERCONNECTORID, REGIONFROM, REGIONTO
        FROM read_parquet('{root}/parquet/INTERCONNECTOR/*/*/*.parquet', hive_partitioning=true, union_by_name=true)
        QUALIFY row_number() OVER (PARTITION BY INTERCONNECTORID {newest(root, "INTERCONNECTOR")}) = 1""").fetchall()
    return {i: (f, to) for i, f, to in rows}


def link_key(link_id: str) -> str:
    return re.sub(r"[^a-z0-9-]", "-", link_id.lower())


def r1(v):
    return None if v is None else round(float(v), 1)


def r2(v):
    return None if v is None else round(float(v), 2)


def build_days(store_dir: str, days: list[date], built_at: str, first_roof: dict | None = None) -> tuple[dict[str, dict], list[dict]]:
    """{key: file content} for every complete region-day, and the skipped ones with their reasons. first_roof: rooftop solar as
    first published (collected_rooftop), for a day AEMO's archive doesn't have yet."""
    import duckdb

    root = os.path.abspath(store_dir)
    if not has_table(root, "DISPATCH_UNIT_SCADA"):
        return {}, []
    days = [d for d in days if d.strftime("%Y-%m") >= "2010-11"]
    con = duckdb.connect()
    con.execute("CREATE TABLE days (day DATE)")
    con.executemany("INSERT INTO days VALUES (?)", [(d,) for d in days])
    rows = con.execute(day_sql(root)).fetchall()
    cols = [d[0] for d in con.description]
    roof = con.execute(rooftop_sql(root)).fetchall() if has_table(root, "ROOFTOP_PV_ACTUAL") else []
    by: dict[tuple, list] = {}
    for r in rows:
        rec = dict(zip(cols, r))
        by.setdefault((rec["region"], rec["day"]), []).append(rec)
    rby: dict[tuple, list] = {}
    for day, t, region, mw in roof:
        rby.setdefault((region, day), []).append((t, mw))
    early, whole = provisional_days(root), whole_unit_days(root)
    early_note = lambda day: None if day not in early else WHOLE_UNITS_NOTE if day in whole else PROVISIONAL_NOTE  # noqa: E731
    gaps = unit_output_gaps()
    roof_gaps = unit_output_gaps(table="ROOFTOP_PV_ACTUAL")
    thin = thin_intervals(rows, cols)
    files, skipped = {}, []
    for region, short in REGIONS.items():
        for day in days:
            recs = by.get((region, day), [])
            rf = rby.get((region, day), [])
            reasons = []
            few, note = thin.get(day, set()), gaps.get(day.isoformat())
            blank: set = set()
            if len(recs) != 288:
                reasons.append(f"{len(recs)} of 288 price and demand intervals")
            else:
                none = {r["t"] for r in recs if r["units"] is None}
                if note and few and none <= few:
                    blank = few  # AEMO's own records lack these intervals (known-gaps.csv): left blank, never zero
                elif none:
                    reasons.append(f"unit output missing in {len(none)} intervals")
                elif few:
                    reasons.append(note or f"unit output from only a few units in {len(few)} intervals")
            if reasons:
                skipped.append({"kind": "day", "region": short, "day": day.isoformat(), "why": "; ".join(reasons)})
                continue
            start = datetime.combine(day, datetime.min.time()) + timedelta(minutes=5)
            roof_note = roof_gaps.get(day.isoformat()) if 0 < len(rf) < 48 else None
            early_roof = (first_roof or {}).get((short, day)) if not rf else None
            roof_mw = [r1(mw) for _, mw in rf] if len(rf) == 48 else rooftop_slots(day, rf) if roof_note else early_roof
            files[f"day/{short}/{day.isoformat()}.json"] = {
                "region": region, "date": day.isoformat(), "time": TIME_NOTE,
                "interval_minutes": 5, "first_interval_end": start.isoformat(timespec="minutes"),
                "price": [round(float(r["price"]), 2) for r in recs],
                "demand": [r1(r["demand"]) for r in recs],
                "net_imports": [r1(r["net_imports"]) for r in recs],
                "output": {g: [None if r["t"] in blank else r1(r[g]) for r in recs] for g in GROUPS},
                "charging": [None if r["t"] in blank else r1(r["charging"]) for r in recs],
                "rooftop_solar": ({"interval_minutes": 30, "first_interval_end": (start + timedelta(minutes=25)).isoformat(timespec="minutes"),
                                   "mw": roof_mw, **({"first_published": True} if early_roof else {})} if roof_mw is not None else None),
                "notes": ([] if len(rf) == 48 else [ROOF_FIRST_NOTE] if early_roof else [roof_note] if roof_note else [rooftop_note(day, rf, built_at)])
                         + ([early_note(day.isoformat())] if day.isoformat() in early else [])
                         + ([note] if blank else []),
                "provisional": day.isoformat() in early, **({"provisional_note": early_note(day.isoformat())} if day.isoformat() in early else {}),
                **({"output_missing": [i for i, r in enumerate(recs) if r["t"] in blank], "output_missing_note": note}
                   if blank else {}),
                "units": "MW, except price in $/MWh", "output_timing": OUTPUT_TIMING,
                "source": SOURCE, "credit": credit(day.year), "licence": LICENCE, "built_at": built_at,
            }
    return files, skipped


def build_prices(store_dir: str, days: list[date], built_at: str) -> tuple[dict[str, dict], list[dict]]:
    """{key: file content} for each region-month with at least one complete day, and the incomplete days."""
    import duckdb

    root = os.path.abspath(store_dir)
    if not (has_table(root, "DISPATCHPRICE") and has_table(root, "DISPATCHREGIONSUM")):
        return {}, []
    con = duckdb.connect()
    con.execute("CREATE TABLE days (day DATE)")
    con.executemany("INSERT INTO days VALUES (?)", [(d,) for d in days])
    rows = con.execute(price_sql(root, False)).fetchall()  # the half-hourly settlement sums aren't used (see below)
    cols = [d[0] for d in con.description]
    got = {(r[cols.index("region")], r[cols.index("day")]): dict(zip(cols, r)) for r in rows}
    files, skipped = {}, []
    months = sorted({d.strftime("%Y-%m") for d in days})
    for region, short in REGIONS.items():
        for month in months:
            mdays = [d for d in days if d.strftime("%Y-%m") == month]
            first = date.fromisoformat(month + "-01")
            n = ((first.replace(day=28) + timedelta(days=4)).replace(day=1) - first).days
            arr = {k: [None] * n for k in ("avg5", "max5", "min5", "weighted", "energy", "below_0", "at_or_below_0")}
            complete = 0
            for d in mdays:
                rec = got.get((region, d))
                why = None
                if not rec or rec["n5"] != 288:
                    why = f"{rec['n5'] if rec else 0} of 288 price and demand intervals"
                if why:
                    skipped.append({"kind": "price", "region": short, "day": d.isoformat(), "why": why})
                    continue
                # Each 5-minute price weighted by that interval's native demand, as the AER weights it, throughout (its
                # monthly figures before five-minute settlement match these to the cent, not the half-hourly ones).
                pe, e = rec["pe5"], rec["e5"]
                i = d.day - 1
                arr["avg5"][i], arr["max5"][i], arr["min5"][i] = r2(rec["avg5"]), r2(rec["max5"]), r2(rec["min5"])
                arr["weighted"][i], arr["energy"][i] = (r2(pe / e) if e else None), r1(e)
                arr["below_0"][i], arr["at_or_below_0"][i] = rec["below0"], rec["atbelow0"]
                complete += 1
            if not complete:
                continue
            files[f"price/{short}/{month}.json"] = {
                "region": region, "month": month, "first_day": first.isoformat(), "days": n, "time": TIME_NOTE, **arr,
                "units": "$/MWh, except energy in MWh and below_0 and at_or_below_0 in 5-minute intervals",
                "method": ("avg5, max5 and min5: the day's plain average, highest and lowest 5-minute price. weighted: the day's "
                           "price weighted by native demand, as the AER and AEMO weight it (AEMO's INITIALSUPPLY plus "
                           "TOTALINTERMITTENTGENERATION): each 5-minute price by that interval's demand, before 1 October 2021 too, as the "
                           "AER does (the market then settled on half-hourly prices, which give a figure usually within a few tenths of a "
                           "per cent of this); "
                           "energy: the native demand it weights by, in MWh. Over any run of days, the sum of weighted times energy "
                           "divided by the sum of energy is that run's price weighted by demand. below_0 and at_or_below_0: how many "
                           "5-minute prices were below $0, and at or below $0 (AEMO's QED counts the second), on the prices as "
                           "published, before rounding; before 1 October 2021 the market settled on half-hourly prices, so these "
                           "count dispatch prices, not settlement prices. Prices and the native demand come from AEMO's pricing run; null marks an "
                           "incomplete day."),
                "source": PRICE_SOURCE, "credit": credit(first.year), "licence": PRICE_LICENCE, "built_at": built_at,
            }
    return files, skipped


def build_links(store_dir: str, days: list[date], built_at: str) -> tuple[dict[str, dict], list[dict]]:
    """{key: file content} for each complete interconnector-day, and the incomplete ones."""
    import duckdb

    root = os.path.abspath(store_dir)
    if not (has_table(root, "DISPATCHINTERCONNECTORRES") and has_table(root, "INTERCONNECTOR") and has_table(root, "DISPATCHPRICE")):
        return {}, []
    con = duckdb.connect()
    con.execute("CREATE TABLE days (day DATE)")
    con.executemany("INSERT INTO days VALUES (?)", [(d,) for d in days])
    rows = con.execute(link_sql(root)).fetchall()
    cols = [d[0] for d in con.description]
    by: dict[tuple, list] = {}
    for r in rows:
        rec = dict(zip(cols, r))
        by.setdefault((rec["id"], rec["day"]), []).append(rec)
    files, skipped = {}, []
    for (link, day), recs in sorted(by.items()):
        bad = [r for r in recs if r["flow"] is None or r["price_from"] is None or r["price_to"] is None]
        if len(recs) != 288 or bad:
            skipped.append({"kind": "link", "link": link_key(link), "day": day.isoformat(),
                            "why": f"{len(recs) - len(bad)} of 288 complete intervals"})
            continue
        start = datetime.combine(day, datetime.min.time()) + timedelta(minutes=5)
        limits = all(r["export_limit"] is not None and r["import_limit"] is not None for r in recs)
        files[f"link/{link_key(link)}/{day.isoformat()}.json"] = {
            "link": link, "from": recs[0]["rfrom"], "to": recs[0]["rto"], "date": day.isoformat(), "time": TIME_NOTE,
            "interval_minutes": 5, "first_interval_end": start.isoformat(timespec="minutes"),
            "flow": [r1(r["flow"]) for r in recs],
            "export_limit": [r1(r["export_limit"]) for r in recs] if limits else None,
            "import_limit": [r1(r["import_limit"]) for r in recs] if limits else None,
            "price_from": [r2(r["price_from"]) for r in recs], "price_to": [r2(r["price_to"]) for r in recs],
            "units": "MW, except prices in $/MWh",
            "notes": ["Flow is AEMO's dispatch target for the interval: positive from the first region to the second. "
                      "The export limit caps flow towards the second region and the import limit (below zero) caps flow "
                      "back. Prices are each region's 5-minute price."] + ([] if limits else ["AEMO's limits aren't stored for this day."]),
            "source": LINK_SOURCE, "credit": credit(day.year), "licence": LINK_LICENCE, "built_at": built_at,
        }
    return files, skipped


def _next(s: str) -> str:
    """The day or month after s (YYYY-MM-DD or YYYY-MM)."""
    if len(s) == 10:
        return (date.fromisoformat(s) + timedelta(days=1)).isoformat()
    y, m = int(s[:4]), int(s[5:7])
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y:04d}-{m:02d}"


def units_sql(root: str) -> str:
    """Each unit's region, fuel group and type from its newest registration: the live panel's unit list."""
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    fuel_expr = fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    return f"""
WITH latest AS (
  SELECT DUID, REGIONID, DISPATCHTYPE FROM {p('DUDETAILSUMMARY')}
  QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1),
gens AS (
  SELECT DUID, GENSETID FROM {p('DUALLOC')}
  QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
fuel AS (
  SELECT DUID, {fuel_expr} AS grp
  FROM gens JOIN (SELECT DISTINCT GENSETID, CO2E_ENERGY_SOURCE FROM {p('GENUNITS')}) g USING (GENSETID)
  GROUP BY DUID)
SELECT l.DUID, l.REGIONID, l.DISPATCHTYPE, coalesce(f.grp, 'other') AS grp FROM latest l LEFT JOIN fuel f USING (DUID) ORDER BY 1
"""


def build_units(store_dir: str, built_at: str) -> dict | None:
    """The live panel's unit list: {DUID: [region, fuel group, G (generator) | L (load) | B (both)]}."""
    import duckdb

    root = os.path.abspath(store_dir)
    if not all(has_table(root, t) for t in ("DUDETAILSUMMARY", "DUALLOC", "GENUNITS")):
        return None
    rows = duckdb.connect().execute(units_sql(root)).fetchall()
    kind = {"LOAD": "L", "BIDIRECTIONAL": "B"}
    units = {duid: [REGIONS[reg], grp, kind.get(str(dt or "").upper(), "G")] for duid, reg, dt, grp in rows if reg in REGIONS}
    return {"built_at": built_at, "units": units, "note": "Each unit's region, fuel group and type (G generator, L load, "
            "B both) from AEMO's newest registration records, for the live panel.", "source": SOURCE}


def daily_refusal(read_bucket) -> dict | None:
    """The newest daily update's refusal from AEMO, if it recorded one (the live panel pauses on it)."""
    try:
        keys = [k for k in read_bucket.list("runs/daily/") if k.endswith(".json")]
    except Exception:  # noqa: BLE001 - no record means no pause
        return None
    if not keys:
        return None
    newest = max(keys, key=lambda k: (k.split("/")[2], int(re.sub(r"\D", "", k.split("/")[-1]) or 0)))
    try:
        record = json.loads(read_bucket.get_bytes(newest))
    except Exception:  # noqa: BLE001
        return None

    def find(o):
        if isinstance(o, dict):
            if o.get("refused"):
                return o["refused"] if isinstance(o["refused"], dict) else {"what": str(o["refused"])}
            for v in o.values():
                got = find(v)
                if got:
                    return got
        elif isinstance(o, list):
            for v in o:
                got = find(v)
                if got:
                    return got
        return None

    got = find(record)
    return {"record": newest, **{k: got[k] for k in ("code", "url", "what") if k in got}} if got else None


def spans(dates: list[str]) -> dict:
    """First, last and missing dates (YYYY-MM-DD) or months (YYYY-MM) of a sorted list: small, however long the history."""
    if not dates:
        return {"first": None, "last": None, "missing": []}
    have, missing, cur = set(dates), [], dates[0]
    while cur < dates[-1]:
        cur = _next(cur)
        if cur not in have:
            missing.append(cur)
    return {"first": dates[0], "last": dates[-1], "missing": missing}


PRICE_TABLES = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "TRADINGPRICE", "TRADINGREGIONSUM")


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str], now: datetime | None = None,
        held: set[str] | None = None, only: str | None = None) -> dict:
    """only="prices": rebuild the price files alone, reading only the price and demand tables (a rebuild after a
    change to how prices are worked out); the day, link and unit files, the status file and the summaries are left."""
    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    listing = {}
    for t in (PRICE_TABLES if only == "prices" else INTERVAL_TABLES + STANDING_TABLES):
        listing.update(read_bucket.list(f"parquet/{t}/"))
    keys = raw_keys(listing, months)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda k: read_bucket.download(k, os.path.join(store_dir, *k.split("/"))), sorted(keys)))
    if keys and only != "prices":
        whole_units(store_dir, site_bucket)
    first = date.fromisoformat(months[0] + "-01")
    days = [first + timedelta(days=i) for i in range((market_today(now) - first).days + 1)
            if (first + timedelta(days=i)).strftime("%Y-%m") in months]
    full = only != "prices"
    files, skipped = build_days(store_dir, days, built_at, collected_rooftop(site_bucket, days)) if keys and full else ({}, [])
    pfiles, pskipped = build_prices(store_dir, days, built_at) if keys else ({}, [])
    lfiles, lskipped = build_links(store_dir, days, built_at) if keys and full else ({}, [])
    ends = link_ends(os.path.abspath(store_dir)) if keys and full else {}
    units = build_units(store_dir, built_at) if keys and full else None
    counts = {"day": len(files), "price": len(pfiles), "link": len(lfiles)}
    files = {**files, **pfiles, **lfiles, **({"live/units.json": units} if units else {})}
    held = withheld() if held is None else held
    files = {k: v for k, v in files.items() if k not in held}

    site_before = site_bucket.list("")
    blobs = {k: (json.dumps(v, separators=(",", ":")) + "\n").encode() for k, v in files.items()}
    new_bytes = sum(len(b) for b in blobs.values()) - sum(site_before.get(k, 0) for k in blobs)
    if sum(site_before.values()) + new_bytes > SITE_GUARD_BYTES:
        raise SystemExit(f"the public bucket would pass its {SITE_GUARD_BYTES / 1e9:.0f} GB guard; nothing written")
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda kv: site_bucket.put_bytes(kv[0], kv[1]), blobs.items()))

    listing = site_bucket.list("")
    on_hand = sorted(k for k in listing if k.startswith("day/") and SITE_KEYS.match(k))
    days_by = {r: [k.split("/")[2][:-5] for k in on_hand if k.split("/")[1] == r] for r in REGIONS.values()}
    complete = set.intersection(*(set(v) for v in days_by.values())) if all(days_by.values()) else set()
    prices_by = {r: sorted(k.split("/")[2][:-5] for k in listing if k.startswith(f"price/{r}/") and SITE_KEYS.match(k)) for r in REGIONS.values()}
    links_by: dict[str, list[str]] = {}
    for k in sorted(listing):
        if k.startswith("link/") and SITE_KEYS.match(k):
            links_by.setdefault(k.split("/")[1], []).append(k.split("/")[2][:-5])
    if not full:  # prices only: nothing else is rewritten but the monthly price files, which follow the price files
        old_status = json.loads(site_bucket.get_bytes("status.json")) if "status.json" in listing else {}
        monthly, monthly_error = monthly_files(site_bucket, old_status.get("latest_day"), now)
        record = {"built_at": built_at, "months": months, "only": only, "raw_files": len(keys), "raw_bytes": sum(keys.values()),
                  "written": {"price": len(pfiles)}, "bytes_written": sum(len(b) for b in blobs.values()), "skipped": pskipped,
                  "monthly": monthly}
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "record.json"), "w") as fh:
            json.dump(record, fh, indent=1, default=str)
        if monthly_error:
            raise SystemExit(monthly_error)
        return record
    names = {link_key(i): (i, f, t) for i, (f, t) in ends.items()}
    index = {"built_at": built_at,
             "regions": {r: spans(v) for r, v in days_by.items()},
             "gaps": known_gaps(),
             "prices": {r: spans(v) for r, v in prices_by.items()},
             "links": {k: {"id": names.get(k, (k.upper(), None, None))[0], "from": names.get(k, (None, None, None))[1],
                           "to": names.get(k, (None, None, None))[2], **spans(v)} for k, v in links_by.items()}}
    skipped_all = skipped + pskipped + lskipped
    status = {"built_at": built_at, "latest_day": max(complete) if complete else None, "time": TIME_NOTE,
              "days_written": counts["day"], "written": counts, "skipped": skipped_all[-50:], "skipped_count": len(skipped_all),
              "files_on_hand": {"day": len(on_hand), "price": sum(map(len, prices_by.values())), "link": sum(map(len, links_by.values()))},
              "aemo_refusal": daily_refusal(read_bucket),
              "source": SOURCE, "credit": credit(market_today(now).year)}
    status["latest_day_provisional"] = bool(status["latest_day"]) and status["latest_day"] in provisional_days(os.path.abspath(store_dir))
    site_bucket.put_bytes("index.json", (json.dumps(index, separators=(",", ":")) + "\n").encode())
    site_bucket.put_bytes("status.json", (json.dumps(status, separators=(",", ":")) + "\n").encode())
    from . import catalogue  # the files' list, version and changelog, for Data for developers
    site_bucket.put_bytes("version.json", (json.dumps(catalogue.version_doc(), separators=(",", ":")) + "\n").encode())
    monthly, monthly_error = monthly_files(site_bucket, status["latest_day"], now)
    if hasattr(site_bucket, "bump"):  # the new files are in: answers move to them now, not at the end of the run
        site_bucket.bump()
    image = day_image(site_bucket, status["latest_day"])
    summaries = summaries_for(read_bucket, site_bucket, store_dir, months, now)

    extra = unexpected(site_bucket.list(""))
    record = {"built_at": built_at, "months": months, "raw_files": len(keys), "raw_bytes": sum(keys.values()),
              "days_written": counts["day"], "written": counts, "bytes_written": sum(len(b) for b in blobs.values()),
              "skipped": skipped_all, "latest_day": status["latest_day"], "days_on_hand": len(on_hand), "monthly": monthly,
              "files_on_hand": status["files_on_hand"],
              "site_bytes_before": sum(site_before.values()), "extra_files": extra, "image": image, "summaries": summaries}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record.json"), "w") as fh:
        json.dump(record, fh, indent=1, default=str)
    if extra:
        raise SystemExit(f"the public bucket holds {len(extra)} file(s) the build doesn't make: {extra[:10]}")
    if monthly_error:
        raise SystemExit(monthly_error)
    return record


def in_span(span: dict | None, day: str) -> dict:
    """spans() of the same dates with one more day in them."""
    if not span or not span.get("first"):
        return spans([day])
    first, last, missing = span["first"], span["last"], list(span.get("missing") or [])
    if first <= day <= last:
        return {"first": first, "last": last, "missing": [d for d in missing if d != day]}
    lo, hi = min(first, day), max(last, day)
    cur, extra = _next(last if day > last else day), []
    while cur < (day if day > last else first):
        extra.append(cur)
        cur = _next(cur)
    return {"first": lo, "last": hi, "missing": sorted(missing + extra)}


DAYS_BACK = 6  # how far back new_days looks: AEMO's full records come about two days after a day, later after a holiday


def new_days(read_bucket, site_bucket, now: datetime | None = None) -> list[str]:
    """The recent whole days the store has more of than the data site shows, for run_days: a day the site lacks, a day it shows
    from AEMO's next-morning report that now has its full records, and a day whose interconnectors have come in."""
    today = market_today(now or datetime.now(timezone.utc))
    days = [(today - timedelta(days=n)).isoformat() for n in range(DAYS_BACK, 0, -1)]
    stored: dict[tuple[str, str], bool] = {}   # (table, day): whether its full records are in (else only the early ones)
    for t in ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA", "DISPATCHINTERCONNECTORRES"):
        for k in read_bucket.list(f"parquet/{t}/"):
            name = k.split("/")[-1]
            if name.startswith("day-") and name.endswith(".parquet") and name[4:14] in days:
                stored[(t, name[4:14])] = stored.get((t, name[4:14]), False) or "__provisional__" not in name
    index = json.loads(site_bucket.get_bytes("index.json"))
    shown = lambda s, d: bool(s) and s["first"] <= d <= s["last"] and d not in (s.get("missing") or [])  # noqa: E731
    out = []
    for d in days:
        whole = [stored.get((t, d)) for t in ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA")]
        if None in whole:
            continue
        if not all(shown(index["regions"].get(r), d) for r in REGIONS.values()):
            out.append(d)
        elif stored.get(("DISPATCHINTERCONNECTORRES", d)) and not all(shown(x, d) for x in index["links"].values()):
            out.append(d)
        elif all(whole) and json.loads(site_bucket.get_bytes(f"day/nsw/{d}.json")).get("provisional"):
            out.append(d)
    return out


def run_days(read_bucket, site_bucket, store_dir: str, out_dir: str, days: list[str], now: datetime | None = None, held: set[str] | None = None) -> dict:
    """Only what these days change, for a morning's files as they land: their day and link files, their months' price files,
    and their place in the index, the status, the monthly and yearly files and the shared image. It gives the same files as
    run() for their months (tests/test_display_one_day.py) and reads far less: the days' own raw files, not two months of
    them, and no listing of the public bucket. run() still follows as the check, with the size guard and the stray-file check."""
    from . import catalogue, summary

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    times, clock = {}, [time.monotonic()]

    def lap(name: str) -> None:
        times[name] = round(time.monotonic() - clock[0], 1)
        clock[0] = time.monotonic()
    months = sorted({d[:7] for d in days})
    listing: dict[str, int] = {}
    with ThreadPoolExecutor(8) as pool:
        for got in pool.map(lambda t: read_bucket.list(f"parquet/{t}/"), INTERVAL_TABLES + STANDING_TABLES):
            listing.update(got)
    # A month's price file needs its prices and demand; everything else, the days' own files only (or the month's, once in).
    other = lambda k: (n := k.split("/")[-1]).startswith("day-") and n[4:14] not in days and k.split("/")[1] not in PRICE_TABLES  # noqa: E731
    keys = {k: v for k, v in raw_keys(listing, months).items() if not other(k)}
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(lambda k: read_bucket.download(k, os.path.join(store_dir, *k.split("/"))), sorted(keys)))
    whole_units(store_dir, site_bucket)
    lap("read")
    wanted = [date.fromisoformat(d) for d in sorted(days)]
    first = date.fromisoformat(months[0] + "-01")
    whole = [first + timedelta(days=i) for i in range((market_today(now) - first).days + 1) if (first + timedelta(days=i)).strftime("%Y-%m") in months]
    files, skipped = build_days(store_dir, wanted, built_at, collected_rooftop(site_bucket, wanted))
    pfiles, pskipped = build_prices(store_dir, whole, built_at)
    lfiles, lskipped = build_links(store_dir, wanted, built_at)
    ends, units = link_ends(os.path.abspath(store_dir)), build_units(store_dir, built_at)
    held = withheld() if held is None else held
    out = {k: v for k, v in {**files, **pfiles, **lfiles, **({"live/units.json": units} if units else {})}.items() if k not in held}
    lap("build")
    blobs = {k: (json.dumps(v, separators=(",", ":")) + "\n").encode() for k, v in out.items()}
    index, status = (json.loads(site_bucket.get_bytes(k)) for k in ("index.json", "status.json"))
    new = {"day": 0, "price": 0, "link": 0}
    names = {link_key(i): (i, f, t) for i, (f, t) in ends.items()}
    for k in sorted(blobs):
        kind, *rest = k.split("/")
        if kind not in new:
            continue
        where, day = index[{"day": "regions", "price": "prices", "link": "links"}[kind]], rest[1][:-5]
        old = where.get(rest[0]) or {}
        span = in_span({x: old.get(x) for x in ("first", "last", "missing")}, day)
        new[kind] += not (old.get("first") and old["first"] <= day <= old["last"] and day not in (old.get("missing") or []))
        ident = {} if kind != "link" else {"id": names.get(rest[0], (rest[0].upper(), None, None))[0], "from": names.get(rest[0], (None,) * 3)[1], "to": names.get(rest[0], (None,) * 3)[2]}
        where[rest[0]] = {**ident, **span}
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(lambda kv: site_bucket.put_bytes(kv[0], kv[1]), blobs.items()))
    have = lambda s, d: s["first"] and s["first"] <= d <= s["last"] and d not in s["missing"]  # noqa: E731
    whole_days = [d for d in sorted(days) if len(index["regions"]) == len(REGIONS) and all(have(s, d) for s in index["regions"].values())]
    skipped_all = skipped + pskipped + lskipped
    latest = max([d for d in (status.get("latest_day"), *whole_days) if d], default=None)
    index.update(built_at=built_at, gaps=known_gaps(), links=dict(sorted(index["links"].items())))
    status.update(built_at=built_at, latest_day=latest, days_written=len(files), written={"day": len(files), "price": len(pfiles), "link": len(lfiles)},
                  skipped=skipped_all[-50:], skipped_count=len(skipped_all), files_on_hand={k: status["files_on_hand"][k] + new[k] for k in ("day", "price", "link")},
                  aemo_refusal=daily_refusal(read_bucket), credit=credit(market_today(now).year))
    if latest in days:
        status["latest_day_provisional"] = latest in provisional_days(os.path.abspath(store_dir))
    for key, doc in (("index.json", index), ("status.json", status), ("version.json", catalogue.version_doc())):
        site_bucket.put_bytes(key, (json.dumps(doc, separators=(",", ":")) + "\n").encode())
    lap("write")
    monthly, monthly_error = monthly_files(site_bucket, latest, now)
    if hasattr(site_bucket, "bump"):
        site_bucket.bump()
    lap("monthly")
    summaries = summary.update_days(read_bucket, site_bucket, os.path.join(store_dir, "summary"), sorted(days), now)
    lap("yearly")
    image = day_image(site_bucket, latest)
    if hasattr(site_bucket, "bump"):
        site_bucket.bump()
    lap("image")
    record = {"built_at": built_at, "days": sorted(days), "raw_files": len(keys), "raw_bytes": sum(keys.values()), "written": status["written"],
              "bytes_written": sum(len(b) for b in blobs.values()), "skipped": skipped_all, "latest_day": latest, "monthly": monthly, "summaries": summaries, "image": image, "seconds": times}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "record.json"), "w") as fh:
        json.dump(record, fh, indent=1, default=str)
    if monthly_error:
        raise SystemExit(monthly_error)
    return record


def monthly_files(site_bucket, newest: str | None, now: datetime) -> tuple[dict | str, str | None]:
    """monthly/<region>.json from every price file, after any build that wrote price files (scripts/display/summary.py
    write_monthly). Returns (what happened, an error for the run to end on): on a failure the monthly files are removed,
    long periods are answered from the price files, and the run fails so the watchdog shows it."""
    from . import summary
    try:
        return summary.write_monthly(site_bucket, newest, now), None
    except Exception as e:  # noqa: BLE001
        return f"monthly files removed: {type(e).__name__}: {e}", f"the monthly price files could not be rebuilt and were removed: {type(e).__name__}: {e}"


def summaries_for(read_bucket, site_bucket, store_dir: str, months: list[str], now: datetime) -> str:
    """The daily summaries (scripts/display/summary.py) for the years of the months built. Returns what happened; a failure
    here is recorded and never stops the build, as the day files are what the site's pages read."""
    try:
        from . import summary

        rec = summary.run(read_bucket, site_bucket, os.path.join(store_dir, "summary"), None, summary.years_for(months), now)
        return f"{rec['files']} summary files for {', '.join(map(str, rec['years']))}"
    except Exception as e:  # noqa: BLE001
        return f"no summaries: {type(e).__name__}"


def day_image(site_bucket, day: str | None) -> str:
    """img/day/latest.png, the NEM's newest complete day for sharing (scripts/display/images.py). Returns what
    happened; a failure here never stops the build."""
    if not day:
        return "no complete day"
    try:
        from . import images

        days = {r: json.loads(site_bucket.get_bytes(f"day/{short}/{day}.json")) for r, short in REGIONS.items()}
        png, _headline = images.day_image(days)
        site_bucket.put_bytes("img/day/latest.png", png)
        return f"img/day/latest.png for {day}"
    except Exception as e:  # noqa: BLE001 - the image is a nicety; the day files are what matter
        return f"no image: {type(e).__name__}"


def main(argv=None) -> int:
    import argparse

    from aemo import r2

    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--months", default="recent")
    p.add_argument("--only", choices=("prices",), help="rebuild the price files alone")
    p.add_argument("--days", help="only what these days change (YYYY-MM-DD, several separated by commas, or new: the days the store has more of than the site shows), quickly")
    p.add_argument("--readings", type=int, help="development builds only: try a new day's 5-minute readings (whole_units) with this many intervals held, not all 288")
    p.add_argument("--clear", metavar="YYYY-MM-DDTHHMM", help="development only: delete the files a rehearsal wrote since this time (UTC); needs --expect")
    p.add_argument("--expect", type=int, help="with --clear: how many there should be")
    p.add_argument("--store", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    if a.clear:
        if a.expect is None:
            raise SystemExit("--clear needs --expect: how many files there should be")
        clear_rehearsal(a.clear, a.expect)
        return 0
    if a.readings is not None:
        if target() != "development":
            raise SystemExit("--readings is for development builds")
        global WHOLE
        WHOLE = a.readings
    months = months_for(a.months, market_today())
    read = r2.R2Bucket.from_env()
    key, secret = site_keys()
    site = site_bucket(key, secret)
    if a.days:
        days = new_days(read, site) if a.days == "new" else [date.fromisoformat(d).isoformat() for d in a.days.split(",")]
        if not days:
            print("no new days: the data site already shows all the store has")
            return 0
        rec = run_days(read, site, a.store, a.out, days)
        print(f"{', '.join(days)}: read {rec['raw_files']} files ({rec['raw_bytes'] / 1e6:.1f} MB); wrote {rec['written']}, {rec['summaries']['files']} yearly files; "
              f"latest complete day {rec['latest_day']}; seconds {rec['seconds']}, {sum(rec['seconds'].values()):.0f} in all")
        return 0
    rec = run(read, site, a.store, a.out, months, only=a.only)
    if a.only:
        print(f"months {months[0]} to {months[-1]}: prices only; read {rec['raw_files']} files ({rec['raw_bytes'] / 1e6:.1f} MB); "
              f"wrote {rec['written']['price']} region-months of prices; skipped {len(rec['skipped'])}")
        return 0
    w, h = rec["written"], rec["files_on_hand"]
    print(f"months {', '.join(months)}: read {rec['raw_files']} files ({rec['raw_bytes'] / 1e6:.1f} MB); "
          f"wrote {w['day']} region-days, {w['price']} region-months of prices, {w['link']} interconnector-days "
          f"({rec['bytes_written'] / 1e6:.2f} MB); skipped {len(rec['skipped'])}; latest complete day {rec['latest_day']}; "
          f"on hand: {h['day']} region-days, {h['price']} price months, {h['link']} interconnector-days; {rec['summaries']}")
    for s in rec["skipped"][-20:]:
        print(f"  skipped {s.get('kind', 'day')} {s.get('region') or s.get('link')} {s['day']}: {s['why']}")
    return 0
