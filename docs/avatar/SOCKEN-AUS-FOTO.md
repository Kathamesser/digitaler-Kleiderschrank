# Eigene Socken aus einem Foto

Stand: 22.12.2026 · Christian/Claude(Laptop.Code) · erster Versuch

Frage von Christian (22.12.2026): Lässt sich die Schnittlogik der Sharely-Grundkleidung auf beliebige Socken anwenden, also Socken aus einem Bild ausschneiden und dem Avatar anziehen? Ja. Im Konfigurator gibt es dafür den Knopf „Socken aus Foto …“. Es sind keine Ankerpunkte von Hand nötig und kein KI-Modell.

## So funktioniert es

Eine flach liegende Socke ist ein plattgedrückter Schlauch: Die Vorderkante im Foto liegt am Bein vorne, die Hinterkante hinten, dazwischen genau eine Hälfte rund ums Bein. Jeder Punkt hat deshalb zwei Zahlen, die es im Foto und am Avatar gibt: **s** (Weg vom Bündchen über den Knick bis zu den Zehen) und **t** (Anteil rund herum, 0 vorne/oben auf dem Fuß, 1 hinten/Sohle).

1. **Freistellen:** Die Farben am Bildrand gelten als Untergrund (bis zu vier Farbgruppen). Vom Rand aus wird alles geflutet, was so aussieht oder ein weicher Schatten ist. Helle Muster innerhalb der Socke bleiben erhalten. Bilder mit transparentem Hintergrund werden direkt übernommen. Bei einem Paar wird eine Socke genommen, sie zählt für beide Füße.
2. **Ankerpunkte finden:** Die tiefste Einbuchtung des Umrisses ist der Knick am Spann. Davon gehen Schaft und Fuß ab. Das Bündchen ist das gerade abgeschnittene Ende, die Spitze das runde. Die Drehung des Fotos ist egal, die Fußrichtung auch.
3. **Schnittmuster auslegen:** Querlinien über Schaft, Ferse und Fuß werden zu Zeilen eines rechteckigen Bilds (Spalten t, Zeilen s).
4. **Anziehen:** Jeder Eckpunkt der Standardfigur bekommt einmal sein s und t (`fussVermessen()`, Attribut `socke`). Der Shader holt sich damit die Farbe aus dem Schnittmuster, auch die Zehenkappe. Weil alles an der Standardfigur festgemacht ist, wächst die Socke mit jedem Regler mit.
5. **Höhe aus dem Foto:** Fußlänge im Foto = Fußlänge am Avatar. Aus diesem Maßstab folgt, wie hoch der Schaft reicht, von der Sneakersocke bis zum Kniestrumpf (höchstens bis knapp unters Knie).

**Datenschutz:** Das Foto wird nur im Browser verarbeitet, nicht hochgeladen und nicht gespeichert. Nach dem Neuladen der Seite ist die Socke wieder weg.

## Welche Fotos gehen

| Geht | Geht noch nicht (es kommt eine Meldung) |
|---|---|
| Socke liegt flach, Fuß zeigt zur Seite (L oder schräg), in jeder Drehung | Socke liegt ganz gerade, ohne Knick |
| Einzeln oder als Paar mit Lücke dazwischen | Socken überdecken sich oder sind angeschnitten |
| Untergrund einfarbig oder mit leichter Maserung, mit weichem Schatten | Socke in fast derselben Farbe wie der Untergrund (weiß auf weiß) |

## Geprüft (22.12.2026, Chromium ohne Bildschirm)

- Christians gepunktete Vorlage (ursprüngliches Bild mit Hintergrund) und vier **gezeichnete** Testbilder: Kniestrumpf mit Ringeln, weißes Sportsocken-Paar, Rautenmuster auf Holz mit Fuß nach rechts, kurze graue Socke; dazu zwei stark gedrehte Bilder. **Echte Handyfotos sind noch nicht getestet.**
- Meldung statt falschem Ergebnis bei: gerader Socke, leerem Bild, weiß auf weiß, überdeckten und angeschnittenen Socken.
- Frau mit Gewicht +100, Mann mit Muskeln +100 und mit Gewicht −100.
- `skripte/grundkleidung_pruefen.cjs`: alle 60 Prüfungen bestanden, die Sharely-Socken sind unverändert.

## Bekannte Grenzen

- Beide Seiten der Socke zeigen dasselbe Foto. Schrift und Logos stehen deshalb auf einer Seite spiegelverkehrt.
- An der Ferse wird das Muster etwas gestreckt, wenn der Fuß im Foto flacher liegt als 90°.
- Schatten und Falten im Foto werden mit übernommen.
- Unter der langen Hose sieht man von der Socke nur den Teil unterhalb des Hosensaums.

## Dateien

- `Sharely_programm/frontend/src/avatar-editor/socken-foto.js`: Foto lesen, freistellen, vermessen, Schnittmuster
- `kleidung.js`: `sockenAusFoto(schnitt)`, `kappeMuster()`, Zweig „Eigene Socken“ im Shader
- `konfigurator.js`: Knöpfe und Meldungen

## Mögliche nächste Schritte

Echte Fotos testen; Schaftlänge zusätzlich von Hand einstellbar; Socken aus dem Kleiderschrank laden statt aus einer Datei; für schwierige Untergründe ein fertiges Freistell-Modell. Dasselbe Prinzip (Schlauch mit s und t) passt auch für Ärmel und Hosenbeine.
