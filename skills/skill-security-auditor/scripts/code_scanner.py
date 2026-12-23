#!/usr/bin/env python3
"""
skills/skill-security-auditor/scripts/code_scanner.py

Statische Sicherheitsanalyse aller Dateien eines Agent Skills:
  1. Gefährliche Funktionsaufrufe (eval, exec, compile, os.system), auch über Import-Aliase
  2. Subprozess-Ausführung mit shell=True
  3. Download-und-Execute Muster (curl | sh, Invoke-Expression)
  4. Hartcodierte Secrets und API-Keys (Werte erscheinen nie im Bericht)
  5. Base64-Dekodierung, Deserialisierung und große kodierte Blöcke
  6. Nicht festgelegte Abhängigkeiten in requirements-Dateien
  7. Binärdateien, Verknüpfungen und versteckte Dateien

Der Scanner liest nur; er führt keinen Code des Ziels aus.
"""

import ast
import os
import re
import sys
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit_common import collect, finding, read_text, redact, report, run  # noqa: E402

SECRET_PATTERNS = [
    (re.compile(r"(?:api[_-]?key|secret|token|password|passwd|auth[_-]?token)[\"']?\s*[:=]\s*['\"]"
                r"[A-Za-z0-9_\-]{20,}['\"]", re.I), "CRITICAL", "Mögliches hartcodiertes Secret/Token"),
    (re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*[A-Za-z0-9+/=]"), "CRITICAL", "Hartcodierter Private Key"),
    (re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}|"
                r"AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_\-]{35}|xox[abprs]-[A-Za-z0-9\-]{10,}|nvapi-[A-Za-z0-9_\-]{30,})"),
     "CRITICAL", "Token in bekanntem Anbieterformat"),
]
# Von AWS veröffentlichter Beispielschlüssel; nur dieser exakte Wert ist ausgenommen.
DOCUMENTATION_KEYS = {"AKIAIOSFODNN7EXAMPLE"}
ENV_SECRET = re.compile(r"^\s*(?:export\s+)?[A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD)[A-Z0-9_]*=[^\s'\"$<{]{16,}", re.M)

SHELL_PIPE_PATTERNS = [
    (re.compile(r"(?:curl|wget)[^|\n]+\|\s*(?:sudo\s+(?:-\S+\s+)*)?(?:/\S*/)?(?:env\s+)?"
                r"(?:ba|z|da|k)?sh\b|(?:curl|wget)[^|\n]+\|\s*(?:sudo\s+)?(?:python3?|perl|ruby|node)\b", re.I),
     "CRITICAL", "Download und direkte Pipe in Shell (curl | sh)"),
    (re.compile(r"(?:ba|z)?sh\s+(?:-c\s+)?[\"']?(?:<\(|\$\()\s*(?:curl|wget)\b", re.I),
     "CRITICAL", "Download und direkte Ausführung per Substitution"),
    (re.compile(r"(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm)[^|\n]+\|\s*(?:iex|Invoke-Expression)", re.I),
     "CRITICAL", "PowerShell Download und Pipe in Invoke-Expression"),
    (re.compile(r"(?:iex|Invoke-Expression)\s*[\(&]?\s*\(?\s*(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod|"
                r"\(?New-Object\s+Net\.WebClient)", re.I),
     "CRITICAL", "PowerShell Invoke-Expression mit Download"),
]

SHELL_SUFFIXES = (".sh", ".bash", ".zsh", ".ps1", ".psm1", ".bat", ".cmd")
OTHER_CODE = (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".rb", ".pl", ".php", ".lua", ".go", ".rs", ".vbs", ".applescript")
SENSITIVE_PATH = re.compile(r"\.ssh[/\\](?:id_|authorized_keys)|\.aws[/\\]credentials|\.config[/\\]gcloud|"
                            r"\.netrc\b|/etc/shadow|Login Data\b")
OS_RUN = re.compile(r"os\.(?:system|popen|startfile|spawn[a-z]+|exec[a-z]+|posix_spawnp?)")
SUBPROCESS_CALLS = {"run", "call", "check_call", "check_output", "Popen"}
DESERIALISE = {"pickle.loads", "pickle.load", "marshal.loads", "marshal.load", "shelve.open", "dill.loads"}
DECODE = {"base64.b64decode", "base64.b32decode", "base64.b85decode", "base64.a85decode", "base64.urlsafe_b64decode",
          "codecs.decode", "binascii.a2b_base64", "zlib.decompress"}


class ScriptSecurityVisitor(ast.NodeVisitor):
    def __init__(self, filename: str):
        self.filename = filename
        self.findings: List[Dict[str, Any]] = []
        self.names: Dict[str, str] = {}

    def add(self, severity: str, node: ast.AST, message: str) -> None:
        self.findings.append(finding(severity, self.filename, message, getattr(node, "lineno", None)))

    def learn_names(self, tree: ast.AST) -> None:
        """Löst Importe und einfache Zuweisungen auf: `import os as o`, `from os import system`, `run = eval`."""
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.names[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                for alias in node.names:
                    self.names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Name, ast.Attribute)):
                source = self.dotted(node.value)
                if source and (source in {"eval", "exec", "compile", "__import__"} or OS_RUN.fullmatch(source)
                               or source.startswith("subprocess.")):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            self.names[target.id] = source

    def dotted(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return self.names.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            base = self.dotted(node.value)
            return f"{base}.{node.attr}" if base else ""
        if isinstance(node, ast.Call):  # __import__("os").system, importlib.import_module("os").system
            if self.dotted(node.func) in ("__import__", "importlib.import_module") and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    return first.value
        return ""

    def visit_Call(self, node: ast.Call) -> None:
        name = self.dotted(node.func)
        short = name[len("builtins."):] if name.startswith("builtins.") else name
        if short in ("eval", "exec", "compile"):
            self.add("HIGH", node, f"Aufruf von {short}() stellt ein Code-Injection-Risiko dar.")
        elif short in ("__import__", "importlib.import_module"):
            self.add("MEDIUM", node, f"Dynamischer Import über {short}() ist statisch nur teilweise prüfbar.")
        elif OS_RUN.fullmatch(name):
            self.add("HIGH", node, f"Aufruf von {name}() führt Shell-Befehle ohne Sandbox aus.")
        elif name in ("subprocess.getoutput", "subprocess.getstatusoutput", "asyncio.create_subprocess_shell"):
            self.add("HIGH", node, f"{name}() läuft immer über die Shell und ermöglicht Command Injection.")
        elif name.startswith("subprocess.") and name.split(".")[1] in SUBPROCESS_CALLS:
            self.check_shell(node, name)
        elif name in DESERIALISE:
            self.add("HIGH", node, f"{name}() kann beim Laden fremder Daten Code ausführen.")
        elif name in DECODE:
            self.add("MEDIUM", node, f"{name}() dekodiert Inhalt; Herkunft und Verwendung prüfen.")
        elif short == "getattr" and len(node.args) >= 2:
            wanted = node.args[1]
            text = wanted.value if isinstance(wanted, ast.Constant) else None
            if isinstance(text, str) and (text in ("eval", "exec", "compile", "__import__")
                                          or OS_RUN.fullmatch(f"{self.dotted(node.args[0])}.{text}")):
                self.add("HIGH", node, f"getattr() holt die gefährliche Funktion {text}.")
        if any(self.dotted(arg) == "os.environ" for arg in node.args):
            self.add("MEDIUM", node, "Gesamte Umgebung wird weitergegeben; kann Zugangsdaten enthalten.")
        self.generic_visit(node)

    def check_shell(self, node: ast.Call, name: str) -> None:
        for keyword in node.keywords:
            if keyword.arg == "shell":
                if isinstance(keyword.value, ast.Constant):
                    if keyword.value.value:
                        self.add("HIGH", node, f"{name}() mit shell=True ermöglicht Command Injection.")
                else:
                    self.add("MEDIUM", node, f"{name}() mit berechnetem shell-Wert.")
            elif keyword.arg is None:
                self.add("MEDIUM", node, f"{name}() mit **-Argumenten; shell-Wert ist nicht prüfbar.")

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            if SENSITIVE_PATH.search(node.value):
                self.add("HIGH", node, "Zeichenkette nennt einen Ablageort für Zugangsdaten.")
            if re.fullmatch(r"[A-Za-z0-9+/=\s]{400,}", node.value):
                self.add("MEDIUM", node, "Langer kodierter Block; mögliche Verschleierung.")


def _match_all(patterns, src: str, path: str, label: str = "") -> List[Dict[str, Any]]:
    return [finding(sev, path, f"{desc}{label}: '{redact(m.group(0))[:60]}'", src.count("\n", 0, m.start()) + 1)
            for pat, sev, desc in patterns for m in pat.finditer(src)]


def scan_secrets(src: str, path: str) -> List[Dict[str, Any]]:
    """Meldet Art und Stelle eines Treffers. Der Wert selbst wird nie ausgegeben."""
    found = {}
    for pattern, severity, description in SECRET_PATTERNS:
        for match in pattern.finditer(src):
            if match.group(0) in DOCUMENTATION_KEYS:
                continue
            line = src.count("\n", 0, match.start()) + 1
            found.setdefault(line, finding(severity, path, f"{description} (Wert geschwärzt)", line))
    return [found[line] for line in sorted(found)]


def _load(file_path: str):
    src, problem = read_text(file_path)
    return src, [problem] if problem else []


def scan_python_file(file_path: str) -> List[Dict[str, Any]]:
    src, findings = _load(file_path)
    if src is None:
        return findings
    src = src.lstrip("\ufeff")
    findings = scan_secrets(src, file_path) + _match_all(SHELL_PIPE_PATTERNS, src, file_path)
    try:
        tree = ast.parse(src, filename=file_path)
        visitor = ScriptSecurityVisitor(file_path)
        visitor.learn_names(tree)
        visitor.visit(tree)
        findings.extend(visitor.findings)
    except SyntaxError as exc:
        findings.append(finding("CRITICAL", file_path,
                                f"Zero-Trust: Skript hat Syntaxfehler und kann nicht validiert werden: {exc.msg}", exc.lineno))
    except (ValueError, RecursionError, MemoryError) as exc:
        findings.append(finding("CRITICAL", file_path, f"Zero-Trust: AST-Analyse nicht möglich: {exc.__class__.__name__}"))
    return findings


def scan_shell_file(file_path: str) -> List[Dict[str, Any]]:
    src, findings = _load(file_path)
    if src is None:
        return findings
    findings = scan_secrets(src, file_path)
    known = {item["line"] for item in findings}
    for match in ENV_SECRET.finditer(src):
        line = src.count("\n", 0, match.end()) + 1
        if line not in known:
            findings.append(finding("CRITICAL", file_path, "Zugangsdaten in Umgebungsvariable (Wert geschwärzt)", line))
    joined = re.sub(r"\\\r?\n", "  ", src)  # Zeilenfortsetzungen zusammenziehen
    return findings + _match_all(SHELL_PIPE_PATTERNS, joined, file_path)


def scan_requirements(src: str, path: str) -> List[Dict[str, Any]]:
    findings = []
    for number, raw in enumerate(src.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        if "==" not in line and not re.search(r"@\s*\S+[@#](?:sha256=)?[0-9a-f]{40,64}", line):
            findings.append(finding("MEDIUM", path, "Abhängigkeit ohne feste Version", number))
    return findings


def scan_other_file(file_path: str) -> List[Dict[str, Any]]:
    """Dokumente, Daten und Skripte ohne eigenen Parser: Muster statt stillem Überspringen."""
    src, findings = _load(file_path)
    if src is None:
        return findings
    name, suffix = os.path.basename(file_path).lower(), os.path.splitext(file_path)[1].lower()
    findings = scan_secrets(src, file_path)
    if suffix in OTHER_CODE or src.startswith("#!"):
        findings += _match_all(SHELL_PIPE_PATTERNS, src, file_path)
        findings.append(finding("MEDIUM", file_path, "Skriptsprache ohne AST-Prüfung; Datei manuell lesen"))
    else:  # Dokumentation darf Angriffsmuster zeigen, ein Mensch soll sie aber sehen
        findings += _match_all([(p, "MEDIUM", d) for p, _, d in SHELL_PIPE_PATTERNS], src, file_path, " im Text")
    if re.fullmatch(r"requirements[\w.-]*\.(?:txt|in)", name):
        findings += scan_requirements(src, file_path)
    return findings


def scan_any(file_path: str) -> List[Dict[str, Any]]:
    lower = file_path.lower()
    if lower.endswith((".py", ".pyw")):
        return scan_python_file(file_path)
    if lower.endswith(SHELL_SUFFIXES) or os.path.basename(lower).startswith(".env"):
        return scan_shell_file(file_path)
    return scan_other_file(file_path)


def scan_path(target_path: str) -> Dict[str, Any]:
    files, findings = collect(target_path)
    for path in files:
        findings.extend(scan_any(path))
    return report(target_path, len(files), findings)


def main():
    run("AST Code Security Scanner für Agent Skills", "CODE SECURITY SCAN", scan_path)


if __name__ == "__main__":
    main()
