#!/usr/bin/env python3
"""
Fetch all PR conversation comments + reviews + review threads (inline threads)
for the PR associated with the current git branch, by shelling out to:

  gh api graphql

Requires:
  - `gh auth login` already set up
  - current branch has an associated (open) PR

Usage:
  python fetch_comments.py > pr_comments.json
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
from typing import Any

QUERY = """\
query(
  $owner: String!,
  $repo: String!,
  $number: Int!,
  $commentsCursor: String,
  $reviewsCursor: String,
  $threadsCursor: String,
  $skipComments: Boolean!,
  $skipReviews: Boolean!,
  $skipThreads: Boolean!
) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      number
      url
      title
      state

      # Top-level "Conversation" comments (issue comments on the PR)
      comments(first: 100, after: $commentsCursor) @skip(if: $skipComments) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          body
          createdAt
          updatedAt
          author { login }
        }
      }

      # Review submissions (Approve / Request changes / Comment), with body if present
      reviews(first: 100, after: $reviewsCursor) @skip(if: $skipReviews) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          state
          body
          submittedAt
          author { login }
        }
      }

      # Inline review threads (grouped), includes resolved state
      reviewThreads(first: 100, after: $threadsCursor) @skip(if: $skipThreads) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isResolved
          isOutdated
          path
          line
          diffSide
          startLine
          startDiffSide
          originalLine
          originalStartLine
          resolvedBy { login }
          comments(first: 100) {
            pageInfo { hasNextPage endCursor }
            nodes {
              id
              body
              createdAt
              updatedAt
              author { login }
            }
          }
        }
      }
    }
  }
}
"""


THREAD_QUERY = """
query($thread: ID!, $cursor: String!) {
  node(id: $thread) {
    ... on PullRequestReviewThread {
      id
      comments(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes { id body createdAt updatedAt author { login } }
      }
    }
  }
}
"""


CLI_TIMEOUT = 90
MAX_OUTPUT = 32 * 1024 * 1024


class PageReader(asyncio.SubprocessProtocol):
    def __init__(self):
        self.done = asyncio.get_running_loop().create_future()
        self.exited = asyncio.Event()
        self.output = bytearray()

    def process_exited(self):
        self.exited.set()

    def pipe_data_received(self, fd, data):
        if self.done.done():
            return
        if len(self.output) + len(data) > MAX_OUTPUT:
            self.done.set_result("GitHub CLI output limit exceeded")
            return
        self.output.extend(data)

    def pipe_connection_lost(self, fd, exc):
        if exc and not self.done.done():
            self.done.set_result("GitHub CLI pipe failed")

    def connection_lost(self, exc):
        if not self.done.done():
            self.done.set_result("GitHub CLI pipe failed" if exc else "")


async def _capture(argv: list[str], stdin: str | None):
    loop = asyncio.get_running_loop()
    transport, reader = await loop.subprocess_exec(
        PageReader, *argv, stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    try:
        if stdin is not None:
            pipe = transport.get_pipe_transport(0)
            pipe.write(stdin.encode())
            pipe.close()
        error = await asyncio.wait_for(reader.done, CLI_TIMEOUT)
        if error:
            raise RuntimeError(error)
        return subprocess.CompletedProcess(argv, transport.get_returncode(), reader.output.decode())
    except asyncio.TimeoutError:
        raise RuntimeError("GitHub CLI timeout") from None
    finally:
        transport.close()
        await asyncio.wait_for(reader.exited.wait(), 2)


def _run(cmd: list[str], stdin: str | None = None) -> str:
    binary = Path(shutil.which("gh") or "")
    cwd = Path.cwd()
    root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)
    if (cmd[0] != "gh" or not binary.is_absolute() or binary.resolve().is_relative_to(root)
            or binary.suffix.lower() in {".cmd", ".bat"}):
        raise RuntimeError("Missing or unsafe GitHub CLI")
    try:
        p = asyncio.run(_capture([str(binary), *cmd[1:]], stdin))
    except (OSError, UnicodeError, asyncio.TimeoutError):
        raise RuntimeError("GitHub CLI unavailable") from None
    if p.returncode != 0:
        raise RuntimeError(f"GitHub CLI failed with exit code {p.returncode}")
    return p.stdout


def _run_json(cmd: list[str], stdin: str | None = None) -> dict[str, Any]:
    out = _run(cmd, stdin=stdin)
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        raise RuntimeError("Invalid JSON from GitHub CLI") from None


def _ensure_gh_authenticated() -> None:
    try:
        _run(["gh", "auth", "status"])
    except RuntimeError:
        print("run `gh auth login` to authenticate the GitHub CLI", file=sys.stderr)
        raise RuntimeError("gh auth status failed; run `gh auth login` to authenticate the GitHub CLI") from None


def gh_pr_view_json(fields: str) -> dict[str, Any]:
    return _run_json(["gh", "pr", "view", "--json", fields])


def _pr_ref(pr: dict[str, Any]) -> tuple[str, str, int]:
    number = pr.get("number")
    url = pr.get("url")
    if type(number) is not int or number <= 0 or not isinstance(url, str):
        raise RuntimeError("Missing pull request identity")
    host = os.environ.get("GH_HOST") or "github.com"
    if not re.fullmatch(r"[a-zA-Z0-9.-]+", host):
        raise RuntimeError("Invalid GitHub host")
    match = re.fullmatch(
        rf"https://{re.escape(host)}/([A-Za-z0-9_-]+)/([A-Za-z0-9_.-]+)/pull/{number}", url
    )
    if not match or match[2] in {".", ".."}:
        raise RuntimeError("Inconsistent pull request URL")
    return match[1], match[2], number


def get_current_pr_ref() -> tuple[str, str, int]:
    """PR numbers belong to the base repository, even for contributions from forks."""
    return _pr_ref(gh_pr_view_json("number,url"))


def gh_api_graphql(
    owner: str,
    repo: str,
    number: int,
    comments_cursor: str | None = None,
    reviews_cursor: str | None = None,
    threads_cursor: str | None = None,
    *, skip: tuple[str, ...] = (),
) -> dict[str, Any]:
    """
    Pass GraphQL strings literally, reserving typed fields for the query and number.
    Query is passed via stdin using query=@- to avoid shell newline/quoting issues.
    """
    if type(number) is not int or number <= 0:
        raise ValueError("Expected a positive PR number")
    cmd = [
        "gh",
        "api",
        "graphql",
        "-F",
        "query=@-",
        "-f",
        f"owner={owner}",
        "-f",
        f"repo={repo}",
        "-F",
        f"number={number}",
    ]
    for field in ("Comments", "Reviews", "Threads"):
        cmd += ["-F", f"skip{field}={str(field in skip).lower()}"]
    if comments_cursor:
        cmd += ["-f", f"commentsCursor={comments_cursor}"]
    if reviews_cursor:
        cmd += ["-f", f"reviewsCursor={reviews_cursor}"]
    if threads_cursor:
        cmd += ["-f", f"threadsCursor={threads_cursor}"]

    return _run_json(cmd, stdin=QUERY)


def _next_page(connection: dict[str, Any], seen: set[str]) -> str | None:
    info = connection.get("pageInfo")
    if not isinstance(info, dict) or type(info.get("hasNextPage")) is not bool:
        raise RuntimeError("Missing pagination information")
    if not isinstance(connection.get("nodes"), list):
        raise RuntimeError("Missing connection nodes")
    if not info["hasNextPage"]:
        return None
    cursor = info.get("endCursor")
    if not isinstance(cursor, str) or not cursor.isprintable() or not cursor.strip() or cursor in seen:
        raise RuntimeError("Invalid or cyclic cursor")
    seen.add(cursor)
    return cursor


def _complete_thread(thread: dict[str, Any]) -> None:
    seen: set[str] = set()
    comments = []
    connection = thread["comments"]
    while True:
        cursor = _next_page(connection, seen)
        comments.extend(connection["nodes"])
        if cursor is None:
            break
        cmd = ["gh", "api", "graphql", "-F", "query=@-",
               "-f", f"thread={thread['id']}", "-f", f"cursor={cursor}"]
        payload = _run_json(cmd, stdin=THREAD_QUERY)
        if payload.get("errors"):
            raise RuntimeError("GitHub GraphQL reported errors")
        node = payload["data"]["node"]
        if not node or node["id"] != thread["id"]:
            raise RuntimeError("Missing or mismatched review thread")
        connection = node["comments"]
    thread["comments"] = {"nodes": comments}


def fetch_all(owner: str, repo: str, number: int) -> dict[str, Any]:
    fields = {"comments": "Comments", "reviews": "Reviews", "reviewThreads": "Threads"}
    results: dict[str, list[Any]] = {field: [] for field in fields}
    seen: dict[str, set[str]] = {field: set() for field in fields}
    cursors: dict[str, str | None] = dict.fromkeys(fields)
    pr_meta = None
    while cursors:
        payload = gh_api_graphql(
            owner, repo, number,
            cursors.get("comments"), cursors.get("reviews"), cursors.get("reviewThreads"),
            skip=tuple(flag for field, flag in fields.items() if field not in cursors),
        )
        if payload.get("errors"):
            raise RuntimeError("GitHub GraphQL reported errors")
        pr = payload["data"]["repository"]["pullRequest"]
        if not pr or _pr_ref(pr) != (owner, repo, number):
            raise RuntimeError("Mismatched pull request")
        if pr_meta is None:
            pr_meta = dict(number=number, url=pr["url"], title=pr["title"],
                           state=pr["state"], owner=owner, repo=repo)
        for field in list(cursors):
            connection = pr[field]
            cursor = _next_page(connection, seen[field])
            results[field].extend(connection["nodes"])
            if cursor is None:
                del cursors[field]
            else:
                cursors[field] = cursor

    for thread in results["reviewThreads"]:
        _complete_thread(thread)
    if pr_meta is None:
        raise RuntimeError("Missing pull request metadata")
    return {
        "pull_request": pr_meta,
        "conversation_comments": results["comments"],
        "reviews": results["reviews"],
        "review_threads": results["reviewThreads"],
    }


def main() -> None:
    _ensure_gh_authenticated()
    owner, repo, number = get_current_pr_ref()
    result = fetch_all(owner, repo, number)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
