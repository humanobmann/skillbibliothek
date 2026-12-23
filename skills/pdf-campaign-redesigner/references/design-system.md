# SPÖ Sektion VII - logo-freies Editorial-Dossier-Designsystem

Diese Regeln sind verbindlich für optimierte PDFs. Sie sind aus dem hochgeladenen SPÖ-Sektion-VII-Designsystem verdichtet und für A4-Dossiers priorisiert.

## Haltung

- Ruhig, erwachsen, publizistisch belastbar; eher Hintergrundanalyse als Parteibroschüre.
- Lesbarkeit vor Effekt; Inhalt führt, Gestaltung strukturiert.
- Eine Idee pro Seite oder Abschnitt; Weißraum ist Teil der Argumentation.
- Belegbarkeit muss sichtbar sein: Quellenzeilen, Tabellenfußnoten und Statuslabels sind Pflichtbestandteile.
- Keine Dekoration ohne Funktion: keine Verläufe, Schatten, Cartoon-Icons, Clipart, runde Marketing-Karten, Wasserzeichen.
- Logo-frei: kein Logo, Signet, Emblem, Monogramm, Ersatzzeichen oder Logo-Platzhalter auf PDF-Seiten, Tabellen, Grafiken, Kopf-/Fußzeilen.

## Farbrollen

Verwende Token statt loser Hex-Werte.

| Rolle | Token | Wert | Einsatz |
|---|---|---:|---|
| Papier | `--paper` | `#FBFAF8` | Grundfläche |
| Panel | `--paper-panel` | `#F4F1ED` | Faktenbox, Karten |
| Panel tief | `--paper-deep` | `#ECE7E1` | dezente Struktur |
| Text primär | `--ink` | `#16110F` | Fließtext, Headlines, Achsen |
| Text sekundär | `--ink-2` | `#4A4441` | Sekundärtext |
| Text gedämpft | `--ink-3` | `#8A8380` | Captions, Quellen |
| Akzentrot | `--red` | `#E42612` | Kicker, Regeln, Kapitelnummern, eine Kernaussage |
| Risikorot | `--red-deep` | `#9C1608` | STOP, Risiko, Sperre |
| Risiko-Wash | `--red-wash` | `#FCF1EF` | Risikobox-Hintergrund |
| Hairline | `--hairline` | `#E2DCD6` | Tabellenlinien, Kartenrahmen |

Rot nie als großflächigen Hintergrund hinter Lauftext nutzen. Rot markiert Kanten, Kicker, Regeln und eine zentrale Aussage. Risiko-Rot bleibt exklusiv für Warnungen/Sperren.

## Typografie

- Dossier-Titel: Source Serif 4 / Georgia / Times, 40 pt, 600, line-height 1.04. Optional Area nur für Titelzeile, wenn legal verfügbar.
- Kapitelnummer: Inter/system-ui, 13 pt, 700, getrackt, Versal, Rot.
- Kapitel-Titel: Serif, 26 pt, 600.
- H2: Serif, 18 pt, 600.
- H3: Sans, 12 pt, 700.
- Eyebrow/Kicker: Sans, 8.5 pt, 600, getrackt, Versal, Rot.
- Lead: Serif, 13 pt, line-height 1.5, max. 62 Zeichen.
- Fließtext: Serif, 10.5 pt, line-height 1.55, max. 70 Zeichen.
- Captions, Quellen, Fußnoten: Sans, 8.5 pt, gedämpft.
- Tabellen: Kopf Sans 8.5 pt 700 Versal; Zellen Sans 9.5 pt; Zahlen rechtsbündig mit tabular nums.

Keine Fontdateien ausgeben oder in Skills/Artefakten teilen. Webfonts sind optional; Fallbacks müssen das Layout tragen.

## Layout

- Format: A4 Hochformat, 210 x 297 mm, print-first.
- Ränder: oben 22 mm, unten 20 mm, innen 24 mm, außen 20 mm.
- Satzspiegel: 166 x 255 mm.
- Hilfsraster: 12 Spalten, 5 mm Gutter; Lauftext primär links, Randnotizen rechts.
- Basislinie: ca. 16.5 px; Tabellen/Figuren/Callouts nicht zerreißen.
- Seitentypen: Titel, Inhalts-/Statusseite, Kapitelauftakt, Standardseite, Belege/Tabellen, Infografikseite, Quellenapparat, Schlussseite.
- Inhaltsseiten erhalten Running Head, Kolumnentitel und Seitenzahl; Titel-/Schlussseite nicht.

## Komponenten

- Faktenbox: Panel, dunkle linke Kante, Label `FAKT`.
- Zitatbox: rote linke Kante, kurze belegte Zitate; keine unbelegten Redezitate.
- Risikobox: Risiko-Wash, tiefrote Kante, Label `RISIKO` oder `STOP`.
- Prüfpunkt: Hairline-Rahmen, Label `PRUEFEN`.
- Jede datentragende Karte: Status-Chip -> Titel -> Inhalt -> Quellenzeile.
- Status nie nur über Farbe kommunizieren; immer Textlabel verwenden.

## Tabellen

- Roter 2-pt-Kopfstrich; Hairline-Zeilen; dezente Zebra-Zeilen.
- Werte rechtsbündig; Quellenkürzel in eigener Spalte, Auflösung im Quellenapparat.
- Tabellenwand vermeiden. Tabellen nur dort, wo Vergleich/Prüfung dadurch schneller wird.
- Tabellen immer mit Caption und Quellen-/Standzeile.

## Infografiken

Infografiken sind Beweismittel, keine Deko. Erlaubt:

- horizontale Balken, Zeitachsen, Prozessdiagramme, Vergleichsmatrizen, Risikoraster, Belegfluss, Akteurskarten, Quellenlandkarten.
- Ink + ein Rot-Akzent + warme Graustufen; max. 4 Serienfarben.
- Zahl direkt am Element, nicht nur in Legende.
- Jede Grafik mit Titel, Aussage, Quellenzeile, Stand-Datum.

Verboten:

- 3D, Verläufe, Drop-Shadows, Cartoon-Icons, Clipart, dekorative Kreise, Donuts als Hauptbeweis, mehrteilige Tortendiagramme, Farbe ohne Textlabel.

## PDF-Export

- Hintergrundgrafiken aktiv, 100 %, A4, print-color-adjust exact.
- Schriften einbetten, wenn legal und technisch möglich.
- Tagged PDF/PDF-UA nur behaupten, wenn Lesereihenfolge und Tags geprüft sind.
- Vor Abgabe rendern und visuell prüfen: keine Überläufe, keine abgeschnittenen Zahlen, keine verwaisten Headlines, keine zerbrochenen Tabellen.
