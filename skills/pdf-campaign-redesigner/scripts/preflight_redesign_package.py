#!/usr/bin/env python3
"""Lightweight preflight for a PDF redesign deliverable folder."""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

FORBIDDEN_EXTENSIONS = {".otf", ".ttf", ".woff", ".woff2"}
FORBIDDEN_NAME_PARTS = {"logo", "watermark", "final_final"}
# The design system is called logo-frei; that name is not a hint at a bundled logo.
ALLOWED_NAME = re.compile(r"logo[-_ ]?frei(?:e[mnrs]?)?|logo[-_ ]?free")


def check_pdf(path: pathlib.Path) -> str | None:
    """Return a problem if the file is not a complete PDF. This is no visual check."""
    try:
        with path.open("rb") as handle:
            head = handle.read(1024)
            handle.seek(max(0, path.stat().st_size - 2048))
            tail = handle.read()
    except OSError as exc:
        return f"pdf cannot be read ({exc})"
    if b"%PDF-" not in head:
        return "file is not a pdf"
    if b"%%EOF" not in tail:
        return "pdf is incomplete, end marker missing"
    return None


def scan(root: pathlib.Path) -> list[str]:
    issues: list[str] = []
    pdfs = sorted(p for p in root.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdfs:
        issues.append("no pdf found in deliverable root")
    for pdf in pdfs:
        problem = check_pdf(pdf)
        if problem:
            issues.append(f"{problem}: {pdf.name}")
    for path in sorted(root.rglob("*")):
        if path.is_file():
            low = ALLOWED_NAME.sub("", path.name.lower())
            if path.suffix.lower() in FORBIDDEN_EXTENSIONS:
                issues.append(f"font file must not be bundled: {path.relative_to(root)}")
            for part in sorted(FORBIDDEN_NAME_PARTS):
                if part in low:
                    issues.append(f"review filename for forbidden/default branding or bad versioning: {path.relative_to(root)}")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deliverable_dir")
    args = parser.parse_args()
    root = pathlib.Path(args.deliverable_dir)
    if not root.exists() or not root.is_dir():
        print(f"deliverable directory not found: {root}", file=sys.stderr)
        return 2
    issues = scan(root)
    if issues:
        for issue in issues:
            print(f"ISSUE: {issue}")
        return 1
    print("preflight ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
