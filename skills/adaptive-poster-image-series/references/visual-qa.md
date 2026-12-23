# Visual QA

## Grundsatz

Jede tatsächliche Endausgabe einzeln ansehen. Kein JSON, Score oder Dateitest ersetzt die visuelle Prüfung.

## Hard Gates pro Bild

- genau ein eigenständiges Bild
- vollständig fertig gestaltetes Editorialposter
- sichtbare Headline vorhanden
- kein Rohfoto oder bloßes Hintergrundbild
- keine freie Textzone für späteren Einbau
- Referenz-DNA aus Ivory oder Creme, Signalrot, Graphit und großer Grotesk-Typografie sichtbar
- mindestens ein bewusstes rotes grafisches Signal integriert
- thematischer Bild- oder Grafikinhaltsbereich sauber in die Gestaltung eingebunden
- keine Collage, kein Grid, kein Multi-Panel
- sichtbarer Text exakt
- Zahlen, Namen und Zuordnungen exakt
- keine zusätzlichen erfundenen Wörter
- kontrollierter deutscher Zeilenumbruch
- keine abgeschnittene Typografie
- mobile Lesbarkeit
- ausreichender Kontrast
- sichere Innenränder gemäß aktivem Safe-Zone-Profil
- Hero-Zahl oder dominantes Keyword mit mindestens 8 % optischer Reserve
- zentraler Motivkern mit mindestens 12 % Crop-Reserve
- Quellenzeile vollständig innerhalb des sicheren Bereichs
- keine automatische Crop-/Resize-Adaption als finale Plattformvariante
- klare Hierarchie
- professionelle Typografiewirkung
- Motiv passt zur Aussage
- glaubwürdige Anatomie und Objekte
- keine Fake-Evidence
- keine unbelegte visuelle Schuldzuweisung
- kein ungefragtes Branding
- kein generischer KI-Werbelook
- keine Symbolüberladung
- eigenständig innerhalb der Serie
- publizierbare Gesamtwirkung

## Designvergleich mit Stilankern

Bei jeder Ausgabe nur die Gestaltung mit den Stilankern vergleichen:

- ähnliche Typografieproportion
- ähnliche Ruhe im hellen Textbereich
- ähnliche Dominanz von Rot und Graphit
- ähnliche Klarheit der Text-Bild-Trennung
- ähnlicher hochwertiger redaktioneller Finish

Nicht verlangen, dass derselbe Inhalt, dieselbe Szene oder dieselbe Flaggen-, Familien- oder Landschaftsdarstellung vorkommt.

## Zeichenprüfung

Bei jedem Bild Text bewusst zoomen und abgleichen:

1. Eyebrow
2. Headline
3. Subline
4. Zahlen und Einheiten
5. Namen
6. Zitat
7. Quellenkennung

Besonders auf Umlaute, `ss`, Prozentzeichen, Kommata und Zahlendreher achten.

## Mobile QA

Bild als kleine Feedansicht beurteilen, ungefähr entsprechend 360 CSS px Breite:

- Headline sofort erfassbar
- Hauptmotiv klar
- rote Signalführung noch erkennbar
- kleine Texte noch lesbar
- keine konkurrierenden Blickpunkte
- keine für das Verständnis notwendigen Mikrodetails

## Serien-QA ohne Kontaktbogen-Datei

Alle zehn akzeptierten Bilder nacheinander beziehungsweise in der vorhandenen UI vergleichen. Keine neue Kontaktbogen-Grafik erzeugen.

Prüfen:

- funktionale Layoutvariation
- gemeinsame Ivory-Rot-Graphit-Design-DNA
- stabile Typografieproportion
- visuelle Rhythmik
- keine Near-Duplicates
- kein schleichender Farb- oder Dunkelheitsdrift
- keine zehn identischen Fotoideen
- Hook und Schluss klar verschieden
- Stilanker bleiben als Designreferenz erkennbar

## Plattform-Safe-Zone-QA

Vor Freigabe jede konkrete Datei gegen [platform-safe-zones.md](platform-safe-zones.md) prüfen.

- 4:5 bei 1080 x 1350: mindestens 100 px links/rechts, 100 px oben, 120 px unten für kritischen Text; keine kritische Information innerhalb der äußersten 40 px.
- 1:1 bei 1080 x 1080: kritischer Inhalt innerhalb des zentrierten 900 x 900 px Bereichs.
- 9:16 bei 1080 x 1920: mindestens 90 px links, 160 px rechts, 288 px oben, 384 px unten für kritische Information.
- Diese Werte sind interne konservative Produktionsreserven und dürfen nicht als offizielle Plattform-Safe-Zones bezeichnet werden.
- Bei stärkerer UI-Überlagerung oder konkretem Placement immer den größeren Abstand verwenden.

## Facebook Bundle QA

Bei Mehrbildsets zusätzlich:

- Bild 1 ist der stärkste Einstieg
- jedes Bild funktioniert allein
- Reihenfolge ergibt Sinn
- die ersten Bilder enthalten bereits den wesentlichen Kern
- bei 1:1 liegen zentrale Inhalte ausreichend weit vom Rand
- kein später Slot ist für die Korrektheit der ersten Bilder zwingend notwendig
- Referenz-DNA bleibt bei der Neu-Komposition erhalten
