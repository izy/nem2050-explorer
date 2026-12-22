"""AEMO's bid revisions: rebuild the final bids the monthly archive lacks, and keep a slim record of every rebid.

AEMO's monthly archive holds each unit's final bids (BIDDAYOFFER_D, one row a trading day with the ten band
prices; BIDPEROFFER_D, the offer in force for each 5-minute interval) for every month except March 2021 to
July 2024. For every month it also holds the revisions: every daily offer and rebid (BIDDAYOFFER: its time,
reason and band prices) and every revision's per-period availability (BIDPEROFFER; BIDOFFERPERIOD from
August 2024). The per-period revisions are huge as text (up to about 75 GB a month), so they are read once,
as a stream, by bidstream.c, which keeps only the rows needed and a short summary of each revision.

The rule, measured on months that have both (February 2021 and August 2024): the offer in force for an
interval is the unit's latest revision for that trading day lodged at least LAG seconds before the interval
starts (60 seconds before five-minute settlement began on 1 October 2021, 20 after; these pick AEMO's own
version for 99.986% and 99.845% of final rows). Where a unit has no revision for the day yet, its latest
revision for the latest earlier trading day stays in force, however old. A day's final daily offer is the
one in force for the unit's first interval that day. A unit is in the table for the intervals it is registered for
(DUDETAILSUMMARY) or was in AEMO's dispatch for (DISPATCHLOAD: the switch from a battery's two halves to one two-way
unit came part way through a day), to the 5 minutes, as in AEMO's finals for August 2024.
A few of AEMO's final rows name an offer its revision files don't hold (August 2024: 19,222 rows of 14.96
million, all of one battery's first five days as a two-way unit), so no rebuild can match them; the
comparison counts them apart.

Months are built in order, each passing a carry to the next: every unit's latest offer (its daily row and
per-period rows), the per-period rows of the next month's first trading day (AEMO files those in the month
before), the summaries of that day's revisions, and the next month's daily revisions. Modes:

- seed: a month that has AEMO's final tables starts the chain (its finals give the offers in force).
- validate: a month that has AEMO's final tables is rebuilt and compared with them, column by column.
- gap: a month in the gap is rebuilt and written to the store as BIDDAYOFFER_D and BIDPEROFFER_D.
- record (every mode): the month's rebid record, BIDREVISIONS, one row a revision.

Downloads: one archive file at a time, the project's User-Agent, a pause between files; each download is
deleted as soon as it has been read. The first refusal stops the run.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from datetime import date, datetime, timedelta, timezone

from . import aemocsv, monthly, nemweb

DAY_REV = "BIDDAYOFFER"
PER_REV = "BIDPEROFFER"            # per-period revisions to July 2024 (the file's name)
PER_REV_NEW = "BIDOFFERPERIOD"     # from August 2024 (the file's name; inside the BIDPEROFFER files from March 2021 too)
PER_TABLES = f"{PER_REV},{PER_REV_NEW}"   # the table names inside those files
# AEMO's newer per-period layout (BIDOFFERPERIOD, from March 2021): its columns under the names the store uses.
NEW_LAYOUT = {"TRADINGDATE": "SETTLEMENTDATE", "OFFERDATETIME": "OFFERDATE", "RAMPUPRATE": "ROCUP", "RAMPDOWNRATE": "ROCDOWN"}
FINAL_DAY, FINAL_PER = "BIDDAYOFFER_D", "BIDPEROFFER_D"
GAP = ("2021-03", "2024-07")
FIVE_MINUTE_FROM = date(2021, 10, 1)   # trading days from this one have 288 five-minute periods (48 half-hours before)
LAG_BEFORE_5MS, LAG_5MS = 60, 20       # seconds before an interval starts (measured; see the docstring)
TS = "%Y/%m/%d %H:%M:%S"
SLOW_MIN_BYTES, SLOW_BYTES_PER_SECOND = 50_000_000, 500_000   # a file this big arriving slower than this: stop
PASS_PCT = 99.0                        # validate: share of AEMO's final rows the rebuild must reproduce exactly
# Gap months: rows no offer was found for, at most this share of the 5-minute rows and of the daily rows; they are left out
# and listed by unit. Most are the hours before a unit's first offer in a service: on 3 May 2021 MSTUART3's first offers in
# six services were lodged at 10:02 am for a trading day that starts at 4 am, which leaves 73 intervals a service. One unit
# missing for more than about a week, or a file cut short, goes past this and stops the run.
MISSING_MAX_PCT = 0.2
BANDS = [f"BANDAVAIL{i}" for i in range(1, 11)]
PRICES = [f"PRICEBAND{i}" for i in range(1, 11)]

# The final tables as the store keeps them: without DIRECTION (to July 2024) and with it.
DAY_COLS = ["SETTLEMENTDATE", "DUID", "BIDTYPE", "BIDSETTLEMENTDATE", "OFFERDATE", "VERSIONNO", "PARTICIPANTID",
            "DAILYENERGYCONSTRAINT", "REBIDEXPLANATION", *PRICES, "MINIMUMLOAD", "T1", "T2", "T3", "T4",
            "NORMALSTATUS", "LASTCHANGED", "MR_FACTOR", "ENTRYTYPE"]
DAY_COLS_DIR = DAY_COLS[:26] + ["ENTRYTYPE", "DIRECTION", "MR_FACTOR"]
PER_COLS = ["SETTLEMENTDATE", "DUID", "BIDTYPE", "BIDSETTLEMENTDATE", "OFFERDATE", "PERIODID", "VERSIONNO", "MAXAVAIL",
            "FIXEDLOAD", "ROCUP", "ROCDOWN", "ENABLEMENTMIN", "ENABLEMENTMAX", "LOWBREAKPOINT", "HIGHBREAKPOINT",
            *BANDS, "LASTCHANGED", "PASAAVAILABILITY", "INTERVAL_DATETIME", "MR_CAPACITY"]
PER_COLS_DIR = ["SETTLEMENTDATE", "DUID", "BIDTYPE", "DIRECTION", "INTERVAL_DATETIME", "BIDSETTLEMENTDATE", "OFFERDATE",
                "PERIODID", "VERSIONNO", "MAXAVAIL", "FIXEDLOAD", "ROCUP", "ROCDOWN", "ENABLEMENTMIN", "ENABLEMENTMAX",
                "LOWBREAKPOINT", "HIGHBREAKPOINT", *BANDS, "LASTCHANGED", "PASAAVAILABILITY", "MR_CAPACITY", "ENERGYLIMIT"]
DAY_VERSION, PER_VERSION = {False: 2, True: 3}, {False: 2, True: 3}
# The slim rebid record: one row a revision of a unit's daily offer, with how it changed availability.
REV_COLS = ["SETTLEMENTDATE", "DUID", "BIDTYPE", "DIRECTION", "OFFERDATE", "VERSIONNO", "PARTICIPANTID", "ENTRYTYPE",
            "REBIDEXPLANATION", "REBID_EVENT_TIME", "REBID_AWARE_TIME", "REBID_DECISION_TIME", "REBID_CATEGORY",
            "DAILYENERGYCONSTRAINT", *PRICES, "PERIODS", "INTERVALS_CHANGED", "FIRST_INTERVAL_CHANGED",
            "LAST_INTERVAL_CHANGED", "MAXAVAIL_LARGEST_CHANGE_MW", "MAXAVAIL_MEAN_CHANGE_MW"]
CARRY_FILES = ("state_day", "state_per", "day1_per", "day1_versions", "next_day")


class Refused(Exception):
    pass


def in_gap(month: str) -> bool:
    return GAP[0] <= month <= GAP[1]


def per_table(month: str) -> str:
    return PER_REV if month <= "2024-07" else PER_REV_NEW


def month_days(month: str) -> tuple[date, date]:
    first = date(int(month[:4]), int(month[5:7]), 1)
    nxt = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    return first, nxt - timedelta(days=1)


def next_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    return f"{y + m // 12}-{m % 12 + 1:02d}"


def _q(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def _ts(col: str) -> str:
    """AEMO's time, with or without milliseconds (the archive adds them from August 2024)."""
    return f"coalesce(try_strptime(trim(\"{col}\"), '{TS}'), try_strptime(trim(\"{col}\"), '{TS}.%g'))"


def _key(cols: list[str]) -> str:
    d = "coalesce(nullif(trim(\"DIRECTION\"), ''), 'GEN')" if "DIRECTION" in cols else "'GEN'"
    return f"trim(\"DUID\") || '|' || trim(\"BIDTYPE\") || '|' || {d}"


def columns(con, rel: str) -> list[str]:
    return [r[0] for r in con.execute(f"DESCRIBE {rel}").fetchall()]


# ---- survey ----

def survey_month(month: str, fetch=None, fetch_range=None) -> dict:
    """Which bid tables the month's archive holds: parts and bytes (per-table months), or present (whole-month zips)."""
    tables = [DAY_REV, PER_REV, PER_REV_NEW, FINAL_DAY, FINAL_PER]
    found = monthly.find_sources(month, tables, fetch or nemweb.get, fetch_range)
    out = {"month": month}
    for t, srcs in found.items():
        if not srcs:
            continue
        whole = any("member_suffix" in s for s in srcs)
        out[t] = {"parts": len(srcs), "bytes": None if whole else sum(s["size"] or 0 for s in srcs), "in_whole_month_zip": whole}
    return out


# ---- downloads ----

def _fetch(src: dict, tmp: str, fetch, fetch_range, record: dict | None, table: str):
    started = time.monotonic()
    try:
        name, data, size, sha = monthly.fetch_source(src, tmp, fetch, fetch_range)
    except nemweb.Refused as e:
        raise Refused(str(e)) from e
    secs = time.monotonic() - started
    if record is not None:
        record.setdefault("files", []).append({"table": table, "name": src["name"], "bytes": size, "sha256": sha,
                                               "download_seconds": round(secs, 1), "mb_per_second": round(size / 1e6 / max(secs, 0.001), 1)})
    # AEMO slowing the downloads right down counts as a refusal: stop, don't push on.
    if "member_suffix" not in src and size >= SLOW_MIN_BYTES and size / max(secs, 0.001) < SLOW_BYTES_PER_SECOND:
        _drop(data)
        raise Refused(f"downloads slowed to {size / 1e6 / secs:.2f} MB/s ({src['name']}, {size / 1e6:.0f} MB in {secs:.0f} s)")
    return name, data


def _drop(data) -> None:
    if hasattr(data, "close"):
        data.close()
    path = getattr(data, "name", None)
    if isinstance(path, str) and os.path.exists(path):
        os.remove(path)


def fetch_tables(month: str, tables: list[str], tmp: str, fetch=None, fetch_range=None, pause: float = 2.0,
                 record: dict | None = None, found: dict | None = None) -> dict[str, list[aemocsv.TablePart]]:
    """Download the month's files for these (small) tables one at a time, split each into plain CSVs under tmp,
    and delete each download as soon as it is split."""
    fetch = fetch or nemweb.get
    found = found if found is not None else monthly.find_sources(month, tables, fetch, fetch_range)
    parts: dict[str, list[aemocsv.TablePart]] = {t: [] for t in tables}
    for t in tables:
        for k, src in enumerate(found.get(t, [])):
            name, data = _fetch(src, tmp, fetch, fetch_range, record, t)
            # AEMO files the revisions under OFFER (to July 2024) or BIDS (from August 2024), the final tables under BID.
            out = aemocsv.split([(name, data)], os.path.join(tmp, f"split-{month}-{t}-{k}"),
                                want={("BID", t), ("OFFER", t), ("BIDS", t)})
            _drop(data)
            parts[t] += list(out.values())
            if record is not None:
                record["files"][-1]["rows"] = sum(p.rows for p in out.values())
            time.sleep(pause)
    return parts


def stream_per(month: str, wanted: str, tmp: str, program: str, fetch=None, fetch_range=None, pause: float = 2.0,
               record: dict | None = None) -> dict:
    """Stream the month's per-period revisions through bidstream, one archive file at a time (the next file
    downloads while the one before is read, never two downloads at once). Returns bidstream's summary and the
    paths of the rows it kept and the revision summaries."""
    fetch = fetch or nemweb.get
    table = per_table(month)
    srcs = monthly.find_sources(month, [table], fetch, fetch_range).get(table, [])
    rows_out, vers_out = os.path.join(tmp, f"kept-{month}.csv"), os.path.join(tmp, f"versions-{month}.tsv")
    if not srcs:
        return {"parts": 0, "rows_path": None, "versions_path": None}
    proc = subprocess.Popen([program, PER_TABLES, wanted, rows_out, vers_out], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    got: dict = {}

    def get(i):
        try:
            got[i] = _fetch(srcs[i], tmp, fetch, fetch_range, record, table)
        except BaseException as e:  # noqa: BLE001 - handed back to the reader
            got[i] = e

    started = time.monotonic()
    th = threading.Thread(target=get, args=(0,))
    th.start()
    try:
        for i in range(len(srcs)):
            th.join()
            item = got.pop(i)
            if isinstance(item, BaseException):
                raise item
            if i + 1 < len(srcs):
                time.sleep(pause)
                th = threading.Thread(target=get, args=(i + 1,))
                th.start()
            name, data = item
            path = getattr(data, "name", None)
            if UNZIP and isinstance(path, str) and name.lower().endswith(".zip") and _single_csv(path):
                proc.stdin.flush()
                z = subprocess.run([UNZIP, "-p", path], stdout=proc.stdin)
                if z.returncode != 0:
                    raise RuntimeError(f"unzip failed on {name}")
            else:
                for _member, stream in aemocsv.iter_members(data, name):
                    while True:
                        chunk = stream.read(1 << 22)
                        if not chunk:
                            break
                        proc.stdin.write(chunk)
            proc.stdin.write(b"\n")
            proc.stdin.flush()
            _drop(data)
        proc.stdin.close()
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    out = proc.stdout.read().decode()
    code = proc.wait()
    summary = json.loads(out) if out.strip().startswith("{") else {"output": out}
    summary.update({"parts": len(srcs), "exit": code, "rows_path": rows_out, "versions_path": vers_out,
                    "seconds": round(time.monotonic() - started, 1)})
    return summary


UNZIP = shutil.which("unzip")


def _single_csv(path: str) -> bool:
    """A zip holding only CSVs (no inner zips): unzip -p streams it as one text."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as zf:
            return all(i.filename.lower().endswith(".csv") for i in zf.infolist() if not i.is_dir())
    except zipfile.BadZipFile:
        return False


# ---- loading ----

def load(con, name: str, parts: list[aemocsv.TablePart]) -> list[str]:
    """A table of every part's rows as text (columns are the union across parts), and its columns."""
    if not parts:
        return []
    cols: list[str] = []
    for p in parts:
        cols += [c for c in p.columns if c not in cols]
    sel = []
    for p in parts:
        src = f"read_csv({_q(p.path)}, header=true, all_varchar=true, quote='\"', escape='\"', strict_mode=false, null_padding=true)"
        sel.append("SELECT " + ", ".join(f'"{c}"' if c in p.columns else f'NULL::VARCHAR AS "{c}"' for c in cols) + f" FROM {src}")
    con.execute(f"CREATE OR REPLACE TABLE {name} AS " + " UNION ALL ".join(sel))
    return cols


def keyed_days(con, raw: str, name: str) -> None:
    """Daily offer rows (revisions or finals) with their key, trading day and offer time."""
    cols = columns(con, raw)
    con.execute(f"""CREATE OR REPLACE TABLE {name} AS SELECT *, {_key(cols)} AS k, CAST({_ts('SETTLEMENTDATE')} AS DATE) AS bday,
        trim("SETTLEMENTDATE") AS day_txt, {_ts('OFFERDATE')} AS offer, trim("OFFERDATE") AS offer_txt FROM {raw}""")


def keyed_periods(con, rel_sql: str, name: str, cols: list[str]) -> None:
    con.execute(f"""CREATE OR REPLACE TABLE {name} AS SELECT *, {_key(cols)} AS k, CAST({_ts('SETTLEMENTDATE')} AS DATE) AS bday,
        trim("OFFERDATE") AS offer_txt, CAST("PERIODID" AS INTEGER) AS pid FROM {rel_sql}""")


def read_kept(con, path: str, name: str, max_period: int) -> list[str]:
    """The rows the stream kept, each with np, the periods its revision has (48 half-hours or 288 five-minute periods). That
    can't be read off the kept rows (those of a revision replaced by 8 am all have periods up to 48 either way): AEMO's
    newer layout has one count for the whole file, its highest period (max_period); the older one follows the trading day."""
    src = f"read_csv({_q(path)}, header=true, all_varchar=true, quote='\"', escape='\"', strict_mode=false, null_padding=true)"
    raw = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()]
    sel = ", ".join(f'"{c}" AS "{NEW_LAYOUT.get(c, c)}"' for c in raw)
    cols = [NEW_LAYOUT.get(c, c) for c in raw]
    keyed_periods(con, f"(SELECT {sel} FROM {src})", name, cols)
    np = str(288 if max_period > 48 else 48) if "TRADINGDATE" in raw else f"CASE WHEN bday >= DATE '{FIVE_MINUTE_FROM}' THEN 288 ELSE 48 END"
    con.execute(f"ALTER TABLE {name} ADD COLUMN np INTEGER")
    con.execute(f"UPDATE {name} SET np = {np}")
    return cols


def read_versions(con, path: str, name: str) -> None:
    con.execute(f"""CREATE OR REPLACE TABLE {name} AS SELECT KEY AS k, CAST(strptime(left(DAY, 19), '{TS}') AS DATE) AS bday,
        OFFER AS offer_txt, PERIODS, CHANGED, FIRST, LAST, MAX_MX_CHANGE, MEAN_MX_CHANGE
        FROM read_csv({_q(path)}, delim='\t', header=true, quote='', all_varchar=false,
            columns={{'KEY': 'VARCHAR', 'DAY': 'VARCHAR', 'OFFER': 'VARCHAR', 'PERIODS': 'INTEGER', 'CHANGED': 'INTEGER',
                      'FIRST': 'INTEGER', 'LAST': 'INTEGER', 'MAX_MX_CHANGE': 'DOUBLE', 'MEAN_MX_CHANGE': 'DOUBLE'}})""")


def empty_like(con, name: str, like: str | None) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM {like} LIMIT 0" if like else
                f"CREATE OR REPLACE TABLE {name} (k VARCHAR, bday DATE, offer_txt VARCHAR, pid INTEGER)")


# ---- the carry between months ----

def carry_load(con, folder: str) -> dict:
    """The carry written by the month before: tables carry_<name>, and its notes."""
    with open(os.path.join(folder, "carry.json")) as fh:
        meta = json.load(fh)
    for n in CARRY_FILES:
        path = os.path.join(folder, f"{n}.parquet")
        if os.path.exists(path) and os.path.getsize(path):
            con.execute(f"CREATE OR REPLACE TABLE carry_{n} AS SELECT * FROM read_parquet({_q(path)}, union_by_name=true)")
        else:
            con.execute(f"CREATE OR REPLACE TABLE carry_{n} (k VARCHAR, bday DATE, offer_txt VARCHAR, pid INTEGER)")
    return meta


def carry_empty(con) -> None:
    for n in CARRY_FILES:
        con.execute(f"CREATE OR REPLACE TABLE carry_{n} (k VARCHAR, bday DATE, offer_txt VARCHAR, pid INTEGER, day_txt VARCHAR, offer TIMESTAMP)")


def carry_save(con, folder: str, meta: dict) -> dict:
    os.makedirs(folder, exist_ok=True)
    sizes = {}
    for n in CARRY_FILES:
        path = os.path.join(folder, f"{n}.parquet")
        con.execute(f"COPY new_{n} TO {_q(path)} (FORMAT parquet, COMPRESSION zstd)")
        sizes[n] = {"rows": con.execute(f"SELECT count(*) FROM new_{n}").fetchone()[0], "bytes": os.path.getsize(path)}
    meta = {**meta, "files": sizes}
    with open(os.path.join(folder, "carry.json"), "w") as fh:
        json.dump(meta, fh, indent=1, default=str)
    return meta


# ---- choosing each interval's offer ----

def registration(con, store: str, month: str) -> bool:
    """registered: when AEMO's registration (DUDETAILSUMMARY, the newest snapshot in the store copy) has each unit in the
    market; in_dispatch: the intervals each unit was in AEMO's dispatch that month (DISPATCHLOAD, where the store copy has
    it). Both empty (and False) when the store copy has no registration."""
    import glob
    con.execute("CREATE OR REPLACE TABLE registered (duid VARCHAR, a TIMESTAMP, b TIMESTAMP)")
    con.execute("CREATE OR REPLACE TABLE in_dispatch (duid VARCHAR, e TIMESTAMP)")
    fs = [f for f in glob.glob(os.path.join(store or "-", "parquet", "DUDETAILSUMMARY", "version=*", "snapshot=*", "*.parquet")) if os.path.getsize(f)]
    if not fs:
        return False
    newest = max(f.split("snapshot=")[1].split(os.sep)[0] for f in fs)
    lst = "[" + ", ".join(_q(f) for f in fs if f"snapshot={newest}{os.sep}" in f) + "]"
    con.execute(f"""INSERT INTO registered SELECT trim(DUID), CAST(START_DATE AS TIMESTAMP), CAST(coalesce(END_DATE, TIMESTAMP '2999-12-31') AS TIMESTAMP)
        FROM read_parquet({lst}, union_by_name=true)""")
    # Only units whose registration starts or ends within a few days of the month need their dispatch looked at.
    first, last = month_days(month)
    dl = _store_files(store, "DISPATCHLOAD", month)
    if dl:
        con.execute(f"""INSERT INTO in_dispatch SELECT DISTINCT trim(DUID), CAST(SETTLEMENTDATE AS TIMESTAMP)
            FROM read_parquet([{", ".join(_q(f) for f in dl)}], union_by_name=true)
            WHERE trim(DUID) IN (SELECT duid FROM registered GROUP BY duid HAVING min(a) > TIMESTAMP '{first - timedelta(days=3)}' OR max(b) < TIMESTAMP '{last + timedelta(days=5)}')""")
    return True


def choose(con, month: str, from_day: date | None = None) -> None:
    """chosen: for every unit, trading day of the month (from from_day) and the next month's first day, and every
    5-minute interval, the offer in force: (bday_c, day_txt_c, offer_txt_c, src) where src is 'day' (a revision
    for that trading day), 'earlier' (the latest revision for an earlier day this month) or 'state' (carried
    from before). Needs revs (the month's daily revisions and the next month's first day's) and carry_state_day."""
    first, last = month_days(month)
    first = from_day or first
    end = last + timedelta(days=1)
    con.execute(f"CREATE OR REPLACE TABLE days AS SELECT CAST(unnest(range(TIMESTAMP '{first}', TIMESTAMP '{end}' + INTERVAL 1 DAY, INTERVAL 1 DAY)) AS DATE) AS d")
    con.execute(f"""CREATE OR REPLACE TABLE ivals AS SELECT d, i AS idx,
        CAST(d AS TIMESTAMP) + INTERVAL 4 HOUR + i * INTERVAL 5 MINUTE AS e,
        CASE WHEN d >= DATE '{FIVE_MINUTE_FROM}' THEN i ELSE (i + 5) // 6 END AS pid,
        CAST(d AS TIMESTAMP) + INTERVAL 4 HOUR + (i - 1) * INTERVAL 5 MINUTE
          - to_seconds(CASE WHEN d >= DATE '{FIVE_MINUTE_FROM}' THEN {LAG_5MS} ELSE {LAG_BEFORE_5MS} END) AS gate
        FROM days, range(1, 289) r(i)""")
    con.execute("CREATE OR REPLACE TABLE vers AS SELECT k, bday, offer, any_value(offer_txt) AS offer_txt, any_value(day_txt) AS day_txt "
                f"FROM revs WHERE offer IS NOT NULL AND bday BETWEEN DATE '{month_days(month)[0]}' AND DATE '{end}' GROUP BY ALL")
    # A unit is in the table from its first revision on, and stays (AEMO keeps carrying its latest offer).
    # But only for the intervals it is registered for or was in dispatch for (a station opens or closes, or a battery's two
    # halves become one two-way unit, from June 2024): AEMO's finals start and stop there, to the 5 minutes, though
    # revisions lodged ahead can run on. A unit the registration doesn't list is kept, and so is everything on the next
    # month's first day, which that month decides.
    con.execute("""CREATE OR REPLACE TABLE unit_days AS
        WITH ks AS (SELECT k, min(bday) AS f FROM vers GROUP BY k
                    UNION ALL SELECT k, DATE '1900-01-01' AS f FROM carry_state_day),
             k1 AS (SELECT k, min(f) AS f FROM ks GROUP BY k)
        SELECT days.d, k1.k, split_part(k1.k, '|', 1) AS duid FROM days JOIN k1 ON k1.f <= days.d""")
    con.execute("CREATE TABLE IF NOT EXISTS registered (duid VARCHAR, a TIMESTAMP, b TIMESTAMP)")
    con.execute("CREATE TABLE IF NOT EXISTS in_dispatch (duid VARCHAR, e TIMESTAMP)")
    # Each unit's days outside its registration, wholly or in part: only those are looked at interval by interval.
    con.execute(f"""CREATE OR REPLACE TABLE edge AS SELECT DISTINCT u.duid, i.d, i.idx, i.e FROM (
            SELECT DISTINCT d, duid FROM unit_days u WHERE d <= DATE '{last}' AND EXISTS (SELECT 1 FROM registered r WHERE r.duid = u.duid)
              AND NOT EXISTS (SELECT 1 FROM registered r WHERE r.duid = u.duid AND r.a <= CAST(u.d AS TIMESTAMP) + INTERVAL 4 HOUR
                              AND r.b >= CAST(u.d AS TIMESTAMP) + INTERVAL 28 HOUR)) u JOIN ivals i USING (d)""")
    con.execute("""CREATE OR REPLACE TABLE out_of_market AS SELECT duid, d, idx FROM edge x
        WHERE NOT EXISTS (SELECT 1 FROM registered r WHERE r.duid = x.duid AND x.e - INTERVAL 5 MINUTE >= r.a AND x.e - INTERVAL 5 MINUTE < r.b)
          AND NOT EXISTS (SELECT 1 FROM in_dispatch p WHERE p.duid = x.duid AND p.e = x.e)""")
    con.execute("""CREATE OR REPLACE TABLE grid AS SELECT u.k, i.d, i.idx, i.e, i.pid, i.gate FROM unit_days u JOIN ivals i USING (d)
        ANTI JOIN out_of_market o ON o.duid = u.duid AND o.d = i.d AND o.idx = i.idx""")
    con.execute("""CREATE OR REPLACE TABLE lastv AS SELECT k, bday, max(offer) AS offer, arg_max(offer_txt, offer) AS offer_txt,
        any_value(day_txt) AS day_txt FROM vers GROUP BY k, bday""")
    con.execute("""CREATE OR REPLACE TABLE chosen AS
        WITH s AS (SELECT g.*, v.offer_txt AS s_offer, v.day_txt AS s_day
                   FROM grid g ASOF LEFT JOIN vers v ON g.k = v.k AND g.d = v.bday AND g.gate >= v.offer),
             p AS (SELECT s.*, l.bday AS p_bday, l.offer_txt AS p_offer, l.day_txt AS p_day
                   FROM s ASOF LEFT JOIN lastv l ON s.k = l.k AND s.d > l.bday)
        SELECT p.k, p.d, p.idx, p.e, p.pid,
            CASE WHEN s_offer IS NOT NULL THEN p.d WHEN p_offer IS NOT NULL THEN p_bday ELSE st.bday END AS bday_c,
            CASE WHEN s_offer IS NOT NULL THEN s_day WHEN p_offer IS NOT NULL THEN p_day ELSE st.day_txt END AS day_txt_c,
            CASE WHEN s_offer IS NOT NULL THEN s_offer WHEN p_offer IS NOT NULL THEN p_offer ELSE st.offer_txt END AS offer_txt_c,
            CASE WHEN s_offer IS NOT NULL THEN 'day' WHEN p_offer IS NOT NULL THEN 'earlier' ELSE 'state' END AS src
        FROM p LEFT JOIN carry_state_day st ON st.k = p.k""")


def left_out(con, month: str) -> dict:
    """The units with offers left out because they weren't in the market (not registered, not in dispatch) for the interval: the
    first day, and how many intervals."""
    r = con.execute(f"""SELECT duid, min(d), count(*) FROM out_of_market WHERE d <= DATE '{month_days(month)[1]}' GROUP BY 1 ORDER BY 1""").fetchall()
    n = con.execute("SELECT count(DISTINCT duid) FROM unit_days u WHERE NOT EXISTS (SELECT 1 FROM registered r WHERE r.duid = u.duid)").fetchone()[0]
    return {"units": len(r), "first_day_and_intervals": {d: [str(a), c] for d, a, c in r}, "units_not_in_registration": n,
            "units_checked_against_dispatch": con.execute("SELECT count(DISTINCT duid) FROM in_dispatch").fetchone()[0]}


def write_wanted(con, month: str, path: str, chosen_from: date | None = None) -> dict:
    """The revisions whose per-period rows the month's stream must keep: each offer chosen for some interval (with
    the periods it is chosen for), and every unit's latest offer at the end of the month and on the next month's
    first day (all periods, for the carry)."""
    first, last = month_days(month)
    nxt = last + timedelta(days=1)
    # Each chosen interval wants its 5-minute period and its half-hour: a revision has 288 periods (five-minute bids,
    # and AEMO's newer layout from March 2021) or 48 (half-hours), which isn't known until the stream is read.
    bit = lambda e, w: f"CASE WHEN ({e} - 1) // 64 = {w} THEN CAST(1 AS UBIGINT) << (({e} - 1) % 64) ELSE CAST(0 AS UBIGINT) END"
    words = ", ".join(f"bit_or({bit('idx', w)} | {bit('((idx + 5) // 6)', w)})" for w in range(5))
    where = f" AND d >= DATE '{chosen_from}'" if chosen_from else ""
    con.execute(f"""CREATE OR REPLACE TABLE wanted AS
        SELECT k, day_txt_c AS day_txt, offer_txt_c AS offer_txt, concat_ws(',', {words}) AS mask
          FROM chosen WHERE src <> 'state'{where} GROUP BY k, day_txt_c, offer_txt_c
        UNION ALL
        SELECT k, arg_max(day_txt, (bday, offer)), arg_max(offer_txt, (bday, offer)), '*' FROM vers WHERE bday <= DATE '{last}' GROUP BY k
        UNION ALL
        SELECT k, arg_max(day_txt, offer), arg_max(offer_txt, offer), '*' FROM vers WHERE bday = DATE '{nxt}' GROUP BY k""")
    con.execute(f"COPY (SELECT k, day_txt, offer_txt, mask FROM wanted) TO {_q(path)} (HEADER false, DELIMITER '\t', QUOTE '')")
    return {"wanted": con.execute("SELECT count(*) FROM wanted").fetchone()[0]}


def make_pool(con) -> None:
    """Every per-period row to hand: the stream's, the carried first day's and the carried latest offers'."""
    # A revision's rows come from one source only, the stream's before the carried ones: a month's first day can be
    # in two files, in the month before's layout (48 half-hours) and its own (288 five-minute periods).
    con.execute("""CREATE OR REPLACE TABLE pool AS SELECT * EXCLUDE (__src) FROM (
        SELECT *, 1 AS __src FROM kept UNION ALL BY NAME SELECT *, 2 AS __src FROM carry_day1_per
        UNION ALL BY NAME SELECT *, 3 AS __src FROM carry_state_per)
        WHERE pid IS NOT NULL
        QUALIFY __src = min(__src) OVER (PARTITION BY k, bday, offer_txt)
            AND row_number() OVER (PARTITION BY k, bday, offer_txt, pid ORDER BY __src) = 1""")
    # np is missing only on rows carried from before it was kept (February 2021's half-hours) and on the seed's finals,
    # which have every period.
    np = "coalesce(np, 0)" if "np" in columns(con, "pool") else "0"
    con.execute(f"CREATE OR REPLACE TABLE vperiods AS SELECT k, bday, offer_txt, greatest(max(pid), max({np})) AS vmax FROM pool GROUP BY ALL")


def build_finals(con, month: str, has_dir: bool, span: tuple[date, date] | None = None) -> dict:
    """fin_per and fin_day: the month's final tables (or span's) in the store's layout, from chosen, the pool and the daily rows."""
    first, last = span or month_days(month)
    pcols, dcols = (PER_COLS_DIR, DAY_COLS_DIR) if has_dir else (PER_COLS, DAY_COLS)
    pool_cols = set(columns(con, "pool"))
    p_sel = []
    for c in pcols:
        if c == "SETTLEMENTDATE":
            p_sel.append(f"strftime(c.d, '{TS}') AS SETTLEMENTDATE")
        elif c == "BIDSETTLEMENTDATE":
            p_sel.append("c.day_txt_c AS BIDSETTLEMENTDATE")
        elif c == "OFFERDATE":
            p_sel.append("c.offer_txt_c AS OFFERDATE")
        elif c == "PERIODID":
            p_sel.append("CAST(c.lp AS VARCHAR) AS PERIODID")
        elif c == "INTERVAL_DATETIME":
            p_sel.append(f"strftime(c.e, '{TS}') AS INTERVAL_DATETIME")
        elif c == "DIRECTION":
            p_sel.append("split_part(c.k, '|', 3) AS DIRECTION")
        elif c in ("DUID", "BIDTYPE"):
            p_sel.append(f"split_part(c.k, '|', {1 if c == 'DUID' else 2}) AS {c}")
        elif c == "FIXEDLOAD" and c in pool_cols:   # none: blank in AEMO's newer revisions, 0 in its final tables
            p_sel.append("coalesce(nullif(trim(p.FIXEDLOAD), ''), '0') AS FIXEDLOAD")
        elif c in pool_cols:
            p_sel.append(f"p.\"{c}\"")
        else:
            p_sel.append(f"NULL AS \"{c}\"")
    # Each interval reads its revision's own period: the 5-minute one where the revision has 288 periods, else the
    # half-hour (a half-hourly revision read for a five-minute day, as at the change on 1 October 2021, included).
    con.execute(f"""CREATE OR REPLACE TABLE fin_per AS
        WITH cl AS (SELECT c.*, CASE WHEN v.vmax > 48 THEN c.idx ELSE (c.idx + 5) // 6 END AS lp
                    FROM chosen c LEFT JOIN vperiods v ON v.k = c.k AND v.bday = c.bday_c AND v.offer_txt = c.offer_txt_c
                    WHERE c.d BETWEEN DATE '{first}' AND DATE '{last}')
        SELECT {', '.join(p_sel)}, p.k IS NULL AS __missing, c.src AS __src
        FROM cl c LEFT JOIN pool p ON p.k = c.k AND p.bday = c.bday_c AND p.offer_txt = c.offer_txt_c AND p.pid = c.lp""")
    day_cols = set(columns(con, "dayrows"))
    d_sel = []
    for c in dcols:
        if c == "SETTLEMENTDATE":
            d_sel.append(f"strftime(c.d, '{TS}') AS SETTLEMENTDATE")
        elif c == "BIDSETTLEMENTDATE":
            d_sel.append("c.day_txt_c AS BIDSETTLEMENTDATE")
        elif c == "OFFERDATE":
            d_sel.append("c.offer_txt_c AS OFFERDATE")
        elif c == "DIRECTION":
            d_sel.append("split_part(c.k, '|', 3) AS DIRECTION")
        elif c in ("DUID", "BIDTYPE"):
            d_sel.append(f"split_part(c.k, '|', {1 if c == 'DUID' else 2}) AS {c}")
        elif c in day_cols:
            d_sel.append(f"r.\"{c}\"")
        else:
            d_sel.append(f"NULL AS \"{c}\"")
    con.execute(f"""CREATE OR REPLACE TABLE fin_day AS SELECT {', '.join(d_sel)}, r.k IS NULL AS __missing
        FROM chosen c LEFT JOIN dayrows r ON r.k = c.k AND r.bday = c.bday_c AND r.offer_txt = c.offer_txt_c
        WHERE c.d BETWEEN DATE '{first}' AND DATE '{last}'
        QUALIFY row_number() OVER (PARTITION BY c.k, c.d ORDER BY c.idx) = 1""")   # the unit's first interval that day
    r = con.execute("SELECT count(*), count(*) FILTER (WHERE __missing) FROM fin_per").fetchone()
    rd = con.execute("SELECT count(*), count(*) FILTER (WHERE __missing) FROM fin_day").fetchone()
    srcs = dict(con.execute("SELECT __src, count(*) FROM fin_per GROUP BY 1").fetchall())
    # The rows whose offer's periods or daily row weren't in the revisions, by unit: left out, never guessed.
    by_unit = {k: dict(con.execute(f"SELECT DUID, count(*) FROM {t} WHERE __missing GROUP BY 1 ORDER BY 2 DESC, 1").fetchall())
               for k, t in (("per_missing_units", "fin_per"), ("day_missing_units", "fin_day"))}
    return {**by_unit, "per_rows": r[0], "per_missing": r[1], "per_by_source": srcs, "day_rows": rd[0], "day_missing": rd[1],
            "units": con.execute("SELECT count(DISTINCT DUID) FROM fin_day").fetchone()[0],
            "per_missing_pct": round(100 * r[1] / max(1, r[0]), 4),
            "day_missing_pct": round(100 * rd[1] / max(1, rd[0]), 4)}


def write_finals(con, tmp: str, has_dir: bool) -> dict[str, tuple[str, list[str], int]]:
    pcols, dcols = (PER_COLS_DIR, DAY_COLS_DIR) if has_dir else (PER_COLS, DAY_COLS)
    out = {}
    for table, rel, cols, ver in ((FINAL_PER, "fin_per", pcols, PER_VERSION[has_dir]), (FINAL_DAY, "fin_day", dcols, DAY_VERSION[has_dir])):
        path = os.path.join(tmp, f"{table}.csv")
        sel = ", ".join(f'"{c}"' for c in cols)
        con.execute(f"COPY (SELECT {sel} FROM {rel} WHERE NOT __missing) TO {_q(path)} (HEADER, DELIMITER ',')")
        out[table] = (path, cols, ver)
    return out


def _not_on_file(con, aemo_rows: int, identical: int) -> dict:
    """AEMO's final rows (ak) whose offer is in none of its revisions read here, so can't be rebuilt from them, by unit; and
    the share of the rest rebuilt exactly."""
    known = "SELECT DISTINCT k, bday, offer FROM revs" + (" UNION SELECT k, bday, offer FROM carry_state_day" if "offer" in columns(con, "carry_state_day") else "")
    rows = con.execute(f"""SELECT split_part(a.k, '|', 1), count(*) FROM ak a WHERE NOT EXISTS (SELECT 1 FROM ({known}) v
        WHERE v.k = a.k AND v.bday = CAST({_ts('BIDSETTLEMENTDATE').replace('"BIDSETTLEMENTDATE"', 'a."BIDSETTLEMENTDATE"')} AS DATE)
          AND v.offer = {_ts('OFFERDATE').replace('"OFFERDATE"', 'a."OFFERDATE"')}) GROUP BY 1 ORDER BY 2 DESC""").fetchall()
    n = sum(c for _, c in rows)
    return {"offer_not_on_file": n, "offer_not_on_file_pct": round(100 * n / max(1, aemo_rows), 3),
            "offer_not_on_file_units": dict(rows[:20]), "identical_pct_of_offers_on_file": round(100 * identical / max(1, aemo_rows - n), 3)}


def too_many_missing(rebuilt: dict) -> bool:
    """Whether a rebuilt month (build_finals) has more rows with no offer found than MISSING_MAX_PCT allows."""
    return max(rebuilt["per_missing_pct"], rebuilt["day_missing_pct"]) > MISSING_MAX_PCT


def compare_finals(con, from_day: date | None = None) -> dict:
    """validate: the rebuilt fin_per and fin_day against AEMO's own (aemo_per, aemo_day), row by row and column by column.
    from_day: only AEMO's rows whose offer is for that day or later (a month checked without the chain's carry)."""
    out = {}
    num = lambda a, c: f"try_cast({a}.\"{c}\" AS DOUBLE)"
    txt = lambda a, c: f"left(trim({a}.\"{c}\"), 19)"
    for name, fin, aemo, cols, on in (
            ("per_interval", "fin_per", "aemo_per", ["BIDSETTLEMENTDATE", "OFFERDATE", "PERIODID", "MAXAVAIL", *BANDS, "FIXEDLOAD",
                                                      "ROCUP", "ROCDOWN", "ENABLEMENTMIN", "ENABLEMENTMAX", "LOWBREAKPOINT",
                                                      "HIGHBREAKPOINT", "PASAAVAILABILITY"], ["k", "d", "e"]),
            ("daily", "fin_day", "aemo_day", ["BIDSETTLEMENTDATE", "OFFERDATE", *PRICES, "DAILYENERGYCONSTRAINT", "MINIMUMLOAD",
                                               "REBIDEXPLANATION"], ["k", "d"])):
        fc = columns(con, fin)
        ac = columns(con, aemo)
        cols = [c for c in cols if c in fc and c in ac]
        norm = lambda a, c: txt(a, c) if c in ("BIDSETTLEMENTDATE", "OFFERDATE", "REBIDEXPLANATION") else num(a, c)
        e_sql = lambda c_: _ts("INTERVAL_DATETIME") if "INTERVAL_DATETIME" in c_ else "NULL::TIMESTAMP"
        con.execute(f"""CREATE OR REPLACE TABLE fk AS SELECT *, {_key(fc)} AS k, CAST({_ts('SETTLEMENTDATE')} AS DATE) AS d,
            {e_sql(fc)} AS e FROM {fin} WHERE NOT __missing""")
        only = f" WHERE CAST({_ts('BIDSETTLEMENTDATE')} AS DATE) >= DATE '{from_day}'" if from_day else ""
        con.execute(f"""CREATE OR REPLACE TABLE ak AS SELECT *, {_key(ac)} AS k, CAST({_ts('SETTLEMENTDATE')} AS DATE) AS d,
            {e_sql(ac)} AS e FROM {aemo}{only}""")
        if from_day:
            con.execute(f"DELETE FROM fk WHERE CAST({_ts('BIDSETTLEMENTDATE')} AS DATE) < DATE '{from_day}'")
        same = " AND ".join(f"{norm('f', c)} IS NOT DISTINCT FROM {norm('a', c)}" for c in cols)
        per_col = ", ".join(f"count(*) FILTER (WHERE f.k IS NOT NULL AND a.k IS NOT NULL AND {norm('f', c)} IS DISTINCT FROM {norm('a', c)})"
                            for c in cols)
        join = " AND ".join(f"f.{c} = a.{c}" for c in on)
        r = con.execute(f"""SELECT count(a.k), count(f.k), count(*) FILTER (WHERE a.k IS NOT NULL AND f.k IS NOT NULL),
                count(*) FILTER (WHERE a.k IS NOT NULL AND f.k IS NOT NULL AND {same}), {per_col}
            FROM fk f FULL JOIN ak a ON {join}""").fetchone()
        res = {"aemo_rows": r[0], "rebuilt_rows": r[1], "both": r[2], "identical": r[3],
               **({"aemo_rows_all": con.execute(f"SELECT count(*) FROM {aemo}").fetchone()[0]} if from_day else {}),
               "identical_pct": round(100 * r[3] / max(1, r[0]), 3), **_not_on_file(con, r[0], r[3]),
               "differ_by_column": {c: n for c, n in zip(cols, r[4:]) if n}}
        res["sample_differences"] = [list(map(str, x)) for x in con.execute(f"""SELECT f.k, f.d, f.e, f.OFFERDATE, a.OFFERDATE
            FROM fk f JOIN ak a ON {join} WHERE NOT ({same}) ORDER BY random() LIMIT 8""").fetchall()]
        res["sample_not_rebuilt"] = [list(map(str, x)) for x in con.execute(f"""SELECT a.k, a.d, a.e, a.BIDSETTLEMENTDATE, a.OFFERDATE
            FROM ak a ANTI JOIN fk f ON {join} ORDER BY random() LIMIT 8""").fetchall()]
        res["sample_extra"] = [list(map(str, x)) for x in con.execute(f"""SELECT f.k, f.d, f.e, f.BIDSETTLEMENTDATE, f.OFFERDATE
            FROM fk f ANTI JOIN ak a ON {join} ORDER BY random() LIMIT 8""").fetchall()]
        out[name] = res
    return out


SPOT_TIMES = ("07:30:00", "18:30:00")   # each day's intervals the spot check takes (their ends, NEM time)
SPOT_MIN_PCT = 90.0                     # gap months: share of sampled price setters whose rebuilt offer must fit


def _store_files(store: str, table: str, month: str) -> list[str]:
    import glob
    return [f for f in glob.glob(os.path.join(store, "parquet", table, "version=*", f"month={month}", "*.parquet")) if os.path.getsize(f)]


def spot_check(con, store: str, month: str, per: str) -> dict:
    """Does the offer in force fit AEMO's own record of who set the price? For each day's intervals ending at
    SPOT_TIMES and each region, the unit AEMO's dispatch engine names as setting the energy price with an offer to
    generate (one unit, its band, NemPriceSetter; a frequency-service offer that moved the energy price names a band of
    that offer, and a bid to consume fills the other way, so neither counts): in the per-interval offers `per`, that band must have MW available, and the unit's
    dispatch target (DISPATCHLOAD) must fall within that band, filling its offer cheapest first: the fill ends in
    the band that set the price."""
    ps, dl = _store_files(store, "PRICESETTER", month), _store_files(store, "DISPATCHLOAD", month)
    if not ps or not dl:
        return {"skipped": f"AEMO's price setters or dispatch targets for {month} not in the store copy"}
    lst = lambda fs: "[" + ", ".join(_q(f) for f in fs) + "]"
    times = ", ".join(_q(t) for t in SPOT_TIMES)
    con.execute(f"""CREATE OR REPLACE TABLE spot_setters AS SELECT DISTINCT REGIONID, UNIT, CAST(PERIODID AS TIMESTAMP) AS e, BANDNO, RRNBANDPRICE, PRICE
        FROM read_parquet({lst(ps)}, union_by_name=true)
        WHERE MARKET = 'Energy' AND DISPATCHEDMARKET IN ('ENOF', 'BDOF,GEN') AND RUNTYPE = 'DISPATCH' AND BANDNO IS NOT NULL AND UNIT NOT LIKE '%,%' AND INCREASE > 0.5
          AND strftime(CAST(PERIODID AS TIMESTAMP), '%H:%M:%S') IN ({times})""")
    con.execute(f"""CREATE OR REPLACE TABLE spot_targets AS SELECT DUID, CAST(SETTLEMENTDATE AS TIMESTAMP) AS e, max(CAST(TOTALCLEARED AS DOUBLE)) AS target
        FROM read_parquet({lst(dl)}, union_by_name=true)
        WHERE CAST(INTERVENTION AS INTEGER) = 0 AND strftime(CAST(SETTLEMENTDATE AS TIMESTAMP), '%H:%M:%S') IN ({times}) GROUP BY ALL""")
    cols = set(columns(con, per))
    bands = [f"coalesce(try_cast(o.BANDAVAIL{i} AS DOUBLE), 0)" for i in range(1, 11)]
    before = " + ".join(f"CASE WHEN s.BANDNO > {i} THEN {b} ELSE 0 END" for i, b in enumerate(bands, 1))
    at = " + ".join(f"CASE WHEN s.BANDNO = {i} THEN {b} ELSE 0 END" for i, b in enumerate(bands, 1))
    dirs = "AND coalesce(nullif(o.DIRECTION, ''), 'GEN') IN ('GEN', 'BIDIRECTIONAL')" if "DIRECTION" in cols else ""
    r = con.execute(f"""WITH j AS (
            SELECT s.*, t.target, {before} AS mw_before, {at} AS mw_band, try_cast(o.MAXAVAIL AS DOUBLE) AS maxavail
            FROM spot_setters s
            JOIN {per} o ON o.DUID = s.UNIT AND o.BIDTYPE = 'ENERGY' {dirs} AND {_ts('INTERVAL_DATETIME').replace('"INTERVAL_DATETIME"', 'o."INTERVAL_DATETIME"')} = s.e
            LEFT JOIN spot_targets t ON t.DUID = s.UNIT AND t.e = s.e)
        SELECT (SELECT count(*) FROM spot_setters), count(*), count(*) FILTER (WHERE mw_band > 0),
            count(*) FILTER (WHERE target IS NOT NULL),
            count(*) FILTER (WHERE target IS NOT NULL AND mw_band > 0 AND target >= mw_before - 1 AND target <= least(mw_before + mw_band, coalesce(maxavail, 1e9)) + 1)
        FROM j""").fetchone()
    out = {"setters_sampled": r[0], "with_rebuilt_offer": r[1], "band_has_mw": r[2], "with_target": r[3], "fill_ends_in_band": r[4],
           "fill_ends_in_band_pct": round(100 * r[4] / max(1, r[3]), 2), "band_has_mw_pct": round(100 * r[2] / max(1, r[1]), 2)}
    return out


def write_record(con, month: str, tmp: str) -> tuple[str, list[str]]:
    """BIDREVISIONS: the month's daily revisions, each with how it changed availability from the unit's revision
    before it for the same trading day (from the stream, or the carry for the month's first day)."""
    first, last = month_days(month)
    rcols = set(columns(con, "revs"))
    con.execute("""CREATE OR REPLACE TABLE vsum AS SELECT * FROM (SELECT * FROM versions UNION ALL BY NAME SELECT * FROM carry_day1_versions)
        WHERE offer_txt IS NOT NULL QUALIFY row_number() OVER (PARTITION BY k, bday, offer_txt) = 1""")
    end = lambda col: (f"strftime(CAST(d.bday AS TIMESTAMP) + INTERVAL 4 HOUR + v.{col} * CASE WHEN d.bday >= DATE '{FIVE_MINUTE_FROM}' "
                       f"THEN INTERVAL 5 MINUTE ELSE INTERVAL 30 MINUTE END, '{TS}')")
    sel = []
    for c in REV_COLS:
        if c == "PERIODS":
            sel.append("v.PERIODS")
        elif c == "INTERVALS_CHANGED":
            sel.append("v.CHANGED AS INTERVALS_CHANGED")
        elif c == "FIRST_INTERVAL_CHANGED":
            sel.append(f"CASE WHEN v.FIRST > 0 THEN {end('FIRST')} END AS FIRST_INTERVAL_CHANGED")
        elif c == "LAST_INTERVAL_CHANGED":
            sel.append(f"CASE WHEN v.LAST > 0 THEN {end('LAST')} END AS LAST_INTERVAL_CHANGED")
        elif c == "MAXAVAIL_LARGEST_CHANGE_MW":
            sel.append("CASE WHEN v.CHANGED IS NOT NULL THEN round(v.MAX_MX_CHANGE, 3) END AS MAXAVAIL_LARGEST_CHANGE_MW")
        elif c == "MAXAVAIL_MEAN_CHANGE_MW":
            sel.append("CASE WHEN v.CHANGED > 0 THEN round(v.MEAN_MX_CHANGE, 3) END AS MAXAVAIL_MEAN_CHANGE_MW")
        elif c == "DIRECTION":
            sel.append("split_part(d.k, '|', 3) AS DIRECTION")
        else:
            sel.append(f'd."{c}"' if c in rcols else f'NULL AS "{c}"')
    path = os.path.join(tmp, "BIDREVISIONS.csv")
    con.execute(f"""COPY (SELECT {', '.join(sel)} FROM revs d LEFT JOIN vsum v ON v.k = d.k AND v.bday = d.bday AND v.offer_txt = d.offer_txt
        WHERE d.bday BETWEEN DATE '{first}' AND DATE '{last}' ORDER BY d.k, d.bday, d.offer) TO {_q(path)} (HEADER, DELIMITER ',')""")
    return path, list(REV_COLS)


def record_stats(con, month: str) -> dict:
    first, last = month_days(month)
    r = con.execute(f"""SELECT count(*), count(v.k), count(*) FILTER (WHERE v.CHANGED > 0),
            count(*) FILTER (WHERE v.k IS NULL AND d.bday = DATE '{first}')
        FROM revs d LEFT JOIN vsum v ON v.k = d.k AND v.bday = d.bday AND v.offer_txt = d.offer_txt
        WHERE d.bday BETWEEN DATE '{first}' AND DATE '{last}'""").fetchone()
    return {"revisions": r[0], "with_period_summary": r[1], "changed_availability": r[2],
            "first_day_without_summary": r[3], "summary_pct": round(100 * r[1] / max(1, r[0]), 3)}


def new_carry(con, month: str) -> None:
    """new_*: the carry for the next month (see the module docstring)."""
    first, last = month_days(month)
    nxt = last + timedelta(days=1)
    # Each unit's latest offer at the end of the month: its latest revision for its latest trading day held, else the carried one.
    con.execute(f"""CREATE OR REPLACE TABLE latest AS SELECT k, arg_max(bday, (bday, offer)) AS bday, arg_max(offer_txt, (bday, offer)) AS offer_txt
        FROM vers WHERE bday <= DATE '{last}' GROUP BY k""")
    con.execute("""CREATE OR REPLACE TABLE new_state_day AS SELECT * FROM (
        SELECT r.* FROM dayrows r JOIN latest l ON r.k = l.k AND r.bday = l.bday AND r.offer_txt = l.offer_txt
        UNION ALL BY NAME SELECT s.* FROM carry_state_day s ANTI JOIN latest l ON s.k = l.k)
        QUALIFY row_number() OVER (PARTITION BY k) = 1""")
    # Its per-period rows: from the pool; where a unit's latest revision's rows are not to hand (only when the chain
    # starts, for a revision of the month's first day), the offer carried in keeps its rows.
    con.execute("""CREATE OR REPLACE TABLE got AS SELECT p.* FROM pool p JOIN latest l ON p.k = l.k AND p.bday = l.bday AND p.offer_txt = l.offer_txt""")
    con.execute("""CREATE OR REPLACE TABLE new_state_per AS
        SELECT * FROM got
        UNION ALL BY NAME SELECT s.* FROM carry_state_per s ANTI JOIN (SELECT DISTINCT k FROM got) g ON s.k = g.k""")
    con.execute("""CREATE OR REPLACE TABLE state_mismatch AS SELECT l.k FROM latest l ANTI JOIN (SELECT DISTINCT k FROM got) g ON l.k = g.k""")
    con.execute(f"CREATE OR REPLACE TABLE new_day1_per AS SELECT * FROM kept WHERE bday = DATE '{nxt}'")
    con.execute(f"CREATE OR REPLACE TABLE new_day1_versions AS SELECT * FROM versions WHERE bday = DATE '{nxt}'")
    con.execute("CREATE OR REPLACE TABLE new_next_day AS SELECT * FROM next_raw")


def carry_checks(con) -> dict:
    r = con.execute("""SELECT (SELECT count(*) FROM new_state_day), (SELECT count(DISTINCT k) FROM new_state_per),
        (SELECT count(*) FROM new_state_day s ANTI JOIN (SELECT DISTINCT k FROM new_state_per) p ON s.k = p.k),
        (SELECT count(*) FROM new_day1_per), (SELECT count(*) FROM new_day1_versions), (SELECT count(*) FROM new_next_day),
        (SELECT count(*) FROM state_mismatch)""").fetchone()
    return {"units": r[0], "units_with_periods": r[1], "units_without_periods": r[2], "next_first_day_rows": r[3],
            "next_first_day_revisions": r[4], "next_month_daily_revisions": r[5], "latest_rows_kept_from_carry": r[6]}


def free_disk_gb(path: str) -> float:
    return shutil.disk_usage(path).free / 1e9


def save(record: dict, path: str) -> None:
    if path:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as fh:
            json.dump(record, fh, indent=1, default=str)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
