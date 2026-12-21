#!/usr/bin/env python3
"""Command line for scripts/aemo/bidgap.py (see its docstring): survey the archive, or build one month of the chain.

    python3 -I scripts/aemo_bidgap.py survey --from 2009-07 --to 2026-11 --record record/survey.json
    python3 -I scripts/aemo_bidgap.py month --month 2021-03 --store "$STORE" --carry "$STORE/runs/bidgap/carry/latest" \\
        --program bin/bidstream --tmp /mnt/bidgap --record record/month-2021-03.json

A month's mode follows from the month: seed (2021-01: AEMO's finals start the chain), validate (2021-02: rebuilt and
compared with AEMO's finals), gap (2021-03 to 2024-07: rebuilt and written), record (any other month: the rebid
record only). Every month writes its rebid record (BIDREVISIONS). The carry folder is read (if it was made for this
month) and replaced with the carry for the next month.

Polite: the project's User-Agent, one file at a time, a pause between files, and the first refusal stops the run
(exit 3; never retried from anywhere else). Exit codes: 0 good, 2 a check failed, 3 refused, 1 other.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from aemo import bidgap, monthly, nemweb, store  # noqa: E402

FIRST_SEED, VALIDATE = "2021-01", "2021-02"
NEW_FORMAT_FROM = "2024-08"   # per-period revisions in AEMO's newer layout: the record keeps the daily rows only (for now)


def months(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = bidgap.next_month(m)
    return out


def mode_for(month: str) -> str:
    if month == FIRST_SEED:
        return "seed"
    if month == VALIDATE:
        return "validate"
    return "gap" if bidgap.in_gap(month) else "record"


def survey(args) -> int:
    rec = {"kind": "aemo-bidgap-survey", "months": []}
    code = 0
    try:
        for m in months(args.from_, args.to):
            rec["months"].append(bidgap.survey_month(m))
            print(m, {k: v for k, v in rec["months"][-1].items() if k != "month"}, flush=True)
            time.sleep(args.pause)
    except nemweb.Refused as e:
        rec["refused"] = str(e)
        code = 3
    held = [r["month"] for r in rec["months"] if bidgap.DAY_REV in r]
    gap = [r for r in rec["months"] if bidgap.in_gap(r["month"])]
    rec["summary"] = {"months_listed": len(rec["months"]), "daily_offer_revisions_from": held[0] if held else None,
                      "daily_offer_revisions_months": len(held),
                      "per_period_revisions_months": len([r for r in rec["months"] if bidgap.PER_REV in r or bidgap.PER_REV_NEW in r]),
                      "gap_months_with_revisions": len([r for r in gap if bidgap.PER_REV in r]),
                      "gap_bytes": sum((r.get(bidgap.PER_REV) or {}).get("bytes") or 0 for r in gap)
                      + sum((r.get(bidgap.DAY_REV) or {}).get("bytes") or 0 for r in gap)}
    bidgap.save(rec, args.record)
    print(rec["summary"])
    return code


def _connect(tmp: str):
    con = duckdb.connect(os.path.join(tmp, "work.duckdb"))
    con.execute(f"SET temp_directory = {bidgap._q(os.path.join(tmp, 'spill'))}")
    con.execute("SET preserve_insertion_order = false")
    if os.environ.get("BIDGAP_MEMORY"):
        con.execute(f"SET memory_limit = {bidgap._q(os.environ['BIDGAP_MEMORY'])}")
    return con


LAYOUT_CHECK = os.path.join("runs", "bidgap", "layout-check.json")   # in the store: the newer layout's check, passed or not
CHECK_PCT = 99.9   # the newer layout's check: share of AEMO's rows (offers lodged that month, and in its revision files) rebuilt exactly
NOT_ON_FILE_MAX_PCT = 0.2   # and at most this share of AEMO's rows may have an offer its revision files don't hold
CHECK_FROM = "2024-08"   # the first month with AEMO's finals and its per-period revisions in the newer layout


def layout_checked(store_dir: str) -> dict | None:
    try:
        with open(os.path.join(store_dir, LAYOUT_CHECK)) as fh:
            got = json.load(fh)
        return got if got.get("passed") else None
    except (FileNotFoundError, ValueError):
        return None


def run_month(args, rec: dict, tmp: str) -> int:
    m, mode = args.month, ("check" if args.check else mode_for(args.month))
    first, last = bidgap.month_days(m)
    nxt_m = bidgap.next_month(m)
    rec.update({"mode": mode, "lag_seconds": {"before_5min": bidgap.LAG_BEFORE_5MS, "five_minute": bidgap.LAG_5MS}})
    con = _connect(tmp)
    # The carry from the month before, if it was made for this month.
    carry_meta = None
    if mode == "check" and m < CHECK_FROM:
        rec["problem"] = f"the layout check needs a month with AEMO's finals in the newer layout ({CHECK_FROM} on)"
        return 2
    if mode == "gap" and not layout_checked(args.store):
        rec["problem"] = "no gap month is written before the newer layout's check has passed (aemo_bidgap.py month --check)"
        return 2
    if mode != "check" and args.carry and os.path.exists(os.path.join(args.carry, "carry.json")):
        meta = bidgap.carry_load(con, args.carry)
        if meta.get("for") == m:
            carry_meta = meta
    if carry_meta is None:
        bidgap.carry_empty(con)
    rec["carry_in"] = {k: carry_meta.get(k) for k in ("for", "made_from", "mode", "made")} if carry_meta else None
    if mode == "gap" and (carry_meta is None or carry_meta.get("mode") not in ("seed", "validate", "gap")):
        rec["problem"] = f"a gap month needs the carry made by the month before it in the chain (which starts at {FIRST_SEED})"
        return 2
    # The month's daily revisions: carried from the month before (it downloaded them), else downloaded now.
    if carry_meta and con.execute("SELECT count(*) FROM carry_next_day").fetchone()[0]:
        con.execute("CREATE OR REPLACE TABLE bdo_raw AS SELECT * EXCLUDE (k, bday, day_txt, offer, offer_txt) FROM carry_next_day"
                    if "offer_txt" in bidgap.columns(con, "carry_next_day") else "CREATE OR REPLACE TABLE bdo_raw AS SELECT * FROM carry_next_day")
        rec["daily_revisions_from"] = "carry"
    else:
        parts = bidgap.fetch_tables(m, [bidgap.DAY_REV], tmp, pause=args.pause, record=rec)
        if not bidgap.load(con, "bdo_raw", parts[bidgap.DAY_REV]):
            rec["problem"] = "no daily offer revisions in the month's archive"
            return 2
        rec["daily_revisions_from"] = "archive"
    chain = mode in ("seed", "validate", "gap", "check")
    # The next month's daily revisions: its first day's offers are chosen here (AEMO files that day's per-period rows in this month).
    if chain and mode != "check" and not args.no_next:
        parts = bidgap.fetch_tables(nxt_m, [bidgap.DAY_REV], tmp, pause=args.pause, record=rec)
        bidgap.load(con, "next_raw", parts[bidgap.DAY_REV])
    if not chain or mode == "check" or args.no_next or not con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'next_raw'").fetchone()[0]:
        con.execute("CREATE OR REPLACE TABLE next_raw AS SELECT * FROM bdo_raw LIMIT 0")
    bidgap.keyed_days(con, "bdo_raw", "revs_m")
    bidgap.keyed_days(con, "next_raw", "revs_n")
    con.execute(f"""CREATE OR REPLACE TABLE revs AS SELECT * FROM revs_m UNION ALL BY NAME
        SELECT * FROM revs_n WHERE bday = DATE '{last + bidgap.timedelta(days=1)}'""")
    outside = con.execute(f"SELECT count(*) FROM revs_m WHERE bday NOT BETWEEN DATE '{first}' AND DATE '{last}'").fetchone()[0]
    rec["daily_revisions"] = {"rows": con.execute("SELECT count(*) FROM revs_m").fetchone()[0], "outside_month": outside,
                              "next_first_day": con.execute(f"SELECT count(*) FROM revs WHERE bday > DATE '{last}'").fetchone()[0]}
    has_dir = "DIRECTION" in bidgap.columns(con, "bdo_raw")

    if mode == "seed":
        # The offers in force at the end of the month, from AEMO's finals for its last day.
        parts = bidgap.fetch_tables(m, [bidgap.FINAL_DAY, bidgap.FINAL_PER], tmp, pause=args.pause, record=rec)
        bidgap.load(con, "aemo_day", parts[bidgap.FINAL_DAY])
        pcols = bidgap.load(con, "aemo_per", parts[bidgap.FINAL_PER])
        dsel = "* EXCLUDE (SETTLEMENTDATE, BIDSETTLEMENTDATE), BIDSETTLEMENTDATE AS SETTLEMENTDATE"
        con.execute(f"""CREATE OR REPLACE TABLE seed_day_raw AS SELECT {dsel} FROM aemo_day
            WHERE CAST({bidgap._ts('SETTLEMENTDATE')} AS DATE) = DATE '{last}'""")
        bidgap.keyed_days(con, "seed_day_raw", "carry_state_day")
        psel = "* EXCLUDE (SETTLEMENTDATE, BIDSETTLEMENTDATE, INTERVAL_DATETIME), BIDSETTLEMENTDATE AS SETTLEMENTDATE"
        bidgap.keyed_periods(con, f"""(SELECT {psel} FROM aemo_per WHERE CAST({bidgap._ts('SETTLEMENTDATE')} AS DATE) = DATE '{last}')""",
                             "seed_per", [c for c in pcols if c not in ("INTERVAL_DATETIME",)])
        con.execute("CREATE OR REPLACE TABLE carry_state_per AS SELECT * FROM seed_per QUALIFY row_number() OVER (PARTITION BY k, pid) = 1")
        rec["seed"] = {"units": con.execute("SELECT count(*) FROM carry_state_day").fetchone()[0]}
        chosen_from = last + bidgap.timedelta(days=1)
    else:
        chosen_from = None

    con.execute("CREATE OR REPLACE TABLE dayrows AS SELECT * FROM revs UNION ALL BY NAME SELECT * FROM carry_state_day")
    wanted_path = os.path.join(tmp, f"wanted-{m}.tsv")
    if chain:
        has_reg = bidgap.registration(con, args.store)
        if mode in ("gap", "check") and not has_reg:
            rec["problem"] = "AEMO's registration (DUDETAILSUMMARY) isn't in the store copy: it says when units leave the market"
            return 2
        bidgap.choose(con, m, from_day=chosen_from)
        rec["registration_ended"] = bidgap.left_out(con, m)
        rec["wanted"] = bidgap.write_wanted(con, m, wanted_path, chosen_from)
    else:
        open(wanted_path, "w").close()
    # The per-period revisions, as a stream (not for months in AEMO's newer layout, whose record keeps the daily rows only).
    stream_ok = True
    if m < NEW_FORMAT_FROM or mode == "check":
        s = bidgap.stream_per(m, wanted_path, tmp, args.program, pause=args.pause, record=rec)
        rec["stream"] = {k: v for k, v in s.items() if not k.endswith("_path")}
        rec["free_gb_after_stream"] = round(bidgap.free_disk_gb(tmp), 1)
        stream_ok = s.get("exit") == 0 and bool(s.get("parts"))
        if s.get("rows_path"):
            bidgap.read_kept(con, s["rows_path"], "kept", int(s.get("max_period") or 0))
            bidgap.read_versions(con, s["versions_path"], "versions")
            os.remove(s["rows_path"])
            os.remove(s["versions_path"])
    if not con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'kept'").fetchone()[0]:
        bidgap.empty_like(con, "kept", "carry_state_per" if chain else None)
        con.execute("""CREATE OR REPLACE TABLE versions (k VARCHAR, bday DATE, offer_txt VARCHAR, PERIODS INTEGER, CHANGED INTEGER,
            FIRST INTEGER, LAST INTEGER, MAX_MX_CHANGE DOUBLE, MEAN_MX_CHANGE DOUBLE)""")
    if chain and not stream_ok:
        rec["problem"] = f"the per-period revisions could not be read: {rec.get('stream')}"
        return 2
    if m < NEW_FORMAT_FROM and (rec.get("stream") or {}).get("order_breaks"):
        # Out of order (AEMO's newer layout, from March 2021): the summaries would compare the wrong revisions, so the
        # record keeps the daily rows only; the rows kept for the rebuild don't depend on the order.
        con.execute("CREATE OR REPLACE TABLE versions AS SELECT * FROM versions LIMIT 0")
        rec["period_summaries"] = "left out: the per-period revisions are not in unit, day and time order"

    out = {}
    passed = True
    if chain:
        bidgap.make_pool(con)
        if mode in ("validate", "gap", "check"):
            rec["rebuilt"] = bidgap.build_finals(con, m, has_dir)
        if mode == "check":
            # A month in AEMO's newer layout with its finals, rebuilt without the chain's carry: compared on the
            # rows whose offer was lodged for that month, and the spot check run on AEMO's finals and the rebuild.
            parts = bidgap.fetch_tables(m, [bidgap.FINAL_DAY, bidgap.FINAL_PER], tmp, pause=args.pause, record=rec)
            bidgap.load(con, "aemo_day", parts[bidgap.FINAL_DAY])
            bidgap.load(con, "aemo_per", parts[bidgap.FINAL_PER])
            rec["compared"] = bidgap.compare_finals(con, from_day=first)
            rec["spot_check"] = {"aemo": bidgap.spot_check(con, args.store, m, "aemo_per"),
                                 "rebuilt": bidgap.spot_check(con, args.store, m, "fin_per")}
            passed = all(v["identical_pct_of_offers_on_file"] >= CHECK_PCT and v["offer_not_on_file_pct"] <= NOT_ON_FILE_MAX_PCT
                         for v in rec["compared"].values())
            os.makedirs(os.path.dirname(os.path.join(args.store, LAYOUT_CHECK)), exist_ok=True)
            with open(os.path.join(args.store, LAYOUT_CHECK), "w") as fh:
                json.dump({"month": m, "passed": passed, "at": bidgap.now(), "pass_pct": CHECK_PCT,
                           "compared": {k: {x: v[x] for x in ("aemo_rows", "aemo_rows_all", "rebuilt_rows", "identical", "identical_pct", "offer_not_on_file",
                                                                "offer_not_on_file_pct", "offer_not_on_file_units", "identical_pct_of_offers_on_file",
                                                                "differ_by_column") if x in v}
                                        for k, v in rec["compared"].items()},
                           "spot_check": rec["spot_check"]}, fh, indent=1)
            con.close()
            if not passed:
                rec["problem"] = f"the newer layout's check fell short of {CHECK_PCT}%: no gap month will be written"
                return 2
            return 0
        if mode == "validate":
            parts = bidgap.fetch_tables(m, [bidgap.FINAL_DAY, bidgap.FINAL_PER], tmp, pause=args.pause, record=rec)
            bidgap.load(con, "aemo_day", parts[bidgap.FINAL_DAY])
            bidgap.load(con, "aemo_per", parts[bidgap.FINAL_PER])
            rec["compared"] = bidgap.compare_finals(con)
            passed = all(v["identical_pct"] >= bidgap.PASS_PCT for v in rec["compared"].values())
        if mode == "gap":
            bad = rec["rebuilt"]["per_missing_pct"] > bidgap.MISSING_MAX_PCT or rec["rebuilt"]["day_missing_pct"] > bidgap.MISSING_MAX_PCT
            if bad:
                rec["problem"] = "too many intervals whose offer was not found in the revisions"
                return 2
            rec["spot_check"] = bidgap.spot_check(con, args.store, m, "fin_per")
            sc = rec["spot_check"]
            if "skipped" not in sc and sc["fill_ends_in_band_pct"] < bidgap.SPOT_MIN_PCT:
                rec["problem"] = f"the spot check fell short: the dispatch target fills the price-setting band for {sc['fill_ends_in_band_pct']}% of sampled price setters (at least {bidgap.SPOT_MIN_PCT}% wanted)"
                return 2
            out.update(bidgap.write_finals(con, tmp, has_dir))
            if m == bidgap.GAP[1] and not args.no_next:
                # The end of the gap: the next month's first day, chosen from this month's revisions, against AEMO's own finals.
                nd = last + bidgap.timedelta(days=1)
                rec["next_first_day_rebuilt"] = bidgap.build_finals(con, m, has_dir, span=(nd, nd))
                parts = bidgap.fetch_tables(nxt_m, [bidgap.FINAL_DAY, bidgap.FINAL_PER], tmp, pause=args.pause, record=rec)
                bidgap.load(con, "aemo_day_all", parts[bidgap.FINAL_DAY])
                bidgap.load(con, "aemo_per_all", parts[bidgap.FINAL_PER])
                for t in ("day", "per"):
                    con.execute(f"""CREATE OR REPLACE TABLE aemo_{t} AS SELECT * FROM aemo_{t}_all
                        WHERE CAST({bidgap._ts('SETTLEMENTDATE')} AS DATE) = DATE '{nd}'""")
                rec["next_first_day_check"] = bidgap.compare_finals(con)
    path, cols = bidgap.write_record(con, m, tmp)
    out["BIDREVISIONS"] = (path, cols, 1)
    rec["record"] = bidgap.record_stats(con, m)
    if not passed:
        rec["problem"] = "the rebuilt month does not match AEMO's finals closely enough"
        return 2
    # Write: the rebuilt finals (gap months) and the rebid record.
    rec["written"] = {}
    for table, (csv_path, columns, version) in out.items():
        w = store.write_table(args.store, table, version, csv_path, columns, mode="monthly",
                              source_id="revisions" if table != "BIDREVISIONS" else "bidgap", month=m)
        rec["written"][table] = {"rows": w["rows"], "files": w["files"], "days": len(w["days"]),
                                 "outside_month": w["outside_month"], "surprises": w["surprises"]}
        store.add_manifest(args.store, {"source": "mmsdm-revisions", "file": f"{m}:{table}", "month": m,
                                        "mode": "rebuilt" if table != "BIDREVISIONS" else "derived", "rows": w["rows"]})
        os.remove(csv_path)
    # The carry for the next month.
    if args.carry:
        if chain:
            bidgap.new_carry(con, m)
            rec["carry_out"] = bidgap.carry_checks(con)
        else:
            for n in ("state_day", "state_per", "day1_per", "next_day"):
                con.execute(f"CREATE OR REPLACE TABLE new_{n} (k VARCHAR, bday DATE, offer_txt VARCHAR, pid INTEGER)")
            con.execute(f"CREATE OR REPLACE TABLE new_day1_versions AS SELECT * FROM versions WHERE bday = DATE '{last + bidgap.timedelta(days=1)}'")
        staging = args.carry.rstrip("/") + ".new"
        shutil.rmtree(staging, ignore_errors=True)
        rec["carry_files"] = bidgap.carry_save(con, staging, {"for": nxt_m, "made_from": m, "mode": mode, "made": bidgap.now()})["files"]
        shutil.rmtree(args.carry, ignore_errors=True)
        os.replace(staging, args.carry)
    con.close()
    return 0


def month(args) -> int:
    rec = {"kind": "aemo-bidgap-month", "month": args.month, "started": bidgap.now()}
    started = time.monotonic()
    code = 1
    with tempfile.TemporaryDirectory(dir=args.tmp or None) as tmp:
        try:
            code = run_month(args, rec, tmp)
        except bidgap.Refused as e:
            rec["refused"] = str(e)
            code = 3
        finally:
            rec["seconds"] = round(time.monotonic() - started, 1)
    if code == 0 and args.store:
        store.refresh_coverage(args.store)
    rec["exit"] = code
    bidgap.save(rec, args.record)
    print({k: v for k, v in rec.items() if k not in ("files",)}, flush=True)
    return code


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("survey")
    s.add_argument("--from", dest="from_", required=True)
    s.add_argument("--to", default="")
    b = sub.add_parser("month")
    b.add_argument("--month", required=True)
    b.add_argument("--store", required=True)
    b.add_argument("--carry", default="", help="the carry folder: read if made for this month, then replaced with the next month's")
    b.add_argument("--program", required=True, help="the compiled bidstream")
    b.add_argument("--no-next", action="store_true", help="tests: don't read the next month's daily revisions")
    b.add_argument("--check", action="store_true", help="the newer layout's check: rebuild a month that has AEMO's finals (August 2024 on), "
                   "compare, and write runs/bidgap/layout-check.json in the store; writes nothing else")
    for q in (s, b):
        q.add_argument("--record", default="")
        q.add_argument("--pause", type=float, default=2.0, help="seconds between archive files and listings")
        q.add_argument("--tmp", default="", help="a folder with room for a month's work (the runner's large disk)")
    args = p.parse_args(argv)
    if args.mode == "survey" and not args.to:
        args.to = monthly.latest_month()
    return {"survey": survey, "month": month}[args.mode](args)


if __name__ == "__main__":
    sys.exit(main())
