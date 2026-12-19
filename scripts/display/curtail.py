"""How much wind and solar farm output was curtailed, for the record page and the explorer's reality check (C10).

For each semi-scheduled wind and solar farm and 5-minute interval, AEMO's dispatch records give what the farm
could have produced: AEMO's own unconstrained forecast (DISPATCHLOAD's UIGF), or the availability the farm offered
(AVAILABILITY) where that was lower, as when part of a farm is out of service. They also give the dispatch target AEMO
set (TOTALCLEARED). The energy curtailed is what it could have produced less the target, when the target was lower.
Output a farm didn't offer isn't counted as curtailed, as in AEMO's quarterly reports. That is total
curtailment: by network limits and by the farm's own offers (for example when the price is below zero) together,
as AEMO's records don't separate them. Dispatch targets come from AEMO's physical run where an
intervention ran two (prices aren't used here). Months whose stored dispatch records lack the forecast are left out, not estimated;
the file says which months it covers.

Each farm's region and kind come from AEMO's registration (the record's reading of it). Intervention pricing runs
are left out; one copy of each interval (the newest). Each month's raw files are downloaded, read and removed in turn.

    rec = run(read_bucket, site_bucket, store_dir, out_dir)   # writes record/curtailment.json
"""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from . import build, record
from .ask import standing

TABLE = "DISPATCHLOAD"
FIRST_MONTH = "2021-10"   # AEMO's dispatch records gained the forecast column here; months without it are skipped
KINDS = ("wind", "solar")
SOURCE = "AEMO NEMWEB: DISPATCHLOAD (UIGF, AVAILABILITY, TOTALCLEARED); registration: DUALLOC, GENUNITS, DUDETAILSUMMARY, STATION"
METHOD = ("Curtailed: what each semi-scheduled wind and solar farm could have produced less AEMO's dispatch target, in the "
          "5-minute intervals the target was lower, added up. What it could have produced: AEMO's unconstrained forecast "
          "(UIGF), or the availability the farm offered where that was lower, so output a farm didn't offer (for example "
          "with part of it out of service) isn't counted, as in AEMO's quarterly reports. This is total curtailment: by "
          "network limits and by the farms' own offers (for example when prices are below zero) together, as AEMO's records "
          "don't separate them. Available: what each farm could have produced, added up. Figures begin with the first month whose "
          "stored copy of AEMO's dispatch records includes the forecast ({first}); earlier months are left out, not estimated. "
          "Where AEMO ran an intervention, the dispatch targets are its physical run's.")


def next_month(m: str) -> str:
    y, mo = int(m[:4]), int(m[5:7])
    return f"{y + (mo == 12)}-{1 if mo == 12 else mo + 1:02d}"


def month_sql(root: str, m: str) -> str:
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    uigf = "CAST(UIGF AS DOUBLE)"
    # What the farm could have produced: the forecast, or the availability it offered where that was lower.
    cap = (f"least({uigf}, coalesce(CAST(AVAILABILITY AS DOUBLE), {uigf}))"
           if "AVAILABILITY" in build.columns(root, TABLE) else uigf)
    return f"""
SELECT DUID, sum(greatest(CAP, 0)) / 12 AS avail, sum(greatest(CAP - TOTALCLEARED, 0)) / 12 AS curtailed, count(*) AS n,
       max(SETTLEMENTDATE) AS last
FROM (SELECT SETTLEMENTDATE, DUID, {uigf} AS UIGF, {cap} AS CAP, CAST(TOTALCLEARED AS DOUBLE) AS TOTALCLEARED FROM {src}
      WHERE INTERVENTION IN (0, 1)
      QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.physical(root, TABLE)}) = 1)
WHERE UIGF IS NOT NULL
GROUP BY DUID"""


def add_up(units: dict[str, dict], months: dict[str, dict[str, tuple]], last: dict[str, str] | None = None) -> dict:
    """{period: {region or "NEM": {kind: {available_gwh, curtailed_gwh, curtailed_pct, farms}}, "_months": n, "_to": last day}}
    by calendar year, financial year and month (the month: the NEM only)."""
    last = last or {}
    acc = {per: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, set()]))) for per in ("year", "fy", "month")}
    months_in = {per: defaultdict(set) for per in ("year", "fy", "month")}
    for m, rows in months.items():
        for duid, (avail, curt, _n) in rows.items():
            u = units.get(duid)
            if not u or u["kind"] not in KINDS:
                continue
            for per, key in (("year", m[:4]), ("fy", record.fy(m)), ("month", m)):
                months_in[per][key].add(m)
                for where in ((u["region"], "NEM") if per != "month" else ("NEM",)):
                    a = acc[per][key][where][u["kind"]]
                    a[0] += avail
                    a[1] += curt
                    a[2].add(duid)
    out = {}
    for per in ("year", "fy", "month"):
        out[per] = {}
        for key in sorted(acc[per]):
            out[per][key] = {where: {k: {"available_gwh": round(a[0] / 1000, 1), "curtailed_gwh": round(a[1] / 1000, 1),
                                         "curtailed_pct": round(100 * a[1] / a[0], 1) if a[0] else None, "farms": len(a[2])}
                                     for k, a in sorted(kinds.items(), key=lambda kv: KINDS.index(kv[0]))}
                             for where, kinds in sorted(acc[per][key].items(), key=lambda kv: (kv[0] == "NEM", kv[0]))}
            out[per][key]["_months"] = len(months_in[per][key])
            ends = [last[m] for m in months_in[per][key] if m in last]
            if ends:
                out[per][key]["_to"] = max(ends)
    return out


def run(read_bucket, site_bucket, store_dir: str, out_dir: str, now: datetime | None = None) -> dict:
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    for t in record.STANDING:
        if not standing(read_bucket, root, t):
            raise SystemExit(f"no {t} snapshot in the bucket")
    con = duckdb.connect()
    units = record.registration(con, root)
    parts: dict[str, list[str]] = defaultdict(list)
    for k, size in read_bucket.list(f"parquet/{TABLE}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
            parts[p[3].removeprefix("month=")].append(k)
    months: dict[str, dict[str, tuple]] = {}
    last: dict[str, str] = {}
    for m in sorted(x for x in parts if x >= FIRST_MONTH):
        for k in parts[m]:
            read_bucket.download(k, os.path.join(root, *k.split("/")))
        try:
            rows = con.execute(month_sql(root, m)).fetchall()
        except Exception as e:  # noqa: BLE001 - a month whose files have no forecast column
            print(f"  {m}: no forecast ({type(e).__name__})", flush=True)
            rows = []
        months[m] = {d: (a or 0.0, c or 0.0, n) for d, a, c, n, _ in rows}

        ends = [t for *_, t in rows if t is not None]
        if ends:  # the NEM-time day of the newest interval (an interval ending at midnight belongs to the day before)
            last[m] = (max(ends) - timedelta(minutes=5)).date().isoformat()
        shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
        print(f"  {m}: {len(rows)} farms with a forecast", flush=True)
    # The first month with the forecast is left out if the forecast covers only part of it (AEMO's column starts part
    # way through August 2023): fewer intervals a day than 95% of the next month's.
    with_f = [m for m in sorted(months) if months[m]]
    if len(with_f) > 1:
        per_day = lambda m: max(n for _a, _c, n in months[m].values()) / (date.fromisoformat(next_month(m) + "-01") - date.fromisoformat(m + "-01")).days  # noqa: E731
        if per_day(with_f[0]) < 0.95 * per_day(with_f[1]):
            print(f"  {with_f[0]}: the forecast covers only part of the month; left out", flush=True)
            months[with_f[0]] = {}
            last.pop(with_f[0], None)
    out = add_up(units, months, last)
    first = min((m for m, r in months.items() if r), default=None)
    first_words = datetime.strptime(first, "%Y-%m").strftime("%B %Y") if first else "none yet"
    doc = {"source": SOURCE, "method": METHOD.format(first=first_words), "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0",
           "time": build.TIME_NOTE, "first_month": min((m for m, r in months.items() if r), default=None),
           "last_month": max((m for m, r in months.items() if r), default=None), "kinds": list(KINDS),
           "labels": {"wind": "Wind farms", "solar": "Solar farms"}, "by_year": out["year"], "by_financial_year": out["fy"],
           "nem_by_month": out["month"],
           "built_at": built_at}
    blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
    site_bucket.put_bytes("record/curtailment.json", blob)
    rec = {"built_at": built_at, "months": len(months), "months_with_forecast": sum(1 for r in months.values() if r),
           "bytes_written": len(blob)}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "curtailment-record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec
