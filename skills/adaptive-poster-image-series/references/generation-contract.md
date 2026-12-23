# Image Tool Only Generation Contract

## Exklusiver Produktionsweg

Jede finale Bilddatei ausschließlich mit dem normalen ChatGPT-Bilderstellungstool `image_gen` erzeugen oder bearbeiten.

Nicht für Bildproduktion verwenden:

- SVG oder Vektor-Renderer
- HTML oder Canvas
- Python oder PIL
- Inkscape
- Adobe, Photoshop, Express oder Firefly
- andere Bildgeneratoren oder externe Renderer
- programmgesteuertes Cropping, Beschriften, Resizing oder Compositing

Skripte dürfen nur Textdaten und vorhandene Dateien prüfen.

## Designvertrag

Vor jedem Bildaufruf [reference-design-dna.md](reference-design-dna.md) anwenden.

Jede Ausgabe muss bereits das fertige Poster sein. `image_gen` darf nicht nur ein Basisfoto, Hintergrundbild oder eine Textzone für spätere Bearbeitung liefern.

Standardmäßig gilt:

- `design_lock=true`
- `design_required=true`
- `raw_photo_forbidden=true`
- `visible_text_required=true`
- `full_design_required=true`

## Pro Aufruf

1. Exakt einen Slot bearbeiten.
2. Exakt ein Bild erzeugen oder editieren: `n=1`.
3. Nur die diesem Slot zugeordneten Referenzbilder verwenden.
4. Andere Slots nicht im Bildauftrag erwähnen.
5. Eine einzige, eigenständige Endkomposition verlangen.
6. Exakten sichtbaren Text aus dem Produktionsplan angeben.
7. Exakte Textposition, Hierarchie und Zeilenumbrüche angeben.
8. Die Referenz-DNA explizit in den Bildauftrag schreiben.
9. Mindestens ein sichtbares grafisches Gestaltungsmittel verlangen.
10. Zielseitenverhältnis direkt anfordern.
11. Keine erfundenen Logos, Dokumente oder Beweismittel zulassen.
12. Ergebnis unmittelbar visuell prüfen.

## Referenzisolation

Bei zehn hochgeladenen Vorlagen gilt strikt Quelle 1 zu Slot 1, Quelle 2 zu Slot 2 usw. Niemals mehrere Vorlagen gleichzeitig an einen Einzelbild-Aufruf geben, außer der Nutzer verlangt ausdrücklich eine echte Kombination innerhalb desselben Motivs.

Die drei freigegebenen Stilbeispiele definieren nur die Design-DNA. Ihre Texte, Personen, Flaggen, Landschaften und konkreten Bildinhalte nicht automatisch reproduzieren.

## Textfehler

Falsche Buchstaben, erfundene Wörter, vertauschte Zahlen, schlechte Umlaute oder zusätzliche Schrift sind Hard Fail.

Korrektur ausschließlich mit `image_gen`:

1. vorhandenes Bild als Editierziel verwenden
2. nur die konkrete fehlerhafte Textstelle benennen
3. restliche Komposition unverändert verlangen
4. Ausgabe erneut vollständig prüfen

Wenn zwei Textkorrekturen scheitern, denselben Slot mit vereinfachter Typografie neu erzeugen. Keine externe Textüberlagerung verwenden.

## Hard Fail

- Rohfoto oder reines Hintergrundbild
- freigelassene Textzone statt fertiger Typografie
- sichtbare Headline fehlt
- grafisches Editorialdesign fehlt
- Referenz-DNA nicht erkennbar
- Collage oder Multi-Panel
- mehrere Slots in einer Datei
- falscher sichtbarer Text
- Fake-Evidence
- ungefragtes Branding
- grobe Anatomie- oder Objektfehler
- irreführende visuelle Schuldzuweisung
- generischer KI-Werbelook
- unlesbare mobile Typografie
