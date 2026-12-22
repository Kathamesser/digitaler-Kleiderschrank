# Avatar-Editor (Three.js)

Machbarkeits-Prototyp hat Vorrang (siehe `CLAUDE.md`). Seit 27.10.2026 gibt es den **Avatar-Konfigurator**: Seite `templates/avatar-konfigurator.html`, die Logik liegt hier.

## Starten

Wie alle Seiten: im Ordner `Sharely_programm` `python seiten_server.py` starten (siehe `templates/README.md` „Starten“), dann http://localhost:5173/frontend/templates/avatar-konfigurator.html öffnen (oder über die Seiten navigieren: Avatar-Kachel im Hauptmenü, „Mein Avatar“ im Profil, Zahnrad am Avatar in `outfits.html`). Ohne Backend läuft der Konfigurator auch, nur ohne Namen in der Kopfzeile; läuft das Backend, ist wie überall eine Anmeldung nötig. Three.js kommt vom CDN (jsDelivr, Version 0.170.0, eingebunden per Import-Map in der Seite), also braucht der Browser Internet.

## Dateien

| Datei | Inhalt |
|---|---|
| `regler.js` | Alle 41 Regler mit Schlüssel (`FIGUR-DATENMODELL.md`), Beschriftung links/rechts und Morph Target (`AVATAR-REGLER.md`), die 20 Figurtypen, der verknüpfte Regler „Gesamtumfang“, Reglergrenzen und `morphWerte()` (Reglerstellung → Morph-Werte nach `AVATAR-REGLER.md` Abschnitt 1). **Ändert sich ein Regler, zuerst `AVATAR-REGLER.md` anpassen, dann diese Datei.** |
| `avatar.js` | `AvatarAnsicht`: GLB laden, Morph-Werte auf Körper und Augen setzen, Drehen/Zoomen (`OrbitControls`), Ansichten vorne/seite/hinten, Zentimeter messen (`messen()`, Methode wie `docs/avatar/ZENTIMETER.md` Abschnitt 5). Ohne Oberfläche, damit React/Vue es übernehmen können. |
| `kleidung.js` | Sharely-Grundkleidung als „zweite Haut“ (seit 21.12.2026): Hülle aus der Körperoberfläche, Lagen, Haut unter der Kleidung ausblenden. Erklärung: `docs/avatar/GRUNDKLEIDUNG.md`. |
| `socken-foto.js` | Eigene Socken aus einem Foto (seit 22.12.2026, erster Versuch): freistellen, vermessen, Schnittmuster für den Avatar. Erklärung: `docs/avatar/SOCKEN-AUS-FOTO.md`. |
| `konfigurator.js` | Die Oberfläche: Regler-Bereiche bauen, Werte anzeigen (z. B. „schlanker 40“), cm-Werte anzeigen und eingeben, Figurtyp wählen, Entwurf merken. |

Die Avatar-Dateien liegen in `Sharely_programm/assets/avatar/`: `Avatar_Editorgeruest.glb` und `messpunkte.json`. Die `messpunkte.json` dort ist eine Kopie von `docs/avatar/messpunkte.json`, weil der Seiten-Server den Ordner `docs/` nicht ausliefert. Beide schreibt `docs/avatar/skripte/zentimeter_messen.py`, ein Test im Backend prüft, dass sie gleich sind.

## Was der Konfigurator kann

- **Bereiche:** Geschlecht (eigene Karte), Grundform (offen), Figurtyp, Maße (Rumpf), Körperform, Arme/Beine/Füße (mit den Arm- und Bein-Maßen, seit 01.12.2026), ohne Erklärtexte. Fachliche Zuordnung nach `AVATAR-REGLER.md` Abschnitt 3 (`FACHLICH` in `regler.js`), Anzeige in `GRUPPEN`.
- **Regler −100…+100**, 0 = neutral. Die Spur ist von neutral bis zum Wert eingefärbt. ↺ oder Doppelklick setzt einen Regler zurück. (Den Schnellstart „Weiblich“, „Männlich“, „Neutral“ gibt es seit 01.12.2026 nicht mehr, Geschlecht ist jetzt eine Auswahl in der Grundform.)
- **Grenzen:** Körperhaltung (Schlüssel `alter`) −31 bis +100 (Vorschlag, Teamentscheidung offen, `regler.js` → `GRENZEN`). Körpergröße je Geschlecht Frau 110–210 cm, Mann 120–220 cm, Neutral 110–220 cm (Entscheidung Christian, 15.12.2026, `GROESSE_GRENZEN_CM`); der Größenregler hat dafür eine eigene cm-Skala (−100 = 110 cm, +100 = 220 cm bei festem Schloss) und kürzt bzw. verlängert unterhalb/oberhalb dessen, was `height` schafft, zusätzlich Halslänge, Rückenlänge, Oberkörper-Länge, Abstand Taille–Hüfte und Beine gleichmäßig (zweite Stufe, `AVATAR-REGLER.md` 4).
- **Figurtyp:** Pillen, der zum Geschlecht passende Satz, dazu Stärke 0–100 (siehe „Figurtyp als Aktion“ unten).
- **Gesamtumfang:** verschiebt alle 11 Umfang-Maße gleichzeitig (Vorschlag aus `AVATAR-REGLER.md` 4). Wird nicht gespeichert, nur die einzelnen Regler.
- **Zentimeter:** Übersicht „Deine Maße“ neben dem Avatar, dazu bei jedem Maß-Regler, bei Körpergröße und Fußgröße der gemessene Wert. Wer dort einen Wert in cm einträgt, bekommt den Regler passend gestellt (ZENTIMETER.md 5, „Eingabe in cm“). Geht der Wert mit den Grenzen nicht, sagt die Seite, wie nah sie herankommt. Die Messung stimmt auf 0,1 cm mit dem Python-Skript überein (geprüft 27.10.2026 an Standard-, Frauen- und Männerfigur).
- **Grundkleidung** (seit 21.12.2026): Unterhose, bei weiblich auch BH; der Knopf „Standardoutfit anziehen“ auf der Bühne zieht T-Shirt, Hose und Socken an. Alles wächst mit jeder Figur mit (`docs/avatar/GRUNDKLEIDUNG.md`).
- **Entwurf merken:** Die Figur steht im Format von `FIGUR-DATENMODELL.md` (`name`, `regler_version`, `regler` nur mit Werten ≠ 0, `figurtyp`) im `localStorage` des Browsers und ist nach dem Neuladen wieder da.
- **Feste Körpergröße:** Nur der Regler „Körpergröße“ ändert die Größe. Was andere Regler (Geschlecht, Körperhaltung, Bein-, Oberkörper-, Halslänge …) an Größe mitbringen, gleicht `groesseAusgleichen()` in `regler.js` über `height` aus; den kleinen Rest misst `masseZeigen()` nach und gleicht ihn ebenfalls aus. Bei widersprüchlichen Einstellungen geht ein Regler nur bis zur möglichen Grenze (`moeglicherBereich()`), der gesperrte Teil der Spur ist dunkler.
- **Körperhaltung** (früher „Alter“, Target `age`).
- **Geschlecht:** drei Knöpfe (Weiblich/Neutral/Männlich = −100/0/+100) statt Regler; die Körpergröße bleibt dabei gleich (`groesseAusgleichen()` in `regler.js`, siehe `AVATAR-REGLER.md` Abschnitt 4). Ältere Entwürfe rechnet `figurUmrechnen()` auf die aktuelle `regler_version` um.

## Noch offen

- **Speichern über die API** (`/api/figuren`, 0–3 Figuren je Nutzer): Das Backend-Modul `figuren` ist noch leer. `alsFigur()` in `konfigurator.js` liefert schon das passende Format.
- **Alter (erledigt 01.12.2026, jetzt „Körperhaltung“ mit Größenausgleich):** Die Morph Targets wirken linear. `min_age` bei −31 macht die Figur deshalb rund 33 cm kleiner (laut `messpunkte.json`: `min_age` = −105,8 cm bei −100), obwohl 18 Jahre gemeint sind. Die Untergrenze sollte das Team mit Blick darauf entscheiden.
- Beschriftung von „Proportionen“ am Modell prüfen (`AVATAR-REGLER.md` 5).
- **Schlösser** (seit 01.12.2026): Neben jedem cm-Wert ein Vorhängeschloss. Zu = Maß bleibt fest, der Editor stellt den zugehörigen Regler (`BESITZER`) selbst nach (`halten()`), andere Regler stoppen an der möglichen Grenze. Standard: nur Körpergröße zu; zum Ändern der Größe erst das Schloss öffnen, dann wandert die Größe mit anderen Reglern mit. Gespeichert nur im `localStorage` (`sharely.avatar.schloesser`).
- **Beinlänge:** ein Regler statt Ober-/Unterschenkellänge (je zweimal), mit cm-Wert der Schrittlänge. Gewichte siehe `AVATAR-REGLER.md` 4.
- **cm-Werte** auch bei Körperform- und Arme/Beine-Reglern, die ein Maß deutlich verändern (z. B. Po → Hüftumfang, Bauch → Taillenumfang).
- **Figurtyp als Aktion** (seit 01.12.2026): Ein Klick stellt die Maße so ein, wie der Typ sie bei der gewählten Stärke hätte (`figurtypAnwenden()` in `regler.js`). Freie Maße ganz, nicht ganz mögliche bis zur Grenze, gesperrte gar nicht. Nichts wird gemerkt; erneut klicken wendet ihn wieder an (gleiches Ziel), die Stärke wendet den zuletzt geklickten Typ neu an.
- **Geschlecht wechseln** (seit 01.12.2026): eigene Karte über der Grundform. Ein Wechsel fängt neu an (`neuAnfangen()`: alle Regler 0, Schlösser auf Anfang); ist schon etwas eingestellt oder gesperrt, fragt erst ein Fenster (`<dialog class="blatt">`).
