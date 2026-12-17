"""Offline regression fixtures for GitHub PR and thread pagination."""
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/gh-address-comments/scripts/fetch_comments.py"
URL = "https://github.com/base/project/pull/42"


def page(nodes, cursor=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": cursor is not None, "endCursor": cursor}}


def response(**fields):
    pr = dict(number=42, url=URL, title="Example", state="OPEN",
              comments=page([]), reviews=page([]), reviewThreads=page([]))
    pr.update(fields)
    return {"data": {"repository": {"pullRequest": pr}}}


class ReviewPagination(unittest.TestCase):
    def setUp(self):
        host = patch.dict("os.environ", GH_HOST="github.com")
        host.start()
        self.addCleanup(host.stop)
        module = runpy.run_path(str(SCRIPT))
        self.fetch = module["fetch_all"]
        self.ref = module["get_current_pr_ref"]
        mock = patch.dict(self.fetch.__globals__, _run_json=self.request)
        mock.start()
        self.addCleanup(mock.stop)
        self.requests = []
        self.responses = []

    def request(self, cmd, stdin=None):
        self.requests.append((cmd, stdin))
        return self.responses.pop(0)

    def test_base_repository_for_fork(self):
        self.responses = [dict(number=42, url=URL, headRepositoryOwner={"login": "fork"},
                               headRepository={"name": "other"})]
        self.assertEqual(self.ref(), ("base", "project", 42))

    def test_explicit_enterprise_host(self):
        with patch.dict("os.environ", GH_HOST="code.example.invalid"):
            self.responses = [dict(number=42, url=URL.replace("github.com", "code.example.invalid"))]
            self.assertEqual(self.ref(), ("base", "project", 42))

    def test_skip_resolved_lists_when_threads_have_more_pages(self):
        threads = [dict(id=str(n), comments=page([])) for n in range(2)]
        self.responses = [response(reviewThreads=page([threads[0]], "T")),
                          response(reviewThreads=page([threads[1]]))]
        self.assertEqual([x["id"] for x in self.fetch("base", "project", 42)["review_threads"]], ["0", "1"])
        first = self.requests[0][0]
        for flag in ("skipComments=false", "skipReviews=false", "skipThreads=false"):
            self.assertIn(flag, first)
            self.assertEqual(first[first.index(flag) - 1], "-F")
        self.assertIn("skipComments=true", self.requests[1][0])
        self.assertIn("skipReviews=true", self.requests[1][0])
        self.assertIn("threadsCursor=T", self.requests[1][0])

    def test_reject_foreign_host_and_mismatches(self):
        for url in (URL + "0", URL + "/files", URL.replace("github.com", "github.com@other.invalid"),
                    URL.replace("project", ".."), URL.replace("https:", "http:")):
            self.responses = [dict(number=42, url=url)]
            with self.subTest(url=url), self.assertRaises(RuntimeError):
                self.ref()
        self.responses = [response(url=URL.replace("project", "other"))]
        with self.assertRaises(RuntimeError):
            self.fetch("base", "project", 42)

    def test_completed_connections_not_requested_again(self):
        self.responses = [
            response(comments=page([1], "A"), reviews=page([1], "A")),
            response(comments=page([2]), reviews=page([2], "B")),
            response(reviews=page([3])),
        ]
        data = self.fetch("base", "project", 42)
        self.assertEqual(data["conversation_comments"], [1, 2])
        self.assertEqual(data["reviews"], [1, 2, 3])
        self.assertEqual(len(self.requests), 3)
        self.assertIn("skipThreads=true", self.requests[1][0])
        self.assertIn("skipComments=true", self.requests[2][0])
        self.assertIn("@skip(if: $skipThreads)", self.requests[1][1])

    def test_paginate_nested_comments_in_order(self):
        thread = dict(id="thread", comments=page(list(range(100)), "@fixture"))
        self.responses = [response(reviewThreads=page([thread])),
                          {"data": {"node": dict(id="thread", comments=page([100], "next"))}},
                          {"data": {"node": dict(id="thread", comments=page([101]))}}]
        data = self.fetch("base", "project", 42)
        self.assertEqual(data["review_threads"][0]["comments"], {"nodes": list(range(102))})
        cmd, query = self.requests[1]
        self.assertIn("PullRequestReviewThread", query)
        self.assertEqual(cmd[cmd.index("cursor=@fixture") - 1], "-f")

    def test_reject_invalid_or_cyclic_pagination(self):
        for cursor in ("", " ", True, 123, "bad\n"):
            self.responses = [response(comments=page([], cursor))]
            with self.subTest(cursor=cursor), self.assertRaises(RuntimeError):
                self.fetch("base", "project", 42)
        self.responses = [response(reviews=page([], c)) for c in ("a", "b", "a")]
        with self.assertRaises(RuntimeError):
            self.fetch("base", "project", 42)

    def test_reject_partial_or_misdirected_thread(self):
        for payload in ({"errors": [{}]}, {"data": {"node": dict(id="wrong", comments=page([]))}},
                        {"data": {"node": dict(id="thread", comments=page([], "A"))}}):
            thread = dict(id="thread", comments=page([], "A"))
            self.responses = [response(reviewThreads=page([thread])), payload]
            with self.assertRaises(RuntimeError):
                self.fetch("base", "project", 42)
