"""Shared read-only Git invocation for both ownership history formats."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def history_options(
    repo: str, since: str | None, until: str | None, include_merges: bool
) -> tuple[list[str], dict[str, str]]:
    binary = Path(shutil.which("git") or "")
    target = Path(repo).resolve(strict=True)
    if (not binary.is_absolute() or binary.suffix.lower() in {".cmd", ".bat"}
            or binary.resolve().is_relative_to(target)
            or binary.resolve().is_relative_to(Path.cwd())):
        raise FileNotFoundError("Missing or unsafe git executable")
    cmd = [
        str(binary),
        "-C",
        str(target),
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

    # Ignore inherited repository selectors, alternate config and transport hooks.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_PAGER="cat")
    return cmd, env
