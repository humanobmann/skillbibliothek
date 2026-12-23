#!/usr/bin/env python3
"""Check a handoff file offline before it is passed on or continued.

Reads one Markdown file and, with --root, the files it names. Writes nothing.
Exit codes: 0 READY, 1 INCOMPLETE or BLOCKED, 2 unreadable input.
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

MAX_BYTES = 1024 * 1024
CONTEXTS = ("PRIVAT", "BUCH", "VEREIN", "SPO", "PARLAMENT", "SOFTWARE")
SECTIONS = {
    "goal": ("ziel",),
    "source": ("source of truth", "maßgebliche quelle"),
    "state": ("aktueller stand", "stand"),
    "done": ("erledigt",),
    "decisions": ("entscheidungen", "entscheidung"),
    "open": ("offene arbeit", "offene punkte", "offen"),
    "risks": ("risiken", "blocker"),
    "limits": ("berechtigungsgrenze", "berechtigungsgrenzen", "berechtigungen"),
    "next": ("nächste aktion", "nächster schritt"),
    "finished": ("definition of done", "fertig wenn"),
}
SECRETS = (
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    r"\b(?:sk|nvapi|xox[abposr]|glpat)-[A-Za-z0-9_-]{16,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}",
    r"://[^/\s:@]+:[^/\s@]+@",
    r"(?i)\b(?:passwort|password|kennwort|api[-_ ]?key|secret|token)\b\s*[:=]\s*[\"'`]?(?=\S*\d)[^\s\"'`<\[{(]{8,}",
)
PLACEHOLDER = re.compile(r"\{\{.*?\}\}|\bTODO\b|\bTBD\b|<[a-zäöü][^<>\n]*>")
EVIDENCE = re.compile(r"https?://\S+|`[^`\n]+`|\b[0-9a-f]{7,64}\b|(?i:\bbeleg:\s*\S+)")
NOTHING = re.compile(r"(?i)^[-*\s]*(?:keine?|nichts|entfällt)\b.{0,80}$")
PATH = re.compile(r"`([^`\s]+)`(?:\s*\(?sha256:?\s*([0-9a-fA-F]{64})\)?)?")


def sections(text: str) -> dict[str, str]:
    """Map known headings to their text; numbering and additions are allowed."""
    found: dict[str, list[str]] = {}
    current: str | None = None
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        heading = None if fenced else re.match(r"#{1,6}\s+(?:\d+[.)]\s*)?(.+?)\s*#*$", line)
        if heading:
            title = heading.group(1).lower()
            key = next((k for k, names in SECTIONS.items()
                        if any(re.match(re.escape(n) + r"(?!\w)", title) for n in names)), None)
            if key or not line.startswith("###"):
                current = key
            if key:
                found.setdefault(key, [])
                continue
        if current:
            found[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in found.items()}


def items(body: str) -> list[str]:
    """Top-level list entries including their indented continuation lines."""
    result: list[str] = []
    for line in body.splitlines():
        if re.match(r"(?:[-*+]|\d+[.)])\s+", line):
            result.append(line)
        elif result and line.strip():
            result[-1] += "\n" + line
        elif line.strip():
            result.append(line)
    return result


def check_files(body: str, root: Path) -> list[str]:
    """Compare named evidence files with the current state of the folder."""
    problems = []
    base = root.resolve()
    for name, digest in PATH.findall(body):
        looks_like_file = "/" in name or re.search(r"\.[A-Za-z0-9]{1,8}$", name)
        if "://" in name or not looks_like_file:
            continue
        clean = PurePosixPath(name.replace("\\", "/"))
        target = (base / clean).resolve()
        if clean.is_absolute() or not target.is_relative_to(base):
            problems.append(f"Beleg liegt außerhalb des Ordners: {name}")
        elif not target.exists():
            problems.append(f"Beleg fehlt jetzt: {name}")
        elif digest:
            if not target.is_file():
                problems.append(f"Beleg ist keine Datei: {name}")
                continue
            with target.open("rb") as handle:
                actual = hashlib.file_digest(handle, "sha256").hexdigest()
            if actual != digest.lower():
                problems.append(f"Beleg wurde seit der Übergabe geändert: {name}")
    return problems


def check(text: str, *, today: date, context: str | None = None,
          max_age: int = 7, root: Path | None = None) -> dict[str, object]:
    blocked: list[str] = []
    missing: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        if any(re.search(pattern, line) for pattern in SECRETS):
            # Never repeat the value itself.
            blocked.append(f"Zeile {number} sieht nach einem Zugangsgeheimnis aus.")
    declared = re.findall(r"(?mi)^[-*\s]*\**kontext\**\s*:\**\s*(.+)$", text)
    named = {c for entry in declared for c in CONTEXTS
             if re.search(rf"\b{c}\b", entry.upper().replace("SPÖ", "SPO"))}
    if context and len(named) != 1:
        missing.append("Genau ein Kontext muss genannt sein: " + ", ".join(CONTEXTS) + ".")
    elif context and named != {context}:
        blocked.append(f"Übergabe gehört zu {named.pop()}, nicht zu {context}.")
    found = sections(text)
    for key, names in SECTIONS.items():
        if not found.get(key):
            missing.append(f"Abschnitt fehlt oder ist leer: {names[0]}.")
        elif PLACEHOLDER.search(re.sub(r"`[^`\n]*`", "", found[key])):
            missing.append(f"Platzhalter im Abschnitt: {names[0]}.")
    for entry in items(found.get("done", "")):
        if not EVIDENCE.search(entry) and not NOTHING.match(entry):
            missing.append(f"Erledigt ohne Beleg: {entry.strip()[:80]}")
    stamps = re.findall(r"(?mi)^[-*\s]*\**stand\**\s*:\**\s*(\d{4}-\d{2}-\d{2})", text)
    try:
        age = (today - date.fromisoformat(stamps[0])).days if stamps else None
    except ValueError:
        age = None
    if age is None:
        missing.append("Datum fehlt: Zeile „Stand: JJJJ-MM-TT“.")
    elif age < 0:
        missing.append("Das Datum liegt in der Zukunft.")
    elif age > max_age:
        missing.append(f"Übergabe ist {age} Tage alt; Stand vor der Fortsetzung neu lesen.")
    if root is not None:
        missing.extend(check_files(found.get("done", "") + "\n" + found.get("source", ""), root))
    verdict = "BLOCKED" if blocked else "INCOMPLETE" if missing else "READY"
    return {"verdict": verdict, "blocked": blocked, "missing": missing,
            "note": "Prüft Form und genannte Dateien, nicht die Wahrheit der Aussagen. "
                    "READY erlaubt keine externe Aktion."}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prüft eine Übergabe offline.")
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--context", choices=CONTEXTS, help="Kontext der Fortsetzung")
    parser.add_argument("--root", type=Path, help="Ordner, in dem genannte Dateien liegen")
    parser.add_argument("--max-age", type=int, default=7, help="Tage, ab denen neu gelesen werden muss")
    args = parser.parse_args(argv)
    try:
        if not args.handoff.is_file() or args.handoff.stat().st_size > MAX_BYTES:
            raise ValueError("Datei fehlt oder ist größer als 1 MiB.")
        if args.root is not None and not args.root.is_dir():
            raise ValueError("Der Ordner für --root fehlt.")
        text = args.handoff.read_text(encoding="utf-8-sig")
        result = check(text, today=date.today(), context=args.context,
                       max_age=args.max_age, root=args.root)
    except (OSError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "READY" else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
