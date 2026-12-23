#!/usr/bin/env python3
"""Validate a provider-neutral cloud cost guardrail manifest."""
import argparse
import json
import math
import sys
from pathlib import Path

REQUIRED = {
    "cost_center",
    "workload_name",
    "monthly_budget_usd",
    "alert_thresholds_pct",
    "required_tags",
    "owner",
    "commitment_strategy",
    "anomaly_detection",
}
ALLOWED_COMMITMENT = {"on-demand", "reserved", "savings-plan", "spot-mixed"}
BASELINE_TAGS = {"cost-center", "owner", "environment"}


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
    budget = data.get("monthly_budget_usd")
    if not _number(budget) or budget <= 0:
        errors.append("monthly_budget_usd must be a positive number")
    thresholds = data.get("alert_thresholds_pct")
    if not isinstance(thresholds, list) or not thresholds or not all(_number(t) and t > 0 for t in thresholds):
        errors.append("alert_thresholds_pct must be a non-empty list of percentages")
    else:
        if any(low >= high for low, high in zip(thresholds, thresholds[1:])):
            errors.append("alert_thresholds_pct must be listed in ascending order without repeats")
        if max(thresholds) < 100:
            errors.append("alert_thresholds_pct must include a hard-limit threshold of at least 100")
    tags = data.get("required_tags")
    if not isinstance(tags, list) or not all(map(_text, tags)) or not BASELINE_TAGS.issubset(tags):
        errors.append("required_tags must include at least: " + ", ".join(sorted(BASELINE_TAGS)))
    if not isinstance(data.get("commitment_strategy"), str) or data["commitment_strategy"] not in ALLOWED_COMMITMENT:
        errors.append("commitment_strategy must be one of " + ", ".join(sorted(ALLOWED_COMMITMENT)))
    if data.get("anomaly_detection") is not True:
        errors.append("anomaly_detection must be true")
    if not _text(data.get("owner")):
        errors.append("owner must be a non-empty accountable owner")
    for field in ("cost_center", "workload_name"):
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
