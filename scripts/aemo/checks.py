"""Completeness checks on the store.

For each table and market day: every interval present (288 five-minute intervals a day, or 48
half-hours; per region where the table is regional; trading tables were half-hourly before
1 October 2021), and rows and units not more than 20% below the median of the previous 28 days.
Binding constraints and daily bid headers only need rows. Days listed in data/aemo/known-gaps.csv
(checked by a chat, with a reason) are not reported again.
"""
from __future__ import annotations

import csv
import statistics
from datetime import date, timedelta
from pathlib import Path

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
