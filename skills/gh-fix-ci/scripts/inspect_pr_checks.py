#!/usr/bin/env python3
"""Inspect failing PR checks and show the part of the job log that explains the failure.

Changed for skillbibliothek-development 1.1.0: uses the fields gh really offers, reads
the log of the failed job instead of the whole run, and always prints JSON with --json.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from shutil import which
from typing import Any, Iterable, Sequence
from urllib.parse import urlsplit

FAILURE_CONCLUSIONS = {
    "failure",
    "cancelled",
    "timed_out",
    "action_required",
    "startup_failure",
}

FAILURE_STATES = {
    "failure",
    "error",
    "cancelled",
    "timed_out",
    "action_required",
    "startup_failure",
}

FAILURE_BUCKETS = {"fail", "cancel"}
CHECK_FIELDS = ("name", "state", "bucket", "link", "startedAt", "completedAt", "workflow")

# "0 failed" or "fail-fast" name no failure and must not steer the snippet.
HARMLESS_MARKERS = re.compile(
    r"\b(?:0|no|zero)\s+(?:errors?|fail(?:ed|ures?|ing)?)\b|\b(?:errors?|fail(?:ed|ures?))\s*[:=]\s*0\b|fail-fast",
    re.IGNORECASE,
)
ACTIONS_ERROR = "##[error]"
EXIT_CODE_LINE = "process completed with exit code"

FAILURE_MARKERS = (
    "error",
    "fail",
    "failed",
    "traceback",
    "exception",
    "assert",
    "panic",
    "fatal",
    "timeout",
    "segmentation fault",
)

CLI_TIMEOUT = 90
DEFAULT_MAX_LINES = 160
DEFAULT_CONTEXT_LINES = 30
PENDING_LOG_MARKERS = (
    "still in progress",
    "log will be available when it is complete",
)


class GhResult:
    def __init__(self, returncode: int, stdout: str, stderr: str):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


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


def run_gh_command(args: Sequence[str], cwd: Path) -> GhResult:
    code, stdout, stderr = run_gh_command_raw(args, cwd)
    return GhResult(code, stdout.decode("utf-8", errors="replace"), stderr)


def run_gh_command_raw(args: Sequence[str], cwd: Path) -> tuple[int, bytes, str]:
    try:
        process = subprocess.run(
            [cli_path("gh", cwd), *args],
            cwd=cwd,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=CLI_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return 124, b"", f"gh gave no answer within {CLI_TIMEOUT} seconds"
    stderr = process.stderr.decode("utf-8", errors="replace")
    return process.returncode, process.stdout, stderr


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect failing GitHub PR checks, fetch GitHub Actions logs, and extract a "
            "failure snippet."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--repo", default=".", help="Path inside the target Git repository.")
    parser.add_argument(
        "--pr", default=None, help="PR number or URL (defaults to current branch PR)."
    )
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES)
    parser.add_argument("--context", type=int, default=DEFAULT_CONTEXT_LINES)
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text output.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        repo_root = find_git_root(Path(args.repo))
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if repo_root is None:
        print("Error: not inside a Git repository.", file=sys.stderr)
        return 1

    if not ensure_gh_available(repo_root):
        return 1

    pr_value = resolve_pr(args.pr, repo_root)
    if pr_value is None:
        return 1

    checks = fetch_checks(pr_value, repo_root)
    if checks is None:
        return 1

    failing = [c for c in checks if is_failing(c)]
    pending = [_redact(str(c.get("name", ""))) for c in checks if c not in failing and is_pending(c)]
    if not failing:
        if args.json:
            print(json.dumps({"pr": pr_value, "results": [], "pending": pending}, indent=2))
        else:
            print(f"PR #{pr_value}: no failing checks detected.")
            render_pending(pending)
        return 0

    results = []
    for check in failing:
        results.append(
            analyze_check(
                check,
                repo_root=repo_root,
                max_lines=max(1, args.max_lines),
                context=max(1, args.context),
            )
        )

    if args.json:
        print(json.dumps({"pr": pr_value, "results": results, "pending": pending}, indent=2))
    else:
        render_results(pr_value, results)
        render_pending(pending)

    return 1


def find_git_root(start: Path) -> Path | None:
    result = subprocess.run(
        [cli_path("git", start), "rev-parse", "--show-toplevel"],
        cwd=start,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=15,
    )
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip())


def ensure_gh_available(repo_root: Path) -> bool:
    try:
        cli_path("gh", repo_root)
    except FileNotFoundError as error:
        print(f"Error: {error}.", file=sys.stderr)
        return False
    result = run_gh_command(["auth", "status"], cwd=repo_root)
    if result.returncode == 0:
        return True
    message = (result.stderr or result.stdout or "").strip()
    print(message or "Error: gh not authenticated.", file=sys.stderr)
    return False


def resolve_pr(pr_value: str | None, repo_root: Path) -> str | None:
    if pr_value:
        return pr_value
    result = run_gh_command(["pr", "view", "--json", "number"], cwd=repo_root)
    if result.returncode != 0:
        message = (result.stderr or result.stdout or "").strip()
        print(message or "Error: unable to resolve PR.", file=sys.stderr)
        return None
    try:
        data = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        print("Error: unable to parse PR JSON.", file=sys.stderr)
        return None
    number = data.get("number") if isinstance(data, dict) else None
    if not number:
        print("Error: no PR number found.", file=sys.stderr)
        return None
    return str(number)


def fetch_checks(pr_value: str, repo_root: Path) -> list[dict[str, Any]] | None:
    result = run_gh_command(
        ["pr", "checks", pr_value, "--json", ",".join(CHECK_FIELDS)],
        cwd=repo_root,
    )
    if result.returncode != 0:
        message = "\n".join(filter(None, [result.stderr, result.stdout])).strip()
        available_fields = parse_available_fields(message)
        if available_fields:
            selected_fields = [
                field for field in (*CHECK_FIELDS, "conclusion", "detailsUrl") if field in available_fields
            ]
            if not selected_fields:
                print("Error: no usable fields available for gh pr checks.", file=sys.stderr)
                return None
            result = run_gh_command(
                ["pr", "checks", pr_value, "--json", ",".join(selected_fields)],
                cwd=repo_root,
            )
            if result.returncode != 0:
                message = (result.stderr or result.stdout or "").strip()
                print(message or "Error: gh pr checks failed.", file=sys.stderr)
                return None
        else:
            print(message or "Error: gh pr checks failed.", file=sys.stderr)
            return None
    try:
        data = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        print("Error: unable to parse checks JSON.", file=sys.stderr)
        return None
    if not isinstance(data, list):
        print("Error: unexpected checks JSON shape.", file=sys.stderr)
        return None
    return [check for check in data if isinstance(check, dict)]


def is_failing(check: dict[str, Any]) -> bool:
    conclusion = normalize_field(check.get("conclusion"))
    if conclusion in FAILURE_CONCLUSIONS:
        return True
    state = normalize_field(check.get("state") or check.get("status"))
    if state in FAILURE_STATES:
        return True
    bucket = normalize_field(check.get("bucket"))
    return bucket in FAILURE_BUCKETS


def is_pending(check: dict[str, Any]) -> bool:
    return normalize_field(check.get("bucket")) == "pending"


# A named secret loses its value; the words around it stay, they may be the failure.
SECRET_FIELD = re.compile(
    r"(?i)((?:^|[^a-z0-9])(?:authorization|cookie|password|passwd|token|secret|api[_-]?key)\b[\"']?\s*[:=]\s*)\S.*"
)
SECRET_VALUE = re.compile(r"(?:gh[pousr]_|github_pat_|nvapi-|sk-)[\w-]{12,}|(?<=://)[^\s/?#@]+@")
URL_DETAILS = re.compile(r"(https?://[^\s?#]+)[?#]\S*")
CONTROL = re.compile(r"\x1b\[[0-9;]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f]")


def _redact(text: str) -> str:
    """Remove secrets before a snippet is chosen, printed or handed on."""
    return "\n".join(
        URL_DETAILS.sub(r"\1", SECRET_VALUE.sub("[redacted]", SECRET_FIELD.sub(r"\1[redacted]", CONTROL.sub("", line))))
        for line in text.split("\n")
    )


def _public_link(value: Any) -> str:
    """The link without query and fragment, or nothing when it carries a login or is malformed."""
    if not isinstance(value, str) or re.search(r"[\s\x00-\x1f\\]", value):
        return ""
    try:
        parts = urlsplit(value)
        if parts.scheme not in {"http", "https"} or not parts.hostname or "@" in parts.netloc or parts.port == 0:
            return ""
    except ValueError:
        return ""
    return parts._replace(query="", fragment="").geturl()


def analyze_check(
    check: dict[str, Any],
    repo_root: Path,
    max_lines: int,
    context: int,
) -> dict[str, Any]:
    url = _public_link(check.get("detailsUrl") or check.get("link"))
    run_id = extract_run_id(url)
    job_id = extract_job_id(url)
    base: dict[str, Any] = {
        "name": _redact(str(check.get("name", ""))),
        "detailsUrl": url,
        "runId": run_id,
        "jobId": job_id,
    }

    if run_id is None:
        base["status"] = "external"
        base["note"] = "No GitHub Actions run id detected in detailsUrl."
        return base

    repo = extract_repo(url)
    metadata = {
        key: _redact(value) if isinstance(value, str) else value
        for key, value in (fetch_run_metadata(run_id, repo_root, repo) or {}).items()
    }
    log_text, log_error, log_status = fetch_check_log(
        run_id=run_id,
        job_id=job_id,
        repo_root=repo_root,
        repo=repo,
    )
    log_text, log_error = _redact(log_text), _redact(log_error)

    if log_status == "pending":
        base["status"] = "log_pending"
        base["note"] = log_error or "Logs are not available yet."
        if metadata:
            base["run"] = metadata
        return base

    if log_error:
        base["status"] = "log_unavailable"
        base["error"] = log_error
        if metadata:
            base["run"] = metadata
        return base

    snippet = extract_failure_snippet(log_text, max_lines=max_lines, context=context)
    base["status"] = "ok"
    base["run"] = metadata
    base["logSnippet"] = snippet
    base["logTail"] = tail_lines(log_text, max_lines)
    return base


def extract_run_id(url: str) -> str | None:
    if not url:
        return None
    for pattern in (r"/actions/runs/(\d+)", r"/runs/(\d+)"):
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def extract_job_id(url: str) -> str | None:
    if not url:
        return None
    match = re.search(r"/actions/runs/\d+/job/(\d+)", url)
    if match:
        return match.group(1)
    match = re.search(r"/job/(\d+)", url)
    if match:
        return match.group(1)
    return None


def extract_repo(url: str) -> str | None:
    """HOST/OWNER/REPO of the check, which may differ from the local checkout."""
    match = re.match(r"https?://([^/]+/[^/]+/[^/]+)/(?:actions/)?runs/", url or "")
    return match.group(1) if match else None


def repo_flag(repo: str | None) -> list[str]:
    return ["--repo", repo] if repo else []


def fetch_run_metadata(run_id: str, repo_root: Path, repo: str | None = None) -> dict[str, Any] | None:
    fields = [
        "conclusion",
        "status",
        "workflowName",
        "name",
        "event",
        "headBranch",
        "headSha",
        "url",
    ]
    result = run_gh_command(["run", "view", run_id, "--json", ",".join(fields), *repo_flag(repo)], cwd=repo_root)
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def fetch_check_log(
    run_id: str,
    job_id: str | None,
    repo_root: Path,
    repo: str | None = None,
) -> tuple[str, str, str]:
    if job_id:  # the failed steps of exactly this job
        job_view, _ = fetch_view_log(["--job", job_id, "--log-failed"], repo_root, repo)
        if job_view.strip():
            return job_view, "", "ok"
        job_log, _ = fetch_job_log(job_id, repo_root, repo)
        if job_log.strip():
            return job_log, "", "ok"

    log_text, log_error = fetch_view_log([run_id, "--log-failed"], repo_root, repo)
    if not log_error and not log_text.strip():
        log_text, log_error = fetch_view_log([run_id, "--log"], repo_root, repo)
    if not log_error:
        return log_text, "", "ok"

    if is_log_pending_message(log_error) and job_id:
        job_log, job_error = fetch_job_log(job_id, repo_root, repo)
        if job_log:
            return job_log, "", "ok"
        if job_error and is_log_pending_message(job_error):
            return "", job_error, "pending"
        if job_error:
            return "", job_error, "error"
        return "", log_error, "pending"

    if is_log_pending_message(log_error):
        return "", log_error, "pending"

    return "", log_error, "error"


def fetch_view_log(args: Sequence[str], repo_root: Path, repo: str | None) -> tuple[str, str]:
    result = run_gh_command(["run", "view", *args, *repo_flag(repo)], cwd=repo_root)
    if result.returncode != 0:
        error = (result.stderr or result.stdout or "").strip()
        return "", error or "gh run view failed"
    return result.stdout, ""


def fetch_job_log(job_id: str, repo_root: Path, repo: str | None = None) -> tuple[str, str]:
    host, _, repo_slug = (repo or "").partition("/")
    repo_slug = repo_slug or fetch_repo_slug(repo_root)
    if not repo_slug:
        return "", "Error: unable to resolve repository name for job logs."
    endpoint = f"/repos/{repo_slug}/actions/jobs/{job_id}/logs"
    host_flag = ["--hostname", host] if host else []
    returncode, stdout_bytes, stderr = run_gh_command_raw(["api", *host_flag, endpoint], cwd=repo_root)
    if returncode != 0:
        message = (stderr or stdout_bytes.decode(errors="replace")).strip()
        return "", message or "gh api job logs failed"
    if is_zip_payload(stdout_bytes):
        return "", "Job logs returned a zip archive; unable to parse."
    return stdout_bytes.decode(errors="replace"), ""


def fetch_repo_slug(repo_root: Path) -> str | None:
    result = run_gh_command(["repo", "view", "--json", "nameWithOwner"], cwd=repo_root)
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        return None
    name_with_owner = data.get("nameWithOwner") if isinstance(data, dict) else None
    if not name_with_owner:
        return None
    return str(name_with_owner)


def normalize_field(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def parse_available_fields(message: str) -> list[str]:
    if "Available fields:" not in message:
        return []
    fields: list[str] = []
    collecting = False
    for line in message.splitlines():
        if "Available fields:" in line:
            collecting = True
            continue
        if not collecting:
            continue
        field = line.strip()
        if not field:
            continue
        fields.append(field)
    return fields


def is_log_pending_message(message: str) -> bool:
    lowered = message.lower()
    return any(marker in lowered for marker in PENDING_LOG_MARKERS)


def is_zip_payload(payload: bytes) -> bool:
    return payload.startswith(b"PK")


def extract_failure_snippet(log_text: str, max_lines: int, context: int) -> str:
    lines = log_text.splitlines()
    if not lines:
        return ""

    marker_index = find_failure_index(lines)
    if marker_index is None:
        return "\n".join(lines[-max_lines:])

    # Keep the marker inside the window even when max_lines is smaller than the context.
    start = max(0, marker_index - min(context, max_lines - 1))
    end = min(len(lines), marker_index + context + 1, start + max_lines)
    return "\n".join(lines[start:end])


def find_failure_index(lines: Sequence[str]) -> int | None:
    """First annotated error, else the last line naming a failure, else the exit code line."""
    exit_line = None
    for idx, line in enumerate(lines):
        if ACTIONS_ERROR in line:
            if EXIT_CODE_LINE not in line.lower():
                return idx
            exit_line = idx if exit_line is None else exit_line
    for idx in range((len(lines) if exit_line is None else exit_line) - 1, -1, -1):
        lowered = HARMLESS_MARKERS.sub("", lines[idx]).lower()
        if any(marker in lowered for marker in FAILURE_MARKERS):
            return idx
    return exit_line


def tail_lines(text: str, max_lines: int) -> str:
    if max_lines <= 0:
        return ""
    lines = text.splitlines()
    return "\n".join(lines[-max_lines:])


def render_results(pr_number: str, results: Iterable[dict[str, Any]]) -> None:
    results_list = list(results)
    print(f"PR #{pr_number}: {len(results_list)} failing checks analyzed.")
    for result in results_list:
        print("-" * 60)
        print(f"Check: {result.get('name', '')}")
        if result.get("detailsUrl"):
            print(f"Details: {result['detailsUrl']}")
        run_id = result.get("runId")
        if run_id:
            print(f"Run ID: {run_id}")
        job_id = result.get("jobId")
        if job_id:
            print(f"Job ID: {job_id}")
        status = result.get("status", "unknown")
        print(f"Status: {status}")

        run_meta = result.get("run", {})
        if run_meta:
            branch = run_meta.get("headBranch", "")
            sha = (run_meta.get("headSha") or "")[:12]
            workflow = run_meta.get("workflowName") or run_meta.get("name") or ""
            conclusion = run_meta.get("conclusion") or run_meta.get("status") or ""
            print(f"Workflow: {workflow} ({conclusion})")
            if branch or sha:
                print(f"Branch/SHA: {branch} {sha}")
            if run_meta.get("url"):
                print(f"Run URL: {run_meta['url']}")

        if result.get("note"):
            print(f"Note: {result['note']}")

        if result.get("error"):
            print(f"Error fetching logs: {result['error']}")
            continue

        snippet = result.get("logSnippet") or ""
        if snippet:
            print("Failure snippet:")
            print(indent_block(snippet, prefix="  "))
        else:
            print("No snippet available.")
    print("-" * 60)


def render_pending(pending: Sequence[str]) -> None:
    if pending:
        print(f"Still pending ({len(pending)}): {', '.join(pending)}")


def indent_block(text: str, prefix: str = "  ") -> str:
    return "\n".join(f"{prefix}{line}" for line in text.splitlines())


if __name__ == "__main__":
    raise SystemExit(main())
