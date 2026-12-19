"""The live panel's accuracy check (the display plan's phase 5): the panel's own code (nemdata/src/live.js),
run over a past month of the stored AEMO tables written out in AEMO's own file format, one 5-minute file
at a time, must give the same figures as the ready-made day files for the same intervals: each region's
price, demand and net imports, and its output by fuel and charging; and as the link files: each
interconnector's flow, export and import limits, and the price at each end.

    python3 -I scripts/display/live_check.py --month 2026-11 --store DIR --out DIR

It reads the private bucket with the read-only key and writes nothing to either bucket. The record lists
counts and the largest differences only, never AEMO's figures, because this repository is public.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from display import build  # noqa: E402

LIVE = HERE.parent.parent / "nemdata" / "src" / "live.js"
TOLERANCE = {"price": 0.011, "demand": 0.11, "net_imports": 0.11, "mix": 0.11, "link_flow": 0.11, "link_limit": 0.11, "link_price": 0.011}

NODE = r"""
import { readDispatch, readScada, linkFigures } from "%s";
import { createInterface } from "node:readline";
const units = JSON.parse(process.argv[1]), ends = JSON.parse(process.argv[2] || "{}");
const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  if (!line) continue;
  const j = JSON.parse(line);
  const d = readDispatch(j.dispatch), s = readScada(j.scada, units);
  process.stdout.write(JSON.stringify({ t: j.t, d: d.regions, interval: d.interval, s: s.regions, s_interval: s.interval, left_out: s.left_out.length,
    links: linkFigures(d, ends) }) + "\n");
}
"""


def stamp(t: datetime) -> str:
    return t.strftime('"%Y/%m/%d %H:%M:%S"')


def files_by_interval(store: str, days: list[date]):
    """Each interval's dispatch and unit output files, in AEMO's format, from the stored tables."""
    import duckdb

    root = os.path.abspath(store)
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    con = duckdb.connect()
    con.execute("CREATE TABLE days (day DATE)")
    con.executemany("INSERT INTO days VALUES (?)", [(d,) for d in days])
    within = "CAST(SETTLEMENTDATE - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)"
    price = con.execute(f"""SELECT SETTLEMENTDATE, REGIONID, INTERVENTION, RRP FROM {p('DISPATCHPRICE')} WHERE {within}
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID, INTERVENTION {build.newest(root, 'DISPATCHPRICE')}) = 1""").fetchall()
    rs = con.execute(f"""SELECT SETTLEMENTDATE, REGIONID, INTERVENTION, TOTALDEMAND, NETINTERCHANGE FROM {p('DISPATCHREGIONSUM')} WHERE {within}
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID, INTERVENTION {build.newest(root, 'DISPATCHREGIONSUM')}) = 1""").fetchall()
    scada = con.execute(f"""SELECT SETTLEMENTDATE, DUID, SCADAVALUE FROM {p('DISPATCH_UNIT_SCADA')} WHERE {within}
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.newest(root, 'DISPATCH_UNIT_SCADA')}) = 1""").fetchall()
    ic = con.execute(f"""SELECT SETTLEMENTDATE, INTERCONNECTORID, INTERVENTION, MWFLOW, EXPORTLIMIT, IMPORTLIMIT FROM {p('DISPATCHINTERCONNECTORRES')}
        WHERE {within}
        QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, INTERCONNECTORID, INTERVENTION {build.newest(root, 'DISPATCHINTERCONNECTORRES')}) = 1""").fetchall() \
        if build.has_table(root, "DISPATCHINTERCONNECTORRES") else []
    by: dict[datetime, dict[str, list[str]]] = {}
    for t, reg, iv, rrp in price:
        by.setdefault(t, {"p": [], "r": [], "s": [], "i": []})["p"].append(f"D,DISPATCH,PRICE,5,{stamp(t)},1,{reg},0,{iv},{rrp}")
    for t, reg, iv, dem, net in rs:
        by.setdefault(t, {"p": [], "r": [], "s": [], "i": []})["r"].append(f"D,DISPATCH,REGIONSUM,9,{stamp(t)},1,{reg},0,{iv},{dem},{net}")
    for t, duid, mw in scada:
        by.setdefault(t, {"p": [], "r": [], "s": [], "i": []})["s"].append(f"D,DISPATCH,UNIT_SCADA,1,{stamp(t)},{duid},{'' if mw is None else mw}")
    na = lambda v: "" if v is None else v  # noqa: E731
    for t, lid, iv, flow, xl, il in ic:
        by.setdefault(t, {"p": [], "r": [], "s": [], "i": []})["i"].append(f"D,DISPATCH,INTERCONNECTORRES,3,{stamp(t)},1,{lid},0,{iv},{na(flow)},{na(xl)},{na(il)}")
    for t in sorted(by):
        f = by[t]
        dispatch = "\r\n".join(["C,NEMP.WORLD,DISPATCHIS,AEMO,PUBLIC",
                                "I,DISPATCH,PRICE,5,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,RRP", *f["p"],
                                "I,DISPATCH,REGIONSUM,9,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,TOTALDEMAND,NETINTERCHANGE", *f["r"],
                                "I,DISPATCH,INTERCONNECTORRES,3,SETTLEMENTDATE,RUNNO,INTERCONNECTORID,DISPATCHINTERVAL,INTERVENTION,MWFLOW,EXPORTLIMIT,IMPORTLIMIT",
                                *f["i"],
                                'C,"END OF REPORT"']) + "\r\n"
        scada_text = "\r\n".join(["C,NEMP.WORLD,DISPATCHSCADA,AEMO,PUBLIC", "I,DISPATCH,UNIT_SCADA,1,SETTLEMENTDATE,DUID,SCADAVALUE",
                                  *f["s"], 'C,"END OF REPORT"']) + "\r\n"
        yield t, dispatch, scada_text


def compare_links(link_files: dict[str, dict], results: list[dict]) -> dict:
    """The panel's link figures against the link files, interval by interval."""
    worst = {k: 0.0 for k in ("link_flow", "link_limit", "link_price")}
    over = {k: 0 for k in worst}
    examples: list[str] = []
    compared = 0
    for r in results:
        t = datetime.fromisoformat(r["t"])
        day = (t - timedelta(minutes=1)).date()
        i = int((t - datetime.combine(day, datetime.min.time()) - timedelta(minutes=5)).total_seconds() // 300)
        for k, got in (r.get("links") or {}).items():
            f = link_files.get(f"link/{k}/{day.isoformat()}.json")
            if not f:
                continue
            compared += 1
            pairs = [("link_flow", got.get("flow"), f["flow"][i]), ("link_limit", got.get("export_limit"), (f.get("export_limit") or [None] * 288)[i]),
                     ("link_limit", got.get("import_limit"), (f.get("import_limit") or [None] * 288)[i]),
                     ("link_price", got.get("price_from"), f["price_from"][i]), ("link_price", got.get("price_to"), f["price_to"][i])]
            for kind, a, b in pairs:
                if a is None and b is None:
                    continue
                if a is None or b is None:
                    over[kind] += 1
                    if len(examples) < 10:
                        examples.append(f"{k} {r['t']} {kind}: one side missing")
                    continue
                diff = abs(a - b)
                worst[kind] = max(worst[kind], diff)
                if diff > TOLERANCE[kind]:
                    over[kind] += 1
                    if len(examples) < 10:
                        examples.append(f"{k} {r['t']} {kind}: differs by {diff:.3f}")
    return {"link_intervals_compared": compared, "largest_link_difference": worst, "links_over_tolerance": over, "link_examples": examples}


def compare(days_files: dict[str, dict], results: list[dict]) -> dict:
    worst = {k: 0.0 for k in TOLERANCE}
    over = {k: 0 for k in TOLERANCE}
    examples: list[str] = []
    compared = 0
    for r in results:
        t = datetime.fromisoformat(r["t"])
        day = (t - timedelta(minutes=1)).date()
        i = int((t - datetime.combine(day, datetime.min.time()) - timedelta(minutes=5)).total_seconds() // 300)
        for short in build.REGIONS.values():
            f = days_files.get(f"day/{short}/{day.isoformat()}.json")
            if not f:
                continue
            got, mix = r["d"].get(short, {}), r["s"].get(short, {})
            pairs = [("price", got.get("price"), f["price"][i]), ("demand", got.get("demand"), f["demand"][i]),
                     ("net_imports", got.get("net_imports"), f["net_imports"][i]),
                     *[("mix", mix.get(g), f["output"][g][i]) for g in build.GROUPS], ("mix", mix.get("charging"), f["charging"][i])]
            compared += 1
            for kind, a, b in pairs:
                if a is None or b is None:
                    over[kind] += 1
                    if len(examples) < 10:
                        examples.append(f"{short} {r['t']} {kind}: one side missing")
                    continue
                diff = abs(a - b)
                worst[kind] = max(worst[kind], diff)
                if diff > TOLERANCE[kind]:
                    over[kind] += 1
                    if len(examples) < 10:
                        examples.append(f"{short} {r['t']} {kind}: differs by {diff:.3f}")
    return {"region_intervals_compared": compared, "largest_difference": worst, "over_tolerance": over, "examples": examples,
            "tolerance": TOLERANCE}


def run(read_bucket, store: str, out: str, month: str) -> dict:
    tables = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA", "DISPATCHINTERCONNECTORRES", "DUDETAILSUMMARY", "DUALLOC", "GENUNITS",
              "INTERCONNECTOR")
    keys = build.raw_keys({k: v for t in tables for k, v in read_bucket.list(f"parquet/{t}/").items()}, [month])
    keys = {k: v for k, v in keys.items() if k.split("/")[1] in tables}
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda k: read_bucket.download(k, os.path.join(store, *k.split("/"))), sorted(keys)))
    first = date.fromisoformat(month + "-01")
    days = [first + timedelta(days=i) for i in range(31) if (first + timedelta(days=i)).strftime("%Y-%m") == month]
    built = datetime.now().isoformat(timespec="seconds")
    day_files, skipped = build.build_days(store, days, built)
    link_files, _lskipped = build.build_links(store, days, built)
    ends = {build.link_key(i): {"id": i, "from": f, "to": t} for i, (f, t) in build.link_ends(os.path.abspath(store)).items()}
    units = build.build_units(store, built)["units"]
    proc = subprocess.Popen(["node", "--input-type=module", "-e", NODE % LIVE.as_uri(), json.dumps(units), json.dumps(ends)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    lines = []

    def feed():
        for t, d, s in files_by_interval(store, days):
            proc.stdin.write(json.dumps({"t": t.isoformat(), "dispatch": d, "scada": s}) + "\n")
        proc.stdin.close()

    import threading
    th = threading.Thread(target=feed)
    th.start()
    for line in proc.stdout:
        lines.append(json.loads(line))
    th.join()
    if proc.wait():
        raise SystemExit("the panel's code failed")
    record = {"month": month, "raw_files": len(keys), "intervals_read": len(lines), "day_files": len(day_files),
              "days_skipped": len(skipped), **compare(day_files, lines), "link_files": len(link_files), **compare_links(link_files, lines),
              "units_left_out_most": max((r["left_out"] for r in lines), default=0)}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "live-check.json"), "w") as fh:
        json.dump(record, fh, indent=1)
    return record


def main(argv=None) -> int:
    from aemo import r2

    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("--month", required=True)
    a.add_argument("--store", required=True)
    a.add_argument("--out", required=True)
    args = a.parse_args(argv)
    rec = run(r2.R2Bucket.from_env(), args.store, args.out, args.month)
    print(f"{args.month}: {rec['intervals_read']} intervals read through the panel's code; {rec['region_intervals_compared']} "
          f"region-intervals compared with {rec['day_files']} day files; largest differences {rec['largest_difference']}; "
          f"over tolerance {rec['over_tolerance']}; most units left out in one interval {rec['units_left_out_most']}")
    print(f"  links: {rec['link_intervals_compared']} link-intervals compared with {rec['link_files']} link files; largest differences "
          f"{rec['largest_link_difference']}; over tolerance {rec['links_over_tolerance']}")
    for e in rec["examples"] + rec["link_examples"]:
        print("  " + e)
    bad = any(rec["over_tolerance"].values()) or any(rec["links_over_tolerance"].values())
    return 1 if bad or not rec["region_intervals_compared"] or not rec["link_intervals_compared"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
