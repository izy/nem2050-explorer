"""How often each limit in AEMO's dispatch was binding over a month, for the MCP server's network_limits over months.

Built from the site's own day files (constraints/<date>.json, scripts/display/constraints.py), so the counts are the ones the day
gives. A limit's words are those of the last day it was binding that month.

  limits/<month>.json   {constraints: [[code, words, limit type, reason, intervals binding, days, sum of marginal values,
                        largest marginal value, when, intervals broken], ...] the most often binding first,
                        intervals: how many have a record, days: [days on hand, days in the month]}

    run(ctx): build [from] [to]     months (YYYY-MM), from July 2009
    daily(ctx)                      this month and last
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build
from .curtailed import month_days, next_month

PREFIX = ("limits/",)
FIRST_MONTH = "2009-07"
SOURCE = "AEMO NEMWEB: DISPATCHCONSTRAINT, GENCONDATA"
METHOD = ("Each constraint equation in AEMO's dispatch (its pricing run): the 5-minute intervals of the month it was binding or broken in, and its marginal value in them ($/MWh, how much the "
          "cost of dispatch would change with one more MW of the limit). The words are AEMO's, of the version in force on the last day it was binding.")


def add_day(sums: dict, doc: dict, day: str) -> int:
    """Adds a day's binding limits to sums {code: [...]}; gives how many intervals the day has a record for."""
    words, seen, held = doc["constraints"], set(), 0
    for i, rows in enumerate(doc["intervals"]):
        if not rows:
            continue
        held += 1
        once: dict[str, list] = {}
        for r in rows:       # a limit AEMO changed during the day is there once for each version; an interval has one of them
            once.setdefault(words[r[0]][0], r)
        for code, r in once.items():
            mv, broken = r[1] or 0, len(r) > 4 and bool(r[4])
            x = sums.setdefault(code, {"n": 0, "days": 0, "sum": 0.0, "top": 0, "at": None, "broken": 0})
            x["n"] += 1
            x["sum"] += mv
            x["broken"] += broken
            x["words"] = words[r[0]][1:4]
            if x["at"] is None or abs(mv) > abs(x["top"]):
                x["top"], x["at"] = mv, f"{day} {(i + 1) // 12:02d}:{(i + 1) % 12 * 5:02d}"
            if code not in seen:
                seen.add(code)
                x["days"] += 1
    return held


def month(ctx, m: str, now: datetime) -> int:
    today = build.market_today(now)
    days = [f"{m}-{d:02d}" for d in range(1, month_days(m) + 1) if date.fromisoformat(f"{m}-{d:02d}") < today]
    with ThreadPoolExecutor(12) as pool:
        docs = list(pool.map(lambda d: ctx.site.get(f"constraints/{d}.json"), days))
    sums: dict = {}
    held = sum(add_day(sums, doc, d) for d, doc in zip(days, docs) if doc)
    if not sums:
        return 0
    rows = [[c, *(list(x["words"]) + [None] * 3)[:3], x["n"], x["days"], round(x["sum"], 2), x["top"], x["at"], x["broken"]]
            for c, x in sorted(sums.items(), key=lambda kv: (-kv[1]["n"], kv[0]))]
    ctx.site.put(f"limits/{m}.json", {
        "month": m, "time": build.TIME_NOTE, "columns": ["constraint", "description", "limit_type", "reason", "intervals_binding", "days", "sum_of_marginal_values", "largest_marginal_value", "largest_at", "intervals_violated"],
        "constraints": rows, "intervals": held, "days": [sum(1 for d in docs if d), month_days(m)], "last_day": max(d for d, doc in zip(days, docs) if doc),
        "source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")})
    return len(rows)


def make(ctx, months: list[str]) -> str:
    now = datetime.now(timezone.utc)
    done = [(m, month(ctx, m, now)) for m in months]
    return ", ".join(f"{m}: {n} limits" for m, n in done) or "nothing for this job"


def run(ctx) -> str:
    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if word != "build" or any(not build.MONTH.match(m) for m in rest):
        raise SystemExit("words: build [from] [to], months as YYYY-MM")
    m, last, months = max(rest[0], FIRST_MONTH) if rest else FIRST_MONTH, rest[-1] if rest else build.market_today().isoformat()[:7], []
    while m <= last:
        months.append(m)
        m = next_month(m)
    return make(ctx, ctx.mine(months[::-1]))


def daily(ctx) -> str:
    today = build.market_today()
    return make(ctx, sorted({(today - timedelta(days=1)).isoformat()[:7], (today.replace(day=1) - timedelta(days=1)).isoformat()[:7]}))
