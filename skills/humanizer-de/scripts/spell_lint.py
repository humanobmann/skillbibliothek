#!/usr/bin/env python3
"""Optional hunspell-backed before/after invariant for new unknown words."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cli_output import handle_cli_input_errors, print_json, read_user_text, require_file, resolve_exit_code


DICTIONARY = "de_DE"
HUNSPELL_TIMEOUT = 10
WORD_RE = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", re.UNICODE)


def checked_tool(candidate: str | Path | None) -> str | None:
    if not candidate or not Path(candidate).is_absolute():
        return None
    try:
        path = Path(candidate).resolve(strict=True)
        if not path.is_file() or path.suffix.lower() in {".cmd", ".bat"}:
            return None
        if Path.cwd().resolve() in (path.parent, Path(candidate).parent.resolve()) or SCRIPT_DIR.parent in path.parents:
            return None
        checkout = SCRIPT_DIR.parent.parent.parent
        if (checkout / ".git").exists() and checkout in path.parents:
            return None
        # Start the name that was found: wrappers behind a symlink decide by their own name what to run.
        return str(candidate)
    except (OSError, RuntimeError):
        return None


def hunspell_binary() -> str | None:
    return checked_tool(shutil.which("hunspell"))


def run_hunspell(text: str, binary: str | None = None) -> subprocess.CompletedProcess[str]:
    executable = checked_tool(binary) if binary is not None else hunspell_binary()
    if not executable:
        raise FileNotFoundError("hunspell")
    command = [executable, "-d", DICTIONARY, "-l"]
    return subprocess.run(
        command,
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=HUNSPELL_TIMEOUT,
        check=False,
    )


def availability_reason(binary: str | None = None) -> str | None:
    if binary is None:
        binary = hunspell_binary()
    if binary is None:
        return "hunspell_missing"

    try:
        result = run_hunspell("Test\n", binary=binary)
    except subprocess.TimeoutExpired:
        return "hunspell_timeout"
    except (OSError, UnicodeError):
        return "hunspell_error"

    if result.returncode != 0:
        return "dictionary_missing"
    if result.stderr and "can't open" in result.stderr.casefold():
        return "dictionary_missing"
    return None


def unavailable_report(reason: str) -> dict:
    return {"ok": True, "available": False, "reason": reason, "findings": []}


def unknown_words(text: str, binary: str | None = None) -> set[str]:
    words = "\n".join(WORD_RE.findall(unicodedata.normalize("NFC", text)))
    result = run_hunspell(f"{words}\n" if words else "", binary=binary)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "hunspell failed")
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def diff_unknowns(before_set: set[str], after_set: set[str]) -> dict | None:
    before = {unicodedata.normalize("NFC", word) for word in before_set}
    new_words = {unicodedata.normalize("NFC", word) for word in after_set} - before
    if not new_words:
        return None
    return {
        "kind": "new_unknown_words",
        "severity": "warning",
        "words": sorted(new_words),
    }


def lint(before: str, after: str) -> dict:
    binary = hunspell_binary()
    if not binary:
        return unavailable_report("hunspell_missing")
    reason = availability_reason(binary)
    if reason is not None:
        return unavailable_report(reason)

    try:
        finding = diff_unknowns(unknown_words(before, binary), unknown_words(after, binary))
    except subprocess.TimeoutExpired:
        return unavailable_report("hunspell_timeout")
    except (OSError, UnicodeError, RuntimeError):
        return unavailable_report("hunspell_error")
    findings = [finding] if finding is not None else []
    return {"ok": not findings, "available": True, "findings": findings}


def load_text(value: str | None, path: Path | None) -> str:
    if path is not None:
        return read_user_text(path)
    return value or ""


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare before/after passages for new hunspell-unknown words.")
    before = parser.add_mutually_exclusive_group(required=True)
    before.add_argument("--before", help="Before passage as inline text.")
    before.add_argument("--before-file", type=Path, help="Read before passage from file.")
    after = parser.add_mutually_exclusive_group(required=True)
    after.add_argument("--after", help="After passage as inline text.")
    after.add_argument("--after-file", type=Path, help="Read after passage from file.")
    parser.add_argument("--fail-on", choices=["never", "any"], default="never", help="Exit 1 threshold: never (default) or any finding.")
    args = parser.parse_args(argv)
    require_file(parser, args.before_file, "--before-file")
    require_file(parser, args.after_file, "--after-file")
    return args


@handle_cli_input_errors
def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    before = load_text(args.before, args.before_file)
    after = load_text(args.after, args.after_file)
    report = lint(before, after)
    print_json(report)
    findings = report["findings"] if report.get("available", True) else []
    return resolve_exit_code(args.fail_on, findings)


if __name__ == "__main__":
    raise SystemExit(main())
