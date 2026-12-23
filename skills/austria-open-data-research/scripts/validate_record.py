#!/usr/bin/env python3
"""Validate canonical Austria Open Data dataset records (references/canonical-schema.md)."""
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

REQUIRED_DATASET_FIELDS = [
    "dataset_id",
    "title",
    "publisher",
    "retrieved_at",
    "primary_source",
    "distributions",
    "provenance",
]

REQUIRED_DISTRIBUTION_FIELDS = ["url"]
RETRIEVAL_METHODS = {"api", "download", "wfs", "jsonld", "other"}
SHA256 = re.compile(r"[0-9a-fA-F]{64}")


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def is_url(value):
    if not is_text(value) or re.search(r"\s", value):
        return False
    try:
        parts = urlsplit(value)
        return parts.scheme in ("http", "https", "ftp") and bool(parts.hostname)
    except ValueError:
        return False


def parse_time(value):
    """ISO 8601 date, time, year or year-month; None if it is none of these."""
    if not is_text(value):
        return None
    if re.fullmatch(r"\d{4}(-(0[1-9]|1[0-2]))?", value):
        value = (value + "-01-01")[:10]
    try:
        if len(value) == 10:
            return date.fromisoformat(value)
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def validate_dataset(record):
    errors = []
    for field in REQUIRED_DATASET_FIELDS:
        if field not in record:
            errors.append(f"missing dataset field: {field}")

    for field in ("dataset_id", "title", "publisher"):
        if field in record and not is_text(record[field]):
            errors.append(f"{field} must be a non-empty string")
    if "primary_source" in record and not is_url(record["primary_source"]):
        errors.append("primary_source must be a complete web address")
    if "retrieved_at" in record and parse_time(record["retrieved_at"]) is None:
        errors.append("retrieved_at must be an ISO 8601 date")
    for field in ("issued_at", "modified_at"):
        if record.get(field) is not None and parse_time(record[field]) is None:
            errors.append(f"{field} must be an ISO 8601 date or null")

    issued, modified = parse_time(record.get("issued_at")), parse_time(record.get("modified_at"))
    if issued and modified and issued > modified:
        errors.append("modified_at lies before issued_at")

    coverage = record.get("temporal_coverage")
    if coverage is not None:
        if not isinstance(coverage, dict):
            errors.append("temporal_coverage must be an object")
        else:
            bounds = [coverage.get("from"), coverage.get("to")]
            if any(b is not None and parse_time(b) is None for b in bounds):
                errors.append("temporal_coverage needs ISO 8601 dates or null")
            elif all(b is not None for b in bounds) and parse_time(bounds[0]) > parse_time(bounds[1]):
                errors.append("temporal_coverage ends before it starts")

    provenance = record.get("provenance")
    warnings = []
    if "provenance" in record and not isinstance(provenance, dict):
        errors.append("provenance must be an object")
    elif isinstance(provenance, dict):
        if provenance.get("retrieval_method") not in RETRIEVAL_METHODS:
            errors.append("provenance.retrieval_method must be one of " + ", ".join(sorted(RETRIEVAL_METHODS)))
        for field in ("transformation_notes", "warnings"):
            if field in provenance and not (isinstance(provenance[field], list) and all(map(is_text, provenance[field]))):
                errors.append(f"provenance.{field} must be a list of texts")
        warnings = provenance.get("warnings") or []

    distributions = record.get("distributions", [])
    if not isinstance(distributions, list):
        errors.append("distributions must be a list")
    else:
        if "distributions" in record and not distributions and not warnings:
            errors.append("no distribution: name the missing access in provenance.warnings")
        for idx, distribution in enumerate(distributions):
            if not isinstance(distribution, dict):
                errors.append(f"distribution {idx} must be an object")
                continue
            for field in REQUIRED_DISTRIBUTION_FIELDS:
                if not distribution.get(field):
                    errors.append(f"distribution {idx} missing field: {field}")
            if distribution.get("url") and not is_url(distribution["url"]):
                errors.append(f"distribution {idx} url must be a complete web address")
            checksum = distribution.get("checksum_sha256")
            if checksum is not None and not (isinstance(checksum, str) and SHA256.fullmatch(checksum)):
                errors.append(f"distribution {idx} checksum_sha256 must have 64 hex characters")
            if distribution.get("modified_at") is not None and parse_time(distribution["modified_at"]) is None:
                errors.append(f"distribution {idx} modified_at must be an ISO 8601 date or null")

    return errors


def validate_records(payload):
    """Validate one record or a list, including duplicate identifiers across the list."""
    records = payload if isinstance(payload, list) else [payload]
    errors = [] if records else ["file contains no record"]
    seen = {}
    for idx, record in enumerate(records):
        if not isinstance(record, dict):
            errors.append(f"record {idx} must be an object")
            continue
        errors.extend(f"record {idx}: {error}" for error in validate_dataset(record))
        key = (str(record.get("catalog_source")), record.get("dataset_id"))
        if is_text(key[1]):
            if key in seen:
                errors.append(f"record {idx}: duplicate dataset_id of record {seen[key]}")
            seen.setdefault(key, idx)
    return records, errors


def main():
    parser = argparse.ArgumentParser(description="Validate canonical Austria Open Data dataset JSON.")
    parser.add_argument("json_file", type=Path)
    args = parser.parse_args()

    try:
        payload = json.loads(args.json_file.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"invalid JSON: {exc}", file=sys.stderr)
        return 2

    records, all_errors = validate_records(payload)
    if all_errors:
        for error in all_errors:
            print(error, file=sys.stderr)
        return 1

    print(f"valid: {len(records)} record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
