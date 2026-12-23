#!/usr/bin/env python3
"""Validate a minimal immutable model release manifest without third-party packages."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

REQUIRED = {"model_name", "version", "source_commit", "dataset_digest", "metrics", "risk_owner", "approved_for"}
COMMIT_RE = re.compile(r"^[0-9a-f]{7,64}$")
SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
ALLOWED_ENVIRONMENTS = {"development", "staging", "production"}


def load(path: Path):
    """Read strict JSON: UTF-8, no duplicate keys, no NaN or Infinity."""
    def pairs(items):
        if len({key for key, _ in items}) != len(items):
            raise ValueError("duplicate keys")
        return dict(items)

    def constant(name):
        raise ValueError(f"{name} is not valid JSON")

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs, parse_constant=constant)


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(data) -> list[str]:
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    errors = []
    missing = sorted(REQUIRED - data.keys())
    if missing:
        errors.append("missing fields: " + ", ".join(missing))
    if "source_commit" in data and not COMMIT_RE.fullmatch(str(data["source_commit"])):
        errors.append("source_commit must be a 7-64 character lowercase hexadecimal commit id")
    if "dataset_digest" in data and not SHA256_RE.fullmatch(str(data["dataset_digest"])):
        errors.append("dataset_digest must be sha256:<64 lowercase hex characters>")
    metrics = data.get("metrics")
    if "metrics" in data and not isinstance(metrics, dict):
        errors.append("metrics must be an object")
    elif "metrics" in data and (not metrics or not all(map(_number, metrics.values()))):
        errors.append("metrics must contain at least one finite number and nothing else")
    if "approved_for" in data and (
            not isinstance(data["approved_for"], str) or data["approved_for"] not in ALLOWED_ENVIRONMENTS):
        errors.append("approved_for must be development, staging, or production")
    for field in ("model_name", "version", "risk_owner"):
        if field in data and not _text(data[field]):
            errors.append(f"{field} must be a non-empty string")
    if data.get("approved_for") == "production" and (
            not _text(data.get("rollback_version")) or data["rollback_version"] == data.get("version")):
        errors.append("production needs a rollback_version that differs from version")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = load(args.manifest)
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}))
        return 2
    errors = validate(data)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
