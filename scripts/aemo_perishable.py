#!/usr/bin/env python3
"""Command line for scripts/aemo/perishable.py (see its docstring)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import perishable  # noqa: E402

if __name__ == "__main__":
    sys.exit(perishable.main())
