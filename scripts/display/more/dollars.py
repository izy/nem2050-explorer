"""dollars/cpi.json: Australia's consumer price index each quarter, to put past prices in today's dollars.

The figures are the Australian Bureau of Statistics' (ABS): All groups CPI, weighted average of the eight capital cities, quarterly index
numbers, original (not seasonally adjusted), where September month 2025 is 100. They come from the ABS Data API (no key; dataflow
CPI_Q). Where that gives no usable answer they come from the Reserve Bank of Australia's statistical table G1, which carries the
same ABS index (series GCPIAG). The file says which of the two it was read from.

    run      builds the file; the word `look` prints what each source answers and writes nothing
    daily    asks at most once a week; the figures change only when a new quarter is in

An answer that is missing or odd (a gap, a quarter fewer, past quarters that moved) never replaces the figures held.
"""
from __future__ import annotations

import csv
import io
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

PREFIX = ("dollars/",)
KEY = "dollars/cpi.json"
FIRST = "2009-Q3"          # the first quarter needed: prices start in July 2009
DAYS_BETWEEN_LOOKS = 7
# MEASURE 1 (index numbers), INDEX 10001 (All groups CPI), TSEST 10 (original), REGION 50 (Australia: the eight capital cities), FREQ Q.
ABS = {"MEASURE": "1", "INDEX": "10001", "TSEST": "10", "REGION": "50", "FREQ": "Q"}
ABS_DATA = "https://data.api.abs.gov.au/rest/data/ABS,CPI_Q"
RBA_TABLE = "https://www.rba.gov.au/statistics/tables/csv/g1-data.csv"
RBA_SERIES = "GCPIAG"
READ_FROM = {"abs": "ABS Data API, dataflow CPI_Q", "rba": "the ABS index as carried in the Reserve Bank of Australia's statistical table G1"}
HEADERS = {"User-Agent": "cpi-reader/1.0"}
CREDIT = "Source: Australian Bureau of Statistics, Consumer Price Index, Australia"


class Odd(Exception):
    """An answer that can't be used, and why."""


def fetch(url: str, accept: str | None = None) -> str:
    req = urllib.request.Request(url, headers={**HEADERS, **({"Accept": accept} if accept else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("utf-8-sig")
    except urllib.error.HTTPError as e:
        raise Odd(f"HTTP {e.code}") from None
    except (OSError, UnicodeDecodeError) as e:
        raise Odd(f"no answer ({type(e).__name__})") from None


def code(cell: str) -> str:
    """A cell's code: with labels the ABS writes `10001: All groups CPI`."""
    return cell.split(":")[0].strip()


def from_abs(text: str) -> dict[str, float]:
    rows = csv.DictReader(io.StringIO(text))
    heads = {code(h): h for h in rows.fieldnames or []}
    lacking = [k for k in (*ABS, "TIME_PERIOD", "OBS_VALUE") if k not in heads]
    if lacking:
        raise Odd(f"no column {', '.join(lacking)}")
    out: dict[str, float] = {}
    for r in rows:
        if any(code(r[heads[k]] or "") != v for k, v in ABS.items()) or not (r[heads["OBS_VALUE"]] or "").strip():
            continue
        q = r[heads["TIME_PERIOD"]].strip()
        if q in out:
            raise Odd(f"two figures for {q}")
        out[q] = number(r[heads["OBS_VALUE"]])
    return out


def from_rba(text: str) -> dict[str, float]:
    rows = list(csv.reader(io.StringIO(text)))
    ids = next((r for r in rows if r and r[0].strip() == "Series ID"), [])
    if RBA_SERIES not in ids:
        raise Odd(f"no series {RBA_SERIES}")
    at, out = ids.index(RBA_SERIES), {}
    for r in rows:
        m = re.fullmatch(r"\d{2}/(03|06|09|12)/(\d{4})", r[0].strip()) if r else None
        if m and len(r) > at and r[at].strip():
            out[f"{m[2]}-Q{int(m[1]) // 3}"] = number(r[at])
    return out


def number(s: str) -> float:
    try:
        return float(s)
    except ValueError:
        raise Odd(f"not a number: {s[:20]!r}") from None


def after(q: str) -> str:
    y, n = int(q[:4]), int(q[-1])
    return f"{y + 1}-Q1" if n == 4 else f"{y}-Q{n + 1}"


def quarters_ago(now: datetime, n: int) -> str:
    k = now.year * 4 + (now.month - 1) // 3 - n
    return f"{k // 4}-Q{k % 4 + 1}"


def checked(got: dict[str, float], held: dict | None, now: datetime) -> dict[str, float]:
    """The quarters from FIRST on, in order, or Odd: every quarter there, each a believable step from the last, and past quarters
    as held (the ABS doesn't revise them; a new reference period moves them all, and needs `base` below changed by hand)."""
    got = {q: got[q] for q in sorted(got) if q >= FIRST}
    if not got or next(iter(got)) != FIRST:
        raise Odd("no figure for the first quarter needed")
    quarters = list(got)
    for a, b in zip(quarters, quarters[1:]):
        if after(a) != b:
            raise Odd(f"a gap after {a}")
        if not 0.95 < got[b] / got[a] < 1.06:
            raise Odd(f"an unlikely step from {a} to {b}")
    if quarters[-1] > quarters_ago(now, 0):
        raise Odd(f"a quarter that hasn't happened, {quarters[-1]}")
    if held:
        old = dict(zip(held["quarters"], held["index"]))
        if any(q not in got for q in old):
            raise Odd("fewer quarters than held")
        if any(abs(got[q] / v - 1) > 0.002 for q, v in old.items()):
            raise Odd("past quarters differ from those held")
    return got


def sources():
    yield "abs", lambda: from_abs(fetch(f"{ABS_DATA}/{'.'.join(ABS.values())}?startPeriod={FIRST}", "application/vnd.sdmx.data+csv"))
    yield "rba", lambda: from_rba(fetch(RBA_TABLE))


def newest(held: dict | None, now: datetime) -> tuple[str | None, dict[str, float]]:
    """The first source with a usable answer, and its quarters; what each said is printed."""
    for name, ask in sources():
        try:
            got = checked(ask(), held, now)
            print(f"{name}: {len(got)} quarters, {FIRST} to {max(got)}", flush=True)
            return name, got
        except Odd as e:
            print(f"{name}: not used, {e}", flush=True)
    return None, {}


def document(name: str, got: dict[str, float], now: datetime) -> dict:
    at = now.isoformat(timespec="seconds")
    return {"measure": "Consumer price index, All groups, weighted average of the eight capital cities, quarterly, original (not seasonally adjusted)",
            "base": "September month 2025 = 100.00", "newest_quarter": max(got), "quarters": list(got), "index": list(got.values()),
            "read_from": READ_FROM[name], "source": CREDIT, "licence": "ABS data: CC BY 4.0", "looked_at": at, "built_at": at}


def build(ctx, now: datetime) -> str:
    held = ctx.site.get(KEY)
    name, got = newest(held, now)
    if not name:
        if not held:
            raise RuntimeError("neither source gave usable figures and none are held")
        ctx.site.put(KEY, {**held, "looked_at": now.isoformat(timespec="seconds")})
        # A quarter is out about four weeks after it ends: when the newest held is well past that, the run fails so it's seen.
        if held["newest_quarter"] < quarters_ago(now, 3):
            raise RuntimeError(f"no usable consumer price index from either source, and the figures held end at {held['newest_quarter']}")
        print("::warning::no usable consumer price index from either source: the figures held stay", flush=True)
        return f"kept the figures held, to {held['newest_quarter']}"
    if held and max(got) == held["newest_quarter"]:
        ctx.site.put(KEY, {**held, "looked_at": now.isoformat(timespec="seconds")})
        return f"no new quarter since {held['newest_quarter']}"
    ctx.site.put(KEY, document(name, got, now))
    return f"{len(got)} quarters, {FIRST} to {max(got)}"


def look() -> str:
    """What the ABS holds for one quarter, column by column, and what each source gives for the index used here."""
    now = datetime.now(timezone.utc)
    try:
        text = fetch(f"{ABS_DATA}/all?startPeriod=2026-Q3&endPeriod=2026-Q3", "application/vnd.sdmx.data+csv;labels=both")
        rows = list(csv.reader(io.StringIO(text)))
        print(f"abs: {len(rows) - 1} figures for 2026-Q3")
        for i, h in enumerate(rows[0]):
            seen = sorted({r[i] for r in rows[1:] if len(r) > i})
            print(f"  {h}: {len(seen)} different: {'; '.join(seen[:12])}")
    except Odd as e:
        print(f"abs: {e}")
    for name, ask in sources():
        try:
            got = checked(ask(), None, now)
            print(f"{name}: {len(got)} quarters; {FIRST} {got[FIRST]}; {max(got)} {got[max(got)]}")
        except Odd as e:
            print(f"{name}: {e}")
    return "looked, wrote nothing"


def run(ctx) -> str:
    if ctx.args == ["look"]:
        return look()
    if ctx.args:
        raise SystemExit("words: none, or look")
    return build(ctx, datetime.now(timezone.utc))


def daily(ctx) -> str:
    now, held = datetime.now(timezone.utc), ctx.site.get(KEY)
    if held and now - datetime.fromisoformat(held["looked_at"]) < timedelta(days=DAYS_BETWEEN_LOOKS):
        return f"last looked {held['looked_at'][:10]}; newest quarter {held['newest_quarter']}"
    return build(ctx, now)
