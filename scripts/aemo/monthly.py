"""The monthly update: build a month from AEMO's monthly archive (MMSDM) and swap it in.

For each table kept: find the month's file(s) in the archive (per-table files from January 2015,
with the August 2024 renaming and numbered parts; before 2015, the table's file is read out of the
whole month's zip with partial downloads), convert it in a staging folder, compare it day by day
with the daily files already stored, and if the archive has at least every interval the daily
files had, replace the daily files with the one monthly file. AEMO's archive is the corrected
record, so its values win; differences in rows and totals are logged. If the archive has fewer
intervals than the daily files on any day, nothing is replaced and the run fails for a chat to look.
Standing tables (registration and the like) are stored as that month's snapshot.

Exit codes as daily.py: 0 good, 2 a check or comparison failed or a schema surprise, 3 refused, 1 other.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import date, timedelta

from . import aemocsv, checks, nemweb, schema, store


def tables_for_month(month: str, only: list[str] | None = None) -> list[str]:
    out = []
    for name, t in schema.catalog()["tables"].items():
        if only and name not in only:
            continue
        if t.get("derived"):  # built here from other tables (BIDREVISIONS), never fetched
            continue
        if t.get("from") and month < t["from"]:
            continue
        if t.get("until") and month > t["until"]:
            continue
        out.append(name)
    return out


def find_sources(month: str, tables: list[str], fetch, fetch_range=None) -> dict[str, list[dict]]:
    """For each table, the archive file(s) holding it: {'url', 'size', 'name'} or a whole-month member."""
    cat = schema.catalog()["mmsdm"]
    y, m = int(month[:4]), int(month[5:7])
    found: dict[str, list[dict]] = {t: [] for t in tables}
    if month >= cat["per_table_from"]:
        folder = nemweb.mmsdm_month_url(cat["base"], y, m)
        for f in nemweb.list_folder(folder, fetch):
            tp = nemweb.mmsdm_table_of(f.name)
            if f.size is not None and tp and tp[0] in found:
                found[tp[0]].append({"name": f.name, "url": f.url, "size": f.size, "part": tp[1]})
    else:
        year_folder = f"{cat['base']}{y}/"
        whole = next((f for f in nemweb.list_folder(year_folder, fetch) if f.name.upper() == f"MMSDM_{y}_{m:02d}.ZIP"), None)
        if whole is not None:
            names = nemweb.remote_zip_names(whole.url, whole.size, fetch_range)
            for t in tables:
                suffix = f"/PUBLIC_DVD_{t}_{y}{m:02d}010000.zip"
                if any(n.upper().endswith(suffix.upper()) for n in names):
                    found[t].append({"name": f"{whole.name}:{t}", "url": whole.url, "size": whole.size, "member_table": t,
                                     "member_suffix": suffix})
    for t in found:
        found[t].sort(key=lambda s: s.get("part", 0))
    return found


def fetch_source(src: dict, tmp: str, fetch, fetch_range=None) -> tuple[str, object, int, str]:
    """Download one archive source; returns (name, file object or bytes, bytes, sha256)."""
    if "member_suffix" in src:
        name, data = nemweb.read_remote_member(src["url"], src["size"], src["member_suffix"], fetch_range)
        return os.path.basename(name), data, len(data), hashlib.sha256(data).hexdigest()
    if hasattr(fetch, "local_path"):  # a handed-off file already on disk (handoff.HandoffFetch)
        path = fetch.local_path(src["url"])
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return src["name"], open(path, "rb"), os.path.getsize(path), h.hexdigest()
    if fetch is nemweb.get:
        path = os.path.join(tmp, re.sub(r"[^A-Za-z0-9_.]", "_", src["name"]))
        nemweb.download(nemweb.quote_path(src["url"]), path)
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return src["name"], open(path, "rb"), os.path.getsize(path), h.hexdigest()
    data = fetch(src["url"])
    return src["name"], data, len(data), hashlib.sha256(data).hexdigest()


def compare(daily: dict[str, dict], archive: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """Blocking problems (archive has less than the daily files) and informational differences."""
    blocking, notes = [], []
    for day, d in sorted(daily.items()):
        a = archive.get(day)
        if a is None or not a.get("rows"):
            blocking.append({"day": day, "detail": f"daily files have {d.get('rows')} rows, the archive none"})
            continue
        if "intervals" in d and "intervals" in a and a["intervals"] < d["intervals"]:
            blocking.append({"day": day, "detail": f"archive {a['intervals']} intervals, daily files {d['intervals']}"})
        if a.get("rows") != d.get("rows") or (d.get("total") is not None and a.get("total") is not None and
                                                abs(a["total"] - d["total"]) > 1e-6 * max(1.0, abs(d["total"]))):
            notes.append({"day": day, "rows": [d.get("rows"), a.get("rows")], "total": [d.get("total"), a.get("total")]})
    return blocking, notes


def run(args, fetch=nemweb.get, fetch_range=None) -> int:
    started = time.monotonic()
    nemweb._REMOTE_ZIPS.clear()
    month = args.month
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise SystemExit("--month: YYYY-MM")
    record = {"kind": "aemo-monthly", "month": month, "tables": {}, "problems": [], "surprises": [], "refused": None,
              "environment": schema.environment_note()}
    if hasattr(fetch, "manifest"):  # files fetched elsewhere and handed over through the bucket
        record["from_handoff"] = {"files": len(fetch.manifest.get("files", [])), "written": fetch.manifest.get("written")}
    code = 0
    tables = tables_for_month(month, args.tables.split(",") if args.tables else None)
    gaps = checks.known_gaps()
    history = getattr(args, "history", False)
    pause = float(getattr(args, "pause_seconds", 0) or 0)
    fetched_any = False
    if getattr(args, "skip_if_stored", False):
        stored = [t for t in tables if (store.month_closed(args.store, t, month) if schema.catalog()["tables"][t]["kind"] == "interval"
                                        else bool(glob.glob(os.path.join(store.parquet_root(args.store), t, "version=*", f"snapshot={month}", "*.parquet"))))]
        if stored and len(stored) < len(tables):
            # Fetch only what the month lacks, never the whole month again (gentle on AEMO).
            tables = [t for t in tables if t not in stored]
            record["filled_only"] = tables
        if stored and not [t for t in tables if t not in stored and (t, month) not in gaps]:
            record.update(exit_code=0, seconds=0.0, summary=f"{month}: already stored", skipped=True)
            if args.record:
                os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
                with open(args.record, "w") as fh:
                    json.dump(record, fh, indent=1, default=str)
            print(record["summary"])
            return 0
    try:
        sources = find_sources(month, tables, fetch, fetch_range)
    except nemweb.Refused as e:
        record["refused"] = {"url": e.url, "code": e.code}
        sources, code = {}, 3
    for table in tables if code != 3 else []:
        kind = schema.catalog()["tables"][table]["kind"]
        info = {"files": [], "rows": 0, "replaced_daily_files": 0, "differences": []}
        record["tables"][table] = info
        srcs = sources.get(table, [])
        if not srcs:
            if (table, month) not in gaps:
                record["problems"].append({"table": table, "day": month, "kind": "not in archive",
                                           "detail": "no file for this table in AEMO's monthly archive"})
            continue
        with tempfile.TemporaryDirectory() as tmp:
            staging = os.path.join(tmp, "store")
            loaded = []
            try:
                for src in srcs:
                    if fetched_any and pause:
                        time.sleep(pause)  # a short pause between files
                    loaded.append(fetch_source(src, tmp, fetch, fetch_range))
                    fetched_any = True
            except nemweb.Refused as e:
                record["refused"] = {"url": e.url, "code": e.code}
                code = 3
                break
            except FileNotFoundError as e:  # listed, then not there (moved or deleted between listing and download)
                record["problems"].append({"table": table, "day": month, "kind": "not in archive", "detail": str(e)[:200]})
                continue
            parts = aemocsv.split([(n, d) for n, d, _, _ in loaded], os.path.join(tmp, "split"),
                                  want={tuple(schema.catalog()["tables"][table]["irow"])})
            for n, d, size, sha in loaded:
                info["files"].append({"name": n, "bytes": size, "sha256": sha})
                if hasattr(d, "close"):
                    d.close()
            source_id = f"MMSDM_{month.replace('-', '_')}"
            outs = []
            for (_r, _s, version, _c), part in sorted(parts.items()):
                out = store.write_table(staging, table, version, part.path, part.columns,
                                        mode="standing" if kind == "standing" else "monthly",
                                        source_id=f"{source_id}_{len(outs)}", month=month)
                outs.append(out)
                nv = out.get("new_version")
                if history and nv:  # an old version, columns new to us included: recorded, added to schemas.json after the load
                    out["surprises"] = [x for x in out["surprises"] if not x.startswith(f"{table} version {nv['version']} is not in schemas.json")]
                record["surprises"] += out["surprises"]
                if nv:
                    if not any(v["table"] == nv["table"] and v["version"] == nv["version"] for v in record.setdefault("new_versions", [])):
                        record["new_versions"].append(nv)
                    if not history and not nv.get("inferred"):  # in the monthly update a version we haven't listed is news
                        record["surprises"].append(f"{table} version {nv['version']} is not in schemas.json (columns known from other versions)")
                info["rows"] += out["rows"]
                if out.get("outside_month"):
                    info["outside_month"] = info.get("outside_month", 0) + out["outside_month"]
            if kind == "interval":
                archive_stats = store.stored_day_stats(staging, table, month)
                daily_stats = {k: v for k, v in store.stored_day_stats(args.store, table, month).items()}
                blocking, notes = compare(daily_stats, archive_stats)
                info["differences"] = notes[:31]
                if blocking:
                    for b in blocking:
                        record["problems"].append({"table": table, "kind": "archive has less", **b})
                    continue
                info["replaced_daily_files"] = store.drop_daily(args.store, table, month)
            for out in outs:
                for rel in out["files"]:
                    dest = os.path.join(args.store, rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.move(os.path.join(staging, rel), dest)
            store.add_manifest(args.store, {"source": "mmsdm", "file": f"{month}:{table}", "month": month, "mode": kind,
                                            "files": info["files"], "rows": info["rows"]})
        if code == 3:
            break
    # Coverage of the whole month after the swap.
    store.refresh_coverage(args.store)
    if code != 3:
        start = date.fromisoformat(month + "-01")
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        # Tables the archive doesn't have this month already have their problem: don't add a missing day for each.
        absent = {p["table"] for p in record["problems"] if p["kind"] == "not in archive"}
        problems, summary = checks.check_store(args.store, [t for t in tables if t in record["tables"] and t not in absent], start, end)
        record["problems"] += problems
        record["checks"] = summary
    if code == 0 and (record["problems"] or record["surprises"]):
        code = 2
    record["exit_code"] = code
    record["seconds"] = round(time.monotonic() - started, 1)
    record["summary"] = (f"NEMWEB refused a download (HTTP {record['refused']['code']}); stopped" if record["refused"] else
                         f"{month}: {sum(1 for t in record['tables'].values() if t['files'])} tables from the archive, "
                         f"{sum(t['replaced_daily_files'] for t in record['tables'].values())} daily files replaced"
                         + (f"; {len(record['problems'])} problems" if record["problems"] else "")
                         + (f"; {len(record['surprises'])} schema surprises" if record["surprises"] else ""))
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w") as fh:
            json.dump(record, fh, indent=1, default=str)
    print(record["summary"])
    return code


def latest_month(fetch=nemweb.get) -> str:
    """The newest month AEMO's archive has published."""
    base = schema.catalog()["mmsdm"]["base"]
    years = sorted(f.name for f in nemweb.list_folder(base, fetch) if f.size is None and f.name.isdigit())
    for y in reversed(years):
        months = sorted(f.name for f in nemweb.list_folder(f"{base}{y}/", fetch)
                        if f.size is None and re.fullmatch(r"MMSDM_\d{4}_\d{2}", f.name))
        if months:
            return months[-1][6:].replace("_", "-")
    raise RuntimeError("no months in the archive")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--store", required=True)
    p.add_argument("--month", default="", help="YYYY-MM (default: the newest month in AEMO's archive)")
    p.add_argument("--tables", default="", help="comma-separated tables (default all)")
    p.add_argument("--record", default="")
    p.add_argument("--history", action="store_true",
                   help="backfill: table versions older than schemas.json are expected (recorded, not surprises)")
    p.add_argument("--skip-if-stored", action="store_true", help="do nothing if every table of the month is already stored")
    p.add_argument("--pause-seconds", type=float, default=0.0, help="wait this long between archive files")
    p.add_argument("--from-handoff", default="",
                   help="read the month's archive files from this local copy of its hand-off folder, not NEMWEB")
    p.add_argument("--recent", type=int, default=0,
                   help="the daily job's step: the newest N months in AEMO's archive, each skipped if already stored")
    a = p.parse_args(argv)
    if a.recent:
        newest = latest_month()
        y, m = int(newest[:4]), int(newest[5:7])
        months = []
        for _ in range(a.recent):
            months.append(f"{y}-{m:02d}")
            y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        codes, base = [], a.record
        for month in reversed(months):
            a.month, a.skip_if_stored = month, True
            a.record = base.replace(".json", f"-{month}.json") if base else ""
            codes.append(run(a))
        return max(codes)
    if a.from_handoff:
        from . import handoff
        if not a.month:
            raise SystemExit("--from-handoff needs --month")
        return run(a, fetch=handoff.HandoffFetch(a.from_handoff, schema.catalog(), a.month))
    if not a.month:
        a.month = latest_month()
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
