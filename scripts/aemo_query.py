#!/usr/bin/env python3
"""Command line for scripts/aemo/query.py (see its docstring)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import query  # noqa: E402

if __name__ == "__main__":
    sys.exit(query.main())
