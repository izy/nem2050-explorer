#!/usr/bin/env python3
"""Slider-estimator figures quoted on the reality page until a run backs them (Isaac, 17 December 2026).

The slider estimator prices every stored grid at a setting and takes the cheapest (scripts/slider_estimate.py):
never below the true answer, exact at a stored run. Here it gives an assumption's effect at a record value that
no run has used yet. Two kinds of setting:

- {"nuclear": "csiro", "nuclear_cost": $/MW}: on top of building the first nuclear plants, measured from the
  stored C01 csiro grid, as the C02 cards are;
- {"rez_scale": x, "tx_scale": y}: renewable zone lines and interconnectors scaled separately, measured from
  the estimator's own answer at CSIRO's settings.

Changes are per cent of Renewable 70%'s total yearly cost on the site (site.json's base).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import slider_estimate as se  # noqa: E402
import slider_prices as sp  # noqa: E402


def _scaled(book, systems, rez, tx):
    """The estimator with zone lines and interconnectors scaled separately (CSIRO's prices otherwise)."""
    _, _, txc = sp.conversions(book, {})
    best = None
    for sy in systems.values():
        if sy["role"] != "stored" or sy["set"] != "S0":
            continue
        s = sy["sums"]
        total = se.price_sums(book, {}, s) + (s["rez"] * (rez - 1) + s["tx"] * (tx - 1)) * txc
        rep = se.reported(book, {}, s, total)
        best = rep if best is None else min(best, rep)
    return best


def change_pct(setting: dict) -> float:
    book, data = se.load()
    systems = data["systems"]
    base = json.loads((ROOT / "site" / "data" / "site.json").read_text())["base"]["annual_cost_m"] * 1e6
    if setting.get("nuclear"):
        _, rep, _ = se.estimate_reported(book, systems, setting)
        return (rep - systems["C01:csiro"]["reported"]) / base * 100
    if "rez_scale" in setting:
        return (_scaled(book, systems, setting["rez_scale"], setting["tx_scale"]) - _scaled(book, systems, 1.0, 1.0)) / base * 100
    raise ValueError(f"no estimate for {setting}")


if __name__ == "__main__":
    print(round(change_pct(json.loads(sys.argv[1])), 3))
