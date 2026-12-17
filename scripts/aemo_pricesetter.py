"""Command line for scripts/aemo/pricesetter.py: AEMO's price-setter files from the NEMDE archive.

Standard library only. Exit codes: 0 done, 3 refused (everything stopped; nothing retries it),
4 stopped cleanly (a quiet window, another AEMO job running, or the deadline: run again later), 1 other.

    python3 -I scripts/aemo_pricesetter.py explore --record explore.json
    python3 -I scripts/aemo_pricesetter.py fetch --month 2026-11 --out DIR --record run.json [--deadline 00:45]

GH_TOKEN, when set, lets `busy()` see the ops repository's AEMO jobs as well as this one's.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import nemweb, pricesetter  # noqa: E402

ACCOUNT_ID = "732e03784574ac9dc6ee07b3d0b380a4"  # as scripts/aemo/r2.py

# Jobs that talk to AEMO; none may run alongside a price-setter fetch.
AEMO_JOBS = [("izy/nem2050-explorer", "aemo-daily.yml"), ("izy/nem2050-explorer", "aemo-backfill.yml"),
             ("izy/nem2050-explorer-ops", "aemo-perishable.yml")]
ACTIVE = {"queued", "in_progress", "waiting", "requested", "pending"}


def busy() -> str | None:
    token = os.environ.get("GH_TOKEN")
    for repo, wf in AEMO_JOBS:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/{wf}/runs?per_page=10",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "nem2050-explorer/aemo-pricesetter",
                                              **({"Authorization": f"Bearer {token}"} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                runs = json.load(resp)["workflow_runs"]
        except urllib.error.HTTPError as e:
            if e.code == 404 and not token:
                continue  # a private repository without a token: can't see it
            return f"couldn't check {wf} (HTTP {e.code}): stopping to be safe"
        except OSError as e:
            return f"couldn't check {wf} ({e}): stopping to be safe"
        if any(r.get("status") in ACTIVE for r in runs):
            return f"{wf} is running: no AEMO requests alongside it"
    return None


def deadline_today(hhmm: str) -> datetime:
    now = datetime.now(pricesetter.MARKET)
    h, m = map(int, hhmm.split(":"))
    d = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return d if d > now else d + timedelta(days=1)


def fetch_to_bucket(a, months: list[str], deadline) -> dict:
    """Month by month: skip a month the bucket already holds complete (no AEMO request), else fetch it and
    hand it over. The key is proven first with a small write and read-back, before any AEMO request."""
    from aemo import handoff
    bucket = handoff.Bucket.from_env(ACCOUNT_ID, a.to_bucket)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    probe, body = f"{a.prefix}runs/key-check-{stamp}.json", json.dumps({"at": stamp}).encode()
    bucket.put_bytes(probe, body)
    if bucket.get(probe) != body:
        raise SystemExit("the bucket key could not write and read back a test file: nothing fetched")
    if getattr(a, "key_check_only", False):
        return {"bucket": a.to_bucket, "key_check": probe, "months": {}, "refused": None, "stopped": None}
    down, up = pricesetter.handoff.Throttle(a.rate_kb * 1000), pricesetter.handoff.Throttle(a.rate_kb * 1000)
    run = {"bucket": a.to_bucket, "prefix": a.prefix, "months": {}, "skipped": [], "refused": None, "stopped": None,
           "started": stamp}
    for month in months:
        if deadline and datetime.now(timezone.utc) >= deadline:
            run["stopped"] = "deadline"
            break
        if pricesetter.month_in_bucket(bucket, a.prefix, month):
            run["skipped"].append(month)
            continue
        part = pricesetter.fetch([month], a.out, throttle=down, pause=a.pause_seconds, busy=busy,
                                 require_every_day=getattr(a, "recent", False))
        run["months"].update(part["months"])
        if part["months"].get(month, {}).get("waiting"):
            continue  # not complete on AEMO's side yet: nothing handed over; the next monthly run tries again
        if part["refused"]:
            run["refused"] = part["refused"]
            pricesetter.refusal_marker(bucket, a.prefix, month, part["refused"], datetime.now(timezone.utc))
            break
        if part["stopped"]:
            run["stopped"] = part["stopped"]
            break
        run["months"][month]["handed_over"] = pricesetter.upload_month(bucket, a.prefix, month, a.out, up)
    run["bytes_down"], run["bytes_up"] = down.total, up.total
    run["finished"] = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bucket.put_bytes(f"{a.prefix}runs/{stamp}.json", json.dumps(run, indent=1).encode())
    return run


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("explore", help="which months the NEMDE archive holds, and where the price-setter files start")
    e.add_argument("--record", default="")
    e.add_argument("--probe", type=int, default=3, help="how many of the earliest months to look inside")
    f = sub.add_parser("fetch")
    f.add_argument("--month", action="append", default=[], help="YYYY-MM; repeat for more")
    f.add_argument("--all", action="store_true", help="every month the archive holds, oldest first")
    f.add_argument("--recent", action="store_true",
                   help="the monthly run: this year's and last year's months, each fetched only once AEMO lists every day")
    f.add_argument("--out", required=True)
    f.add_argument("--record", default="")
    f.add_argument("--rate-kb", type=float, default=250)
    f.add_argument("--pause-seconds", type=float, default=2.0)
    f.add_argument("--deadline", default="", help="HH:MM Brisbane: start no month after this")
    f.add_argument("--to-bucket", default="", help="hand each month over through this bucket (R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY)")
    f.add_argument("--prefix", default=pricesetter.INBOX_PREFIX)
    f.add_argument("--key-check-only", action="store_true", help="with --to-bucket: prove the key and stop (no AEMO request)")
    a = p.parse_args(argv)
    out, code = {}, 0
    try:
        if a.cmd == "explore":
            why = busy()
            if why:
                print(why)
                return 4
            months = pricesetter.list_months()
            out = {"months": len(months), "first": months[:1], "last": months[-1:], "probe": {}}
            for m in months[: a.probe] + months[-1:]:
                time.sleep(2.0)  # a pause between listings, as between files
                try:
                    files = pricesetter.list_month(m)
                    out["probe"][m] = {"files": len(files), "bytes": sum(x.size or 0 for x in files),
                                       "first": files[0].name if files else None}
                except urllib.error.HTTPError as err:
                    out["probe"][m] = {"error": f"HTTP {err.code}"}
            out["all_months"] = months
        else:
            if a.key_check_only and a.to_bucket:
                months = []
            elif a.all or a.recent:
                why = busy()
                if why:
                    print(why)
                    return 4
                months = pricesetter.list_recent_months() if a.recent else pricesetter.list_months()
            else:
                months = a.month
            deadline = deadline_today(a.deadline) if a.deadline else None
            if not a.to_bucket:
                out = pricesetter.fetch(months, a.out, rate=a.rate_kb * 1000, pause=a.pause_seconds, busy=busy,
                                        deadline=deadline)
            else:
                out = fetch_to_bucket(a, months, deadline)
            code = 3 if out["refused"] else 4 if out["stopped"] else 0
    except nemweb.Refused as err:
        out["refused"] = {"url": err.url, "code": err.code}
        code = 3
    if a.record:
        os.makedirs(os.path.dirname(os.path.abspath(a.record)), exist_ok=True)
        with open(a.record, "w") as fh:
            json.dump(out, fh, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "all_months"}, indent=1)[:4000])
    return code


if __name__ == "__main__":
    sys.exit(main())
