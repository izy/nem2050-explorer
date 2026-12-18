"""Each state as one region (test C10 aggregated; nem2050 change T5).

A case with "regions": {"aggregate": "states"} runs CSIRO's model with five regions in place of
fifteen. The fifteen region names stay, so both builders and every report work unchanged: each
state's inputs are pooled into one of its sub-regions (the one with the most demand: SNW, SQ, CSA,
TAS and MEL with CSIRO's 2011 data), and the state's other sub-regions are left empty (no demand,
no resources, no links, nothing they can build that the pooled region can't build as cheaply).

How each input is pooled within a state:

    summed                demand (each period), peak demand (so the reserve margin, which already
                          adds sub-regions' peaks by state, is unchanged), wind and solar resource
                          limits, hydro capacity and inflows, existing and first-of-a-kind capacity,
                          existing storage, home batteries and pumped hydro projects
    resource-weighted     each wind and solar technology's hourly trace, cost factor, connection
                          cost and peak contribution, weighted by each sub-region's resource limit
                          for that technology (CSIRO's data, before a scenario zeroes offshore wind);
                          zone transmission cost (REZTxCost) weighted by all wind and solar limits
    averaged              cost factors, connection costs and emission factors of every other
                          technology and of storage, over the sub-regions where it may be built
    allowed if anywhere   a fuel or a kind of storage is allowed in the state if it is allowed in
                          any of its sub-regions; Snowy 2.0's technology (HydPump159) stays
                          existing-only, as ConMaxPHES159 keeps it in the fifteen-region model
    links                 links inside a state are gone; between two states, the existing
                          capacity each way is the sum of the links between them, and the cost of
                          more is the cheapest of those links (the fifteen-region model could
                          expand whichever it liked)

CSIRO's own 5-region data are not published with SEM v5, so this is our aggregation, stated here
in full. Not with traces or several weather years.
"""
from __future__ import annotations

from collections import defaultdict

VRE = ("SolLargePV", "WindOn", "WindOffFix", "WindOffFloat")
EXISTING_ONLY_STORAGE = ("HydPump159",)  # ConMaxPHES159: no new Snowy 2.0 in the base model

SUMMED_BY_REGION = ("ElecDemand", "HydroChar")                       # key (region, h)
SUMMED_REGION = ("PeakDemand", "HydroCap")                            # key (region,)
SUMMED_TECH_REGION = ("RenCapMax", "ElecConvCapExisting", "ElecStoCapExisting", "ExistingCustBatt",
                      "PHESProjCap", "FOAKProjCap")                   # key (tech, region)
HANDLED = set(SUMMED_BY_REGION + SUMMED_REGION + SUMMED_TECH_REGION) | {
    "VREprofile", "ElecConnectCost", "ElecStoConnectCost", "PeakContribution", "REZTxCost",
    "RegGenCostFactor", "RegStoCostFactor", "FuelAllowed_int", "FuelEmissionFactor", "FOAKProjCapCost",
    "TxCapCost", "TxCapExisting", "OperatingReserve"}


def check_spec(spec) -> None:
    if spec != {"aggregate": "states"}:
        raise ValueError(f'regions: only {{"aggregate": "states"}} is built, not {spec!r}')


def representatives(pd_: dict, rmap: list, region_list: list) -> dict:
    """state -> the sub-region that carries it: the one with the most annual demand."""
    demand = defaultdict(float)
    for (r, _h), v in pd_["ElecDemand"].items():
        demand[r] += float(v)
    out = {}
    for s in dict.fromkeys(s for _r, s in rmap):
        subs = [r for r in region_list if (r, s) in set(rmap)]
        out[s] = max(subs, key=lambda r: (demand[r], -region_list.index(r)))
    return out


def _mean(vals):
    vals = list(vals)
    return sum(vals) / len(vals) if vals else 0.0


def _weighted(pairs):
    """pairs: [(value, weight)]: the weighted mean, or the plain mean when every weight is 0."""
    pairs = list(pairs)
    w = sum(p[1] for p in pairs)
    return sum(v * wt for v, wt in pairs) / w if w > 0 else _mean(v for v, _ in pairs)


def apply(spec: dict, pd_: dict, raw: dict, rmap: list, region_list: list) -> tuple[dict, dict]:
    """The scenario's data with each state as one region. pd_ is not changed. raw: the whole of
    DataUpLoad2050.gdx (for the resource limits before the scenario's exclusions). Returns the new
    data and a log."""
    check_spec(spec)
    regions = [p for p, v in pd_.items() if isinstance(v, dict) and v and _has_region(v, region_list)]
    unknown = sorted(set(regions) - HANDLED)
    if unknown:
        raise ValueError(f"regions: no pooling rule for {unknown}")
    state = dict(rmap)
    rep = representatives(pd_, rmap, region_list)
    subs = {s: [r for r in region_list if state[r] == s] for s in rep}
    home = {r: rep[state[r]] for r in region_list}  # each sub-region's pooled region
    empty = [r for r in region_list if home[r] != r]
    out = dict(pd_)

    def summed(p, pos):
        t = defaultdict(float)
        for k, v in pd_[p].items():
            kk = list(k) if isinstance(k, tuple) else [k]
            kk[pos] = home[kk[pos]]
            t[tuple(kk) if isinstance(k, tuple) else kk[0]] += float(v)
        return dict(t)

    for p in SUMMED_BY_REGION:
        out[p] = summed(p, 0)
    for p in SUMMED_REGION:
        out[p] = summed(p, 0)
    for p in SUMMED_TECH_REGION:
        if p in pd_:
            out[p] = summed(p, 1)

    # Wind and solar: weighted by each sub-region's resource limit for the technology.
    limit = {(t, r): float(raw["RenCapMax"].get((t, r), 0.0)) for t in VRE for r in region_list}
    w = lambda t, r: limit[(t, r)]
    prof = defaultdict(float)
    wsum = {(t, s): sum(w(t, r) for r in subs[s]) for t in VRE for s in subs}
    vre_in_data = {k[0] for k in pd_["VREprofile"]}
    hours = sorted({k[2] for k in pd_["VREprofile"]})
    for t in vre_in_data:
        for s, rs in subs.items():
            weights = {r: (w(t, r) / wsum[(t, s)] if wsum[(t, s)] > 0 else 1.0 / len(rs)) for r in rs}
            for h in hours:
                prof[(t, rep[s], h)] = sum(float(pd_["VREprofile"].get((t, r, h), 0.0)) * weights[r] for r in rs)
    out["VREprofile"] = dict(prof)
    for p in ("PeakContribution", "ElecConnectCost"):
        t2 = {}
        techs = {k[0] for k in pd_[p]}
        for t in techs:
            for s, rs in subs.items():
                have = [r for r in rs if (t, r) in pd_[p]]
                if not have:
                    continue
                if t in VRE:
                    val = _weighted((float(pd_[p][(t, r)]), w(t, r)) for r in have)
                else:
                    val = _mean(float(pd_[p][(t, r)]) for r in _buildable(pd_, t, have))
                for r in rs:
                    t2[(t, r)] = val  # the state's other sub-regions get the same: never cheaper
        out[p] = t2
    vre_limit = {r: sum(limit[(t, r)] for t in VRE) for r in region_list}
    rez = {}
    for s, rs in subs.items():
        have = [r for r in rs if r in pd_["REZTxCost"]]
        if have:
            val = _weighted((float(pd_["REZTxCost"][r]), vre_limit[r]) for r in have)
            for r in rs:
                rez[r] = val
    out["REZTxCost"] = rez

    # Every other technology's cost factor: averaged where it may be built.
    gen = {}
    for t in {k[1] for k in pd_["RegGenCostFactor"]}:
        for s, rs in subs.items():
            have = [r for r in rs if (r, t) in pd_["RegGenCostFactor"]]
            if not have:
                continue
            if t in VRE:
                val = _weighted((float(pd_["RegGenCostFactor"][(r, t)]), w(t, r)) for r in have)
            else:
                val = _mean(float(pd_["RegGenCostFactor"][(r, t)]) for r in _buildable(pd_, t, have))
            for r in rs:
                gen[(r, t)] = val
    out["RegGenCostFactor"] = gen

    # Storage: allowed in the state if allowed anywhere in it (a non-zero factor), at the average
    # factor and connection cost of the sub-regions where it is allowed; only the pooled region may build.
    sto, stoc = {}, {}
    for t in {k[1] for k in pd_["RegStoCostFactor"]}:
        for s, rs in subs.items():
            on = [r for r in rs if float(pd_["RegStoCostFactor"].get((r, t), 0.0)) != 0.0]
            for r in rs:
                sto[(r, t)] = 0.0
            if on and t not in EXISTING_ONLY_STORAGE:
                sto[(rep[s], t)] = _mean(float(pd_["RegStoCostFactor"][(r, t)]) for r in on)
            cc = [float(pd_["ElecStoConnectCost"][(t, r)]) for r in (on or rs) if (t, r) in pd_["ElecStoConnectCost"]]
            if cc:
                for r in rs:
                    stoc[(t, r)] = _mean(cc)
    out["RegStoCostFactor"] = sto
    out["ElecStoConnectCost"] = stoc

    # Fuels: allowed in the pooled region if allowed anywhere in the state; never in the others.
    fa, fe = {}, {}
    for t in {k[0] for k in pd_["FuelAllowed_int"]}:
        for s, rs in subs.items():
            vals = [float(pd_["FuelAllowed_int"].get((t, r), 0.0)) for r in rs]
            for r in rs:
                fa[(t, r)] = 0.0
            fa[(t, rep[s])] = max(vals)
    for t in {k[0] for k in pd_["FuelEmissionFactor"]}:
        for s, rs in subs.items():
            have = [r for r in rs if (t, r) in pd_["FuelEmissionFactor"]]
            if have:
                val = _mean(float(pd_["FuelEmissionFactor"][(t, r)]) for r in _buildable(pd_, t, have))
                for r in rs:
                    fe[(t, r)] = val
    out["FuelAllowed_int"] = fa
    out["FuelEmissionFactor"] = fe

    # First-of-a-kind cost ($/MW): moves with its project to the pooled region.
    foak_cost = defaultdict(list)
    for (t, r), v in pd_["FOAKProjCapCost"].items():
        foak_cost[(t, home[r])].append((float(v), float(pd_["FOAKProjCap"].get((t, r), 0.0))))
    out["FOAKProjCapCost"] = {k: _weighted(v) for k, v in foak_cost.items()}

    # Links between states.
    cap, cost = defaultdict(float), {}
    for (a, b), v in pd_["TxCapExisting"].items():
        if state[a] != state[b]:
            cap[(home[a], home[b])] += float(v)
    for (a, b), v in pd_["TxCapCost"].items():
        if state[a] != state[b] and float(v) != 0.0:
            k = (home[a], home[b])
            cost[k] = min(cost.get(k, float(v)), float(v))
    out["TxCapExisting"] = dict(cap)
    out["TxCapCost"] = cost

    log = {"aggregate": "states", "pooled_into": rep, "emptied": empty,
           "links_between_states": sorted(f"{a}-{b}" for a, b in cost),
           "totals_kept": {p: round(sum(float(v) for v in pd_[p].values()), 3)
                           for p in ("ElecDemand", "RenCapMax", "HydroCap", "ElecStoCapExisting")}}
    return out, log


def _has_region(table: dict, region_list: list) -> bool:
    k = next(iter(table))
    return any(x in region_list for x in (k if isinstance(k, tuple) else (k,)))


def _buildable(pd_: dict, tech: str, regions: list) -> list:
    """The regions where a fuel technology may run (FuelAllowed_int), or all of them if it may run
    nowhere in the state or is not a fuel technology."""
    on = [r for r in regions if float(pd_["FuelAllowed_int"].get((tech, r), 0.0)) != 0.0]
    return on or regions
