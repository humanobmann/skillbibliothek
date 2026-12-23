# Platform Safe Zones and Delivery Contract v1

## Zweck

Diese Werte sind konservative interne Produktionsreserven für robuste Social-Media-Ausgaben. Sie sind **keine behaupteten offiziellen Safe Zones** von Meta, Instagram oder TikTok.

Wenn aktuelle Plattformdokumentation, reale UI-Tests oder ein konkreter Placement-Typ mehr Platz benötigen, gilt immer der größere Sicherheitsabstand.

## Verbindliche Masterformate

### Feed 4:5

- Canvas: 1080 x 1350 px
- Profil: `feed_4x5`
- äußerster technischer Rand: keine kritische Information innerhalb der äußersten 40 px
- kritischer Text links: mindestens 100 px
- kritischer Text rechts: mindestens 100 px
- kritischer Text oben: mindestens 100 px
- kritischer Text unten: mindestens 120 px
- empfohlener Hauptinhaltsbereich: x = 100 bis 980, y = 100 bis 1230
- Hero-Zahlen oder dominante Keywords: mindestens 8 % zusätzlicher optischer Freiraum
- Quelle vollständig innerhalb des sicheren Innenbereichs; Quellen, Namen, Zahlen, CTA oder Logos nie außerhalb des Hauptinhaltsbereichs
- zentrale Gesichter, Hände, Maschinen oder andere bedeutungstragende Motive: mindestens 12 % Crop-Reserve um den relevanten Motivkern

### Feed 1:1

- Canvas: 1080 x 1080 px
- Profil: `square_1x1`
- kritischer Inhalt innerhalb eines zentrierten 900 x 900 px Bereichs
- daraus resultierender Innenrand: 90 px an allen Seiten
- Quelle nicht näher als 90 px an den unteren Rand
- Hero-Zahlen oder dominante Keywords: mindestens 8 % zusätzlicher optischer Freiraum
- zentrale Motive: mindestens 12 % Crop-Reserve

### Story / Reel / TikTok 9:16

- Canvas: 1080 x 1920 px
- Profil: `vertical_9x16`
- linker Innenrand für kritischen Text: mindestens 90 px
- rechter UI-Reservebereich: mindestens 160 px
- obere Reserve: mindestens 288 px, entsprechend 15 %
- untere Reserve: mindestens 384 px, entsprechend 20 %
- kritische Text- und Quelleninformation bleibt innerhalb des verbleibenden zentralen Bereichs
- Hero-Zahlen oder dominante Keywords: mindestens 8 % zusätzlicher optischer Freiraum
- zentrale Motive: mindestens 12 % Crop-Reserve
- wenn ein Placement mehr UI überlagert, Reserve vergrößern

## Harte Regeln

1. Varianten werden neu komponiert. Kein automatisches Cropping oder bloßes Skalieren eines anderen Seitenverhältnisses.
2. Text darf nicht nur technisch innerhalb des Canvas liegen, sondern muss mit sichtbarer optischer Reserve gesetzt sein.
3. Headlines, Hero-Zahlen, Quellen und zentrale Motive dürfen keine Schnittkante berühren.
4. Bei Faktenmotiven darf eine Quellenzeile nie in eine unsichere UI-Zone verschoben werden.
5. Ein Motiv ist erst freigabefähig, wenn die konkrete Ausgabe visuell gegen ihr Safe-Zone-Profil geprüft wurde.
6. Safe-Zone-Konformität ist ein Release-Gate, kein optionaler Gestaltungshinweis.

## Cross-Platform-Ausgabe

Wenn der Nutzer Facebook und Instagram plus Story/Reel/TikTok oder sinngemäß `alle Social-Formate` verlangt, gilt `delivery_mode=full_social_30`.

Dann entstehen aus zehn Master-Slots exakt 30 getrennte Enddateien:

- 10 x `feed_4x5`
- 10 x `square_1x1`
- 10 x `vertical_9x16`

Keine der 20 Adaptionen ist ein automatischer Crop des 4:5 Masters.

## Dateinamen

Pro Slot:

- `01-feed-4x5.png`
- `01-square-1x1.png`
- `01-vertical-9x16.png`

bis Slot 10.

## Politische und faktische Inhalte

Safe Zones ändern keine Fakten- oder Quellenanforderungen. Factual Mode, Claim Ledger, sichtbarer Text und Quellenkennzeichnung bleiben für jede Variante identisch verbindlich.
