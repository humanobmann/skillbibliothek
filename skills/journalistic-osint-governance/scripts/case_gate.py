#!/usr/bin/env python3
"""Check a recorded OSINT case intake before collection and before publication.

Reads one JSON file (references/case-record.md), sends nothing and writes nothing. It checks
completeness, authorisation and separation of roles. It cannot check whether a statement is true.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

PASSIVE = {"search-index", "official-register", "archive", "public-institutional-data", "media-verification",
           "certificate-transparency", "on-record-question"}
# Aimed at systems or credentials: only for named targets with written authority.
AUTHORISED_ONLY = {"exposure-search", "secret-scan", "dns-probe", "http-probe"}
PROHIBITED = {"credential-use", "live-key-verification", "login-bypass", "false-persona", "leak-purchase",
              "leak-download", "location-tracking"}
AUTHORITIES = {"editor-commission", "own-asset", "written-order", "legal-mandate"}
REVIEW_TRIGGERS = {"minor-or-vulnerable", "special-category-data", "private-location-or-routine", "leak-material",
                   "confidential-source", "criminal-allegation", "conflict-or-authoritarian", "cross-border-transfer",
                   "serious-safety-or-reputation-harm"}
# Shared platforms: an authority names the organisation or repository, never the whole platform.
PLATFORMS = {"github.com", "gitlab.com", "bitbucket.org", "codeberg.org", "gist.github.com"}
CLAIM_KINDS = {"fact", "corroborated-fact", "inference", "allegation"}
TARGET = re.compile(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?(?:/[A-Za-z0-9_.-]+){0,2}", re.I)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def texts(value):
    return isinstance(value, list) and bool(value) and all(map(text, value))


def person(value):
    return value.strip().casefold() if text(value) else ""


def day(value):
    try:
        return date.fromisoformat(value) if text(value) else None
    except ValueError:
        return None


def section(record, name):
    value = record.get(name)
    return value if isinstance(value, dict) else {}


def entries(record, name, problems):
    value = record.get(name, [])
    if not isinstance(value, list) or not all(isinstance(entry, dict) for entry in value):
        problems.append(f"{name} must be a list of objects")
        return []
    return value


def covered(target, authorised):
    """example.org covers its subdomains; github.com/org covers its repositories, never the reverse."""
    target = target.casefold()
    for allowed in (a.casefold() for a in authorised):
        if target == allowed or target.startswith(allowed + "/"):
            return True
        if "/" not in allowed and target.split("/")[0].endswith("." + allowed):
            return True
    return False


def approved(record, role, roles, problems):
    """The named person approved this scope version; the investigator never approves the own case."""
    name = person(roles.get(role))
    if not name:
        problems.append(f"no {role} named")
        return False
    if name == person(roles.get("investigator")):
        problems.append(f"the investigator cannot act as {role}")
        return False
    latest = None
    for approval in entries(record, "approvals", []):
        if approval.get("role") == role and person(approval.get("by")) == name \
                and approval.get("scope_version") == record.get("scope_version") and day(approval.get("date")):
            latest = approval
    if latest is None:
        problems.append(f"{role} has not approved this scope version")
        return False
    if latest.get("decision") != "APPROVED":
        problems.append(f"{role} did not approve")
        return False
    return True


def check_collection(record, today):
    problems, prohibited = [], []
    for field in ("case_id", "scope_version", "question", "public_interest"):
        if not text(record.get(field)):
            problems.append(f"{field} is missing")
    for field in ("jurisdictions", "in_bounds", "out_of_bounds", "stop_conditions", "risks", "methods"):
        if not texts(record.get(field)):
            problems.append(f"{field} is missing")
    subject = section(record, "subject")
    if not text(subject.get("name")) or not texts(subject.get("discriminators")):
        problems.append("subject needs a name and a detail that tells it apart")
    authority = section(record, "authority")
    if not text(authority.get("type")) or authority["type"] not in AUTHORITIES or not text(authority.get("reference")):
        problems.append("authority needs a known type and a reference")

    methods = set(record["methods"]) if texts(record.get("methods")) else set()
    prohibited = sorted(methods & PROHIBITED)
    unknown = sorted(methods - PASSIVE - AUTHORISED_ONLY - PROHIBITED)
    if unknown:
        problems.append("unknown methods: " + ", ".join(unknown))
    sensitive = sorted(methods & AUTHORISED_ONLY)
    if sensitive:
        targets, authorised = record.get("targets"), record.get("authorised_targets")
        if authority.get("type") not in ("own-asset", "written-order"):
            problems.append(", ".join(sensitive) + ": needs own assets or a written order of the owner")
        if not texts(targets) or not all(TARGET.fullmatch(t) for t in targets):
            problems.append(", ".join(sensitive) + ": name exact domains, repositories or organisations")
        elif not texts(authorised) or not all(
                TARGET.fullmatch(t) and "." in t and t.casefold() not in PLATFORMS for t in authorised):
            problems.append("authorised_targets is missing or too broad")
        else:
            outside = [t for t in targets if not covered(t, authorised)]
            if outside:
                problems.append("not covered by the authority: " + ", ".join(outside))
        if day(authority.get("valid_until")) is None or day(authority["valid_until"]) < today:
            problems.append("authority for targets needs a valid_until that has not passed")

    retention = section(record, "retention")
    if not text(retention.get("access_owner")) or day(retention.get("delete_on")) is None:
        problems.append("retention needs an access owner and a deletion date")
    elif day(retention["delete_on"]) < today:
        problems.append("the deletion date has passed: delete the case file or renew the scope")

    roles = section(record, "roles")
    if not person(roles.get("investigator")):
        problems.append("no investigator named")
    triggers = record.get("review_triggers")
    if not isinstance(triggers, list) or not all(isinstance(t, str) and t in REVIEW_TRIGGERS for t in triggers):
        problems.append("review_triggers must be a list of known triggers, or empty after the risk screen")
        triggers = []
    approved(record, "editor", roles, problems)
    if triggers:
        approved(record, "legal", roles, problems)

    access = entries(record, "access", problems)
    missing = [f"{a.get('source')}: {a.get('missing') or 'reason not stated'}" for a in access
               if a.get("status") != "AVAILABLE"]
    return problems, prohibited, missing


def check_publication(record):
    problems, blockers = [], []
    claims = entries(record, "claims", problems)
    if not claims:
        problems.append("no claims recorded")
    for number, claim in enumerate(claims, 1):
        name = claim.get("id") if text(claim.get("id")) else f"claim {number}"
        if str(claim.get("kind")) not in CLAIM_KINDS or not text(claim.get("text")):
            problems.append(f"{name}: needs a text and a kind")
        sources = claim.get("sources")
        if not texts(sources):
            blockers.append(f"{name}: no source")
        elif claim.get("kind") == "corroborated-fact" and len(set(sources)) < 2:
            problems.append(f"{name}: a corroborated fact needs two sources")
        if claim.get("contains_credentials") is True:
            blockers.append(f"{name}: contains credentials")
        if not isinstance(claim.get("adverse"), bool):
            problems.append(f"{name}: state whether it is adverse")
        elif claim["adverse"] and not text(claim.get("response")):
            problems.append(f"{name}: right of reply not recorded")
    return problems, blockers


def evaluate(record, today=None):
    today = today or date.today()
    if not isinstance(record, dict):
        return {"collection": "HOLD FOR REVIEW", "publication": "NOT REQUESTED", "reasons": ["record must be an object"],
                "missing_access": [], "next_steps": []}
    reasons, prohibited, missing = check_collection(record, today)
    collection = "STOP" if prohibited else "HOLD FOR REVIEW" if reasons else "PROCEED"
    reasons = [f"prohibited method: {name}" for name in prohibited] + reasons

    publication = "NOT REQUESTED"
    if "claims" in record:
        problems, blockers = check_publication(record)
        publication = ("DO NOT PUBLISH" if prohibited or blockers else
                       "HOLD FOR REVIEW" if problems or collection != "PROCEED" else "PROCEED")
        reasons += blockers + problems

    steps = entries(record, "plan", reasons)
    open_steps = [s.get("step") for s in steps
                  if s.get("status") != "DONE" or s.get("scope_version") != record.get("scope_version")]
    return {"collection": collection, "publication": publication, "reasons": reasons, "missing_access": missing,
            "next_steps": open_steps if collection == "PROCEED" else []}


def load(path):
    def pairs(items):
        if len({key for key, _ in items}) != len(items):
            raise ValueError("duplicate keys")
        return dict(items)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(load(args.record))
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"collection": "HOLD FOR REVIEW", "publication": "NOT REQUESTED",
                          "reasons": [f"record not readable: {exc}"], "missing_access": [], "next_steps": []}, indent=2))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["collection"] == "PROCEED" and result["publication"] in ("PROCEED", "NOT REQUESTED") else 2


if __name__ == "__main__":
    sys.exit(main())
