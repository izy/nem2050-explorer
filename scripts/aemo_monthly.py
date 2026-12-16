#!/usr/bin/env python3
"""Command line for scripts/aemo/monthly.py (see its docstring)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import monthly  # noqa: E402

if __import__("os").environ.get("R2_ACCESS_KEY_ID"):
    # On a runner with the bucket: a placeholder with no coverage entry is fetched to compute it.
    from aemo import r2, store  # noqa: E402
    _bucket = r2.R2Bucket.from_env()
    store.FETCH = lambda rel, path: _bucket.download(rel, path)

if __name__ == "__main__":
    sys.exit(monthly.main())
