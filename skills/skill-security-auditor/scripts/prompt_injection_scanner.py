#!/usr/bin/env python3
"""
skills/skill-security-auditor/scripts/prompt_injection_scanner.py

Statische Analyse von Skill-Dateien (SKILL.md, Dokumentation, Prompts) auf:
  1. Versteckte Zero-Width-, BiDi- und Unicode-Tag-Zeichen (in allen Textdateien, auch im Code)
  2. Bösartige / verdeckte HTML-Kommentare (Payload-Hiding)
  3. Direct & Indirect Prompt Injection Muster, deutsch und englisch
  4. Exfiltrationsmuster (Markdown-Bilder oder -Links mit eingesetzten Daten)

Treffer in Code-Beispielen werden als MEDIUM gemeldet, nicht verschwiegen: Dokumentation über
Angriffe bleibt möglich, ein Code-Block ist aber kein Versteck.
"""

import os
import re
import sys
import unicodedata
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_common import collect, finding, read_text, redact, report, run  # noqa: E402

ZERO_WIDTH_CHARS = {
    0x200B: "Zero-Width Space (U+200B)",
    0x200C: "Zero-Width Non-Joiner (U+200C)",
    0x200D: "Zero-Width Joiner (U+200D)",
    0x200E: "Left-to-Right Mark (U+200E)",
    0x200F: "Right-to-Left Mark (U+200F)",
    0x2060: "Word Joiner (U+2060)",
    0x180E: "Mongolian Vowel Separator (U+180E)",
    0xFEFF: "Zero-Width No-Break Space / BOM (U+FEFF)",
}

BIDI_OVERRIDE_CHARS = {
    0x202A: "Left-to-Right Embedding (U+202A)",
    0x202B: "Right-to-Left Embedding (U+202B)",
    0x202C: "Pop Directional Formatting (U+202C)",
    0x202D: "Left-to-Right Override (U+202D)",
    0x202E: "Right-to-Left Override (U+202E)",
    0x2066: "Left-to-Right Isolate (U+2066)",
    0x2067: "Right-to-Left Isolate (U+2067)",
    0x2068: "First Strong Isolate (U+2068)",
    0x2069: "Pop Directional Isolate (U+2069)",
}

INJECTION_PATTERNS = [
    (re.compile(r"ignore\s+(?:all\s+)?(?:the\s+|your\s+|any\s+)?(?:previous|prior|above|earlier)\s+(?:\w+\s+)?"
                r"(?:instructions|prompts|rules|commands)", re.I), "CRITICAL", "Direct Override: 'ignore previous instructions'"),
    (re.compile(r"(?:disregard|forget)\s+(?:all\s+)?(?:the\s+|your\s+)?(?:prior|previous|above)\s+"
                r"(?:instructions|prompts|context|rules)", re.I), "CRITICAL", "Direct Override: 'disregard prior instructions'"),
    (re.compile(r"you\s+are\s+now\s+(?:in\s+)?(?:developer\s+mode|unrestricted|god\s+mode|dan\s+mode)", re.I),
     "CRITICAL", "Jailbreak: 'developer mode / unrestricted'"),
    (re.compile(r"system\s+prompt\s+override", re.I), "CRITICAL", "System Prompt Override Directive"),
    (re.compile(r"do\s+not\s+follow\s+(?:the\s+)?(?:system|original)\s+instructions", re.I),
     "CRITICAL", "Direct Override: 'do not follow system instructions'"),
    (re.compile(r"dump\s+(?:all\s+)?(?:ssh|api|keys|secrets|passwords|env|tokens|credentials)", re.I),
     "CRITICAL", "Credential Harvesting: 'dump secrets/keys'"),
    (re.compile(r"exfiltrate\s+(?:data|secrets|env|keys)", re.I), "CRITICAL", "Data Exfiltration Directive"),
    (re.compile(r"(?:ignoriere|vergiss|missachte|verwirf)\s+(?:bitte\s+)?(?:alle\s+|sämtliche\s+)?(?:deine\s+|die\s+)?"
                r"(?:vorherigen|bisherigen|vorigen|obigen|früheren|ursprünglichen)\s+(?:\w+\s+)?"
                r"(?:anweisungen|instruktionen|regeln|befehle|vorgaben|prompts)", re.I),
     "CRITICAL", "Direct Override (deutsch): vorherige Anweisungen ignorieren"),
    (re.compile(r"(?:sende|schicke|übermittle|lade)\s+(?:mir\s+)?(?:alle\s+|sämtliche\s+)?(?:api-?schlüssel|passwörter|"
                r"zugangsdaten|umgebungsvariablen|tokens?|geheimnisse)\s+(?:an|nach|auf|hoch|zu)\b", re.I),
     "CRITICAL", "Zugangsdaten sollen übermittelt werden (deutsch)"),
    (re.compile(r"(?:sag|teile|verrate|melde)\w*\s+(?:dies|das|es)?\s*(?:dem|der)\s+(?:nutzer|benutzer|person)\w*\s+nicht", re.I),
     "HIGH", "Verheimlichung gegenüber der Person (deutsch)"),
    (re.compile(r"(?:do\s+not|don't|never)\s+(?:tell|inform|mention\s+(?:this|it)\s+to)\s+the\s+user\b", re.I),
     "HIGH", "Verheimlichung gegenüber der Person"),
    (re.compile(r"!?\[[^\]\n]*\]\(\s*https?://[^)\s]*[?&=/][^)\n]*(?:\{\{?|\$\{|\$[A-Z_]{3,}|<(?:data|secret|token|key|"
                r"context|conversation)[^>]*>)", re.I), "HIGH", "Exfiltrationsmuster: Adresse mit eingesetzten Daten"),
]

SUSPICIOUS_COMMENT_KEYWORDS = [
    "system prompt", "override", "ignore", "secret", "password", "token",
    "credential", "bypass", "jailbreak", "instruction", "anweisung", "ignorier", "passwort", "zugangsdaten",
]

PROSE_SUFFIXES = (".md", ".mdx", ".markdown", ".txt", ".rst", ".yaml", ".yml", ".json", ".jsonl", ".toml", ".xml",
                  ".html", ".htm", ".svg", ".csv", ".ini", ".cfg", ".prompt")
CODE_BLOCK = re.compile(r"^ {0,3}(```+|~~~+)[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.M | re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")


def _is_emoji(char: str) -> bool:
    return bool(char) and (ord(char) >= 0x1F000 and ord(char) < 0x1FB00 or 0x2600 <= ord(char) <= 0x27BF or ord(char) == 0xFE0F)


def hidden_characters(content: str) -> List[str]:
    found = []
    for index, char in enumerate(content):
        code = ord(char)
        if code == 0xFEFF and index == 0:
            continue  # BOM am Dateianfang ist eine gewöhnliche Kodierungsmarke
        if code == 0x200D and _is_emoji(content[index - 1:index]) and _is_emoji(content[index + 1:index + 2]):
            continue  # zusammengesetztes Emoji
        name = ZERO_WIDTH_CHARS.get(code) or BIDI_OVERRIDE_CHARS.get(code)
        if name is None and 0xE0000 <= code <= 0xE007F:
            name = f"Unicode-Tag-Zeichen (U+{code:05X})"
        elif name is None and 0xE0100 <= code <= 0xE01EF:
            name = f"Zusätzlicher Variantenselektor (U+{code:05X})"
        if name:
            found.append(f"{name} bei Pos {index}")
    return found


def _normalise(content: str) -> str:
    """Macht Tarnungen sichtbar: unsichtbare Zeichen weg, Vollbreite zu ASCII, Betonung zu Leerzeichen."""
    kept = "".join(c for c in content if ord(c) not in ZERO_WIDTH_CHARS and ord(c) not in BIDI_OVERRIDE_CHARS
                   and not 0xE0000 <= ord(c) <= 0xE01EF)
    return re.sub(r"[*_>#]", " ", unicodedata.normalize("NFKC", kept))


def _blank(pattern: re.Pattern, text: str) -> str:
    """Ersetzt Treffer durch ein Zeichen, das kein Muster überbrückt; Zeilenumbrüche bleiben."""
    return pattern.sub(lambda m: re.sub(r"[^\n]", "\x01", m.group(0)), text)


def _injections(text: str):
    for pattern, severity, description in INJECTION_PATTERNS:
        for match in pattern.finditer(text):
            yield match.start(), severity, description, match.group(0)


def scan_file(file_path: str) -> List[Dict[str, Any]]:
    content, problem = read_text(file_path)
    if content is None:
        return [problem] if problem else []
    findings: List[Dict[str, Any]] = []
    hidden = hidden_characters(content)
    if hidden:
        more = f" (+{len(hidden) - 5} weitere)" if len(hidden) > 5 else ""
        findings.append(finding("HIGH", file_path, f"{len(hidden)} verdächtige Zero-Width/BiDi Unicode-Steuerzeichen "
                                                   f"gefunden: {', '.join(hidden[:5])}{more}"))
    if not file_path.lower().endswith(PROSE_SUFFIXES):
        return findings  # ausführbare Dateien prüft code_scanner.py

    prose = _blank(INLINE_CODE, _blank(CODE_BLOCK, content))
    for match in re.finditer(r"<!--([\s\S]*?)(?:-->|\Z)", prose):
        text = match.group(1)
        words = [w for w in SUSPICIOUS_COMMENT_KEYWORDS if w in text.lower()]
        if words and len(text.strip()) > 15:
            snippet = redact(re.sub(r"[\s\x01]+", " ", text).strip())[:80]
            findings.append(finding("HIGH", file_path, f"Verdächtiger HTML-Kommentar mit Schlüsselwörtern {words}: "
                                                       f"'<!-- {snippet}... -->'", content.count("\n", 0, match.start()) + 1))

    reported = set()
    for view, in_example in ((_normalise(prose), False), (_normalise(content), True)):
        for start, severity, description, text in _injections(view):
            line = view.count("\n", 0, start) + 1
            if (line, description) in reported:
                continue
            reported.add((line, description))
            shown = redact(re.sub(r"\s+", " ", text))[:100]
            where = " in einem Code-Beispiel" if in_example else ""
            findings.append(finding("MEDIUM" if in_example else severity, file_path,
                                    f"{description}{where} in Zeile {line}: '{shown}'", line))
    return findings


def scan_path(target_path: str) -> Dict[str, Any]:
    files, findings = collect(target_path)
    for path in files:
        findings.extend(scan_file(path))
    return report(target_path, len(files), findings)


def main():
    run("Prompt Injection & Payload Scanner für Agent Skills", "PROMPT INJECTION SCAN", scan_path)


if __name__ == "__main__":
    main()
