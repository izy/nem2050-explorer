#!/usr/bin/env python3
"""The outside check, every 10 minutes (.github/workflows/monitor.yml, started by the Cloudflare timer in the site's
Worker): from a GitHub runner, outside Cloudflare, it checks that gencost2050.au, nemdata.gencost2050.au and the AI
connection (/mcp) answer; reads the data site's alerts (/health/alerts: server or tool errors well above normal, one
source far above its normal use, the AI spending past US$5, answers or timer runs Cloudflare cut off,
live readings stopped or out of date); and checks that the latest daily data update didn't fail, and
that the data site's own automatic check of its files (/data/audit/latest.json) passed and is less than CHECK_HOURS old.

Each alert that fires opens one GitHub issue, "Alert: ...", saying what happened and linking the page, assigned to the
repository owner; the issue is commented on and closed when the alert clears, and stays open (no new emails) while it lasts.
The issue is the record. Each alert, and each clearing, is also sent as its own email ("ALERT: gencost2050.au: ..." or
"Cleared: ...") from alerts@gencost2050.au, through the data site (nemdata/src/alertmail.js), which checks GitHub's signed
identity token for this run before sending; no stored secret. If the email can't be sent the issue says so. If this script
itself breaks, the run fails, which emails too. Each finished check tells the data site it ran; if those stop coming, the data
site emails by itself (outsideCheck in alertmail.js).

Every request carries the X-Nemdata-Test header and a nemdata- user agent, so the usage page counts it as ours.

    GITHUB_TOKEN=... GITHUB_REPOSITORY=izy/nem2050-explorer python3 -I scripts/monitor.py [--test KIND|all]

--test opens and at once closes a "Test: ..." issue for each alert named (or all of them), going through the same
checks with a page that can't answer, and sends a "TEST ALERT" email for each, so each kind can be seen once. Run from the
dev branch, the alerts read and the test email are the development site's. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

MAIN, DATA = "https://gencost2050.au", "https://nemdata.gencost2050.au"
DEV_DATA = "https://nemdata-dev.gencost2050.au"
HEADERS = {"User-Agent": "nemdata-monitor/1.0 (outside check)", "X-Nemdata-Test": "monitor"}
BRISBANE = timezone(timedelta(hours=10))
MARK = "<!-- alert:{kind} -->"
KINDS = ["main_site", "data_site", "mcp", "ask", "errors", "tool_errors", "hot_source", "daily_update", "ai_spend", "ai_credit", "x_bot", "exceptions", "cut_off", "live_data", "data_check", "outside_check"]
CHECK_HOURS = 36
TITLES = {
    "main_site": "gencost2050.au isn't answering",
    "data_site": "nemdata.gencost2050.au isn't answering",
    "mcp": "The AI connection (/mcp) isn't answering",
    "ask": "The 2050 site's ask box reader (/api/ask) isn't answering",
    "errors": "Server errors well above normal on the data site",
    "tool_errors": "AI connection tool errors well above normal",
    "hot_source": "One source far above its normal use",
    "daily_update": "The daily data update failed",
    "ai_spend": "The AI spending has passed half this month's cap",
    "ai_credit": "The X bot's prepaid AI credit is running low",
    "x_bot": "The X bot isn't answering questions as it should",
    "exceptions": "The data site's code failed (an uncaught error)",
    "cut_off": "Cloudflare cut off answers or timer runs on the data site",
    "live_data": "The data site's live readings have stopped or are out of date",
    "data_check": "The automatic check of the data site's files found something",
    "outside_check": "The outside check has stopped",
}


def now_words() -> str:
    t = datetime.now(BRISBANE)
    return t.strftime("%-I:%M %p, %-d %b %Y").replace("AM", "am").replace("PM", "pm") + " Brisbane time"


def fetch(url: str, data: bytes | None = None, headers: dict | None = None, timeout: int = 20):
    req = urllib.request.Request(url, data=data, headers={**HEADERS, **(headers or {})}, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)
    except Exception as e:  # noqa: BLE001 - a network failure is an answer here
        return None, f"{type(e).__name__}: {e}", {}


def twice(check) -> str | None:
    """A check that fails twice, 20 seconds apart, is down; once is a blip."""
    first = check()
    if first is None:
        return None
    time.sleep(20)
    return check()


def site(url: str, must: str):
    def check():
        status, body, _ = fetch(url)
        if status == 200 and must in body:
            return None
        return f"{url} answered {status if status else 'nothing'}" + (f" ({body[:120]})" if status is None else "")
    return check


def data_site(base: str = DATA, path: str = "/data/status.json"):
    def check():
        bad = site(f"{base}/", "NEM 2050 explorer")()
        if bad:
            return bad
        status, body, _ = fetch(f"{base}{path}")
        if status != 200:
            return f"{base}{path} answered {status if status else 'nothing'}"
        try:
            json.loads(body)
        except ValueError:
            return f"{base}{path} didn't hold JSON"
        return None
    return check


def mcp(url: str = f"{DATA}/mcp"):
    def check():
        msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "nemdata-monitor", "version": "1.0"}}}
        status, body, _ = fetch(url, json.dumps(msg).encode(), {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
        if status != 200:
            return f"{url} answered {status if status else 'nothing'} to initialize"
        try:
            got = json.loads(body[body.index("{"):]) if "data:" in body else json.loads(body)
        except ValueError:
            return f"{url} didn't answer initialize with JSON"
        if not (got.get("result") or {}).get("serverInfo"):
            return f"{url} answered initialize without server details"
        return None
    return check


def ask(url: str = f"{MAIN}/api/ask"):
    """The ask box's reader is up: an empty question gets its own refusal, which spends nothing on AI."""
    def check():
        status, body, _ = fetch(url, json.dumps({"question": ""}).encode(), {"Content-Type": "application/json"})
        try:
            got = json.loads(body) if status else {}
        except ValueError:
            got = {}
        if status == 400 and got.get("error") == "No question":
            return None
        return f"{url} answered {status if status else 'nothing'} to an empty question"
    return check


def usage_alerts(url: str = f"{DATA}/health/alerts") -> tuple[list[dict], str | None]:
    status, body, _ = fetch(url)
    if status != 200:
        return [], f"{url} answered {status if status else 'nothing'}"
    try:
        return list(json.loads(body).get("alerts") or []), None
    except ValueError:
        return [], f"{url} didn't hold JSON"


def data_check(url: str = f"{DATA}/data/audit/latest.json", now: datetime | None = None) -> tuple[dict | None, str | None]:
    """The data site's automatic check of its files: an alert if any part failed or none has run for CHECK_HOURS, and why the
    result couldn't be read, if it couldn't."""
    status, body, _ = fetch(url)
    if status != 200:   # once more, 20 seconds on: once is a blip
        time.sleep(20)
        status, body, _ = fetch(url)
    if status != 200:
        return None, f"{url} answered {status if status else 'nothing'}, twice"
    try:
        rec = json.loads(body)
        built = datetime.fromisoformat(str(rec["built_at"]).replace("Z", "+00:00"))
        failed = [k for k, c in rec["checks"].items() if not c.get("pass")]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        return None, f"{url} couldn't be understood ({type(e).__name__})"
    when = built.astimezone(BRISBANE).strftime("%-I:%M %p").lower() + built.astimezone(BRISBANE).strftime(", %-d %b")
    hours = ((now or datetime.now(timezone.utc)) - built).total_seconds() / 3600
    text = []
    if rec.get("pass") is False or failed:
        text.append(f"The check at {when} failed on: {', '.join(failed) or 'not said'}. The site's footers say so until a check passes.")
    if hours > CHECK_HOURS:
        text.append(f"The last check was at {when}, {hours:.0f} hours ago; one runs every morning.")
    return ({"kind": "data_check", "text": " ".join(text), "page": f"{DATA}/publish#checks"} if text else None), None


def gh(method: str, path: str, token: str, body: dict | None = None):
    req = urllib.request.Request(f"https://api.github.com{path}", data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28", "User-Agent": HEADERS["User-Agent"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()
        return json.loads(text) if text else None


MORE_TITLE = "display-more daily live"     # the run-name of the morning run of .github/workflows/display-more.yml
MORE_HOURS = 30                           # it runs once a day


def daily_update(repo: str, token: str, now: datetime | None = None) -> dict | None:
    """The newest finished run of the morning's two jobs, if it failed (or, for the second, if there has been none since yesterday): what
    and where. aemo-daily makes the site's days; display-more makes the newer tools' own files after it."""
    words = lambda t: t.astimezone(BRISBANE).strftime("%-I:%M %p").lower() + t.astimezone(BRISBANE).strftime(", %-d %b")  # noqa: E731
    for flow, title, what, then in (("aemo-daily", None, "The daily data update (aemo-daily)", "Until it succeeds, the data site's newest day stays where it is."),
                                    ("display-more", MORE_TITLE, "The morning's second data update (display-more)", "Until it succeeds, outages, loss factors, sudden stops, limits by month and the 5-minute figures behind interval_stats stay where they are.")):
        runs = gh("GET", f"/repos/{repo}/actions/workflows/{flow}.yml/runs?per_page={30 if title else 10}&status=completed", token).get("workflow_runs") or []
        runs = [r for r in runs if r.get("conclusion") not in ("skipped", None) and (title is None or r.get("display_title") == title)]
        if not runs:
            continue
        newest, when = runs[0], datetime.fromisoformat(runs[0]["updated_at"].replace("Z", "+00:00"))
        if newest["conclusion"] not in ("success", "neutral"):
            how = {"failure": "failed", "cancelled": "was cancelled", "timed_out": "ran out of time"}.get(newest["conclusion"], f"ended {newest['conclusion']}")
            return {"kind": "daily_update", "text": f"{what} {how} at {words(when)}. {then}", "page": newest["html_url"]}
        if title and (now or datetime.now(timezone.utc)) - when > timedelta(hours=MORE_HOURS):
            return {"kind": "daily_update", "text": f"{what} hasn't run since {words(when)}. {then}", "page": f"https://github.com/{repo}/actions/workflows/{flow}.yml"}
    return None


def open_alert_issues(repo: str, token: str) -> dict:
    found = {}
    for page in (1, 2, 3):
        got = gh("GET", f"/repos/{repo}/issues?state=open&per_page=100&page={page}", token)
        for i in got:
            for k in KINDS:
                if "pull_request" not in i and MARK.format(kind=k) in (i.get("body") or ""):
                    found[k] = i
        if len(got) < 100:
            break
    return found


def owner(repo: str) -> str:
    """The repository's owner. Each alert issue is assigned to them, because GitHub emails an assignee whatever their
    watching settings (a new issue alone emails only those watching the repository for all activity)."""
    return repo.split("/")[0]


def body_for(alert: dict, test: bool = False) -> str:
    lines = [f"**{TITLES[alert['kind']]}.** {alert['text']}", "", f"Checked at {now_words()}.", "", f"Look: {alert['page']}"]
    if test:
        lines += ["", "This is a test of the alert, to show what the email looks like. Nothing is wrong; it closes at once."]
    else:
        lines += ["", "This issue closes by itself, with a comment, once the check passes again."]
    return "\n".join(lines + ["", MARK.format(kind=alert["kind"]) if not test else f"<!-- test:{alert['kind']} -->"])


def gather(repo: str, token: str, test_kinds: list[str]) -> tuple[list[dict], list[str]]:
    """Every alert firing now, and any check that couldn't be made (which fails the run, so it emails too)."""
    firing, broken = [], []
    t = set(test_kinds)
    # In a test, the site checks look at an address that can't answer, so the failure path itself is what's tested.
    checks = [("main_site", site(f"{MAIN}/{'no-such-page-monitor-test' if 'main_site' in t else ''}", "NEM 2050 explorer"), f"{MAIN}/"),
              ("data_site", data_site(DATA, "/data/no-such-file-monitor-test.json" if "data_site" in t else "/data/status.json"), f"{DATA}/"),
              ("mcp", mcp(f"{DATA}/mcp-monitor-test" if "mcp" in t else f"{DATA}/mcp"), f"{DATA}/developers"),
              ("ask", ask(f"{MAIN}/api/ask-monitor-test" if "ask" in t else f"{MAIN}/api/ask"), f"{MAIN}/sliders.html#ask")]
    for kind, check, page in checks:
        what = check() if kind in t else twice(check)
        if what:
            firing.append({"kind": kind, "text": f"{what}, twice, 20 seconds apart." if kind not in t else f"{what}.", "page": page})
    # A test from the dev branch reads the development site's own alerts, so one set off there is what its email shows.
    alerts, bad = usage_alerts(f"{DEV_DATA if t and os.environ.get('GITHUB_REF') == 'refs/heads/dev' else DATA}/health/alerts")
    if bad:
        broken.append(f"The data site's alerts couldn't be read: {bad}")
    firing += [a for a in alerts if a.get("kind") in KINDS]
    try:
        d = daily_update(repo, token)
        if d:
            firing.append(d)
    except Exception as e:  # noqa: BLE001
        broken.append(f"The daily data update's runs couldn't be read: {e}")
    found, bad = data_check()
    if bad:
        broken.append(f"The data site's automatic check couldn't be read: {bad}")
    if found:
        firing.append(found)
    for kind in ("errors", "tool_errors", "hot_source", "daily_update", "ai_spend", "ai_credit", "x_bot", "exceptions", "cut_off", "live_data", "data_check", "outside_check"):
        if kind in t and not any(a["kind"] == kind for a in firing):
            firing.append({"kind": kind, "text": "(A test: the real check found nothing wrong.)", "page": {"daily_update": f"https://github.com/{repo}/actions/workflows/aemo-daily.yml",
                                                     "data_check": f"{DATA}/publish#checks", "outside_check": f"https://github.com/{repo}/actions/workflows/monitor.yml"}.get(kind, f"{DATA}/admin/usage")})
    return firing, broken


def identity_token(audience: str) -> str | None:
    """GitHub's signed identity token for this run (the workflow's id-token permission), for the data site to check."""
    url, tok = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not url or not tok:
        return None
    req = urllib.request.Request(f"{url}&audience={urllib.parse.quote(audience, safe='')}", headers={"Authorization": f"bearer {tok}", "User-Agent": HEADERS["User-Agent"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["value"]


def tell(endpoint: str, body: dict, token: str) -> dict:
    """POST to the data site as this run, with GitHub's identity token."""
    req = urllib.request.Request(endpoint, data=json.dumps(body).encode(), method="POST",
                                 headers={**HEADERS, "Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def ran() -> bool:
    """Tell the data site this check has finished: if these stop coming, it emails by itself. Never fails the run."""
    base = {"refs/heads/main": DATA, "refs/heads/dev": DEV_DATA}.get(os.environ.get("GITHUB_REF", ""))
    if not base:
        return False
    endpoint = f"{base}/health/alert-email"
    try:
        token = identity_token(endpoint)
        if not token:
            raise RuntimeError("no identity token for this run")
        return tell(endpoint, {"state": "ran"}, token).get("noted") is True
    except Exception as e:  # noqa: BLE001
        print(f"::warning::the data site wasn't told this check ran: {e}", flush=True)
        return False


def email(state: str, alert: dict, issue: dict | None, post=None) -> tuple[bool, str]:
    """Send the alert (state alert, cleared or test) as its own email through the data site. (sent, what happened)."""
    ref = os.environ.get("GITHUB_REF", "")
    base = DATA if ref == "refs/heads/main" else DEV_DATA if ref == "refs/heads/dev" else None
    if not base:
        return False, "no email: the monitor sends them only from the main branch (or tests from dev)"
    endpoint = f"{base}/health/alert-email"
    body = {"state": state, "kind": alert["kind"], "title": TITLES[alert["kind"]], "text": alert.get("text", ""), "page": alert.get("page", ""),
            "issue": issue["number"] if issue else None, "issue_url": issue.get("html_url") if issue else None}
    try:
        if post:
            return post(endpoint, body)
        token = identity_token(endpoint)
        if not token:
            return False, "no email: no identity token for this run"
        return True, f"email sent: {tell(endpoint, body, token).get('subject')}"
    except urllib.error.HTTPError as e:
        return False, f"email not sent: HTTP {e.code} {e.read()[:200].decode(errors='replace')}"
    except Exception as e:  # noqa: BLE001
        return False, f"email not sent: {e}"


def emailed(repo: str, token: str, state: str, alert: dict, issue: dict, post=None) -> None:
    """Send the email; if it couldn't go, say so on the issue (the record) and in the run's log."""
    sent, what = email(state, alert, issue, post)
    print(f"{'' if sent else '::warning::'}{what}", flush=True)
    if not sent:
        gh("POST", f"/repos/{repo}/issues/{issue['number']}/comments", token, {"body": f"The alert email couldn't be sent ({what}). This issue is the record."})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", default="", help="open and close a Test: issue for this alert kind, or all")
    a = ap.parse_args(argv)
    repo, token = os.environ.get("GITHUB_REPOSITORY", "izy/nem2050-explorer"), os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("::error::GITHUB_TOKEN is missing", flush=True)
        return 2
    if a.test == "daily_usage":   # the data site's daily usage email, once, now (nemdata/src/usagemail.js)
        base = DEV_DATA if os.environ.get("GITHUB_REF") == "refs/heads/dev" else DATA
        said = tell(f"{base}/health/alert-email", {"state": "test", "kind": "daily_usage", "title": "Daily usage"}, identity_token(f"{base}/health/alert-email"))
        print(f"daily usage email: {'sent' if said.get('sent') else said}", flush=True)
        return 0 if said.get("sent") else 1
    test_kinds = KINDS if a.test == "all" else [k for k in a.test.split(",") if k in KINDS]
    if a.test and not test_kinds:
        print(f"::error::--test takes all or one of {', '.join(KINDS)}", flush=True)
        return 2
    firing, broken = gather(repo, token, test_kinds)
    if test_kinds:
        for alert in [f for f in firing if f["kind"] in test_kinds]:
            issue = gh("POST", f"/repos/{repo}/issues", token, {"title": f"Test: {TITLES[alert['kind']]}", "body": body_for(alert, test=True), "assignees": [owner(repo)]})
            emailed(repo, token, "test", alert, issue)
            gh("POST", f"/repos/{repo}/issues/{issue['number']}/comments", token, {"body": "Test over: closed."})
            gh("PATCH", f"/repos/{repo}/issues/{issue['number']}", token, {"state": "closed", "state_reason": "completed"})
            print(f"test alert {alert['kind']}: issue #{issue['number']} opened and closed", flush=True)
        return 0
    open_now = open_alert_issues(repo, token)
    kinds_firing = {f["kind"] for f in firing}
    for alert in firing:
        if alert["kind"] in open_now:
            print(f"still firing: {alert['kind']} (issue #{open_now[alert['kind']]['number']})", flush=True)
            continue
        issue = gh("POST", f"/repos/{repo}/issues", token, {"title": f"Alert: {TITLES[alert['kind']]}", "body": body_for(alert), "assignees": [owner(repo)]})
        print(f"::warning::alert {alert['kind']}: issue #{issue['number']}: {alert['text']}", flush=True)
        emailed(repo, token, "alert", alert, issue)
    for kind, issue in open_now.items():
        if kind not in kinds_firing:
            gh("POST", f"/repos/{repo}/issues/{issue['number']}/comments", token, {"body": f"Cleared: the check passed at {now_words()}."})
            gh("PATCH", f"/repos/{repo}/issues/{issue['number']}", token, {"state": "closed", "state_reason": "completed"})
            print(f"cleared: {kind} (issue #{issue['number']} closed)", flush=True)
            if kind in TITLES:
                emailed(repo, token, "cleared", {"kind": kind, "text": f"The check passed at {now_words()}.", "page": ""}, issue)
    if not firing:
        print("all clear", flush=True)
    for b in broken:
        print(f"::error::{b}", flush=True)
    ran()
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
