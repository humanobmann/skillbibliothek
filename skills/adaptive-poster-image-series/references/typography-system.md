# Typography System for Image-Tool Rendering

## Grundsatz

Die finale Typografie wird direkt vom normalen ChatGPT-Bilderstellungstool im Endbild erzeugt. Kein externer Textlayer und kein SVG-Fallback.

Typografie ist in diesem Skill ein verpflichtender Bestandteil des finalen Designs, nicht ein späterer Zusatz.

## Referenzhierarchie

Standardmäßig an der freigegebenen Referenz-DNA orientieren:

1. kleinerer Kicker oder erste Headline-Zeile in Signalrot
2. sehr große Hauptphrase oder großes Schlüsselwort in Signalrot oder Ink
3. kompakte Subline in dunklem Graphit
4. kurze Quellenkennung nur wenn notwendig

Moderne fette Grotesk-Typografie verwenden. Keine dekorative Display-Schrift, keine Serifenschrift als Standard und keine Effekt-Typografie.

## Position

Bei 4:5 normalerweise:

- Textblock linksbündig
- linker Rand ungefähr 7 bis 9 Prozent
- oberer Rand ungefähr 6 bis 9 Prozent
- Haupttypografie im oberen Drittel bis oberen 45 Prozent
- große Hauptphrase darf 50 bis 85 Prozent der nutzbaren Breite einnehmen
- Bild und Grafik dürfen die untere Textkante dynamisch berühren, Text aber nicht überdecken

## Headline-Regeln

1. Headline ist sichtbar und dominant.
2. Normalerweise ein bis drei Zeilen, vier nur wenn unvermeidbar.
3. Bewusste Zeilenumbrüche aus `headline_lines` exakt übernehmen.
4. Keine automatische Silbentrennung verlangen.
5. Kein winziger Headline-Block über einem dominanten Foto.
6. Keine 3D-, Neon-, Outline-, Grunge- oder Schlagschatten-Schrift als Standard.
7. Text nicht in perspektivisch verzerrte Flächen zwingen.

## Textmenge

Je weniger Text, desto höher die Chance auf perfekte Darstellung. Bei frei entwickeltem Content lieber auf mehrere Slots verteilen.

Bei vom Nutzer vorgegebenem Text nichts still kürzen. Wenn die Menge problematisch ist, Bildanteil reduzieren und der Typografie mehr Raum geben.

## Pflicht

Fehlende sichtbare Headline, bloß freigelassene Textzone oder Rohfoto ohne fertig integrierte Schrift sind Hard Fail.

## Text-QA

Nach jeder Ausgabe Wort für Wort und Zeichen für Zeichen kontrollieren:

- Umlaute
- Bindungen
- Zahlen
- Prozentzeichen
- Kommas und Punkte
- Namen
- Anführungszeichen
- Quellenkennung

Ein Fehler bedeutet Retry mit dem Bilderstellungstool.
