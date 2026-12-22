"""The collectors' figures (nemdata/src/collect.js, kept in _collect/ and served to no one) against AEMO's final records,
a day at a time, once those are in the store (about two days later). It decides nothing and changes nothing they collected.

    rec = run(read_bucket, site_bucket, store_dir)   # writes _collect/compare.json: counts and gaps by day, never figures

What has to hold for a day to pass:
  - every 5-minute interval held, from both files (288 of each);
  - prices, and the ten frequency-service prices, the same to the cent;
  - demand, net imports, each interconnector's flow and limits, and every unit's output within 0.1 MW;
  - the same constraints binding or violated in each interval, with the same marginal values to the cent.
As in the collector: prices and constraints from AEMO's pricing run (INTERVENTION 0), the rest from its physical run (1 during
an intervention, else 0).
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from . import build

COMPARE = build.COLLECTED + "compare.json"
SERVICES = ("RAISE1SEC", "RAISE6SEC", "RAISE60SEC", "RAISE5MIN", "RAISEREG", "LOWER1SEC", "LOWER6SEC", "LOWER60SEC", "LOWER5MIN", "LOWERREG")
TABLES = ("DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCHINTERCONNECTORRES", "DISPATCHCONSTRAINT", "DISPATCH_UNIT_SCADA")
SLOTS, KEEP_DAYS, CENT, TENTH = 288, 31, 0.0051, 0.1001


class Tally:
    """How many figures were compared, how many differ by more than allowed or are on one side only, and the largest gap."""

    def __init__(self, allowed: float):
        self.allowed, self.n, self.bad, self.worst, self.missing, self.where = allowed, 0, 0, 0.0, 0, []

    def add(self, ours, theirs, where) -> None:
        if ours is None and theirs is None:
            return
        self.n += 1
        if ours is None or theirs is None:
            self.missing += 1
        else:
            gap = abs(float(ours) - float(theirs))
            self.worst = max(self.worst, gap)
            if gap <= self.allowed:
                return
            self.bad += 1
        if len(self.where) < 5:
            self.where.append(where)

    def out(self) -> dict:
        return {"compared": self.n, "differ": self.bad, "one_side_only": self.missing, "largest_gap": round(self.worst, 4), "first": self.where,
                "pass": self.n > 0 and not self.bad and not self.missing}


def final_figures(con, root: str, day: date) -> dict:
    """AEMO's records for a day, by slot (0: the 5 minutes ending 00:05)."""
    a, b = f"TIMESTAMP '{day}'", f"TIMESTAMP '{day + timedelta(days=1)}'"

    def rows(table: str, cols: str, key: str, where: str = "true", physical: bool = False) -> list:
        keep = "INTERVENTION IN (0, 1)" if physical else "INTERVENTION = 0"
        if table == "DISPATCH_UNIT_SCADA":
            keep = "true"
        last = "INTERVENTION DESC, " if physical else ""
        order = build.newest(root, table).removeprefix("ORDER BY ") or "1"
        have = build.columns(root, table)
        cols = ", ".join(c if c in have else f"NULL AS {c}" for c in cols.split(", "))
        return con.execute(f"""SELECT CAST(epoch(SETTLEMENTDATE - {a}) / 300 AS INTEGER) - 1 AS slot, {cols}
            FROM read_parquet('{root}/parquet/{table}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)
            WHERE SETTLEMENTDATE > {a} AND SETTLEMENTDATE <= {b} AND {keep} AND {where}
            QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, {key} ORDER BY {last}{order}) = 1""").fetchall()

    out = {"price": {}, "services": {}, "demand": {}, "net_imports": {}, "links": {}, "constraints": {}, "units": {}}
    for s, reg, rrp, *fcas in rows("DISPATCHPRICE", "REGIONID, RRP, " + ", ".join(f"{x}RRP" for x in SERVICES), "REGIONID"):
        if reg in build.REGIONS:
            out["price"][(s, build.REGIONS[reg])] = rrp
            for name, v in zip(SERVICES, fcas):
                out["services"][(s, build.REGIONS[reg], name)] = v
    for s, reg, demand, net in rows("DISPATCHREGIONSUM", "REGIONID, TOTALDEMAND, NETINTERCHANGE", "REGIONID", physical=True):
        if reg in build.REGIONS:
            out["demand"][(s, build.REGIONS[reg])] = demand
            out["net_imports"][(s, build.REGIONS[reg])] = None if net is None else -net
    for s, link, *v in rows("DISPATCHINTERCONNECTORRES", "INTERCONNECTORID, MWFLOW, EXPORTLIMIT, IMPORTLIMIT", "INTERCONNECTORID", physical=True):
        for name, x in zip(("flow", "export_limit", "import_limit"), v):
            out["links"][(s, build.link_key(link), name)] = x
    for s, cid, mv, vio in rows("DISPATCHCONSTRAINT", "CONSTRAINTID, MARGINALVALUE, VIOLATIONDEGREE", "CONSTRAINTID", "(MARGINALVALUE <> 0 OR VIOLATIONDEGREE <> 0)"):
        out["constraints"][(s, cid)] = mv or 0.0
    for s, duid, mw in rows("DISPATCH_UNIT_SCADA", "DUID, SCADAVALUE", "DUID"):
        out["units"][(s, duid)] = mw
    return out


def compare_day(final: dict, dispatch: dict[int, dict], scada: dict[int, dict]) -> dict:
    """One day's collected files ({slot: file}) against final_figures. Intervals not held are counted once, as not held."""
    t = {"prices": Tally(CENT), "service_prices": Tally(CENT), "demand": Tally(TENTH), "net_imports": Tally(TENTH), "flows_and_limits": Tally(TENTH),
         "constraints": Tally(CENT), "unit_output": Tally(TENTH)}
    ours: dict[str, dict] = {k: {} for k in final}
    for s, d in dispatch.items():
        for reg, r in d["regions"].items():
            ours["price"][(s, reg)] = r.get("price")
            ours["demand"][(s, reg)], ours["net_imports"][(s, reg)] = r.get("demand"), r.get("net_imports")
            for name, v in zip(SERVICES, r["services"]):
                ours["services"][(s, reg, name)] = v
        for link, v in d["links"].items():
            for name, x in zip(("flow", "export_limit", "import_limit"), v):
                ours["links"][(s, link, name)] = x
        for cid, mv, *_ in d["constraints"]:
            ours["constraints"][(s, cid)] = mv
    for s, d in scada.items():
        for duid, mw in d["units"].items():
            ours["units"][(s, duid)] = mw
    for name, part, held in (("prices", "price", dispatch), ("service_prices", "services", dispatch), ("demand", "demand", dispatch), ("net_imports", "net_imports", dispatch),
                             ("flows_and_limits", "links", dispatch), ("constraints", "constraints", dispatch), ("unit_output", "units", scada)):
        for k in sorted(set(ours[part]) | {k for k in final[part] if k[0] in held}):
            t[name].add(ours[part].get(k), final[part].get(k), [f"{(k[0] + 1) * 5 // 60:02d}:{(k[0] + 1) * 5 % 60:02d}", *k[1:]])
    checks = {k: v.out() for k, v in t.items()}
    held = {"dispatch": len(dispatch), "scada": len(scada)}
    return {"held": held, "of": SLOTS, "checks": checks, "pass": min(held.values()) == SLOTS and all(c["pass"] for c in checks.values())}


def run(read_bucket, site_bucket, store_dir: str, now: datetime | None = None) -> dict:
    """Every collected day whose final records are in the store and that hasn't been compared yet."""
    import duckdb

    now = now or datetime.now(timezone.utc)
    got: dict[str, dict[str, list[str]]] = {}
    for k in site_bucket.list(build.COLLECTED):
        p = k.split("/")
        if len(p) == 4 and p[1] in ("dispatch", "scada"):
            got.setdefault(p[2], {}).setdefault(p[1], []).append(k)
    old = json.loads(site_bucket.get_bytes(COMPARE)) if COMPARE in site_bucket.list(COMPARE) else {"days": {}}
    today = (now + timedelta(hours=10)).date()
    todo = sorted(d for d in got if d < today.isoformat() and d not in old["days"])
    done = []
    if todo:
        root = os.path.abspath(store_dir)
        listing: dict[str, int] = {}
        for t in TABLES:
            listing.update(read_bucket.list(f"parquet/{t}/"))
        months = {d[:7] for d in todo}
        keys = [k for k, size in listing.items() if size and len(k.split("/")) == 5 and k.split("/")[3].removeprefix("month=") in months]
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda k: read_bucket.download(k, os.path.join(root, *k.split("/"))), sorted(keys)))
        con, early = duckdb.connect(), build.provisional_days(root)
        have = set(k.split("/")[1] for k in keys)
        for d in todo:
            if d in early or have != set(TABLES):
                continue
            final = final_figures(con, root, date.fromisoformat(d))
            if len({s for s, _ in final["price"]}) < SLOTS or len({s for s, _ in final["units"]}) < SLOTS:   # its final records aren't in yet
                continue
            with ThreadPoolExecutor(16) as pool:
                read = lambda kind: {int(k.split("/")[3][:-5]): json.loads(b) for k, b in zip(got[d].get(kind, []), pool.map(site_bucket.get_bytes, got[d].get(kind, [])))}  # noqa: E731
                old["days"][d] = {**compare_day(final, read("dispatch"), read("scada")), "at": now.isoformat(timespec="seconds")}
            done.append(d)
    if done:
        days = dict(sorted(old["days"].items())[-KEEP_DAYS:])
        site_bucket.put_bytes(COMPARE, (json.dumps({"days": days}, separators=(",", ":")) + "\n").encode())
    return {"compared": done, "waiting": [d for d in todo if d not in done], "days": old["days"]}


def line(day: str, r: dict) -> str:
    """One line for a day: passed, or what fell short. Counts and sizes, no figures."""
    held = f"{r['held']['dispatch']} and {r['held']['scada']} of {r['of']} intervals"
    short = [f"{k.replace('_', ' ')} {c['differ'] + c['one_side_only']:,} of {c['compared']:,} (largest gap {c['largest_gap']:g})" for k, c in r["checks"].items() if not c["pass"]]
    return f"{day}: {'pass' if r['pass'] else 'short'}; {held}" + (f"; differing: {', '.join(short)}" if short else "; every figure agrees")
