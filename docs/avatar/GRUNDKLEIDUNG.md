# Sharely-Grundkleidung am Avatar

Stand: 21.12.2026 · Christian/Claude(Laptop.Code)

Der Avatar im Konfigurator ist nicht mehr nackt. Er trägt Sharely-Grundkleidung, die bei **jeder** Reglerstellung passt. Für sie gibt es keine Passform-Ampel, weil sie nie zu eng oder zu weit sein kann.

## Entscheidungen (Christian, 21.12.2026)

| Was | Entscheidung |
|---|---|
| Standard ohne Auswahl | Männlich und neutral: Unterhose. Weiblich: Unterhose und BH. |
| Knopf „Standardoutfit“ | Zieht T-Shirt, Hose und Socken an, für alle Geschlechter gleich. Für Leute, die den Avatar nicht speziell einkleiden, aber auch nicht in Unterwäsche lassen wollen. |
| Eigenschaften | Keine Materialien, keine Größen, keine Passform-Daten: reine Sharely-Muster. |
| Aussehen | Vorlagen von Christian: beiges T-Shirt mit Schriftzug „Sharely“ vorne und Schaf-Logo hinten, navyblaue Hose (eng, Skinny), grüne Socken mit hellen Punkten (statt Schuhen), weiße Boxershorts, weißer BH. |
| Bauweise | „Zweite Haut“ statt eigener 3D-Modelle oder MakeHuman-Kleidung. Grundsatz: Es gibt genau einen Avatar, die Kleidung liegt als Schicht darauf, nie ein Avatar je Outfit. |
| Lagen | 0 Haut · 1 Unterwäsche, BH, Socken · 2 Hose, Rock · 3 Shirt, Top, Kleid, Pullover · 4 Jacke, Mantel. Das Shirt hängt über dem Hosenbund. |
| Aufbau bleibt ganz | Ein Kleidungsstück ist nie an einer Stelle abgetrennt und ändert nie seinen Aufbau (Christian, 21.12.2026, nach dem ersten BH: Träger sprang unter der Schulter zur Seite, Mitte war anders verbunden). Jedes Teil besteht aus festen Bausteinen, die immer aneinander anschließen; eine Grenze (z. B. vorne/hinten) darf nie mitten durch einen Baustein laufen und dort Breite oder Lage ändern. Geprüft mit `skripte/grundkleidung_pruefen.cjs`. |
| Form aus der Vorlage | Regel „Schnittmaske mit Ankerpunkten“ (Christian, 21.12.2026): Die Form eines Teils steht nicht im Code, sondern kommt 1:1 aus dem Vorlagenbild. Das Foto wird **formtreu** auf die Vorderansicht der Standardfigur gelegt (Christian, 21.12.2026: Form des Bildes beibehalten, nur wenig strecken): in der Höhe mit festem Maßstab ab einem Höhenanker (BH: Bügel unten → knapp unter der Brust), quer monoton gestreckt zwischen wenigen Querankern (BH: Mitte, Körbchenmitte, Seitenflügel → Seitennaht). Waagerechte Linien bleiben gerade, nichts wird zerschnitten. Was das Foto nicht zeigt (Träger über die Schulter, Band hinten), ergänzt eine feste Regel mit den Anschlusswerten aus der Maske. Kein eigenes KI-Modell nötig; später können fertige Modelle das Freistellen und das Finden der Ankerpunkte übernehmen. Ein neuer BH mit anderem Aufbau = neues Foto + Ankerpunkte, kein neuer Code. Bisher nur der BH; die anderen Teile können folgen. |
| Regel für später | Zwei Teile mit derselben Lage an derselben Körperregion gehen nicht gleichzeitig (Pulli auf Pulli, Pulli auf Shirt wird abgelehnt). Jacke und Mantel dürfen über Shirt oder Pulli. |

Welche weiteren Schnittformen das Projekt braucht und welche schon fertig sind: `SCHNITTFORMEN.md`.

Eigene Socken aus einem Foto statt der Sharely-Socken (Christian, 22.12.2026): `SOCKEN-AUS-FOTO.md`.

## So funktioniert die „zweite Haut“

1. **Eine Hülle aus der Körperoberfläche.** `kleidung.js` legt ein zweites Mesh an, das **dieselben Daten** wie der Körper benutzt (Eckpunkte, Morph Targets, UV), nur ohne Kopf und Hände. Die Morph-Werte teilt es sich mit dem Körper, also verformt es sich bei jedem Regler exakt mit, auch bei sehr großen Werten (einige Targets laufen bis Faktor 10). Speicher und Ladezeit kostet das fast nichts.
2. **4 mm nach außen.** Im Vertex-Shader wird jeder Punkt der Hülle um 4 mm entlang der Oberflächenrichtung nach außen geschoben, damit die Kleidung über der Haut liegt.
3. **Wer liegt wo, entscheidet der Shader.** Für jeden Bildpunkt prüft der Fragment-Shader anhand der Position auf der **Standardfigur** (vor allen Reglern), welches Kleidungsstück dort liegt, z. B. „unter der Taille und über dem Knöchel = Hose“. Es gewinnt das angezogene Teil mit der höchsten Lage. Liegt dort nichts, wird die Hülle nicht gezeichnet. Weil die Grenzen auf der Standardfigur festgelegt sind, wandern sie bei jeder Figur mit (der Saum bleibt am Knöchel, auch bei 220 cm).
4. **Haut darunter ausblenden.** Derselbe Shader-Teil steckt auch im Material der Haut: Wo Kleidung liegt, wird die Haut nicht gezeichnet. So kann sie bei extremen Reglern nicht durch die Kleidung stechen.
5. **Shirt mit eigener Hülle** (Christian, 22.12.2026). Das Shirt liegt nicht auf der 4-mm-Hülle, sondern auf einer zweiten Hülle, die `formAnpassen()` nach jeder Regleränderung aus der verformten Figur berechnet (auf dem Prozessor, höchstens einmal je Bild, nur wenn das Shirt an ist):
   - Boden sind die Dreiecke der Haut darunter: Jeder Punkt liegt über seinem Hautpunkt, entlang der Oberflächenrichtung. Abstand am Rumpf 1 cm, auf Schultern (Fläche zeigt nach oben) und Ärmeln 0,5 cm, fließend dazwischen. So bleiben Brust, Zwischenraum und Abfall unter der Brust sichtbar.
   - Schutzregel für enge Mulden (Achsel, Unterbrustfalte, zwischen großen Brüsten): In 16 Schritten rückt ein Punkt nach außen, wenn seine Nachbarn im Mittel weiter außen liegen, nur entlang der Oberflächenrichtung. Breite Formen bleiben, enge Falten werden leicht überspannt („im Zweifel lieber etwas weiter weg oder gestreckt“, Christian).
   - Doppelte Punkte an Textur-Nähten der GLB zählen als einer, damit die Fläche nicht aufreißt; die Lichtrichtungen werden über die Nachbarn weich gemacht.
   - Verworfen (Christian, 22.12.2026: „viel zu aufgebläht“): ein erster Versuch mit 1,2–1,6 cm Abstand, Querschnitten als konvexer Hülle und geradem Fall unter der Brust.
   - **Lagenkette** (Christian, 22.12.2026): Boden für das Shirt ist die äußerste angezogene Lage darunter, nicht die Haut. Brust: Haut →1 cm→ BH-Körbchen →1 cm→ Shirt (Körbchen zum Rand hin auf 4 mm dünner). Band und Träger: Haut →4 mm→ BH →1 cm bzw. 0,5 cm→ Shirt. Bund: Haut →4 mm→ Hose →1 cm→ Shirt. Bauch: Haut →1 cm→ Shirt. Hüfte: Haut →4 mm→ Unterhose = Hose (gleiche Höhe, kein Unterhosenrand). Der Boden wird über die Nachbarn weich gemacht, BH-Kanten scheinen als sanfte Kontur durch. Werte: `POLSTER` (6 mm über die 4 mm hinaus) und `POLSTER_RAND` (1 cm Auslauf) in `kleidung.js`; das Polster je Eckpunkt rechnet `polsterBerechnen()` aus der BH-Maske (Körbchen = Maske oberhalb des Bands, weichgezeichnet). Das Polster gilt nur als Unterlage für das Shirt; gezeichnet wird der BH mit 4 mm.
   - **Herabhängen unter der Brust, 90°-Regel** (Christian, 22.12.2026): Mit y als Senkrechte nach unten geht das Shirt ab der Brustspitze nicht mehr enger zum Körper als 90°, es fällt höchstens senkrecht, bis es wieder auf den normalen Abstand zur Haut trifft (z. B. Bauch). Gerechnet je senkrechtem 1-cm-Streifen vorne; zur Seite fällt der „Vorhang“ höchstens 45° ab, die Verschiebung wird weich gemacht und läuft an den Flanken aus. Parameter `HANG` = 0 (wie weit es je Meter trotzdem zurück dürfte; später je Material, weicher Stoff etwas mehr).  Verworfen: Mulde auffüllen (reichte bei großer Brust nicht), Verschieben entlang der Oberflächenrichtung (blähte die Seiten auf).
   - **Kollisionsregel „untere Lage vor Shirt“** (Christian, 22.12.2026, gilt für alle Kleidungsstücke): Der BH liegt über der Haut, das Shirt über dem BH. Kommt ein Shirt-Punkt der Oberfläche darunter (äußerste angezogene Lage nach der Lagenkette, sonst Haut) näher als 6 mm oder liegt dahinter, wird er entlang deren Oberflächenrichtung darüber geschoben, im Zweifel mit kleiner Wölbung. Auch Punkte bis 3,5 cm seitlich zählen (abnehmend), damit gedehnte Dreiecke nicht zwischen ihren Ecken durchstechen. Suche über ein Raster aus 3,5-cm-Würfeln. Für Jacke über Shirt usw. gilt dieselbe Regel mit dem Shirt als Unterlage.
   - **BH formt die Brust unter dem Shirt** (Christian, 22.12.2026): Über dem BH richtet sich das Shirt nach einem gepolsterten, glatten Körbchen, nicht nach der Haut (`bhFormRechnen()`, `BH_FORM`): Polster (`POLSTER`, `POLSTER_RAND`) plus Taubin-Glättung, die die Nippel größtenteils verschwinden lässt; das Shirt nimmt dort auch die Richtung dieser Fläche. Damit sich der BH sichtbar abhebt, wird der Boden nur einen Schritt weich gemacht (vorher drei) und die Licht-Richtung des Shirts über dem BH nur zwei Schritte (sonst sechs). **Der BH selbst wird unverändert gezeichnet** (4 mm über der Haut, Aussehen wie online; Christian: „Aussehen der online Version nehmen und mit dem Verhalten beim Shirt kombinieren“). Das Körbchen-Polster wirkt also nur als Unterlage für das Shirt. Ein Zusammenschieben der Brüste wurde ausprobiert und wieder entfernt („sieht nicht so gut aus“).
   Die Haut wird nur noch unter Unterwäsche und Hose ausgeblendet; unter dem Shirt bleibt sie, weil der Stoff Abstand hat.
6. **Säume als Linien.** Weil die Grenzen pro Bildpunkt berechnet werden, sind Säume gerade Linien und nicht an die Dreiecke gebunden. An jeder Kante liegt eine dünne dunklere Nahtlinie, unter dem Shirt-Saum ein leichter Schatten auf der Hose.

### Körperteile

Beim Laden teilt `kleidung.js` jeden Eckpunkt einmal in Rumpf (mit Hals und Beinen), Arm, Hand, Kopf oder Fuß ein (Attribut `teil`). Kopf, Hände und Füße sind in der GLB eigene, nicht verbundene Stücke. Die Arme sind alles hinter der Achselnaht (quer zum Oberarm, 3,5 cm unterhalb des Schulterpunkts), was nah am Ober- oder Unterarm liegt und mit dem Ellbogen zusammenhängt. So schneidet der Ärmel nur den Arm und nicht die Seite des Rumpfs.

### Grenzen der Teile (Standardfigur, Höhen aus `messpunkte.json`)

| Teil | Lage | Bereich |
|---|---|---|
| Unterhose | 1 | Taille − 3,5 cm bis Schritt − 8,5 cm, Bund 3 cm grau |
| BH | 1 | Vorne aus der Schnittmaske `bh_maske.png` (gefütterter Bügel-BH aus Christians Vorlage: runde Bügel, kurzer Mittelsteg mit Schleife, Seitenflügel, Träger außen am Körbchen). Träger per Regel: setzt an der Körbchenspitze außen an (Christian), Breite aus dem Foto, senkrecht über die Schulter bis zum Band, hinten Band per Regel (Höhen aus `bh_maske.json`), ab der Seitennaht sieht das Band vorne wie hinten aus. Nur Geschlecht weiblich |
| Socken | 1 | Fuß bis Knöchel + 9 cm, Punkte als räumliches 2-cm-Raster (ohne Naht im Muster), Bündchen 2 cm |
| Hose | 2 | Taille − 1,5 cm bis Knöchel + 1,2 cm, Bund 3,5 cm heller. Nach Vorlage (Christian, 22.12.2026): Beinbündchen 7 cm (gerafft, feine Rippen, Naht oben), darüber bauscht sich der Stoff auf 14 cm bis 1,2 cm weiter außen auf (Vertex-Shader, `BUENDCHEN`); Seitentaschen als schräger Eingriff knapp vor der Seitennaht, 3 bis 18 cm unter dem Bund |
| Socken: Zehen | 1 | Christian, 22.12.2026: Der Stoff umschließt vorne alle Zehen zusammen. Eigene Kappe über dem Vorfuß (`kappeRechnen()`, `KAPPE`): Von einem Punkt 4,5 cm hinter der Fußspitze wird in jeder Richtung (bis 100° ab vorne) der äußerste Punkt der Socke gesucht, die Fläche geglättet (nie kleiner) und 1,5 mm (Rand 0,4 mm) darüber gelegt. Am Rand eine dunklere Naht wie bei einer eingesetzten Spitze. Zwei Versuche ohne eigene Kappe (Lücken auffüllen, Scheiben-Hülle) ließen die Zehen sichtbar bzw. warfen Falten, weil die Lücken zwischen den Zehen keine Dreiecke haben, die man spannen könnte. |
| T-Shirt | 3 | Taille − 7 cm (Linie von Christian, etwa Bauchnabel; der Hosenbund liegt 5,5 cm darüber, das Shirt überlappt ihn) bis Rundhals (8,5 cm um den Hals, vorne 2,8 cm tiefer), Ärmel 14 cm ab Achselnaht (Rumpf-Punkte am Oberarm hinter dem Ärmelsaum gehören nicht dazu, sonst stand dort ein Stück ab); Schriftzug vorne 20 cm breit, Logo hinten 22 cm breit |

Die Zahlen stehen oben in `GLSL_KLEIDUNG` in `kleidung.js` und lassen sich dort anpassen.

## Dateien

| Datei | Inhalt |
|---|---|
| `Sharely_programm/frontend/src/avatar-editor/kleidung.js` | Klasse `Kleidung`: Hülle anlegen, Körperteile bestimmen, Shader für Kleidung und Haut, `anziehen({ unterhose, bh, socken, hose, shirt })` |
| `Sharely_programm/frontend/src/avatar-editor/avatar.js` | `kleidungAnlegen(messpunkte)` und `anziehen(teile)` |
| `Sharely_programm/frontend/src/avatar-editor/konfigurator.js` | Knopf „Standardoutfit anziehen/ausziehen“, BH nach Geschlecht; ob das Outfit an ist, merkt sich der Browser (`localStorage`, `sharely.avatar.standardoutfit`), es gehört nicht zur gespeicherten Figur |
| `Sharely_programm/assets/avatar/grundkleidung/vorlagen/bh.png`, `bh_anker.json` | Vorlagenbild des BH (freigestellt) und seine Ankerpunkte (Foto-Pixel ↔ Punkt an der Standardfigur), Zuschnitt und Körperrahmen |
| `Sharely_programm/assets/avatar/grundkleidung/bh_maske.png`, `bh_maske.json` | Erzeugte Schnittmaske (Farbe + Deckkraft in der Vorderansicht der Standardfigur, 0,5 mm je Pixel) und Anschlusswerte für Träger und Band. Nicht von Hand ändern |
| `docs/avatar/skripte/schnittmaske_erstellen.py` | Erzeugt Maske und Anschlusswerte aus Vorlage + Ankerpunkten (Python mit numpy, scipy, Pillow) |
| `Sharely_programm/assets/avatar/grundkleidung/shirt_vorne.png`, `shirt_hinten.png` | Schriftzug und Logo, aus Christians Shirt-Vorlage ausgeschnitten (transparenter Hintergrund) |

Die Vorlagebilder aller fünf Teile liegen bei Christian unter `Abschlussprojekt\Kleidungsbilder\Standartoutfit` und im Projektordner.

## Eine neue Vorlage übernehmen (z. B. ein anderer BH)

1. Foto von vorne, flach liegend, gerade ausgerichtet, freigestellt (transparenter Hintergrund) nach `assets/avatar/grundkleidung/vorlagen/` legen.
2. Ankerdatei kopieren (`bh_anker.json`) und für das neue Bild eintragen: Foto-Mitte, Querankern (Foto-x), Höhenanker (Foto-y) mit Maßstab und Trägerende; die Körperwerte bleiben gleich, solange die Kleidungsart gleich ist. Das Band hinten (`band_hinten_hoehe`, 4 cm) und der schräge Übergang davor (`band_uebergang`) sind Regeln. Teile, die am Körper hinten liegen (z. B. hinterer Träger), unter `entfernen` ausschneiden.
3. `python docs/avatar/skripte/schnittmaske_erstellen.py <ankerdatei>` ausführen.
4. Prüfskript laufen lassen und Nahaufnahmen ansehen.

Wird die GLB neu gebaut, die Körperpunkte der Anker kurz gegenprüfen (sie beziehen sich auf die Standardfigur).

## Ein weiteres eng anliegendes Teil hinzufügen

1. In `kleidung.js` bei `TEILE` eintragen (Name, Lage) und `kAn` um einen Platz verlängern.
2. In `GLSL_KLEIDUNG` einen Block in der Reihenfolge der Lagen ergänzen: Bedingung für den Bereich (Höhen aus den Landmarken, `arm`, `rumpf`, `s` = Abstand entlang des Arms), Farbe, Nähte.
3. Neue Höhen als Uniform aus `landmarken()` durchreichen.
4. Als feste Bausteine bauen, die immer aneinander anschließen (Regel „Aufbau bleibt ganz“ oben).
5. Im Prüfskript bei `TEILE` eintragen, laufen lassen (siehe unten), mit extremen Reglern ansehen und in `SCHNITTFORMEN.md` abhaken.

Weite Teile (Rock, weite Hose, Jacke …) gehen so nicht, sie brauchen ein eigenes Modell (`SCHNITTFORMEN.md`).

## Geprüft (21.12.2026, Chromium ohne Bildschirm)

Neutral, weiblich und männlich je mit und ohne Standardoutfit; Frau mit Gewicht, Bauch, Brust, Po, Oberschenkel und Hüftbreite auf +100; Mann mit Gewicht −100, Muskeln, V-Form, Oberkörperlänge, Brustmuskeln und Oberarmen auf +100; Körpergröße 110 cm (Frau) und 220 cm (Mann, dazu Gewicht und Bauch +100); Handyansicht 390 px. Überall lag die Kleidung an, nichts stach durch, der BH blieb unter dem Shirt.

### Prüfskript

`docs/avatar/skripte/grundkleidung_pruefen.cjs` rendert jedes Teil allein (Körper ausgeblendet) von vorne und hinten an sechs Figuren (weiblich, neutral, männlich, weiblich kräftig, männlich schlank, männlich muskulös) und prüft:

- **zusammenhängend:** das größte Stück hat ≥ 99 % der Kleidungspixel (Socken: zwei Stücke),
- **spiegelgleich:** Bild und Spiegelbild decken sich zu ≥ 97 %, links und rechts sind also gleich aufgebaut.

Aufruf bei laufendem Seitenserver (`start.py`): `node docs/avatar/skripte/grundkleidung_pruefen.cjs` (braucht Node und `npm install playwright` sowie `npx playwright install chromium`). Stand 21.12.2026: alle 60 Prüfungen bestanden.

## Bekannte Grenzen

- Die Kanten sind nicht geglättet (Treppchen bei schräger Sicht), weil ein Bildpunkt entweder Kleidung ist oder nicht. Bei hoher Bildschirmauflösung fällt das kaum auf.
- Die Schnittmaske ist ein flaches Foto: Über stark gewölbte Körbchen wird es etwas gestreckt; Kanten der Maske zeigen bei Nahsicht kleine Treppchen.
- Unterwäsche, Socken und Hose sind bedruckte Haut mit 4 mm Abstand. Das Shirt liegt 0,5–1 cm über der Haut, hat aber keine Falten und schwingt nicht (keine Stoffsimulation).
- Logo und Schriftzug werden von vorne bzw. hinten flach aufgelegt und ziehen sich über starke Rundungen (z. B. große Brust) etwas in die Länge.
