#!/usr/bin/env python3
"""Add column types for AEMO table versions to data/aemo/schemas.json, inferred from sample files.

Use a whole month (or at least a whole day) of AEMO's data, so the types see every kind of value.
Versions already listed are left alone unless --replace is given. Only tables in
data/aemo/catalog.json are added.

    python3 -I scripts/aemo_schemas.py FILE.zip [FILE.zip ...] [--replace] [--source "MMSDM Oct 2026"]
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import aemocsv, schema  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("files", nargs="+")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--source", default="", help="what the samples were, for the record")
    a = p.parse_args(argv)
    current = dict(schema.schemas())
    added = []
    with tempfile.TemporaryDirectory() as tmp:
        parts = aemocsv.split(((f, open(f, "rb")) for f in a.files), tmp, want=schema.wanted_irows())
        merged: dict[str, dict] = {}
        for (report, subtype, version, _cols), part in sorted(parts.items()):
            table = schema.table_for_irow(report, subtype)
            key = schema.schema_key(table, version)
            if key in current and not a.replace:
                continue
            types = schema.infer_types(part.path, part.columns)
            m = merged.setdefault(key, {"irow": [report, subtype, version], "columns": {}, "rows": 0})
            for c, t in types.items():
                if c in m["columns"] and m["columns"][c] != t:
                    t = "VARCHAR" if "VARCHAR" in (t, m["columns"][c]) else "DOUBLE"
                m["columns"][c] = t
            m["rows"] += part.rows
        for key, m in merged.items():
            current[key] = {"irow": m["irow"], "columns": m["columns"],
                            "inferred_from": f"{a.source or ', '.join(Path(f).name for f in a.files)} ({m['rows']} rows)"}
            added.append(f"{key}: {len(m['columns'])} columns, {sum(t == 'VARCHAR' for t in m['columns'].values())} text, {m['rows']} rows")
    schema.save_schemas(current)
    print("\n".join(added) or "nothing new")
    return 0


if __name__ == "__main__":
    sys.exit(main())
