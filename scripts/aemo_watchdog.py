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
on purpose (live/off.json) counts as fine. It also reads the panel's files for today (one per region) and
looks for empty 5-minute slots that ended more than 15 minutes ago: price and demand before the newest
reading, and output by fuel with no reading within 5 minutes, between two readings. The panel fills a
missed reading itself on a later run, normally within about 15 minutes, so any found mean that hasn't
happened: it opens an issue titled "The live charts have gaps", once, and closes it when they're filled.
--live-only checks the live panel alone: the explorer Worker starts it so every 2 hours, with the full
check at 9:17 am.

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
DAY_URL = "https://nemdata.gencost2050.au/data/live/day/{region}/{date}.json"
GAPS_TITLE = "The live charts have gaps"
GAP_MINUTES = 15
REGION_NAMES = {"nsw": "New South Wales", "qld": "Queensland", "sa": "South Australia", "tas": "Tasmania", "vic": "Victoria"}


def gh(path: str, token: str | None = None, method: str = "GET", body: dict | None = None):
    req = urllib.request.Request(API + path.lstrip("/"), method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "nem2050-explorer/aemo-watchdog")
    req.add_header("X-Nemdata-Test", "aemo-watchdog")  # our own check: kept apart from visitors on the usage page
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
    req = urllib.request.Request(url, headers={"User-Agent": "nem2050-explorer/aemo-watchdog", "Cache-Control": "no-cache", "X-Nemdata-Test": "aemo-watchdog"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())
    except Exception:  # noqa: BLE001 - any failure to read it is reported as such
        return None


def get_days(now: datetime, url: str = DAY_URL) -> dict:
    """Today's (NEM time) live day file for each region, or None for one that can't be read."""
    date = now.astimezone(MARKET).strftime("%Y-%m-%d")
    return {r: get_live(url.format(region=r, date=date)) for r in REGION_NAMES}


def clock(minutes: int) -> str:
    h, m = divmod(minutes % 1440, 60)
    return f"{h % 12 or 12}:{m:02d} {'am' if h < 12 else 'pm'}"


def gaps_check(days: dict | None, now: datetime) -> dict:
    """No empty 5-minute slot in today's live charts that ended more than GAP_MINUTES ago."""
    out = {"check": "live charts complete", "ok": False}
    if days is None:
        return {**out, "ok": True, "detail": "not checked"}
    nem = now.astimezone(MARKET)
    since = nem.hour * 60 + nem.minute
    limit = (since - GAP_MINUTES) // 5 - 1  # the last slot that ended more than GAP_MINUTES ago
    if limit < 3:
        return {**out, "ok": True, "detail": "too early in the day to check"}
    unread = [REGION_NAMES[r] for r, d in days.items() if not d]
    if unread:
        return {**out, "detail": "today's file could not be read for " + ", ".join(unread)}
    price, mix, where = set(), set(), set()
    for r, d in days.items():
        has_price = [i for i in range(288) if d["price"][i] is not None and d["demand"][i] is not None]
        newest = has_price[-1] if has_price else -1
        p = {i for i in range(min(limit, newest - 1) + 1) if d["price"][i] is None or d["demand"][i] is None}
        read = [i for i in range(288) if any((d["output"].get(g) or [None] * 288)[i] is not None for g in d["output"])
                or (d.get("charging") or [None] * 288)[i] is not None]
        got = set(read)
        m = {i for i in range(read[0] + 1, min(limit, read[-1] - 1) + 1) if not got & {i - 1, i, i + 1}} if read else set()
        if p or m:
            where.add(REGION_NAMES[r])
        price |= p
        mix |= m
    if not price and not mix:
        return {**out, "ok": True, "detail": f"no empty 5-minute slots older than {GAP_MINUTES} minutes today"}
    oldest, n = min(price | mix), len(price | mix)
    places = "all five regions" if len(where) == 5 else " and ".join(sorted(where))
    return {**out, "price": len(price), "mix": len(mix),
            "detail": f"{n} empty 5-minute slot{'s' if n != 1 else ''} older than {GAP_MINUTES} minutes today ({len(price)} of price "
                      f"and demand, {len(mix)} of output by fuel), the oldest ending at {clock((oldest + 1) * 5)}, in {places}"}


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


def gaps_issue_text(check: dict) -> str:
    return (f"The data site's live charts have gaps: {check['detail']}. The live panel normally fills a missed reading itself "
            "within about 15 minutes; until these are filled, the charts show a gap there.")


def issue_once(api, repo: str, token, check: dict, title: str, text: str, back: str) -> str | None:
    """Opens an issue once when a check fails, and closes it when the check is fine again."""
    found = open_issues(api, repo, token, title)
    if not check["ok"] and not found:
        n = api(f"repos/{repo}/issues", token, "POST", {"title": title, "body": text})["number"]
        return f"opened issue #{n}"
    if check["ok"] and found:
        for i in found:
            api(f"repos/{repo}/issues/{i['number']}/comments", token, "POST", {"body": back})
            api(f"repos/{repo}/issues/{i['number']}", token, "PATCH", {"state": "closed"})
        return "closed issue " + ", ".join(f"#{i['number']}" for i in found)
    return None


def live_issue(api, repo: str, token, check: dict) -> str | None:
    """Opens the live panel's issue once when it fails, and closes it when it's fine again."""
    return issue_once(api, repo, token, check, LIVE_TITLE, live_issue_text(check),
                      f"The live panel is updating again: {check['detail']}.")


def gaps_issue(api, repo: str, token, check: dict) -> str | None:
    """Opens the live charts' gaps issue once, and closes it when the gaps are filled."""
    return issue_once(api, repo, token, check, GAPS_TITLE, gaps_issue_text(check),
                      f"The live charts' gaps are filled: {check['detail']}.")


def run(args, api=gh, now: datetime | None = None, live=None, days=None) -> int:
    real_now = now or datetime.now(timezone.utc)
    test = bool(args.later_hours)
    now = real_now + timedelta(hours=args.later_hours)
    token = os.environ.get("GH_TOKEN")
    lv = None if test else live_check((live or get_live)(), real_now)
    gp = None if test else gaps_check((days or get_days)(real_now), real_now)
    if getattr(args, "live_only", False):
        bad = [c for c in (lv, gp) if not c["ok"]]
        rec = {"checked_at": real_now.isoformat(timespec="minutes"), "checks": [lv, gp],
               "summary": "live panel updating, charts complete" if not bad else " ".join(
                   live_issue_text(c) if c is lv else gaps_issue_text(c) for c in bad)}
        if args.issue:
            rec["live_issue"] = live_issue(api, args.repo, token, lv)
            rec["gaps_issue"] = gaps_issue(api, args.repo, token, gp)
        return finish(args, rec, [lv, gp], test=False, failed=bad)
    results, done = checks(api, args.repo, token, now)
    failed = [c for c in results if not c["ok"]]
    rec = {"checked_at": real_now.isoformat(timespec="minutes"), "checks": results + [c for c in (lv, gp) if c],
           "summary": "AEMO data current" if not failed else issue_text(failed, done)}
    if lv and args.issue:
        rec["live_issue"] = live_issue(api, args.repo, token, lv)
        rec["gaps_issue"] = gaps_issue(api, args.repo, token, gp)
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
    return finish(args, rec, rec["checks"], test, failed + [c for c in (lv, gp) if c and not c["ok"]])


def finish(args, rec: dict, results: list[dict], test: bool, failed: list[dict]) -> int:
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w") as fh:
            json.dump(rec, fh, indent=1)
    print(rec["summary"] + (f" ({rec['test']})" if test else ""))
    for c in results:
        print(("ok    " if c["ok"] else "FAIL  ") + c["check"] + ": " + c["detail"])
    for k in ("issue", "live_issue", "gaps_issue"):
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
