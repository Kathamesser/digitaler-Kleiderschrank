# Bilder für die Kleidungserkennung sammeln

Anleitung für das Team und die Claudes des Teams. Stand 30.12.2026, Ansprechpartner: Christian (Issue #108).

## Worum es geht

Sharely soll auf einem Foto selbst erkennen, um welche Kleidungsart es sich handelt. Christian trainiert dafür zwei eigene Modelle: Modell 1 findet das Kleidungsstück im Bild, Modell 2 bestimmt die Klasse. Dafür brauchen wir viele echte Fotos von verschiedenen Kleidungsstücken auf verschiedenen Untergründen.

Die Trainingsumgebung liegt nur bei Christian und vorerst nicht auf GitHub. Gesammelt wird im OneDrive-Ordner **`Bilder_Sharely/Kleidungsarten`**, den Christian freigibt. Den Freigabelink bitte bei Christian holen. **Er gehört nicht in dieses Repo, denn es ist öffentlich.**

## So geht es

1. Ein Kleidungsstück fotografieren.
2. Das Foto in den Ordner der passenden Klasse legen. **Der Ordner bestimmt die Klasse**, der Dateiname ist egal.
3. Fertig. Christian übernimmt die Bilder, zieht die Rahmen und trainiert.

Ordner bitte nicht umbenennen und keine neuen anlegen: Die Namen müssen genau so heißen wie im Trainingsprogramm.

## Welche Klasse ist richtig?

| Ordner | Gehört hinein | Gehört nicht hinein |
|---|---|---|
| `shirts` | T-Shirts, Poloshirts, Crop-Tops **mit** Ärmeln (auch ganz kurzen), Langarmshirts ohne Knopfleiste, Unterhemden mit Ärmeln | Ärmelloses (→ `tops`), Blusen, Hemden, Pullover |
| `tops` | **ärmellose** Oberteile zum Überziehen: Tanktops, Trägertops, Spaghettitops, trägerlose Tops, ärmellose Crop-Tops, ärmellose Unterhemden, ärmellose Blusen ohne durchgehende Knopfleiste | alles mit Ärmeln (→ `shirts`), Bustiers und Sport-BHs (→ `bhs`), Westen (→ `jacken`), Strickwesten (→ `pullover`), Kleider |
| `blusen` | leichte, meist fließende Damenoberteile, auch ohne Kragen; ärmellose nur mit durchgehender Knopfleiste | ärmellose ohne Knopfleiste (→ `tops`), Hemden mit festem Hemdkragen |
| `hemden` | festes Oberteil mit Hemdkragen und durchgehender Knopfleiste | Blusen, Hemdjacken (→ `jacken`) |
| `pullover` | Pullover, Hoodies (auch mit Reißverschluss), Sweatshirts, Cardigans, Strickwesten | Jacken mit Futter |
| `hosen` | Jeans, Stoffhosen, Leggings, Jogginghosen, 7/8-Hosen | Shorts, Latzhosen (→ `einteiler`) |
| `shorts` | kurze Hosen bis einschließlich Knie, weite Boxershorts | enge Boxershorts (→ `unterhosen`) |
| `roecke` | Röcke in jeder Länge | Kleider |
| `kleider` | Kleider in jeder Länge | Jumpsuits (→ `einteiler`) |
| `jacken` | Jacken, Mäntel, Blazer, Westen | Cardigans, Strickwesten (→ `pullover`) |
| `schuhe` | Sneaker, Halbschuhe, Sandalen, Stiefeletten, Stiefel, einzeln oder als Paar | Socken |
| `socken` | Socken, Kniestrümpfe, einzeln oder als Paar | Strumpfhosen |
| `bhs` | BHs, Bustiers, Sport-BHs | Crop-Tops (→ `tops` oder `shirts`) |
| `unterhosen` | Slips, enge Boxershorts, Tangas | weite Boxershorts (→ `shorts`), Unterhemden (→ `tops` oder `shirts`) |
| `einteiler` | Jumpsuits, Overalls, Latzhosen, Playsuits | Kleider |
| `accessoires` | Mützen, Gürtel, Schals, Taschen, Schmuck | Schuhe, Socken |

**Im Zweifel** entscheidet die Form, nicht Farbe, Muster oder Material. Passt ein Teil trotzdem nirgends eindeutig (zum Beispiel Strumpfhosen, die noch keine Klasse haben), bitte nicht raten, sondern weglassen und Christian fragen. Ein falsch einsortiertes Bild schadet mehr als ein fehlendes.

## Das Foto

- **Ein Kleidungsstück pro Foto.** Ein Paar Schuhe oder Socken zählt als eins, bitte dicht zusammenlegen.
- **Ganz im Bild**, nichts abgeschnitten, nicht unscharf.
- **Keine Personen** und keine persönlichen Dinge im Hintergrund. Das Teil liegt oder hängt, niemand trägt es.
- **Abwechslung beim Untergrund:** Holz, Teppich, Bett, Sofa, Fliesen, Bügel an der Tür.
- **Abwechslung bei Lage, Licht und Winkel:** auch gedreht oder leicht zerknittert, so wie Nutzer später fotografieren.
- **Lieber viele verschiedene Teile als viele Fotos vom selben Teil.** Zwei bis drei Fotos pro Teil auf verschiedenen Untergründen reichen.
- **Mehrere Fotos vom selben Teil am Namen erkennbar machen**, zum Beispiel `katha_hose1_a.jpg` und `katha_hose1_b.jpg`. Dasselbe Teil darf nie gleichzeitig im Training und im Test vorkommen, sonst sehen die Ergebnisse besser aus, als sie sind.
- **Nur selbst fotografierte Bilder**, keine aus dem Internet oder aus Onlineshops (Bildrechte).

## Dateiformat und Datenschutz

- Erlaubt sind **JPG, JPEG, PNG, WEBP und BMP**. **HEIC vom iPhone geht nicht.** Dort vor dem Fotografieren unter Einstellungen → Kamera → Formate „Maximale Kompatibilität“ wählen oder die Bilder als JPG exportieren.
- **Standort ausschalten:** Handyfotos enthalten oft GPS-Daten, und das Trainingsprogramm entfernt sie aus den Originalfotos nicht. Den Standort in der Kamera-App abschalten oder vor dem Hochladen entfernen.

## Was gerade am meisten hilft

Erster Test der Modelle am 28.12.2026 mit 250 unbekannten Bildern: Gefunden wurde das Teil immer, die Klasse stimmte bei 83 von 120 echten Fotos und bei 118 von 130 Shopbildern. Besonders gebraucht werden:

1. `pullover` (nur 3 von 10 richtig), vor allem Hoodies mit Reißverschluss und Cardigans, sie werden oft für Jacken gehalten
2. `tops` (neue Klasse seit 30.12.2026, erst wenige Bilder), dazu `blusen`, `kleider`, `shirts` und `einteiler`
3. `socken`, `bhs` und `unterhosen` auf echten Untergründen, bisher gibt es fast nur Shopbilder mit weißem Hintergrund
4. Jeansröcke und karierte Shorts, sie werden mit Shorts bzw. Hemden verwechselt
