#!/usr/bin/env python3
"""Command line for scripts/aemo/monthly.py (see its docstring)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import monthly  # noqa: E402

if __name__ == "__main__":
    sys.exit(monthly.main())
