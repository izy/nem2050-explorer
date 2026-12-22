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


def final_figures(con, root: str, day: date, tables=TABLES) -> dict:
    """AEMO's records for a day, by slot (0: the 5 minutes ending 00:05), from the tables there are (its next-morning report has no
    interconnectors or constraints, and no frequency-service prices)."""
    a, b = f"TIMESTAMP '{day}'", f"TIMESTAMP '{day + timedelta(days=1)}'"

    def rows(table: str, cols: str, key: str, where: str = "true", physical: bool = False) -> list:
        if table not in tables:
            return []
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


def _by_slot(site_bucket, kind: str, day: str) -> dict[int, dict]:
    keys = [k for k in site_bucket.list(f"{build.COLLECTED}{kind}/{day}/") if k.endswith(".json")]
    with ThreadPoolExecutor(16) as pool:
        return {int(k.split("/")[3][:-5]): json.loads(b) for k, b in zip(keys, pool.map(site_bucket.get_bytes, keys))}


def _json(site_bucket, key: str) -> dict:
    try:
        return json.loads(site_bucket.get_bytes(key))
    except Exception:  # noqa: BLE001 - not there
        return {}


def panel_day(site_bucket, day: str) -> dict:
    """A day's collected readings, one file an interval, against the live panel's files for the day and against the collectors'
    own day file (nemdata/src/today.js), which the pages read: every interval from the collectors' first to their last."""
    dispatch, scada = _by_slot(site_bucket, "dispatch", day), _by_slot(site_bucket, "scada", day)
    units, whole = _json(site_bucket, "live/units.json").get("units", {}), _json(site_bucket, f"{build.COLLECTED}day/{day}.json")
    groups = ("coal", "gas", "hydro", "wind", "solar", "battery", "other")
    mix: dict[tuple, dict] = {}
    for s, d in scada.items():
        for r in build.REGIONS.values():
            mix[(s, r)] = {**dict.fromkeys(groups, 0.0), "charging": 0.0}
        for duid, mw in d["units"].items():
            u, mw = units.get(duid), mw or 0.0
            if not u or (s, u[0]) not in mix:
                continue
            o = mix[(s, u[0])]
            if u[2] == "L":
                o["charging"] -= max(mw, 0)
            else:
                o[u[1] if u[1] in groups else "other"] += max(mw, 0)
                o["charging"] += min(mw, 0) if u[2] == "B" else 0
    names = ("prices", "demand", "net_imports", "flows_and_limits", "output_by_fuel")
    out = {"held": {"dispatch": len(dispatch), "scada": len(scada)}, "from": None, "to": None}
    if not dispatch and not scada:
        return {**out, "pass": False}
    lo, hi = min([*dispatch, *scada]), max([*dispatch, *scada])
    clock = lambda s: f"{(s + 1) * 5 // 60:02d}:{(s + 1) * 5 % 60:02d}"  # noqa: E731
    out["from"], out["to"] = clock(lo), clock(hi)
    sides = {"the live panel's files": (lambda r: _json(site_bucket, f"live/day/{r}/{day}.json"), lambda k: _json(site_bucket, f"live/link/{k}/{day}.json"), False),
             "the collectors' day file": (lambda r: whole.get("regions", {}).get(r, {}), lambda k: whole.get("links", {}).get(k, {}), True)}
    for side, (region, link, every) in sides.items():
        t = {n: Tally(CENT if n == "prices" else TENTH) for n in names}
        lacking = {"dispatch": 0, "scada": 0}
        links = {k: link(k) for k in sorted({k for d in dispatch.values() for k in d["links"]})}
        for r in build.REGIONS.values():
            f = region(r)
            at = lambda a, s: (a or [None] * SLOTS)[s]  # noqa: E731
            for s in range(lo, hi + 1):
                d = dispatch.get(s)
                if d and (every or at(f.get("price"), s) is not None):
                    for n, col in (("prices", "price"), ("demand", "demand"), ("net_imports", "net_imports")):
                        t[n].add(d["regions"].get(r, {}).get(col), at(f.get(col), s), [clock(s), r])
                elif not d and at(f.get("price"), s) is not None:
                    lacking["dispatch"] += 1
                # The panel reads output about every second interval: only the ones it has.
                has = any(at((f.get("output") or {}).get(g), s) is not None for g in groups)
                if (s, r) in mix and (every or has):
                    for g in (*groups, "charging"):
                        t["output_by_fuel"].add(mix[(s, r)][g], at(f.get("charging") if g == "charging" else (f.get("output") or {}).get(g), s), [clock(s), r, g])
                elif has and (s, r) not in mix:
                    lacking["scada"] += 1
        for k, f in links.items():
            for s, d in dispatch.items():
                if k in d["links"] and (every or (f.get("flow") or [None] * SLOTS)[s] is not None):
                    for col, x in zip(("flow", "export_limit", "import_limit"), d["links"][k]):
                        t["flows_and_limits"].add(x, (f.get(col) or [None] * SLOTS)[s], [clock(s), k, col])
        checks = {n: x.out() for n, x in t.items()}
        out[side] = {"checks": checks, "they_have_and_the_collectors_lack": lacking, "pass": all(c["pass"] for c in checks.values()) and not any(lacking.values())}
    out["pass"] = all(out[s]["pass"] for s in sides)
    return out


def report_day(read_bucket, site_bucket, store_dir: str, day: str) -> dict | None:
    """The same readings against AEMO's own records for the day in the store, early (its next-morning report: prices, demand, net
    imports and every unit's output) or final. None while the store has none for the day."""
    import duckdb

    root = os.path.abspath(store_dir)
    keys = [k for t in TABLES for k, size in read_bucket.list(f"parquet/{t}/").items() if size and os.path.basename(k).startswith(f"day-{day}")]
    have = {k.split("/")[1] for k in keys}
    if not {"DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA"} <= have:
        return None
    for k in keys:
        read_bucket.download(k, os.path.join(root, *k.split("/")))
    r = compare_day(final_figures(duckdb.connect(), root, date.fromisoformat(day), have), _by_slot(site_bucket, "dispatch", day), _by_slot(site_bucket, "scada", day), early=True)
    r["records"] = "early (AEMO's next-morning report)" if any("__provisional__" in k for k in keys) else "final"
    r["pass"] = all(c["pass"] for c in r["checks"].values())   # of the intervals held: a first, part day can pass
    return r


def words(title: str, checks: dict) -> list[str]:
    return [f"  {title}: {n.replace('_', ' ')}: {c['compared'] - c['one_side_only']:,} compared, {c['differ']:,} differ, {c['one_side_only']:,} on one side only, largest gap {c['largest_gap']:g}"
            + (f", {c['units_not_in_the_report']} units not in the report" if c.get("units_not_in_the_report") else "")
            + (f", first {c['first'][:3]}" if c["first"] else "") for n, c in checks.items()]


def compare_day(final: dict, dispatch: dict[int, dict], scada: dict[int, dict], early: bool = False) -> dict:
    """One day's collected files ({slot: file}) against final_figures. Intervals not held are counted once, as not held.
    early: leave out what AEMO's early records don't carry."""
    left_out = 0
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
        if early and not any(v is not None for v in final[part].values()):
            del t[name]
            continue
        if early and part == "units":   # the report has only the units AEMO dispatches: the rest are counted, not compared
            named = {k[1] for k in final[part]}
            left_out = len({k[1] for k in ours[part]} - named)
            ours[part] = {k: v for k, v in ours[part].items() if k[1] in named}
        for k in sorted(set(ours[part]) | {k for k in final[part] if k[0] in held}):
            t[name].add(ours[part].get(k), final[part].get(k), [f"{(k[0] + 1) * 5 // 60:02d}:{(k[0] + 1) * 5 % 60:02d}", *k[1:]])
    checks = {k: v.out() for k, v in t.items()}
    if early and "unit_output" in checks:
        checks["unit_output"]["units_not_in_the_report"] = left_out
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
