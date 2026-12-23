#!/usr/bin/env python3
"""Derive the security-gate result from a recorded review. Reads one JSON file, writes nothing."""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

CLASS_CHECKS = {
    "application": {"input-validation"},
    "auth": {"authorization", "least-privilege"},
    "agent": {"input-validation", "tool-scope", "authorization", "egress"},
    "secrets": {"least-privilege"},
    "dependency": {"dependency-review"},
    "deployment": {"exposure", "rollback", "least-privilege"},
    "data": {"egress", "authorization"},
}
ALWAYS = {"secrets", "failure-tests"}
SEVERITIES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
SHA256 = re.compile(r"[0-9a-f]{64}")


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _date(value) -> bool:
    try:
        return bool(_text(value) and datetime.date.fromisoformat(value))
    except ValueError:
        return False


def _person(value) -> str:
    return value.strip().casefold() if _text(value) else ""


def _records(record, field, problems):
    entries = record.get(field, [])
    if not isinstance(entries, list) or not all(isinstance(e, dict) and _text(e.get("id")) for e in entries):
        problems.append(f"{field} must be a list of objects with an id")
        return []
    ids = [e["id"] for e in entries]
    if len(ids) != len(set(ids)):
        problems.append(f"{field} contains a duplicate id")
    return entries


def decide(record) -> dict:
    """Return result, blocking reasons, follow-ups and the checks that still have to be done."""
    if not isinstance(record, dict):
        return {"result": "BLOCK", "reasons": ["record must be a JSON object"], "follow_up": [], "open_checks": []}
    problems, follow_up, open_checks = [], [], []
    artifact = record.get("artifact_sha256")
    if not isinstance(artifact, str) or not SHA256.fullmatch(artifact):
        problems.append("artifact_sha256 must be a lowercase SHA-256")
    author, reviewer = _person(record.get("author")), _person(record.get("reviewer"))
    if not author or not reviewer:
        problems.append("author and reviewer must be named")
    elif author == reviewer:
        problems.append("the author cannot review their own change")

    classes = record.get("classes")
    if not isinstance(classes, list) or not classes or not all(_text(c) and c in CLASS_CHECKS for c in classes):
        problems.append("classes must name at least one of " + ", ".join(sorted(CLASS_CHECKS)))
        classes = []
    required = set(ALWAYS).union(*(CLASS_CHECKS[c] for c in classes))
    checks = {c["id"]: c for c in _records(record, "checks", problems)}
    for name in sorted(required | set(checks)):
        check = checks.get(name, {})
        status = check.get("status")
        if status not in ("DONE", "NOT_APPLICABLE"):
            open_checks.append(name)
            problems.append(f"{name}: " + ("no access, state the missing permission" if status == "NO_ACCESS" else "not done"))
        elif not _text(check.get("evidence")):
            open_checks.append(name)
            problems.append(f"{name}: no evidence or reason")
        elif check.get("artifact_sha256") != artifact:
            open_checks.append(name)
            problems.append(f"{name}: evidence belongs to another version")

    for item in _records(record, "findings", problems):
        name, severity, status = item["id"], item.get("severity"), item.get("status")
        if severity not in SEVERITIES or status not in ("OPEN", "FIXED", "ACCEPTED"):
            problems.append(f"{name}: unknown severity or status")
        elif status == "FIXED":
            if not _text(item.get("evidence")):
                problems.append(f"{name}: fix has no evidence")
        elif status == "ACCEPTED":
            if severity in ("CRITICAL", "HIGH"):
                problems.append(f"{name}: {severity} cannot be accepted")
            elif not _person(item.get("accepted_by")) or _person(item.get("accepted_by")) == author:
                problems.append(f"{name}: risk must be accepted by someone other than the author")
            elif not _text(item.get("reason")) or not _date(item.get("due")):
                problems.append(f"{name}: accepted risk needs a reason and a review date")
            else:
                follow_up.append(f"{name}: accepted until {item['due']}")
        elif severity != "LOW":
            problems.append(f"{name}: open {severity} finding")
        elif not _text(item.get("owner")) or not _date(item.get("due")):
            problems.append(f"{name}: follow-up needs an owner and a date")
        else:
            follow_up.append(f"{name}: {item['owner']} until {item['due']}")

    scan = record.get("specialist_scan", {"requested": False})
    scanned = True
    if not isinstance(scan, dict) or not isinstance(scan.get("requested"), bool):
        problems.append("specialist_scan needs requested true or false")
    elif scan["requested"]:
        scanned = (scan.get("completed") is True and scan.get("artifact_sha256") == artifact
                   and _text(scan.get("evidence")))
    if problems:
        result = "BLOCK"
    elif not scanned:
        result = "NOT SCANNED"
    else:
        result = "PASS WITH FOLLOW-UP" if follow_up else "PASS"
    if not scanned:
        problems.append("requested specialist scan did not run on this artifact: "
                        + (scan["missing"] if _text(scan.get("missing")) else "name the missing runtime or permission"))
    return {"result": result, "reasons": problems, "follow_up": follow_up, "open_checks": open_checks}


def load(path: Path):
    def pairs(items):
        if len({key for key, _ in items}) != len(items):
            raise ValueError("duplicate keys")
        return dict(items)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        outcome = decide(load(args.record))
    except (OSError, ValueError, RecursionError) as exc:
        outcome = {"result": "BLOCK", "reasons": [f"record not readable: {exc}"], "follow_up": [], "open_checks": []}
    print(json.dumps(outcome, indent=2))
    return 0 if outcome["result"].startswith("PASS") else 2


if __name__ == "__main__":
    sys.exit(main())
