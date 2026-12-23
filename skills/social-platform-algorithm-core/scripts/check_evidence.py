#!/usr/bin/env python3
"""Prüft evidence-records.json: Verweise, Mechanismen und das Alter der Quellen."""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys

DEFAULT = Path(__file__).resolve().parents[1] / "references" / "evidence-records.json"
# Tage, nach denen eine Quelle vor einer harten Aussage neu gelesen werden muss.
MAX_AGE = {"high": 120, "medium": 240, "low": 540}


def check(data: dict, today: date) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    stale: list[str] = []
    allowed = set(data["allowed_mechanisms"])
    sources: dict[str, dict] = {}
    for record in data["records"]:
        ident = record["source_id"]
        if ident in sources:
            errors.append(f"{ident}: doppelt")
        sources[ident] = record
        if not record["url"].startswith("https://"):
            errors.append(f"{ident}: keine https-Adresse")
        if record["mechanism"] not in allowed:
            errors.append(f"{ident}: unbekannter Mechanismus")
        age = (today - date.fromisoformat(record["retrieved"])).days
        if age < 0:
            errors.append(f"{ident}: Abrufdatum in der Zukunft")
        if record["status"] == "active" and age > MAX_AGE[record["volatility"]]:
            stale.append(f"{ident}: {age} Tage alt, {record['url']}")
    for claim in data["claims"]:
        name, source = claim["claim"][:60], sources.get(claim["source_id"])
        if source is None:
            errors.append(f"{name}: Quelle {claim['source_id']} fehlt")
            continue
        if claim["mechanism"] not in allowed:
            errors.append(f"{name}: unbekannter Mechanismus")
        if claim["status"] == "active":
            if source["status"] != "active":
                errors.append(f"{name}: Quelle ist nicht mehr aktiv")
            if claim["mechanism"] != source["mechanism"]:
                errors.append(f"{name}: Mechanismus passt nicht zur Quelle")
            if claim["evidence_level"] not in ("OFFICIAL", "ACCOUNT"):
                errors.append(f"{name}: {claim['evidence_level']} darf keine harte Regel sein")
    return errors, stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--today", type=date.fromisoformat, default=None)
    args = parser.parse_args()
    try:
        errors, stale = check(json.loads(args.file.read_text(encoding="utf-8")), args.today or date.today())
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"STOP: {exc!r}", file=sys.stderr)
        return 2
    status = "STOP" if errors else ("REFRESH" if stale else "OK")
    print(json.dumps({"status": status, "errors": errors, "refresh": stale}, ensure_ascii=False, indent=2))
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
