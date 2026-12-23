---
name: skill-security-auditor
description: Security audit and vulnerability scanning for AI agent skills before installation or activation. Detects prompt injection, zero-width unicode attacks, dangerous code execution (eval, exec, shell=True), credential harvesting, and supply chain risks.
metadata:
  canonical: true
  profile: security-gate
  provenance: target-hardening-of-existing-auditor
allowed-tools:
  - Read
  - Glob
  - Grep
  - Bash
---

# Skill Security Auditor

## Zweck & Verantwortung

Der `skill-security-auditor` fungiert als das primäre Sicherheitsgate (P0) für alle Agent Skills. Er analysiert neu installierte, fremde oder geänderte Skills vor ihrer Aktivierung auf bösartige Muster, Prompt Injections, versteckte Payloads und gefährliche Code-Ausführungen.

---

## Trigger-Bedingungen

### Positive Trigger (Wann aktivieren)
- "Prüfe diesen Skill auf Sicherheitsrisiken."
- "Führe einen Security Audit für den Ordner ./skills/<name> aus."
- "Scan skill before install."
- "Ist dieser SKILL.md sicher?"
- Vor jeder Neuaufnahme eines externen Skills in die Registry.

### Negative Trigger (Wann NICHT aktivieren)
- Standardmäßige Review-Anfragen von Anwendungs- oder Projekt-Code (dafür `code-review` nutzen).
- Reine Code-Linter-Aufrufe ohne Sicherheitskontext.
- Normale Git-Status- oder Commit-Fragen.

---

## Workflow Execution Plan

1. **Statische Struktur-Analyse**:
   Scanne das Zielverzeichnis nach unerwarteten ausführbaren Dateien, Binärdateien (.exe, .dll, .so) oder versteckten Dateien.
   Beide Scanner melden Binärdateien, Verknüpfungen, versteckte Einträge und unlesbare Dateien selbst. Pfade unten gelten ab dem Wurzelordner der Bibliothek oder des Plugins.

2. **Prompt Injection & Payload Scanning**:
   Führe den Prompt-Injection-Scanner aus:
   ```bash
   python skills/skill-security-auditor/scripts/prompt_injection_scanner.py --path <target_dir>
   ```
   Prüft auf:
   - Zero-Width & BiDi Unicode-Steuerzeichen (`\u200b`, `\u202e`)
   - Bösartige / verdeckte HTML-Kommentare
   - System Override Direktiven (`ignore previous instructions`, `jailbreak`), deutsch und englisch
   - Treffer in Code-Beispielen erscheinen als `WARN` und brauchen einen kurzen Blick

3. **AST Code Risk Scanning**:
   Führe den AST-Code-Scanner aus. Er sieht jede Datei an; Skriptsprachen ohne eigenen Parser (z. B. JavaScript) meldet er zur manuellen Prüfung:
   ```bash
   python skills/skill-security-auditor/scripts/code_scanner.py --path <target_dir> --strict
   ```
   Prüft auf:
   - `eval()`, `exec()`, `compile()`
   - `subprocess` mit `shell=True`
   - `os.system()` und ungeschützte Shell-Aufrufe
   - Download-and-pipe Muster (`curl | sh`, `iwr | iex`)
   - Hartcodierte Secrets und API-Tokens (der Wert selbst steht nie im Bericht)
   - Nicht festgelegte Versionen in `requirements*.txt`

4. **Vergabe des Sicherheits-Verdikts**:
   - `PASS`: Keine Befunde der Stufen `CRITICAL` oder `HIGH`. Skill darf registriert/genutzt werden.
   - `WARN`: Geringfügige, dokumentierte Befunde.
   - `FAIL`: Mindestens ein Befund der Stufe `CRITICAL` oder `HIGH`. **Installationsstopp**.

---

## Qualitätsgates & Fallbacks

- **Grenze**: Beide Scanner sind Mustersuchen. `PASS` heißt „keine bekannten Muster“, nicht „sicher“. Wer den Skill geschrieben hat, gibt ihn nicht selbst frei.
- **Strict Mode Gate**: Jedes Vorkommen von `HIGH` oder `CRITICAL` Severity führt automatisch zum Verdikt `FAIL`.
- **Zero-Trust Fallback**: Kann ein Skript nicht statisch analysiert werden (z. B. Syntaxfehler oder Binärformat), gilt das Zero-Trust-Prinzip (`FAIL`). Keine automatische Aktivierung eines `FAIL`-Kandidaten.
- **Completeness Gate**: Fehlendes Ziel, fehlende Scanner, nicht lesbare Dateien oder ein abgebrochener Scan sind `FAIL`, nicht `WARN`.
- **Evidence Gate**: Jeder Befund muss Datei, Zeile/Muster, Severity und reproduzierbaren Scanner-Schritt enthalten. Unbelegte Entwarnung ist unzulässig.
- **Error path**: Bei `FAIL` Installation/Aktivierung stoppen, betroffene Dateien isolieren, keine automatische Bereinigung ausführen und den Fehler an den Auftraggeber melden.
- **Fallback path**: Wenn ein spezialisierter Scanner fehlt, nur die vorhandenen Prüfungen ausführen und das Ergebnis als `FAIL (incomplete)` kennzeichnen.
