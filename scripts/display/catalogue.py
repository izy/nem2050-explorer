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
PAGES = (PAGE,)  # What we publish points here for the files
START, END = "<!-- catalogue: written by scripts/display/catalogue.py; edit it there -->", "<!-- /catalogue -->"
VERSION = "1.24.0"
# Date, version, what changed and why. Additions are listed here; a removal is announced a month ahead.
CHANGELOG = [
    ("2026-12-19", "1.0.0", "First listed version: the files the data site's pages use, their names and fields."),
    ("2026-12-19", "1.1.0", "Added /data/generation.json, which changes whenever a build writes files, so a program can tell at a glance whether anything has been rebuilt or corrected."),
    ("2026-12-19", "1.2.0", "Added /data/monthly/<region>.json: every month's prices for a region in one file, for questions over many months."),
    ("2026-12-19", "1.3.0", "/data/monthly/<region>.json gained exact (each month's sums in whole numbers, so any run of months adds up exactly as its days do) and newest_complete_day; it is rewritten by every build. /data/generation.json is kept at most a minute by the data site's own caches."),
    ("2026-12-21", "1.4.0", "Added /data/bids/stack/<region>/<day>.json: every unit's bids, dispatch targets and the price for one region and day in one file, for a region's bid stack at any interval."),
    ("2026-12-21", "1.5.0", "Added /data/setters/units/<region>/<month>.json: which units' offers set the price in each 5 minutes; /data/setters/<month>.json gained counts by unit and by company (units, companies, unit_info)."),
    ("2026-12-21", "1.6.0", "Added /data/summary/link/<interconnector>/<year>.json: a value per day for each interconnector (time and energy each way, largest flows, time at a limit)."),
    ("2026-12-22", "1.7.0", "Added /data/summary/spikes/<region>/<year>.json: every day of a year with a 5-minute price above $300, its highest price and each interval above $300."),
    ("2026-12-22", "1.7.1", "The newest whole day is on hand from midnight, from the figures collected during the day, until the morning's update: its files carry first_figures, provisional, provisional_note and output_step, /data/index.json names those days in first_figures, and /data/status.json gives newest_day. Day files gained output_timing: output is AEMO's reading at the start of each 5-minute interval."),
    ("2026-12-22", "1.8.0", "Added /data/emissions/<region>/<month>.json and /data/summary/emissions/<region>/<year>.json: estimated emissions from power stations by fuel, every 5 minutes and each day. Added /data/summary/revenue/<region>/<year>.json: what each fuel earned from the energy market each day."),
    ("2026-12-23", "1.8.2", "/data/live/day/<region>/<date>.json: output by fuel every 5 minutes (it was about every 10), and output_minutes says how far apart the latest readings are; a day of first figures carries output_step only where some of its output was read about every 10 minutes."),
    ("2026-12-23", "1.9.0", "Bids for March 2021 to July 2024 added: /data/bids/unit, price, stack and stats now cover every month from July 2009. AEMO's monthly archive has no final bids for those months, so they are rebuilt from its record of every bid and rebid; their files carry rebuilt: true. In /data/bids/units.json and /data/bids/stats/series.json, gap is now empty and rebuilt names the months. August 2024's offered_mw rises by about 0.6%: its first four hours belong to July's last trading day and were counted as nothing offered."),
    ("2026-12-23", "1.11.0", "Added /data/live/units/<region>/<date>.json (every unit's output every 5 minutes) and /data/live/frequency/<region>/<date>.json (the prices of the ten frequency services every 5 minutes), a few minutes after each interval, from 22 December 2026 and for the last 31 days."),
    ("2026-12-23", "1.12.0", "/data/live/day/<region>/<date>.json gained rooftop_solar, as the day files have it: AEMO's estimate for each half hour, out about 35 minutes after it ends; rooftop_solar.to is how far it goes, and a half hour not out yet is null. The day files (/data/day/...) have it from the next morning, marked first_published, until AEMO's monthly archive replaces it."),
    ("2026-12-23", "1.13.0", "Added /data/live/notices/<date>.json: AEMO's market notices made that day, in its own words, a few minutes after each, from 22 December 2026."),
    ("2026-12-23", "1.14.0", "Added /data/live/limits/<date>.json: the network and system limits binding in each 5 minutes, a few minutes after each interval, from 22 December 2026 and for the last 31 days; and /data/constraints/words.json, AEMO's words for each constraint."),
    ("2026-12-23", "1.15.0", "Added /data/rebids/unit/<unit>/<date>.json and /data/rebids/region/<region>/<date>.json: every offer and rebid lodged for a trading day, with when it was lodged, the company's stated reason, the band prices and what it changed, from the trading day of 22 December 2026; and /data/rebids/index.json, the trading days on hand."),
    ("2026-12-23", "1.16.0", "Added /data/live/forecast/<region>.json: AEMO's newest forecast of a region's price, demand, net imports, wind and solar farm output for every half hour of the next 16 to 40 hours."),
    ("2026-12-23", "1.17.0", "Added /data/curtailed/<region>/<month>.json and <year>.json: wind and solar farm output curtailed, every 5 minutes and each day, from June 2014; /data/dollars/cpi.json: the consumer price index each quarter; and /data/projects/nem.json: expected closures and new projects, from AEMO's lists. Registered capacity in /data/record, /data/ask/fleet.json and /data/bids/stats is now each unit's own as AEMO registers it: before, some units were counted twice (Sapphire Wind Farm as 540 MW, now 270 MW)."),
    ("2026-12-23", "1.18.0", "Added /data/records/<region>.json: each state's highs and lows; /data/forecasts/<region>/<month>.json: AEMO's past forecasts of price and demand beside what happened, from December 2024; and /data/rebids/region/<region>/<date>.json for every trading day from 1 July 2009 to 30 November 2026 (those days have no MW by band for each interval, and no file for each unit)."),
    ("2026-12-23", "1.19.0", "Added /data/weather/<region>/<year>.json: hourly temperature at one place in or near each state's capital, a weather model's estimate (ERA5, from Open-Meteo.com), about six days behind."),
    ("2026-12-23", "1.20.0", "/data/live/forecast/<region>.json gained rooftop_solar: AEMO's forecast of rooftop solar for each half hour, with the time AEMO made it."),
    ("2026-12-23", "1.21.0", "Added /data/units/output/<region>/<date>.json and /data/units/output/month/<region>/<month>.json: every unit's measured output from November 2010; and /data/frequency/<region>/<month>.json and <year>.json: the prices of the ten frequency services from July 2009. /data/constraints/<day>.json now covers every day from July 2009."),
    ("2026-12-24", "1.22.0", "Added /data/summary/used/<year>.json: estimated emissions of the power each state used, power from other states counted, each day from December 2010."),
    ("2026-12-26", "1.23.0", "Added /data/services/<year>.json and /data/services/days/<region>/<year>.json: what each unit was enabled for in each of the ten frequency services and about what it earned, from July 2009."),
    ("2026-12-30", "1.24.0", "/data/summary/<region>/<year>.json: rooftop solar for the month in progress, from AEMO's estimate as first published; rooftop_first_published lists those days, until AEMO's monthly archive has them."),
]
DAILY = "Daily, by about 5:30 am NEM time (this month and last)"
LIVE = "Every 5 minutes"
HALF_HOURLY = "Every half hour"
REBIDS = "Daily, by about 7 am NEM time"
EACH_DAY = "Daily, by about 5:30 am NEM time"
MORNING = "Daily, by about 8 am NEM time"
MONTHLY = "Monthly, after AEMO publishes the month (usually 2 to 6 weeks after it ends)"

# group, address, example, holds, main fields, from, updates, size, published (False: allowed, not published now)
FILES = [
    ("What's on hand", "/data/index.json", "/data/index.json", "The days, months and interconnectors on hand, and gaps in AEMO's records.",
     "regions, prices, links (first, last), gaps; first_figures: the newest days whose figures are AEMO's first ones, where there are any", "–", EACH_DAY, "1 KB", True),
    ("What's on hand", "/data/generation.json", "/data/generation.json", "Changes whenever anything is updated.",
     "generation, at, files_written", "–", EACH_DAY, "1 KB", True),
    ("What's on hand", "/data/status.json", "/data/status.json", "The newest complete day, and when the files were last updated.",
     "latest_day (the newest day the daily update brought in), latest_day_provisional; newest_day where a newer whole day is on hand from the figures collected during the day; written, skipped, files_on_hand, aemo_refusal", "–", EACH_DAY, "1 KB", True),
    ("A day on the grid", "/data/day/<region>/<date>.json", "/data/day/sa/2026-12-17.json", "A day in 5-minute steps: price, demand, net imports, output by fuel and rooftop solar.",
     "price ($/MWh, rounded to the cent, so 0 can be a small amount above or below $0); demand (AEMO's scheduled demand, which leaves out smaller non-scheduled generators and rooftop solar), net_imports, charging (MW); output: coal, gas, hydro (with pumped hydro's generation), wind, solar, battery, other (MW; output and charging are AEMO's readings at the start of each interval); rooftop_solar.mw (MW, half-hourly, from August 2016); first_interval_end; provisional and first_figures while the figures are AEMO's first ones", "1 November 2010", DAILY, "20 KB", True),
    ("A day on the grid", "/data/summary/<region>/<year>.json", "/data/summary/sa/2025.json", "A value per day for a year: prices, demand and energy by fuel.",
     "dates; price_avg, price_weighted, price_high, price_low ($/MWh); price_energy, demand_mwh (MWh); demand_avg, demand_max (MW); intervals, below_0, at_or_below_0, above_300, at_cap (counts of 5-minute intervals); mwh: each fuel, charging, net_imports, rooftop (MWh); rooftop_first_published (the days whose rooftop figure is AEMO's first estimate); caps", "July 2009 (prices); November 2010 (the rest)", "Daily (this year)", "50 KB", True),
    ("Prices", "/data/summary/revenue/<region>/<year>.json", "/data/summary/revenue/sa/2025.json", "Estimated energy market revenue by fuel a day, for a year, and what charging and pumping paid.",
     "dates; revenue: each fuel ($); energy_mwh: each fuel; charging_paid ($), charging_mwh; intervals; estimates, before contracts, loss factors, fees, frequency services and what stations use themselves", "November 2010", "Daily (this year)", "50 KB", True),
    ("Network limits", "/data/constraints/<day>.json", "/data/constraints/2026-12-20.json", "The network and system limits that were binding in each 5-minute interval of a day, with AEMO's description of each.",
     "constraints: id, description, limit type, reason; intervals: 288 lists of [index in constraints, marginal value ($/MWh), limit, dispatched, violated by], the largest marginal value first", "July 2009", "Daily", "Up to 300 KB", True),
    ("Network limits", "/data/constraints/words.json", "/data/constraints/words.json", "AEMO's words for each constraint that has bound lately.", "constraints: id → [description, limit type, reason]", "–", DAILY, "300 KB", True),
    ("Emissions", "/data/emissions/<region>/<month>.json", "/data/emissions/sa/2026-06.json", "Estimated emissions from power stations by fuel, every 5 minutes.",
     "coal, gas, other (tonnes of CO2-e an hour; null where AEMO's records lack output); sent_out_mw (power stations' output less what they use themselves, batteries left out); factors_from (the registration snapshot the factors came from)", "December 2010", DAILY, "250 KB", True),
    ("Emissions", "/data/summary/emissions/<region>/<year>.json", "/data/summary/emissions/sa/2026.json", "Estimated emissions a value per day for a year, by fuel, with the output they came with.",
     "dates; coal_t, gas_t, other_t (tonnes of CO2-e); sent_out_mwh (power stations' output less what they use themselves, batteries left out); intervals; factors_from (each month's registration snapshot)", "December 2010", "Daily (this year)", "10 KB", True),
    ("Emissions", "/data/summary/used/<year>.json", "/data/summary/used/2026.json", "Estimated emissions of the power each state used, a value per day for a year: power from other states counted, power sent to them left out.",
     "dates, intervals (how many of the day's 288 it counts), states: used_t, from_imports_t (tonnes of CO2-e), used_mwh, made_t, sent_out_mwh", "December 2010", MORNING, "up to 60 KB", True),
    ("Prices", "/data/summary/spikes/<region>/<year>.json", "/data/summary/spikes/sa/2025.json", "Every day of a year with a 5-minute price above $300: its highest price and each interval above $300.",
     "dates; highest ($/MWh); intervals ([index, price], index 0 the 5 minutes ending 00:05)", "July 2009", "Daily (this year)", "20 KB", True),
    ("Prices", "/data/price/<region>/<month>.json", "/data/price/sa/2026-11.json", "Each day's plain average, weighted, highest and lowest price.",
     "first_day, days; avg5, max5, min5, weighted ($/MWh, weighted by native demand as the AER and AEMO weight it); energy (native demand, MWh); below_0, at_or_below_0 (5-minute intervals, counted before rounding)", "July 2009", DAILY, "2 KB", True),
    ("Prices", "/data/monthly/<region>.json", "/data/monthly/sa.json", "Every month's prices in one file.",
     "months, days; weighted, average, highest, lowest ($/MWh); energy (native demand, MWh); below_0, at_or_below_0 (5-minute intervals), counted_days; pending (days whose weighted price is still to come); exact (the same sums in whole numbers of cents and tenths of a MWh, so any run of months adds up exactly as its days do); newest_complete_day", "July 2009", DAILY, "40 KB", True),
    ("Power flows", "/data/link/<interconnector>/<date>.json", "/data/link/v-sa/2026-12-17.json", "A day's flow, limits and end prices in 5-minute steps.",
     "from, to; flow (MW, above zero from the first region to the second); export_limit, import_limit (MW); price_from, price_to ($/MWh)", "July 2009", DAILY, "10 KB", True),
    ("Power flows", "/data/summary/link/<interconnector>/<year>.json", "/data/summary/link/v-sa/2025.json", "A value per day for a year: time and energy each way, largest flows, time at a limit.",
     "from, to, dates; intervals, to_intervals, from_intervals, still_intervals, at_limit_to, at_limit_from, held_to, held_from (counts of 5-minute intervals); mwh_to, mwh_from (MWh); max_to, max_from (MW)", "July 2009", "Daily (this year)", "40 KB", True),
    ("Live", "/data/live/now.json", "/data/live/now.json", "The grid right now.",
     "price_demand (per region), mix, label", "18 December 2026", LIVE, "1 KB", True),
    ("Live", "/data/live/day/<region>/<date>.json", "/data/live/day/sa/2026-12-19.json", "Today so far for a region.",
     "as the day files; label, output_minutes, updated_at; rooftop_solar.to, the end of the newest half hour estimated", "18 December 2026", LIVE, "15 KB", True),
    ("Live", "/data/live/link/<interconnector>/<date>.json", "/data/live/link/v-sa/2026-12-19.json", "Today so far for an interconnector.",
     "as the link files; label, live, updated_at", "19 December 2026", LIVE, "8 KB", True),
    ("Live", "/data/live/units/<region>/<date>.json", "/data/live/units/sa/2026-12-23.json", "Every unit's output, every 5 minutes, a few minutes after each reading. The last 31 days.",
     "units: unit → MW per 5-minute interval; about: unit → fuel, kind; label, updated_at", "22 December 2026", LIVE, "150 KB", True),
    ("Live", "/data/live/frequency/<region>/<date>.json", "/data/live/frequency/sa/2026-12-23.json", "The prices of the ten frequency services, every 5 minutes. The last 31 days.",
     "prices: service → $/MW for an hour, per 5-minute interval; label, updated_at", "22 December 2026", LIVE, "20 KB", True),
    ("Live", "/data/live/notices/<date>.json", "/data/live/notices/2026-12-23.json", "AEMO's market notices, in its own words, a few minutes after each.",
     "notices: id, created, type, type_words, reference, text; label, updated_at", "22 December 2026", LIVE, "50 KB", True),
    ("Live", "/data/live/limits/<date>.json", "/data/live/limits/2026-12-23.json", "The network and system limits binding in each 5 minutes, a few minutes after. The last 31 days.",
     "constraints: [id, description, limit type, reason]; intervals: per 5-minute interval, [index in constraints, marginal value, limit, dispatched, violated by]; null where not on hand", "22 December 2026", LIVE, "300 KB", True),
    ("Live", "/data/live/forecast/<region>.json", "/data/live/forecast/sa.json", "AEMO's newest forecast of a region's price, demand and rooftop solar, every half hour for the next 16 to 40 hours.",
     "made_at; interval_ends (the end of each half hour); price ($/MWh); demand, net_imports, wind, solar (MW); rooftop_solar (made_at, first_interval_end, mw: one a half hour, or null when none is on hand); label, updated_at", "The newest only", HALF_HOURLY, "5 KB", True),
    ("Live", "/data/live/status.json", "/data/live/status.json", "When the live figures were last read from AEMO.",
     "checked_at, paused, refusals, last_refusal, kept, filled", "18 December 2026", LIVE, "1 KB", True),
    ("Live", "/data/live/units.json", "/data/live/units.json", "The units in the live figures, with each one's fuel.",
     "units: unit code → [region, fuel, kind]", "18 December 2026", EACH_DAY, "30 KB", True),
    ("Live", "/data/live/off.json", "/data/live/off.json", "Present only while the live panel is switched off, saying so.", "note", "–", "When switched", "small", False),
    ("Bids", "/data/bids/units.json", "/data/bids/units.json", "Every unit with bids: station, region, fuel, company and months on hand.",
     "units: duid, station, region, fuel, type, company, first, last, missing", "July 2009", DAILY, "130 KB", True),
    ("Bids", "/data/bids/unit/<unit>/<month>.json", "/data/bids/unit/adpba1/2026-11.json", "One unit's month of final bids and dispatch targets.",
     "bids (by direction: band prices per trading day, MW per band, availability); target (MW); price_file; rebuilt (true for March 2021 to July 2024)", "July 2009", DAILY, "100 KB", True),
    ("Bids", "/data/bids/price/<region>/<month>.json", "/data/bids/price/sa/2026-11.json", "A region's 5-minute and trading prices for the month.",
     "price, trading_price ($/MWh); first_interval_end", "July 2009", DAILY, "50 KB", True),
    ("Bids", "/data/bids/stack/<region>/<day>.json", "/data/bids/stack/sa/2026-12-15.json", "Every unit's bids and dispatch targets in a region for a day, with the price.",
     "units (unit, station, company, fuel, kind, bids by direction: band prices per trading day, change points; target); price; rebuilt (true for March 2021 to July 2024)", "July 2009", DAILY, "250 KB", True),
    ("Bids", "/data/rebids/unit/<unit>/<date>.json", "/data/rebids/unit/er01/2026-12-22.json", "Every offer and rebid one unit lodged for a trading day (4 am to 4 am), with the company's stated reason.",
     "prices (by direction: each set of ten band prices); offers, in the order lodged: at, kind (DAILY or REBID), reason, category, event, aware, decision; for GEN and LOAD: prices (which set) and changed ([first interval, last, maximum availability, MW in bands 1 to 10]; interval 1 ends 04:05); also_changed", "22 December 2026", REBIDS, "150 KB", True),
    ("Bids", "/data/rebids/region/<region>/<date>.json", "/data/rebids/region/sa/2026-12-22.json", "Every offer and rebid lodged for a trading day in a region, in the order lodged. 20 October 2025 and 1 to 21 December 2026 aren't on hand.",
     "units (station, company, fuel, type, band prices); reasons; offers: a row each, its values named in columns", "July 2009", REBIDS, "2 MB", True),
    ("Bids", "/data/rebids/index.json", "/data/rebids/index.json", "The trading days with rebids on hand.", "trading_days", "July 2009", REBIDS, "80 KB", True),
    ("Bids", "/data/bids/stats/<month>.json", "/data/bids/stats/2026-11.json", "A month's energy dispatched, prices received and capacity offered, by unit and company.",
     "ranges; units; companies (energy_mwh, avg_price_received, offered_mw by range); offered_by_hour", "July 2009", DAILY, "300 KB", True),
    ("Bids", "/data/bids/stats/index.json", "/data/bids/stats/index.json", "The months on hand.", "months, ranges, newest_covers", "July 2009", DAILY, "1 KB", True),
    ("Bids", "/data/bids/stats/series.json", "/data/bids/stats/series.json", "Capacity offered by price range, every month.", "months, ranges, series", "July 2009", DAILY, "400 KB", True),
    ("Who set the price", "/data/setters/<month>.json", "/data/setters/2026-11.json", "How often each fuel set each region's price in a month.",
     "regions: intervals, share, by_hour, avg_offer; groups, labels", "July 2009", MONTHLY, "10 KB", True),
    ("Who set the price", "/data/setters/day/<region>/<month>.json", "/data/setters/day/sa/2026-11.json", "Which fuel set the price in each 5 minutes.",
     "codes (two characters per 5-minute interval), groups, labels", "July 2009", MONTHLY, "20 KB", True),
    ("Who set the price", "/data/setters/units/<region>/<month>.json", "/data/setters/units/sa/2026-11.json", "Which units' offers set the price in each 5 minutes.",
     "days: per interval [unit, offer price, gen or load]; units: unit → [station, company, fuel]", "July 2009", MONTHLY, "300 KB", True),
    ("Who set the price", "/data/setters/index.json", "/data/setters/index.json", "The months on hand.", "months, newest", "July 2009", MONTHLY, "2 KB", True),
    ("Who set the price", "/data/setters/series.json", "/data/setters/series.json", "Each fuel's share of setting the price, every month.", "months, groups, labels, series", "July 2009", MONTHLY, "140 KB", True),
    ("What's built", "/data/record/built.json", "/data/record/built.json", "Capacity added each year, by kind of plant and unit.", "kinds, labels, by_year (MW); units: duid, station, region, kind, capacity_mw, added_mw, first_generated", "2011", MONTHLY, "50 KB", True),
    ("What's built", "/data/record/running.json", "/data/record/running.json", "How hard each kind of plant ran, by year.",
     "by_year, by_financial_year, gas_by_technology", "2011", MONTHLY, "60 KB", True),
    ("What's built", "/data/record/stopped.json", "/data/record/stopped.json", "Units that have stopped, with when.", "kinds, labels; units: duid, station, region, kind, capacity_mw, last_generated", "2011", MONTHLY, "10 KB", True),
    ("What's built", "/data/record/curtailment.json", "/data/record/curtailment.json", "Wind and solar output curtailed, by region, year and month.",
     "by_year, by_financial_year, nem_by_month: available_gwh, curtailed_gwh, curtailed_pct", "September 2023", MONTHLY, "20 KB", True),
    ("What's built", "/data/ask/stations/<year>.json", "/data/ask/stations/2025.json", "Each station's energy sent out in a year.", "year, months, complete; stations: id, name, region, kinds, gwh, n_on (intervals sending out 1 MW or more) of n", "2011", MONTHLY, "20 KB", True),
    ("What's built", "/data/ask/fleet.json", "/data/ask/fleet.json", "Each region's wind and solar capacity over time.", "fleet (region, kind: [date, MW])", "2011", MONTHLY, "10 KB", True),
    ("Held", "/data/ask/region/<region>/<year>.json", "/data/ask/region/sa/2025.json", "The question box's tables. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("Held", "/data/ask/link/<interconnector>/<year>.json", "/data/ask/link/v-sa/2025.json", "The question box's interconnector tables. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("Held", "/data/fives/<region>/<series>/<year>.json", "/data/fives/sa/price/2026.json", "A year of one 5-minute figure, for the MCP server's interval_stats. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/fives/unit/<unit>/<month>.json", "/data/fives/unit/er01/2026-11.json", "A month of one unit's 5-minute output, for the same tool. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/stops/<year>.json", "/data/stops/2026.json", "Coal units' sudden stops, for the MCP server's sudden_stops. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/outages/planned.json", "/data/outages/planned.json", "What generators have told AEMO about the months ahead, for the MCP server's planned_outages. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/losses/factors.json", "/data/losses/factors.json", "Marginal loss factors, for the MCP server's loss_factors. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/limits/<month>.json", "/data/limits/2026-11.json", "How often each limit bound in a month, for the MCP server's network_limits. Not listed until it is live.", "–", "–", "–", "–", False),
    ("Held", "/data/farms/<month>.json", "/data/farms/2026-11.json", "Each wind and solar farm's curtailment by day, for the MCP server's curtailment. Not listed until it is live.", "–", "–", "–", "–", False),
    ("Held", "/data/opdemand/<region>/<year>.json", "/data/opdemand/vic/2026.json", "AEMO's operational demand, for the MCP server's interval_stats. Not listed until its tool is live.", "–", "–", "–", "–", False),
    ("Held", "/data/ask/index.json", "/data/ask/index.json", "The question box's list. Not published while it is on hold.", "–", "–", "–", "–", False),
    ("Each unit's output", "/data/units/output/<region>/<date>.json", "/data/units/output/sa/2026-11-18.json", "Every unit's measured output on a past day, every 5 minutes, from AEMO's records.",
     "units: unit → MW per 5-minute interval, one decimal, null where there is no reading; about: unit → fuel, kind, station; label; note (where AEMO's records lack part of the day, or the figures are early); provisional (early days only)", "1 November 2010", MORNING, "160 KB", True),
    ("Each unit's output", "/data/units/output/month/<region>/<month>.json", "/data/units/output/month/sa/2026-11.json", "Each unit's output day by day for a month: MWh, highest and lowest reading.",
     "dates; days_held; units: unit → fuel, kind, station, out_mwh, used_mwh, highest_mw, lowest_mw, readings (a value for each of dates); provisional_days", "November 2010", MORNING, "140 KB", True),
    ("Prices", "/data/frequency/<region>/<month>.json", "/data/frequency/sa/2026-11.json", "The prices of the ten frequency services, every 5 minutes of a month.",
     "prices (service: $/MW for an hour of the service, a figure each 5 minutes from first_interval_ending)", "July 2009", MORNING, "500 KB", True),
    ("Prices", "/data/frequency/<region>/<year>.json", "/data/frequency/sa/2026.json", "The same by day.", "dates; average, highest and held (5-minute prices on hand), by service", "July 2009", MORNING, "70 KB", True),
    ("Each unit's output", "/data/services/<year>.json", "/data/services/2026.json", "What each unit was enabled for in each of the ten frequency services, and about what it earned, by month.",
     "units: region, station, company, fuel, type, mw (average MW enabled) and paid ($) by service, one figure a month; months; days; estimates, before each company's share of the costs", "July 2009 (the 1 second services' earnings from August 2024)", MORNING, "180 KB", True),
    ("Each unit's output", "/data/services/days/<region>/<year>.json", "/data/services/days/sa/2026.json", "Each unit's estimated earnings from the frequency services, by day.", "dates; units: $ a day, all ten services together", "July 2009", MORNING, "40 KB", True),
    # Listed (True) once each one's figures are in and its tool is live (scripts/display/more/).
    ("Records", "/data/records/<region>.json", "/data/records/sa.json", "A state's record highs and lows, with when each was set and the one before it; the NSW file also has the whole NEM's.",
     "to; years; records (value, date, time, since, to, previous, broken by year); steps (each time a single-interval record was broken); in nsw.json, nem and nem_steps", "July 2009", MORNING, "35 KB", True),
    ("What's built", "/data/curtailed/<region>/<month>.json", "/data/curtailed/sa/2026-11.json", "What wind and solar farms could have made and how much was curtailed, every 5 minutes of a month.",
     "wind_available, wind_curtailed, solar_available, solar_curtailed (MW, a figure each 5 minutes from first_interval_ending); farms counted; method", "June 2014", MORNING, "180 KB", True),
    ("What's built", "/data/curtailed/<region>/<year>.json", "/data/curtailed/sa/2025.json", "The same by day, with each month's hours of the day.",
     "dates; intervals; wind and solar available and curtailed (MWh); farms and by_hour_mwh, by month", "June 2014", MORNING, "30 KB", True),
    ("Prices", "/data/dollars/cpi.json", "/data/dollars/cpi.json", "The consumer price index each quarter, to put past prices in today's dollars (Australian Bureau of Statistics, CC BY 4.0).",
     "quarters, index (September month 2025 = 100), newest_quarter, read_from", "2009-Q3", "Quarterly", "2 KB", True),
    ("Weather", "/data/weather/<region>/<year>.json", "/data/weather/sa/2026.json", "Hourly temperature at one place in or near each state's capital, with each day's highest and lowest: a weather model's estimate (ERA5), not a station's reading. Weather data by Open-Meteo.com, CC BY 4.0.",
     "city, place, latitude, longitude; model; first_day, last_day, days; hourly (degrees Celsius at 01:00 to 24:00 of each day); highest, lowest (a value per day)", "January 2009", MORNING, "50 KB", True),
    ("Prices", "/data/forecasts/<region>/<month>.json", "/data/forecasts/sa/2026-10.json", "AEMO's forecasts of price and demand for each half hour, made 1, 4, 12 and 24 hours ahead, beside what happened.",
     "first_interval_end, half_hours, hours_ahead; price and demand: actual and forecast (a list for each distance ahead)", "December 2024", MONTHLY, "100 KB", True),
    ("What's built", "/data/projects/nem.json", "/data/projects/nem.json", "Expected closures and new projects, one row a generating unit, from AEMO's lists.",
     "published (each list's date); columns; units (region, station, unit, duid, technology, mw, mwh, status, full_use_date, closure_year, closure_date, owner); differences (where the two lists disagree)", "30 October 2026",
     "When AEMO updates it, about every three months", "340 KB", True),
    ("What's on hand", "/data/audit/latest.json", "/data/audit/latest.json", "The latest automatic checks of these files.",
     "checks: coverage, balance, limits, nulls, agreement (each with pass and counts); pass", "19 December 2026", EACH_DAY, "10 KB", True),
    ("What's on hand", "/data/audit/<date>.json", "/data/audit/2026-12-18.json", "Each day's checks.", "as latest.json", "19 December 2026", EACH_DAY, "10 KB", True),
    ("Images", "/data/img/day/latest.png", "/data/img/day/latest.png", "The newest day's output by fuel, as an image for sharing.", "1200 by 630 pixels", "–", EACH_DAY, "100 KB", True),
    ("Images", "/data/img/setters/latest.png", "/data/img/setters/latest.png", "Who set the price in the newest month, as an image for sharing.", "1200 by 630 pixels", "–", MONTHLY, "100 KB", True),
    ("Images", "/data/img/setters/<month>.png", "/data/img/setters/2015-06.png", "The same for any month.", "1200 by 630 pixels", "July 2009", MONTHLY, "100 KB", True),
]


def version_doc() -> dict:
    """/data/version.json: the version, the changelog and the list of files."""
    return {"version": VERSION, "changelog": [{"date": d, "version": v, "change": c} for d, v, c in CHANGELOG],
            "files": [{"address": a, "example": e, "holds": h, "fields": f, "from": fr, "updates": u, "size": sz}
                      for _g, a, e, h, f, fr, u, sz, pub in FILES if pub],
            "time": "NEM time (AEST, no daylight saving)", "page": "https://nemdata.gencost2050.au/developers"}


def render() -> str:
    """The file list on Data for developers: a line per file, grouped, each name linking to an example. Fields, sizes
    and update times are in /data/version.json."""
    e = html.escape
    out, group = [START], None
    for g, a, ex, holds, _fields, _frm, _upd, _size, pub in FILES:
        if not pub:
            continue
        if g != group:
            if group is not None:
                out.append("    </ul>")
            group = g
            out.append(f'    <h3 class="now-h2">{e(g)}</h3>\n    <ul class="filelist">')
        out.append(f'      <li><a href="{e(ex)}"><code>{e(a)}</code></a>: {e(holds)}</li>')
    out.append("    </ul>")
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
