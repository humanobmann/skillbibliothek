#!/usr/bin/env python3
"""Prüft fertige Social-Media-Texte vor der Freigabe. Liest nur, veröffentlicht nichts.

Eingabe: JSON-Liste oder {"posts": [...]}. Je Beitrag: id, platform, role, account_role, text.
Optional: title, facts [{claim, status, source}], hashtag_research {date, basis}.
Mit --previous gelten bereits freigegebene, unveränderte Beiträge als erledigt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

# Technische Obergrenzen der Plattformen, keine Ideallängen.
MAX_TEXT = {"facebook": 63206, "instagram": 2200, "linkedin": 3000, "youtube": 5000, "tiktok": None}
MAX_TITLE = {"youtube": 100}
MAX_HASHTAGS = {"instagram": 5}
ROLES = {"PRIVAT", "POLITIK_PRIVAT", "SPO_OFFIZIELL", "LAIMER_BUERO", "VEREIN"}
STATUSES = {"geprüft", "keine prüfbaren Aussagen", "Prüfung empfohlen", "Unsicherheit sichtbar formuliert"}
HASHTAG = re.compile(r"(?<![\w&/])#(\w*[^\W\d]\w*)")
BAIT = re.compile(
    r"\b(?:lik(?:e|t)|teil(?:e|t|en)|kommentier(?:e|t|en)|markier(?:e|t|en)|folg(?:e|t)|abonnier(?:e|t))\b[^.!?\n]{0,40}"
    r"\b(?:wenn (?:du|ihr|sie)|falls (?:du|ihr))\b|\bfollow\s*(?:4|for|gegen)\s*follow\b|\btag (?:a|your) friend\b"
    r"|\bmarkier(?:e|t)?\s+(?:\w+\s+){0,2}(?:freund|person|leute|jemand)", re.I)
REACH = re.compile(
    r"\b(?:garantiert\w*|sicher\w*)\s+(?:\w+\s+){0,2}(?:reichweite|viral\w*|follower|likes)\b"
    r"|\b(?:reichweite|follower|likes)\s+(?:\w+\s+){0,2}garantiert\b", re.I)
GENERIC = {"viral", "fyp", "foryou", "instagood", "follow4follow", "like4like", "explorepage"}


def digest(post: dict) -> str:
    text = json.dumps({key: value for key, value in post.items() if key != "result"}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def text_field(post: dict, name: str) -> str:
    value = post.get(name)
    return value.strip() if isinstance(value, str) else ""


def check_facts(post: dict) -> tuple[list[str], list[str]]:
    stops, notes = [], []
    facts = post.get("facts")
    if facts is None:
        return [], ["Faktenstatus fehlt."]
    if not isinstance(facts, list):
        return ["facts muss eine Liste sein."], []
    for number, fact in enumerate(facts, 1):
        status = fact.get("status") if isinstance(fact, dict) else None
        if status not in STATUSES:
            stops.append(f"Aussage {number}: unbekannter Faktenstatus.")
        elif status == "geprüft" and not text_field(fact, "source"):
            stops.append(f"Aussage {number}: „geprüft“ ohne Quelle.")
        elif status == "Prüfung empfohlen":
            notes.append(f"Aussage {number}: noch zu prüfen.")
    return stops, notes


def check_post(post: dict) -> dict:
    stops: list[str] = []
    notes: list[str] = []
    platform = text_field(post, "platform").lower()
    text, title = text_field(post, "text"), text_field(post, "title")
    role, account = text_field(post, "role"), text_field(post, "account_role")
    if platform not in MAX_TEXT:
        stops.append("Plattform fehlt oder ist unbekannt.")
    if not text:
        stops.append("Text fehlt.")
    if role not in ROLES:
        stops.append("Rolle fehlt oder ist unbekannt: " + ", ".join(sorted(ROLES)))
    elif not account:
        notes.append("Rolle des Zielkontos ist nicht angegeben.")
    elif account != role:
        stops.append(f"Rolle {role} passt nicht zum Konto {account}.")

    limit = MAX_TEXT.get(platform)
    if limit and len(text) > limit:
        stops.append(f"Text hat {len(text)} Zeichen, möglich sind {limit}.")
    if platform in MAX_TITLE:
        if not title:
            notes.append("Titel fehlt.")
        elif len(title) > MAX_TITLE[platform]:
            stops.append(f"Titel hat {len(title)} Zeichen, möglich sind {MAX_TITLE[platform]}.")

    tags = [tag.lower() for tag in HASHTAG.findall(text)]
    if len(tags) > MAX_HASHTAGS.get(platform, len(tags)):
        stops.append(f"{len(tags)} Hashtags, möglich sind {MAX_HASHTAGS[platform]}.")
    if len(set(tags)) < len(tags):
        notes.append("Hashtag doppelt.")
    if GENERIC & set(tags):
        notes.append("Allgemeine Reichweiten-Hashtags ohne Themenbezug.")
    research = post.get("hashtag_research")
    if platform == "instagram" and tags and not (isinstance(research, dict) and research.get("date") and research.get("basis")):
        notes.append("Hashtag-Recherche mit Datum und Suchbasis fehlt.")

    if BAIT.search(text) or BAIT.search(title):
        stops.append("Aufforderung zur Interaktion ohne Inhalt (Engagement-Bait).")
    if REACH.search(text) or REACH.search(title):
        stops.append("Reichweite oder Wirkung wird garantiert.")
    fact_stops, fact_notes = check_facts(post)
    stops += fact_stops
    notes += fact_notes
    return {"id": post.get("id"), "status": "STOP" if stops else ("CHECK" if notes else "READY"),
            "characters": len(text), "words": len(text.split()), "hashtags": len(tags),
            "stops": stops, "notes": notes, "sha256": digest(post)}


def check_all(posts: object, previous: list[dict] | None = None) -> list[dict]:
    if isinstance(posts, dict):
        posts = posts.get("posts")
    if not isinstance(posts, list) or not posts or not all(isinstance(post, dict) for post in posts):
        raise ValueError("Erwartet wird eine nicht leere Liste von Beiträgen")
    ids = [post.get("id") for post in posts]
    if any(not isinstance(ident, str) or not ident.strip() for ident in ids) or len(set(ids)) != len(ids):
        raise ValueError("Jeder Beitrag braucht eine eigene id")
    done = {item["sha256"]: item for item in previous or [] if item.get("status") == "READY"}
    return [dict(done[digest(post)], resumed=True) if digest(post) in done else check_post(post) for post in posts]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("posts", type=Path)
    parser.add_argument("--previous", type=Path, help="Ergebnis eines früheren Laufs")
    args = parser.parse_args()
    try:
        previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous else None
        result = check_all(json.loads(args.posts.read_text(encoding="utf-8-sig")), previous)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if any(item["status"] == "STOP" for item in result) else 0


if __name__ == "__main__":
    sys.exit(main())
