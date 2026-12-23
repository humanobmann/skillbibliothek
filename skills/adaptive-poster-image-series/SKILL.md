---
name: adaptive-poster-image-series
description: >-
  Erzeuge genau zehn getrennte Editorial- oder Social-Media-Rasterbilder mit
  gemeinsamem Referenzstil und einzeln geprüften Sicherheitsbereichen. Nutze
  diesen Skill für ausdrücklich zehn fertige Bilddateien oder Adaptionen einer
  solchen Zehnerserie. Nicht für einzelne Grafiken, beliebige Bildzahlen oder
  native bearbeitbare Canva-Vorlagen. Produktion nur mit dem nativen Bildtool,
  ein serieller Aufruf je Motiv. Keine Collagen und kein ungefragtes Branding.
---

# Adaptive Poster Image Series

## Ziel

Genau zehn eigenständige, veröffentlichungsreife Mastermotive liefern. Die zehn Dateien gehören sichtbar zusammen, müssen aber funktional und kompositorisch eigenständig sein.

Für die eigentliche Bildproduktion gilt ein exklusiver Werkzeugvertrag:

1. Finale Bilder nur mit dem normalen ChatGPT-Bilderstellungstool `image_gen` erzeugen oder bearbeiten.
2. Kein SVG-, HTML-, Canvas-, Python-, Inkscape-, Photoshop-, Adobe-, Firefly- oder sonstiger alternativer Bildgenerator oder Renderer.
3. Skripte dürfen nur Pläne, Claims, Metadaten und vorhandene Ausgabedateien prüfen. Sie dürfen keine Endbilder erzeugen, zusammensetzen, beschriften, croppen, skalieren oder reparieren.
4. Wenn das Bilderstellungstool einen Fehler nicht sauber beheben kann, den Slot nicht mit einem anderen Bildwerkzeug retten.

## Harte Grundregeln

1. Genau zehn Mastermotive erzeugen.
2. Pro Bildtool-Aufruf genau einen Slot und genau ein Bild bearbeiten. Genau ein Bild anfordern; `n=1` nur setzen, wenn das tatsächlich verfügbare Werkzeugschema dieses Argument anbietet.
3. Niemals mehrere Slots gleichzeitig an das Bildtool übergeben.
4. Im einzelnen Bildauftrag keine anderen Slots, keine Zehnerserie, kein Storyboard, keinen Kontaktbogen und kein Mehrfachraster beschreiben.
5. Jede finale Datei ist ein einzelnes Motiv. Keine Collage, kein Split Screen, kein Multi-Panel, kein Grid und kein Kontaktbogen.
6. Sichtbarer Text muss aus dem freigegebenen Plan stammen. Keine erfundenen Wörter, Zahlen, Namen, Quellen oder Zitate akzeptieren.
7. Textfehler niemals extern überdecken oder nachträglich programmatisch setzen. Nur mit dem Bilderstellungstool korrigieren oder neu erzeugen.
8. Keine Fake-Dokumente, Fake-Screenshots, Fake-E-Mails, erfundenen Zeitungsausschnitte, Amtssiegel oder Beweismittel erzeugen.
9. Verifizierte Dokumente dürfen Recherchequelle sein, aber nicht durch das Bildmodell als angeblicher Originalbeleg nachgebaut werden.
10. Ungefragtes Branding blockieren. Standard ist `branding_mode=none`.
11. Österreich-Kontext glaubwürdig, nicht dekorativ einsetzen. Flagge, Wappen oder rot-weiß-rote Symbolik nur bei inhaltlicher Notwendigkeit, explizitem Designprofil oder ausdrücklichem Wunsch.
12. Jede Ausgabe tatsächlich visuell prüfen. Technische Metadaten ersetzen keine Art-Direction-QA.
13. Nur fehlerhafte Slots wiederholen.
14. Keine Fertigmeldung, solange ein sichtbarer Text-, Fakten-, Layout-, Crop-, Branding- oder Serienfehler offen ist.
15. Die drei gebündelten Stilanker und das Profil `austria-editorial-civic-v1` sind standardmäßig für jede Ausgabe verbindlich. Die Anlehnung betrifft nur Design: Layoutsprache, Typografiecharakter, Farbklima, Proportionen und grafische Mittel.
16. Fehlende Schrift oder fehlendes Grafikdesign ist ein Hard Fail. Ein bloßes Hintergrundbild oder Rohfoto ist nie freigabefähig.
17. Jede Grafik muss sichtbar als vollständig gestaltetes Editorialposter erscheinen: warme helle Grundfläche, Signalrot, Graphit, große Grotesk-Typografie, klare Hierarchie und mindestens ein grafisches Signal- oder Bewegungselement.
18. Referenzinhalt niemals automatisch kopieren. Flagge, Menschen, Landschaft, Parlament oder Referenztext nur verwenden, wenn der aktuelle Inhalt dies verlangt.
19. Sicherheitsbereiche sind Release-Gates. Für 4:5, 1:1 und 9:16 gelten die konservativen internen Profile aus [references/platform-safe-zones.md](references/platform-safe-zones.md); sie dürfen nie als offizielle Plattform-Safe-Zones bezeichnet werden.
20. Plattformvarianten werden immer neu komponiert. Automatisches Cropping, bloßes Resizing oder das Verschieben bereits zu randnaher Typografie ist unzulässig.
21. Wenn der Nutzer Facebook und Instagram plus Story/Reel/TikTok oder sinngemäß alle Social-Formate verlangt, ist `delivery_mode=full_social_30`: zehn 4:5, zehn 1:1 und zehn 9:16 Enddateien.

## Algorithmus- und Plattformfit

Wenn die Bildserie für organische Social-Distribution optimiert werden soll, zusätzlich `social-platform-algorithm-core` verwenden.

Visuelle Optimierung muss reale Konsumsignale unterstützen:
- Feed: sofort erkennbare Kernaussage, mobile Lesbarkeit und echter Save-/Share-Wert.
- Reel-/Story-Cover: Motiv und Headline müssen das tatsächliche Video korrekt versprechen.
- keine überladene Typografie, die Betrachtungsdauer durch Entziffern statt Nutzwert erzeugt.
- keine fremden Wasserzeichen, Repost-Ästhetik oder minimal veränderten Drittinhalte als vermeintliche Reichweitenstrategie.
- Plattformvarianten neu komponieren statt blind croppen.
- Social-SEO-Begriffe nur sichtbar einsetzen, wenn sie inhaltlich zum Motiv gehören.

Algorithmusfit ersetzt nie Fakten-, Text-, Design- oder Safe-Zone-QA.

## Workflow

### 1. Eingabemodus bestimmen

Genau einen Modus setzen:

- `theme`: ein Thema in zehn kommunikative Funktionen übersetzen.
- `ten_texts`: zehn Texte oder Briefings genau zehn Slots zuordnen.
- `ten_templates`: zehn Vorlagen source-preserving bearbeiten.

Bei `ten_templates` jede Vorlage nur dem zugeordneten Slot als Bildreferenz geben. Referenzen zwischen Slots nicht vermischen.

### 2. Factual Mode bestimmen

Factual Mode aktivieren bei Politik, Recht, Verwaltung, aktuellen Ereignissen, Budgets, Zahlen, Zitaten, Institutionen, historischen Tatsachen, Vorwürfen oder anderen extern prüfbaren Aussagen.

Dann [references/factual-visual-integrity.md](references/factual-visual-integrity.md) und [references/claim-ledger-schema.md](references/claim-ledger-schema.md) lesen. Vor der Bildproduktion `claim-ledger.json` anlegen und validieren:

```bash
python scripts/validate_claim_ledger.py claim-ledger.json
```

`unverified` und `blocked` dürfen nicht als faktischer sichtbarer Text verwendet werden.

### 3. Creative Direction und Designbindung festlegen

[references/creative-direction.md](references/creative-direction.md), [references/style-system.md](references/style-system.md), [references/design-reference-profile.md](references/design-reference-profile.md), [references/reference-design-dna.md](references/reference-design-dna.md), [references/typography-system.md](references/typography-system.md), [references/composition-library.md](references/composition-library.md) und [references/anti-patterns.md](references/anti-patterns.md) lesen.

Vor Slot 1 festlegen:

- Kommunikationsziel und Zielgruppe
- visuelle Stimme
- Foto-, Typografie-, Diagramm- oder abstrakte Strategie
- Typografiehierarchie
- Palette und Akzentlogik
- Informationsdichte
- Österreich-Kontextstrategie
- Branding-Modus
- explizite Anti-Ziele
- `design_reference_mode`
- `design_reference_profile`
- `style_anchor_assets`
- konkrete Designmerkmale, die in jeder Ausgabe sichtbar sein müssen

Standard ist immer:

- `design_system=civic_editorial_red_ivory`
- `design_lock=true`
- `design_required=true`
- `raw_photo_forbidden=true`
- `design_reference_mode=anchored`
- `design_reference_profile=austria-editorial-civic-v1`
- alle drei `style_anchor_assets` aktiv

Referenzen nur in Prinzipien übersetzen. Keine konkrete fremde Kampagne kopieren.

### 4. Zehn Slots planen

[references/series-dramaturgy.md](references/series-dramaturgy.md) und [references/production-plan-schema.md](references/production-plan-schema.md) verwenden.

Exakt zehn Slots anlegen. Jeder Slot braucht mindestens:

- Serienrolle
- exakten sichtbaren Text
- Claim-Verweise bei Factual Mode
- `render_strategy`
- Motiv und Layoutfamilie
- Fokus und Negativraum
- Dichte und Akzentstärke
- einen eigenständigen Einzelbild-Brief
- Alt-Text
- `design_required=true`
- `visible_text_required=true`
- `full_design_required=true`
- `raw_photo_forbidden=true`
- `design_variant` aus dem Referenzprofil
- `text_block_position`
- `photo_zone` oder grafische Inhaltszone
- `accent_elements`
- `design_brief` mit mindestens Typografie, Farbklima, Bildintegration und grafischem Signal

Plan validieren:

```bash
python scripts/validate_plan.py production-plan.json
```

Factual Mode:

```bash
python scripts/validate_plan.py production-plan.json --claims claim-ledger.json
```

Ein Hard Fail blockiert die Bildproduktion.

### 5. Finales Einzelbild direkt mit dem Bilderstellungstool erzeugen

[references/generation-contract.md](references/generation-contract.md) und [references/image-prompt-patterns.md](references/image-prompt-patterns.md) lesen.

Slot für Slot:

1. Nur den aktuellen Slot und seine erlaubten Bildreferenzen verwenden.
2. Exakt ein eigenständiges finales Social-Media-Motiv erzeugen.
3. Exakt den freigegebenen sichtbaren Text verlangen.
4. Zielseitenverhältnis und Komposition direkt im Bildauftrag festlegen.
5. Den Bildauftrag mit dem Pflichtsatz aus `image-prompt-patterns.md` als vollständig fertig gestaltete Grafik beginnen.
6. Die Referenz-DNA explizit in denselben Einzelbildauftrag schreiben: Ivory oder Creme, Signalrot, Graphit, große linksausgerichtete Grotesk-Typografie, obere Typografiezone, thematische Bildzone und sichtbares rotes grafisches Signal.
7. Exakte Textposition, Hierarchie, Zeilenumbrüche, Bildzone und `accent_elements` aus dem Slotplan nennen.
8. Keine freie Textfläche für späteren Einbau erlauben.
9. Die drei Stilanker nur als Designreferenz behandeln, nie als Inhaltsvorlage.
10. Mit `image_gen` genau ein Bild anfordern; `n=1` nur setzen, wenn das tatsächlich verfügbare Werkzeugschema dieses Argument anbietet.
11. Ergebnis sofort visuell prüfen.
12. Rohfoto, fehlende Headline, fehlendes Grafikdesign oder fehlende Referenz-DNA sofort als FAIL werten.
13. Bei PASS Slot akzeptieren und zum nächsten wechseln.
14. Bei FAIL nur diesen Slot gemäß [references/retry-policy.md](references/retry-policy.md) mit dem Bilderstellungstool korrigieren.

Kein Zwischenasset ist Pflicht. Das Bildtool erzeugt das Endmotiv direkt.

### 6. Text und Fakten nach jedem Bild prüfen

Jede sichtbare Zeichenfolge mit dem Plan vergleichen:

- Headline
- Eyebrow
- Subline
- Zahlen und Einheiten
- Namen
- Zitatzeichen und Zitattext
- kurze Quellenzeile, falls verwendet

Ein einziger falscher Buchstabe, eine erfundene Zahl oder ein zusätzliches Wort ist ein Hard Fail.

Bei langen Quellen keine winzige URL in das Bild zwingen. Quellen vollständig im begleitenden Quellenmanifest halten; im Bild nur eine kurze, vorab freigegebene Quellenkennung verwenden, wenn sie lesbar bleibt.

### 7. Design-QA und Master-QA

[references/art-direction-rubric.md](references/art-direction-rubric.md), [references/visual-qa.md](references/visual-qa.md) und [references/qa-report-schema.md](references/qa-report-schema.md) anwenden.

Zusätzlich immer prüfen:

- steht die Headline sichtbar und dominant im Bild
- wirkt das Ergebnis wie eine fertige Grafik und nicht wie ein Rohfoto
- sind Ivory oder Creme, Signalrot, Graphit und große Grotesk-Typografie als gemeinsame DNA erkennbar
- ist mindestens ein bewusstes rotes grafisches Signal integriert
- ist die Designsprache sichtbar an das aktive Referenzprofil angelehnt
- sind Divider, Farbklima, Typografiecharakter und grafische Akzente sauber integriert
- wurde kein exakter Beispielinhalt kopiert

Alle zehn Bilder einzeln prüfen und anschließend die Serienwirkung ohne Kontaktbogen-Datei beurteilen. Keine neue QA-Grafik erzeugen.

Falls Dateipfade verfügbar sind, technische Inspektion optional ausführen:

```bash
python scripts/inspect_outputs.py release/masters --count 10 --aspect-ratio 4:5
```

Die technische Prüfung darf keine Bilddatei verändern.

### 8. Plattform-Ausgabe und Sicherheitsbereiche planen

Immer [references/platform-safe-zones.md](references/platform-safe-zones.md) lesen. Wenn der Nutzer mehrere Plattformformate oder alle Social-Formate verlangt, zusätzlich [references/platform-delivery-schema.md](references/platform-delivery-schema.md) verwenden. Für Facebook-Mehrbildsets weiterhin [references/facebook-publication-strategy.md](references/facebook-publication-strategy.md) und [references/publication-plan-schema.md](references/publication-plan-schema.md) verwenden.

Bei plattformübergreifender Ausgabe `platform-delivery.json` separat vom Masterplan anlegen und validieren:

```bash
python scripts/validate_platform_delivery.py platform-delivery.json production-plan.json
```

Bei Facebook-Mehrbildsets zusätzlich `publication-plan.json` anlegen und validieren:

```bash
python scripts/validate_publication_plan.py publication-plan.json production-plan.json
```

Unterstützte Modi:

- `single`
- `pair`
- `trio`
- `quad`
- `gallery`
- `auto`

Weniger Bilder bevorzugen, wenn sie die Aussage vollständig tragen.

### 9. Plattformvarianten ebenfalls nur mit dem Bilderstellungstool erzeugen

Adaptionen für Facebook, Instagram, Stories, Reels oder TikTok niemals programmatisch croppen oder umformatieren. Jede Variante ist eine eigenständige Neu-Komposition innerhalb ihres Safe-Zone-Profils.

Für jede Publikationsdatei:

1. genau einen ausgewählten Master-Slot verwenden
2. Zielverhältnis im Bildtool neu komponieren
3. bei 1:1 den Text und die Bildhierarchie für Quadrat neu anordnen
4. bei 9:16 die obere, untere und rechte UI-Reserve aus dem Safe-Zone-Profil freihalten
5. bei 4:5, 1:1 und 9:16 Headline, Hero-Zahl, Quelle und Motivkern innerhalb der definierten Sicherheitsbereiche halten
6. Hero-Elementen mindestens 8 % optische Reserve und zentralen Motiven mindestens 12 % Crop-Reserve geben
7. Crop-Resilienz berücksichtigen
8. das aktive Designprofil und die Stilanker sichtbar beibehalten
9. nur das Bilderstellungstool verwenden
10. wieder genau ein Bild pro Aufruf, ohne nicht unterstützte Parameter
11. jede Datei separat visuell prüfen

Mehrbildmodus bedeutet mehrere getrennte Dateien, niemals ein Rasterbild.

### 10. Publication-QA

[references/publication-qa-schema.md](references/publication-qa-schema.md) verwenden.

Prüfen:

- Reihenfolge
- First-Frame-Stärke
- mobile Lesbarkeit
- Crop-Resilienz
- eigenständige Verständlichkeit
- keine Informationslücke in den ersten Bildern
- keine zentrale Aussage nur in späten Gallery-Slots
- Text- und Faktenidentität zum Master
- sichtbare Designkonsistenz zum aktiven Referenzprofil

Validieren:

```bash
python scripts/validate_publication_qa.py publication-qa.json publication-plan.json
```

### 11. Nur fehlerhafte Slots wiederholen

Bei Text-, Layout- oder Bildfehlern nur die betroffene Datei mit `image_gen` editieren oder neu erzeugen. Nie alle zehn Bilder neu erzeugen, wenn nur ein Slot fehlschlägt.

### 12. Abschluss

Nur freigeben, wenn:

1. exakt zehn eigenständige Masterbilder vorhanden und visuell PASS sind
2. Factual Mode keine ungeprüften Claims enthält
3. jeder sichtbare Text exakt ist
4. keine Collage oder Mehrfachdatei als Endbild vorliegt
5. keine Fake-Evidence oder ungefragtes Branding vorliegt
6. Serienvariation und Stilzusammenhalt PASS sind
7. die Designbindung an das aktive Referenzprofil sichtbar ist
8. alle angeforderten Plattformdateien einzeln neu komponiert und separat PASS sind
9. jede Plattformdatei ihr Safe-Zone-Profil erfüllt
10. bei `full_social_30` exakt 30 getrennte Enddateien vorhanden sind
11. keine alternative Bildproduktionsmethode verwendet wurde

## Regressionstest

Nach jeder Skill-Änderung ausführen:

```bash
python scripts/self_test.py
```

Der Test prüft Claims, Zehn-Slot-Plan, Safe-Zone- und Plattform-Delivery-Vertrag, Facebook-Publication-Plan und QA-Verträge. Er erzeugt bewusst keine Bilder; Bildproduktion bleibt exklusiv dem Bilderstellungstool vorbehalten.
