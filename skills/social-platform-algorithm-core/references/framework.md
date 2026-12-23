# Social Algorithm Framework

Prüfstand: 2026-09-22.

## 1. Platform -> Surface -> Objective -> Signal

Nie von einem plattformweiten Einheitsalgorithmus ausgehen.

| Platform | Surface | Objective | typische belegbare Signaldimensionen |
|---|---|---|---|
| Facebook | Feed / Feed Recommendations | persönliche Relevanz und Wert | Viewing, Interaktion, Beziehung, Interessenpassung |
| Instagram | Feed / Explore / Reels | Relevanz, Discovery, Konsum | Viewing, Watch, Saves, Shares, Interaktion, negative Feedbacksignale |
| TikTok | For You | personalisierte Empfehlung | Watch/Skip, Full Watch, Likes, Shares, Comments, Content Information |
| TikTok | Search | Query-Relevanz | Query Match, Search-/Watch-Verhalten, Hashtags, Sounds |
| YouTube | Home / Suggested | Auswahl und Zufriedenheit | Appeal, Engagement, Satisfaction, Personalisierung |
| YouTube | Search | Query-Relevanz und Performance | Metadaten-/Inhaltsmatch plus Nutzerreaktion |
| YouTube | Shorts | Auswahl, Konsum, Zufriedenheit | Chose-to-view, AVD, APV, Likes, Surveys |
| LinkedIn | Feed / Suggested Posts | professionelle Relevanz und Nutzwert | Kontext, Netzwerk, long dwell, skip, aktive Interaktion |

Eine Regel darf nur dann von einer Surface auf eine andere übertragen werden, wenn OFFICIAL- oder ACCOUNT-Evidenz dies stützt. Sonst HYPOTHESIS.

## 2. Evidence Records

Die kanonischen Records stehen in [evidence-records.json](evidence-records.json) und werden deterministisch mit `python scripts/validate_social_evidence.py` geprüft. Für Facebook und Instagram fasst [meta-feed-strategy.md](meta-feed-strategy.md) diese Records zu verbindlichen Produktionsregeln zusammen.

Jede volatile Plattformquelle muss enthalten:

    source_id
    platform
    surface
    mechanism: RANKING | SEARCH | RECOMMENDATION_ELIGIBILITY | POLICY | MONETIZATION
    publisher
    title
    url
    retrieved
    claim_scope
    volatility: high | medium | low
    status: active | superseded | deprecated | rejected

Jeder Algorithmusclaim (optionales `claims`-Array) muss enthalten:

    claim
    evidence_level: OFFICIAL | ACCOUNT | OBSERVED | HYPOTHESIS
    mechanism
    source_id
    surface
    observed_at
    limitation
    status: active | superseded | deprecated | rejected

`deprecated`- und `rejected`-Claims sind niemals aktive Optimierungsregeln; sie dokumentieren widerlegte oder veraltete Aussagen und werden für die Mythen-Regressionsprüfung verwendet (siehe [meta-feed-strategy.md](meta-feed-strategy.md) Abschnitt 19). Ein aktiver oder superseded Claim darf keinen `deprecated`/`rejected` Source Record zitieren.

Ein Record darf genau einen Mechanismustyp enthalten. Kombinierte Werte wie `RANKING/SEARCH` sind unzulässig; dieselbe Quelle wird bei Bedarf in getrennte Records für getrennte Mechanismen aufgeteilt.

Freshness Gate: bei zeitkritischen Aufgaben offizielle Quelle erneut prüfen. Aktuelle Surface-Dokumentation hat Vorrang vor älteren allgemeinen oder Engineering-Quellen.

## 3. Originality Taxonomy

- ORIGINAL_CREATED: vom Account selbst erstellt.
- ORIGINAL_TRANSFORMATIVE: Drittmaterial mit substanziell neuer Analyse, Information, Erklärung, Storyline oder kreativer Bearbeitung.
- LICENSED_REUSE: rechtlich erlaubte Wiederverwendung; algorithmische Originalität separat prüfen.
- COMMENTARY_REUSE: Drittmaterial mit Kommentar; nur bei substanziell eigenem Mehrwert als transformativ behandeln.
- LOW_VALUE_REUSE: minimale Edits ohne neuen Informationswert.
- DUPLICATE: identische oder nahezu identische Wiederveröffentlichung.
- CROSS_PLATFORM_REUPLOAD: Inhalt von anderer Plattform; Rechte, Wasserzeichen und Plattformregeln separat prüfen.

Rechtliche Nutzbarkeit und algorithmische Originalität sind getrennte Fragen.

## 4. Social Search

Search Intent -> Primary Entity -> Primary Query -> Semantic Variants -> Content Match -> User Response

Workflow:

1. Suchintention bestimmen.
2. Primäre Entität und einen Hauptsuchbegriff festlegen.
3. wenige semantische Varianten bestimmen.
4. nur natürlich in Titel, Caption, gesprochenem Inhalt, On-Screen-Text oder passenden Hashtags/Topics abbilden.
5. Inhalt muss die Suchintention tatsächlich beantworten.
6. Search-Traffic getrennt von Feed-/Recommendation-Traffic messen.

Kein Keyword Stuffing und keine generischen Trendbegriffe nur für Reichweite.

## 5. Account Analytics Learning Loop

Observe -> Segment -> Compare -> Hypothesis -> Test -> Measure -> Update

Pro Post, soweit verfügbar: platform, surface, format, topic, publish_time, duration, hook_type, creative_type, CTA_type, impressions/reach, starts/views, dwell/watch time, completion/APV, saves, shares/sends, comments, negative feedback, profile/channel actions, search traffic, recommendation traffic, paid/organic.

Regeln:

- organisch und bezahlt trennen.
- gleiche Surface und gleiches Format vergleichen.
- Median und Verteilung statt nur Best Post verwenden.
- Ausreisser markieren.
- kleine Stichproben als unsicher kennzeichnen.
- keine Kausalität aus Korrelation ableiten.
- ACCOUNT-Ergebnis nie zur universellen Plattformregel umdeuten.

## 6. Experiment Framework

Pro Test möglichst nur eine primäre Variable ändern, zum Beispiel Hook, Titel/Thumbnail-Promise, Länge, Creative, Caption, CTA oder Search-Formulierung.

Vorab festlegen:

    Wenn [Änderung],
    dann verbessert sich [primäre Metrik]
    bei [Surface/Format],
    weil [Mechanismus].
    Evidenzstatus: ACCOUNT | OBSERVED | HYPOTHESIS.

Eine primäre Metrik vor dem Test bestimmen. Sekundärmetriken dienen der Diagnose. Keine nachträgliche Auswahl nur der Metrik, die gut aussieht.

Test neu aufsetzen, wenn mehrere Hauptvariablen gleichzeitig geändert wurden, Paid und Organic vermischt wurden, Eligibility/Policy-Status unterschiedlich war oder Messdefinitionen wechselten.

## 7. Quality Gates

Hard Fail bei:

- unklarer Platform/Surface.
- Vermischung von Ranking, Search, Eligibility, Policy und Monetization.
- OBSERVED/HYPOTHESIS als Plattformfakt.
- Reichweiten- oder Erfolgsgarantie.
- Hook/Title/Thumbnail liefert falsches Promise.
- Engagement-Bait, Pods, Bots oder inauthentische Interaktion.
- ignoriertem Originalitäts- oder Eligibility-Risiko.
- politischer Optimierung nach Überzeugbarkeit oder vermuteter Empfänglichkeit.

## 8. Audit Score

Handwerklicher Qualitätsscore, keine Reichweitenprognose:

- Surface Fit 15
- Evidence Discipline 20
- Promise/Hook Integrity 15
- Consumption/Retention Design 15
- Originality/Value 10
- Search/Topic Fit 10
- Negative-Signal/Eligibility Check 10
- Measurement Plan 5

Hard Gates haben Vorrang vor dem Score.

## 9. Anti-Patterns

Keine universelle fixe Ideal-Länge, keine dauerhafte Golden-Hour-Regel, keine erfundenen Signalgewichte, keine Hashtag-Magie, keine FYP-Magie, keine künstliche Watch-Time-Verlängerung, kein Minimaledit-Reupload als Originalitätsstrategie, kein einzelner viraler Post als Beweis und keine Monetarisierungsformel als Rankingmodell.

Für Facebook und Instagram ist die maschinenprüfbare, regressionsgesicherte Mythenliste in [meta-feed-strategy.md](meta-feed-strategy.md) Abschnitt 19 und in `evidence-records.json` (`claims` mit `status: "rejected"`) verbindlich; dieser Abschnitt dupliziert sie nicht, sondern verweist darauf.
