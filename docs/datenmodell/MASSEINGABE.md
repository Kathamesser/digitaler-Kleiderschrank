# Maßeingabe und Passform-Prüfpunkte je Kleidungsart

Stand: 08.12.2026 · Christian/Claude(Laptop.Code) · **Inhaltlich entschieden von Christian (08.12.2026); Überarbeitung der Datenbank vom Team freigegeben (08.12.2026).**

**Umgesetzt (Datenbank und Backend-Prüfung, 08.12.2026):** alle Listen in `Sharely_programm/backend/app/core/wertelisten.py` (Abschnitt „Maßeingabe“: `EINGABE_JE_KLEIDUNGSART`, `EIGENSCHAFTEN`, `GROESSEN_SYSTEME`, `GROESSENTABELLE_DAMEN/HERREN`, `MESSPUNKTE_JE_KLEIDUNGSART` mit Richtung), Prüfregeln in `app/core/datenbank_struktur.py`, Prüfung beim Anlegen in `app/module/kleidung/schemas.py`. **Noch offen:** Maße aus der Größe berechnen, Seite `kleidung-hochladen.html`, Höhenpunkte am Avatar, Passform-Modul (Abschnitt 7).

## 1. Grundprinzip

- Der Nutzer gibt die **Größe vom Etikett** an (S/M/L, Zahl, W/L …) und wenige Eigenschaften. Die App leitet daraus im Hintergrund alle Messpunkte der Kleidungsart ab.
- **Alles ist vorausgewählt.** Meist reicht ein Klick auf die Größe. Optionale Angaben stehen eingeklappt.
- **Abteilung** Damen / Herren / Unisex ist nach dem Geschlecht des Avatars vorausgewählt. **Unisex nutzt die Herren-Tabelle.**
- **Genaue Maße** (aufklappbar, in cm) überschreiben einzelne Werte aus der Größe.
- **Fällt aus** klein / normal / groß verschiebt um eine halbe Größe (Kleidung ≈ 2 cm Umfang, Schuhe eine halbe Schuhgröße). Ersetzt Größentabellen je Marke.
- **Dehnbar** ja: „eng“ erst eine Größe später.
- Maße sind **beim Speichern nie Pflicht**. Ohne Größe zeigt die Ampel „keine Bewertung“.

## 2. Was der Nutzer angibt

Werte in Klammern = Vorauswahl.

| Kleidungsart | Pflicht (vorausgewählt) | Optional |
|---|---|---|
| **Pullover** | Abteilung · Größe (Buchstabe/Zahl) · Schnitt tailliert/(gerade)/oversize | Ärmel (lang)/3/4/ohne · Kragen (normal)/Rollkragen · Länge (normal)/cropped · dehnbar (ja) · fällt aus · genaue Maße |
| **Shirts** (mit Ärmeln) | Abteilung · Größe (Buchstabe/Zahl/Kragenweite bei Herren-Hemden) · Schnitt | Ärmel lang/(kurz) · Kragen (ohne)/Hemdkragen · Länge (normal)/cropped · dehnbar (ja; Hemdkragen → nein) · fällt aus · genaue Maße |
| **Tops** (seit 30.12.2026, ärmellos) | wie **Shirts** | wie Shirts, aber Ärmel immer „ohne“ (wird nicht gefragt) |
| **Blusen** (seit 27.12.2026) | wie **Shirts**, Abteilung (Damen) | wie Shirts, aber Ärmel (lang)/kurz/ohne · dehnbar (nein) |
| **Hemden** (seit 27.12.2026) | wie **Shirts** | wie Shirts, aber Ärmel (lang)/kurz/ohne · Kragen (Hemdkragen) · dehnbar (nein) |
| **Jacken** (auch Mäntel, Blazer, Westen) | Abteilung · Größe · Schnitt · Länge kurz/(hüftlang)/lang-Mantel | Ärmel (lang)/ohne (Weste) · dehnbar (nein) · fällt aus · genaue Maße |
| **Hosen** (auch Jeans, Leggings) | Abteilung · Größe (Buchstabe/Zahl/W+L) · Schnitt skinny/slim/(gerade)/weit · Beinlänge (lang)/7/8/knielang/Shorts | Bundhöhe high/(normal)/tief · Kurz-/Langgröße · dehnbar (nein) · fällt aus · genaue Maße |
| **Shorts** (seit 27.12.2026) | wie **Hosen**, Beinlänge nur knielang/(Shorts) | wie Hosen |
| **Röcke** | Abteilung (Damen) · Größe · Schnitt eng/gerade/ausgestellt · Rocklänge Mini/(knielang)/Midi/Maxi | Länge in cm · Bundhöhe · dehnbar (nein) · fällt aus · genaue Maße |
| **Kleider** | Abteilung (Damen) · Größe · Schnitt Etui/A-Linie/Empire/gerade · Kleiderlänge Mini/(knielang)/Midi/Maxi | Länge in cm · Ärmel lang/kurz/(ohne) · dehnbar (nein) · fällt aus · genaue Maße |
| **Einteiler** (Jumpsuit, Overall, Latzhose, Playsuit) | Abteilung · Größe · Schnitt tailliert/gerade/weit · Beinlänge (lang)/7/8/Shorts | Ärmel lang/kurz/(ohne) · Kurz-/Langgröße · dehnbar · fällt aus · genaue Maße |
| **BHs** (seit 27.12.2026) | Unterbrustband + Cup | fällt aus · genaue Maße (dehnbar wird nicht gefragt: immer ja) |
| **Unterhosen** (seit 27.12.2026: Slips, Boxershorts) | Abteilung · Größe (Buchstabe/Zahl) | wie BHs |
| **Schuhe** | EU-Größe (oder Innenlänge cm) · Schuhart (Sneaker/Halbschuh)/Sandale/Stiefelette/Stiefel | Schaftweite bei Stiefeln normal/weit/XL oder cm · fällt aus |
| **Socken** (seit 15.12.2026) | Größe als Sockengröße von–bis (39–42) oder einzelne EU-Größe | fällt aus · genaue Maße (nur Fußlänge); geprüft wie **Schuhe** |
| **Accessoires** | – | – (Bereich „Maße“ ausgeblendet) |

**Socken (Entscheidung Christian, 15.12.2026):** Für Suche, Filter und Zuordnung eine eigene Kleidungsart, im Backend aber nach den Regeln einer anderen Art: Socken wie Schuhe (Prüfpunkt Fußlänge, Umrechnung EU ÷ 1,5; ohne Schuhart und Schaft). Die Zuordnung steht einmal in `wertelisten.REGELN_WIE`; Prüfpunkte und Eingabe werden daraus übernommen, nicht doppelt gepflegt. Ein Pyjama als eigene Art wurde verworfen. Die frühere Unterart „Socken“ der Unterwäsche entfällt; vorhandene Teile zieht `datenbank_einrichten.py --stammdaten` zur Kleidungsart Socken um.

**Shirts (Entscheidung Christian, 27.12.2026):** Tops und T-Shirts (seit 15.12.2026 getrennt) sind wieder eine Kleidungsart, `shirts`. Grund: Beide sind sich zu ähnlich, Nutzer und Bilderkennung können sie kaum trennen; Eingabe und Prüfpunkte waren ohnehin gleich. `datenbank_einrichten.py --stammdaten` zieht vorhandene Teile um, bis dahin liest das Backend sie als Shirts. *Für Tops ersetzt durch die Entscheidung vom 30.12.2026.*

**Tops (Entscheidung Christian, 30.12.2026):** Tops sind wieder eine eigene Kleidungsart, `tops`, jetzt mit einem klaren Merkmal: **ärmellose Oberteile zum Überziehen, vorne nicht durchgehend zu öffnen** (Tanktops, Träger- und Spaghettitops, ärmellose Crop-Tops, ärmellose Unterhemden, ärmellose Blusen ohne durchgehende Knopfleiste). Alles mit Ärmeln, auch ganz kurzen, ist ein Shirt. Bustiers und Sport-BHs bleiben BHs, Westen Jacken, Strickwesten Pullover. Grund: „ärmellos“ sieht man auf dem Foto, Nutzer und Bilderkennung können es sicher unterscheiden, und ein Teil ohne Ärmel braucht am Avatar einen anderen Schnitt. Geprüft wird wie bei Shirts (`REGELN_WIE`). Vorhandene Shirts mit Ärmel „ohne“ liest das Backend als Tops, `datenbank_einrichten.py --stammdaten` zieht sie um.

**BHs und Unterhosen (Entscheidung Christian, 27.12.2026):** Unterwäsche ist in zwei Kleidungsarten aufgeteilt, `bhs` und `unterhosen`. Grund: Beide bekommen später eigene Schnitte am Avatar und haben ohnehin verschiedene Größen und Prüfpunkte. Die Eigenschaft `unterart` entfällt damit. Unterhemden zählen zu Tops (bis 30.12.2026: ärmellose Shirts). `datenbank_einrichten.py --stammdaten` zieht vorhandene Teile um; Teile ohne Unterart werden Unterhosen.

**Blusen, Hemden und Shorts (Entscheidung Christian, 27.12.2026):** Eigene Kleidungsarten nach demselben Prinzip: Blusen und Hemden nach den Regeln von Shirts, Shorts nach denen von Hosen (gleiche Prüfpunkte, gleiche Berechnung). Nur die Vorauswahl passt sich an, siehe Tabelle. Grund: Nutzer suchen ein Hemd nicht unter „Shirts“, und die geplante Bilderkennung (Issue #108) kann so genauer vorschlagen. Vorhandene Teile bleiben in ihrer Kleidungsart.

## 3. Welche Körpermaße der Avatar liefert

Alle Maße misst der Konfigurator live an der verformten Figur (`docs/avatar/ZENTIMETER.md`).

**Vorhanden (24 Messbänder, `messpunkte.json`):**
Umfänge: Hals, Oberarm, Handgelenk, Brust, Unterbrust, Taille, Hüfte, Oberschenkel, Knie, Wade, Knöchel.
Längen: Halslänge, Oberarm, Unterarm, Armlänge (Schulter–Ellbogen–Handgelenk), Schulterbreite (Rücken), Schulterbreite (eine Seite), Brustbreite vorn, Rückenlänge (Nacken–Taille), Taille bis Hüfte, Oberschenkellänge, Unterschenkellänge, Schrittlänge (Schritt bis Boden), Fußlänge.

**Neu nötig: Höhenpunkte (Höhe über dem Boden, wie `schrittlaenge`):**

| Höhenpunkt | Wofür | Aufwand |
|---|---|---|
| Schulterhöhe | Saum von Oberteilen und Kleidern (Länge ab Schulter) | Punkt existiert schon (Schulterpunkt der Armlänge) |
| Taillenhöhe | Bund von Hosen und Röcken, „Bauch frei“ | Punkt existiert schon (Startpunkt Taille–Hüfte) |
| Gesäßfalte | „deckt den Po?“ bei Röcken, Kleidern, Oberteilen | **einziger wirklich neuer Punkt** |
| Kniehöhe | Saum über/auf/unter dem Knie | Punkt existiert schon (Knieband) |
| Rumpflänge | Einteiler „zieht im Schritt“ | berechnet: Schulterhöhe − Schrittlänge |

Nur Vertex-Nummern in `zentimeter_messen.py` eintragen und das Skript neu laufen lassen, kein MakeHuman, kein Blender.

**Bewusst nicht genutzt:** Halslänge, Schulterbreite eine Seite, Brustbreite vorn, Ober-/Unterarmlänge einzeln (durch Armlänge, Schulterbreite Rücken und Brust abgedeckt); Handgelenk (Bündchen sind dehnbar, scheitern praktisch nie); Rückenlänge (ersetzt durch die Höhenpunkte, weil Teile über die Taille hinausgehen).

## 4. Prüfregeln

Jeder Prüfpunkt hat eine **Richtung** und ein **Gewicht**.

- **Richtung:** beidseitig (eng / passt / weit), nur „zu eng“, oder Länge (zu kurz / zu lang).
- **Gewicht:** ★ **Ampel**, wenn der Wert verlässlich ist (aus der Größentabelle, aus einer Eingabe wie W/L, Kragenweite, BH, EU-Größe, oder selbst gemessen). ○ **Hinweis**, wenn der Wert nur von der Standardfigur hochgerechnet ist. Ein Hinweis wird zur Ampel, sobald der Nutzer den Wert unter „Genaue Maße“ einträgt.
- **Zu lang bleibt immer Hinweis** (Ärmel krempeln, Hose kürzen); **zu kurz** zählt zur Ampel, wenn die Länge verlässlich ist.
- Gesamtampel = schlechtestes ★-Ergebnis. Hinweise erscheinen als Text darunter.
- **Gerader Schnitt:** Taille und Saum des Teils = Brustweite der Größe (verlässlich). **Oversize:** nie „weit“.
- Größentabellen liefern Körpermaße → Werte aus der Größe werden Körper gegen Körper verglichen (Toleranz bis zur Nachbargröße). Die Zugaben aus `ZUGABEN.md` gelten für selbst gemessene Werte.

## 5. Prüfpunkte je Kleidungsart

Spalte „Wert“: T = Größentabelle/Eingabe (verlässlich), H = hochgerechnet, E = aus der Eingabe abgeleitet.

### Pullover und Shirts

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Brust spannt / schlackert | Brust | beidseitig (oversize: nur eng) | T | ★ |
| Spannt über dem Bauch | Taille | gerade/oversize: nur zu eng · tailliert: beidseitig | T | ★ |
| Saum liegt an der Hüfte eng an | Hüfte | nur zu eng (entfällt bei cropped) | T | ○ (tragbar) |
| Zu kurz, Bauch frei / zu lang | Schulterhöhe, Taillenhöhe, Gesäßfalte | Länge (entfällt bei cropped) | H | ○ / ★ wenn gemessen |
| Schulternaht zu schmal / hängt | Schulterbreite Rücken | beidseitig (entfällt bei oversize) | H | ○ |
| Ärmel spannt am Oberarm | Oberarm | nur zu eng (nur Ärmel lang/kurz) | H | ○ |
| Ärmel zu kurz / zu lang | Armlänge | Länge (nur Ärmel lang) | H | ○ / ★ zu kurz wenn gemessen |
| Rollkragen zu eng | Hals | nur zu eng | H | ○ |
| Hemdkragen zu eng | Hals | nur zu eng | T (Kragenweite) | ★ |

### Jacken (auch Mäntel, Blazer, Westen)

Wie Pullover, mit diesen Unterschieden:

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Brust (Zugabe für Pullover darunter eingerechnet) | Brust | beidseitig | T | ★ |
| Spannt über dem Bauch, geht nicht zu | Taille | wie Pullover | T | ★ |
| Spannt über Po/Hüfte | Hüfte | nur zu eng | T | Mantel ★ · hüftlang ○ · kurz entfällt |
| Zu kurz / zu lang | Höhenpunkte gegen gewählte Länge | Länge | H | ○ |
| Schulter, Oberarm, Armlänge | wie Pullover | | H | ○ (Weste: Arm und Oberarm entfallen) |

### Hosen

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Bund geht nicht zu / rutscht | Taille (tief: zwischen Taille und Hüfte; high waist: Taille) | beidseitig | T (oder W) | ★ |
| Spannt am Po / an der Hüfte | Hüfte | beidseitig (weit: nur zu eng) | T | ★ |
| Spannt am Oberschenkel | Oberschenkel | nur zu eng (Shorts: Beinöffnung) | H | ○ / ★ wenn gemessen |
| Spannt am Knie | Knie | nur zu eng, nur skinny/slim | H | ○ |
| Spannt an der Wade | Wade | nur zu eng, nur skinny/slim | H | ○ |
| Fuß passt nicht durch | Knöchel | nur zu eng, nur skinny | H | ○ |
| Hosenbein zu kurz / zu lang | Schrittlänge | Länge (nur Beinlänge lang; 7/8: soll über dem Knöchel enden) | T bei L, sonst H | zu kurz ★ bei L, sonst ○ · zu lang immer ○ |
| Saum endet ungewollt (knielang, Shorts) | Kniehöhe | nur Info | E | ○ |

### Röcke

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Bund geht nicht zu / rutscht | Taille bzw. tiefer Bund | beidseitig | T | ★ |
| Spannt an der Hüfte | Hüfte | eng: beidseitig · gerade: nur zu eng · ausgestellt: entfällt | T | ★ |
| Spannt am Oberschenkel (kein Schritt möglich) | Oberschenkel | nur zu eng, nur eng + Mini/knielang | H | ○ |
| Deckt den Po nicht | Taillenhöhe − Länge gegen Gesäßfalte | Länge | E | ○ („sehr kurz“) |
| Wo endet der Saum | Kniehöhe, Wade | nur Info | E | ○ |

### Kleider

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Brust | Brust | beidseitig | T | ★ |
| Unterbrust (Empire-Naht) | Unterbrust | Empire: beidseitig | H | ○ / ★ wenn gemessen |
| Taille | Taille | Etui, A-Linie: beidseitig · Empire, gerade: nur zu eng | T | ★ |
| Hüfte | Hüfte | Etui: beidseitig · gerade: nur zu eng · A-Linie, Empire: entfällt | T | ★ |
| Deckt den Po nicht / Saumposition | Schulterhöhe − Länge gegen Gesäßfalte, Kniehöhe | Länge | E | ○ |
| Schulter, Oberarm, Armlänge | wie Pullover (nur mit Ärmeln) | | H | ○ |

Änderung gegenüber der Besprechung: Die Unterbrust beim Empire-Kleid ist ein **Hinweis**, weil Damen-Tabellen keine Unterbrust enthalten (hochgerechnet). Mit gemessenem Wert zählt sie zur Ampel.

### Einteiler

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Brust | Brust | beidseitig | T | ★ |
| Bauch | Taille | tailliert: beidseitig · gerade/weit: nur zu eng | T | ★ |
| Po/Hüfte | Hüfte | beidseitig (weit: nur zu eng) | T | ★ |
| Zieht im Schritt / hängt durch | Rumpflänge | Länge | H | ○ / ★ zu kurz wenn gemessen |
| Oberschenkel | Oberschenkel | nur zu eng | H | ○ |
| Hosenbein | Schrittlänge | wie Hosen | H | ○ |
| Schulter, Oberarm, Armlänge | wie Pullover (nur mit Ärmeln) | | H | ○ |

### BHs und Unterhosen

| Art | Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|---|
| BH | Band zu eng / rutscht hoch | Unterbrust | beidseitig | T (Bandzahl) | ★ |
| BH | Cup zu klein / zu groß | Brust | beidseitig | T (Band + Cup) | ★ |
| Slip / Boxershorts | schneidet ein / rutscht | Hüfte | beidseitig | T | ★ |
| Boxershorts | Bein schneidet ein | Oberschenkel | nur zu eng | H | ○ |

### Schuhe

| Wo kann es nicht passen? | Körpermaß | Richtung | Wert | Gewicht |
|---|---|---|---|---|
| Zu klein / zu groß (1–2 cm Luft) | Fußlänge | beidseitig | T (EU ÷ 1,5) | ★ |
| Schaft geht nicht zu | Wade | nur zu eng, nur Stiefel | T bei cm, sonst Standard | ★ bei cm · ○ bei normal/weit/XL |
| Zu schmal / zu breit | – | nicht prüfbar (keine Fußbreite am Avatar) | – | – |

### Blusen, Hemden, Shorts und Socken

Tops, Blusen, Hemden: genau wie Shirts. Shorts: genau wie Hosen (ohne Innenbeinlänge, weil nie lang). Socken: wie Schuhe, nur Fußlänge (beidseitig, T aus Sockengröße bzw. EU-Größe; Gewicht ○, Größenbereich ist grob).

### Accessoires

Keine Prüfung. Mützen (kein Kopfumfang am Avatar), Gürtel (später gegen Taille möglich), Schals, Taschen, Schmuck.

## 6. Eingabeformen, gültige Bereiche, Standardwerte

| Angabe | Gültig | Umrechnung / Standard |
|---|---|---|
| Buchstabengröße | XXS … XXXL | Mitte der zugehörigen Zahlengrößen |
| Zahlengröße Damen | 30 … 58 (gerade; 30 fortgeschrieben) | Damen-Tabelle (Otto: z. B. 40 = Brust 90–93, Hüfte 99–101 cm) |
| Zahlengröße Herren | 38 … 66 (gerade; 38 nur für XXS, fortgeschrieben) | Herren-Tabelle (Otto: z. B. 48 = Brust 94–97 cm) |
| Jeans W / L | W 22 … 48, L 26 … 38, ganze Zahlen frei eingetippt; L nur mit W | × 2,54 → Bund bzw. Innenbein in cm |
| Kragenweite (Herren-Hemd) | 35 … 48 | 37/38 = S, 39/40 = M, 41/42 = L, 43/44 = XL, 45/46 = XXL; Wert = Halsumfang |
| BH | Unterbrustband 60 … 110 (5er-Schritte), Cup AA … H | Unterbrust = Bandzahl; Brust = Unterbrust + 13 cm (A), je Cup-Stufe +2 cm |
| Socken | Größenbereich, z. B. 39–42 | Fußlänge aus der Mitte |
| Schuhe EU | 16 … 50, halbe Größen | Innenlänge = EU ÷ 1,5 (Pariser Stich); oder Innenlänge 10 … 35 cm |
| Schaftweite | normal / weit / XL oder 25 … 60 cm | normal 37, weit 41, XL 45 cm Umfang |
| Rocklänge (Bund bis Saum) | 25 … 120 cm | Mini 40, knielang 58, Midi 75, Maxi 98 cm |
| Kleiderlänge (Schulternaht bis Saum) | 60 … 160 cm | Mini 80, knielang 95, Midi 110, Maxi 135 cm |
| Oberteil-Länge (Kragen hinten bis Saum) | 30 … 120 cm | aus der Größe hochgerechnet; cropped = endet über der Taille |
| Kurz-/Langgröße | nur ohne L-Angabe | Innenbein ± 5 cm |
| Rumpflänge (Einteiler, Schulter bis Schritt) | 50 … 100 cm | aus der Größe hochgerechnet |

Längen bleiben feste cm, damit die Simulation zeigt, wo der Saum an der jeweiligen Figur endet. Standardwerte sind typische Handelswerte und sollen mit echten Teilen nachgeprüft werden.

Hochgerechnete Maße (Schulter, Oberarm, Armlänge, Hals, Länge, Rumpflänge, Oberschenkel, Knie, Wade, Knöchel, Unterbrust) rechnet die App von der Standardfigur hoch (weiblich ≈ Damen 36, männlich ≈ Herren 46), im Verhältnis von Brust bzw. Hüfte der Größe.

## 7. Umsetzung

### Datenbank (umgesetzt 08.12.2026)

`kleidungsstuecke` bekommt zwei Felder, `masse` eine Angabe mehr:

```js
groesse: { abteilung: "damen" | "herren" | "unisex" | null,   // nur bei buchstabe, zahl, wl, kragenweite
           system: "buchstabe" | "zahl" | "wl" | "kragenweite" | "bh" | "socken" | "eu" | "innenlaenge",
           wert: "M" | 40 | {w: 32, l: 32} | {band: 75, cup: "B"} | {von: 39, bis: 42} | 38.5 },   // oder null
eigenschaften: { schnitt, aermel, kragen, laenge, beinlaenge, bundhoehe, groessenvariante, faellt_aus,
                 schuhart, schaftweite, dehnbar, laenge_cm, schaftweite_cm, rumpflaenge_cm },
masse: [{ messpunkt, wert_cm, herkunft: "groesse" | "hochgerechnet" | "gemessen" }]
```

- `eigenschaften`: Felder, die es bei der Kleidungsart nicht gibt, bleiben leer; nicht angegebene bekommen beim Speichern die Vorauswahl.
- `masse[].herkunft` entscheidet über das Gewicht (★ / ○). Von Hand eingetragene Maße sind `gemessen`. Teile von vor dem 08.12.2026 haben keine `herkunft` und gelten als gemessen.
- `kleidungsarten` bekommt `eingabe` (was beim Anlegen gefragt wird, aus `EINGABE_JE_KLEIDUNGSART`), und `messpunkte` hat statt `pflicht` jetzt `richtung` (`beidseitig`, `nur_eng`, `laenge`); `zugabe_max` ist bei `nur_eng` leer.
- Das Backend lehnt beim Anlegen und Bearbeiten ab (422 mit Klartext): Größen-Schreibweisen, die nicht zur Kleidungsart passen, Werte außerhalb der Bereiche aus Abschnitt 6, Eigenschaften oder Werte, die es bei der Kleidungsart nicht gibt, und Maße an Messpunkten, die bei der Kleidungsart nicht geprüft werden.
- Die Richtung in `MESSPUNKTE_JE_KLEIDUNGSART` gilt für den Grundschnitt; was der Schnitt daran ändert (Abschnitt 4 und 5), regelt das Passform-Modul.

**Atlas:** Erst wenn der Code auf `main` ist, einmal `python -m app.datenbank_einrichten --stammdaten` gegen Atlas laufen lassen (setzt die neuen Prüfregeln und schreibt `messpunkte` und `eingabe` in die Kleidungsarten). Vorher nicht, sonst passen Atlas und der Code der anderen nicht zusammen.

### Gebaut (08.12.2026)

1. **Maße aus der Größe berechnen:** `app/module/kleidung/masse_berechnen.py`, aufgerufen beim Speichern im Service. Tabellenwerte bekommen `herkunft: groesse`, hochgerechnete `hochgerechnet`, eigene Werte unter „Genaue Maße“ `gemessen` und überschreiben. Was das Frontend als `masse` schickt, gilt immer als gemessen; die übrigen Werte rechnet der Server bei jedem Speichern neu. Hochgerechnet wird von der Standardfigur (`wertelisten.STANDARDFIGUR_DAMEN/HERREN`): Umfänge mal Verhältnis der Brustweite, Schulterbreite mal Wurzel daraus, Längen unverändert.
2. **Endpunkt `GET /api/kleidung/eingabe`** (ohne Anmeldung): liefert je Kleidungsart Größensysteme, Abteilung, Eigenschaften mit Werten und Vorauswahl, Zahlenfelder mit Bereich und die Felder für „Genaue Maße“ (Name, Hinweis, ob Umfang). Dazu Buchstaben, Zahlengrößen je Abteilung, Kragenweiten, BH-Cups, Bereiche und Standardlängen. Die Seite baut ihre Fragen nur daraus.
3. **Seite `kleidung-hochladen.html`:** Nach Wahl der Kleidungsart erscheinen Größe (System, Abteilung vom Avatar vorausgewählt, Eingabe), die Pflichtangaben als Knöpfe und eingeklappt „Weitere Angaben“ und „Genaue Maße“. Umfänge trägt man flach gemessen ein, die Seite verdoppelt sie. Bereiche werden am Feld geprüft, falsche Werte rot markiert. Beim Bearbeiten werden Größe, Eigenschaften und gemessene Werte wieder eingesetzt. Accessoires haben keine Maßeingabe.

4. **Grenzen für „Genaue Maße“ (Wunsch Christian, 08.12.2026):** Jedes selbst gemessene Maß muss in einer großzügigen Spanne um das Maß der gewählten Größe liegen: Umfänge 0,75- bis 1,5-fach (oversize darf weit darüber liegen), Längen und Breiten 0,75- bis 1,3-fach, Fußlänge 0,85- bis 1,2-fach (`masse_berechnen.SPIELRAUM`). Ohne Größe gilt die Spanne von der kleinsten bis zur größten Größe der Kleidungsart (Damen und Herren), jeweils mit demselben Spielraum. Die Seite holt die Spannen bei jeder Änderung von Größe oder Eigenschaften über `POST /api/kleidung/eingabe/grenzen`, zeigt sie unter dem Feldnamen (bei Umfängen als halbe Weite) und markiert Werte außerhalb rot. Das Backend prüft beim Speichern dieselben Grenzen (422 mit verständlicher Meldung).

### Noch zu bauen

1. **Höhenpunkte am Avatar** (Abschnitt 3): ein neuer Punkt (Gesäßfalte), drei vorhandene Punkte als Höhe, Rumpflänge berechnet. Danach `messpunkte.json` und `MESSPUNKTE` ergänzen.
2. **Passform-Modul:** Prüfpunkte aus Abschnitt 5 als Tabelle im Code, Körper-gegen-Körper-Vergleich für Werte aus der Größe, Zugaben für gemessene Werte.
3. Detailseite `kleidungsstueck.html` könnte die Größe und die Herkunft der Maße anzeigen.

## 8. Abstimmung im Team

- **ERM-Entscheidung 6 (Manuel, 20.10.2026)** sagte: Größentabelle und Größeneintrag entfallen. Das Team hat die Überarbeitung am 08.12.2026 freigegeben: Die Größe kommt als Eingabehilfe zurück, gespeichert und verglichen werden weiter die cm an den Messpunkten (`ERM-SHARELY.md` Abschnitt 5, Punkt 6).
- `wertelisten.MESSPUNKTE_JE_KLEIDUNGSART` hat seit 08.12.2026 `richtung` statt `pflicht` (Abschnitt 5 und 7).
- Modul `kleidung` und die Hochladen-Seite sind Kathas Bereich; die Maßeingabe hat Christian/Claude am 08.12.2026 gebaut (Freigabe Christian).

Quellen: [Otto Größentabelle Herren](https://www.otto.de/service/guidance/modeberatung/groessentabellen_herren/), [Otto Größentabelle Damen](https://www.otto.de/service/guidance/modeberatung/groessentabellen_damen/), Zugaben und Pariser Stich siehe `docs/datenmodell/ZUGABEN.md`.
