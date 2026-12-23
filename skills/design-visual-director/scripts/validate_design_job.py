#!/usr/bin/env python3
"""Deterministic Design & Visual job metadata preflight.

Not a renderer, rights audit, file-integrity verifier or evidence authenticator.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ACCOUNTS = {"personal": "Peter", "ngo": "Peter", "party": "SPÖ", "parliamentary": "SPÖ"}
SCOPES = set(ACCOUNTS) | {"neutral"}
CANVA_TYPES = {"canva_native", "image_to_design_experimental"}
TYPES = CANVA_TYPES | {"image_only", "print_pdf", "vector_native", "motion_storyboard"}
SIZES = {
    "feed_4_5": (1080, 1350),
    "square_1_1": (1080, 1080),
    "story_9_16": (1080, 1920),
    "reel_cover_9_16": (1080, 1920),
}
STATES = {"Entwurf", "Geprüft", "Freigabe erforderlich", "Final"}
BASE_FINAL = ("text_exact_checked", "dimensions_checked", "brand_checked", "safe_area_checked", "render_checked")


def mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def present_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def inspect(job: Any) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(job, dict):
        return {"pass": False, "errors": ["Job must be a JSON object"], "warnings": []}

    schema = str(job.get("schema_version", "1.0"))
    if schema not in {"1", "1.0", "2", "2.0"}:
        errors.append(f"Unsupported schema_version: {schema}")
    strict = schema in {"2", "2.0"}
    scope = job.get("project_scope")
    if scope not in SCOPES:
        errors.append("Unknown project_scope")

    out = mapping(job.get("output"))
    output_type = out.get("type")
    if output_type not in TYPES:
        errors.append("Unsupported output type; no HTML, iframe or fake Canva views")

    account = job.get("canva_account")
    account_needed = output_type in CANVA_TYPES
    if account_needed:
        if scope in ACCOUNTS and account != ACCOUNTS[scope]:
            errors.append("Canva account conflicts with project_scope")
        elif scope == "neutral" and not present_string(account):
            errors.append("Canva account required for neutral native Canva job")
        if account not in {"Peter", "SPÖ"}:
            errors.append("Native Canva output requires a verified Canva account name")
    elif account and scope in ACCOUNTS and account != ACCOUNTS[scope]:
        warnings.append("Canva account metadata is unused by non-Canva output and conflicts with project_scope")

    source_account = job.get("template_source_account")
    if source_account and output_type in CANVA_TYPES and source_account != account:
        errors.append("Cross-account template source is forbidden")

    fmt = out.get("format")
    if fmt in SIZES:
        expected = SIZES[fmt]
        if (out.get("width_px"), out.get("height_px")) != expected:
            errors.append(f"Format {fmt} requires {expected[0]} x {expected[1]} px")
    elif fmt is None:
        errors.append("output.format is required")
    elif not present_string(fmt):
        errors.append("output.format must be a nonempty string")

    width, height = out.get("width_px"), out.get("height_px")
    if type(width) is not int or type(height) is not int or width <= 0 or height <= 0:
        errors.append("Positive numeric width_px and height_px are required")
    elif width > 120000 or height > 120000:
        warnings.append("Extremely large pixel dimensions: verify actual export and supported renderer")

    assets = mapping(job.get("assets"))
    logo = mapping(assets.get("logo"))
    person = mapping(assets.get("person"))
    if logo and logo.get("origin") != "approved_original":
        errors.append("Logo must be an approved original")
    if person.get("real_person") and person.get("ai_replaced"):
        errors.append("Unapproved replacement of a real person is forbidden")
    if job.get("branding_mode") == "none" and logo:
        errors.append("Branding mode none conflicts with a logo asset")

    release = mapping(job.get("release"))
    state = release.get("status")
    if state not in STATES:
        errors.append("Unknown release status")
    if release.get("automatic_publication") is True:
        errors.append("Automatic publication is forbidden")

    qa = mapping(job.get("qa"))
    content = mapping(job.get("content"))
    checks = mapping(mapping(job.get("qa_evidence")).get("checks"))
    required = list(BASE_FINAL)
    if person.get("real_person"):
        required.append("person_identity_checked")
    if content.get("factual_claims"):
        required.append("sources_checked")
    if output_type == "image_to_design_experimental":
        required.append("editable_layers_checked")
    elif strict and output_type == "canva_native":
        required.append("editable_layers_checked")
    if strict and output_type == "print_pdf":
        required.extend(("printer_spec_checked", "pdf_preflight_checked"))

    if state == "Final":
        if release.get("human_approved") is not True:
            errors.append("Final requires recorded human approval")
        if strict and not present_string(release.get("approval_reference")):
            errors.append("Strict Final requires a human approval_reference")
        if strict and not present_string(out.get("artifact_ref")):
            errors.append("Strict Final requires a real output.artifact_ref")
        for flag in required:
            if flag == "sources_checked" and not content.get("source_refs"):
                errors.append("Final factual content requires sources and source check")
            if qa.get(flag) is not True:
                if flag == "person_identity_checked":
                    errors.append("Final real-person design requires identity comparison")
                elif flag == "sources_checked":
                    errors.append("Final factual content requires sources and source check")
                elif flag == "editable_layers_checked":
                    errors.append("Converted or native Canva design needs verified editable layers")
                else:
                    errors.append(f"Final requires qa.{flag}=true")
            if strict:
                evidence = mapping(checks.get(flag))
                if (
                    evidence.get("result") != "PASS"
                    or not present_string(evidence.get("method"))
                    or not any(present_string(evidence.get(k)) for k in ("artifact_ref", "source_ref", "record_ref"))
                ):
                    errors.append(f"Strict Final requires evidence for {flag}")
        if not strict:
            warnings.append("Legacy Final has no mandatory evidence record; metadata booleans do not prove checks ran")
    else:
        if not qa:
            warnings.append("QA not recorded; a draft must not be published")
        if output_type == "image_to_design_experimental":
            warnings.append("Converted image needs individual layer inspection")
    if not job.get("campaign_id"):
        warnings.append("No campaign_id")

    return {"pass": not errors, "errors": list(dict.fromkeys(errors)), "warnings": warnings,
            "strict": strict, "required_checks": required if state == "Final" else []}


def main() -> int:
    p = argparse.ArgumentParser(description="Validate Design & Visual job metadata")
    p.add_argument("job", type=Path)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        job = json.loads(args.job.read_text(encoding="utf-8"))
        result = inspect(job)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        result = {"pass": False, "errors": [f"Cannot read job: {exc}"], "warnings": []}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["pass"] else "FAIL")
        for kind in ("errors", "warnings"):
            for message in result[kind]:
                print(f"{kind}: {message}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
