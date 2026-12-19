"""Yesterday's figures early: AEMO's next-morning daily report, kept until the archive bundles arrive.

The daily update's main dispatch sources, the day bundles in Reports/Archive, arrive about two days
after the day. AEMO's next-morning daily report (Reports/Current/Daily_Reports,
PUBLIC_DAILY_<trading day>0000_<published>.zip, published about 4:10 am, about 7 MB, kept about 60
days) carries the same dispatch results for the trading day just ended (4:05 am to 4:00 am):

- DREGION: each region's 5-minute price, demand and net interchange;
- DUNIT: each unit's 5-minute dispatch, including its initial MW, the measured output dispatch
  started from (the figure AEMO's unit SCADA table records for the interval).

This module turns one such file into provisional day files of three archive tables, with the archive
tables' own column names:

    DISPATCHPRICE        from DREGION: RRP and its parts, per region and interval
    DISPATCHREGIONSUM    from DREGION: demand and net interchange, per region and interval
    DISPATCH_UNIT_SCADA  from DUNIT: SCADAVALUE = INITIALMW, per unit and interval

named parquet/<TABLE>/version=<v>/month=<M>/day-<D>__provisional__<file>.parquet. A calendar day
takes its first four hours (00:05 to 4:00 am) from the previous trading day's file.

daily.py keeps provisional files only for days the archive doesn't have yet:
- `run` fetches the files for those days (and, when asked, a few days the archive already has, to
  compare); where the archive already has a day it compares and keeps nothing;
- `replace` is called as each archive bundle is written: the day's provisional files are compared
  with the archive's rows and removed (kept, and reported, if the archive lacks intervals they have);
- if any comparison in a run fails its tolerances, that run keeps no new provisional days.
"""
from __future__ import annotations

import csv
import glob
import os
import re
import tempfile
import time
from datetime import date, datetime, timedelta

from . import aemocsv, nemweb, schema, store

SOURCE = "daily_reports"
TAG = "provisional"
FILE = re.compile(schema.catalog()["daily_sources"][SOURCE]["pattern"], re.I)

# Each provisional table: AEMO's report it comes from, and its columns (archive names) in order.
TABLES = {
    "DISPATCHPRICE": ("DREGION", ("SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "RRP", "EEP", "ROP",
                                  "APCFLAG", "MARKETSUSPENDEDFLAG", "LASTCHANGED")),
    # INITIALSUPPLY and TOTALINTERMITTENTGENERATION make native demand, the weight of the price weighted by demand;
    # kept when the report has them (a column the report lacks is left out), else the day's weighted price waits
    # for the archive bundle.
    "DISPATCHREGIONSUM": ("DREGION", ("SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "TOTALDEMAND",
                                      "DEMANDFORECAST", "DISPATCHABLEGENERATION", "DISPATCHABLELOAD",
                                      "NETINTERCHANGE", "EXCESSGENERATION", "INITIALSUPPLY", "TOTALINTERMITTENTGENERATION",
                                      "LASTCHANGED")),
    "DISPATCH_UNIT_SCADA": ("DUNIT", ("SETTLEMENTDATE", "DUID", "SCADAVALUE", "LASTCHANGED")),
}
FROM_COLUMN = {"DISPATCH_UNIT_SCADA": {"SCADAVALUE": "INITIALMW"}}
NEEDED = {"DREGION": ("SETTLEMENTDATE", "REGIONID", "INTERVENTION", "RRP", "TOTALDEMAND", "NETINTERCHANGE"),
          "DUNIT": ("SETTLEMENTDATE", "DUID", "INTERVENTION", "INITIALMW")}

# Tolerances against the archive's rows for the same intervals. Price, demand and net interchange come
# from the same dispatch run, so they should match to the cent and the hundredth of a MW. Unit output
# is compared as totals: the share of the archive's output from units the report doesn't carry, the
# output of units only the report carries (as a share of the archive's), and the difference over the
# units both carry.
PRICE_TOL = 0.005          # $/MWh
REGION_TOL = 0.05          # MW
UNITS_MISSING_SHARE = 0.03
UNITS_REL_DIFF = 0.02


def is_provisional(path: str) -> bool:
    return f"__{TAG}__" in os.path.basename(path)


def source_id(file_name: str) -> str:
    return f"{TAG}__" + re.sub(r"[^A-Za-z0-9_]", "", os.path.splitext(file_name)[0])[-60:]


def latest_version(table: str) -> int:
    return max(int(k.split("/v")[1]) for k in schema.schemas() if k.split("/v")[0] == table)


def day_files(store_dir: str, table: str, day: str, provisional: bool) -> list[str]:
    files = glob.glob(os.path.join(store.parquet_root(store_dir), table, "version=*", f"month={day[:7]}", f"day-{day}__*.parquet"))
    return sorted(f for f in files if is_provisional(f) == provisional)


def provisional_days(store_dir: str) -> dict[str, set[str]]:
    """{table: days} with provisional files in the store."""
    out = {}
    for table in TABLES:
        files = glob.glob(os.path.join(store.parquet_root(store_dir), table, "version=*", "month=*", f"day-*__{TAG}__*.parquet"))
        out[table] = {os.path.basename(f)[4:14] for f in files}
    return out


def archive_last_day(store_dir: str) -> date | None:
    """The newest day the archive (anything but provisional files) has for all three tables."""
    lasts = []
    for table in TABLES:
        days = [os.path.basename(f)[4:14] for f in store.table_files(store_dir, table, kind="day") if not is_provisional(f)]
        months = [os.path.relpath(f, store_dir).split("month=")[1][:7] for f in store.table_files(store_dir, table, kind="month")]
        last = max(days) if days else None
        if months:
            m = max(months)
            y, mo = int(m[:4]), int(m[5:7])
            month_end = (date(y + (mo == 12), mo % 12 + 1, 1) - timedelta(days=1)).isoformat()
            last = max(last or "", month_end)
        if not last:
            return None
        lasts.append(last)
    return date.fromisoformat(min(lasts))


def convert(file_name: str, data: bytes, tmp: str) -> tuple[dict[str, tuple[str, list[str]]], list[str]]:
    """{table: (csv path, columns)} for the provisional tables in one daily report, and any surprises."""
    parts = aemocsv.split([(file_name, data)], os.path.join(tmp, "split"), want={(r, "NULL") for r in NEEDED})
    newest: dict[str, aemocsv.TablePart] = {}
    for (report, _sub, version, _cols), part in parts.items():
        if report not in newest or version > newest[report].version:
            newest[report] = part
    surprises, ok = [], set()
    for report, need in NEEDED.items():
        part = newest.get(report)
        if part is None:
            surprises.append(f"{file_name}: no {report} table")
            continue
        missing = [c for c in need if c not in part.columns]
        if missing:
            surprises.append(f"{file_name}: {report} v{part.version} lacks {missing}")
            continue
        ok.add(report)
    out = {}
    for table, (report, columns) in TABLES.items():
        if report not in ok:
            continue
        part = newest[report]
        idx = {c: i for i, c in enumerate(part.columns)}
        keep = [(c, FROM_COLUMN.get(table, {}).get(c, c)) for c in columns]
        # LASTCHANGED always goes in (empty if the report lacks it): readers order the archive's rows by it.
        keep = [(c, s) for c, s in keep if s in idx or c == "LASTCHANGED"]
        path = os.path.join(tmp, f"{table}.csv")
        with open(part.path, encoding="latin-1", newline="") as fi, open(path, "w", encoding="latin-1", newline="") as fo:
            reader = csv.reader(fi)
            next(reader)
            rows = reader
            if table == "DISPATCH_UNIT_SCADA":
                # One row per unit and interval: a unit's measured output is the same in both runs of
                # an intervention interval; the pricing run's row (INTERVENTION 0) is kept.
                best: dict[tuple[str, str], list[str]] = {}
                for row in reader:
                    k = (row[idx["SETTLEMENTDATE"]], row[idx["DUID"]])
                    if k not in best or row[idx["INTERVENTION"]].strip() == "0":
                        best[k] = row
                rows = best.values()
            w = csv.writer(fo, lineterminator="\n")
            w.writerow([c for c, _ in keep])
            for row in rows:
                w.writerow([row[idx[s]] if s in idx else "" for _, s in keep])
        out[table] = (path, [c for c, _ in keep])
    return out, surprises


def _real(store_dir: str, files: list[str]) -> bool:
    """Make sure each file is a real copy (a placeholder is fetched from the bucket when the job has it)."""
    for f in files:
        if os.path.getsize(f) == 0:
            if store.FETCH is None:
                return False
            store.FETCH(os.path.relpath(f, store_dir).replace(os.sep, "/"), f)
    return True


def compare(store_dir: str, table: str, day: str, early: list[str], archive: list[str]) -> dict:
    """The early rows of one table-day against the archive's, over the intervals both have.
    Returns counts and differences only (never AEMO's figures), the intervals only the early files
    have, and the problems found."""
    import duckdb

    out: dict = {"table": table, "day": day}
    if not archive or not _real(store_dir, early + archive):
        out["compared"] = False
        return out
    con = duckdb.connect()
    rd = lambda fs: f"read_parquet([{', '.join(schema.quote(f) for f in fs)}], union_by_name=true)"  # noqa: E731
    on_day = f"CAST(SETTLEMENTDATE - INTERVAL 1 MINUTE AS DATE) = DATE '{day}'"
    have = lambda fs: {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {rd(fs)}").fetchall()}  # noqa: E731
    latest = lambda fs: "ORDER BY LASTCHANGED DESC" if "LASTCHANGED" in have(fs) else ""  # noqa: E731
    problems = []
    if table == "DISPATCH_UNIT_SCADA":
        con.execute(f"CREATE TEMP TABLE p AS SELECT SETTLEMENTDATE t, DUID d, SCADAVALUE v FROM {rd(early)} WHERE {on_day}")
        con.execute(f"""CREATE TEMP TABLE a AS SELECT SETTLEMENTDATE t, DUID d, SCADAVALUE v FROM {rd(archive)} WHERE {on_day}
                        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {latest(archive)}) = 1""")
        con.execute("CREATE TEMP TABLE common AS SELECT DISTINCT t FROM p INTERSECT SELECT DISTINCT t FROM a")
        r = con.execute("""
          WITH j AS (SELECT t, d, a.v AS av, p.v AS pv FROM a FULL JOIN p USING (t, d) WHERE t IN (SELECT t FROM common))
          SELECT (SELECT count(*) FROM common),
                 (SELECT count(DISTINCT t) FROM p WHERE t NOT IN (SELECT t FROM a)),
                 count(*) FILTER (WHERE av IS NOT NULL AND pv IS NOT NULL),
                 count(DISTINCT d) FILTER (WHERE pv IS NULL), count(DISTINCT d) FILTER (WHERE av IS NULL),
                 sum(greatest(av, 0)) FILTER (WHERE pv IS NULL) / nullif(sum(greatest(av, 0)), 0),
                 sum(abs(pv - av)) FILTER (WHERE av IS NOT NULL AND pv IS NOT NULL)
                   / nullif(sum(abs(av)) FILTER (WHERE av IS NOT NULL AND pv IS NOT NULL), 0),
                 sum(greatest(pv, 0)) FILTER (WHERE av IS NULL) / nullif(sum(greatest(av, 0)), 0)
          FROM j""").fetchone()
        out.update(compared=True, intervals=r[0], early_only_intervals=r[1], unit_rows_matched=r[2],
                   archive_only_units=r[3], early_only_units=r[4],
                   missing_output_share=round(r[5] or 0.0, 5), matched_abs_diff_share=round(r[6] or 0.0, 5),
                   extra_output_share=round(r[7] or 0.0, 5))
        # The same measure with the archive's interval one step either side: shows the two line up.
        for name, shift in (("abs_diff_share_archive_5min_earlier", "-"), ("abs_diff_share_archive_5min_later", "+")):
            s = con.execute(f"""SELECT sum(abs(p.v - a.v)) / nullif(sum(abs(a.v)), 0) FROM p
                                JOIN a ON a.d = p.d AND a.t = p.t {shift} INTERVAL 5 MINUTE""").fetchone()[0]
            out[name] = round(s, 5) if s is not None else None
        if out["missing_output_share"] > UNITS_MISSING_SHARE:
            problems.append(f"units the report lacks made {out['missing_output_share']:.1%} of the archive's output")
        if out["extra_output_share"] > UNITS_MISSING_SHARE:
            problems.append(f"units the archive lacks would add {out['extra_output_share']:.1%} to its output")
        if out["matched_abs_diff_share"] > UNITS_REL_DIFF:
            problems.append(f"unit output differs from the archive's by {out['matched_abs_diff_share']:.1%}")
    else:
        both = have(early) & have(archive)
        cols = [c for c in (["RRP"] if table == "DISPATCHPRICE" else ["TOTALDEMAND", "NETINTERCHANGE"]) if c in both]
        tol = PRICE_TOL if table == "DISPATCHPRICE" else REGION_TOL
        sel = ", ".join(cols)
        con.execute(f"CREATE TEMP TABLE p AS SELECT SETTLEMENTDATE t, REGIONID r, INTERVENTION i, {sel} FROM {rd(early)} WHERE {on_day}")
        con.execute(f"""CREATE TEMP TABLE a AS SELECT SETTLEMENTDATE t, REGIONID r, INTERVENTION i, {sel} FROM {rd(archive)} WHERE {on_day}
                        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID, INTERVENTION {latest(archive)}) = 1""")
        diffs = ", ".join(f"max(abs(p.{c} - a.{c}))" for c in cols)
        over = " OR ".join(f"abs(p.{c} - a.{c}) > {tol}" for c in cols)
        r = con.execute(f"""SELECT count(*), {diffs}, count(*) FILTER (WHERE {over}) FROM p JOIN a USING (t, r, i)""").fetchone()
        only_early = con.execute("SELECT count(*) FROM (SELECT DISTINCT t, r FROM p EXCEPT SELECT DISTINCT t, r FROM a)").fetchone()[0]
        only_archive = con.execute("""SELECT count(*) FROM (SELECT DISTINCT t, r FROM a WHERE t IN (SELECT t FROM p)
                                      EXCEPT SELECT DISTINCT t, r FROM p)""").fetchone()[0]
        out.update(compared=True, rows_matched=r[0], early_only_intervals=only_early, archive_only_rows=only_archive,
                   max_diff={c: round(v or 0.0, 6) for c, v in zip(cols, r[1:1 + len(cols)])}, rows_over_tolerance=r[-1])
        if r[-1]:
            problems.append(f"{r[-1]} region-intervals differ from the archive by more than {tol}")
        if only_archive:
            problems.append(f"{only_archive} region-intervals in the archive are missing from the report")
    con.close()
    out["problems"] = problems
    return out


def _section(record: dict) -> dict:
    return record.setdefault("provisional", {"fetched": [], "kept": {}, "compared": [], "replaced": [],
                                             "kept_beside_archive": [], "problems": [], "held": None})


def _problems(record: dict, result: dict) -> None:
    for p in result.get("problems", []):
        msg = f"early figures, {result['table']} {result['day']}: {p}"
        _section(record)["problems"].append(msg)
        record["surprises"].append(msg)


def replace(store_dir: str, table: str, day: str, record: dict) -> None:
    """After an archive file for `table` and `day` is written: compare the day's provisional files with
    the archive's and remove them, unless they hold intervals the archive lacks."""
    if table not in TABLES:
        return
    early = day_files(store_dir, table, day, provisional=True)
    if not early:
        return
    sec = _section(record)
    result = compare(store_dir, table, day, early, day_files(store_dir, table, day, provisional=False))
    sec["compared"].append(result)
    _problems(record, result)
    if result.get("compared") and result.get("early_only_intervals", 0) == 0:
        for f in early:
            os.remove(f)
        sec["replaced"].append({"table": table, "day": day, "files": len(early)})
    else:
        sec["kept_beside_archive"].append({"table": table, "day": day, "why": "the archive lacks intervals these have"
                                           if result.get("compared") else "could not read the files to compare"})


def run(args, fetch, record: dict, started: float, today: date | None = None) -> int:
    """Fetch the daily reports for days the archive doesn't have (and `args.provisional_overlap` trading
    days before, to compare), write them as provisional day files, compare where the archive has the
    day, and keep the rest unless a comparison failed. Returns 0, or 3 if NEMWEB refused."""
    sec = _section(record)
    overlap = getattr(args, "provisional_overlap", 0)
    test = getattr(args, "provisional_test", False)
    today = today or store.today_market()
    last = archive_last_day(args.store)
    first = (last if last else today - timedelta(days=2)) - timedelta(days=overlap)
    first = max(first, today - timedelta(days=7))
    sec["from"] = first.isoformat()
    sec["archive_through"] = last.isoformat() if last else None
    done = {m.get("file") for m in store.manifest(args.store) if m.get("source") == SOURCE}
    try:
        listing = nemweb.list_folder(nemweb.HOST + schema.catalog()["daily_sources"][SOURCE]["folder"], fetch)
    except nemweb.Refused as e:
        record["refused"] = {"url": e.url, "code": e.code}
        return 3
    except Exception as e:  # noqa: BLE001 - the folder didn't answer: the archive days stand, try again next run
        sec.setdefault("errors", []).append(f"listing: {str(e)[:160]}")
        return 0
    todo = []
    for f in listing:
        m = FILE.match(f.name)
        if not m or f.size is None:
            continue
        day = datetime.strptime(m.group("day"), "%Y%m%d").date()
        if day >= first and (test or f.name not in done):
            todo.append((day, f))
    todo.sort(key=lambda x: (x[0], x[1].name))
    # A test run writes to a scratch store, so it never touches the early files a real run kept.
    scratch = tempfile.TemporaryDirectory() if test else None
    target = scratch.name if scratch else args.store
    try:
        return _fetch_and_keep(args, fetch, record, started, todo, target, test)
    finally:
        if scratch:
            scratch.cleanup()


def _fetch_and_keep(args, fetch, record: dict, started: float, todo: list, target: str, test: bool) -> int:
    sec = _section(record)
    written: list[tuple[str, str, str]] = []  # table, day, path
    for day, f in todo:
        if time.monotonic() - started > args.budget_seconds:
            record["budget_reached"] = True
            break
        try:
            data = fetch(f.url)
        except nemweb.Refused as e:
            record["refused"] = {"url": e.url, "code": e.code}
            return 3
        except Exception as e:  # noqa: BLE001 - a 404 or network failure: try again next run
            sec.setdefault("errors", []).append(f"{f.name}: {str(e)[:160]}")
            continue
        sec["fetched"].append({"file": f.name, "trading_day": day.isoformat(), "bytes": len(data)})
        with tempfile.TemporaryDirectory() as tmp:
            tables, surprises = convert(f.name, data, tmp)
            record["surprises"] += surprises
            for table, (path, columns) in tables.items():
                out = store.write_table(target, table, latest_version(table), path, columns, mode="daily",
                                        source_id=source_id(f.name))
                record["surprises"] += out["surprises"]
                for rel in out["files"]:
                    written.append((table, os.path.basename(rel)[4:14], os.path.join(target, rel)))
        if not test:
            store.add_manifest(args.store, {"source": SOURCE, "file": f.name, "url": f.url, "day": day.isoformat(),
                                            "bytes": len(data), "listed_at": f.when.isoformat(), "mode": TAG})
    # Days the archive has: compare, keep nothing. Closed months: keep nothing.
    new: dict[tuple[str, str], list[str]] = {}
    for table, day, path in written:
        new.setdefault((table, day), []).append(path)
    keep: dict[tuple[str, str], list[str]] = {}
    for (table, day), paths in sorted(new.items()):
        archive = day_files(args.store, table, day, provisional=False)
        if store.month_closed(args.store, table, day[:7]) or archive:
            if archive:
                result = compare(args.store, table, day, paths, archive)
                result["kept"] = False
                sec["compared"].append(result)
                _problems(record, result)
            for p in paths:
                os.remove(p)
        else:
            keep[(table, day)] = paths
    if test:
        sec["held"] = "a test run keeps nothing"
    elif sec["problems"]:
        sec["held"] = "a comparison with the archive failed, so no new early days are kept"
    # What would be (or is) kept: per table-day, intervals and units over all its early files (a day's
    # first four hours came from the previous morning's report).
    import duckdb
    con = duckdb.connect()
    for (table, day), paths in sorted(keep.items()):
        every = sorted(set(paths) | set(day_files(target, table, day, provisional=True)))
        if not _real(target, every):
            every = paths
        files = ", ".join(schema.quote(p) for p in every)
        per = "REGIONID || '|' || " if table != "DISPATCH_UNIT_SCADA" else ""
        n_int, n_times, n_keys, n_units, fewest = con.execute(f"""
            WITH x AS (SELECT * FROM read_parquet([{files}], union_by_name=true))
            SELECT count(DISTINCT {per}CAST(SETTLEMENTDATE AS VARCHAR)), count(DISTINCT SETTLEMENTDATE),
                   {"count(DISTINCT REGIONID)" if per else "1"},
                   {"count(DISTINCT DUID)" if not per else "NULL"},
                   {"(SELECT min(n) FROM (SELECT count(DISTINCT DUID) n FROM x GROUP BY SETTLEMENTDATE))" if not per else "NULL"}
            FROM x""").fetchone()
        sec["kept"].setdefault(day, {})[table] = {
            "intervals": n_int, "complete": n_times == 288 and n_int == 288 * n_keys,
            **({"units": n_units, "fewest_units_in_an_interval": fewest} if not per else {})}
        if sec["held"]:
            for p in paths:
                os.remove(p)
    con.close()
    return 0
