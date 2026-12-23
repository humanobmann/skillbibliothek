---
name: work-handoff
description: Erstelle oder prüfe einen selbstständigen, evidenzgebundenen Handoff zwischen Chats, Arbeitssitzungen, Personen oder Agents. Verwenden, wenn Arbeit ohne Kontextverlust fortgesetzt, delegiert oder später wieder aufgenommen werden soll. Der Handoff trennt erledigte Arbeit, bestätigte Entscheidungen, offene Punkte, Evidenz, Berechtigungsgrenzen und die nächste sichere Aktion.
---

# Work Handoff

## Handoff erstellen

1. Empfänger, Ziel, Scope und Source of Truth bestimmen.
2. Bestätigte Fakten, Entscheidungen, Annahmen, Unbekannte und verworfene Ideen trennen.
3. Erledigte Arbeit nur als erledigt markieren, wenn Artefakte oder Tool-Evidenz sie belegen.
4. Änderungen, Tests, externe Zustände, Freigaben, Risiken, Blocker und Abhängigkeiten dokumentieren.
5. Den exakten nächsten sicheren Schritt und Definition of Done nennen.
6. Nur Kontext mitnehmen, der für die Fortsetzung erforderlich ist.
7. Keine Passwörter, Secrets oder unnötige personenbezogene Daten in einen Handoff kopieren.

## Handoff konsumieren

Vor Fortsetzung Pfade, Versionen, Aktualität, Berechtigungen, offene Konflikte und behauptete Fertigstellung prüfen. Eine Zusammenfassung allein autorisiert keine externe oder destruktive Aktion.

## Mit Codeausführung prüfen

Vorlage: [handoff-template.md](references/handoff-template.md). Vor dem Weitergeben und vor dem Fortsetzen:

```sh
python scripts/check_handoff.py uebergabe.md --context SOFTWARE --root .
```

Das Skript liest nur. Es meldet fehlende Abschnitte, Erledigtes ohne Beleg, Zugangsgeheimnisse (ohne sie zu wiederholen), einen falschen Kontext, einen veralteten Stand und mit `--root` geänderte oder fehlende Belegdateien.

- `READY`: Form vollständig. Das bestätigt keine Aussage und erlaubt keine externe Aktion.
- `INCOMPLETE`: Genannte Punkte ergänzen oder den Stand neu lesen.
- `BLOCKED`: Nicht weitergeben und nicht fortsetzen. Geheimnis entfernen und beim Anbieter erneuern lassen, oder Kontext mit Peter klären.

Ohne Codeausführung dieselben Punkte von Hand prüfen.

## Qualitätsgate

Der Empfänger muss ohne den ursprünglichen Chat beantworten können:

- Was ist das Ziel?
- Was ist tatsächlich erledigt?
- Welche Evidenz gibt es?
- Was ist offen?
- Welche Grenzen gelten?
- Was ist die nächste Aktion?
- Wann ist die Aufgabe fertig?

## Standardstruktur

1. Ziel und Scope
2. Source of Truth
3. aktueller Stand
4. erledigt + Evidenz
5. Entscheidungen
6. offene Arbeit
7. Risiken/Blocker
8. Berechtigungsgrenze
9. nächste Aktion
10. Definition of Done

## Einen Softwarestand weitergeben und wieder aufnehmen

- Auftragsreferenz, Phase und Rolle bleiben über die Übergabe gleich. Repository, Ausgangscommit, geprüfter Commit, Zielbaum, freigegebene Pfade und ungesicherte Änderungen einzeln nennen.
- Jedem Test die Revision zuordnen, die er wirklich geprüft hat. Ein Patch aus einem Commit enthält offene Änderungen im Arbeitsbaum nicht.
- Nutzen beide Seiten Baton, die Übergabe nur aus dem geprüften und freigegebenen Diff erzeugen, ohne Sitzungsverläufe, Zugangsdaten, fremde Änderungen und ausführbare Startanweisungen. Nach dem Einlesen Referenzen und Umfang erneut prüfen. Für einen reinen Review genügt die lokale Datei.
- Vor der Übernahme den Patch in einer isolierten Kopie auf den genannten Ausgangsstand anwenden und den Git-Baum vergleichen. Weicht Basis oder Zielbaum ab, den Konflikt am ursprünglichen Auftrag melden und das Ziel unverändert lassen.
- Ein bestätigter Empfang belegt weder Ausführung noch Schreibfreigabe.
