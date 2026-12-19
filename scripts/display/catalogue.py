"""The data site's public files, for "Data for developers" (nemdata/public/developers.html) and /data/version.json.

One entry per kind of file the build may publish (build.SITE_KEYS): its address, what it holds, its main fields,
how far back it goes, when it updates, about how big it is and an example. tests/test_catalogue.py checks that
every kind of file SITE_KEYS allows has an entry, and that the page matches this list.

    python3 -I scripts/display/catalogue.py           # writes the page's list from this file
    python3 -I scripts/display/catalogue.py --check   # says whether the page is up to date
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "nemdata" / "public" / "developers.html"
PAGES = (PAGE, ROOT / "nemdata" / "public" / "publish.html")  # both list the same files
START, END = "<!-- catalogue: written by scripts/display/catalogue.py; edit it there -->", "<!-- /catalogue -->"
VERSION = "1.3.0"
# Date, version, what changed and why. Additions are listed here; a removal is announced a month ahead.
CHANGELOG = [
    ("2026-12-19", "1.0.0", "First listed version: the files the data site's pages use, their names and fields."),
    ("2026-12-19", "1.1.0", "Added /data/generation.json, which changes whenever a build writes files, so a program can tell at a glance whether anything has been rebuilt or corrected."),
    ("2026-12-19", "1.2.0", "Added /data/monthly/<region>.json: every month's prices for a region in one file, for questions over many months."),
    ("2026-12-19", "1.3.0", "/data/monthly/<region>.json gained exact (each month's sums in whole numbers, so any run of months adds up exactly as its days do) and newest_complete_day; it is rewritten by every build. /data/generation.json is kept at most a minute by the data site's own caches."),
]
DAILY = "Daily, at about 6:45 am NEM time (this month and last)"
LIVE = "Every 5 minutes"
EACH_DAY = "Daily, at about 6:45 am NEM time"
MONTHLY = "Monthly, after AEMO publishes the month (usually 2 to 6 weeks after it ends)"

# group, address, example, holds, main fields, from, updates, size, published (False: allowed, not published now)
FILES = [
    ("What's on hand", "/data/index.json", "/data/index.json", "What's on hand: each region's days, each region's months of prices, each interconnector's days, and known gaps in AEMO's records.",
     "regions, prices, links (first, last), gaps", "–", EACH_DAY, "1 KB", True),
    ("What's on hand", "/data/generation.json", "/data/generation.json", "A value that changes whenever a build writes files (a new day, a rebuild or a correction), with when.",
     "generation, at, files_written", "–", EACH_DAY, "1 KB", True),
    ("What's on hand", "/data/status.json", "/data/status.json", "The daily build's own record: the newest complete day, what was written and skipped, and whether AEMO refused a request.",
     "latest_day, latest_day_provisional, written, skipped, files_on_hand, aemo_refusal", "–", EACH_DAY, "1 KB", True),
    ("A day on the grid", "/data/day/<region>/<date>.json", "/data/day/sa/2026-12-17.json", "One region's market day in 5-minute steps: price, demand, net imports, output by fuel (summed from each unit's measured output), charging and pumping, and AEMO's half-hourly rooftop solar estimate.",
     "price ($/MWh); demand (AEMO's scheduled demand, which leaves out smaller non-scheduled generators and rooftop solar), net_imports, charging (MW); output: coal, gas, hydro, wind, solar, battery, other (MW); rooftop_solar.mw (MW, half-hourly, from August 2016); first_interval_end", "1 November 2010", DAILY, "20 KB", True),
    ("A day on the grid", "/data/summary/<region>/<year>.json", "/data/summary/sa/2025.json", "A value per day for a region and year, for charts over months and years: prices, demand, how often prices were below $0, above $300 or at the cap, and energy by fuel.",
     "dates; price_avg, price_weighted, price_high, price_low ($/MWh); price_energy, demand_mwh (MWh); demand_avg, demand_max (MW); intervals, below_0, at_or_below_0, above_300, at_cap (counts of 5-minute intervals); mwh: each fuel, charging, net_imports, rooftop (MWh); caps", "July 2009 (prices); November 2010 (the rest)", "Daily (this year)", "50 KB", True),
    ("Prices", "/data/price/<region>/<month>.json", "/data/price/sa/2026-11.json", "One region's month of daily prices: the plain average, highest and lowest 5-minute price, the price weighted by native demand with the energy it weights by, and how often prices were below $0 or at or below $0.",
     "first_day, days; avg5, max5, min5, weighted ($/MWh, weighted by native demand as the AER and AEMO weight it); energy (native demand, MWh); below_0, at_or_below_0 (5-minute intervals, counted before rounding)", "July 2009", DAILY, "2 KB", True),
    ("Prices", "/data/monthly/<region>.json", "/data/monthly/sa.json", "Every month's prices for a region in one file: the price weighted by demand, the plain average, the highest and lowest 5-minute price, and how often prices were below $0.",
     "months, days; weighted, average, highest, lowest ($/MWh); energy (native demand, MWh); below_0, at_or_below_0 (5-minute intervals), counted_days; pending (days whose weighted price is still to come); exact (the same sums in whole numbers of cents and tenths of a MWh, so any run of months adds up exactly as its days do); newest_complete_day", "July 2009", DAILY, "40 KB", True),
    ("Power flows", "/data/link/<interconnector>/<date>.json", "/data/link/v-sa/2026-12-17.json", "One interconnector's market day in 5-minute steps: AEMO's flow, its export and import limits, and the price at each end.",
     "from, to; flow (MW, above zero from the first region to the second); export_limit, import_limit (MW); price_from, price_to ($/MWh)", "July 2009", DAILY, "10 KB", True),
    ("Live", "/data/live/now.json", "/data/live/now.json", "The grid right now: each region's latest 5-minute price, demand and net imports, and output by fuel about every 10 minutes. Without figures once they're too old.",
     "price_demand (per region), mix, label", "18 December 2026", LIVE, "1 KB", True),
    ("Live", "/data/live/day/<region>/<date>.json", "/data/live/day/sa/2026-12-19.json", "Today so far for one region, from midnight NEM time, as AEMO first publishes it; kept 31 days. Same fields as the day files, without rooftop solar.",
     "as the day files; label, updated_at", "18 December 2026", LIVE, "15 KB", True),
    ("Live", "/data/live/link/<interconnector>/<date>.json", "/data/live/link/v-sa/2026-12-19.json", "Today so far for one interconnector, as AEMO first publishes it; kept 31 days. Same fields as the link files.",
     "as the link files; label, live, updated_at", "19 December 2026", LIVE, "8 KB", True),
    ("Live", "/data/live/status.json", "/data/live/status.json", "The live panel's own record: when it last read AEMO's files, any refusal or pause, and how many readings it kept or filled in.",
     "checked_at, paused, refusals, last_refusal, kept, filled", "18 December 2026", LIVE, "1 KB", True),
    ("Live", "/data/live/units.json", "/data/live/units.json", "The units the live panel adds up, with the fuel each is counted under.",
     "units: unit code → [region, fuel, kind]", "18 December 2026", EACH_DAY, "30 KB", True),
    ("Live", "/data/live/off.json", "/data/live/off.json", "Present only while the live panel is switched off, saying so.", "note", "–", "When switched", "small", False),
    ("Bids", "/data/bids/units.json", "/data/bids/units.json", "Every unit with bids: AEMO's unit code, station, region, fuel and kind, the company as at its newest month, and the months on hand.",
     "units: duid, station, region, fuel, type, company, first, last, missing", "July 2009", DAILY, "130 KB", True),
    ("Bids", "/data/bids/unit/<unit>/<month>.json", "/data/bids/unit/adpba1/2026-11.json", "One unit's month of final bids: each day's band prices, the megawatts offered in each band every 5 minutes, its maximum availability and AEMO's dispatch target.",
     "bids (by direction: band prices per trading day, MW per band, availability); target (MW); price_file", "July 2009 (no final bids March 2021 to July 2024)", DAILY, "100 KB", True),
    ("Bids", "/data/bids/price/<region>/<month>.json", "/data/bids/price/sa/2026-11.json", "A region's 5-minute prices for the month, for the bid pages, and its trading prices.",
     "price, trading_price ($/MWh); first_interval_end", "July 2009", DAILY, "50 KB", True),
    ("Bids", "/data/bids/stats/<month>.json", "/data/bids/stats/2026-11.json", "A month's statistics added up from the bid files: each unit's and company's energy dispatched, average price received and capacity on offer by price range, and capacity on offer by hour.",
     "ranges; units; companies (energy_mwh, avg_price_received, offered_mw by range); offered_by_hour", "July 2009", DAILY, "300 KB", True),
    ("Bids", "/data/bids/stats/index.json", "/data/bids/stats/index.json", "The months of statistics on hand and the price ranges used.", "months, ranges, newest_covers", "July 2009", DAILY, "1 KB", True),
    ("Bids", "/data/bids/stats/series.json", "/data/bids/stats/series.json", "Capacity on offer by price range for every month, by fuel and region.", "months, ranges, series", "July 2009", DAILY, "400 KB", True),
    ("Who set the price", "/data/setters/<month>.json", "/data/setters/2026-11.json", "How often each fuel's offers set each region's price in the month, by hour, with the average price offered.",
     "regions: intervals, share, by_hour, avg_offer; groups, labels", "July 2009", MONTHLY, "10 KB", True),
    ("Who set the price", "/data/setters/day/<region>/<month>.json", "/data/setters/day/sa/2026-11.json", "Which fuels' offers set a region's price in each 5 minutes of each day of the month, as compact codes.",
     "codes (two characters per 5-minute interval), groups, labels", "July 2009", MONTHLY, "20 KB", True),
    ("Who set the price", "/data/setters/index.json", "/data/setters/index.json", "The months on hand.", "months, newest", "July 2009", MONTHLY, "2 KB", True),
    ("Who set the price", "/data/setters/series.json", "/data/setters/series.json", "Each fuel's share of the times it set each region's price, every month.", "months, groups, labels, series", "July 2009", MONTHLY, "140 KB", True),
    ("What's built", "/data/record/built.json", "/data/record/built.json", "Capacity that first sent power to the grid each year, by kind of plant, with each unit.", "kinds, labels, by_year (MW); units: duid, station, region, kind, capacity_mw, added_mw, first_generated", "2011", MONTHLY, "50 KB", True),
    ("What's built", "/data/record/running.json", "/data/record/running.json", "How hard each kind of plant ran: capacity factor, time generating and capacity, by year and financial year, with gas split by technology.",
     "by_year, by_financial_year, gas_by_technology", "2011", MONTHLY, "60 KB", True),
    ("What's built", "/data/record/stopped.json", "/data/record/stopped.json", "Units that have stopped sending power, with when.", "kinds, labels; units: duid, station, region, kind, capacity_mw, last_generated", "2011", MONTHLY, "10 KB", True),
    ("What's built", "/data/record/curtailment.json", "/data/record/curtailment.json", "Wind and solar farms' output curtailed: what they could have produced (AEMO's forecast, or what they offered if lower) less AEMO's dispatch targets, by region, year and month. Network limits and offers together.",
     "by_year, by_financial_year, nem_by_month: available_gwh, curtailed_gwh, curtailed_pct", "September 2023", MONTHLY, "20 KB", True),
    ("What's built", "/data/ask/stations/<year>.json", "/data/ask/stations/2025.json", "Each station's energy sent out in the year, by kind of plant and region.", "year, months, complete; stations: id, name, region, kinds, gwh, n_on (intervals sending out 1 MW or more) of n", "2011", MONTHLY, "20 KB", True),
    ("What's built", "/data/ask/fleet.json", "/data/ask/fleet.json", "Each region's wind and solar farm capacity from each date it changed.", "fleet (region, kind: [date, MW])", "2011", MONTHLY, "10 KB", True),
    ("Held", "/data/ask/region/<region>/<year>.json", "/data/ask/region/sa/2025.json", "The question box's tables. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("Held", "/data/ask/link/<interconnector>/<year>.json", "/data/ask/link/v-sa/2025.json", "The question box's interconnector tables. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("Held", "/data/ask/index.json", "/data/ask/index.json", "The question box's list. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("What's on hand", "/data/audit/latest.json", "/data/audit/latest.json", "The newest automatic audit of these files: whether every day is accounted for, whether each region's output, imports and charging balance with demand, whether prices and flows stay within their limits, and whether the files agree with each other.",
     "checks: coverage, balance, limits, nulls, agreement (each with pass and counts); pass", "19 December 2026", EACH_DAY, "10 KB", True),
    ("What's on hand", "/data/audit/<date>.json", "/data/audit/2026-12-18.json", "Each day's audit, kept.", "as latest.json", "19 December 2026", EACH_DAY, "10 KB", True),
    ("Images", "/data/img/day/latest.png", "/data/img/day/latest.png", "Output by fuel across the NEM on the newest complete day, for sharing.", "1200 by 630 pixels", "–", EACH_DAY, "100 KB", True),
    ("Images", "/data/img/setters/latest.png", "/data/img/setters/latest.png", "Which fuels' offers set the price across the NEM in the newest month, for sharing.", "1200 by 630 pixels", "–", MONTHLY, "100 KB", True),
    ("Images", "/data/img/setters/<month>.png", "/data/img/setters/2015-06.png", "The same for any month.", "1200 by 630 pixels", "July 2009", MONTHLY, "100 KB", True),
]


def version_doc() -> dict:
    """/data/version.json: the version, the changelog and the list of files."""
    return {"version": VERSION, "changelog": [{"date": d, "version": v, "change": c} for d, v, c in CHANGELOG],
            "files": [{"address": a, "example": e, "holds": h, "fields": f, "from": fr, "updates": u, "size": sz}
                      for _g, a, e, h, f, fr, u, sz, pub in FILES if pub],
            "time": "NEM time (AEST, no daylight saving)", "page": "https://nemdata.gencost2050.au/developers"}


def render() -> str:
    e = html.escape
    out, group = [START], None
    for g, a, ex, holds, fields, frm, upd, size, pub in FILES:
        if not pub:
            continue
        if g != group:
            if group is not None:
                out.append("      </tbody>\n    </table>\n    </div>")
            group = g
            out.append(f'    <h3 class="now-h2">{e(g)}</h3>\n    <div class="tablewrap">\n    <table class="pointtable filetable">\n'
                       '      <thead><tr><th scope="col">File</th><th scope="col">What it holds</th></tr></thead>\n      <tbody>')
        out.append(f'        <tr><th scope="row"><code>{e(a)}</code><br><a href="{e(ex)}">Example</a> · about {e(size)}</th>'
                   f'<td>{e(holds)}<br><span class="muted">Fields: {e(fields)}.{f" From {e(frm)}." if frm != "–" else ""} Updates: {e(upd)}.</span></td></tr>')
    out.append("      </tbody>\n    </table>\n    </div>")
    out.append(END)
    return "\n".join(out)


def main(argv: list[str]) -> int:
    stale = []
    for page in PAGES:
        text = page.read_text(encoding="utf-8")
        a, b = text.index(START), text.index(END) + len(END)
        new = text[:a] + render() + text[b:]
        if new != text:
            stale.append(page)
            if "--check" not in argv:
                page.write_text(new, encoding="utf-8")
    if "--check" in argv:
        print("up to date: nothing to change" if not stale else f"out of date: run scripts/display/catalogue.py ({', '.join(p.name for p in stale)})")
        return 0 if not stale else 1
    print(f"written: {', '.join(str(p.relative_to(ROOT)) for p in stale) or 'nothing to change'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
