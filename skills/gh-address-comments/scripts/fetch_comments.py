#!/usr/bin/env python3
"""
Fetch all PR conversation comments + reviews + review threads (inline threads)
for the PR associated with the current git branch, by shelling out to:

  gh api graphql

Requires:
  - `gh auth login` already set up
  - current branch has an associated (open) PR

Usage:
  python fetch_comments.py [--pr <number-or-url>] > pr_comments.json

Changed for skillbibliothek-development 1.1.0: every page is read exactly once,
long threads are read completely, and the PR is looked up in its base repository.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from shutil import which
from typing import Any

QUERY = """\
query(
  $owner: String!,
  $repo: String!,
  $number: Int!,
  $commentsCursor: String,
  $reviewsCursor: String,
  $threadsCursor: String,
  $withComments: Boolean!,
  $withReviews: Boolean!,
  $withThreads: Boolean!
) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      number
      url
      title
      state

      # Top-level "Conversation" comments (issue comments on the PR)
      comments(first: 100, after: $commentsCursor) @include(if: $withComments) {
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
      reviews(first: 100, after: $reviewsCursor) @include(if: $withReviews) {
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
      reviewThreads(first: 100, after: $threadsCursor) @include(if: $withThreads) {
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

THREAD_QUERY = """\
query($thread: ID!, $cursor: String!) {
  node(id: $thread) {
    ... on PullRequestReviewThread {
      comments(first: 100, after: $cursor) {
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
"""

PR_URL = re.compile(r"https?://([^/]+)/([^/]+)/([^/]+)/pull/(\d+)")


CLI_TIMEOUT = 90


def cli_path(name: str, cwd: Path) -> str:
    """The installed program, never a file of that name inside the checked-out repository."""
    found = which(name)
    if found is None:
        raise FileNotFoundError(f"{name} is not installed or not on PATH")
    folder = cwd.resolve()
    root = next((p for p in (folder, *folder.parents) if (p / ".git").exists()), folder)
    program = Path(found)
    if not program.is_absolute() or program.resolve().is_relative_to(root):
        raise FileNotFoundError(f"{name} was only found inside the repository and is not started from there")
    return found


def _run(cmd: list[str], stdin: str | None = None) -> str:
    program = [cli_path(cmd[0], Path.cwd()), *cmd[1:]]
    try:
        p = subprocess.run(program, input=stdin, capture_output=True, encoding="utf-8", errors="replace",
                           timeout=CLI_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{' '.join(cmd[:3])} gave no answer within {CLI_TIMEOUT} seconds") from None
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd[:3])}\n{p.stderr.strip()}")
    return p.stdout


def _run_json(cmd: list[str], stdin: str | None = None) -> dict[str, Any]:
    out = _run(cmd, stdin=stdin)
    try:
        data = json.loads(out)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"{' '.join(cmd[:3])} returned no JSON: {e}") from e
    if not isinstance(data, dict):
        raise RuntimeError(f"{' '.join(cmd[:3])} returned JSON of an unexpected shape")
    return data


def _ensure_gh_authenticated() -> None:
    try:
        _run(["gh", "auth", "status"])
    except RuntimeError:
        print("run `gh auth login` to authenticate the GitHub CLI", file=sys.stderr)
        raise RuntimeError("gh auth status failed; run `gh auth login` to authenticate the GitHub CLI") from None


def get_pr_ref(pr: str | None = None) -> tuple[str, str, str, int]:
    """
    Return host, owner, repo and number of the PR (default: the current branch's PR).
    The number belongs to the base repository, also for PRs from forks, so it is
    taken from the PR URL and never from the head repository.
    """
    view = _run_json(["gh", "pr", "view", *([pr] if pr else []), "--json", "url"])
    match = PR_URL.match(str(view.get("url", "")))
    if not match:
        raise RuntimeError(f"Unexpected PR URL from gh: {view.get('url')!r}")
    host, owner, repo, number = match.groups()
    return host, owner, repo, int(number)


def gh_graphql(host: str, query: str, text: dict[str, str | None], typed: dict[str, Any]) -> dict[str, Any]:
    """
    Run one query, passed via stdin. Text goes through -f so that gh neither converts
    names like "123" or "true" nor reads files for values that start with "@".
    """
    cmd = ["gh", "api", "graphql", "--hostname", host, "-F", "query=@-"]
    for name, value in text.items():
        if value is not None:
            cmd += ["-f", f"{name}={value}"]
    for name, value in typed.items():
        cmd += ["-F", f"{name}={json.dumps(value)}"]
    payload = _run_json(cmd, stdin=query)
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors:\n{json.dumps(payload['errors'], indent=2)}")
    return payload["data"]


def next_cursor(page: dict[str, Any], current: str | None) -> str | None:
    """Cursor of the next page or None; a cursor that does not move would loop forever."""
    if not page["hasNextPage"]:
        return None
    if not page["endCursor"] or page["endCursor"] == current:
        raise RuntimeError("GitHub returned the same page again; the result would be incomplete")
    return page["endCursor"]


def complete_thread(host: str, thread: dict[str, Any]) -> dict[str, Any]:
    """Load the comments of a thread beyond the first 100 and drop the paging field."""
    comments = thread["comments"]
    nodes = list(comments.get("nodes") or [])
    cursor = next_cursor(comments["pageInfo"], None)
    while cursor:
        node = gh_graphql(host, THREAD_QUERY, {"thread": thread["id"], "cursor": cursor}, {})["node"]
        if not node:
            raise RuntimeError(f"Review thread {thread['id']} disappeared while reading it")
        nodes += node["comments"].get("nodes") or []
        cursor = next_cursor(node["comments"]["pageInfo"], cursor)
    return {**thread, "comments": {"nodes": nodes}}


def fetch_all(host: str, owner: str, repo: str, number: int) -> dict[str, Any]:
    found: dict[str, list[dict[str, Any]]] = {"comments": [], "reviews": [], "reviewThreads": []}
    switches = {"comments": "withComments", "reviews": "withReviews", "reviewThreads": "withThreads"}
    cursor_names = {"comments": "commentsCursor", "reviews": "reviewsCursor", "reviewThreads": "threadsCursor"}
    cursors: dict[str, str | None] = dict.fromkeys(found)
    open_lists = set(found)
    pr_meta: dict[str, Any] = {}

    while open_lists:
        data = gh_graphql(
            host,
            QUERY,
            {"owner": owner, "repo": repo, **{cursor_names[k]: cursors[k] for k in found}},
            {"number": number, **{switches[k]: k in open_lists for k in found}},
        )
        pr = (data.get("repository") or {}).get("pullRequest")
        if not pr:
            raise RuntimeError(f"PR {owner}/{repo}#{number} is not readable with this login")
        pr_meta = pr_meta or {
            "number": pr["number"],
            "url": pr["url"],
            "title": pr["title"],
            "state": pr["state"],
            "owner": owner,
            "repo": repo,
        }
        for key in sorted(open_lists):
            found[key].extend(pr[key].get("nodes") or [])
            cursors[key] = next_cursor(pr[key]["pageInfo"], cursors[key])
            if cursors[key] is None:
                open_lists.discard(key)

    return {
        "pull_request": pr_meta,
        "conversation_comments": found["comments"],
        "reviews": found["reviews"],
        "review_threads": [complete_thread(host, thread) for thread in found["reviewThreads"]],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Print all comments, reviews and review threads of a PR as JSON.")
    parser.add_argument("--pr", help="PR number or URL (default: PR of the current branch)")
    args = parser.parse_args()
    try:
        _ensure_gh_authenticated()
        result = fetch_all(*get_pr_ref(args.pr))
    except (RuntimeError, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
