# Avatar-Regler: Zuordnung UI ↔ Morph Targets

Stand: 22.12.2026 · Gilt für `Avatar_Editorgeruest.glb` (116 Morph Targets; seit 22.12.2026 mit `breast_trans-down-up`). Wie die Datei entsteht, steht in `AVATAR-PIPELINE.md`, warum genau diese Regler drin sind, in `REGLER-AUSWAHL.md`. Umgesetzt ist die Zuordnung seit 27.10.2026 im Avatar-Konfigurator: `Sharely_programm/frontend/src/avatar-editor/regler.js`.

Dieses Dokument ist die verbindliche Übersetzung zwischen den Namen in der GLB-Datei (z. B. `max_gender`) und dem, was Nutzerinnen und Nutzer im Editor sehen (z. B. Regler „Geschlecht"). Wer am Editor-Code arbeitet oder neue Regler ergänzt, hält sich an diese Tabelle und trägt Änderungen hier nach.

## 1. Grundprinzip: ein UI-Regler steuert ein Min/Max-Paar

In der GLB-Datei hat fast jedes Merkmal **zwei** Morph Targets: `min_…` (Extrem in die eine Richtung) und `max_…` (Extrem in die andere). Beide stehen beim Laden auf 0, dann zeigt der Avatar genau die neutrale Standardfigur (`figur_default`).

Im Editor wird daraus **ein** Regler mit der Mitte als Neutralstellung:

```
UI-Wert v von -100 bis +100, 0 = neutral

v < 0  →  min_… = -v / 100,  max_… = 0
v > 0  →  max_… =  v / 100,  min_… = 0
v = 0  →  beide 0
```

Es sind also **nie beide** Targets eines Paares gleichzeitig größer als 0. Beispiel Geschlecht: Regler ganz nach links („weiblich") → `min_gender = 1`, `max_gender = 0`. Halb nach rechts → `min_gender = 0`, `max_gender = 0,5`.

### Technische Regeln für den Code

- **Zwei Meshes:** Die GLB enthält Körper und Augen als getrennte Meshes mit denselben 116 Target-Namen in derselben Reihenfolge. Jeder Wert muss auf **beide** Meshes gesetzt werden, sonst bleiben die Augen beim Verformen stehen.
- **Index über den Namen holen,** nie fest verdrahten: `mesh.morphTargetDictionary["max_gender"]` liefert den Index für `mesh.morphTargetInfluences`.
- **Gespeichert werden die UI-Werte,** nicht die Morph-Werte (z. B. `{ "geschlecht": -100, "gewicht": 20 }`). So bleibt das Speicherformat stabil, auch wenn wir später Targets austauschen. Das passt zum Werkstatt/Schaufenster-Prinzip in `docs/planung/AVATAR-3D-KONZEPT.md`.
- **Lineare Näherung:** In MakeHuman beeinflussen sich die Grundregler gegenseitig (z. B. hängt die Gewichtsform vom Geschlecht ab). Unsere Targets sind jeweils vom neutralen Avatar aus gemessen und werden einfach addiert. Für den Editor reicht das. Extreme Kombinationen, etwa Gewicht und Muskeln gleichzeitig auf Maximum, können aber leicht von MakeHuman abweichen.

## 2. Namensschema der Targets

`<richtung>_<gruppe>_<merkmal>`, abgeleitet aus dem MakeHuman-Reglernamen.

| Teil | Bedeutung |
|---|---|
| `min_` | linke Seite des MakeHuman-Namens: `decr` (kleiner/weniger), `down` (tiefer), `in` (nach innen), `backward` (nach hinten) |
| `max_` | rechte Seite: `incr` (größer/mehr), `up` (höher), `out` (nach außen), `forward` (nach vorn) |
| Gruppe | MakeHuman-Bereich, z. B. `measure`, `torso`, `hip`, `armslegs` |
| Merkmal | MakeHuman-Name ohne Gruppen-Präfix, `|` durch `-` ersetzt |

Beispiel: MakeHuman-Regler `measure/measure-waist-circ-decr|incr` → `min_measure_waist-circ-decr-incr` (Taille schmaler) und `max_measure_waist-circ-decr-incr` (Taille breiter).

Die Grundregler (`gender`, `age`, `weight` …) haben keine Gruppe im Namen. Bei Armen und Beinen sind links und rechts schon zu einem Target zusammengelegt (`armslegs_foot-scale-…` statt `l-foot`/`r-foot`).

## 3. Die UI-Regler

Spalten: **links** = Beschriftung bei −100 (`min_`-Target), **rechts** = Beschriftung bei +100 (`max_`-Target). Die Target-Namen in der letzten Spalte stehen ohne `min_`/`max_`.

### 3.1 Grundform (immer sichtbar)

| UI-Regler | links (min) | rechts (max) | Target |
|---|---|---|---|
| Geschlecht | weiblich | männlich | `gender` (Auswahl, siehe unten) |
| Körperhaltung (früher „Alter“, Schlüssel `alter`) | straffer | gebeugter | `age` (ohne Größenänderung, siehe unten) |
| Gewicht | schlanker | fülliger | `weight` |
| Muskeln | weniger | mehr | `muscle` |
| Körpergröße | kleiner | größer | `height` |
| Proportionen | weniger idealisiert | idealisierter | `bodyproportions` |

**Geschlecht als Auswahl (Entscheidung Christian, 01.12.2026):** Im Editor ist Geschlecht kein Schieberegler mehr, sondern drei Knöpfe: Weiblich = −100 (`min_gender = 1`), Neutral = 0, Männlich = +100 (`max_gender = 1`). Zwischenwerte gibt es nicht mehr. Die Körpergröße bleibt dabei gleich, sie ändert nur der Regler „Körpergröße“ (Ausgleich siehe Abschnitt 4). Seit `regler_version` 2.

**Körperhaltung statt Alter (Entscheidung Christian, 01.12.2026):** Der Regler für `age` heißt im Editor „Körperhaltung“ (links „straffer“, rechts „gebeugter“) und zeigt keine Jahre mehr an. Die Größenänderung durch `age` wird wie bei allen Reglern über `height` ausgeglichen (Abschnitt 4, „Feste Körpergröße“). Der gespeicherte Schlüssel bleibt `alter`, die Grenze −31 bleibt. Damit ist der Befund unten (Figur schrumpft) im Editor behoben.

**Alter begrenzen:** In MakeHuman bedeutet `age` 0 = 1 Jahr, 0,1875 = 11 Jahre, 0,5 = 25 Jahre (unser Standard), 1 = 90 Jahre. Ganz links wäre der Avatar also ein Kleinkind. Wo die linke Seite endet, entscheidet das Team noch (offen seit 12.10.2026). Vorschlag: bei etwa `min_age = 0,31`, das entspricht ungefähr 18 Jahren. Technisch ist das nur eine Grenze am Regler. Die rechte Seite reicht bis 90 Jahre.

**Befund aus dem Konfigurator (27.10.2026):** Die Targets wirken linear, `min_age` verkleinert die Figur aber auf dem Weg zum Kleinkind um insgesamt 105,8 cm. Schon bei −31 („≈ 18 Jahre“) ist die Figur deshalb rund 33 cm kleiner als die Standardfigur. Das bei der Entscheidung über die Untergrenze berücksichtigen; im Konfigurator steht vorerst der Vorschlag −31 (`Sharely_programm/frontend/src/avatar-editor/regler.js`, `GRENZEN`).

**Proportionen:** Die genaue Wirkung von `bodyproportions` haben wir noch nicht am Modell geprüft. Die Beschriftung ist vorläufig und muss beim ersten Test im Editor bestätigt werden.

### 3.2 Maße (Bereich „Feinanpassung")

Diese Regler entsprechen den Spalten in Größentabellen. Links ist immer kleiner, schmaler oder kürzer, rechts größer, breiter oder länger.

| UI-Regler | Target | wichtig für |
|---|---|---|
| Brustumfang | `measure_bust-circ-decr-incr` | Oberteile, Kleider |
| Unterbrustumfang | `measure_underbust-circ-decr-incr` | BHs, Oberteile |
| Taillenumfang | `measure_waist-circ-decr-incr` | alles |
| Hüftumfang | `measure_hips-circ-decr-incr` | Hosen, Röcke, Kleider |
| Halsumfang | `measure_neck-circ-decr-incr` | Hemden (Kragenweite) |
| Halslänge | `measure_neck-height-decr-incr` | Kragen |
| Schulterbreite | `measure_shoulder-dist-decr-incr` | Oberteile, Jacken |
| Brustbreite vorn | `measure_frontchest-dist-decr-incr` | Oberteile |
| Rückenlänge (Nacken bis Taille) | `measure_napetowaist-dist-decr-incr` | Oberteile, Kleider |
| Abstand Taille bis Hüfte | `measure_waisttohip-dist-decr-incr` | Hosen, Röcke |
| Oberarmumfang | `measure_upperarm-circ-decr-incr` | Ärmel |
| Oberarmlänge | `measure_upperarm-length-decr-incr` | Ärmellänge |
| Unterarmlänge | `measure_lowerarm-length-decr-incr` | Ärmellänge |
| Handgelenkumfang | `measure_wrist-circ-decr-incr` | Bündchen |
| Oberschenkelumfang | `measure_thigh-circ-decr-incr` | Hosen |
| Knieumfang | `measure_knee-circ-decr-incr` | Hosen, Stiefel |
| Wadenumfang | `measure_calf-circ-decr-incr` | Hosen, Stiefel |
| Knöchelumfang | `measure_ankle-circ-decr-incr` | Schuhe, Socken |
| **Beinlänge** (verknüpft, seit 01.12.2026) | `measure_upperleg-height-decr-incr` + `measure_lowerleg-height-decr-incr`, siehe Abschnitt 4 | Hosenlänge, Schrittlänge |

### 3.3 Körperform (Bereich „Feinanpassung")

| UI-Regler | links (min) | rechts (max) | Target |
|---|---|---|---|
| Oberkörper Tiefe | flacher | tiefer | `torso_scale-depth-decr-incr` |
| Oberkörper Länge | kürzer | länger | `torso_scale-vert-decr-incr` |
| V-Form | weniger | mehr | `torso_vshape-decr-incr` |
| Brustmuskeln | weniger | mehr | `torso_muscle-pectoral-decr-incr` |
| Rückenmuskeln | weniger | mehr | `torso_muscle-dorsi-decr-incr` |
| Hüfte Breite | schmaler | breiter | `hip_scale-horiz-decr-incr` |
| Hüfte Tiefe | flacher | tiefer | `hip_scale-depth-decr-incr` |
| Hüfte Höhe | niedriger | höher | `hip_scale-vert-decr-incr` |
| Bauch | flacher | runder | `stomach_pregnant-decr-incr` |
| Po | kleiner | größer | `buttocks_volume-decr-incr` |
| Brustgröße | kleiner | größer | `breast_breastsize` (bei Geschlecht weiblich +100 = 1,7 × `max_…`, siehe unten) |
| Brustform | weicher | fester | `breast_breastfirmness` |
| Brusthöhe | tiefer | höher | `max_breast_trans-down-up` = (Wert + 100) / 100, also 0 … 2 (neu 22.12.2026). Ausnahme vom Min/Max-Prinzip, siehe unten |

**Brust (Entscheidung Christian, 22.12.2026, `regler_version` 4):** Neuer Regler „Brusthöhe“ (MakeHuman `breast/trans-down-up`, dafür GLB neu gebaut; alle bisherigen Targets unverändert). Brustgröße lässt sich bei Geschlecht weiblich weiter nach oben stellen: +100 setzt `max_breast_breastsize` auf 1,7 statt 1,0 (`BRUST_MAX_WEIBLICH` in `regler.js`; getestet 1,0/1,6/2,2, ab ca. 2 wird die Form kantig). Neutral und männlich bleiben bei 1,0. **Skala der Brusthöhe** (Christian, 22.12.2026, nach Test): Die Standardfigur hat die Brust zu tief. Deshalb ist −100 jetzt die Standardfigur (`max_breast_trans-down-up` = 0), 0 hebt die Brust um ca. 1,8 cm (Target = 1) und +100 um ca. 3,6 cm (Target = 2). `min_breast_trans-down-up` (tiefer als die Standardfigur) wird nicht benutzt (`BRUSTHOEHE_VERSATZ` in `regler.js`). Gilt für alle Geschlechter. Ältere Figuren (Version 3) werden umgerechnet, damit sie gleich aussehen (weiblich, Brustgröße > 0: Wert ÷ 1,7).

**Gelöscht am 01.12.2026 (Entscheidung Christian, nach Messung):** Oberkörper Breite (`torso_scale-horiz-decr-incr`, macht den ganzen Rumpf breiter, abgedeckt durch Brust-, Unterbrust- und Taillenumfang), Taillenhöhe (`hip_waist-down-up`, verschiebt nur Rückenlänge und Abstand Taille–Hüfte, abgedeckt durch die beiden Maße-Regler) und Beinstellung (`armslegs_leg-valgus-decr-incr`, O-/X-Beine, ändert kein Maß nennenswert, ohne Bedeutung für die Passform). Die Targets bleiben in der GLB, im Editor immer 0. V-Form bleibt (Verhältnis Schulter zu Taille, kein anderer Regler kann das) und hält jetzt das Schloss der Rückenbreite.

**Anzeige im Editor (Einsortierung Christian, 01.12.2026):** Der Bereich „Arme, Beine, Füße“ zeigt auch die Arm- und Bein-Maße aus 3.2 (Oberarmumfang, Oberarmlänge, Unterarmlänge, Handgelenkumfang, Beinlänge, Oberschenkel-, Knie-, Waden-, Knöchelumfang), geordnet Arme, Beine, Fuß. Unter „Maße“ bleibt der Rumpf. Fachlich bleiben es Maße (Besitzer für Schlösser, Figurtyp); in `regler.js` trennt `FACHLICH` die Logik von der Anzeige (`GRUPPEN`). Die Bereiche haben keinen Erklärtext mehr.

### 3.4 Arme, Beine, Füße (Bereich „Feinanpassung")

| UI-Regler | links (min) | rechts (max) | Target |
|---|---|---|---|
| Fußgröße | kleiner | größer | `armslegs_foot-scale-decr-incr` |
| Oberarme | schlanker | kräftiger | `armslegs_upperarm-fat-decr-incr` |
| Oberschenkel | schlanker | kräftiger | `armslegs_upperleg-fat-decr-incr` |
| Unterschenkel | schlanker | kräftiger | `armslegs_lowerleg-fat-decr-incr` |

Die früheren Regler Oberschenkel-/Unterschenkel-Länge (`armslegs_upperlegs-height-decr-incr`, `armslegs_lowerlegs-height-decr-incr`) sind seit 01.12.2026 stillgelegt (immer 0). Sie wirkten genauso wie die `measure_`-Längen; beides steckt jetzt im Regler „Beinlänge“ (3.2, Abschnitt 4).

### 3.5 Figurtyp (Schnellauswahl)

Die 20 Figurtypen gibt es nur als `max_`. Es sind fertige Körperform-Mischungen. Im Editor sind sie seit 01.12.2026 eine Aktion, die die Maße einstellt (siehe Abschnitt 4, „Figurtyp als Aktion“). Die Beschreibung darunter (immer ein Typ aktiv, Stärke-Regler) gilt nur noch für die Stärke beim Anwenden. Im Editor ist das eine Auswahl (Kacheln oder Dropdown) plus ein Stärke-Regler von 0 bis 100, und es ist immer nur ein Figurtyp aktiv. Die `frau_`-Typen stehen bei der weiblichen, die `mann_`-Typen bei der männlichen Seite des Geschlechtsreglers. Der Editor zeigt nur die Typen, die zum gewählten Geschlecht passen: Weiblich → die `frau_`-Typen und „Hüftbetont", Männlich → die `mann_`-Typen, Neutral → alle, getrennt nach „Weibliche“ und „Männliche Figurtypen“ (Entscheidung Christian, 01.12.2026). Passt ein gewählter Typ nach einem Geschlechtswechsel nicht mehr, wird er abgewählt. Für füllige Figuren lassen sich die Typen mit dem Gewichtsregler kombinieren.

Auswahl, Umbenennung und das Aussortieren von `adrenal` hat Christian am 12.10.2026 entschieden. Vorschaubilder und Begründung stehen in `FIGURTYPEN.md`.

| Target | Anzeige | Bild | ursprünglicher MakeHuman-Name (`bodyshapes/…`) |
|---|---|---|---|
| `max_figur_frau_apfel` | Apfel | Mitte fülliger, Beine schlank | `elvs-fem-apple` |
| `max_figur_frau_birne` | Birne | Hüfte breiter als Schultern | `elvs-fem-triangle` |
| `max_figur_frau_birne-kraeftig` | Birne, kräftig | breite Hüften, kräftige Oberschenkel | `elvs-fem-ovary` |
| `max_figur_frau_sanduhr-kurvig` | Sanduhr, kurvig | schmale Taille, kurvige Brust und Hüfte | `elvs-fem-full-hourglass` |
| `max_figur_frau_sanduhr-schlank` | Sanduhr, schlank | wie oben, schlanker | `elvs-fem-neat-hourglass` |
| `max_figur_frau_v-form` | V-Form | Schultern betont, Hüfte schmal | `elvs-fem-invert-triangle` |
| `max_figur_frau_rechteck` | Rechteck | Taille kaum betont | `elvs-fem-rectangle` |
| `max_figur_frau_raute` | Raute | Mitte und Hüfte etwas breiter, Schultern schmal | `elvs-fem-diamond` |
| `max_figur_frau_saeule` | Schlanke Säule | schlank, gerade | `elvs-fem-lean-column` |
| `max_figur_frau_bauchbetont` | Bauchbetont | runder Bauch, sonst schlank | `elvs-fem-liver` |
| `max_figur_frau_vollschlank` | Vollschlank | rundum füllig | `elvs-fem-thyroid` |
| `max_figur_mann_apfel` | Apfel | Bauch und Brust fülliger | `elvs-man-apple` |
| `max_figur_mann_birne` | Birne | Hüfte breiter als Schultern | `elvs-man-triangle` |
| `max_figur_mann_hueftbetont` | Hüftbetont (für beide Geschlechter) | Hüfte und Oberschenkel weicher | `elvs-man-gonadal` |
| `max_figur_mann_v-form` | V-Form | breite Schultern, schmale Hüfte | `elvs-man-invert-triangle` |
| `max_figur_mann_trapez` | Trapez (athletisch) | breite Schultern, mittlere Taille | `elvs-man-trapezoid` |
| `max_figur_mann_rechteck` | Rechteck | gerade, Taille kaum abgesetzt | `elvs-man-rectangle` |
| `max_figur_mann_saeule` | Schlanke Säule | schlank, gerade | `elvs-man-lean-column` |
| `max_figur_mann_bauchbetont` | Bauchbetont | runder Bauch | `elvs-man-liver` |
| `max_figur_mann_vollschlank` | Vollschlank | sehr füllig, großer Bauch | `elvs-man-thyroid` |

Aussortiert, aber in `Avatar_Aussehen_spaeter.blend` erhalten: `elvs-fem-adrenal` und `elvs-man-adrenal` (wirken unnatürlich). Die ursprünglichen Namen der übrigen Typen stammen aus einem unwissenschaftlichen „Drüsentyp"-Modell (adrenal, liver, ovary, thyroid, gonadal) und dürfen in der App nicht auftauchen.

## 4. Verknüpfte Regler

Ein UI-Regler darf mehrere Targets gleichzeitig bewegen. Das kostet keinen Speicher, weil nur Werte gesetzt werden. Jede Verknüpfung wird hier mit Gewichtung eingetragen, damit klar bleibt, was ein Regler wirklich tut.

| UI-Regler | bewegt | Status |
|---|---|---|
| Geschlecht, Körperhaltung | `gender` nur −100, 0, +100; `age` wie bisher. Geschlecht steht als eigene Auswahl über der Grundform; ein Wechsel fängt die Figur neu an (alle Regler 0, Schlösser auf Anfang = nur Körpergröße gesperrt), ist schon etwas eingestellt oder gesperrt, fragt vorher ein Fenster nach (Entscheidung Christian, 01.12.2026; vorher konnten Schlösser den Wechsel blockieren) | entschieden (Christian, 12.10.2026; Auswahl 01.12.2026) |
| **Feste Körpergröße** (alle Regler) | Solange das Schloss an der Körpergröße zu ist (Standard), stellt allein der Regler „Körpergröße“ die Größe ein (Entscheidung Christian, 01.12.2026). Ist es offen, ist der Größenregler nicht bedienbar und die anderen Regler dürfen die Größe mitverändern (siehe „Schlösser“). Alle anderen Targets, die nebenbei die Größe ändern (u. a. `gender` ±7 cm, `age` bis −105,8 cm, Ober-/Unterschenkellänge bis +10,4 cm, Oberkörper-, Rücken-, Halslänge), werden über `height` ausgeglichen: Ihre cm aus `wirkung_je_target_cm` werden mit der Wirkung des Größenreglers verrechnet und wieder auf `min_height` oder `max_height` verteilt (nie beide). **Mögliche Grenze** (Entscheidung Christian, 01.12.2026): Mehr als das volle `height`-Target (−36,7 bis +72,3 cm, davon 97 % nutzbar, der Rest bleibt für das Nachmessen) kann der Ausgleich nicht liefern. Verlangen die Regler zusammen mehr, etwa sehr groß und zugleich Körperhaltung ganz links und kurze Beine, geht der gerade bewegte Regler nur noch bis zur möglichen Grenze. Der gesperrte Teil der Spur ist dunkler markiert, eine nicht mögliche Geschlecht-Stufe ist ausgegraut. Für alte Entwürfe ohne diese Grenze darf `height` als Sicherheitsnetz bis 1,5 gehen. Wer die Beine länger macht, bekommt also längere Beine bei gleicher Größe, der Rest wird gleichmäßig kleiner skaliert. Weil die Targets nicht ganz unabhängig wirken, misst der Editor nach und gleicht den Rest (bis ~1 cm) zusätzlich aus. Damit gilt: Körpergröße = Standardfigur 165,9 cm + Wirkung des Größenreglers (−36,7 cm bei −100, +72,3 cm bei +100). Gespeichert werden weiter nur die Reglerwerte. Code: `regler.js` (`groesseAusgleichen`, `groesseDurchRegler`), `konfigurator.js` (`masseZeigen`) | entschieden (Christian, 01.12.2026) |
| **Grenze der Körpergröße** | Erlaubt sind **Frau 110–210 cm, Mann 120–220 cm, Neutral 110–220 cm** (Entscheidung Christian, 15.12.2026; Neutral deckt beide ab), mit und ohne Größen-Schloss (`GROESSE_GRENZEN_CM`). Der Regler „Körpergröße“ hat dafür seit `regler_version` 3 eine eigene Skala in cm: −100 = −55,9 cm, +100 = +54,1 cm gegenüber der Standardfigur 165,9 cm (bei festem Schloss also genau 110 bzw. 220 cm; bei offenem Schloss kommt die Größenwirkung von Geschlecht u. a. dazu). Er geht wie bei den anderen möglichen Grenzen nur bis zur Grenze seines Geschlechts, der Rest der Spur ist dunkel; bei offenem Schloss halten auch alle anderen Regler, die die Größe ändern, dort an. **Zweite Stufe** (Entscheidung Christian, 15.12.2026): `height` allein reicht nur bis ca. 137 cm (Mann) bzw. 123 cm (Frau). Ist es zu 97 % ausgeschöpft, kürzt bzw. verlängert der Größenregler zusätzlich `measure_neck-height` (Halslänge, ergänzt 15.12.2026), `measure_napetowaist-dist` (Rückenlänge), `torso_scale-vert` (Oberkörper-Länge; teilt sich mit der Rückenlänge den Abschnitt Nacken–Taille je zur Hälfte, ergänzt auf Christians Wunsch 15.12.2026), `measure_waisttohip-dist` (Abstand Taille–Hüfte), `measure_upperleg-height` und `measure_lowerleg-height` (Beine), und zwar gleichmäßig um denselben Anteil ihrer Standardlänge; ist einer am Anschlag, machen die anderen allein weiter. Gesperrte Maße bleiben, dann gehen nur die übrigen mit, so weit sie können (Wunsch Christian, 15.12.2026). Bei gesperrter Schrittlänge gehen zuerst die freien Teile (Hals, Rücken, Oberkörper, Taille–Hüfte) und erst danach `height`, weil `height` 62 % seiner Wirkung aus den Beinen nimmt und der Regler „Beinlänge“ das sonst schnell nicht mehr ausgleichen kann (gemessen: Mann mit gesperrter Schrittlänge vorher min. 157,6 cm, jetzt 140,8 cm; Frau 140,1 cm). Andere Sperren: Rücken gesperrt → Mann min. 122,2 cm, Taille–Hüfte oder Hals gesperrt → 120 cm. Die Reglerwerte dieser Regler ändern sich dabei nicht, gespeichert wird nur der Größenregler. Gemessen (headless Chromium): Mann 119,9–120,1 / 220,0 cm, Frau 109,8–110,3 / 210,3 cm, Neutral 110,0 / 220,0 cm, Schloss auf/zu ohne Sprung. Bei 120 cm (Mann) ist die Schrittlänge 51 cm (42 % der Größe statt 47 %), weil schon `height` die Beine überproportional kürzt. Code: `regler.js` (`GROESSE_GRENZEN_CM`, `GROESSE_REGLER_CM`, `GROESSE_STUFE2`, `berechnen`, `hoeheVerteilen`, `stufeZwei`, `groesseAusserhalb`) | entschieden (Christian, 15.12.2026) |
| **Beinlänge** | Ein Regler `beinlaenge` statt der vier Längenregler. Links: `min_measure_upperleg-height-decr-incr` × 0,56 und `min_measure_lowerleg-height-decr-incr` × 1, rechts: `max_measure_upperleg-height-decr-incr` × 0,53 und `max_measure_lowerleg-height-decr-incr` × 1. Die Gewichte sind so gewählt, dass Ober- und Unterschenkel um denselben Anteil ihrer Standardlänge wachsen (rechnet `beinGewichteSetzen()` aus `messpunkte.json`). Gemessen wird die Schrittlänge, mit cm-Feld und Schloss. Bei fester Körpergröße weicht der Anteil leicht ab (gemessen +5,0 % / +6,5 % bei +100), weil der Größenausgleich die Figur ungleichmäßig skaliert. Alte Entwürfe bekommen den Mittelwert der bisherigen vier Längenregler. Begründung: die `armslegs_`- und `measure_`-Längen wirken gleich, und unterschiedliche Ober-/Unterschenkel-Verhältnisse sind selten und für Hosen kaum relevant. | entschieden (Christian, 01.12.2026) |
| **Schlösser** | Neben jedem cm-Wert ein Vorhängeschloss. Zu = dieser cm-Wert bleibt fest: der Regler und sein cm-Feld sind gesperrt, und wenn andere Regler das Maß verändern würden, stellt der Editor den zugehörigen Regler des Maßes (`BESITZER` in `regler.js`: der Maße-Regler des Maßes, sonst der erste Regler mit diesem Maß) automatisch nach. Geht das nicht mehr, stoppt der bewegte Regler an der möglichen Grenze (dunkle Spur). Offen = der Wert darf mitwandern. Standard: nur die Körpergröße ist zu. Die Schlösser stehen nur im `localStorage` des Browsers, nicht in der Datenbank. Wie ein Figurtyp mit Schlössern umgeht, steht in der Zeile **Figurtyp über Regler**. Code: `regler.js` (`halten`, `moeglicherBereich`, `bisMoeglich`), `konfigurator.js` (`schlossUmschalten`, `masseZeigen`) | entschieden (Christian, 01.12.2026) |
| **Figurtyp als Aktion** | Seit 01.12.2026 (Entscheidung Christian) ist ein Figurtyp keine eigene Form mehr (`max_figur_<typ>` bleibt im Editor 0) und wird nicht gemerkt. Ein Klick auf einen Typ stellt die Maße ein: Ziel je Maß = Maß der Figur nur mit der Grundform (Geschlecht, Gewicht, Muskeln …) + Wirkung des Figurtyps bei der gewählten Stärke laut `wirkung_je_target_cm`. Berücksichtigt werden nur Maße mit eigenem Regler unter „Maße“ und mindestens 0,3 cm Wirkung bei 100 %. Eingestellt wird über den Maße-Regler (`BESITZER`), am Anschlag helfen andere freie Regler mit demselben Maß (z. B. „Bauch“ bei der Taille, „Po“ bei der Hüfte). Freie Maße werden ganz geändert, nicht ganz mögliche bis zur Grenze, gesperrte gar nicht (Meldung nennt beides). Danach ist alles frei weiter einstellbar. Erneut klicken wendet den Typ wieder an und ergibt dasselbe Ziel, z. B. nach dem Öffnen eines Schlosses; eine andere Stärke wendet den zuletzt geklickten Typ neu an, Stärke 0 stellt seine Maße auf die Grundform. Nachteil, bewusst in Kauf genommen: Die Feinform zwischen den Messstellen geht verloren, die Maße stimmen auf etwa 0,5 cm. Ohne Schlösser erreichen bei 60 % 15 der 20 Typen alle Maße, bei 100 % 13. Code: `regler.js` (`figurtypAnwenden`, `halten` mit Helfern), `konfigurator.js` (`figurtypWaehlen`) | entschieden (Christian, 01.12.2026) |
| Gesamtumfang | alle Umfang-Maße aus 3.2 (bust, underbust, waist, hips, neck-circ, upperarm-circ, wrist, thigh, knee, calf, ankle) je mit Gewicht 1,0 | Vorschlag, im Editor testen |

Weitere Verknüpfungen, etwa Geschlecht mit Brustgröße oder passendem Figurtyp, sind ausdrücklich erwünscht. Sie kommen aber erst in diese Tabelle, wenn das Team sie beschlossen hat.

## 5. Offen

- ~~Zentimeter-Zuordnung~~ erledigt am 12.10.2026: Der Editor misst die cm direkt an der Figur, siehe `ZENTIMETER.md`. Die Begrenzung des Größen-Reglers ist seit 15.12.2026 eine Grenze in cm je Geschlecht (Frau 110–210 cm, Mann 120–220 cm, Neutral 110–220 cm, Abschnitt 4 „Grenze der Körpergröße“).
- Beschriftung von `bodyproportions` am Modell prüfen.
- Aussehen (Gesicht, Kopf, Hände) liegt in `Avatar_Aussehen_spaeter.blend` und bekommt später eine eigene Tabelle hier.
