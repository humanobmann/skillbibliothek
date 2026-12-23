#!/usr/bin/env python3
"""Validate a provider-neutral SLO/error-budget manifest."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

REQUIRED = {
    "service_name",
    "sli_type",
    "slo_target",
    "measurement_window_days",
    "error_budget_policy",
    "burn_rate_alerting",
    "escalation_owner",
    "runbook_url",
}
ALLOWED_SLI_TYPES = {"availability", "latency", "error_rate", "throughput", "saturation"}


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
    if "sli_type" in data and (not isinstance(data["sli_type"], str) or data["sli_type"] not in ALLOWED_SLI_TYPES):
        errors.append("sli_type must be one of " + ", ".join(sorted(ALLOWED_SLI_TYPES)))
    slo_target = data.get("slo_target")
    if not _number(slo_target) or not (0 < slo_target < 100):
        errors.append("slo_target must be a number strictly between 0 and 100 (100% is not a valid SLO)")
    window = data.get("measurement_window_days")
    if not isinstance(window, int) or isinstance(window, bool) or window <= 0:
        errors.append("measurement_window_days must be a positive integer")
    if not _text(data.get("error_budget_policy")):
        errors.append("error_budget_policy must describe a concrete, enforceable consequence")
    alerting = data.get("burn_rate_alerting")
    if not isinstance(alerting, list) or not alerting:
        errors.append("burn_rate_alerting must be a non-empty list of burn-rate windows")
    elif len(alerting) < 2:
        errors.append("burn_rate_alerting should include at least a fast and a slow burn window")
    elif not all(isinstance(entry, dict) and all(_number(entry.get(key)) and entry[key] > 0
                                                 for key in ("window_hours", "threshold_multiplier")) for entry in alerting):
        errors.append("each burn_rate_alerting entry needs a positive window_hours and threshold_multiplier")
    elif len({entry["window_hours"] for entry in alerting}) < 2:
        errors.append("burn_rate_alerting windows must differ, otherwise there is no fast and slow window")
    if not _text(data.get("escalation_owner")):
        errors.append("escalation_owner must be a non-empty owner or rotation identifier")
    if not re.fullmatch(r"https?://[^\s/]+\S*", str(data.get("runbook_url", "")).strip()):
        errors.append("runbook_url must be an http(s) address; every page must link an actionable runbook")
    if "service_name" in data and not _text(data["service_name"]):
        errors.append("service_name must be a non-empty string")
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
