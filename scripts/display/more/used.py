"""Emissions of the power each state used, a value a day, for the MCP server's emissions_of_power_used (daily and monthly rows).

  summary/used/<year>.json   for each day and state: tonnes of the power used, those that came with imports, and the MWh used,
                             beside the tonnes and MWh its own power stations sent out

Each 5 minutes is worked out on its own and the day's results are added up, the same way and from the same files as the tool's
5-minute detail (nemdata/src/more/emissions_used.js, which says how), so a day's row and its 5-minute rows agree.

    run(ctx): build [from] [to]     every year from 2010, or a range of years (YYYY)
    daily(ctx)                      the newest day's year, and the year before while January's figures are still settling
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("summary/used/",)
FIRST_DAY = "2010-12-01"
STATES = ("nsw", "qld", "sa", "tas", "vic")
PER_DAY = 288
METHOD = ("Estimated: a state's supply is what its own power stations sent out plus what flowed in from other states, and all of it, used in the state or "
          "sent on, carries the average emissions per MWh of that mix, worked out for the five states together in each 5 minutes and added up over the day. "
          "Output and emissions are those of the emissions files, and flows are AEMO's dispatch targets for each interconnector. Rooftop solar isn't counted.")
SOURCE = "AEMO's records, as in the emissions and interconnector files"


def used_by_state(made, sent, flows):
    """Every state in many intervals at once. made and sent: tonnes and MWh, [interval, state]; flows[t, i, j]: MWh from state i to j.
    Returns the tonnes used, the tonnes of those that came with imports, and the MWh used, [interval, state] each."""
    import numpy as np

    out, into = flows.sum(axis=2), flows.sum(axis=1)
    supply = np.maximum(sent + into, out)   # more sent on than supplied: the rest is rooftop solar or batteries
    n = made.shape[1]
    rows = -np.swapaxes(flows, 1, 2).copy()
    at = np.arange(n)
    empty = supply < 1e-9                   # a state with no supply at all has no mix
    rows[:, at, at] += np.where(empty, 1.0, supply)
    mix = np.linalg.solve(rows, np.where(empty, 0.0, made)[..., None])[..., 0]
    mwh = supply - out
    brought = np.einsum("tki,tk->ti", flows, mix)
    return mix * mwh, np.divide(mwh, supply, out=np.zeros_like(supply), where=~empty) * brought, mwh


def one_day(d: str, month: dict, links: list, flow: dict) -> dict | None:
    """A day's figures by state, or None where no interval has output for every state and a flow for every interconnector."""
    import numpy as np

    at = (int(d[8:]) - 1) * PER_DAY
    nan = lambda v: np.array([float("nan") if x is None else x for x in v] + [float("nan")] * (PER_DAY - len(v)))  # noqa: E731
    if any(month.get(r) is None for r in STATES):
        return None
    sent = np.stack([nan(month[r]["sent_out_mw"][at:at + PER_DAY]) for r in STATES], axis=1)
    made = np.stack([sum(nan(month[r][k][at:at + PER_DAY]) for k in ("coal", "gas", "other")) for r in STATES], axis=1)
    flows = np.zeros((PER_DAY, len(STATES), len(STATES)))
    for name, a, b in links:
        doc = flow.get(name)
        if not doc or not doc.get("flow"):
            return None
        v = nan(doc["flow"][:PER_DAY])
        flows[:, a, b] += np.maximum(v, 0)
        flows[:, b, a] += np.maximum(-v, 0)
    ok = ~(np.isnan(sent).any(axis=1) | np.isnan(made).any(axis=1) | np.isnan(flows).any(axis=(1, 2)))
    if not ok.any():
        return None
    made, sent, flows = made[ok], sent[ok], flows[ok]
    tonnes, imported, mwh = used_by_state(made, sent, flows)
    total = lambda x: [round(float(v) / 12, 2) + 0.0 for v in x.sum(axis=0)]  # noqa: E731
    return {"n": int(ok.sum()), "used_t": total(tonnes), "from_imports_t": total(imported), "used_mwh": total(mwh), "made_t": total(made), "sent_out_mwh": total(sent)}


def one_year(ctx, pool, y: str, newest: str, links: list, foot: dict) -> tuple[int, int]:
    first, last = max(FIRST_DAY, f"{y}-01-01"), min(newest, f"{y}-12-31")
    days = [(date.fromisoformat(first) + timedelta(days=i)).isoformat() for i in range((date.fromisoformat(last) - date.fromisoformat(first)).days + 1)]
    months = sorted({d[:7] for d in days})
    month = dict(zip([(r, m) for m in months for r in STATES], pool.map(lambda x: ctx.site.get(f"emissions/{x[0]}/{x[1]}.json"), [(r, m) for m in months for r in STATES])))
    wanted = [(k, d) for d in days for k, _, _, began in links if began <= d]
    # The newest days' flows can still be only those collected during the day, until AEMO's daily files bring the final ones.
    lately = (date.fromisoformat(newest) - timedelta(days=5)).isoformat()
    file = lambda k, d: ctx.site.get(f"link/{k}/{d}.json") or (ctx.site.get(f"live/link/{k}/{d}.json") if d > lately else None)  # noqa: E731
    got = dict(zip(wanted, pool.map(lambda x: file(*x), wanted)))
    dates, rows = [], []
    for d in days:
        on = [(k, a, b) for k, a, b, began in links if began <= d]
        row = one_day(d, {r: month[(r, d[:7])] for r in STATES}, on, {k: got[(k, d)] for k, _, _ in on})
        if row:
            dates.append(d)
            rows.append(row)
    if not dates:
        return 0, len(days)
    ctx.site.put(f"summary/used/{y}.json", {
        "year": int(y), "time": build.TIME_NOTE, "units": "tonnes of CO2-e and MWh a day", "dates": dates, "intervals": [x["n"] for x in rows],
        "states": {r: {k: [x[k][i] for x in rows] for k in ("used_t", "from_imports_t", "used_mwh", "made_t", "sent_out_mwh")} for i, r in enumerate(STATES)},
        **foot})
    return len(dates), len(days) - len(dates)


def make(ctx, years: list[str], newest: str) -> str:
    now = datetime.now(timezone.utc)
    state = {f"{r.upper()}1": i for i, r in enumerate(STATES)}
    links = [(k, state[v["from"]], state[v["to"]], v["first"]) for k, v in sorted(ctx.site.get("index.json")["links"].items()) if v["from"] in state and v["to"] in state]
    foot = {"method": METHOD, "source": SOURCE, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}
    said = []
    with ThreadPoolExecutor(32) as pool:
        for y in years:
            have, without = one_year(ctx, pool, y, newest, links, foot)
            said.append(f"{y}: {have} days" + (f", {without} without figures" if without else ""))
            print("  " + said[-1], flush=True)
    return "; ".join(said) or "0 years"


def run(ctx) -> str:
    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if word != "build" or len(rest) > 2 or any(not (y.isdigit() and len(y) == 4) for y in rest):
        raise SystemExit("words: build [from] [to], years as YYYY")
    newest = ctx.site.get("status.json")["latest_day"]
    first, last = (int(rest[0]), int(rest[-1])) if rest else (int(FIRST_DAY[:4]), int(newest[:4]))
    return make(ctx, ctx.mine([str(y) for y in range(max(first, int(FIRST_DAY[:4])), min(last, int(newest[:4])) + 1)]), newest)


def daily(ctx) -> str:
    newest = ctx.site.get("status.json")["latest_day"]
    y = int(newest[:4])
    return make(ctx, [str(y - 1), str(y)] if newest[5:7] == "01" else [str(y)], newest)
