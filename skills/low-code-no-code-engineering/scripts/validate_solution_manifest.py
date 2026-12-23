#!/usr/bin/env python3
"""Validate a platform-neutral low-code solution governance manifest."""
import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED = {"solution_name", "solution_version", "business_owner", "technical_owner", "data_classification", "connectors", "dlp_reviewed", "environment_strategy", "source_control_path"}
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
REQUIRED_ENVS = {"development", "test", "production"}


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


def validate(data) -> list[str]:
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    errors = []
    missing = sorted(REQUIRED - data.keys())
    if missing:
        errors.append("missing fields: " + ", ".join(missing))
    if "solution_version" in data and not SEMVER_RE.fullmatch(str(data["solution_version"])):
        errors.append("solution_version must use MAJOR.MINOR.PATCH")
    if "connectors" in data and (
            not isinstance(data["connectors"], list) or not data["connectors"] or not all(map(_text, data["connectors"]))
    ):
        errors.append("connectors must be a non-empty list of names")
    if data.get("dlp_reviewed") is not True:
        errors.append("dlp_reviewed must be true before production promotion")
    if "environment_strategy" in data:
        envs = data["environment_strategy"]
        envs = {env for env in envs if _text(env)} if isinstance(envs, list) else set()
        if not REQUIRED_ENVS.issubset(envs):
            errors.append("environment_strategy must include development, test, and production")
    for field in ("solution_name", "business_owner", "technical_owner", "data_classification", "source_control_path"):
        if field in data and not _text(data[field]):
            errors.append(f"{field} must be a non-empty string")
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
