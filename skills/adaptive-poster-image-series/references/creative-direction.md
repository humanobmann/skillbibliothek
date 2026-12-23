# Creative Direction

## Vor der Produktion entscheiden

1. Welche Aussage soll die Serie leisten?
2. Wer sieht sie in welcher Feed-Situation?
3. Welche visuelle Stimme passt zum Thema?
4. Welche Slots brauchen Fotografie, Typografie, Diagramm oder abstrakte Grafik?
5. Wie stark darf der rote oder sonstige Akzent werden?
6. Welche Informationsdichte ist mobil tragfähig?
7. Welche visuellen Klischees müssen vermieden werden?
8. Wie wird Österreich glaubwürdig gezeigt, ohne Symboltapete?
9. Welche Referenzprinzipien werden übernommen, ohne konkrete Kampagnen zu kopieren?
10. Gibt es aktive Stilanker und welches Designprofil leiten sie aus?

## Zielstil

Standard für politische und gesellschaftliche Serien:

- hochwertig, zeitgenössisch, redaktionell
- glaubwürdig statt werblich
- pointiert, aber nicht hysterisch
- starke, saubere Typografie
- viel bewusster Negativraum
- wenige präzise Gestaltungsmittel
- mobile Lesbarkeit vor dekorativer Komplexität
- sichtbare Variation ohne Stilbruch
- fertiges Grafikdesign statt Bild mit Leerfläche

## Standardprofil bei vorliegenden Stilankern

Wenn der Nutzer Bildbeispiele liefert und nichts Gegenteiliges sagt, standardmäßig folgendes Profil aktivieren:

- `design_reference_mode=anchored`
- `design_reference_profile=austria-editorial-civic-v1`

Dann gilt:

- obere helle Textbühne oder ruhiger linker Textbereich
- große rote oder schwarze Headline mit klaren Zeilenumbrüchen
- klarer dunkler Sekundärtext
- warmer glaubwürdiger Bildteil
- ein prägnanter roter grafischer Akzent
- publizierter Posterlook, nicht Moodboard

## Nicht automatisch annehmen

Nicht automatisch Partei-CI, Logos, Politikerporträts, Protestoptik, Akten, Geld, Krankenhausflure oder Handschläge einsetzen.

## Referenzstrategie

Referenzen in Prinzipien zerlegen:

- Farbtemperatur
- Kontrast
- Typografiedichte
- Bilddistanz
- Negativraum
- Formensprache
- Text-Bild-Verhältnis
- Rhythmus
- typografischer Held
- grafische Signatur

Nie fremden Text, Logo, Person, Claim oder konkrete Kampagnenkomposition kopieren.

## Designbindungsregel

Für jeden Slot vor dem eigentlichen Bildauftrag einen knappen Designfahrplan formulieren:

- Textbühne
- Fotobühne
- typografischer Held
- Sekundärtextblock
- roter Akzent
- zusätzliche grafische Klammer
- zentrale Ausschlüsse

## Render Strategy

Für jeden Slot bewusst eine `render_strategy` wählen:

- `photo_editorial`
- `typographic_editorial`
- `diagrammatic_editorial`
- `abstract_editorial`
- `provided_image_edit`
- `template_edit`

Unabhängig von der Strategie wird das finale Bild ausschließlich mit dem ChatGPT-Bilderstellungstool erzeugt oder bearbeitet.
