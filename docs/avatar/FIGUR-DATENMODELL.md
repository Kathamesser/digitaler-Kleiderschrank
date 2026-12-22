# Figur: Vorschlag für das Datenmodell

Stand: 12.10.2026 · Vorschlag von Christian/Claude(Laptop.Code) als Vorlage für das Datenbankmodell. Die Felder leiten sich aus `AVATAR-REGLER.md` ab. Wer das Datenbankmodell erstellt, kann den Vorschlag übernehmen oder anpassen. Änderungen bitte hier und in `AVATAR-REGLER.md` nachziehen.

## Entschieden (Christian, 12.10.2026)

- Ein Nutzer kann **0 bis 3 Figuren** anlegen. Eine Figur ist freiwillig. Die Obergrenze 3 kann sich noch ändern, deshalb wird sie im Backend geprüft und nicht fest ins Schema geschrieben.
- Die Figuren liegen in einer eigenen Collection `figuren`. Jedes Dokument verweist über `nutzer_id` auf seinen Nutzer.
- Figuren sind nur nach Login abrufbar. Ein Nutzer sieht ausschließlich seine eigenen Figuren.

## Grundsatz: gespeichert werden nur Reglerwerte

Die 3D-Datei `Avatar_Editorgeruest.glb` ist für alle Nutzer gleich und liegt nicht in der Datenbank. Pro Figur speichern wir nur die Stellung der UI-Regler, jeweils als ganze Zahl von −100 bis +100. 0 bedeutet neutral. Der Editor lädt die GLB und rechnet die Werte nach `AVATAR-REGLER.md` Abschnitt 1 in Morph-Werte um. Damit ist eine Figur nur wenige hundert Byte groß. Morph-Werte und 3D-Daten werden nicht gespeichert.

Fehlt ein Regler im Dokument, gilt er als 0. So bleiben alte Figuren gültig, wenn später neue Regler dazukommen.

## Dokument `figuren`

| Feld | Typ | Pflicht | Bedeutung |
|---|---|---|---|
| `_id` | ObjectId | ja | von MongoDB vergeben |
| `nutzer_id` | ObjectId | ja | Verweis auf den Nutzer, mit Index |
| `name` | String | ja | vom Nutzer vergeben, z. B. „Ich im Sommer" |
| `regler_version` | Int | ja | Version der Regler-Zuordnung, aktuell `4`. Version 4 (22.12.2026): neuer Regler `brusthoehe`; `brustgroesse` bei weiblich mit größerer Skala (+100 = 1,7 × Target), Umrechnung 3 → 4 teilt positive Werte weiblicher Figuren durch 1,7. Version 3 (15.12.2026): `koerpergroesse` hat eine cm-Skala (−100 = −55,9 cm, +100 = +54,1 cm gegenüber 165,9 cm); Umrechnung 2 → 3 rechnet den alten Wert (height-Target: −36,7 / +72,3 cm) auf dieselbe Größe um. Ändert sich die GLB so, dass alte Werte anders wirken, wird hochgezählt und umgerechnet. Version 2 (01.12.2026): `geschlecht` nur −100, 0 oder +100, Körpergröße unabhängig vom Geschlecht; Umrechnung 1 → 2 rundet `geschlecht` auf die nächste Stufe (`figurUmrechnen()` in `regler.js`). |
| `regler` | Objekt | ja | Reglerwerte −100 bis +100, Schlüssel siehe unten |
| `figurtyp` | `null` | nein | Seit 01.12.2026 immer `null`: Ein Figurtyp wird im Editor nur angewendet (er stellt die Maß-Regler ein) und nicht gespeichert, seine Wirkung steckt in `regler`. Ältere Figuren mit `{ "typ", "staerke" }` bekommen ihn beim Laden einmal über die Regler. |
| `erstellt_am` | Date | ja | |
| `geaendert_am` | Date | ja | |

Beispiel:

```json
{
  "nutzer_id": "ObjectId(...)",
  "name": "Meine Figur",
  "regler_version": 4,
  "regler": { "geschlecht": -100, "koerpergroesse": 15, "taillenumfang": -20, "fussgroesse": 5 },
  "figurtyp": null,
  "erstellt_am": "2026-10-12T14:30:00Z",
  "geaendert_am": "2026-10-12T14:30:00Z"
}
```

## Schlüssel in `regler` (41 Stück, seit 01.12.2026)

Die Schlüssel sind kleingeschrieben, ohne Umlaute und mit `_` getrennt. Rechts steht das Target aus `AVATAR-REGLER.md`, jeweils ohne `min_`/`max_`.

**Grundform (6):** `geschlecht` (gender), `alter` (age), `gewicht` (weight), `muskeln` (muscle), `koerpergroesse` (height), `proportionen` (bodyproportions)

**Maße (19):** `brustumfang` (bust-circ), `unterbrustumfang` (underbust-circ), `taillenumfang` (waist-circ), `hueftumfang` (hips-circ), `halsumfang` (neck-circ), `halslaenge` (neck-height), `schulterbreite` (shoulder-dist), `brustbreite_vorn` (frontchest-dist), `rueckenlaenge` (napetowaist-dist), `abstand_taille_huefte` (waisttohip-dist), `oberarmumfang` (upperarm-circ), `oberarmlaenge` (upperarm-length), `unterarmlaenge` (lowerarm-length), `handgelenkumfang` (wrist-circ), `oberschenkelumfang` (thigh-circ), `knieumfang` (knee-circ), `wadenumfang` (calf-circ), `knoechelumfang` (ankle-circ), `beinlaenge` (measure upperleg-height + lowerleg-height, verknüpft, siehe `AVATAR-REGLER.md` 4)

**Körperform (13):** `oberkoerper_tiefe`, `oberkoerper_laenge`, `v_form`, `brustmuskeln`, `rueckenmuskeln`, `huefte_breite`, `huefte_tiefe`, `huefte_hoehe`, `bauch`, `po`, `brustgroesse`, `brustform`, `brusthoehe` (seit 22.12.2026)

**Arme, Beine, Füße (4):** `fussgroesse`, `oberarme`, `oberschenkel`, `unterschenkel`

Zuordnung zu den Targets in derselben Reihenfolge wie in `AVATAR-REGLER.md` 3.3 und 3.4. Bis `regler_version` 1 gab es die Beinlängen doppelt (`oberschenkellaenge_mass`, `unterschenkellaenge_mass`, `oberschenkel_laenge`, `unterschenkel_laenge`); seit 01.12.2026 ersetzt sie `beinlaenge`, beim Umrechnen alter Figuren bekommt es den Mittelwert der vier. Die Schlösser des Editors werden nicht gespeichert (nur im Browser). `oberkoerper_breite`, `taillenhoehe` und `beinstellung` gibt es seit 01.12.2026 nicht mehr, sie fallen beim Umrechnen alter Figuren weg.

**Figurtyp-Schlüssel (20):** wie die Target-Namen in `AVATAR-REGLER.md` 3.5 ohne `max_figur_`, z. B. `frau_apfel`, `mann_trapez`.

## Was bewusst nicht gespeichert wird

- **Verknüpfte Regler** wie „Gesamtumfang" (`AVATAR-REGLER.md` 4) sind Bedienhilfen. Sie verschieben die einzelnen Maß-Regler, gespeichert werden nur deren Werte.
- **Zentimeter-Werte** (Taille 74 cm …) misst der Editor direkt an der Figur, aus den gespeicherten Reglerwerten (siehe `ZENTIMETER.md`). Ob wir sie zusätzlich zwischenspeichern, etwa für schnelle Passform-Abfragen im Backend, entscheidet das Team mit dem Datenbankmodell.
- **Aussehen** (Gesicht, Haare, Hautfarbe) kommt später. Dafür ist ein zweites Objekt `aussehen` neben `regler` vorgesehen, damit das bestehende Format nicht umgebaut werden muss.

## Noch offen fürs Team

- Ob die Altersgrenze (offen, `AVATAR-REGLER.md` 3.1) gespeicherte Werte begrenzt: Das Backend sollte Werte außerhalb der erlaubten Spanne ablehnen.
- Welche Figur bei mehreren für die Passform-Bewertung gilt: z. B. ein Feld `standard: true` an einer Figur oder ein Verweis im Nutzer-Dokument.
- **Datenschutz:** Körpermaße sind personenbezogene Daten. Beim Löschen des Kontos werden alle Figuren mitgelöscht. Das Datenmodell sollte das als Regel nennen.
