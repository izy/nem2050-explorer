"""Completeness checks on the store.

For each table and market day: every interval present (288 five-minute intervals a day, or 48
half-hours; per region where the table is regional; trading tables were half-hourly before
1 October 2021), and rows and units not more than 20% below the median of the previous 28 days.
Binding constraints and daily bid headers only need rows. Days listed in data/aemo/known-gaps.csv
(checked by a chat, with a reason) are not reported again.
"""
from __future__ import annotations

import csv
import os
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb

from . import schema, store

KNOWN_GAPS = Path(schema.ROOT) / "data" / "aemo" / "known-gaps.csv"
DROP = 0.20


def known_gaps() -> set[tuple[str, str]]:
    if not KNOWN_GAPS.exists():
        return set()
    with open(KNOWN_GAPS, newline="") as fh:
        return {(r["table"], r["day"]) for r in csv.DictReader(fh) if r.get("table") and r.get("day")}


def expected_intervals(table: str, day: date) -> int | None:
    cat = schema.catalog()
    t = cat["tables"][table]
    if t.get("coverage") in ("rows", "days") or not t.get("minutes"):
        return None
    minutes = t["minutes"]
    if t.get("minutes_before_5ms") and day < date.fromisoformat(cat["five_minute_settlement"]):
        minutes = t["minutes_before_5ms"]
    n = 24 * 60 // minutes
    if t.get("per") == "REGIONID":
        n *= len(cat["regions"])
    return n


def missing_intervals(store_dir: str, table: str, day: str, limit: int = 24) -> list[str]:
    """The interval ends (market time) a stored day lacks, from its data files, so an intervals problem
    says which ones: "13:25" where every region lacks it, "13:25 (SA1)" where only some do. A calendar
    day's intervals end 00:05 to 24:00; a trading day's (bids) 04:05 to 04:00 the next morning, shown
    as "00:05 next day". At most `limit`; [] for tables whose intervals aren't checked."""
    t = schema.catalog()["tables"][table]
    d = date.fromisoformat(day)
    want = expected_intervals(table, d)
    rule = t.get("day_rule")
    if want is None or rule not in ("interval_end", "trading_day"):
        return []
    files = []
    for f in store.table_files(store_dir, table, day[:7]):
        if os.path.getsize(f) == 0 and store.FETCH is not None:  # a placeholder: fetch the real file
            store.FETCH(os.path.relpath(f, store_dir).replace(os.sep, "/"), f)
        if os.path.getsize(f) > 0:
            files.append(f)
    if not files:
        return []
    cat = schema.catalog()
    minutes = t["minutes"]
    if t.get("minutes_before_5ms") and d < date.fromisoformat(cat["five_minute_settlement"]):
        minutes = t["minutes_before_5ms"]
    regions = cat["regions"] if t.get("per") == "REGIONID" else [None]
    time, per = schema.ident(t["time"]), schema.ident("REGIONID")
    con = duckdb.connect()
    src = "read_parquet([" + ", ".join(schema.quote(f) for f in files) + "], union_by_name=true, hive_partitioning=false)"
    sel = f"{per}, {time}" if regions != [None] else f"NULL, {time}"
    have = {(r[0], r[1]) for r in con.execute(
        f"SELECT DISTINCT {sel} FROM {src} WHERE {store.day_expr(table)} = DATE '{day}'").fetchall()}
    con.close()
    out = []
    start = datetime(d.year, d.month, d.day) + (timedelta(hours=4) if rule == "trading_day" else timedelta(0))
    for k in range(1, 24 * 60 // minutes + 1):
        end = start + timedelta(minutes=k * minutes)
        lacking = [r for r in regions if (r, end) not in have]
        if not lacking:
            continue
        if end.date() == d:
            hhmm = end.strftime("%H:%M")
        else:
            hhmm = "24:00" if rule == "interval_end" else end.strftime("%H:%M") + " next day"
        out.append(hhmm if len(lacking) == len(regions) else f"{hhmm} ({', '.join(lacking)})")
        if len(out) >= limit:
            break
    return out


def check_table(table: str, stats: dict[str, dict], start: date, end: date, gaps: set | None = None) -> tuple[list[dict], dict]:
    """Problems for one table between start and end (inclusive), from day_stats output."""
    gaps = known_gaps() if gaps is None else gaps
    problems = []
    days = sorted(stats)
    history: list[dict] = [stats[k] for k in days if k < start.isoformat()][-28:]
    complete_through, broken = None, False
    d = start
    while d <= end:
        k = d.isoformat()
        s = stats.get(k)
        if (table, k) in gaps or (table, k[:7]) in gaps:  # a known gap: a day, or a whole month
            d += timedelta(days=1)
            continue
        if not s or not s.get("rows"):
            problems.append({"table": table, "day": k, "kind": "missing", "detail": "no rows"})
        else:
            want = expected_intervals(table, d)
            if want is not None and "intervals" in s and s["intervals"] < want:
                problems.append({"table": table, "day": k, "kind": "intervals",
                                 "detail": f"{s['intervals']} of {want} intervals"})
            recent = history[-28:]
            # Binding constraints and daily bid headers only need rows: how many there are swings with conditions.
            # Where every interval is checked, rows add nothing and swing with interventions (each adds a
            # second run's rows), so only units are compared there.
            if schema.catalog()["tables"][table].get("coverage") in ("rows", "days"):
                drop_fields = ()
            elif want is not None:
                drop_fields = ("units",)
            else:
                drop_fields = ("rows", "units")
            for field in drop_fields:
                if field in s and len(recent) >= 7:
                    med = statistics.median(h[field] for h in recent if field in h)
                    if med and s[field] < (1 - DROP) * med:
                        problems.append({"table": table, "day": k, "kind": field,
                                         "detail": f"{s[field]} {field}, median of the previous {len(recent)} days {med:g}"})
            history.append(s)
        if any(p["day"] == k for p in problems):
            broken = True
        elif not broken:
            complete_through = k
        d += timedelta(days=1)
    summary = {"first_day": days[0] if days else None, "last_day": days[-1] if days else None,
               "complete_through": complete_through, "days_checked": (end - start).days + 1,
               "problems": len(problems)}
    return problems, summary


def months_between(start: date, end: date) -> list[str]:
    out, d = [], start.replace(day=1)
    while d <= end:
        out.append(f"{d:%Y-%m}")
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def check_store(store_dir: str, tables: list[str], start: date, end: date) -> tuple[list[dict], dict]:
    """Check each table from start to end, reading only the months the check needs (28 days of history
    before start for the drop test), so a runner needs the coverage of a few months, not all."""
    gaps = known_gaps()
    problems, summary = [], {}
    months = months_between(start - timedelta(days=35), end)
    for table in tables:
        if schema.catalog()["tables"][table]["kind"] != "interval":
            continue
        stats = store.stored_day_stats(store_dir, table, months=months)
        p, s = check_table(table, stats, start, end, gaps)
        problems += p
        summary[table] = s
    return problems, summary
