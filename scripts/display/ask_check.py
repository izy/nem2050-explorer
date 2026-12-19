"""The question box's check: random questions answered twice, once by the page's own code (assets/ask-core.js,
run in Node on the published tables under ask/) and once straight from AEMO's raw tables with DuckDB, written
here from scratch. They should agree to the last figure the page shows, give or take one in that figure (the
day files round each 5-minute figure, so an interval sitting on a 1% step can fall either side of it).

The questions cover all six types, single months, whole years and financial years, the last 12 months, months
with nothing on hand, the 0% and 100% thresholds, and a share of capacity before any farm of that kind ran.
To keep the downloads small, the questions that need each unit's output share a few months and one year.

Both sides use the same days: the day view's days (index.json) for the questions about 5-minute figures,
the days with a complete day of prices (the price files) for the average price, and the fleet from day to day
(ask/fleet.json) for shares of capacity; those are definitions, not figures being checked.

    res = check(read_bucket, site_bucket, store_dir, n, seed)
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import tempfile
from datetime import date, timedelta

from . import ask, build

CORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "nemdata", "held", "ask-core.js")
FIVE_MINUTE = date(2021, 10, 1)
STANDING = ("DUALLOC", "GENUNITS", "DUDETAILSUMMARY", "MARKET_PRICE_THRESHOLDS")
# The last figure each number is shown to: dollars and cents, percentages to one place, GWh to one place.
SHOWN = {"avg": 0.01, "weighted": 0.01, "avg_when": 0.01, "avg_all": 0.01, "share": 0.1, "neg_pct": 0.1, "high_pct": 0.1, "cap_pct": 0.1,
         "fwd_gwh": 0.1, "back_gwh": 0.1, "at_fwd_pct": 0.1, "at_back_pct": 0.1, "gwh": 0.1, "neg": 1, "high": 1, "cap": 1, "n": 1,
         "n_when": 1, "n_all": 1, "n_on": 1, "days": 1}


def months_between(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = ask.next_month(m)
    return out


def add_months(m: str, k: int) -> str:
    y, mo = map(int, m.split("-"))
    t = y * 12 + mo - 1 + k
    return f"{t // 12}-{t % 12 + 1:02d}"


class Raw:
    """AEMO's raw tables, downloaded a month at a time as the questions need them."""

    def __init__(self, bucket, store_dir: str):
        import duckdb

        self.bucket, self.root = bucket, os.path.abspath(store_dir)
        self.con = duckdb.connect()
        self.lists: dict[str, dict[str, list[str]]] = {}
        self.got: set[tuple[str, str]] = set()
        for t in STANDING:
            ask.standing(bucket, self.root, t)

    def parts(self, table: str) -> dict[str, list[str]]:
        if table not in self.lists:
            out: dict[str, list[str]] = {}
            for k, size in self.bucket.list(f"parquet/{table}/").items():
                p = k.split("/")
                if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
                    out.setdefault(p[3].removeprefix("month="), []).append(k)
            self.lists[table] = out
        return self.lists[table]

    def need(self, table: str, months: list[str]) -> bool:
        """Download the table's files for these months and the month after the last (its first interval ends
        at midnight on the last day). False if the table isn't stored."""
        parts = self.parts(table)
        for m in sorted(set(months) | {ask.next_month(max(months))}):
            if (table, m) in self.got:
                continue
            for k in parts.get(m, []):
                self.bucket.download(k, os.path.join(self.root, *k.split("/")))
            self.got.add((table, m))
        return bool(parts)

    def src(self, table: str) -> str:
        return f"read_parquet('{self.root}/parquet/{table}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"

    def newest(self, table: str) -> str:
        return build.newest(self.root, table)

    def q(self, sql: str):
        return self.con.execute(sql).fetchall()


def day_list(site_index: dict, short: str, months: list[str]) -> list[str]:
    s = (site_index.get("regions") or {}).get(short) or {}
    if isinstance(s, list):
        have = set(s)
    else:
        have = set()
        if s.get("first"):
            d, last, missing = date.fromisoformat(s["first"]), date.fromisoformat(s["last"]), set(s.get("missing") or [])
            while d <= last:
                if d.isoformat() not in missing:
                    have.add(d.isoformat())
                d += timedelta(days=1)
    return sorted(d for d in have if d[:7] in months)


def days_table(raw: Raw, days: list[str]) -> None:
    raw.con.execute("CREATE OR REPLACE TABLE days (day DATE)")
    if days:
        raw.con.executemany("INSERT INTO days VALUES (?)", [(date.fromisoformat(d),) for d in days])


def intervals_sql(raw: Raw, region: str) -> str:
    """One row per 5-minute interval of the region's days (table days): price, demand, and wind, solar and
    each fuel's output (null where no unit has a reading)."""
    fuel = build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
    p, n = raw.src, raw.newest
    return f"""
WITH price AS (SELECT SETTLEMENTDATE AS t, RRP AS price FROM {p('DISPATCHPRICE')} WHERE INTERVENTION = 0 AND REGIONID = '{region}'
               QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHPRICE')}) = 1),
rs AS (SELECT SETTLEMENTDATE AS t, TOTALDEMAND AS demand FROM {p('DISPATCHREGIONSUM')} WHERE INTERVENTION = 0 AND REGIONID = '{region}'
       QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHREGIONSUM')}) = 1),
sc AS (SELECT SETTLEMENTDATE AS t, DUID, SCADAVALUE AS mw FROM {p('DISPATCH_UNIT_SCADA')}
       WHERE CAST(SETTLEMENTDATE - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
       QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {n('DISPATCH_UNIT_SCADA')}) = 1),
gs AS (SELECT DUID, GENSETID FROM {p('DUALLOC')} QUALIFY rank() OVER (PARTITION BY DUID ORDER BY EFFECTIVEDATE DESC, VERSIONNO DESC) = 1),
fu AS (SELECT DUID, {fuel} AS grp FROM gs JOIN (SELECT DISTINCT GENSETID, CO2E_ENERGY_SOURCE FROM {p('GENUNITS')}) g USING (GENSETID) GROUP BY DUID),
un AS (SELECT sc.t, sc.mw, d.REGIONID AS region, d.DISPATCHTYPE AS dtype, coalesce(fu.grp, 'other') AS grp
       FROM sc JOIN {p('DUDETAILSUMMARY')} d ON d.DUID = sc.DUID AND sc.t >= d.START_DATE AND sc.t < d.END_DATE
       LEFT JOIN fu ON fu.DUID = sc.DUID
       QUALIFY row_number() OVER (PARTITION BY sc.t, sc.DUID ORDER BY d.START_DATE DESC) = 1),
out AS (SELECT t, {", ".join(f"sum(CASE WHEN dtype <> 'LOAD' AND grp = '{g}' THEN greatest(mw, 0) ELSE 0 END) AS {g}" for g in build.GROUPS)}
        FROM un WHERE region = '{region}' GROUP BY t)
SELECT price.t, CAST(price.t - INTERVAL 1 MINUTE AS DATE) AS day, price.price, rs.demand, {", ".join(f"out.{g}" for g in build.GROUPS)}
FROM price JOIN rs USING (t) LEFT JOIN out USING (t)
WHERE CAST(price.t - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
ORDER BY price.t"""


def expected(q: dict, raw: Raw, site, site_index: dict, fleet: dict) -> dict | None:
    """The answer's figures straight from AEMO's raw tables (None: nothing on hand)."""
    months = months_between(q["from"], q["to"]) if "from" in q else []
    if q["type"] == "price":
        short = q["region"]
        days, wdays = [], []
        for m in months:
            try:
                f = json.loads(site.get_bytes(f"price/{short}/{m}.json"))
            except Exception:  # noqa: BLE001 - no file that month
                continue
            first = date.fromisoformat(f"{m}-01")
            days += [(first + timedelta(days=i)).isoformat() for i, v in enumerate(f.get("avg5") or []) if v is not None]
            wdays += [(first + timedelta(days=i)).isoformat() for i, v in enumerate(f.get("weighted") or []) if v is not None]
        if not days:
            return None
        region = next(k for k, v in build.REGIONS.items() if v == short)
        raw.need("DISPATCHPRICE", months)
        raw.need("DISPATCHREGIONSUM", months)
        days_table(raw, days)
        p, n = raw.src, raw.newest
        five = f"""
WITH price AS (SELECT SETTLEMENTDATE AS t, RRP AS price FROM {p('DISPATCHPRICE')} WHERE INTERVENTION = 0 AND REGIONID = '{region}'
               QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHPRICE')}) = 1),
rs AS (SELECT SETTLEMENTDATE AS t, TOTALDEMAND AS demand FROM {p('DISPATCHREGIONSUM')} WHERE INTERVENTION = 0 AND REGIONID = '{region}'
       QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHREGIONSUM')}) = 1)
SELECT CAST(t - INTERVAL 1 MINUTE AS DATE) AS day, price, demand FROM price JOIN rs USING (t)"""
        avg = raw.q(f"SELECT avg(price) FROM ({five}) WHERE day IN (SELECT day FROM days)")[0][0]
        pe = e = 0.0
        late = [d for d in wdays if date.fromisoformat(d) >= FIVE_MINUTE]
        early = [d for d in wdays if date.fromisoformat(d) < FIVE_MINUTE]
        if late:
            days_table(raw, late)
            a, b = raw.q(f"SELECT sum(price * demand) / 12, sum(demand) / 12 FROM ({five}) WHERE day IN (SELECT day FROM days)")[0]
            pe, e = pe + (a or 0), e + (b or 0)
        if early:
            raw.need("TRADINGPRICE", months)
            raw.need("TRADINGREGIONSUM", months)
            days_table(raw, early)
            a, b = raw.q(f"""
WITH tp AS (SELECT SETTLEMENTDATE AS t, RRP AS price FROM {p('TRADINGPRICE')} WHERE REGIONID = '{region}'
            QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('TRADINGPRICE')}) = 1),
tr AS (SELECT SETTLEMENTDATE AS t, TOTALDEMAND AS demand FROM {p('TRADINGREGIONSUM')} WHERE REGIONID = '{region}'
       QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('TRADINGREGIONSUM')}) = 1)
SELECT sum(price * demand) / 2, sum(demand) / 2 FROM tp JOIN tr USING (t)
WHERE CAST(t - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)""")[0]
            pe, e = pe + (a or 0), e + (b or 0)
        return {"avg": avg, "weighted": pe / e if e else None, "days": len(days)}

    if q["type"] == "link":
        raw.need("DISPATCHINTERCONNECTORRES", months)
        lid = q["link_id"]
        first, last = ask.month_days(months[0])[0], ask.month_days(months[-1])[1]
        p, n = raw.src, raw.newest
        row = raw.q(f"""
WITH ic AS (SELECT SETTLEMENTDATE AS t, MWFLOW AS flow, EXPORTLIMIT AS xl, IMPORTLIMIT AS il FROM {p('DISPATCHINTERCONNECTORRES')}
            WHERE INTERVENTION = 0 AND INTERCONNECTORID = '{lid}'
            QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHINTERCONNECTORRES')}) = 1)
SELECT count(*), sum(CASE WHEN flow > 0 THEN flow ELSE 0 END) / 12000, sum(CASE WHEN flow < 0 THEN -flow ELSE 0 END) / 12000,
       count(*) FILTER (WHERE flow > 0 AND flow >= xl - 1), count(*) FILTER (WHERE flow < 0 AND flow <= il + 1)
FROM ic WHERE CAST(t - INTERVAL 1 MINUTE AS DATE) BETWEEN DATE '{first}' AND DATE '{last}'""")[0]
        if not row[0]:
            return None
        n_, fwd, back, af, ab = row
        return {"n": n_, "fwd_gwh": fwd, "back_gwh": back, "at_fwd_pct": 100 * af / n_, "at_back_pct": 100 * ab / n_}

    if q["type"] == "station":
        months = [f"{q['year']}-{i:02d}" for i in range(1, 13)]
        raw.need("DISPATCH_UNIT_SCADA", months)
        p, n = raw.src, raw.newest
        y = q["year"]
        # The year's intervals as the record reads them: by the month of the files they are stored in.
        sc = f"""(SELECT SETTLEMENTDATE AS t, DUID, CAST(SCADAVALUE AS DOUBLE) AS v, month FROM {p('DISPATCH_UNIT_SCADA')}
                  WHERE month BETWEEN '{y}-01' AND '{y}-12'
                  QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {n('DISPATCH_UNIT_SCADA')}) = 1)"""
        units = f"""(SELECT DUID FROM {p('DUDETAILSUMMARY')}
                     QUALIFY row_number() OVER (PARTITION BY DUID ORDER BY START_DATE DESC) = 1
                     AND STATIONID = '{q['station']}' AND upper(coalesce(DISPATCHTYPE, 'GENERATOR')) IN ('GENERATOR', 'BIDIRECTIONAL')
                     AND upper(coalesce(CAST(DISPATCHSUBTYPE AS VARCHAR), '')) <> 'WDR')"""
        total = raw.q(f"SELECT count(DISTINCT t) FROM {sc}")[0][0]
        n_on, mwh = raw.q(f"""SELECT count(*) FILTER (WHERE v >= 1), sum(v) / 12 FROM
                                (SELECT t, sum(greatest(v, 0)) AS v FROM {sc} WHERE DUID IN {units} GROUP BY t)""")[0]
        if not total:
            return None
        return {"share": 100 * (n_on or 0) / total, "gwh": (mwh or 0) / 1000, "n_on": n_on or 0}

    # The questions about 5-minute figures: the day view's days.
    short = q["region"]
    region = next(k for k, v in build.REGIONS.items() if v == short)
    days = day_list(site_index, short, months)
    if not days:
        return None
    raw.need("DISPATCHPRICE", months)
    raw.need("DISPATCHREGIONSUM", months)
    if q["type"] == "often":
        days_table(raw, days)
        caps = ask.price_caps(raw.con, raw.root)
        p, n = raw.src, raw.newest
        rows = raw.q(f"""SELECT SETTLEMENTDATE, RRP FROM {p('DISPATCHPRICE')} WHERE INTERVENTION = 0 AND REGIONID = '{region}'
                         AND CAST(SETTLEMENTDATE - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
                         QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE {n('DISPATCHPRICE')}) = 1""")
        n_ = len(rows)
        neg = sum(1 for _, v in rows if v < 0)
        high = sum(1 for _, v in rows if v > 300)
        cap = sum(1 for t, v in rows if (c := ask.cap_at(caps, t)) is not None and v >= c - 0.005)
        return {"n": n_, "neg": neg, "high": high, "cap": cap, "neg_pct": 100 * neg / n_, "high_pct": 100 * high / n_, "cap_pct": 100 * cap / n_}

    if q["type"] == "when" and q["base"] == "capacity":
        steps = fleet.get(region, {})
        kinds = ["wind", "solar"] if q["source"] == "both" else [q["source"]]
        if all(ask.fleet_at(steps.get(k, []), d) <= 0 for k in kinds for d in days):
            return None
    raw.need("DISPATCH_UNIT_SCADA", months)
    days_table(raw, days)
    rows = raw.q(intervals_sql(raw, region))
    if q["type"] == "mix":
        mwh = {g: 0.0 for g in build.GROUPS}
        for r in rows:
            if r[4] is None:
                continue
            for i, g in enumerate(build.GROUPS):
                mwh[g] += (r[4 + i] or 0) / 12
        roof = None
        if all(d >= "2016-08-01" for d in days) and raw.need("ROOFTOP_PV_ACTUAL", months):
            rr = raw.q(f"""SELECT CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) AS day, POWER FROM {raw.src('ROOFTOP_PV_ACTUAL')}
                           WHERE REGIONID = '{region}' AND CAST(INTERVAL_DATETIME - INTERVAL 1 MINUTE AS DATE) IN (SELECT day FROM days)
                             AND POWER IS NOT NULL
                           QUALIFY row_number() OVER (PARTITION BY INTERVAL_DATETIME ORDER BY (upper(TYPE) = 'MEASUREMENT') DESC
                           {", LASTCHANGED DESC" if "LASTCHANGED" in build.columns(raw.root, "ROOFTOP_PV_ACTUAL") else ""}) = 1""")
            per = {}
            for d, v in rr:
                per.setdefault(d.isoformat(), []).append(v)
            if all(len(per.get(d, [])) == 48 and all(v is not None for v in per[d]) for d in days):
                roof = sum(sum(v) for v in per.values()) / 2
        if roof is not None:
            mwh["roof"] = roof
        total = sum(mwh.values())
        return {"share": {k: 100 * v / total for k, v in mwh.items()} if total else None, "gwh": {k: v / 1000 for k, v in mwh.items()},
                "rooftop": roof is not None}
    # Price when wind or solar was high or low.
    t = max(0, min(100, int(q["pct"])))
    steps = fleet.get(region, {})
    n_all = n_when = 0
    s_all = s_when = 0.0
    for r in rows:
        if r[4] is None:
            continue
        o = dict(zip(build.GROUPS, r[4:]))
        x = {"wind": o["wind"] or 0, "solar": o["solar"] or 0}
        x["both"] = x["wind"] + x["solar"]
        if q["base"] == "demand":
            base = r[3]
        else:
            day = r[1].isoformat()
            base = sum(ask.fleet_at(steps.get(k, []), day) for k in (["wind", "solar"] if q["source"] == "both" else [q["source"]]))
        if not base or base <= 0:
            continue
        s = ask.step(x[q["source"]], base)
        n_all += 1
        s_all += r[2]
        if (s < t) if q["dir"] == "below" else (s >= t):
            n_when += 1
            s_when += r[2]
    if not n_all:
        return None
    return {"share": 100 * n_when / n_all, "avg_when": s_when / n_when if n_when else None, "avg_all": s_all / n_all, "n_when": n_when, "n_all": n_all}


def site_answers(questions: list[dict], site) -> list[dict]:
    """The page's own answers: ask-core.js in Node, on the published tables."""
    files: dict[str, object] = {}
    node_q = []
    for q in questions:
        nq = {k: v for k, v in q.items() if k != "link_id"}
        node_q.append(nq)
    with tempfile.TemporaryDirectory() as tmp:
        keys = sorted({k for q in node_q for k in needs(q)})
        for k in keys:
            try:
                files[k] = json.loads(site.get_bytes(k))
            except Exception:  # noqa: BLE001 - not on hand
                files[k] = None
        index = json.loads(site.get_bytes("ask/index.json"))
        path = os.path.join(tmp, "in.json")
        with open(path, "w") as fh:
            json.dump({"questions": node_q, "files": files, "index": index}, fh)
        script = ("const A = require(process.argv[1]); const d = require(process.argv[2]);"
                  "process.stdout.write(JSON.stringify(d.questions.map((q) => { const a = A.answer(q, d.files, d.index);"
                  " return { ok: a.ok, numbers: a.numbers, sentence: a.sentence }; })));")
        out = subprocess.run(["node", "-e", script, os.path.abspath(CORE), path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def needs(q: dict) -> list[str]:
    if q["type"] == "station":
        return [f"ask/stations/{q['year']}.json"]
    ys = range(int(q["from"][:4]), int(q["to"][:4]) + 1)
    if q["type"] == "link":
        return [f"ask/link/{q['link']}/{y}.json" for y in ys]
    return [f"ask/region/{q['region']}/{y}.json" for y in ys]


def make_questions(rnd: random.Random, n: int, index: dict, stations_year: dict | None) -> list[dict]:
    """n questions across the six types, sharing a few months of unit output and one year."""
    regions = sorted(index.get("regions") or {})
    last = min(r["days"]["last"] for r in index["regions"].values() if r["days"]["last"])
    first = "2010-11"
    complete_last = add_months(last, -1)

    def any_month(lo=first, hi=complete_last):
        ms = months_between(lo, hi)
        return rnd.choice(ms)

    def a_period(lo=first, hi=complete_last):
        kind = rnd.choice(["month", "month", "year", "fy", "last12"])
        if kind == "month":
            m = any_month(lo, hi)
            return m, m
        if kind == "year":
            y = rnd.randint(int(lo[:4]) + 1, int(hi[:4]) - 1)
            return f"{y}-01", f"{y}-12"
        if kind == "fy":
            y = rnd.randint(int(lo[:4]) + 1, int(hi[:4]) - 1)
            return f"{y}-07", f"{y + 1}-06"
        return add_months(hi, -11), hi

    # The shared unit-output months: three after rooftop estimates begin, one before; and one year.
    unit_months = [any_month("2016-09"), any_month("2016-09"), any_month("2016-09"), any_month(first, "2016-06")]
    year = (stations_year or {}).get("year") or rnd.randint(2017, int(complete_last[:4]) - 1)
    share = {"price": 0.18, "when": 0.24, "often": 0.18, "mix": 0.14, "station": 0.12, "link": 0.14}
    counts = {k: max(1, round(v * n)) for k, v in share.items()}
    while sum(counts.values()) > n:
        counts[max(counts, key=counts.get)] -= 1
    while sum(counts.values()) < n:
        counts["when"] += 1
    qs: list[dict] = []
    for i in range(counts["price"]):
        r = rnd.choice(regions)
        if i == 0:
            qs.append({"type": "price", "region": r, "from": "2009-05", "to": "2009-05", "edge": "a month before the records"})
        else:
            f, t = a_period("2009-07")
            qs.append({"type": "price", "region": r, "from": f, "to": t})
    for i in range(counts["often"]):
        r = rnd.choice(regions)
        if i == 0:
            qs.append({"type": "often", "region": r, "from": "2010-09", "to": "2010-09", "edge": "before the day view begins"})
        else:
            f, t = a_period()
            qs.append({"type": "often", "region": r, "from": f, "to": t})
    for i in range(counts["when"]):
        r = rnd.choice(regions)
        m = unit_months[i % len(unit_months)]
        f, t = (f"{year}-01", f"{year}-12") if i % 6 == 5 else (m, m)
        q = {"type": "when", "region": r, "from": f, "to": t, "source": rnd.choice(["wind", "solar", "both"]),
             "dir": rnd.choice(["below", "above"]), "base": rnd.choice(["demand", "capacity"]), "pct": rnd.choice([5, 10, 20, 30, 50, 75])}
        if i == 1:
            q.update(pct=0, dir="below", edge="0%: nothing can be below it")
        if i == 2:
            q.update(pct=100, dir="above", edge="100% or more")
        if i == 3:
            q.update(source="solar", base="capacity", region="tas", edge="no solar farms in Tasmania")
        qs.append(q)
    for i in range(counts["mix"]):
        r = rnd.choice(regions)
        m = unit_months[i % len(unit_months)]
        f, t = (f"{year}-01", f"{year}-12") if i == counts["mix"] - 1 else (m, m)
        qs.append({"type": "mix", "region": r, "from": f, "to": t})
    st = [s for s in ((stations_year or {}).get("stations") or []) if s.get("n")]
    for i in range(counts["station"]):
        if st:
            s = rnd.choice(st)
            qs.append({"type": "station", "year": year, "station": s["id"]})
    links = sorted(index.get("links") or {})
    for i in range(counts["link"]):
        k = rnd.choice(links)
        lk = index["links"][k]
        f, t = a_period(max(lk["first"], "2009-07"), add_months(lk["last"], -1))
        qs.append({"type": "link", "link": k, "link_id": lk["id"], "from": f, "to": t})
    return qs[:n]


def close(a, b, unit: float) -> tuple[bool, bool]:
    """(the same to the figure shown, within one of it)."""
    if a is None or b is None:
        return a is None and b is None, a is None and b is None
    ra, rb = round(a / unit), round(b / unit)
    return ra == rb, abs(ra - rb) <= 1


def compare(site_numbers: dict | None, raw: dict | None) -> tuple[bool, bool, list[str]]:
    """(the same to the figures shown, within one of each, what differs)."""
    if site_numbers is None or raw is None:
        ok = (site_numbers is None) == (raw is None)
        return ok, ok, [] if ok else [f"only one side has an answer (page: {site_numbers is not None}, raw: {raw is not None})"]
    same = within = True
    why = []

    def one(label, a, b, unit):
        nonlocal same, within
        x, y = close(a, b, unit)
        same, within = same and x, within and y
        if not y:
            why.append(f"{label}: {a} against {b}")

    for k, v in raw.items():
        if k == "rooftop":
            if bool(v) != bool(site_numbers.get("rooftop")):
                same = within = False
                why.append("rooftop included on one side only")
        elif isinstance(v, dict):   # the mix: shares (%) and energy (GWh against the page's MWh)
            got = site_numbers.get(k) or {}
            for kk, vv in v.items():
                a = got.get(kk)
                if k == "gwh":
                    a = a / 1000 if a is not None else None
                if a is None and not vv:
                    continue
                one(f"{k}.{kk}", a, vv, 0.1)
        else:
            one(k, site_numbers.get(k), v, SHOWN.get(k, 0.01))
    return same, within, why


def check(read_bucket, site_bucket, store_dir: str, n: int, seed: int) -> dict:
    rnd = random.Random(seed)
    index = json.loads(site_bucket.get_bytes("ask/index.json"))
    site_index = json.loads(site_bucket.get_bytes("index.json"))
    fleet = (json.loads(site_bucket.get_bytes("ask/fleet.json")) or {}).get("fleet", {})
    years = index.get("stations") or []
    st_year = None
    if years:
        choices = [y for y in years if 2017 <= y < int(index["newest_day"][:4])] or years
        st_year = json.loads(site_bucket.get_bytes(f"ask/stations/{rnd.choice(choices)}.json"))
    questions = make_questions(rnd, n, index, st_year)
    site = site_answers(questions, site_bucket)
    raw = Raw(read_bucket, store_dir)
    res = {"seed": seed, "checked": 0, "matched": 0, "same_to_the_figure_shown": 0, "differing": [], "questions": []}
    for q, s in zip(questions, site):
        exp = expected(q, raw, site_bucket, site_index, fleet)
        nums = s["numbers"] if s["ok"] else None
        if q["type"] == "mix" and nums:
            nums = {"share": nums["share"], "gwh": nums["mwh"], "rooftop": nums["rooftop"]}
        same, within, why = compare(nums, exp)
        res["checked"] += 1
        res["matched"] += within
        res["same_to_the_figure_shown"] += same
        label = f"{q['type']} {q.get('region') or q.get('link') or q.get('station')} {q.get('from', q.get('year'))}..{q.get('to', '')}"
        if not within:
            res["differing"].append(label)
        res["questions"].append({"question": {k: v for k, v in q.items() if k != "link_id"}, "same": same, "within_one": within, "why": why[:6]})
        print(f"  {'same' if same else 'within one' if within else 'DIFFERS'}: {label}", flush=True)
    return res
