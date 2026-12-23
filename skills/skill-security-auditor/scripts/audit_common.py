"""Gemeinsame Bausteine der beiden Scanner: Dateiauswahl, Lesen, Verdikt und Ausgabe.

Grundsatz: Was nicht geprüft werden konnte, ist ein Befund und nie ein stilles Bestehen.
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

MAX_BYTES = 5_000_000
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM")
# Übliche Metadaten eines Plugins; alles andere mit Punkt am Anfang wird gemeldet.
EXPECTED_HIDDEN = {".codex-plugin", ".claude-plugin", ".app.json", ".mcp.json", ".gitignore", ".gitattributes",
                   ".editorconfig"}
MEDIA_MAGIC = {
    ".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"), ".webp": (b"RIFF",), ".ico": (b"\x00\x00\x01\x00",),
    ".pdf": (b"%PDF-",), ".woff": (b"wOFF",), ".woff2": (b"wOF2",),
}


def finding(severity: str, path: str, message: str, line: Optional[int] = None) -> Dict[str, Any]:
    item: Dict[str, Any] = {"severity": severity, "file": path, "message": message}
    if line is not None:
        item["line"] = line
    return item


def redact(text: str) -> str:
    """Kürzt mögliche Zugangsdaten, damit der Bericht selbst nichts preisgibt."""
    return re.sub(r"[A-Za-z0-9_\-+/=]{16,}", "[geschwärzt]", text)


def read_text(path: str) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
    """Liest UTF-8 streng. Rückgabe: (Text, None) oder (None, Befund)."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    except OSError as exc:
        return None, finding("CRITICAL", path, f"Zero-Trust: Konnte Datei nicht lesen: {exc.__class__.__name__}")
    if len(raw) > MAX_BYTES:
        return None, finding("HIGH", path, f"Zero-Trust: Datei größer als {MAX_BYTES} Byte, nicht geprüft")
    suffix = os.path.splitext(path)[1].lower()
    if suffix in MEDIA_MAGIC:
        if raw.startswith(MEDIA_MAGIC[suffix]):
            return None, None
        return None, finding("HIGH", path, f"Inhalt passt nicht zur Endung {suffix}")
    if b"\x00" in raw:
        return None, finding("CRITICAL", path, "Zero-Trust: Binärdatei kann nicht statisch geprüft werden")
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, finding("CRITICAL", path, "Zero-Trust: Datei ist kein gültiges UTF-8")


def collect(target: str) -> Tuple[List[str], List[Dict[str, Any]]]:
    """Alle regulären Dateien unter target; Links und versteckte Einträge werden gemeldet."""
    if os.path.islink(target):
        return [], [finding("CRITICAL", target, "Ziel ist eine Verknüpfung und wird nicht verfolgt")]
    if os.path.isfile(target):
        return [target], []
    if not os.path.isdir(target):
        return [], [finding("CRITICAL", target, f"Pfad existiert nicht: {target}")]
    files: List[str] = []
    findings: List[Dict[str, Any]] = []

    def unreadable(error: OSError) -> None:
        findings.append(finding("CRITICAL", str(error.filename), "Zero-Trust: Ordner nicht lesbar"))

    for root, folders, names in os.walk(target, onerror=unreadable):
        folders.sort()
        for name in list(folders) + sorted(names):
            path = os.path.join(root, name)
            if os.path.islink(path):
                findings.append(finding("HIGH", path, "Verknüpfung, kann aus dem Skill hinausführen"))
                if name in folders:
                    folders.remove(name)
                continue
            if name == ".git":
                findings.append(finding("MEDIUM", path, "Git-Ordner enthalten, Inhalt nicht geprüft"))
                if name in folders:
                    folders.remove(name)
                continue
            if name.startswith(".") and name not in EXPECTED_HIDDEN:
                findings.append(finding("MEDIUM", path, "Unerwartete versteckte Datei oder versteckter Ordner"))
            if name not in folders:
                files.append(path)
    if not files:
        findings.append(finding("CRITICAL", target, "Kein prüfbarer Inhalt gefunden, Scan ist unvollständig"))
    return files, findings


def report(target: str, files_scanned: int, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    counts = {level: sum(1 for f in findings if f["severity"] == level) for level in SEVERITIES}
    verdict = "FAIL" if counts["CRITICAL"] or counts["HIGH"] else "WARN" if counts["MEDIUM"] else "PASS"
    return {"target": target, "files_scanned": files_scanned, "verdict": verdict,
            "summary": {**counts, "TOTAL": len(findings)}, "findings": findings}


def run(description: str, title: str, scan) -> None:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--path", required=True, help="Pfad zur Datei oder zum Skill-Verzeichnis")
    parser.add_argument("--strict", action="store_true", help="Behandelt WARN als FAIL")
    parser.add_argument("--json", action="store_true", help="JSON-Ausgabe")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    result = scan(args.path)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("=" * 65)
        print(f"{title}: {args.path}")
        print(f"Dateien gescannt: {result['files_scanned']}")
        print(f"Verdikt:          {result['verdict']}")
        print(f"Befunde:          {result['summary']}")
        print("=" * 65)
        for item in result["findings"]:
            place = item["file"] + (f":{item['line']}" if "line" in item else "")
            print(f"[{item['severity']:<8}] {place} - {item['message']}")
        print("-" * 65)
    sys.exit(1 if result["verdict"] == "FAIL" or (args.strict and result["verdict"] == "WARN") else 0)
