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

Verwende für eine laufende Aufgabe dieselbe Auftragsreferenz, Phase und Rolle. Nenne Repository, Ausgangscommit, geprüften Commit, Zielbaum, freigegebene Pfade und noch ungesicherte Änderungen getrennt. Ordne jedem Test die tatsächlich geprüfte Revision zu. Ein Patch aus einem Commit deckt offene Änderungen im Arbeitsbaum nicht ab.

Wenn beide Seiten Baton als Austauschformat verwenden, erzeuge die Übergabe aus dem geprüften und für den Empfänger freigegebenen Software-Diff. Lasse Sitzungsverläufe, lokale Zugangsdaten, fremde Änderungen und ausführbare Startanweisungen weg. Prüfe nach dem Einlesen die Referenzen und den Umfang erneut. Für einen reinen Review genügt die lokale Datei.

Vor der Übernahme den Patch auf den benannten Ausgangsstand in einer isolierten Kopie prüfen und den resultierenden Git-Baum vergleichen. Wenn die Basis oder der Zielbaum abweicht, melde den Konflikt am ursprünglichen Auftrag und lasse das Ziel unverändert. Transport und Empfang bleiben bis zum jeweiligen Nachweis offen. Ein bestätigter Empfang belegt weder Ausführung noch Schreibfreigabe.
