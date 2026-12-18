#!/usr/bin/env python3
"""Command line for scripts/display/bids.py (see its docstring).

    python3 -I scripts/display_bids.py --months recent|last13|YYYY-MM[..YYYY-MM] --store STORE --out OUT
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from display import bids  # noqa: E402

if __name__ == "__main__":
    sys.exit(bids.main())
