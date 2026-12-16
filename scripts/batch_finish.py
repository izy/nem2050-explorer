#!/usr/bin/env python3
"""Turn a finished NUC batch into the files of its results pull request (run by the ops batch-finish
workflow when a batch's pyomo-sem runs end; a person can run it the same way).

    python3 scripts/batch_finish.py --name batch-b-2026-12-17 --cases C05:low,C05:high \\
        --nuc <pyomo-records, every part merged> [--nuc-base <folder with the base solve>] \\
        --records <change records> --builders <builders artifacts> \\
        --nuc-runs 49500000001,49500000002 --base-run 49428352244 \\
        --change-records-run 49500000003 --builders-run 49500000004 \\
        --about "Sweep 1, batch B" --summary summary.json

It writes data/trials/<name>.json, copies the change records into data/results/<name>/records,
judges the batch with scripts/compare_trial.py into data/results/<name>/, puts on the site only the
cases that may go up without a person (below), rebuilds site/data/site.json and writes a summary
of what it did and what is left for a person.

A case goes on the site here only when all of these hold:

- compare_trial.py passes it and marks it publish "yes": the NUC answer counts (Optimal, or stopped
  at its time limit under a 1e-4 gap), every hourly balance is within 1 MW, the NUC base passes the
  same, and the input gate passes (Isaac, 14 and 15 December 2026);
- the builders workflow found that Pyomo and linopy build the same LP for it (15 December 2026);
- it is on the site's list (data/site/content.json) with its hand-written label: a case that isn't
  (slider data, or a card still to be written) is only listed;
- it is not already shown: a shown card is never replaced; its re-solve is compared with the
  published total cost, and Isaac hears of any that differs by more than 0.1% (R11; 16 December
  2026, 7:19 pm);
- it is not held, and not one of the three biggest movers among the batch's cards that could go
  up: those go to Isaac (R9; 14 December 2026, 4:15 pm);
- it has no hand-written note, since a note was written about an earlier answer (R10; hand-written
  words never go up on their own: decision f, 15 December 2026).

Publishing changes only that case's "result" and "confidence" in data/site/content.json, which is
what scripts/automerge_scope.py allows a pull request to merge on its own. Every other case is
listed in the summary for a person.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = Path("data/site/content.json")
SITE = Path("site/data/site.json")
# The pages built from content.json's result pointers, in order (each later one reads site.json).
# Every one is rebuilt after a pointer changes, or its own test fails ("committed page data is current").
BUILDERS = ["scripts/build_site.py", "scripts/build_reality.py"]
TESTS = Path("data/assumptions/test-scenarios.json")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
CASE = re.compile(r"^(C[0-9]{2}):([A-Za-z0-9_]+)$")
RUN = re.compile(r"^[0-9]{6,15}$")


def dump(obj, indent: int) -> str:
    return json.dumps(obj, indent=indent, ensure_ascii=False) + "\n"


def parse_cases(text: str) -> list[tuple[str, str]]:
    out = []
    for c in (x.strip() for x in text.split(",")):
        if not c or c == "base":
            continue
        m = CASE.match(c)
        if not m:
            raise SystemExit(f"case {c!r}: want TEST:CASE such as C05:low")
        if m.groups() not in out:
            out.append(m.groups())
    if not out:
        raise SystemExit("no cases")
    return out


def builders_matched(folder: Path | None, scen: str, cases: list[tuple[str, str]]) -> list[str]:
    """TEST:CASE for each case whose builders artifact (builders-<run>-<scen>-<TEST>-<case>/compare.json,
    or a folder named <scen>-<TEST>-<case>) says the two LPs match."""
    out = []
    if not folder or not folder.is_dir():
        return out
    for t, c in cases:
        tail = f"{scen}-{t}-{c}"
        hits = [d for d in folder.iterdir() if d.is_dir() and (d.name == tail or d.name.endswith("-" + tail))]
        for d in hits:
            f = d / "compare.json"
            if f.exists() and json.loads(f.read_text()).get("match") is True:
                out.append(f"{t}:{c}")
                break
    return out


def copy_records(src: Path | None, dest: Path, scen: str, cases: list[tuple[str, str]]) -> list[str]:
    """Each case's change record (change-record-<scen>-<TEST>-<case>/ or <scen>-<TEST>-<case>/, with
    record.json and record.md) into dest/<scen>-<TEST>-<case>/. Returns the cases with none."""
    missing = []
    for t, c in cases:
        tail = f"{scen}-{t}-{c}"
        cand = [src / f"change-record-{tail}", src / tail] if src and src.is_dir() else []
        d = next((x for x in cand if (x / "record.json").exists()), None)
        if d is None:
            missing.append(f"{t}:{c}")
            continue
        (dest / tail).mkdir(parents=True, exist_ok=True)
        for f in ("record.json", "record.md"):
            if (d / f).exists():
                shutil.copyfile(d / f, dest / tail / f)
    return missing


def trial_file(a, cases, content: dict, tests: dict, matched: list[str], model_commit: str | None,
               solver: str | None, today: str) -> dict:
    titles = {x["id"]: x.get("title") for x in content["assumptions"]}
    assumptions = []
    for t in dict.fromkeys(t for t, _ in cases):
        mine = [c for tt, c in cases if tt == t]
        assumptions.append({
            "test": t,
            "name": titles.get(t) or tests.get(t, {}).get("assumption") or t,
            "low": "low" if "low" in mine else None,
            "high": "high" if "high" in mine else None,
            "extra": [c for c in mine if c not in ("low", "high")],
            "nuc_sample": None,
        })
    runs = a.nuc_runs.split(",")
    return {
        "about": a.about or f"Batch {a.name}, judged by the batch-finish workflow.",
        "scenario": a.scenario,
        "status": f"solved and judged {today} (pyomo-sem run{'s' if len(runs) > 1 else ''} {', '.join(runs)}), by the batch-finish workflow",
        "pass_test": {
            "set_by": "Isaac, 15 December 2026: publish from the NUC answers alone, with the builders workflow as the independent check",
            "nuc_answer": [
                "model status Optimal, or stopped at its 30-minute limit and accepted by run_sem.py with HiPO's last gap under 1e-4",
                "every hourly demand-supply balance row within 1 MW (run_sem.py's check on the answer)",
                "the NUC base passes the same",
            ],
            "builders": "the builders workflow builds each case on Ren70 with both ports and finds the same LP; a case without that match is not published",
            "publishing": "held results and the three biggest movers go to Isaac first; everything else publishes as it passes (Isaac, 15 December 2026); "
                          "results data, generated labels and site.json merge on their own, hand-written words never (decision f)",
            "input_checks": {
                "decided": "Isaac, 14 December 2026, 4:15 pm",
                "record": f"scripts/change_record.py (change-records workflow, explorer run {a.change_records_run or 'not given'}), stored in data/results/{a.name}/records",
                "gate": "held if total cost moves against the expected direction by more than 1e-4, or the record does something the label doesn't say",
                "mix": "fixed at trial batch 1's values (config/mix-thresholds.json)",
            },
        },
        "nuc": {
            "workflow": "pyomo-sem (ops)",
            "run_id": a.nuc_runs,
            "runs": f"pyomo-sem run{'s' if len(runs) > 1 else ''} {', '.join(runs)}: model {(model_commit or '?')[:7]}, "
                    f"dispatched by the ops batch workflow{f' (run {a.batch_run})' if a.batch_run else ''} with its standard settings",
            "solver": solver or "see each case's run record",
            "base_run_id": a.base_run,
            "base": f"Renewable 70% solve of pyomo-sem run {a.base_run}" if a.base_run else "this run's own Renewable 70% solve",
        },
        "builders": {
            "workflow": "builders (explorer)",
            "run": a.builders_run or "",
            "date": today,
            "result": "the Pyomo and linopy ports build the same LP on Renewable 70% for each case listed (scripts/check_builders.py: every kind of difference 0)",
            "matched": matched,
        },
        "assumptions": assumptions,
    }


def solver_note(nuc: Path, scen: str, cases) -> tuple[str | None, str | None]:
    for t, c in cases:
        f = nuc / f"{scen}-{t}-{c}" / "run-record.json"
        if f.exists():
            r = json.loads(f.read_text())
            s = r.get("solver") or {}
            b = s.get("build") or {}
            txt = "HiGHS HiPO" + (f", patched build of highs-build run {b.get('built_in_run')}" if b.get("built_in_run") else "") \
                + (f" (SHA-256 {b.get('binary_sha256')})" if b.get("binary_sha256") else "")
            return r.get("model_commit"), txt
    return None, None


def published_vs_new(root: Path, cc: dict, test: str, case: str, new_musd) -> dict:
    """A shown card's published total cost (from the results file it is shown from) against the
    re-solve's, as a share of the published figure."""
    path = cc.get("result")
    if not path or not (root / path).exists() or new_musd is None:
        return {"published_total_cost_musd": None, "new_total_cost_musd": new_musd, "differs_pct": None,
                "over_0_1pct": None, "why": "the card is shown from an older run record, so compare it by hand" if not path else ""}
    pub = json.loads((root / path).read_text())
    old = next((c.get("total_cost_musd") for e in pub["assumptions"] if e["test"] == test for c in e["cases"] if c["case"] == case), None)
    if not old:
        return {"published_total_cost_musd": None, "new_total_cost_musd": new_musd, "differs_pct": None, "over_0_1pct": None}
    d = 100 * (new_musd - old) / old
    return {"published_total_cost_musd": old, "new_total_cost_musd": new_musd, "differs_pct": round(d, 4), "over_0_1pct": abs(d) > 0.1}


def run(cmd: list[str], root: Path) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stdout[-4000:] + p.stderr[-4000:])
        raise SystemExit(f"{' '.join(cmd[:3])} failed ({p.returncode})")
    return p


def build_pages(root: Path) -> None:
    for b in BUILDERS:
        if (root / b).exists():
            run([sys.executable, "-I", str(root / b)], root)


def site_confidence(site: dict, test: str, case: str) -> str | None:
    for a in site.get("assumptions", []):
        if a["id"] == test:
            for c in a["cases"]:
                if c["case"] == case:
                    return c["confidence"]
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--name", required=True, help="the batch's name: data/trials/<name>.json and data/results/<name>/")
    ap.add_argument("--cases", required=True, help="TEST:CASE, comma separated (base is ignored)")
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--nuc", required=True, type=Path, help="pyomo-sem records: <scenario>-<TEST>-<case>/ folders")
    ap.add_argument("--nuc-base", type=Path, help="folder with the base solve (default <nuc>/<scenario>)")
    ap.add_argument("--records", type=Path, help="change records (change-record-<scen>-<TEST>-<case>/ folders)")
    ap.add_argument("--builders", type=Path, help="builders artifacts (builders-<run>-<scen>-<TEST>-<case>/compare.json)")
    ap.add_argument("--nuc-runs", required=True, help="the pyomo-sem run ids, comma separated")
    ap.add_argument("--base-run", default="", help="the pyomo-sem run whose base solve is used, when not this batch's own")
    ap.add_argument("--change-records-run", default="")
    ap.add_argument("--builders-run", default="")
    ap.add_argument("--batch-run", default="", help="the ops batch workflow run that dispatched it")
    ap.add_argument("--about", default="")
    ap.add_argument("--no-publish", action="store_true", help="judge only: put nothing on the site")
    ap.add_argument("--summary", type=Path, help="write the summary (JSON) here")
    ap.add_argument("--root", type=Path, default=ROOT, help="the repository to write in (default: this one)")
    a = ap.parse_args(argv)
    root = a.root.resolve()

    if not NAME.match(a.name):
        raise SystemExit("name: lower-case letters, digits and hyphens, such as batch-b-2026-12-17")
    for r in [x for x in a.nuc_runs.split(",")] + [x for x in (a.base_run, a.change_records_run, a.builders_run, a.batch_run) if x]:
        if not RUN.match(r):
            raise SystemExit(f"run id {r!r}: digits only")
    trial_path = root / "data/trials" / f"{a.name}.json"
    out = root / "data/results" / a.name
    if trial_path.exists() or out.exists():
        raise SystemExit(f"{a.name} already exists (data/trials or data/results): choose another name")
    cases = parse_cases(a.cases)
    scen = a.scenario
    nuc = a.nuc.resolve()
    base = (a.nuc_base or nuc / scen).resolve()
    if not (base / "results.csv").exists():
        raise SystemExit(f"no base solve at {base}")
    content = json.loads((root / CONTENT).read_text())
    tests = json.loads((root / TESTS).read_text())["tests"]
    unknown = [f"{t}:{c}" for t, c in cases if c not in tests.get(t, {}).get("cases", {})]
    if unknown:
        raise SystemExit(f"not in {TESTS}: {', '.join(unknown)}")
    today = datetime.now(ZoneInfo("Australia/Brisbane")).strftime("%-d %B %Y")

    matched = builders_matched(a.builders, scen, cases)
    no_record = copy_records(a.records, out / "records", scen, cases)
    model_commit, solver = solver_note(nuc, scen, cases)
    trial = trial_file(a, cases, content, tests, matched, model_commit, solver, today)
    trial_path.write_text(dump(trial, 1))
    run([sys.executable, "-I", str(root / "scripts/compare_trial.py"), "--trial", str(trial_path), "--nuc", str(nuc),
         "--nuc-base", str(base), "--out", str(out)], root)
    res = json.loads((out / "results.json").read_text())

    by_case = {(e["test"], c["case"]): c for e in res["assumptions"] for c in e["cases"]}
    in_content = {(x["id"], c["case"]): c for x in content["assumptions"] for c in x["cases"]}
    summary = {"name": a.name, "cases": [f"{t}:{c}" for t, c in cases], "published": [],
               "for_isaac": {"held": [], "biggest_movers": [], "resolves_differ": []},
               "for_a_chat": {"not_passing": [], "not_solved": [], "builders_not_matched": [], "no_change_record": no_record,
                              "not_on_the_site_list": [], "has_a_note": [], "already_shown": [], "refused_by_the_site": []},
               "changes": {}}
    # Order matters. A case that isn't a card on the site (slider data, or a card still to be written)
    # can't go up, so it is only listed (Isaac, 16 Dec, 7:19 pm: slider data needs no movers check).
    # A card already shown is never replaced; its re-solve is compared with the published figure and
    # Isaac hears of any that differs by more than 0.1% of total cost (R11; Isaac, 7:19 pm). The three
    # biggest movers (R9) are counted among the rest: the cards that could go up.
    candidates = []
    for t, c in cases:
        k, r = f"{t}:{c}", by_case.get((t, c), {})
        ch = (r.get("change_vs_base") or {}).get("total_cost_pct")
        summary["changes"][k] = ch
        cc = in_content.get((t, c))
        state = {"passes": r.get("passes"), "publish": r.get("publish"), "gate": r.get("gate")}
        if "result" not in r:
            summary["for_a_chat"]["not_solved"].append({"case": k, "status": r.get("status", "not in the results")})
        elif cc is None:
            summary["for_a_chat"]["not_on_the_site_list"].append({"case": k, "total_cost_pct": ch, **state})
        elif cc.get("confidence") == "checked":
            entry = {"case": k, "shown_from": cc.get("result") or cc.get("run"), **state,
                     **published_vs_new(root, cc, t, c, r.get("total_cost_musd"))}
            summary["for_a_chat"]["already_shown"].append(entry)
            if entry.get("over_0_1pct"):
                summary["for_isaac"]["resolves_differ"].append(entry)
        else:
            candidates.append((t, c, r, cc, ch))
    movers = {(t, c) for t, c, *_ in sorted(candidates, key=lambda x: -abs(x[4] or 0))[:3]} if candidates else set()
    publish = []
    for t, c, r, cc, ch in candidates:
        k = f"{t}:{c}"
        if r.get("gate") == "held":
            summary["for_isaac"]["held"].append({"case": k, "why": r.get("held_reason"), "total_cost_pct": ch})
        elif (t, c) in movers:
            summary["for_isaac"]["biggest_movers"].append({"case": k, "total_cost_pct": ch, "passes": r.get("passes")})
        elif not (r.get("passes") and r.get("publish") == "yes"):
            summary["for_a_chat"]["not_passing"].append({"case": k, "publish": r.get("publish")})
        elif k not in matched:
            summary["for_a_chat"]["builders_not_matched"].append(k)
        elif cc.get("note"):
            summary["for_a_chat"]["has_a_note"].append({"case": k, "note": cc["note"]})
        else:
            publish.append((t, c))

    result_path = f"data/results/{a.name}/results.json"
    if a.no_publish:
        publish = []
    if publish:
        before = (root / CONTENT).read_text()
        for t, c in publish:
            in_content[(t, c)]["result"] = result_path
            in_content[(t, c)]["confidence"] = "checked"
        (root / CONTENT).write_text(dump(content, 2))
        build_pages(root)
        site = json.loads((root / SITE).read_text())
        refused = [(t, c) for t, c in publish if site_confidence(site, t, c) != "checked"]
        if refused:
            # The site's own checks would not show these (build_site.py turns them to "being checked"):
            # leave them as they were, so content.json says only what the page shows.
            content = json.loads(before)
            in_content = {(x["id"], cc["case"]): cc for x in content["assumptions"] for cc in x["cases"]}
            publish = [p for p in publish if p not in refused]
            for t, c in publish:
                in_content[(t, c)]["result"] = result_path
                in_content[(t, c)]["confidence"] = "checked"
            (root / CONTENT).write_text(dump(content, 2) if publish else before)
            summary["for_a_chat"]["refused_by_the_site"] = [f"{t}:{c}" for t, c in refused]
    build_pages(root)
    summary["published"] = [f"{t}:{c}" for t, c in publish]
    summary["needs_a_person"] = bool(any(summary["for_isaac"].values())
                                     or any(v for k, v in summary["for_a_chat"].items() if k not in ("already_shown", "not_on_the_site_list")))
    if a.summary:
        a.summary.write_text(dump(summary, 1))
        print(f"{a.name}: {len(summary['published'])} published; summary in {a.summary}")
    else:
        print(dump(summary, 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
