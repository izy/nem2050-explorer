"""A check of each unit's registered capacity, which writes nothing: `look` compares the two ways of finding it in AEMO's
registration tables, the unit's own (DUDETAIL) and the sum over its generating sets (GENUNITS through DUALLOC), and prints the
units where they differ. These are registration details that AEMO publishes for every unit.

    python3 -I scripts/display_more.py capacity look --store STORE --out OUT
"""
from __future__ import annotations

import os

from .. import build

PREFIX = ("records/",)   # nothing is written
TABLES = ("DUDETAIL", "DUALLOC", "GENUNITS", "DUDETAILSUMMARY")
ALWAYS = ("SAPHWF1", "CROOKWF2", "WUNUSF1", "PTSTAN1", "ADPPV1", "LIMBESS1", "LIMOSF11", "LIMOSF21", "LDBESS1", "BULGANA1", "BULBESL1", "BULBESG1", "BULBES1")
APART = 0.05


def standing(bucket, root: str, table: str) -> str | None:
    """The table's newest snapshot, downloaded; its name."""
    keys = [k for k, size in bucket.list(f"parquet/{table}/").items()
            if len(k.split("/")) == 5 and k.split("/")[3].startswith("snapshot=") and k.endswith(".parquet") and size]
    if not keys:
        return None
    newest = max(k.split("/")[3] for k in keys)
    for k in keys:
        if k.split("/")[3] == newest:
            bucket.download(k, os.path.join(root, *k.split("/")))
    return newest


def num(v) -> str:
    return "-" if v is None else f"{float(v):g}"


def look(ctx) -> str:
    import duckdb

    root = os.path.abspath(ctx.store)
    con = duckdb.connect()
    p = lambda t: f"read_parquet('{root}/parquet/{t}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"  # noqa: E731
    for t in TABLES:
        snap = standing(ctx.aemo, root, t)
        if not snap:
            raise SystemExit(f"no {t} snapshot in the bucket")
        n = con.execute(f"SELECT count(*){', count(DISTINCT DUID)' if t != 'GENUNITS' else ', count(DISTINCT GENSETID)'} FROM {p(t)}").fetchone()
        print(f"{t}: {snap}, {n[0]} rows, {n[1]} {'sets' if t == 'GENUNITS' else 'units'}", flush=True)
    col = lambda t, c: c if c in build.columns(root, t) else f"NULL AS {c}"  # noqa: E731

    # Every registration AEMO has given each unit, newest first; one copy of each.
    own: dict[str, list[tuple]] = {}
    for d, eff, ver, reg, most, kind in con.execute(f"""
SELECT DISTINCT DUID, EFFECTIVEDATE, VERSIONNO, CAST(REGISTEREDCAPACITY AS DOUBLE), {col('DUDETAIL', 'MAXCAPACITY')}, {col('DUDETAIL', 'DISPATCHTYPE')} FROM {p('DUDETAIL')}
ORDER BY DUID, EFFECTIVEDATE DESC, VERSIONNO DESC""").fetchall():
        own.setdefault(d, []).append((eff, ver, reg, most, kind))
    sets: dict[str, list[tuple]] = {}
    for row in con.execute(f"""
WITH a AS (SELECT DISTINCT DUID, GENSETID, EFFECTIVEDATE, VERSIONNO FROM {p('DUALLOC')}
           QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
g AS (SELECT GENSETID, max(CAST(REGISTEREDCAPACITY AS DOUBLE)) AS cap, max(try_cast({'MAXCAPACITY' if 'MAXCAPACITY' in build.columns(root, 'GENUNITS') else 'NULL'} AS DOUBLE)) AS most,
             any_value({'DISPATCHTYPE' if 'DISPATCHTYPE' in build.columns(root, 'GENUNITS') else "''"}) AS kind,
             any_value(CO2E_ENERGY_SOURCE) AS src, count(*) AS n FROM {p('GENUNITS')} GROUP BY GENSETID)
SELECT a.DUID, a.GENSETID, g.cap, g.most, g.kind, g.src, g.n, a.EFFECTIVEDATE FROM a LEFT JOIN g USING (GENSETID) ORDER BY 1, 2""").fetchall():
        sets.setdefault(row[0], []).append(row[1:])
    kinds = dict(con.execute(f"""SELECT DUID, upper(coalesce(DISPATCHTYPE, 'GENERATOR')) FROM {p('DUDETAILSUMMARY')}
                                 QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1""").fetchall())

    n = {"units": 0, "same": 0, "a little apart": 0, "apart": 0, "no capacity of its own": 0, "no sets": 0}
    little, apart = [], []
    for d in sorted(k for k, v in kinds.items() if v in ("GENERATOR", "BIDIRECTIONAL")):
        n["units"] += 1
        got = [s[1] for s in sets.get(d, []) if s[1] is not None]
        total = sum(got) if got else None
        reg = own[d][0][2] if d in own else None   # the newest registration
        if not total:
            n["no sets"] += 1
        if not reg:
            n["no capacity of its own"] += 1
            print(f"  no capacity of its own: {d}, sets {num(total)}; its registrations {[num(r[2]) for r in own.get(d, [])][:6]}")
        elif total and abs(total - reg) <= 0.01:
            n["same"] += 1
            if d not in ALWAYS:
                continue
        elif total and abs(total - reg) <= APART * max(total, reg):
            n["a little apart"] += 1
            little.append(f"{d} {num(total)}/{num(reg)}")
            continue
        else:
            n["apart"] += 1
        apart.append((d, total, reg))
    print(f"sum of sets / own, {APART:.0%} apart or less: " + "; ".join(little))
    for d, total, reg in apart:
        o = own.get(d, [])
        print(f"{d} ({kinds[d].lower()}): sum of sets {num(total)}, own registered {num(reg)}, own maximum {num(o[0][3]) if o else '-'}")
        by: dict[tuple, list[str]] = {}
        for name, cap, most, kind, src, copies, eff in sets.get(d, []):
            by.setdefault((num(cap), num(most), (kind or "").lower(), src or "", copies, f"{eff:%Y-%m-%d}" if eff else "-"), []).append(name)
        print(f"    {len(sets.get(d, []))} sets: " + "; ".join(
            f"{len(v)} of {k[0]} (maximum {k[1]}, {k[2]}, {k[3]}, {k[4]} rows, from {k[5]}): {', '.join(v[:4])}{' ...' if len(v) > 4 else ''}" for k, v in by.items()))
        print("    registrations: " + "; ".join(f"{e:%Y-%m-%d} v{num(v)} {num(r)}/{num(x)} {(k or '').lower()}" for e, v, r, x, k in o[:6]))
    return ", ".join(f"{v} {k}" for k, v in n.items())


def run(ctx) -> str:
    if ctx.args != ["look"]:
        raise SystemExit("capacity: look")
    return look(ctx)
