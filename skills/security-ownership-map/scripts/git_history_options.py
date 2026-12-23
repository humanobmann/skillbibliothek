"""Shared read-only git call for both ownership history readers."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path


def history_options(
    repo: str, since: str | None, until: str | None, include_merges: bool
) -> tuple[list[str], dict[str, str]]:
    """Command and environment. Neither the inspected repository nor GIT_* variables choose what runs."""
    target = Path(repo).resolve(strict=True)
    found = shutil.which("git")
    if not found:
        raise RuntimeError("git executable not found")
    binary = Path(found)
    # Windows also looks in the current directory, which may be the inspected repository.
    if (
        not binary.is_absolute()
        or binary.suffix.lower() in {".cmd", ".bat"}
        or binary.resolve().is_relative_to(target)
        or binary.parent.resolve() == Path.cwd().resolve()
    ):
        raise RuntimeError(f"unsafe git executable: {found}")
    cmd = [
        str(binary),
        "-C",
        str(target),
        "-c",
        "core.quotepath=off",  # keep non-ASCII paths readable instead of octal escapes
        "log",
        "--no-ext-diff",
        "--no-textconv",
        "--name-only",
        "--no-renames",
        "--date=iso-strict",
        "--format=---%n%H%n%P%n%an%n%ae%n%ad%n%cn%n%ce%n%cd",
    ]
    if not include_merges:
        cmd.append("--no-merges")
    if since:
        cmd.append(f"--since={since}")
    if until:
        cmd.append(f"--until={until}")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_PAGER="cat")
    return cmd, env


def history_lines(
    repo: str, since: str | None, until: str | None, include_merges: bool
) -> Iterator[str]:
    """Yield the log line by line; git ends with the reader, also when the reader stops early."""
    cmd, env = history_options(repo, since, until, include_merges)
    with tempfile.TemporaryFile() as errors:  # an unread pipe could fill up and block git
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=errors,
            encoding="utf-8",  # git writes UTF-8; the Windows default code page would corrupt names
            errors="replace",
            env=env,
        )
        if proc.stdout is None:
            raise RuntimeError("git log returned no output stream")
        try:
            for line in proc.stdout:
                yield line.rstrip("\n")
            if proc.wait() != 0:
                errors.seek(0)
                raise RuntimeError(errors.read().decode("utf-8", "replace").strip() or "git log failed")
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
