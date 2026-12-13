#!/usr/bin/env python3
"""Compare two LP files row by row and column by column, by name.

Used to check that our Pyomo (or linopy) model of SEM builds the same linear program as
CSIRO's GAMS model. The GAMS side is the MPS file the ops repository's gams-reference
workflow writes with `export_mps` (HiGHS write_model_file); the other side is an LP or MPS
file written by our model with symbolic names. Both are read with HiGHS.

Names are brought to GAMS's form, e.g. ElecEnergyProd(USCBlack,NQ,1) and
ConMaxElecTx(NQ,CQ,7). Pyomo's LP writer names rows c_u_Con...(a_b_c)_, c_l_..., c_e_...;
those prefixes and the trailing underscore are dropped and "_" inside the brackets becomes ",".

Rows are compared after bringing both to one orientation: a "greater than" row is negated
into a "less than" row, and an equality row is signed so that its first coefficient (by
column name) is positive. Zero coefficients are ignored. A coefficient, bound or cost
matches when |a - b| <= atol + rtol * max(|a|, |b|).

    python3 scripts/compare_lp.py <gams.mps> <ours.lp> [--rtol 1e-9] [--atol 1e-12] [--json out.json]
        [--append-index ConStoNetSOC=4380]

--names FILE renames our side's rows and columns first: tab-separated lines "LP name<TAB>GAMS name",
as models/linopy/sem_linopy.py write_names() gives for linopy's x<label> and c<label> names.

--append-index FAMILY=VALUE adds VALUE as a last index to our rows of that family. CSIRO's Pyomo
code indexes ConStoNetSOC by storage and region; GAMS indexes it by storage, region and period,
with the condition ord(h) = card(h), so its rows end in 4380. This is the default.

Exit status 0 when everything matches.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter

import numpy as np
import highspy
import scipy.sparse as sp

PYOMO_ROW = re.compile(r"^c_[ule]_(.*)_$")


def gams_name(name: str) -> str:
    m = PYOMO_ROW.match(name)
    if m:
        name = m.group(1)
    if "(" in name and name.endswith(")"):
        head, _, rest = name.partition("(")
        name = f"{head}({rest[:-1].replace('_', ',')})"
    return name


def _append(name: str, append: dict[str, str]) -> str:
    fam = family(name)
    if fam in append and name.endswith(")"):
        return f"{name[:-1]},{append[fam]})"
    return name


def family(name: str) -> str:
    return name.split("(", 1)[0]


def read(path: str, append: dict[str, str] | None = None, rename: dict[str, str] | None = None):
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    st = h.readModel(path)
    if st == highspy.HighsStatus.kError:
        sys.exit(f"HiGHS could not read {path}")
    lp = h.getLp()
    a = lp.a_matrix_
    if a.format_ != highspy.MatrixFormat.kColwise:
        sys.exit("expected a column-wise matrix")
    mat = sp.csc_matrix((np.asarray(a.value_), np.asarray(a.index_), np.asarray(a.start_)),
                        shape=(lp.num_row_, lp.num_col_)).tocsr()
    mat.eliminate_zeros()
    return {
        "rows": [_append(gams_name(rename.get(n, n) if rename else n), append or {}) for n in lp.row_names_],
        "cols": [gams_name(rename.get(n, n) if rename else n) for n in lp.col_names_],
        "A": mat,
        "cost": np.asarray(lp.col_cost_), "offset": lp.offset_,
        "sense": int(lp.sense_ == highspy.ObjSense.kMaximize) and -1 or 1,
        "rlo": np.asarray(lp.row_lower_), "rup": np.asarray(lp.row_upper_),
        "clo": np.asarray(lp.col_lower_), "cup": np.asarray(lp.col_upper_),
    }


def orient(m: dict, col_rank: np.ndarray):
    """Per-row sign that brings each row to the canonical orientation, and the row's bound."""
    inf = highspy.kHighsInf
    lo, up, A = m["rlo"], m["rup"], m["A"]
    sign = np.ones(len(lo))
    ge = (lo > -inf) & (up >= inf)
    sign[ge] = -1.0
    eq = lo == up
    if eq.any():
        idx = np.where(eq)[0]
        for i in idx:  # equalities: first coefficient by column name positive
            s, e = A.indptr[i], A.indptr[i + 1]
            if e > s:
                j = A.indices[s:e][np.argmin(col_rank[A.indices[s:e]])]
                if A[i, j] < 0:
                    sign[i] = -1.0
    bound = np.where(sign > 0, np.where(up < inf, up, lo), -lo)
    kind = np.where(eq, "E", np.where((lo > -inf) & (up < inf), "R", "L"))
    return sign, bound, kind


def close(a, b, rtol, atol):
    return np.abs(a - b) <= atol + rtol * np.maximum(np.abs(a), np.abs(b))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gams")
    ap.add_argument("ours")
    ap.add_argument("--rtol", type=float, default=1e-9)
    ap.add_argument("--atol", type=float, default=1e-12)
    ap.add_argument("--json")
    ap.add_argument("--show", type=int, default=10, help="examples to print for each kind of difference")
    ap.add_argument("--append-index", action="append", default=None, metavar="FAMILY=VALUE")
    ap.add_argument("--names", help="our side's LP name to GAMS name, tab separated")
    args = ap.parse_args()
    append = dict(a.split("=", 1) for a in (args.append_index if args.append_index is not None else ["ConStoNetSOC=4380"]))

    rename = None
    if args.names:
        with open(args.names) as f:
            rename = dict(line.rstrip("\n").split("\t", 1) for line in f if line.strip())
    g, o = read(args.gams), read(args.ours, append, rename)
    report: dict = {"gams": {"rows": len(g["rows"]), "cols": len(g["cols"]), "nnz": int(g["A"].nnz)},
                    "ours": {"rows": len(o["rows"]), "cols": len(o["cols"]), "nnz": int(o["A"].nnz)}}

    # Columns
    gcol = {n: i for i, n in enumerate(g["cols"])}
    ocol = {n: i for i, n in enumerate(o["cols"])}
    only_g = [n for n in g["cols"] if n not in ocol]
    only_o = [n for n in o["cols"] if n not in gcol]
    report["cols_only_gams"] = {"count": len(only_g), "by_family": Counter(map(family, only_g)), "examples": only_g[:args.show]}
    report["cols_only_ours"] = {"count": len(only_o), "by_family": Counter(map(family, only_o)), "examples": only_o[:args.show]}

    # Map our columns into GAMS's column order; columns only we have go after GAMS's.
    extra = {n: len(g["cols"]) + k for k, n in enumerate(only_o)}
    o2g = np.array([gcol.get(n, extra.get(n, -1)) for n in o["cols"]])
    ncol = len(g["cols"]) + len(only_o)
    names = g["cols"] + only_o
    col_rank = np.empty(ncol, dtype=np.int64)
    col_rank[np.argsort(np.array(names, dtype=object))] = np.arange(ncol)

    # Costs and bounds on shared columns
    shared_o = np.array([i for i, n in enumerate(o["cols"]) if n in gcol])
    shared_g = o2g[shared_o]
    with np.errstate(invalid="ignore"):
        ok = close(g["cost"][shared_g] * g["sense"], o["cost"][shared_o] * o["sense"], args.rtol, args.atol)
    bad = shared_g[~ok]
    report["cost_mismatch"] = {"count": int(len(bad)),
                               "examples": [[g["cols"][j], float(g["cost"][j]), float(o["cost"][shared_o[k]])]
                                            for k, j in list(zip(np.where(~ok)[0], bad))[:args.show]]}
    report["objective_offset"] = {"gams": g["offset"], "ours": o["offset"]}
    for key in ("clo", "cup"):
        a, b = g[key][shared_g], o[key][shared_o]
        with np.errstate(invalid="ignore"):
            okb = (a == b) | close(a, b, args.rtol, args.atol)
        report[f"col_bound_{key}_mismatch"] = {
            "count": int((~okb).sum()),
            "examples": [[g["cols"][shared_g[k]], float(a[k]), float(b[k])] for k in np.where(~okb)[0][:args.show]]}

    # Rows
    grow = {n: i for i, n in enumerate(g["rows"])}
    orow = {n: i for i, n in enumerate(o["rows"])}
    only_gr = [n for n in g["rows"] if n not in orow]
    only_or = [n for n in o["rows"] if n not in grow]
    report["rows_only_gams"] = {"count": len(only_gr), "by_family": Counter(map(family, only_gr)), "examples": only_gr[:args.show]}
    report["rows_only_ours"] = {"count": len(only_or), "by_family": Counter(map(family, only_or)), "examples": only_or[:args.show]}

    Ao = o["A"].tocoo()
    Ao = sp.csr_matrix((Ao.data, (Ao.row, o2g[Ao.col])), shape=(len(o["rows"]), ncol))
    Ag = sp.csr_matrix((g["A"].data, g["A"].indices, g["A"].indptr), shape=(len(g["rows"]), ncol))
    og = {"rlo": o["rlo"], "rup": o["rup"], "A": Ao}
    gg = {"rlo": g["rlo"], "rup": g["rup"], "A": Ag}
    sg, bg, kg = orient(gg, col_rank)
    so, bo, ko = orient(og, col_rank)

    pairs = [(grow[n], orow[n]) for n in g["rows"] if n in orow]
    gi = np.array([p[0] for p in pairs])
    oi = np.array([p[1] for p in pairs])
    Gs = sp.diags(sg[gi]) @ Ag[gi]
    Os = sp.diags(so[oi]) @ Ao[oi]
    # An entry differs when |g - o| > atol + rtol * max(|g|, |o|).
    E = (abs(Gs - Os) - args.rtol * abs(Gs).maximum(abs(Os))).tocoo()
    bad_rows = np.unique(E.row[E.data > args.atol])
    kind_bad = np.where(kg[gi] != ko[oi])[0]
    bnd_bad = np.where(~close(bg[gi], bo[oi], args.rtol, args.atol))[0]

    def row_detail(k):
        i, j = gi[k], oi[k]
        gr = {names[c]: float(v) * sg[i] for c, v in zip(Ag[i].indices, Ag[i].data)}
        orr = {names[c]: float(v) * so[j] for c, v in zip(Ao[j].indices, Ao[j].data)}
        diff = {c: [gr.get(c), orr.get(c)] for c in sorted(set(gr) | set(orr))
                if gr.get(c) is None or orr.get(c) is None or not close(np.array(gr[c]), np.array(orr[c]), args.rtol, args.atol)}
        return {"row": g["rows"][i], "kind": [str(kg[i]), str(ko[j])], "bound": [float(bg[i]), float(bo[j])],
                "coef_diff": dict(list(diff.items())[:8])}

    report["row_coef_mismatch"] = {"count": int(len(bad_rows)), "by_family": Counter(family(g["rows"][gi[k]]) for k in bad_rows),
                                   "examples": [row_detail(k) for k in bad_rows[:args.show]]}
    report["row_kind_mismatch"] = {"count": int(len(kind_bad)), "by_family": Counter(family(g["rows"][gi[k]]) for k in kind_bad),
                                   "examples": [row_detail(k) for k in kind_bad[:args.show]]}
    report["row_bound_mismatch"] = {"count": int(len(bnd_bad)), "by_family": Counter(family(g["rows"][gi[k]]) for k in bnd_bad),
                                    "examples": [row_detail(k) for k in bnd_bad[:args.show]]}
    report["rtol"], report["atol"], report["append_index"] = args.rtol, args.atol, append
    problems = sum(report[k]["count"] for k in report if isinstance(report[k], dict) and "count" in report[k])
    report["match"] = problems == 0
    text = json.dumps(report, indent=2, default=lambda x: dict(x) if isinstance(x, Counter) else str(x))
    print(text)
    if args.json:
        with open(args.json, "w") as f:
            f.write(text + "\n")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
