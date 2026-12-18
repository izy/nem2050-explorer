#!/usr/bin/env python3
"""Check every morning that the daily AEMO update is still running, and say so in public when it isn't.

Checks (each a line in the run record):
  - the aemo-daily workflow is switched on (GitHub switches workflows off in a public repository after
    60 days without activity);
  - an aemo-daily run completed its update in the last 24 hours. Runs started by hand count, as the
    Cloudflare timer starts aemo-daily by hand (GitHub's own schedules don't start in this repository);
    a run that only skipped because the day's update had already run doesn't.

When a check fails, it opens an issue in this repository titled "AEMO data is out of date" (or comments
on the one already open), saying only that the data is out of date and since when. GitHub emails the
repository's watchers. Once an update completes again, it closes that issue. Checked at 9:17 am Brisbane,
two and a half hours after aemo-daily's 6:41 am start, so a morning when aemo-daily failed or never
started is caught that morning, while AEMO's short-lived reports are still on NEMWEB.

It also checks the data site's live panel (nemdata.gencost2050.au, "the grid right now"), from its
public status file: it has run in the last 30 minutes, isn't paused after a refusal from AEMO, and has
AEMO figures from the last 30 minutes. If not, it opens an issue titled "The live panel has stopped
updating", once (no repeated comments), and closes it when the panel updates again. A panel switched off
on purpose (live/off.json) counts as fine. --live-only checks the live panel alone: the explorer Worker
starts it so every 2 hours, with the full check at 9:17 am.

--later-hours N is a test: it checks as if N hours had passed, opens an issue titled "Test: AEMO data is
out of date" if that makes the data out of date, and closes it straight away.

Reads and writes GitHub's REST API with the job's own token (Actions read, issues write). Standard
library only.

    python3 -I scripts/aemo_watchdog.py --repo izy/nem2050-explorer --issue --record record/run-record.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com/"
MARKET = timezone(timedelta(hours=10))  # Brisbane: no daylight saving
WORKFLOW = "aemo-daily.yml"
MAX_AGE_HOURS = 24
TITLE = "AEMO data is out of date"
LIVE_URL = "https://nemdata.gencost2050.au/data/live/status.json"
LIVE_TITLE = "The live panel has stopped updating"
LIVE_MAX_MINUTES = 30


def gh(path: str, token: str | None = None, method: str = "GET", body: dict | None = None):
    req = urllib.request.Request(API + path.lstrip("/"), method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "nem2050-explorer/aemo-watchdog")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    return json.loads(data) if data else None


def parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def brisbane(t: datetime) -> str:
    t = t.astimezone(MARKET)
    return f"{t:%a} {t.day} {t:%b %Y}, {t.hour % 12 or 12}:{t:%M} {'am' if t.hour < 12 else 'pm'} Brisbane time"


def last_update(api, repo: str, token) -> dict | None:
    """The newest aemo-daily run, started on a schedule or by hand, that completed its update.

    Judged on the update job alone, whatever the run's overall result: a later job in the same run
    (such as the data site's display build) can fail, or still be running, without the stored data
    being out of date. So runs of every status are listed, and the time returned is when the update
    job finished, where GitHub gives it.
    """
    runs = api(f"repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=30", token)["workflow_runs"]
    for run in runs:
        if run.get("event") not in ("schedule", "workflow_dispatch"):
            continue
        jobs = api(f"repos/{repo}/actions/runs/{run['id']}/jobs?per_page=20", token)["jobs"]
        upd = next((j for j in jobs if j["name"] == "update" and j.get("conclusion") == "success"), None)
        if upd:
            return {**run, "updated_at": upd.get("completed_at") or run["updated_at"]}
    return None


def checks(api, repo: str, token, now: datetime) -> tuple[list[dict], datetime | None]:
    out = []
    wf = api(f"repos/{repo}/actions/workflows/{WORKFLOW}", token)
    out.append({"check": "daily update switched on", "ok": wf.get("state") == "active",
                "detail": f"workflow state: {wf.get('state')}"})
    run = last_update(api, repo, token)
    done = parse_time(run["updated_at"]) if run else None
    age = (now - done).total_seconds() / 3600 if done else None
    out.append({"check": "daily update completed", "ok": age is not None and age <= MAX_AGE_HOURS,
                "detail": f"last completed {brisbane(done)}, {age:.1f} hours before the check" if done
                else "no completed update found"})
    return out, done


def get_live(url: str = LIVE_URL) -> dict | None:
    """The live panel's public status file, or None if it can't be read."""
    req = urllib.request.Request(url, headers={"User-Agent": "nem2050-explorer/aemo-watchdog", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    except Exception:  # noqa: BLE001 - any failure to read it is reported as such
        return None


def live_check(st: dict | None, now: datetime) -> dict:
    """The live panel ran in the last 30 minutes, isn't paused, and has AEMO figures from the last 30."""
    out = {"check": "live panel updating", "ok": False}
    limit = timedelta(minutes=LIVE_MAX_MINUTES)
    if st is None:
        return {**out, "detail": "its status could not be read"}
    if st.get("off"):
        return {**out, "ok": True, "detail": "switched off on purpose"}
    ran = parse_time(st["checked_at"]) if st.get("checked_at") else None
    interval = (st.get("dispatch") or {}).get("interval")
    got = datetime.fromisoformat(interval + ":00+10:00") if interval else None
    if not ran or now - ran > limit:
        return {**out, "detail": f"its last run was on {brisbane(ran)}" if ran else "it has never run"}
    if st.get("paused"):
        return {**out, "detail": f"it is paused ({st['paused']})"}
    if not got or now - got > limit:
        return {**out, "detail": f"its newest AEMO figures are for {brisbane(got)}" if got else "it has no AEMO figures"}
    return {**out, "ok": True, "detail": f"last run {brisbane(ran)}, figures for {brisbane(got)}"}


def live_issue_text(check: dict) -> str:
    return (f"The data site's live panel has stopped updating: {check['detail']}. Until it updates again, its figures show as "
            "\"AEMO data delayed\".")


def issue_text(failed: list[dict], done: datetime | None) -> str:
    """Says only that the data is out of date, and since when."""
    names = {c["check"] for c in failed}
    if "daily update completed" in names:
        text = (f"The daily AEMO data update last completed on {brisbane(done)}, so the stored data is out of date."
                if done else "The daily AEMO data update has not completed, so the stored data is out of date.")
    else:
        text = "The daily AEMO data update is switched off, so the stored data will go out of date."
    if "daily update switched on" in names and "daily update completed" in names:
        text += " The update is also switched off."
    return text


def open_issues(api, repo: str, token, title: str) -> list[dict]:
    got = api(f"repos/{repo}/issues?state=open&per_page=100", token) or []
    return [i for i in got if "pull_request" not in i and i.get("title") == title]


def live_issue(api, repo: str, token, check: dict) -> str | None:
    """Opens the live panel's issue once when it fails, and closes it when it's fine again."""
    found = open_issues(api, repo, token, LIVE_TITLE)
    if not check["ok"] and not found:
        n = api(f"repos/{repo}/issues", token, "POST", {"title": LIVE_TITLE, "body": live_issue_text(check)})["number"]
        return f"opened issue #{n}"
    if check["ok"] and found:
        for i in found:
            api(f"repos/{repo}/issues/{i['number']}/comments", token, "POST",
                {"body": f"The live panel is updating again: {check['detail']}."})
            api(f"repos/{repo}/issues/{i['number']}", token, "PATCH", {"state": "closed"})
        return "closed issue " + ", ".join(f"#{i['number']}" for i in found)
    return None


def run(args, api=gh, now: datetime | None = None, live=None) -> int:
    real_now = now or datetime.now(timezone.utc)
    test = bool(args.later_hours)
    now = real_now + timedelta(hours=args.later_hours)
    token = os.environ.get("GH_TOKEN")
    lv = None if test else live_check((live or get_live)(), real_now)
    if getattr(args, "live_only", False):
        rec = {"checked_at": real_now.isoformat(timespec="minutes"), "checks": [lv],
               "summary": "live panel updating" if lv["ok"] else live_issue_text(lv)}
        if args.issue:
            rec["live_issue"] = live_issue(api, args.repo, token, lv)
        return finish(args, rec, [lv], test=False, failed=[] if lv["ok"] else [lv])
    results, done = checks(api, args.repo, token, now)
    failed = [c for c in results if not c["ok"]]
    rec = {"checked_at": real_now.isoformat(timespec="minutes"), "checks": results + ([lv] if lv else []),
           "summary": "AEMO data current" if not failed else issue_text(failed, done)}
    if lv and args.issue:
        rec["live_issue"] = live_issue(api, args.repo, token, lv)
    if test:
        rec["test"] = f"checked as if {args.later_hours:g} hours later"
    if args.issue:
        title = ("Test: " if test else "") + TITLE
        found = open_issues(api, args.repo, token, title)
        if failed:
            if found:
                n = found[0]["number"]
                api(f"repos/{args.repo}/issues/{n}/comments", token, "POST", {"body": issue_text(failed, done)})
                rec["issue"] = f"commented on issue #{n}"
            else:
                n = api(f"repos/{args.repo}/issues", token, "POST", {"title": title, "body": issue_text(failed, done)})["number"]
                rec["issue"] = f"opened issue #{n}"
            if test:  # a test closes its own issue straight away
                api(f"repos/{args.repo}/issues/{n}/comments", token, "POST",
                    {"body": "This was a test of the alert, made by checking as if a day had passed. The data is not out of date."})
                api(f"repos/{args.repo}/issues/{n}", token, "PATCH", {"state": "closed"})
                rec["issue"] += ", then closed it (test)"
        elif found and not test:
            for i in found:
                api(f"repos/{args.repo}/issues/{i['number']}/comments", token, "POST",
                    {"body": f"The daily AEMO data update completed on {brisbane(done)}, so the data is current again."})
                api(f"repos/{args.repo}/issues/{i['number']}", token, "PATCH", {"state": "closed"})
            rec["issue"] = "closed issue " + ", ".join(f"#{i['number']}" for i in found)
    return finish(args, rec, rec["checks"], test, failed + ([lv] if lv and not lv["ok"] else []))


def finish(args, rec: dict, results: list[dict], test: bool, failed: list[dict]) -> int:
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w") as fh:
            json.dump(rec, fh, indent=1)
    print(rec["summary"] + (f" ({rec['test']})" if test else ""))
    for c in results:
        print(("ok    " if c["ok"] else "FAIL  ") + c["check"] + ": " + c["detail"])
    for k in ("issue", "live_issue"):
        if rec.get(k):
            print(rec[k])
    return 1 if failed and not test else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--repo", required=True, help="owner/name of this repository")
    p.add_argument("--issue", action="store_true", help="open, comment on or close the public issue")
    p.add_argument("--later-hours", type=float, default=0, help="test: check as if this many hours later")
    p.add_argument("--live-only", action="store_true", help="check the data site's live panel alone")
    p.add_argument("--record", default="")
    return run(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
