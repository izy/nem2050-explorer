"""The network and system limits that were binding in each 5-minute interval, with AEMO's own words for each.

AEMO's dispatch runs with constraint equations: limits on lines, interconnectors, groups of units and frequency
services. DISPATCHCONSTRAINT gives, for each interval, each constraint's limit (RHS), what was dispatched against it
(LHS, in the newer tables), its marginal value (how much the cost of dispatch would change with one more MW of the limit,
$/MWh; not zero only when it is binding) and by how much it was violated. The store keeps the binding or violated rows
only. GENCONDATA holds each constraint's description, the kind of limit and AEMO's reason for it, by version.

  constraints/<YYYY-MM-DD>.json   one market day (midnight to midnight, NEM time)
    constraints: [[id, description, limit type, reason], ...]
    intervals:   288 lists of [index in constraints, marginal value, limit, dispatched, violated by], for each binding or
                 violated constraint, the largest marginal value first. The last is left out where nothing was violated, and
                 dispatched too where AEMO's records don't have it

  constraints/words.json          each constraint that has bound in the months built so far: [description, limit type, reason], for
                                  the ones the data site's collectors read minutes after each interval (nemdata/src/recent.js)
                                  and for later builds; not_found: the ones no table held describes, as of the newest table

Each month's GENCONDATA has only the constraints added or changed that month, so a constraint's words can be in any earlier
month's: they are looked for newest first, once, and kept in words.json.

Rows are from AEMO's pricing run (INTERVENTION 0). A description is the constraint's version in force in that interval, else
its latest version held.

    rec = run(read_bucket, site_bucket, store_dir, out_dir, months)   # months None: every month on hand
"""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import build

TABLE, DEFS = "DISPATCHCONSTRAINT", "GENCONDATA"
PER_DAY = 288
SOURCE = "AEMO NEMWEB: DISPATCHCONSTRAINT, GENCONDATA"
WORDS = "This shows which limits were binding, as AEMO records them. It says nothing about why."
METHOD = ("Each constraint equation in AEMO's dispatch (its pricing run) that was binding or violated in each 5-minute interval: its "
          "marginal value ($/MWh, how much the cost of dispatch would change with one more MW of the limit), the limit and what "
          "was dispatched against it, and how far it was violated. A constraint can limit a line, an interconnector, a group of "
          "units or a frequency service. Descriptions, limit types and reasons are AEMO's own words for the version in force.")


def _parts(read_bucket, table: str, kind: str) -> dict[str, list[str]]:
    """{month: keys} of a table's month files (kind 'month=') or snapshots ('snapshot=')."""
    out: dict[str, list[str]] = defaultdict(list)
    for k, size in read_bucket.list(f"parquet/{table}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith(kind) and k.endswith(".parquet") and size:
            out[p[3].removeprefix(kind)[:7]].append(k)
    return dict(sorted(out.items()))


def _load_defs(con, read_bucket, root: str, keys: list[str]) -> None:
    """Add a snapshot's constraint descriptions to defs (what is there already stays)."""
    folder = os.path.join(root, "parquet", DEFS)
    shutil.rmtree(folder, ignore_errors=True)
    for k in keys:
        read_bucket.download(k, os.path.join(root, *k.split("/")))
    src = f"read_parquet('{folder}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
    txt = lambda c: f"nullif(trim(regexp_replace(CAST({c} AS VARCHAR), '\\s+', ' ', 'g')), '')" if c in cols else "NULL"  # noqa: E731
    con.execute(f"""INSERT INTO defs SELECT * FROM (
        SELECT trim(GENCONID) AS id, CAST(EFFECTIVEDATE AS TIMESTAMP) AS eff, CAST(VERSIONNO AS BIGINT) AS ver,
               {txt('DESCRIPTION')} AS description, {txt('LIMITTYPE')} AS limit_type, {txt('REASON')} AS reason
        FROM {src} QUALIFY row_number() OVER (PARTITION BY id, eff, ver) = 1) n
        WHERE NOT EXISTS (SELECT 1 FROM defs d WHERE d.id = n.id AND d.eff = n.eff AND d.ver = n.ver)""")
    shutil.rmtree(folder, ignore_errors=True)


def month_rows(con, root: str) -> None:
    """rows: the month's binding or violated constraints, one per interval and constraint."""
    src = f"read_parquet('{root}/parquet/{TABLE}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    cols = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()}
    opt = lambda c, t: f"CAST({c} AS {t})" if c in cols else f"NULL::{t}"  # noqa: E731
    con.execute(f"""CREATE OR REPLACE TABLE rows AS
        SELECT SETTLEMENTDATE AS t, trim(CONSTRAINTID) AS id, CAST(MARGINALVALUE AS DOUBLE) AS mv, CAST(RHS AS DOUBLE) AS rhs,
               {opt('LHS', 'DOUBLE')} AS lhs, coalesce(CAST(VIOLATIONDEGREE AS DOUBLE), 0) AS vio,
               {opt('GENCONID_EFFECTIVEDATE', 'TIMESTAMP')} AS eff, {opt('GENCONID_VERSIONNO', 'BIGINT')} AS ver
        FROM {src} WHERE INTERVENTION = 0 AND (MARGINALVALUE <> 0 OR VIOLATIONDEGREE <> 0)
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, CONSTRAINTID {build.newest(root, TABLE)}) = 1""")


def day_docs(con) -> dict[date, dict]:
    """{day: {constraints, intervals}} from rows and defs."""
    got = con.execute("""
        WITH v AS (SELECT DISTINCT id, eff, ver FROM rows),
        held AS (SELECT id, arg_max(description, (eff, ver)) AS description, arg_max(limit_type, (eff, ver)) AS limit_type,
                        arg_max(reason, (eff, ver)) AS reason FROM defs GROUP BY id),
        latest AS (FROM held UNION ALL SELECT * FROM known k WHERE NOT EXISTS (SELECT 1 FROM held h WHERE h.id = k.id)),
        w AS (SELECT v.*, CASE WHEN d.id IS NOT NULL THEN d.description ELSE l.description END AS description,
                     CASE WHEN d.id IS NOT NULL THEN d.limit_type ELSE l.limit_type END AS limit_type,
                     CASE WHEN d.id IS NOT NULL THEN d.reason ELSE l.reason END AS reason
              FROM v LEFT JOIN defs d ON d.id = v.id AND d.eff = v.eff AND d.ver = v.ver LEFT JOIN latest l ON l.id = v.id)
        SELECT CAST(r.t - INTERVAL 5 MINUTE AS DATE) AS day, r.t, r.id, r.mv, r.rhs, r.lhs, r.vio, w.description, w.limit_type, w.reason
        FROM rows r JOIN w ON w.id = r.id AND w.eff IS NOT DISTINCT FROM r.eff AND w.ver IS NOT DISTINCT FROM r.ver
        ORDER BY day, r.t, abs(r.mv) DESC, r.id""").fetchall()
    r2 = lambda v: None if v is None else round(v, 2)  # noqa: E731
    out: dict[date, dict] = {}
    index: dict[date, dict] = defaultdict(dict)
    for day, t, cid, mv, rhs, lhs, vio, *words in got:
        d = out.setdefault(day, {"constraints": [], "intervals": [[] for _ in range(PER_DAY)]})
        key = (cid, *words)
        if key not in index[day]:
            index[day][key] = len(d["constraints"])
            d["constraints"].append([cid, *words])
        row = [index[day][key], r2(mv), r2(rhs), r2(lhs), r2(vio)]
        if not row[4]:
            row.pop()
            if row[3] is None:
                row.pop()
        i = round((t - datetime.combine(day, datetime.min.time())).total_seconds() / 300) - 1
        d["intervals"][i].append(row)
    return out


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, months: list[str] | None = None, now: datetime | None = None) -> dict:
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    snaps, parts = _parts(read_bucket, DEFS, "snapshot="), _parts(read_bucket, TABLE, "month=")
    if not snaps:
        raise SystemExit(f"no {DEFS} snapshot in the bucket")
    todo = [m for m in parts if months is None or m in months]
    con = duckdb.connect()
    con.execute("CREATE TABLE defs (id VARCHAR, eff TIMESTAMP, ver BIGINT, description VARCHAR, limit_type VARCHAR, reason VARCHAR)")
    con.execute("CREATE TABLE known (id VARCHAR, description VARCHAR, limit_type VARCHAR, reason VARCHAR)")
    con.execute("CREATE TABLE none_found (id VARCHAR)")
    newest = max(snaps)
    _load_defs(con, read_bucket, root, snaps[newest])
    loaded = {newest}
    rec = {"built_at": built_at, "months": [], "files": 0, "bytes_written": 0, "largest_file": 0}
    try:
        kept = json.loads(site_bucket.get_bytes("constraints/words.json"))
    except Exception:  # noqa: BLE001 - none yet
        kept = {}
    words = kept.get("constraints", {})
    if words:
        con.executemany("INSERT INTO known VALUES (?, ?, ?, ?)", [(cid, *w) for cid, w in words.items()])
    if kept.get("newest_table") == newest and kept.get("not_found"):   # looked for in every table held already
        con.executemany("INSERT INTO none_found VALUES (?)", [(cid,) for cid in kept["not_found"]])
    foot = {"words": WORDS, "method": METHOD, "source": SOURCE, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": built_at}
    for m in todo:
        shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
        for k in parts[m]:
            read_bucket.download(k, os.path.join(root, *k.split("/")))
        month_rows(con, root)
        lacking = ("SELECT DISTINCT id FROM rows r WHERE NOT EXISTS (SELECT 1 FROM defs d WHERE d.id = r.id) "
                   "AND NOT EXISTS (SELECT 1 FROM known k WHERE k.id = r.id)")
        looking = f"SELECT count(*) FROM ({lacking}) l WHERE NOT EXISTS (SELECT 1 FROM none_found n WHERE n.id = l.id)"
        own = max((s for s in snaps if s <= m), default=min(snaps))   # the month's own table first, then newest to oldest
        for snap in [own, *sorted(snaps, reverse=True)]:
            if snap not in loaded and con.execute(looking).fetchone()[0]:
                _load_defs(con, read_bucket, root, snaps[snap])
                loaded.add(snap)
        if loaded == set(snaps):
            con.execute(f"INSERT INTO none_found SELECT id FROM ({lacking}) l WHERE NOT EXISTS (SELECT 1 FROM none_found n WHERE n.id = l.id)")
        docs = day_docs(con)
        for day, d in sorted(docs.items()):
            words.update({cid: w for cid, *w in d["constraints"] if any(w)})   # the latest day's words stand
            if day.isoformat()[:7] != m:   # the first interval of the next month's 1st belongs to that month's file
                continue
            blob = (json.dumps({"date": day.isoformat(), "time": build.TIME_NOTE, "interval_minutes": 5,
                                "units": "marginal values in $/MWh; limits, dispatched and violated in the constraint's units, usually MW", **d, **foot},
                               separators=(",", ":")) + "\n").encode()
            site_bucket.put_bytes(f"constraints/{day.isoformat()}.json", blob)
            rec["files"] += 1
            rec["bytes_written"] += len(blob)
            rec["largest_file"] = max(rec["largest_file"], len(blob))
        r = con.execute(f"""SELECT count(*), count(DISTINCT id), count(DISTINCT t), (SELECT count(*) FROM ({lacking})),
            (SELECT count(*) FROM (SELECT DISTINCT id, eff, ver FROM rows) v JOIN defs d USING (id, eff, ver)),
            (SELECT count(*) FROM (SELECT DISTINCT id, eff, ver FROM rows)) FROM rows""").fetchone()
        t = {"month": m, "rows": r[0], "constraints": r[1], "intervals": r[2], "constraints_without_words": r[3], "versions_matched": r[4], "versions": r[5], "days": len(docs)}
        rec["months"].append(t)
        print(f"  {m}: {t['rows']} binding rows, {t['constraints']} constraints ({t['constraints_without_words']} without a description; "
              f"{t['versions_matched']} of {t['versions']} versions matched), {t['days']} days", flush=True)
    not_found = sorted({r[0] for r in con.execute("SELECT id FROM none_found").fetchall()} - set(words))
    site_bucket.put_bytes("constraints/words.json", (json.dumps({"built_at": built_at, "holds": "each constraint: AEMO's description, limit type and reason", "constraints": dict(sorted(words.items())),
                                                                 "newest_table": newest, "not_found": not_found,
                                                                 "source": SOURCE, "credit": build.credit(now.year)}, separators=(",", ":")) + "\n").encode())
    rec["words"], rec["not_found"], rec["tables_read"] = len(words), len(not_found), len(loaded)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "constraints-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec
