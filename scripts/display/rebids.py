"""AEMO's file of every rebid of the trading day just ended (Next_Day_Offer_Energy_SPARSE), kept each morning by the data site's
collectors as it came (_collect/rebids/<date>.zip, nemdata/src/collect.js), and what the site makes of it.

    look(site_bucket, day, work)      what one holds: each table's columns and rows, and how they go together. Counts and names only.
    build_day(...), run(...)          the files below, for each morning's file not built yet

  rebids/unit/<unit>/<trading day>.json     every offer one unit lodged for a trading day (4 am to 4 am), in the order lodged: when, the
                                            company's stated reason, category and times, its band prices, and what it changed:
                                            [first interval, last interval, maximum availability, MW in bands 1 to 10] for each run
                                            of intervals whose offer differs from the offer before it. The first offer has all it held.
  rebids/region/<region>/<trading day>.json the same offers for a region in the order lodged, a row each: how many intervals it changed,
                                            the first and last of them and the largest change in availability.
  rebids/index.json                         the trading days on hand.

A rebid can't change an interval already under way, so only intervals that start after it was lodged are compared. AEMO's rules fix
a unit's band prices for the trading day the day before, so a rebid moves megawatts between bands; the prices are kept once.

The offer in force at each interval, worked out from these files, is checked against AEMO's own final bids for the day (check).
"""
from __future__ import annotations

import csv
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

from . import build

FOLDER = build.COLLECTED + "rebids/"
DAY_COLUMNS, TIME_COLUMNS = ("SETTLEMENTDATE", "TRADINGDATE", "BIDSETTLEMENTDATE"), ("OFFERDATE", "OFFERDATETIME", "BIDOFFERDATE")


def look(site_bucket, day: str, work: str) -> dict:
    import duckdb

    from aemo import aemocsv

    os.makedirs(work, exist_ok=True)
    path = os.path.join(work, f"{day}.zip")
    site_bucket.download(f"{FOLDER}{day}.zip", path)
    out, con, keys = {"day": day, "bytes": os.path.getsize(path), "tables": []}, duckdb.connect(), {}
    with open(path, "rb") as fh:
        parts = aemocsv.split([(os.path.basename(path), fh)], os.path.join(work, "tables"))
    for n, part in enumerate(parts.values()):
        rel = f"t{n}"
        con.execute(f"CREATE TABLE {rel} AS SELECT * FROM read_csv(?, header=true, all_varchar=true, quote='\"', escape='\"')", [part.path])
        cols, one = part.columns, lambda q: con.execute(q).fetchone()[0]
        t = {"report": part.report, "subtype": part.subtype, "version": part.version, "columns": cols, "rows": part.rows}
        for c in ("DUID", "BIDTYPE", "DIRECTION", "PERIODID", "VERSIONNO", "ENTRYTYPE"):
            if c in cols:
                t[f"distinct_{c.lower()}"] = one(f"SELECT count(DISTINCT {c}) FROM {rel}")
        for c in ("BIDTYPE", "DIRECTION", "ENTRYTYPE"):
            if c in cols:
                t[c.lower()] = {str(a): b for a, b in con.execute(f"SELECT {c}, count(*) FROM {rel} GROUP BY 1 ORDER BY 2 DESC LIMIT 14").fetchall()}
        d, o = next((c for c in DAY_COLUMNS if c in cols), None), next((c for c in TIME_COLUMNS if c in cols), None)
        if d:
            t["trading_days"] = {str(a)[:10]: b for a, b in con.execute(f"SELECT {d}, count(*) FROM {rel} GROUP BY 1 ORDER BY 1").fetchall()}
        if o:
            t["offers_from"], t["offers_to"] = (str(x) for x in con.execute(f"SELECT min({o}), max({o}) FROM {rel}").fetchone())
        if d and o and "DUID" in cols:
            k = [c for c in ("DUID", "BIDTYPE", "DIRECTION") if c in cols]
            keys[f"{part.report},{part.subtype}"] = (rel, [*k, d, o])
            t["offers"] = one(f"SELECT count(*) FROM (SELECT DISTINCT {', '.join([*k, d, o])} FROM {rel})")
        t["blank"] = [c for c in cols if one(f"SELECT count({c}) FROM {rel}") == 0]
        out["tables"].append(t)
    # How many of one table's offers another has too.
    names = list(keys)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (ra, ka), (rb, kb) = keys[a], keys[b]
            same = [c for c in ka if c in kb or c in (ka[-1], ka[-2])]
            pair = lambda c: kb[ka.index(c)] if ka.index(c) >= len(ka) - 2 and len(ka) == len(kb) else c  # noqa: B023,E731
            if len(ka) == len(kb):
                on = " AND ".join(f"a.{c} IS NOT DISTINCT FROM b.{pair(c)}" for c in same)
                out.setdefault("offers_in_both", {})[f"{a} and {b}"] = con.execute(
                    f"SELECT count(*) FROM (SELECT DISTINCT {', '.join(ka)} FROM {ra}) a WHERE EXISTS (SELECT 1 FROM {rb} b WHERE {on})").fetchone()[0]
    con.close()
    return out


# ------------------------------------------------------------------ the site's files

KEY = re.compile(r"^rebids/(?:unit/[a-z0-9][a-z0-9-]{0,40}|region/(?:nsw|qld|sa|tas|vic))/(\d{4}-\d{2}-\d{2})\.json$")
PER_DAY, BANDS = 288, 10
SAME_LEAST = 99.5  # per cent of intervals whose offer in force must agree with AEMO's final bids: some lodged within seconds of an interval's start don't
CHECKED = build.COLLECTED + "rebids-check.json"   # {trading day: the check's per cent}, for the daily audit
LAG = 20          # seconds before an interval starts by which an offer must be in to count for it (scripts/aemo/bidgap.py LAG_5MS)
OTHER = (("FIXEDLOAD", "fixed load"), ("RAMPUPRATE", "ramp up rate"), ("RAMPDOWNRATE", "ramp down rate"), ("PASAAVAILABILITY", "PASA availability"),
         ("ENERGYLIMIT", "energy limit"), ("RECALL_PERIOD", "recall period"))
DAILY = (("DAILYENERGYCONSTRAINT", "daily energy limit"), ("MINIMUMLOAD", "minimum load"), ("T1", "T1"), ("T2", "T2"), ("T3", "T3"), ("T4", "T4"))
CATEGORIES = {"P": "plant or physical change", "A": "AEMO forecast or dispatch change", "F": "financial or commercial change", "E": "to address an error"}
WORDS = "This shows what each company lodged and the reason it stated, as AEMO records them. It says nothing about why."
SOURCE = "AEMO NEMWEB: Next_Day_Offer_Energy_SPARSE (BIDDAYOFFER, BIDOFFERPERIOD_SPARSE); registration: DUDETAILSUMMARY, DUALLOC, GENUNITS"
METHOD = ("Every offer lodged for the trading day (4 am to 4 am, NEM time). at: when it was lodged. kind: DAILY, the offer for the day, or REBID, a change to "
          "it. reason, category, event, aware and decision: what the company gave AEMO with it, in its words and as it gave them; category: "
          + "; ".join(f"{k}, {v}" for k, v in CATEGORIES.items()) + " (the AER's rebidding guideline). prices: the ten band prices in $/MWh. "
          "Intervals count from 1, the 5 minutes ending 04:05, to 288, the 5 minutes ending 04:00 the next day. An offer is compared with the unit's offer "
          "before it for the same day, over the intervals that start after it was lodged.")


def _num(v, places=3):
    if v is None or v == "":
        return None
    v = round(float(v), places)
    return int(v) if v == int(v) else v


def _at(s: str) -> str | None:
    return s.strip().replace("/", "-").replace(" ", "T") if s and s.strip() else None


def first_open(day: date, at: str) -> int:
    """The first interval (1 to 288, or 289 for none) that starts at or after an offer was lodged."""
    late = (datetime.fromisoformat(at) - datetime.combine(day, datetime.min.time()) - timedelta(hours=4)).total_seconds()
    return max(1, min(PER_DAY + 1, int(-(-late // 300)) + 1))


def runs_of(rows, mask) -> list[list]:
    """[first interval, last, values...] for each run of equal rows among the intervals in the mask."""
    import numpy as np

    out, idx = [], np.flatnonzero(mask)
    if not len(idx):
        return out
    cut = np.flatnonzero((np.diff(idx) > 1) | (rows[idx[1:]] != rows[idx[:-1]]).any(axis=1)) + 1
    for part in np.split(idx, cut):
        v = [_num(x) for x in rows[part[0]]]
        while len(v) > 1 and not v[-1]:   # trailing empty bands left off
            v.pop()
        out.append([int(part[0]) + 1, int(part[-1]) + 1, *v])
    return out


def read(path: str, work: str) -> tuple[date, dict]:
    """(trading day, {unit: [offer, ...] in the order lodged}) from one of AEMO's files. An offer: at, kind, participant, the company's
    words and times, and for each direction its prices, its MW by interval (288 rows of availability and ten bands) and the rest."""
    import numpy as np

    from aemo import aemocsv

    with open(path, "rb") as fh:
        parts = {p.subtype: p for p in aemocsv.split([(os.path.basename(path), fh)], os.path.join(work, "tables"), want={("BIDS", "BIDDAYOFFER"), ("BIDS", "BIDOFFERPERIOD_SPARSE")}).values()}
    offers: dict[tuple[str, str], dict] = {}
    days = set()
    with open(parts["BIDDAYOFFER"].path, encoding="latin-1", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["BIDTYPE"] != "ENERGY":
                continue
            days.add(r["SETTLEMENTDATE"][:10])
            at = _at(r["OFFERDATE"])
            o = offers.setdefault((r["DUID"], at), {"at": at, "kind": r["ENTRYTYPE"].strip().upper(), "participant": r["PARTICIPANTID"].strip(), "reason": r["REBIDEXPLANATION"].strip() or None,
                                                    "category": r["REBID_CATEGORY"].strip() or None, "event": r["REBID_EVENT_TIME"].strip() or None, "aware": r["REBID_AWARE_TIME"].strip() or None,
                                                    "decision": r["REBID_DECISION_TIME"].strip() or None, "dirs": {}})
            o["dirs"][r["DIRECTION"].strip() or "GEN"] = {"prices": [_num(r[f"PRICEBAND{k}"], 2) for k in range(1, BANDS + 1)], "mw": np.zeros((PER_DAY, 1 + BANDS), "f4"), "other": np.full((PER_DAY, len(OTHER)), np.nan, "f4"),
                                                          "seen": np.zeros(PER_DAY, bool), "daily": [r[c].strip() for c, _ in DAILY]}
    if len(days) != 1:
        raise ValueError(f"the file holds {len(days)} trading days")
    n = 0
    with open(parts["BIDOFFERPERIOD_SPARSE"].path, encoding="latin-1", newline="") as fh:
        rows = csv.reader(fh)
        at_ = {c: k for k, c in enumerate(next(rows))}
        c_mw = [at_["MAXAVAIL"], *(at_[f"BANDAVAIL{k}"] for k in range(1, BANDS + 1))]
        c_other = [at_[c] for c, _ in OTHER]
        u, t, b, a, z, dr = (at_[c] for c in ("DUID", "OFFERDATETIME", "BIDTYPE", "PERIODID", "PERIODIDTO", "DIRECTION"))
        for r in rows:
            if r[b] != "ENERGY":
                continue
            o = offers.get((r[u], _at(r[t])))
            d = o and o["dirs"].get(r[dr].strip() or "GEN")
            if not d:
                n += 1
                continue
            i, j = int(r[a]) - 1, int(r[z] or r[a])
            d["mw"][i:j] = [float(r[k] or 0) for k in c_mw]
            d["other"][i:j] = [float(r[k]) if r[k] else np.nan for k in c_other]
            d["seen"][i:j] = True
    if n:
        print(f"::warning::{n} rows of availability belong to no offer in the file", flush=True)
    units: dict[str, list] = {}
    for (duid, _), o in sorted(offers.items()):
        units.setdefault(duid, []).append(o)
    return date.fromisoformat(days.pop().replace("/", "-")), units


def build_day(day: date, units: dict, info: dict, built_at: str) -> tuple[dict[str, dict], dict]:
    """The day's files, and a count of what is in them. info: {unit code: {region, station, fuel, type, company, slug}}."""
    import numpy as np

    foot = {"words": WORDS, "method": METHOD, "source": SOURCE, "credit": build.credit(day.year), "licence": "Calculations: CC BY 4.0", "built_at": built_at}
    base = {"trading_day": day.isoformat(), "time": build.TIME_NOTE, "interval_minutes": 5, "first_interval_end": f"{day.isoformat()}T04:05"}
    files, regions, rec = {}, {}, {"units": 0, "offers": 0, "rebids": 0, "no_region": [], "changed_nothing_ahead": 0, "price_changes": 0}
    for duid, offers in units.items():
        meta = info.get(duid) or {}
        short = build.REGIONS.get(meta.get("region"))
        if not short:
            rec["no_region"].append(duid)
            continue
        prices: dict[str, list] = {}
        last: dict[str, dict] = {}
        rows, doc = [], []
        for o in offers:
            p0 = first_open(day, o["at"])
            ahead = np.arange(PER_DAY) >= p0 - 1
            out = {k: o[k] for k in ("at", "kind", "reason", "category", "event", "aware", "decision") if o[k] is not None}
            also, brief = set(), []
            for dr, d in sorted(o["dirs"].items()):
                kept = prices.setdefault(dr, [])
                if d["prices"] not in kept:
                    kept.append(d["prices"])
                was = last.get(dr)
                if was is None:
                    differs = d["seen"].copy()
                else:
                    differs = ahead & (d["mw"] != was["mw"]).any(axis=1)
                    oth = ahead[:, None] & ~((d["other"] == was["other"]) | (np.isnan(d["other"]) & np.isnan(was["other"])))
                    also |= {name for k, (_, name) in enumerate(OTHER) if oth[:, k].any()}
                    also |= {name for k, (_, name) in enumerate(DAILY) if d["daily"][k] != was["daily"][k]}
                    if d["prices"] != was["prices"]:
                        rec["price_changes"] += 1
                        also.add("band prices")
                out[dr] = {"prices": kept.index(d["prices"]), "changed": runs_of(d["mw"], differs)}
                idx = np.flatnonzero(differs)
                step = (d["mw"][:, 0] - was["mw"][:, 0])[idx] if was is not None and len(idx) else None
                brief.append([dr, len(idx), int(idx[0]) + 1 if len(idx) else None, int(idx[-1]) + 1 if len(idx) else None, _num(step[np.argmax(np.abs(step))]) if step is not None else None])
                last[dr] = d
            if also:
                out["also_changed"] = sorted(also)
            if doc and not also and not any(b[1] for b in brief):
                rec["changed_nothing_ahead"] += 1
            doc.append(out)
            rows.append((o["at"], duid, o["kind"], o["category"], o["reason"], brief, sorted(also)))
        who = {"duid": duid, "region": meta["region"], "station": meta.get("station"), "company": meta.get("company"), "participant": offers[-1]["participant"], "fuel": meta.get("fuel"), "type": meta.get("type")}
        files[f"rebids/unit/{meta['slug']}/{day.isoformat()}.json"] = {**who, **base, "units": "MW, except prices in $/MWh", "prices": prices, "offers": doc, **foot}
        r = regions.setdefault(short, {"region": meta["region"], "units": {}, "rows": []})
        r["units"][duid] = {k: who[k] for k in ("station", "company", "fuel", "type")} | {"prices": {dr: p[-1] for dr, p in prices.items()}}
        r["rows"] += rows
        rec["units"] += 1
        rec["offers"] += len(offers)
        rec["rebids"] += sum(o["kind"] == "REBID" for o in offers)
    for short, r in regions.items():
        said: dict[str, int] = {}
        listed = [[at, duid, kind, cat, None if why is None else said.setdefault(why, len(said)), brief, *([also] if also else [])] for at, duid, kind, cat, why, brief, also in sorted(r["rows"], key=lambda x: x[:2])]
        files[f"rebids/region/{short}/{day.isoformat()}.json"] = {
            "region": r["region"], **base, "units": r["units"], "reasons": list(said),
            "columns": ["at", "unit", "kind", "category", "reason (its place in reasons, from 0)", "for each direction: [direction, intervals changed, first, last, largest change in maximum availability (MW)]", "also changed"],
            "offers": listed, **foot}
    return files, rec


def in_force(day: date, offers: list, dr: str):
    """The unit's offer in force at each interval, [288 rows of availability and bands], from the offers lodged in time for it."""
    import numpy as np

    out, start = np.full((PER_DAY, 1 + BANDS), np.nan), datetime.combine(day, datetime.min.time()) + timedelta(hours=4)
    for o in offers:
        if dr in o["dirs"]:
            late = (datetime.fromisoformat(o["at"]) - start).total_seconds() + LAG
            i = max(0, int(-(-late // 300)))
            if i < PER_DAY:
                out[i:] = o["dirs"][dr]["mw"][i:]
    return out


def check(site_bucket, day: date, units: dict, info: dict) -> dict:
    """The offer in force at each interval, as these offers give it, against AEMO's own final bids for the day (bids/unit/, built from
    its Bidmove_Complete file). Counts and unit codes only."""
    import numpy as np

    rec = {"intervals": 0, "same": 0, "units": 0, "no_final_bids": 0, "apart": {}, "same_pct": None}
    if (json.loads(site_bucket.get_bytes("bids/units.json")).get("latest_day") or "") < day.isoformat():
        return {**rec, "note": "AEMO's final bids for the day aren't in yet"}
    docs: dict[str, dict | None] = {}

    def final(sl, month):
        k = f"bids/unit/{sl}/{month}.json"
        if k not in docs:
            try:
                docs[k] = json.loads(site_bucket.get_bytes(k))
            except Exception:  # noqa: BLE001 - none
                docs[k] = None
        return docs[k]
    for duid, offers in units.items():
        sl = (info.get(duid) or {}).get("slug")
        months = sorted({day.isoformat()[:7], (day + timedelta(days=1)).isoformat()[:7]})
        if not sl or not all(final(sl, m) for m in months):
            rec["no_final_bids"] += 1
            continue
        rec["units"] += 1
        for dr in {d for o in offers for d in o["dirs"]}:
            theirs = np.full((PER_DAY, 1 + BANDS), np.nan)
            for m in months:
                f = final(sl, m)
                b = (f["bids"] or {}).get(dr) if f else None
                if not b:
                    continue
                shift = (day - date.fromisoformat(f["first_day"])).days * PER_DAY + 48   # interval 1 of the trading day, in the month's count
                full, cur, runs = np.full((f["days"] * PER_DAY, 1 + BANDS), np.nan), 0, b["runs"]
                for k, run in enumerate(runs):
                    stop = runs[k + 1][0] if k + 1 < len(runs) else len(full)
                    full[run[0]:stop] = [np.nan if v is None else v for v in (run[1:] + [0] * BANDS)[:1 + BANDS]] if run[1] is not None else np.nan
                a, z = max(0, shift), min(len(full), shift + PER_DAY)
                if a < z:
                    theirs[a - shift:z - shift] = full[a:z]
            ours = in_force(day, offers, dr)
            both = ~np.isnan(theirs[:, 0]) & ~np.isnan(ours[:, 0])
            same = both & (np.abs(theirs - ours) < 0.051).all(axis=1)
            rec["intervals"] += int(both.sum())
            rec["same"] += int(same.sum())
            if (both & ~same).any():
                rec["apart"][f"{duid} {dr}"] = int((both & ~same).sum())
    rec["same_pct"] = round(100 * rec["same"] / rec["intervals"], 3) if rec["intervals"] else None
    rec["apart"] = dict(sorted(rec["apart"].items(), key=lambda x: -x[1])[:12])
    return rec


def run(site_bucket, work: str, days: list[str] | None = None, now: datetime | None = None) -> list[dict]:
    """Builds each morning's file the collectors kept that isn't on the site yet (or the mornings named)."""
    from concurrent.futures import ThreadPoolExecutor

    from .bids import slug

    kept = sorted(k.rsplit("/", 1)[-1][:10] for k in site_bucket.list(FOLDER))
    have = {k.rsplit("/", 1)[-1][:10] for k in site_bucket.list("rebids/region/nsw/")}
    todo = [d for d in kept if (d in days if days is not None else (date.fromisoformat(d) - timedelta(days=1)).isoformat() not in have)]
    listed = json.loads(site_bucket.get_bytes("bids/units.json"))["units"] if todo else {}
    info = {u["duid"]: {**u, "slug": sl} for sl, u in listed.items()}
    out = []
    for morning in todo:
        folder = os.path.join(work, morning)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{morning}.zip")
        site_bucket.download(f"{FOLDER}{morning}.zip", path)
        day, units = read(path, folder)
        for duid in units:
            if duid not in info and slug(duid) in listed:
                info[duid] = {**listed[slug(duid)], "slug": slug(duid)}
        files, rec = build_day(day, units, info, (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"))
        blobs = {k: (json.dumps(d, separators=(",", ":"), ensure_ascii=False) + "\n").encode() for k, d in files.items()}
        with ThreadPoolExecutor(16) as pool:
            list(pool.map(lambda x: site_bucket.put_bytes(*x), blobs.items()))
        rec = {"morning": morning, "trading_day": day.isoformat(), **rec, "files": len(blobs), "bytes": sum(map(len, blobs.values())), "largest": max(map(len, blobs.values())), "largest_region": max(len(b) for k, b in blobs.items() if "/region/" in k), "check": check(site_bucket, day, units, info)}
        if rec["check"]["same_pct"] is not None and rec["check"]["same_pct"] < SAME_LEAST:
            print(f"::warning::rebids {day}: {rec['check']['same_pct']}% of intervals agree with AEMO's final bids", flush=True)
        out.append(rec)
        print(json.dumps(rec), flush=True)
    if out:
        try:
            checked = json.loads(site_bucket.get_bytes(CHECKED))
        except Exception:  # noqa: BLE001 - none yet
            checked = {}
        checked |= {r["trading_day"]: r["check"]["same_pct"] for r in out}
        site_bucket.put_bytes(CHECKED, (json.dumps(dict(sorted(checked.items())[-60:])) + "\n").encode())
        held = sorted({k.rsplit("/", 1)[-1][:10] for k in site_bucket.list("rebids/region/")})
        site_bucket.put_bytes("rebids/index.json", (json.dumps({"built_at": out[-1] and (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"), "trading_days": held, "source": SOURCE, "credit": build.credit(int(held[-1][:4]))}, separators=(",", ":")) + "\n").encode())
    return out
