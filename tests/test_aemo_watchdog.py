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


if __name__ == "__main__":
    unittest.main()
