"""Ask the store a question in SQL with DuckDB, with views named after AEMO's tables in lower case
(dispatchprice, dispatch_unit_scada, dudetailsummary, ...; standing tables show their latest snapshot).

    python3 -I scripts/aemo_query.py --store STORE --sql FILE.sql [--out result.csv] [--show 20]
    python3 -I scripts/aemo_query.py --store STORE --text "SELECT count(*) FROM dispatchprice"

Saved questions live in data/aemo/queries/. The result is written as CSV with the SQL's SHA-256 and
the store's manifest size beside it, so a figure can be traced to the exact question and data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

import duckdb

from . import store


def run(args) -> int:
    sql = open(args.sql).read() if args.sql else args.text
    if not sql or not sql.strip():
        raise SystemExit("give --sql FILE or --text SQL")
    con = duckdb.connect()
    views = store.create_views(con, args.store)
    t0 = time.perf_counter()
    rel = con.sql(sql)
    rows = rel.fetchall()
    cols = rel.columns
    seconds = time.perf_counter() - t0
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        con.sql(sql).write_csv(args.out)
        meta = {"sql_sha256": hashlib.sha256(sql.encode()).hexdigest(), "rows": len(rows), "seconds": round(seconds, 3),
                "views": views, "manifest_entries": len(store.manifest(args.store))}
        with open(args.out + ".json", "w") as fh:
            json.dump(meta, fh, indent=1)
    print(" | ".join(cols))
    for r in rows[: args.show]:
        print(" | ".join("" if v is None else str(v) for v in r))
    if len(rows) > args.show:
        print(f"... {len(rows)} rows")
    print(f"({seconds:.2f} s)")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--store", required=True)
    p.add_argument("--sql", default="")
    p.add_argument("--text", default="")
    p.add_argument("--out", default="")
    p.add_argument("--show", type=int, default=20)
    return run(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
