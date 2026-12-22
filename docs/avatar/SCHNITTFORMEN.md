# 3D-Schnittformen für den Avatar

Stand: 21.12.2026 · Christian/Claude(Laptop.Code) · Vorschlag; gebaut sind die fünf Formen der Grundkleidung

Grundlage sind die Kleidungsarten mit ihren Schnitten aus `docs/datenmodell/MASSEINGABE.md` (von Chris am 08.12. und 15.12.2026 festgelegt) und die Lagen 0–4 aus `GRUNDKLEIDUNG.md`.

## Zwei Bauweisen

- **Zweite Haut (ZH):** Das Teil besteht aus Dreiecken der Körperoberfläche, die ein paar Millimeter nach außen geschoben werden. Es passt bei jeder Figur, weil es dieselben Verformungen benutzt wie der Körper. Das geht nur bei Teilen, die eng anliegen. Längen (Ärmel, Hosenbein, Saum) sind einstellbar, deshalb reicht **eine** Vorlage für alle Längen.
- **Eigenes Modell (EM):** Das Teil wird in Blender modelliert, und ein Skript überträgt die 114 Formen des Körpers darauf. Nötig, sobald Stoff vom Körper absteht oder eine Lücke überbrückt, zum Beispiel zwischen den Beinen beim Rock. Das Übertragungsskript wird nur einmal gebaut und gilt dann für alle EM-Vorlagen.

## Tabelle (zugleich Checkliste)

Spalte „Stand“: ☐ = noch nicht gebaut, ☑ = Vorlage fertig und im Konfigurator geprüft. „Sharely-Outfit“ = mit der Grundkleidung gebaut (`GRUNDKLEIDUNG.md`). Wer eine Vorlage fertigstellt, setzt hier den Haken und ergänzt das Datum.

| Stand | # | Schnittform | Wird benutzt für (Kleidungsart · Schnitt) | Lage | Bauweise | Einstellbar statt eigener Vorlage | Zusätzlich nötig neben der Schnittform | Aufwand |
|---|---|---|---|---|---|---|---|---|
| ☑ 21.12.2026 (Sharely-Outfit) | 1 | **Unterhose** | Unterwäsche: Slip, Boxershorts | 1 | ZH | Beinlänge (Slip ↔ Boxer) | – | gering |
| ☑ 21.12.2026 (Sharely-Outfit) | 2 | **BH** | Unterwäsche: BH | 1 | ZH | – | – | gering |
| ☐ | 3 | **Unterhemd** | Unterwäsche: Unterhemd | 1 | ZH | wie 5 (ohne Ärmel) | – | gering |
| ☑ 21.12.2026 (Sharely-Outfit) | 4 | **Socken** | Unterwäsche: Socken | 1 | ZH | Schafthöhe (Sneaker- bis Kniestrumpf) | – | gering |
| ☑ 21.12.2026 (Sharely-Outfit) | 5 | **Oberteil eng** | T-Shirt, Tops, Pullover · tailliert | 3 | ZH | Ärmel ohne/kurz/3/4/lang · Länge normal/cropped · Rollkragen (Hals mit einschließen) | – | gering |
| ☐ | 6 | **Oberteil gerade** | T-Shirt, Tops, Pullover · gerade | 3 | ZH, Grenzfall | wie 5 | mehr Abstand zum Körper und an der Taille „aufgefüllt“, damit der Stoff gerade fällt. Sieht das schlecht aus, wird es ein EM | mittel |
| ☑ 21.12.2026 (Sharely-Outfit) | 7 | **Hose eng** | Hosen · skinny/slim, Leggings | 2 | ZH | Beinlänge lang/7/8/knielang/Shorts · Bundhöhe high/normal/tief | – | gering |
| ☐ | 8 | **Einteiler eng** | Einteiler · tailliert | 2+3 | ZH | Kombination aus 5 und 7 | – | gering (nach 5 und 7) |
| ☐ | 9 | **Oberteil oversize** | T-Shirt, Tops, Pullover · oversize | 3 | EM | Ärmel, Länge | Übertragungsskript · Abstand an Schultern und Bauch · Falten nur im Bild | hoch |
| ☐ | 10 | **Hemd / Bluse** | Tops mit Hemdkragen | 3 | EM (Kragen), Rest wie 5/6 | Ärmel lang/kurz | Kragen als eigenes kleines Teil · Knopfleiste nur im Bild | mittel |
| ☐ | 11 | **Hose gerade/weit** | Hosen · gerade, weit | 2 | EM | Beinlänge, Bundhöhe | Hosenbeine hängen unterhalb des Knies frei, folgen nur noch Hüfte und Oberschenkel | hoch |
| ☐ | 12 | **Rock eng** | Röcke · eng | 2 | EM | Länge in cm (Mini bis Maxi) | Stoff überbrückt die Lücke zwischen den Beinen · Bundhöhe | mittel |
| ☐ | 13 | **Rock ausgestellt/gerade** | Röcke · gerade, ausgestellt | 2 | EM | Länge in cm | Saumweite · Stoff hängt frei, folgt nur der Hüfte | mittel |
| ☐ | 14 | **Kleid** | Kleider · Etui, A-Linie, Empire, gerade | 3 | EM (Oberteil wie 5, Rockteil wie 12/13) | Länge in cm · Ärmel ohne/kurz/lang | Höhe der Taillennaht einstellbar (Empire = unter der Brust) · Rockteil je Schnitt eng (12) oder weit (13) | hoch |
| ☐ | 15 | **Einteiler weit** | Einteiler · gerade, weit (Overall, Latzhose) | 2+3 | EM | Beinlänge, Ärmel | Kombination aus 6/9 und 11 · Latz nur im Bild | hoch |
| ☐ | 16 | **Jacke** | Jacken · kurz, hüftlang (auch Blazer, Weste = ohne Ärmel) | 4 | EM | Länge kurz/hüftlang · Ärmel lang/ohne | genug Abstand, damit Lage 3 nicht durchsticht · Kragen/Revers als Teil · geschlossen dargestellt (offen erst später) | hoch |
| ☐ | 17 | **Mantel** | Jacken · lang/Mantel | 4 | EM | Länge | wie 16, plus Rockteil unterhalb der Hüfte wie 13 | hoch |
| ☐ | 18 | **Schuh flach** | Schuhe · Sneaker, Halbschuh, Sandale | – | EM | – | Sohle hebt den Avatar etwas an · Sandale = Bild mit Löchern (transparente Stellen) | mittel |
| ☐ | 19 | **Stiefel** | Schuhe · Stiefelette, Stiefel | – | EM | Schafthöhe | Schaftweite normal/weit/XL · Hosenbein „im Stiefel“ oder „über dem Stiefel“ entscheiden | mittel |
| ☐ | 20 | **Accessoires** | Accessoires | – | – | – | Vorschlag: erst nicht am Avatar zeigen, nur in der Liste. Später einzelne Teile (Mütze, Schal, Gürtel) als EM mit Befestigungspunkt am Körper | – |

Die Grundkleidung (Unterhose, BH, Socken, T-Shirt, Hose) braucht nur die Zeilen 1, 2, 4, 5 und 7. Sie hat feste Längen; die Spalte „Einstellbar“ kommt erst mit echten Kleidungsstücken, die Technik dafür (Säume als Höhen im Shader) ist aber dieselbe.

## Was bei allen eigenen Modellen (EM) dazukommt

1. **Übertragungsskript (einmalig):** überträgt die 114 Formen vom Körper auf das Kleidungsmodell und schreibt eine eigene GLB mit denselben Namen. Danach verformt sich jede Vorlage im Konfigurator wie der Körper.
2. **Durchstoß-Prüfung:** an den Extremwerten der Regler (bis Faktor 10) darf der Körper nicht durch die Kleidung kommen. Verdeckte Körperteile werden ausgeblendet, wie bei der zweiten Haut.
3. **Bildfläche (UV-Layout):** damit das Foto des Nutzers oder die Farbe auf das Modell passt, vorne und hinten getrennt.
4. **Ladezeit:** jede EM-Vorlage ist eine eigene Datei, geschätzt 0,5–2 MB. Geladen wird sie erst, wenn ein Teil dieser Form angezogen wird.
5. **Neubau:** wenn sich die Avatar-GLB ändert (neue Regler), muss das Übertragungsskript für alle EM-Vorlagen erneut laufen. Das geht auf Knopfdruck.

Es gibt keine Physik-Simulation, die Kleidung „fällt“ also nicht. Die Form ist fest modelliert und wächst nur mit dem Körper mit. Für eine Abschlussarbeit ist das ein vertretbarer Kompromiss.

## Vorschlag zur Reihenfolge

1. ~~**Grundkleidung (ZH):** 1, 2, 4, 5, 7.~~ Erledigt 21.12.2026, die Technik (Lagen, Ausblenden) steht.
2. **Restliche ZH:** 3, 6, 8. Danach lassen sich alle engen Teile darstellen.
3. **Erste EM mit Übertragungsskript:** 16 Jacke (häufig und Lage 4 wird getestet), dann 13 Rock ausgestellt und 18 Schuh flach.
4. **Weitere EM** nach Bedarf. Die Roadmap empfiehlt, mit 5–6 Vorlagen zu starten; mit Schritt 1–3 sind es schon mehr.

## Offene Punkte

- Wie kommt das Bild eines hochgeladenen Kleidungsstücks auf die Vorlage? Für den Anfang reicht vielleicht die Hauptfarbe aus dem Foto, das echte Foto ist ein eigenes Thema.
- Ob „Oberteil gerade“ (6) als zweite Haut gut genug aussieht, zeigt erst ein Test.
- Accessoires am Avatar: ja oder nein?
