"""Tests for scripts/aemo_watchdog.py against a fake GitHub API (no network).

Run with: python3 -m unittest discover -s tests
"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import aemo_watchdog as wd  # noqa: E402

NOW = datetime(2026, 12, 17, 23, 17, tzinfo=timezone.utc)  # 9:17 am on 18 Dec, Brisbane
REPO = "izy/nem2050-explorer"
LIVE_OK = {"off": False, "paused": None, "checked_at": "2026-12-17T23:12:45Z", "dispatch": {"interval": "2026-12-18T09:15"}}
wd.get_live = lambda url=wd.LIVE_URL: LIVE_OK  # no network in tests


def day(upto=108, price_gaps=(), mix_gaps=(), mix_every=2):
    """A live day file read up to slot `upto` (9:05 am): price every 5 minutes, the mix every 10."""
    blank = lambda: [None] * 288  # noqa: E731
    d = {"price": blank(), "demand": blank(), "net_imports": blank(), "output": {"coal": blank(), "wind": blank()}, "charging": blank()}
    for i in range(upto + 1):
        if i not in price_gaps:
            d["price"][i], d["demand"][i] = 50.0, 7000.0
        if i % mix_every == 0 and i not in mix_gaps:
            d["output"]["coal"][i], d["charging"][i] = 5000.0, 0.0
    return d


FULL_DAYS = {r: day() for r in wd.REGION_NAMES}
wd.get_days = lambda now, url=wd.DAY_URL: FULL_DAYS  # no network in tests


def iso(hours_ago):
    return (NOW - timedelta(hours=hours_ago)).isoformat().replace("+00:00", "Z")


class FakeGitHub:
    """runs: (id, event, hours ago, update job conclusion), newest first; extra_jobs: run id -> more jobs."""

    def __init__(self, runs, state="active", issues=(), extra_jobs=None):
        self.runs, self.state, self.issues = runs, state, list(issues)
        self.extra_jobs = extra_jobs or {}
        self.calls = []
        self.next_issue = 50

    def __call__(self, path, token=None, method="GET", body=None):
        self.calls.append((method, path, body))
        if path.endswith(f"workflows/{wd.WORKFLOW}"):
            return {"state": self.state}
        if f"workflows/{wd.WORKFLOW}/runs" in path:
            assert "status=" not in path, "every run, finished or not, not only those that ended green"
            return {"workflow_runs": [{"id": i, "event": e, "updated_at": iso(h)} for i, e, h, _ in self.runs]}
        if "/jobs" in path:
            rid = int(path.split("/runs/")[1].split("/")[0])
            upd = next(u for i, _, _, u in self.runs if i == rid)
            return {"jobs": [{"name": "gate", "conclusion": "success"}, {"name": "update", "conclusion": upd}]
                    + self.extra_jobs.get(rid, [])}
        if "issues?state=open" in path:
            return [{"number": 7, "pull_request": {}, "title": wd.TITLE}] + \
                [i for i in self.issues if i.get("state", "open") == "open"]
        if path.endswith("/issues") and method == "POST":
            self.next_issue += 1
            self.issues.append({"number": self.next_issue, "title": body["title"], "body": body["body"]})
            return {"number": self.next_issue}
        if path.endswith("/comments") and method == "POST":
            return {"id": 1}
        if method == "PATCH":
            n = int(path.rsplit("/", 1)[1])
            for i in self.issues:
                if i["number"] == n:
                    i.update(body)
            return {"number": n}
        raise AssertionError(f"unexpected call {method} {path}")

    def posts(self):
        return [(m, p, b) for m, p, b in self.calls if m in ("POST", "PATCH")]


def args(**kw):
    return SimpleNamespace(**{"repo": REPO, "issue": True, "later_hours": 0, "record": "", **kw})


class Watchdog(unittest.TestCase):
    def test_a_timer_started_run_counts(self):
        api = FakeGitHub([(3, "workflow_dispatch", 2.5, "success")])
        self.assertEqual(wd.run(args(), api, NOW), 0)
        self.assertEqual(api.posts(), [], "no issue when current")

    def test_a_failed_later_job_does_not_hide_a_good_update(self):
        # The update finished 2.5 hours ago; a later job in the same run failed, so the run is red.
        api = FakeGitHub([(5, "workflow_dispatch", 2.0, "success")],
                         extra_jobs={5: [{"name": "display", "conclusion": "failure"}]})
        self.assertEqual(wd.run(args(), api, NOW), 0)
        self.assertEqual(api.posts(), [], "no out-of-date issue for a display problem")

    def test_a_finished_update_counts_while_a_later_job_still_runs(self):
        api = FakeGitHub([(8, "workflow_dispatch", 0.5, "success")],
                         extra_jobs={8: [{"name": "display", "conclusion": None, "status": "in_progress"}]})
        self.assertEqual(wd.run(args(), api, NOW), 0)
        self.assertEqual(api.posts(), [])

    def test_the_update_jobs_own_finish_time_is_used(self):
        class Timed(FakeGitHub):
            def __call__(self, path, token=None, method="GET", body=None):
                out = super().__call__(path, token, method, body)
                if "/jobs" in path:
                    for j in out["jobs"]:
                        if j["name"] == "update":
                            j["completed_at"] = iso(25)
                return out
        # The run itself was last touched 1 hour ago (a later job), but the update finished 25 hours ago.
        api = Timed([(6, "workflow_dispatch", 1, "success")])
        self.assertEqual(wd.run(args(), api, NOW), 1)
        self.assertIn("last completed on Thu 17 Dec 2026, 8:17 am Brisbane time", api.issues[0]["body"])

    def test_a_skipped_run_does_not_count(self):
        # Today's only success skipped (gate); the last real update was 26.5 hours ago.
        api = FakeGitHub([(4, "workflow_dispatch", 1, "skipped"), (3, "workflow_dispatch", 26.5, "success"),
                          (2, "push", 0.5, "success")])
        self.assertEqual(wd.run(args(), api, NOW), 1)
        self.assertEqual(api.issues[0]["title"], wd.TITLE)
        self.assertIn("last completed on Thu 17 Dec 2026, 6:47 am Brisbane time", api.issues[0]["body"])

    def test_issue_says_only_the_data_is_out_of_date(self):
        api = FakeGitHub([(3, "schedule", 30, "success")])
        wd.run(args(), api, NOW)
        body = api.issues[0]["body"]
        self.assertEqual(body, "The daily AEMO data update last completed on Thu 17 Dec 2026, 3:17 am Brisbane time, "
                               "so the stored data is out of date.")

    def test_comments_on_the_open_issue_then_closes_it(self):
        api = FakeGitHub([(3, "workflow_dispatch", 40, "success")], issues=[{"number": 9, "title": wd.TITLE}])
        wd.run(args(), api, NOW)
        self.assertEqual([p for m, p, b in api.posts()], [f"repos/{REPO}/issues/9/comments"])
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 9, "title": wd.TITLE}])
        self.assertEqual(wd.run(args(), api, NOW), 0)
        self.assertEqual(api.issues[0]["state"], "closed")
        self.assertIn("current again", api.posts()[0][2]["body"])

    def test_switched_off(self):
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")], state="disabled_inactivity")
        self.assertEqual(wd.run(args(), api, NOW), 1)
        self.assertEqual(api.issues[0]["body"], "The daily AEMO data update is switched off, so the stored data will go out of date.")

    def test_never_completed(self):
        api = FakeGitHub([])
        self.assertEqual(wd.run(args(), api, NOW), 1)
        self.assertIn("has not completed", api.issues[0]["body"])

    def test_test_mode_opens_and_closes_its_own_issue(self):
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 9, "title": wd.TITLE}])
        self.assertEqual(wd.run(args(later_hours=24), api, NOW), 0, "a test never fails the run")
        test_issue = api.issues[-1]
        self.assertEqual(test_issue["title"], "Test: " + wd.TITLE)
        self.assertEqual(test_issue["state"], "closed")
        self.assertNotIn("state", api.issues[0], "a real open issue is left alone by a test")



class LivePanel(unittest.TestCase):
    def check(self, **st):
        return wd.live_check({**LIVE_OK, **st}, NOW)

    def test_fine_off_and_stopped(self):
        self.assertTrue(self.check()["ok"])
        self.assertTrue(self.check(off=True, checked_at="2026-12-16T00:00:00Z")["ok"], "switched off on purpose")
        stale = self.check(checked_at="2026-12-17T22:40:00Z")
        self.assertFalse(stale["ok"])
        self.assertEqual(stale["detail"], "its last run was on Fri 18 Dec 2026, 8:40 am Brisbane time")
        self.assertIn("paused", self.check(paused="waiting after a refusal from AEMO")["detail"])
        self.assertEqual(self.check(dispatch={"interval": "2026-12-18T08:30"})["detail"],
                         "its newest AEMO figures are for Fri 18 Dec 2026, 8:30 am Brisbane time")
        self.assertEqual(wd.live_check(None, NOW)["detail"], "its status could not be read")

    def test_issue_opened_once_then_closed(self):
        stopped = {**LIVE_OK, "checked_at": "2026-12-17T21:00:00Z"}
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")])
        self.assertEqual(wd.run(args(live_only=True), api, NOW, live=lambda: stopped), 1)
        self.assertEqual([(i["title"], i["body"]) for i in api.issues],
                         [(wd.LIVE_TITLE, "The data site's live panel has stopped updating: its last run was on Fri 18 Dec 2026, "
                                          "7:00 am Brisbane time. Until it updates again, its figures show as \"AEMO data delayed\".")])
        again = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 60, "title": wd.LIVE_TITLE}])
        wd.run(args(live_only=True), again, NOW, live=lambda: stopped)
        self.assertEqual(again.posts(), [], "no repeated comments while it stays stopped")
        back = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 60, "title": wd.LIVE_TITLE}])
        self.assertEqual(wd.run(args(live_only=True), back, NOW, live=lambda: LIVE_OK), 0)
        self.assertEqual(back.issues[0]["state"], "closed")

    def test_live_only_leaves_the_daily_check_alone(self):
        api = FakeGitHub([(3, "schedule", 30, "success")])
        self.assertEqual(wd.run(args(live_only=True), api, NOW, live=lambda: LIVE_OK), 0)
        self.assertFalse([p for m, p, b in api.calls if "aemo-daily" in p], "the daily update isn't looked at")

    def test_gaps_older_than_15_minutes(self):
        ok = wd.gaps_check(FULL_DAYS, NOW)
        self.assertTrue(ok["ok"], ok["detail"])
        self.assertEqual(ok["detail"], "no empty 5-minute slots older than 15 minutes today")
        holes = wd.gaps_check({r: day(price_gaps=(101, 102, 108)) for r in wd.REGION_NAMES}, NOW)
        self.assertFalse(holes["ok"])
        self.assertEqual(holes["detail"], "2 empty 5-minute slots older than 15 minutes today (2 of price and demand, 0 of output by fuel), "
                                          "the oldest ending at 8:30 am, in all five regions",
                         "9:05 am ended 12 minutes before the check: not yet")
        trailing = wd.gaps_check({r: day(upto=100) for r in wd.REGION_NAMES}, NOW)
        self.assertTrue(trailing["ok"], "after the newest reading is the live check's business, not a gap")
        mix = wd.gaps_check({**FULL_DAYS, "sa": day(mix_gaps=(92, 94))}, NOW)
        self.assertEqual(mix["detail"], "3 empty 5-minute slots older than 15 minutes today (0 of price and demand, 3 of output by fuel), "
                                        "the oldest ending at 7:45 am, in South Australia", "readings at 7:35 and 8:05 am")
        self.assertTrue(wd.gaps_check({**FULL_DAYS, "sa": day(mix_every=3)}, NOW)["ok"], "readings 15 minutes apart are joined")
        self.assertIn("could not be read for Tasmania", wd.gaps_check({**FULL_DAYS, "tas": None}, NOW)["detail"])
        early = datetime(2026, 12, 17, 14, 20, tzinfo=timezone.utc)  # 12:20 am
        self.assertTrue(wd.gaps_check({r: None for r in wd.REGION_NAMES}, early)["ok"], "too early in the day")

    def test_gaps_issue_opened_once_then_closed(self):
        holes = {r: day(price_gaps=(101,)) for r in wd.REGION_NAMES}
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")])
        self.assertEqual(wd.run(args(live_only=True), api, NOW, live=lambda: LIVE_OK, days=lambda now: holes), 1)
        self.assertEqual([i["title"] for i in api.issues], [wd.GAPS_TITLE])
        self.assertIn("1 empty 5-minute slot older than 15 minutes today", api.issues[0]["body"])
        self.assertNotIn("$", api.issues[0]["body"], "counts and times, never AEMO's figures")
        again = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 61, "title": wd.GAPS_TITLE}])
        wd.run(args(live_only=True), again, NOW, live=lambda: LIVE_OK, days=lambda now: holes)
        self.assertEqual(again.posts(), [], "no repeated comments")
        back = FakeGitHub([(3, "workflow_dispatch", 2, "success")], issues=[{"number": 61, "title": wd.GAPS_TITLE}])
        self.assertEqual(wd.run(args(), back, NOW, live=lambda: LIVE_OK), 0, "the full check closes it too")
        self.assertEqual(back.issues[0]["state"], "closed")

    def test_the_full_check_raises_each_issue_on_its_own(self):
        stopped = {**LIVE_OK, "checked_at": "2026-12-17T21:00:00Z"}
        api = FakeGitHub([(3, "workflow_dispatch", 2, "success")])
        self.assertEqual(wd.run(args(), api, NOW, live=lambda: stopped), 1)
        self.assertEqual([i["title"] for i in api.issues], [wd.LIVE_TITLE], "fresh daily data: no out-of-date issue")


if __name__ == "__main__":
    unittest.main()
