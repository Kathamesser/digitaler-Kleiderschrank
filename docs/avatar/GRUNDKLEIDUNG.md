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
| Regel für später | Zwei Teile mit derselben Lage an derselben Körperregion gehen nicht gleichzeitig (Pulli auf Pulli, Pulli auf Shirt wird abgelehnt). Jacke und Mantel dürfen über Shirt oder Pulli. |

Welche weiteren Schnittformen das Projekt braucht und welche schon fertig sind: `SCHNITTFORMEN.md`.

## So funktioniert die „zweite Haut“

1. **Eine Hülle aus der Körperoberfläche.** `kleidung.js` legt ein zweites Mesh an, das **dieselben Daten** wie der Körper benutzt (Eckpunkte, Morph Targets, UV), nur ohne Kopf und Hände. Die Morph-Werte teilt es sich mit dem Körper, also verformt es sich bei jedem Regler exakt mit, auch bei sehr großen Werten (einige Targets laufen bis Faktor 10). Speicher und Ladezeit kostet das fast nichts.
2. **4 mm nach außen.** Im Vertex-Shader wird jeder Punkt der Hülle um 4 mm entlang der Oberflächenrichtung nach außen geschoben, damit die Kleidung über der Haut liegt.
3. **Wer liegt wo, entscheidet der Shader.** Für jeden Bildpunkt prüft der Fragment-Shader anhand der Position auf der **Standardfigur** (vor allen Reglern), welches Kleidungsstück dort liegt, z. B. „unter der Taille und über dem Knöchel = Hose“. Es gewinnt das angezogene Teil mit der höchsten Lage. Liegt dort nichts, wird die Hülle nicht gezeichnet. Weil die Grenzen auf der Standardfigur festgelegt sind, wandern sie bei jeder Figur mit (der Saum bleibt am Knöchel, auch bei 220 cm).
4. **Haut darunter ausblenden.** Derselbe Shader-Teil steckt auch im Material der Haut: Wo Kleidung liegt, wird die Haut nicht gezeichnet. So kann sie bei extremen Reglern nicht durch die Kleidung stechen.
5. **Säume als Linien.** Weil die Grenzen pro Bildpunkt berechnet werden, sind Säume gerade Linien und nicht an die Dreiecke gebunden. An jeder Kante liegt eine dünne dunklere Nahtlinie, unter dem Shirt-Saum ein leichter Schatten auf der Hose.

### Körperteile

Beim Laden teilt `kleidung.js` jeden Eckpunkt einmal in Rumpf (mit Hals und Beinen), Arm, Hand, Kopf oder Fuß ein (Attribut `teil`). Kopf, Hände und Füße sind in der GLB eigene, nicht verbundene Stücke. Die Arme sind alles hinter der Achselnaht (quer zum Oberarm, 3,5 cm unterhalb des Schulterpunkts), was nah am Ober- oder Unterarm liegt und mit dem Ellbogen zusammenhängt. So schneidet der Ärmel nur den Arm und nicht die Seite des Rumpfs.

### Grenzen der Teile (Standardfigur, Höhen aus `messpunkte.json`)

| Teil | Lage | Bereich |
|---|---|---|
| Unterhose | 1 | Taille − 3,5 cm bis Schritt − 8,5 cm, Bund 3 cm grau |
| BH | 1 | Fünf feste Bausteine: Unterbrustband rundum (Unterbrust − 2,8 cm bis + 0,4 cm), Mittelsteg (3,2 cm breit, 3 cm hoch, mit Schleife), zwei Körbchen (innen vom Steg schräg hoch zur Spitze 6,5 cm über der Brustwarze, außen flach ins Band), zwei Träger (1,2 cm, durchgehend auf derselben Linie wie die Körbchenspitze über die Schulter bis zum Band hinten). Nur Geschlecht weiblich |
| Socken | 1 | Fuß bis Knöchel + 9 cm, Punkte als räumliches 2-cm-Raster (ohne Naht im Muster), Bündchen 2 cm |
| Hose | 2 | Taille − 1,5 cm bis Knöchel + 1,2 cm, Bund 3,5 cm heller, Bündchen am Knöchel |
| T-Shirt | 3 | Hüfte + 3,5 cm bis Rundhals (8,5 cm um den Hals, vorne 2,8 cm tiefer), Ärmel 14 cm ab Achselnaht; Schriftzug vorne 20 cm breit, Logo hinten 22 cm breit |

Die Zahlen stehen oben in `GLSL_KLEIDUNG` in `kleidung.js` und lassen sich dort anpassen.

## Dateien

| Datei | Inhalt |
|---|---|
| `Sharely_programm/frontend/src/avatar-editor/kleidung.js` | Klasse `Kleidung`: Hülle anlegen, Körperteile bestimmen, Shader für Kleidung und Haut, `anziehen({ unterhose, bh, socken, hose, shirt })` |
| `Sharely_programm/frontend/src/avatar-editor/avatar.js` | `kleidungAnlegen(messpunkte)` und `anziehen(teile)` |
| `Sharely_programm/frontend/src/avatar-editor/konfigurator.js` | Knopf „Standardoutfit anziehen/ausziehen“, BH nach Geschlecht; ob das Outfit an ist, merkt sich der Browser (`localStorage`, `sharely.avatar.standardoutfit`), es gehört nicht zur gespeicherten Figur |
| `Sharely_programm/assets/avatar/grundkleidung/shirt_vorne.png`, `shirt_hinten.png` | Schriftzug und Logo, aus Christians Shirt-Vorlage ausgeschnitten (transparenter Hintergrund) |

Die Vorlagebilder aller fünf Teile liegen bei Christian unter `Abschlussprojekt\Kleidungsbilder\Standartoutfit` und im Projektordner.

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
- Die Kleidung ist bedruckte Haut mit 4 mm Abstand, ohne Falten oder abstehenden Stoff.
- Logo und Schriftzug werden von vorne bzw. hinten flach aufgelegt und ziehen sich über starke Rundungen (z. B. große Brust) etwas in die Länge.
