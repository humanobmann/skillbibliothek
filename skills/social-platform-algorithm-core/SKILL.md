---
name: social-platform-algorithm-core
description: Analysiert und optimiert Social-Media-Inhalte plattformübergreifend anhand aktueller belegter Ranking-, Search-, Recommendation-Eligibility-, Originalitäts-, Qualitäts- und Anti-Spam-Signale für Facebook, Instagram, TikTok, YouTube und LinkedIn. Verwenden bei Algorithmus-, Reichweiten-, Discovery-, Search-, Hook-, Retention-, Caption-, Video- oder kanalübergreifenden Optimierungsfragen. Trennt Ranking strikt von Monetarisierung und Hypothesen. Keine Reichweitengarantien oder politisch-persuasive Zielgruppenoptimierung.
---

# Social Platform Algorithm Core

## Zweck

Gemeinsame Evidenz- und Optimierungsschicht für Social-Media-Skills. Nicht für einen vermeintlichen Algorithmus schreiben, sondern für beobachtbares Nutzerverhalten und dokumentierte Plattformmechanik.

## Aktivierung

Zusätzlich zum konkreten Plattformskill verwenden, wenn Algorithmus, Reichweite, Ranking, Search, Discovery, Recommendation Eligibility oder maximale Plattformoptimierung Teil der Aufgabe ist.

## Kanonisches Modell

Jede Empfehlung intern auf dieser Kette aufbauen:

Platform -> Surface -> Objective -> Signal -> Evidence -> Action -> Metric

Nie pauschal von "dem Algorithmus" sprechen, wenn eine konkrete Surface gemeint ist.

## Evidenzklassen

1. OFFICIAL: aktuelle Primärquelle der Plattform.
2. ACCOUNT: echte Insights des konkreten Kontos.
3. OBSERVED: wiederholtes Muster aus belastbarer aktueller Drittquellen-Evidenz.
4. HYPOTHESIS: plausible, aber nicht belegte Annahme.

Nur OFFICIAL und ACCOUNT dürfen als harte Optimierungsregel formuliert werden. OBSERVED ist eine Testempfehlung. HYPOTHESIS ist niemals Plattformfakt.

Jeden Claim zusätzlich einem Mechanismustyp zuordnen:

- RANKING
- SEARCH
- RECOMMENDATION_ELIGIBILITY
- POLICY
- MONETIZATION

MONETIZATION darf niemals automatisch zu RANKING umklassifiziert werden.

## Workflow

1. Plattform, Surface, Format und Kommunikationsziel bestimmen.
2. [platform-profiles.md](references/platform-profiles.md) auf aktuelle OFFICIAL-Evidenz prüfen; bei Facebook oder Instagram zusätzlich [meta-feed-strategy.md](references/meta-feed-strategy.md) als kanonische Meta-Feed-Quelle verwenden.
3. Surface, Objective, Signal und Mechanismustyp festlegen.
4. Inhalt auf Auswahl, Konsumtiefe, Payoff, Originalität, Relevanz und negative Signale prüfen.
5. Search nur mit Query- und Themenpassung optimieren, kein Keyword Stuffing.
6. Wiederverwendung als original, substanziell transformiert, lizenziert, kommentiert, Low-Value-Reuse, Duplicate oder Cross-Platform-Reupload klassifizieren.
7. Recommendation Eligibility und Policy getrennt vom Ranking prüfen.
8. Bei Account-Daten die Lernschleife Observe -> Segment -> Compare -> Hypothesis -> Test -> Measure -> Update verwenden.
9. Tests möglichst mit einer primären Variable und einer vorab festgelegten primären Metrik planen.
10. Quality Gates anwenden.

Das detaillierte Modell steht in [framework.md](references/framework.md).

## Signaldimensionen

Nur verwenden, soweit für die konkrete Surface belegt:

- Auswahl: Stoppen, Klicken, Starten, Öffnen oder Chose-to-view.
- Konsum: Dwell Time, Watch Time, Average View Duration, Average Percent Viewed, Completion.
- Wert: Saves, Shares, Sends, qualifizierte Kommentare oder Folgeaktionen.
- Zufriedenheit: Likes, Dislikes, Surveys, Not Interested und vergleichbare Feedbacksignale.
- Relevanz: Interessen-, Themen-, Netzwerk- oder Query-Passung.
- Originalität: eigener oder substanziell transformierter Mehrwert.
- Eligibility: Recommendation- und Policy-Status.
- Negative Signale: Skip, Dismiss, Hide, Not Interested, Dislike, Report oder Ineligibility.

Keine universellen Gewichte erfinden. Keine Einzelmetrik als alleinige Erfolgsursache behandeln.

## Hook und Retention

Die ersten sichtbaren Zeilen oder Sekunden müssen Nutzen, Konflikt, Beleg, Ergebnis oder Ausgangspunkt früh liefern. Kein falsches Versprechen und kein künstlicher Curiosity Gap.

Retention nicht durch künstliche Länge maximieren. Starke Information nicht unnötig spät verstecken, Progression sichtbar machen, Wiederholung vermeiden und den versprochenen Payoff liefern.

## Account Learning

OFFICIAL beschreibt Plattformmechanik. ACCOUNT beschreibt das konkrete Konto. Account-Daten dürfen offizielle Regeln ergänzen, aber nicht in universelle Plattformregeln umgedeutet werden.

Vergleiche möglichst nur ähnliche Themen, Formate, Zielgruppen und Zeiträume. Einzelposts erzeugen keine Regel. Median, Verteilung und wiederholte Muster statt nur Best Posts verwenden.

## Politische Inhalte

Bei politischen oder wahlbezogenen Inhalten nur neutrale Plattform-, Fakten-, Format- und Qualitätsoptimierung. Nicht nach politischer Überzeugungswirkung, vermuteter Empfänglichkeit, Wahlverhalten oder manipulativer Zielgruppenreaktion optimieren.

Zulässig sind Lesbarkeit, Quellenklarheit, Originalität, Retention, Search-Passung, Formatfit und allgemeine dokumentierte Plattformregeln.

## Quality Gates

Nicht freigeben, wenn:

- Plattform oder Surface unklar ist.
- Ranking, Search, Eligibility, Policy und Monetization vermischt werden.
- OBSERVED oder HYPOTHESIS als Plattformfakt ausgegeben wird.
- Erfolg oder Reichweite garantiert wird.
- Hook, Titel oder Thumbnail etwas verspricht, das der Inhalt nicht liefert.
- Engagement-Bait, Pods, Bots oder inauthentische Interaktion empfohlen werden.
- Originalitäts- oder Eligibility-Risiken ignoriert werden.
- politische Inhalte nach Überzeugbarkeit optimiert werden.

## Meta Feed Strategy

Für Facebook- oder Instagram-Feed-Posts, -Grafiken, -Algorithmus-, Reichweiten-, Hashtag-, Originalitäts- oder Recommendation-Eligibility-Fragen ist [meta-feed-strategy.md](references/meta-feed-strategy.md) verbindlich und kanonisch. Sie fasst Ranking-Modell, Originalitäts-Taxonomie, Hashtag-Regeln (Instagram: maximal 5), Feed-Grafik-Standard (4:5, 1080x1350), Recommendation-Eligibility-Zustände und regressionsgesicherte Mythen zusammen. Facebook- und Instagram-Fachskills sowie visuelle Feed-Skills müssen diese Datei referenzieren statt eigene, möglicherweise widersprüchliche Kopien zu führen.

## Technische Prüfung

`scripts/check_post.py beitraege.json` prüft fertige Texte vor der Freigabe: Plattformgrenzen, Rolle gegen Zielkonto, Faktenstatus mit Quelle, Hashtags, Engagement-Bait und Reichweitengarantien. Mehrere Beiträge gehen in einem Lauf. Nach einer Unterbrechung überspringt `--previous ergebnis.json` freigegebene, unveränderte Beiträge. `READY` ersetzt keine Freigabe durch einen Menschen.

`scripts/check_evidence.py` prüft die Quellenliste. Bei `REFRESH` die genannten Quellen neu lesen, bevor daraus eine harte Regel wird.

## Ausgabe

Bei Algorithmus-Audit:

1. Plattform, Surface und Format.
2. belegte Mechanismen mit Evidenzstatus.
3. größte belegte Schwachstellen.
4. konkrete Änderungen.
5. negative Signale und Eligibility-Risiken.
6. bewusst verworfene Mythen oder unbelegte Annahmen.
7. Mess- oder Experimentplan, falls Insights vorliegen.

Keine Erfolgs- oder Reichweitengarantie.
