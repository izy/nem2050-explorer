"""The limits binding in each 5-minute interval, for the months before the ones the daily build keeps (scripts/display/constraints.py).

  constraints/<YYYY-MM-DD>.json   one market day, the same file the daily build writes

The same figures and the same file, with two differences in how it is made. It never writes constraints/words.json, the words
for today's limits, which only the daily build keeps. And AEMO's words for a limit are those of the version in force on the
day: the version AEMO's dispatch record names, or where that isn't held or named, the newest one in effect by that day, or
else the first one after it: later_words names those limits. AEMO's monthly table of descriptions (GENCONDATA) has only the
ones added or changed that month, so every month's table is read first; one last changed before July 2009 is in none of them.

    run(ctx): build [from] [to]     every month from July 2009 to the last one the daily build doesn't keep, or a range (YYYY-MM)
"""
from __future__ import annotations

import os
import shutil
from datetime import datetime, timedelta, timezone

from .. import build, constraints
from .curtailed import next_month

PREFIX = ("constraints/",)
FIRST_MONTH = "2009-07"
LATER = " The limits in later_words are described in the words of the first later version on hand, as the version in force that day isn't."
NO_DISPATCHED = " AEMO's records for this day don't say what was dispatched against each limit."

# Each limit's version whose words are to be used, for the rows whose own version isn't among the descriptions held.
IN_FORCE = """CREATE OR REPLACE TABLE picked AS
SELECT a.id, a.eff, a.ver, a.day, d.eff AS eff2, d.ver AS ver2, d.eff <= coalesce(a.eff, a.day) AS in_force
FROM (SELECT DISTINCT id, eff, ver, CAST(t - INTERVAL 5 MINUTE AS DATE) AS day FROM rows r
      WHERE NOT EXISTS (SELECT 1 FROM defs d WHERE d.id = r.id AND d.eff = r.eff AND d.ver = r.ver)) a
JOIN defs d ON d.id = a.id
QUALIFY row_number() OVER (PARTITION BY a.id, a.eff, a.ver, a.day
    ORDER BY in_force DESC, CASE WHEN in_force THEN epoch(d.eff) ELSE -epoch(d.eff) END DESC, CASE WHEN in_force THEN d.ver ELSE -d.ver END DESC) = 1"""
USE = """CREATE OR REPLACE TABLE rows AS
SELECT r.* REPLACE (CASE WHEN p.id IS NULL THEN r.eff ELSE p.eff2 END AS eff, CASE WHEN p.id IS NULL THEN r.ver ELSE p.ver2 END AS ver)
FROM rows r LEFT JOIN picked p ON p.id = r.id AND p.eff IS NOT DISTINCT FROM r.eff AND p.ver IS NOT DISTINCT FROM r.ver
    AND p.day = CAST(r.t - INTERVAL 5 MINUTE AS DATE)"""


def one_month(ctx, con, root: str, m: str, keys: list[str], foot: dict) -> int:
    folder = os.path.join(root, "parquet", constraints.TABLE)
    shutil.rmtree(folder, ignore_errors=True)
    for k in keys:
        ctx.aemo.download(k, os.path.join(root, *k.split("/")))
    constraints.month_rows(con, root)
    shutil.rmtree(folder, ignore_errors=True)
    con.execute(IN_FORCE)
    n, ids, times, dispatched, own = con.execute("""SELECT count(*), count(DISTINCT id), count(DISTINCT t), count(lhs),
        count(*) FILTER (WHERE EXISTS (SELECT 1 FROM defs d WHERE d.id = r.id AND d.eff = r.eff AND d.ver = r.ver)) FROM rows r""").fetchone()
    later: dict = {}
    for cid, day in con.execute("SELECT DISTINCT id, day FROM picked WHERE NOT in_force ORDER BY id").fetchall():
        later.setdefault(day, []).append(cid)
    con.execute(USE)
    before, after, none = con.execute("""SELECT count(*) FILTER (WHERE in_force), count(*) FILTER (WHERE NOT in_force),
        (SELECT count(DISTINCT id) FROM rows r WHERE NOT EXISTS (SELECT 1 FROM defs d WHERE d.id = r.id)) FROM (SELECT DISTINCT id, in_force FROM picked)""").fetchone()
    with_dispatched = {d for (d,) in con.execute("SELECT DISTINCT CAST(t - INTERVAL 5 MINUTE AS DATE) FROM rows WHERE lhs IS NOT NULL").fetchall()}
    days = quiet = largest = 0
    for day, d in sorted(constraints.day_docs(con).items()):
        if day.isoformat()[:7] != m:
            continue
        size = ctx.site.put(f"constraints/{day.isoformat()}.json", {
            "date": day.isoformat(), "time": build.TIME_NOTE, "interval_minutes": 5,
            "units": "marginal values in $/MWh; limits, dispatched and violated in the constraint's units, usually MW", **d,
            **({"later_words": later[day]} if day in later else {}),
            **foot, "method": foot["method"] + (LATER if day in later else "") + ("" if day in with_dispatched else NO_DISPATCHED)})
        days, quiet, largest = days + 1, quiet + sum(1 for x in d["intervals"] if not x), max(largest, size)
    print(f"  {m}: {n} binding rows, {dispatched} with what was dispatched, {ids} constraints; {own} rows with their own version's words; of the others, "
          f"{before} constraints with an earlier version's, {after} with a later one's, {none} with none; {days} days, {times} intervals with a limit, "
          f"{quiet} without, largest file {largest} bytes", flush=True)
    return days


def run(ctx) -> str:
    import duckdb

    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if word != "build" or len(rest) > 2 or any(not build.MONTH.match(m) for m in rest):
        raise SystemExit("words: build [from] [to], months as YYYY-MM")
    now = datetime.now(timezone.utc)
    root = os.path.abspath(ctx.store)
    snaps, parts = constraints._parts(ctx.aemo, constraints.DEFS, "snapshot="), constraints._parts(ctx.aemo, constraints.TABLE, "month=")
    if not snaps:
        raise SystemExit(f"no {constraints.DEFS} snapshot in the bucket")
    kept_from = (build.market_today(now).replace(day=1) - timedelta(days=1)).isoformat()[:7]   # the daily build has this month and last
    first, last = (rest[0], rest[-1]) if rest else (FIRST_MONTH, max((m for m in parts if m < kept_from), default=FIRST_MONTH))
    months, m = [], max(first, FIRST_MONTH)
    while m <= last:
        months.append(m)
        m = next_month(m)
    mine = [m for m in ctx.mine(months) if parts.get(m)]
    if not mine:
        return "0 months"
    con = duckdb.connect()
    con.execute("CREATE TABLE defs (id VARCHAR, eff TIMESTAMP, ver BIGINT, description VARCHAR, limit_type VARCHAR, reason VARCHAR)")
    con.execute("CREATE TABLE known (id VARCHAR, description VARCHAR, limit_type VARCHAR, reason VARCHAR)")   # day_docs looks in it; nothing is taken from another month
    for s in sorted(snaps, reverse=True):
        constraints._load_defs(con, ctx.aemo, root, snaps[s])
    print(f"  {len(snaps)} months of descriptions, {min(snaps)} to {max(snaps)}: {con.execute('SELECT count(DISTINCT id) FROM defs').fetchone()[0]} constraints", flush=True)
    foot = {"words": constraints.WORDS, "method": constraints.METHOD, "source": constraints.SOURCE, "credit": build.credit(now.year),
            "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}
    days = sum(one_month(ctx, con, root, m, parts[m], foot) for m in mine)
    return f"{len(mine)} months, {days} days"
