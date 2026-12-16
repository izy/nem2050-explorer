"""Added by the ops token-check workflow on a branch that is never merged."""
import unittest


class NeverMerge(unittest.TestCase):
    def test_this_pull_request_must_not_merge(self):
        self.fail("token-check: this pull request only tests the token and must never merge")
