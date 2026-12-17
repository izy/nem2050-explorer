"""AEMO's price-setter files: fetching them politely from NEMWEB's NEMDE archive.

AEMO publishes, in its NEMDE archive, one zip a day (NemPriceSetter_YYYYMMDD_xml.zip) holding an XML
file for each 5-minute interval, naming the offers its dispatch engine records as setting each
region's price. A month is about 10 to 13 MB, published 2 to 6 weeks after the month ends. The same
folders hold the dispatch engine's full outputs (150 to 180 MB a day), which are never fetched.

The fetching side uses the standard library only, for a small machine without DuckDB or boto3:
  - the same User-Agent as every other job (nemweb.USER_AGENT);
  - downloads held to an average rate (default 250 kB/s), 2 s between files;
  - the first refusal (HTTP 401, 403 or 429) stops everything; nothing retries it;
  - before each file, the clock: no request in the fetching machine's quiet hours (from 00:45 to 03:45
    Brisbane) or around the daily AEMO update (06:30 to 07:30); and before each month, `busy()`: no
    request while any other job that talks to AEMO is running. Either stops the run cleanly, and a
    later run carries on from the months already done.

    months = list_months(get)                  # every month folder AEMO still publishes
    fetch_month("2026-11", out_dir, ...)       # that month's price-setter zips, with a manifest
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

from . import handoff, nemweb

NEMDE = nemweb.HOST + "Data_Archive/Wholesale_Electricity/NEMDE/"
FILE = re.compile(r"^NemPriceSetter_(\d{8})_xml\.zip$", re.I)
YEAR = re.compile(r"^(\d{4})$")
MONTH_DIR = re.compile(r"^NEMDE_(\d{4})_(\d{2})$", re.I)
MARKET = handoff.MARKET
# Brisbane clock windows with no request: the fetching machine's quiet hours (its own start at 00:55,
# with 10 minutes' margin), and around the daily AEMO update's 6:41 am start.
NO_REQUESTS = (((0, 45), (3, 45)), ((6, 30), (7, 30)))


class Stop(Exception):
    """Stop the run cleanly (a quiet window, or another AEMO job running); a later run carries on."""


def month_folder(month: str) -> str:
    y, m = month[:4], month[5:7]
    return f"{NEMDE}{y}/NEMDE_{y}_{m}/NEMDE_Market_Data/NEMDE_Files/"


def window(now: datetime) -> str | None:
    t = now.astimezone(MARKET)
    hm = (t.hour, t.minute)
    for start, end in NO_REQUESTS:
        if start <= hm < end:
            return f"no requests from {start[0]:02d}:{start[1]:02d} to {end[0]:02d}:{end[1]:02d} Brisbane"
    return None


def list_months(get=nemweb.get, pause: float = 2.0, sleep=time.sleep) -> list[str]:
    """Every month folder in the NEMDE archive, oldest first (one listing per year, plus the root, with
    a pause between listings as between files)."""
    years = sorted(f.name.strip("/") for f in nemweb.list_folder(NEMDE, get) if YEAR.match(f.name.strip("/")))
    out = []
    for y in years:
        sleep(pause)
        for f in nemweb.list_folder(f"{NEMDE}{y}/", get):
            m = MONTH_DIR.match(f.name.strip("/"))
            if m:
                out.append(f"{m.group(1)}-{m.group(2)}")
    return sorted(set(out))


def list_recent_months(get=nemweb.get, today=None, pause: float = 2.0, sleep=time.sleep) -> list[str]:
    """The month folders of this year and last (two year listings, not the whole archive), oldest first:
    what the monthly run looks at."""
    today = today or datetime.now(MARKET).date()
    years = {str(today.year - 1), str(today.year)}
    listed = {f.name.strip("/") for f in nemweb.list_folder(NEMDE, get)} & years
    out = []
    for y in sorted(listed):
        sleep(pause)
        for f in nemweb.list_folder(f"{NEMDE}{y}/", get):
            m = MONTH_DIR.match(f.name.strip("/"))
            if m:
                out.append(f"{m.group(1)}-{m.group(2)}")
    return sorted(set(out))


def list_month(month: str, get=nemweb.get) -> list[nemweb.Listed]:
    return sorted((f for f in nemweb.list_folder(month_folder(month), get) if FILE.match(f.name)), key=lambda f: f.name)


def fetch_month(month: str, out_dir: str, *, get=nemweb.get, fetch_file=handoff.download, rate: float = 250_000,
                pause: float = 2.0, throttle: handoff.Throttle | None = None, now=lambda: datetime.now(timezone.utc),
                sleep=time.sleep, busy=lambda: None, require_every_day: bool = False) -> dict:
    """One month's price-setter zips into out_dir/<month>/, with manifest.json (name, AEMO's listed size and
    date, bytes, SHA-256). Files already there at their listed size are kept. Returns the month's record."""
    dest = os.path.join(out_dir, month)
    os.makedirs(dest, exist_ok=True)
    down = throttle or handoff.Throttle(rate)
    rec = {"month": month, "folder": month_folder(month), "user_agent": nemweb.USER_AGENT, "files": [],
           "refused": None, "stopped": None, "complete": False}
    try:
        why = window(now()) or busy()
        if why:
            raise Stop(why)
        listed = list_month(month, get)
        rec["listed"] = len(listed)
        if require_every_day:  # the monthly run: wait until AEMO's listing has a file for every day
            import calendar
            y, mo = int(month[:4]), int(month[5:7])
            have = {FILE.match(f.name).group(1) for f in listed}
            missing = [f"{month}-{d:02d}" for d in range(1, calendar.monthrange(y, mo)[1] + 1)
                       if f"{y}{mo:02d}{d:02d}" not in have]
            if missing:
                rec["waiting"] = f"AEMO's listing lacks {len(missing)} day(s), from {missing[0]}: fetched once complete"
                rec["bytes"] = 0
                with open(os.path.join(dest, "manifest.json"), "w") as fh:
                    json.dump(rec, fh, indent=1)
                return rec
        for i, f in enumerate(listed):
            path = os.path.join(dest, f.name)
            entry = {"name": f.name, "day": FILE.match(f.name).group(1), "listed_bytes": f.size,
                     "aemo_time": f.when.isoformat() if f.when else None}
            if os.path.exists(path) and os.path.getsize(path) == f.size:
                with open(path, "rb") as fh:
                    entry.update(status="already here", bytes=f.size, sha256=hashlib.sha256(fh.read()).hexdigest())
                rec["files"].append(entry)
                continue
            why = window(now())
            if why:
                raise Stop(why)
            if i:
                sleep(pause)
            size, sha = fetch_file(f.url, path, down)
            if f.size is not None and size != f.size:
                raise RuntimeError(f"{f.name}: {size} bytes, listed {f.size}")
            entry.update(status="fetched", bytes=size, sha256=sha)
            rec["files"].append(entry)
        rec["complete"] = True
    except nemweb.Refused as e:
        rec["refused"] = {"url": e.url, "code": e.code, "at": now().isoformat(timespec="seconds")}
    except Stop as e:
        rec["stopped"] = str(e)
    rec["bytes"] = sum(f.get("bytes", 0) for f in rec["files"])
    with open(os.path.join(dest, "manifest.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec


def fetch(months: list[str], out_dir: str, *, deadline: datetime | None = None, **kw) -> dict:
    """Months in turn, until one is refused (everything stops), a window or another AEMO job stops the
    run, or the deadline passes. Returns the run record."""
    now = kw.get("now", lambda: datetime.now(timezone.utc))
    throttle = kw.pop("throttle", None) or handoff.Throttle(kw.pop("rate", 250_000))
    run = {"months": {}, "refused": None, "stopped": None, "started": now().isoformat(timespec="seconds")}
    for month in months:
        if deadline and now() >= deadline:
            run["stopped"] = "deadline"
            break
        rec = fetch_month(month, out_dir, throttle=throttle, **kw)
        run["months"][month] = {k: rec[k] for k in ("complete", "refused", "stopped", "bytes")} | {"files": len(rec["files"])}
        if rec.get("waiting"):
            run["months"][month]["waiting"] = rec["waiting"]
        if rec["refused"]:
            run["refused"] = {"month": month, **rec["refused"]}
            break
        if rec["stopped"]:
            run["stopped"] = rec["stopped"]
            break
    run["finished"] = now().isoformat(timespec="seconds")
    run["bytes_down"] = throttle.total
    return run


# ---------- reading and loading (DuckDB, on a GitHub runner) ----------

TABLE = "PRICESETTER"
VERSION = 1
REGIONS = ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")
ATTRS = ("PeriodID", "RegionID", "Market", "Price", "Unit", "DispatchedMarket", "BandNo", "Increase",
         "RRNBandPrice", "BandCost")
# AEMO's attributes as columns, upper case as in its other tables, plus the trading day from the file name.
COLUMNS = (("TRADINGDATE", "DATE"), ("PERIODID", "TIMESTAMP"), ("REGIONID", "VARCHAR"), ("MARKET", "VARCHAR"),
           ("PRICE", "DOUBLE"), ("UNIT", "VARCHAR"), ("DISPATCHEDMARKET", "VARCHAR"), ("BANDNO", "BIGINT"),
           ("INCREASE", "DOUBLE"), ("RRNBANDPRICE", "DOUBLE"), ("BANDCOST", "DOUBLE"), ("RUNTYPE", "VARCHAR"))
# RUNTYPE: DISPATCH for an interval's file, OCD for a second file of the same interval named *_OCD.xml,
# AEMO's re-run of dispatch when constraints can't all be met (over-constrained dispatch); where an
# interval has both, the OCD rows are the re-run's price setters.
RUN_SUFFIX = re.compile(r"_([A-Za-z]+)\.xml$")
INTERVALS_PER_DAY = 288


def _num(v, kind=float, field=""):
    v = (v or "").strip()
    if not v:
        return None
    try:
        return kind(v)
    except ValueError:
        raise ValueError(f"{field}: {v!r} is not a number; the month is not loaded") from None


def parse_day(path: str) -> tuple[list[tuple], dict]:
    """One NemPriceSetter_YYYYMMDD_xml.zip: a row for each PriceSetting (an offer AEMO's dispatch engine
    records as setting a region's price in a market for a 5-minute interval). PERIODID is the interval's
    end in market time (AEST); UNIT is AEMO's field as given: usually a unit, sometimes several offers
    jointly ("UNIT,MARKET,BAND,UNIT,MARKET,BAND"), and sometimes a constraint ("#NAME", with
    DISPATCHEDMARKET GenericConstraintDeficit and a long number in BANDNO). Returns the rows and what
    was found (files, surprises)."""
    import xml.etree.ElementTree as ET
    import zipfile
    m = FILE.match(os.path.basename(path))
    trading = datetime.strptime(m.group(1), "%Y%m%d").date()
    rows, surprises, files, empty, dropped = [], set(), 0, 0, []
    by_period: dict = {}  # (interval end, run type) -> [(file name, its rows as a sorted tuple)]
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            files += 1
            start = len(rows)
            suffix = RUN_SUFFIX.search(name)
            runtype = suffix.group(1).upper() if suffix else "DISPATCH"
            if runtype not in ("DISPATCH", "OCD"):
                surprises.add(f"file name suffix {runtype}")
            root = ET.fromstring(z.read(name))
            if root.tag != "SolutionAnalysis":
                surprises.add(f"root element {root.tag}")
            n = 0
            for el in root:
                if el.tag != "PriceSetting":
                    surprises.add(f"element {el.tag}")
                    continue
                extra = set(el.attrib) - set(ATTRS)
                if extra:
                    surprises.add("new attributes " + ",".join(sorted(extra)))
                t = datetime.fromisoformat(el.get("PeriodID"))
                if t.utcoffset() != timedelta(hours=10):
                    surprises.add(f"time offset {t.utcoffset()}")
                t = t.astimezone(MARKET).replace(tzinfo=None) if t.tzinfo else t
                rows.append((trading, t, el.get("RegionID"), el.get("Market"), _num(el.get("Price"), float, "Price"),
                             el.get("Unit"), el.get("DispatchedMarket"), _num(el.get("BandNo"), int, "BandNo"),
                             _num(el.get("Increase"), float, "Increase"), _num(el.get("RRNBandPrice"), float, "RRNBandPrice"),
                             _num(el.get("BandCost"), float, "BandCost"), runtype))
                n += 1
            empty += n == 0
            mine = rows[start:]
            content = tuple(sorted(map(str, mine)))
            periods = sorted({r[1] for r in mine})
            if any(content == c for p in periods for _, c in by_period.get((p, runtype), [])):
                del rows[start:]  # an identical copy of a file already read, under another name: keep one
                dropped.append(name)
                continue
            for p in periods:
                by_period.setdefault((p, runtype), []).append((name, tuple(sorted(map(str, (r for r in mine if r[1] == p))))))
    # What the day's interval files cover: each should be one interval of this trading day, once.
    first = datetime(trading.year, trading.month, trading.day, 4, 5)
    want = {first + timedelta(minutes=5 * k) for k in range(INTERVALS_PER_DAY)}
    several = {k: v for k, v in by_period.items() if len(v) > 1}  # same interval and run type, different content
    covered = {p for p, _ in by_period}
    outside = sorted(p for p in covered if p not in want)
    return rows, {"trading_day": trading.isoformat(), "files": files, "rows": len(rows), "files_without_rows": empty,
                  "surprises": sorted(surprises), "identical_files_dropped": dropped,
                  "ocd_intervals": sum(1 for _, rt in by_period if rt == "OCD"),
                  "intervals": {"covered": len(want & covered), "missing": [f"{p:%H:%M}" for p in sorted(want - covered)][:24],
                                "in_several_files": len(several),
                                "in_several_files_identical": 0,
                                "several_examples": [[n for n, _ in v] for _, v in sorted(several.items())[:3]],
                                "outside_the_day": [f"{p:%Y-%m-%d %H:%M}" for p in outside][:12]}}


def check_month(month: str, days: dict, rows: list[tuple]) -> dict:
    """Problems: a trading day missing, a day whose files don't cover each of its 288 intervals exactly once
    per run type (an *_OCD re-run alongside is expected, and recorded), or a format surprise.
    Recorded, not problems: interval-regions with no energy price setter, how the energy shares
    ("Increase") add up (losses between regions mean they need not be exactly 1), and joint offers."""
    import calendar
    y, mo = int(month[:4]), int(month[5:7])
    want = [f"{month}-{d:02d}" for d in range(1, calendar.monthrange(y, mo)[1] + 1)]
    problems = [{"kind": "day missing", "day": d} for d in want if d not in days]
    for d, v in sorted(days.items()):
        iv = v.get("intervals", {})
        if iv.get("in_several_files") or iv.get("outside_the_day") or iv.get("missing") or iv.get("covered") != INTERVALS_PER_DAY:
            problems.append({"kind": "intervals", "day": d, "detail": f"{v['files']} of {INTERVALS_PER_DAY} interval files",
                             "covered": iv.get("covered"), "missing": iv.get("missing"),
                             "in_several_files": iv.get("in_several_files"),
                             "in_several_files_identical": iv.get("in_several_files_identical"),
                             "several_examples": iv.get("several_examples"), "outside_the_day": iv.get("outside_the_day")})
    surprises = sorted({s for v in days.values() for s in v["surprises"]})
    energy: dict = {}
    for r in rows:
        if r[3] == "Energy":
            energy.setdefault((r[1], r[2], r[11]), []).append(r[8] or 0.0)
    periods = sorted({r[1] for r in rows})
    have = {(p, reg) for p, reg, _ in energy}
    no_setter = [f"{p:%Y-%m-%d %H:%M} {reg}" for p in periods for reg in REGIONS if (p, reg) not in have]
    sums = [sum(v) for v in energy.values()]
    return {"problems": problems, "surprises": surprises,
            "info": {"rows": len(rows), "intervals": len(periods),
                     "energy_without_setter": {"count": len(no_setter), "first": no_setter[:20]},
                     "energy_share_sums": {"exactly_1": sum(abs(s - 1) < 0.005 for s in sums),
                                           "within_0.9_to_1.1": sum(0.9 <= s <= 1.1 for s in sums), "all": len(sums)},
                     "joint_offers": sum("," in (r[5] or "") for r in rows),
                     "ocd_reruns": {"intervals": sum(v.get("ocd_intervals", 0) for v in days.values()),
                                    "days": sorted(d for d, v in days.items() if v.get("ocd_intervals"))},
                     "identical_files_dropped": sorted(n for v in days.values() for n in v.get("identical_files_dropped", [])),
                     "constraint_deficits": sum((r[5] or "").startswith("#") for r in rows),
                     "units": len({r[5] for r in rows if r[5] and "," not in r[5] and not r[5].startswith("#")})}}


def month_path(store_dir: str, month: str) -> str:
    return os.path.join(store_dir, "parquet", TABLE, f"version={VERSION}", f"month={month}",
                        f"month__NEMDE_{month.replace('-', '_')}.parquet")


def load_month(month: str, src_dir: str, store_dir: str) -> dict:
    """Read a month's fetched zips (src_dir/<month>/, checked against its manifest), check them, and write
    the month's file and its coverage into the store. Returns the run record."""
    import csv
    import gzip
    import tempfile
    import duckdb
    src = os.path.join(src_dir, month)
    with open(os.path.join(src, "manifest.json")) as fh:
        man = json.load(fh)
    if not man.get("complete") or man.get("month") != month:
        raise ValueError(f"{month}: the fetch is not complete ({man.get('stopped') or man.get('refused')})")
    days, rows = {}, []
    for f in man["files"]:  # (each day's interval detail is in the record; rows are stored as AEMO's files give them)
        path = os.path.join(src, f["name"])
        with open(path, "rb") as fh:
            data = fh.read()
        if len(data) != f["bytes"] or hashlib.sha256(data).hexdigest() != f["sha256"]:
            raise ValueError(f"{f['name']}: not the file that was fetched")
        r, info = parse_day(path)
        days[info["trading_day"]] = info
        rows += r
    rec = {"kind": "aemo-pricesetter", "month": month, "table": TABLE, "version": VERSION,
           "files": len(man["files"]), "source_bytes": sum(f["bytes"] for f in man["files"]),
           "folder": man.get("folder"), **check_month(month, days, rows)}
    out = month_path(store_dir, month)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, "rows.csv.gz")
        with gzip.open(csv_path, "wt", newline="") as fh:
            csv.writer(fh).writerows(rows)
        types = ", ".join(f"'{c}': '{t}'" for c, t in COLUMNS)
        con = duckdb.connect()
        con.execute("SET threads=2")
        con.execute(f"COPY (SELECT * FROM read_csv('{csv_path}', header=false, columns={{{types}}}, nullstr='') "
                    "ORDER BY PERIODID, REGIONID, MARKET, UNIT) "
                    f"TO '{out}' (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 9, ROW_GROUP_SIZE 500000)")
        stored = con.execute(f"SELECT count(*) FROM read_parquet('{out}')").fetchone()[0]
        con.close()
    if stored != len(rows):
        raise RuntimeError(f"{month}: wrote {stored} rows of {len(rows)}")
    rec["stored_rows"], rec["stored_bytes"] = stored, os.path.getsize(out)
    cov = os.path.join(store_dir, "coverage", TABLE, f"{month}.json")
    os.makedirs(os.path.dirname(cov), exist_ok=True)
    with open(cov, "w") as fh:
        json.dump({"month": month, "file": os.path.relpath(out, store_dir).replace(os.sep, "/"),
                   "days": {d: {"files": v["files"], "rows": v["rows"]} for d, v in sorted(days.items())}}, fh, indent=1)
    return rec


# ---------- handing a fetched month over through a bucket (standard library) ----------

INBOX_PREFIX = "nemde-pricesetter/"


def month_in_bucket(bucket, prefix: str, month: str) -> bool:
    """True when the bucket already holds this month's complete fetch (so no AEMO request is needed)."""
    raw = bucket.get(f"{prefix}{month}/manifest.json")
    return bool(raw) and json.loads(raw).get("complete") is True


def upload_month(bucket, prefix: str, month: str, out_dir: str, throttle: handoff.Throttle | None = None) -> dict:
    """Copy a completely fetched month (out_dir/<month>/) into the bucket: each zip unless already there at
    its size, then the manifest last, so a manifest in the bucket means every file is there. Local copies
    are removed once they are up."""
    src = os.path.join(out_dir, month)
    with open(os.path.join(src, "manifest.json"), "rb") as fh:
        manifest = fh.read()
    man = json.loads(manifest)
    if not man.get("complete"):
        raise ValueError(f"{month}: not completely fetched")
    sent = 0
    for f in man["files"]:
        key = f"{prefix}{month}/{f['name']}"
        path = os.path.join(src, f["name"])
        if bucket.size(key) != f["bytes"]:
            bucket.put(key, path, f["sha256"], throttle)
            sent += f["bytes"]
        os.remove(path)
    bucket.put_bytes(f"{prefix}{month}/manifest.json", manifest)
    return {"files": len(man["files"]), "bytes_sent": sent}


def refusal_marker(bucket, prefix: str, month: str, refused: dict, now: datetime) -> None:
    marker = {"month": month, "at": now.isoformat(timespec="seconds"), "run": "pricesetter-fetch", "refused": refused}
    bucket.put_bytes(f"{prefix}refusals/{now:%Y%m%dT%H%M%SZ}-{month}.json", json.dumps(marker).encode())
