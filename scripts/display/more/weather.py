"""weather/<region>/<year>.json: hourly temperature in each state's capital, 2009 to now, with each day's highest and lowest.

From Open-Meteo's historical weather API (free for non-commercial use, no key, CC BY 4.0). The figures are a weather model's estimate for
the area around the city's centre, not a weather station's reading: the reanalysis ERA5-Land (about 11 km), with ERA5 where it has none
(Open-Meteo's era5_seamless), so every year comes from the same model. It runs about five days behind; the days since come from
the weather service ECMWF's forecasting model IFS (about 9 km) and are listed as provisional until the reanalysis has them.

Hours are NEM time (UTC+10, no daylight saving). A day's 24 values are the temperature at 01:00, 02:00 and so on to 24:00, so each sits at the
end of the hour the other files average. A day is kept only when all 24 are in.

    run      words: a range of years (2009-2026, the default is all) and regions (sa vic, the default is all five); or look, or
             look compare, which print and write nothing
    daily    the days since the newest final one, for every city

One request at a time, for one city, however many years; a wait between them (Open-Meteo counts a long period as many
requests, 600 a minute at most). A connection that never answers is tried once more; anything else that goes wrong, a refusal
above all, stops the run at once, and what is held stays.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

PREFIX = ("weather/",)
FIRST_YEAR = 2009
CITIES = {"nsw": ("Sydney", -33.8688, 151.2093), "qld": ("Brisbane", -27.4698, 153.0251), "sa": ("Adelaide", -34.9285, 138.6007),
          "tas": ("Hobart", -42.8821, 147.3272), "vic": ("Melbourne", -37.8136, 144.9631)}
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FINAL, EARLY = "era5_seamless", "ecmwf_ifs"
HEADERS = {"User-Agent": "weather-reader/1.0"}
WAIT_LONG, WAIT_SHORT = 65, 5       # seconds between requests: after one of years, after one of days
WAIT_RETRY = 15
LATEST_GAP = 10                     # days behind at which daily() fails, so it's seen
MODEL = ("ERA5-Land and ERA5, the European Centre for Medium-Range Weather Forecasts' (ECMWF) reanalyses, by way of Open-Meteo; "
         "provisional days: ECMWF's forecasting model IFS")
CREDIT = "Weather data by Open-Meteo.com (https://open-meteo.com/), CC BY 4.0. Contains modified Copernicus Climate Change Service information."
NOTE = ("A weather model's estimate for the area around the city's centre, not a weather station's reading and not the Bureau of "
        "Meteorology's. Its daily highs run about 1 to 2 degrees below the Bureau's city stations on average, and more on some hot days.")


class Stop(Exception):
    """Open-Meteo refused, or answered with something else: no more requests in this run."""


def fetch(region: str, first: date, last: date, models: str) -> dict:
    _, lat, lon = CITIES[region]
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": first, "end_date": last, "hourly": "temperature_2m",
                                "models": models, "timezone": "Australia/Brisbane"}, safe=",/")
    return ask(q, 300 if (last - first).days > 60 else 120)


def ask(query: str, timeout: int):
    for again in (True, False):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{ARCHIVE}?{query}", headers=HEADERS), timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:   # an answer, and a refusal: never asked again
            raise Stop(f"HTTP {e.code}: {e.read(300).decode('utf-8', 'replace')}") from None
        except ValueError as e:
            raise Stop(f"no usable answer ({type(e).__name__})") from None
        except OSError as e:
            timed_out = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
            if not (again and timed_out):
                raise Stop(f"no answer ({type(e).__name__}: {str(e)[:120]})") from None
            print("no answer in time: asking once more", flush=True)
            time.sleep(WAIT_RETRY)


def hours(doc: dict, model: str, first: date, last: date) -> list[float | None]:
    """The hourly values for one model, checked: every hour from 00:00 on the first day to 23:00 on the last."""
    h, n = doc.get("hourly") or {}, ((last - first).days + 1) * 24
    values = h.get(f"temperature_2m_{model}", h.get("temperature_2m"))   # the model is named when more than one was asked for
    times = h.get("time") or []
    if values is None or doc.get("utc_offset_seconds") != 36000 or (doc.get("hourly_units") or {}).get("time") != "iso8601":
        raise Stop("an answer of another shape")
    if len(times) != n or len(values) != n or times[0] != f"{first}T00:00" or times[-1] != f"{last}T23:00":
        raise Stop("not the hours asked for")
    if any(v is not None and not -20 < v < 55 for v in values):
        raise Stop("a temperature no city has had")
    return values


def days(values: list, first: date) -> dict[str, list[float]]:
    """Each whole day's 24 values, 01:00 to 24:00 (24:00 is the next day's 00:00)."""
    out = {}
    for i in range(0, len(values) - 24, 24):
        day = values[i + 1:i + 25]
        if all(v is not None for v in day):
            out[(first + timedelta(days=i // 24)).isoformat()] = day
    return out


def document(region: str, year: int, got: dict[str, list[float]], early: set[str], built_at: str) -> dict:
    """A year's file. Days run without a break from the first to the newest held; one that is missing is null."""
    held = sorted(d for d in got if d[:4] == str(year))
    first, last = date.fromisoformat(held[0]), date.fromisoformat(held[-1])
    all_days = [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
    city, lat, lon = CITIES[region]
    return {"region": f"{region.upper()}1", "city": city, "latitude": lat, "longitude": lon, "year": year, "time": "NEM time (AEST, no daylight saving)",
            "units": "degrees Celsius", "first_day": all_days[0], "last_day": all_days[-1], "days": len(all_days),
            "hourly": [v for d in all_days for v in got.get(d, [None] * 24)],
            "highest": [max(got[d]) if d in got else None for d in all_days], "lowest": [min(got[d]) if d in got else None for d in all_days],
            "provisional_days": [d for d in all_days if d in early],
            "method": "hourly: the temperature 2 m above the ground at 01:00, 02:00 and so on to 24:00 of each day, day after day from first_day; "
                      "highest and lowest: of a day's 24 hourly values. Every hour is from ERA5-Land and ERA5, except on provisional_days, where every hour is "
                      "from IFS until the reanalysis has the day; the two can differ by about 3 degrees on the same day.",
            "note": NOTE, "source": MODEL, "credit": CREDIT, "built_at": built_at}


def held_days(doc: dict | None) -> tuple[dict[str, list[float]], set[str]]:
    if not doc:
        return {}, set()
    first = date.fromisoformat(doc["first_day"])
    got = {(first + timedelta(days=i)).isoformat(): doc["hourly"][i * 24:(i + 1) * 24] for i in range(doc["days"])}
    return {d: v for d, v in got.items() if None not in v}, set(doc["provisional_days"])


def last_hours_day(now: datetime) -> date:
    """The newest day to ask for: today by UTC, the latest the archive takes. The newest whole day is the one before it."""
    return now.astimezone(timezone.utc).date()


def refresh(ctx, region: str, now: datetime) -> tuple[str, int]:
    """Bring one city up to date: everything since its newest final day, and the provisional days again."""
    last = last_hours_day(now)
    got, early = {}, set()
    for y in {last.year - 1, last.year}:
        g, e = held_days(ctx.site.get(f"weather/{region}/{y}.json"))
        got.update(g)
        early |= e
    if not got:
        raise Stop(f"{region}: nothing held yet; build the years first")
    final = max((d for d in got if d not in early), default=min(got))
    first = date.fromisoformat(final) + timedelta(days=1)
    if (last - first).days < 1:
        return max(got), 0
    doc = fetch(region, first, last, f"{FINAL},{EARLY}")
    now_final, now_early = days(hours(doc, FINAL, first, last), first), days(hours(doc, EARLY, first, last), first)
    new = {**now_early, **now_final}
    changed = {d[:4] for d, v in new.items() if got.get(d) != v or (d in early) != (d not in now_final)}
    got.update(new)
    early = (early | set(now_early)) - set(now_final)
    for y in sorted(changed):
        ctx.site.put(f"weather/{region}/{y}.json", document(region, int(y), got, early, now.isoformat(timespec="seconds")))
    return max(got), len(changed)


def daily(ctx, regions=tuple(CITIES)) -> str:
    now, newest = datetime.now(timezone.utc), {}
    try:
        for i, region in enumerate(regions):
            if i:
                time.sleep(WAIT_SHORT)
            newest[region] = refresh(ctx, region, now)[0]
    except Stop as e:
        # One missed morning is made up by the next; past LATEST_GAP days the run fails, so it's seen.
        doc = ctx.site.get(f"weather/{regions[-1]}/{now.year}.json") or ctx.site.get(f"weather/{regions[-1]}/{now.year - 1}.json")
        if not doc or (last_hours_day(now) - date.fromisoformat(doc["last_day"])).days > LATEST_GAP:
            raise RuntimeError(f"stopped: {e}") from None
        print(f"::warning::temperature: stopped, {e}", flush=True)
        return f"stopped after {len(newest)} of {len(regions)} cities, {e}; the rest stay as held"
    return f"to {min(newest.values())}"


def look(region: str = "sa") -> str:
    """One small request: the shape of the answer, and how far each model goes."""
    now = datetime.now(timezone.utc)
    last = last_hours_day(now)
    first = last - timedelta(days=12)
    doc = fetch(region, first, last, f"{FINAL},{EARLY}")
    print({k: v for k, v in doc.items() if k != "hourly"}, {k: len(v) for k, v in doc["hourly"].items()}, flush=True)
    for m in (FINAL, EARLY):
        got = days(hours(doc, m, first, last), first)
        print(f"{m}: whole days {min(got, default='none')} to {max(got, default='none')}, highest {[max(v) for v in got.values()]}", flush=True)
    return "looked, wrote nothing"


# For `look compare`: places to try in each city, and what the Bureau of Meteorology's station in the city recorded: a year or month is its
# average daily high, a day that day's high. From the Bureau's annual and monthly climate summaries, except days marked ?, which are as
# widely reported at the time. An earlier look at 2019 and 2020 found ERA5-Land up to 7 degrees low on hot days and ERA5 the closest.
PLACES = {
    "nsw": {"centre": (-33.8688, 151.2093), "Olympic Park": (-33.8475, 151.0672), "Parramatta": (-33.8150, 151.0010)},
    "qld": {"centre": (-27.4698, 153.0251), "Ipswich": (-27.6148, 152.7609), "Karana Downs": (-27.5480, 152.8170), "Samford": (-27.3720, 152.8870), "Logan": (-27.6392, 153.1086)},
    "sa": {"Kent Town": (-34.9211, 138.6216), "Parafield": (-34.7977, 138.6281)},
    "tas": {"airport": (-42.8339, 147.5033), "Glenorchy": (-42.8330, 147.2760), "Bridgewater": (-42.7400, 147.2300), "Kingston": (-42.9769, 147.3083)},
    "vic": {"centre": (-37.8136, 144.9631), "airport": (-37.6654, 144.8322)}}
STATIONS = {
    "nsw": {"2019": 24.0, "2020": 23.5, "2019-01-31": 39.6, "2020-01-23": 41.2, "2020-08-07": 13.6, "2013-01-18?": 45.8},
    "qld": {"2019": 27.8, "2019-12-16": 41.2, "2019-06-04": 17.2, "2014-01-04?": 41.8},
    "sa": {"2019": 23.0, "2019-01": 33.0, "2019-01-24": 46.6, "2014-01-14?": 45.1, "2014-01-16?": 44.2},
    "tas": {"2019-12-30?": 40.8, "2020-01-31?": 40.4, "2013-01-04?": 41.8},
    "vic": {"2019": 20.8, "2019-12-20": 43.5, "2019-06-23": 9.6, "2019-01-25?": 42.8, "2014-01-14?": 42.8, "2014-01-16?": 43.9, "2014-01-17?": 43.9}}
PLACES_A_REQUEST = 8


def daily_highs(points: list[tuple[float, float]], first: date, last: date, models: tuple[str, ...]) -> list[dict]:
    """Each point's daily highs by model, {model: {day: degrees}}, in one request."""
    dates = [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
    docs = ask(urllib.parse.urlencode({"latitude": ",".join(str(p[0]) for p in points), "longitude": ",".join(str(p[1]) for p in points), "start_date": first,
                                       "end_date": last, "daily": "temperature_2m_max", "models": ",".join(models), "timezone": "Australia/Brisbane"}, safe=",/"), 300)
    docs = docs if isinstance(docs, list) else [docs]
    if len(docs) != len(points) or any((d.get("daily") or {}).get("time") != dates for d in docs):
        raise Stop("not the places and days asked for")
    return [{m: {d: v for d, v in zip(dates, doc["daily"].get(f"temperature_2m_max_{m}", doc["daily"].get("temperature_2m_max")) or []) if v is not None} for m in models} for doc in docs]


def compare() -> str:
    """ERA5's daily highs at a few places in each city beside the Bureau's city station, over two pairs of years, and how far the newest
    days' model sits from ERA5 there. Five requests."""
    everywhere = [(r, place, at) for r, places in PLACES.items() for place, at in places.items()]
    groups = [everywhere[i:i + PLACES_A_REQUEST] for i in range(0, len(everywhere), PLACES_A_REQUEST)]
    highs: dict[tuple[str, str], dict[str, float]] = {(r, place): {} for r, place, _ in everywhere}
    for first, last in ((date(2013, 1, 1), date(2014, 12, 31)), (date(2019, 1, 1), date(2020, 12, 31))):
        for group in groups:
            for (r, place, _), got in zip(group, daily_highs([at for _, _, at in group], first, last, ("era5",))):
                highs[r, place].update(got["era5"])
            time.sleep(WAIT_LONG)
    last = last_hours_day(datetime.now(timezone.utc)) - timedelta(days=1)
    recent = daily_highs([at for _, _, at in everywhere], last - timedelta(days=59), last, ("era5", EARLY))
    for (r, place, _), both in zip(everywhere, recent):
        if place == next(iter(PLACES[r])):
            print(f"\n{CITIES[r][0]}: ERA5 less the Bureau's city station ({', '.join(f'{k} {v}' for k, v in STATIONS[r].items())})", flush=True)
        out = []
        for when, station in STATIONS[r].items():
            got = [v for d, v in highs[r, place].items() if d.startswith(when.rstrip("?"))]
            out.append(f"{when} {sum(got) / len(got) - station:+.1f}" if got else f"{when} none")
        for y in ("2013", "2014", "2019", "2020"):
            got = [v for d, v in highs[r, place].items() if d.startswith(y)]
            out.append(f"avg {y} {sum(got) / len(got):.1f}" if got else f"avg {y} none")
        apart = [v - both["era5"][d] for d, v in both[EARLY].items() if d in both["era5"]]
        print(f"  {place:13}{'  '.join(out)}  | newest days' model less ERA5, {len(apart)} days: "
              + (f"{sum(apart) / len(apart):+.1f} on average, {min(apart):+.1f} to {max(apart):+.1f}" if apart else "none"), flush=True)
    return "compared, wrote nothing"


def run(ctx) -> str:
    if ctx.args == ["look", "compare"]:
        return compare()
    if ctx.args and ctx.args[0] == "look":
        return look(*ctx.args[1:2])
    now = datetime.now(timezone.utc)
    last = last_hours_day(now)
    years, regions = (FIRST_YEAR, last.year), []
    for w in ctx.args:
        m = re.fullmatch(r"(20\d\d)-(20\d\d)", w)
        if m and FIRST_YEAR <= int(m[1]) <= int(m[2]) <= last.year:
            years = int(m[1]), int(m[2])
        elif w in CITIES:
            regions.append(w)
        else:
            raise SystemExit("words: a range of years such as 2009-2026, regions such as sa vic, or look")
    for i, region in enumerate(regions or CITIES):
        if i:
            time.sleep(WAIT_LONG)
        first, end = date(years[0], 1, 1), min(date(years[1] + 1, 1, 1), last)   # 1 January after, for the last day's 24:00
        got = days(hours(fetch(region, first, end, FINAL), FINAL, first, end), first)
        for y in range(years[0], years[1] + 1):
            if any(d[:4] == str(y) for d in got):
                ctx.site.put(f"weather/{region}/{y}.json", document(region, y, got, set(), now.isoformat(timespec="seconds")))
        print(f"{region}: {len(got)} days, {min(got)} to {max(got)}", flush=True)
    if years[1] < last.year:
        return "done"
    time.sleep(WAIT_LONG)
    return daily(ctx, tuple(regions or CITIES))
