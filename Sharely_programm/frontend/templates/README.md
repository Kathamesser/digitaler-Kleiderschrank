# Templates (Seiten der Web-App)

HTML-Seiten ohne Framework im Design der Desktop-Mockups (`docs/mockups/desktop/`, seit 20.10.2026; vorher Graustufen nach den Wireframes der Technischen Konzeption). Seit 20.10.2026 sind sie keine Testseiten mehr, sondern die Seiten der Web-App (Ordner bis dahin `Sharely_programm/frontend/testseiten/`, Entscheidung Katha). Sie laufen ohne Framework, solange React oder Vue noch nicht entschieden ist. Die Felder eines Kleidungsstücks folgen seit 20.10.2026 Manuels ERM (`docs/datenmodell/ERM-SHARELY.md`), das selbst nach den Mockups gebaut ist.

## Seiten

| Seite | Mockup | Daten |
|---|---|---|
| `index.html` | Desktop 1, 2 | live: Anmeldung und Registrierung (`/api/nutzer/anmelden`, `/registrieren`), danach ins Hauptmenü; zeigt immer das Formular, auch wenn man noch angemeldet ist |
| `passwort-vergessen.html` | Desktop 3 | E-Mail für den Reset-Link, ohne Backend; Meldung verrät nicht, ob es das Konto gibt |
| `passwort-neu.html` | Desktop 4 | Ziel des Reset-Links: neues Passwort mit Prüfliste (8 Zeichen, Sonderzeichen, gleich), ohne Backend |
| `hauptmenue.html` | Hauptmenü – Variante 2 | Avatar-Kachel führt zum Avatar-Konfigurator; Zahlen im Kleiderschrank live (eigene, Wunsch-, verliehene, geliehene Artikel), „x neu“ bei Nachrichten aus Beispieldaten, Rest Platzhalter |
| `schrank.html` | Kleiderschrank, Kleidung filtern | live: Liste, Suche (Name, Kleidungsart, Farbe, Material), „Alles“ und Filter-Fenster (Favorit, Privat, Farbe, Kleidungsart, Material, Saison, Status, Kaufdatum, Preis; Kategorie nur zur Ansicht, bis es das Modul Kategorien gibt). Ganzjährige Teile passen zu jeder Saison. „Geliehen“ = Status `geliehen`. Karten per Drag & Drop verschieben (Maus ziehen, Finger kurz halten und ziehen), gespeichert über `PUT /api/kleidung/reihenfolge` |
| `kleidung-hochladen.html` | Kleidungsstück hinzufügen | live: User Story 8; Foto per Kamera, Datei oder Ziehen (am Laptop/PC öffnet „Foto aufnehmen“ seit 22.12.2026 ein eigenes Kamera-Fenster, auf Handy und Tablet die Kamera-App); Name, Farbe, Kleidungsart, Größe und Eigenschaften je Kleidungsart (Fragen aus `GET /api/kleidung/eingabe`), optional genaue Maße, Saison, Material, Kaufdatum, Preis, Favorit, Privat, Status (Eigenes/Geliehen/Wunschartikel; „Verliehen“ gesperrt). Kategorien nur zur Ansicht |
| `kleidungsstueck.html?id=…` | Kleidungsstück – Detailansicht, Anfrage stellen – Leihen / Verschenken | live, mit Maßen; Kategorien nur als Anzahl (Namen kommen mit dem Modul Kategorien). „Verleihen / Verschenken“ öffnet seit 22.12.2026 das Fenster „Anfrage senden“ mit den echten Freunden: Verschenken geht (`POST /api/verleihen/anfragen`), Leihen ist noch gesperrt; nur bei Teilen im Schrank, die nicht privat sind. Läuft eine Geschenk-Anfrage zum Teil, steht sie über den Knöpfen (Zurückziehen bzw. Verschenken/Ablehnen); Tippen aufs Foto oder auf den Knopf unten rechts zeigt es bildschirmfüllend (seit 08.12.2026); Bearbeiten, Löschen, Anprobieren und das Senden fehlen im Backend noch |
| `outfits.html` | Outfits, Outfit – Detailansicht, Outfits filtern | Live am Backend (seit 01.12.2026): eigene Outfits aus `GET /api/outfits` mit den Fotos der Teile aus `GET /api/kleidung`; Herz auf der Karte direkt anklickbar, Klick auf die Karte öffnet die Detailansicht (Herz und Löschen gehen ans Backend, Teile führen zur Detailansicht), Filter nach Favorit, Privat (ganz oben wie im Schrank), Name und Kleidungsstück (Kategorie kommt mit dem Modul Kategorien); „Bearbeiten“ im Detailfenster führt zu `outfit-erstellen.html?id=…`; Teile von Freunden (seit 22.12.2026) mit Foto und „von …“, sie führen in den Schrank des Freundes, gerade verborgene werden im Detailfenster gezählt; nach dem Speichern Bestätigung über `?neu=<Name>` bzw. `?geaendert=<Name>` |
| `outfit-erstellen.html` | Outfit erstellen, Outfit speichern | Auswahl aus dem echten Schrank, Speichern über `POST /api/outfits` (seit 01.12.2026), danach weiter in die Garderobe; Schalter „Privat“ im Speichern-Fenster; Kategorien noch gesperrt. Mit `?id=<Outfit-ID>` Outfit bearbeiten: Teile vorausgewählt, Name und Privat ausgefüllt, Speichern über `PUT /api/outfits/{id}`. Seit 22.12.2026 Knöpfe „Mein Schrank“ und je Freund einer: Teile aus dem Schrank eines Freundes (nur geteilte, `GET /api/freunde/{id}/kleidung`) lassen sich mit auswählen, die Zahl am Knopf zeigt die Auswahl je Schrank |
| `freunde.html` | Freunde | Seit 22.12.2026 ohne Beispieldaten: Suche findet echte Nutzer beim Tippen (`GET /api/nutzer/suche`), „Freund hinzufügen“ springt in die Suche (kein eigenes Fenster mehr). Anfrage senden, erhaltene Anfragen annehmen/ablehnen, Freundesliste mit „Freunde seit“ und gesendete Anfragen live über `/api/freunde`. Ein Klick auf einen Freund öffnet seinen Kleiderschrank, „Entfernen“ beendet die Freundschaft nach Rückfrage. Auf dem Handy oben die Karte „Leihen & Schenken“ mit offenen Geschenkanfragen (seit 22.12.2026; am Tab „Freunde“ steht ihre Zahl). Noch nicht: Blockieren |
| `freund-schrank.html?freund=<id>` | Kleiderschrank eines Freundes, Kleidungsstück eines Freundes – Detailansicht, Anfrage an Freund | Live seit 22.12.2026 (nur geteilte Teile, siehe `/api/freunde/{id}/kleidung`); Status Verfügbar / Verliehen, „Nur verfügbare“, Filter; im Detail „Geschenkt bekommen“ (Anfrage mit Rückfrage, danach „Wunsch zurückziehen“; bietet der Freund das Teil an: „Geschenk annehmen“). Ausleihen kommt mit dem Modul verleihen |
| `freund-garderobe.html?freund=lena` | Garderobe eines Freundes, Outfit eines Freundes – Detailansicht | Beispieldaten; freigegebener Avatar, Klick auf ein verfügbares Teil im Outfit öffnet die Anfrage |
| `nachrichten.html` | Nachrichten | Geschenkanfragen und -angebote live (seit 22.12.2026, `GET /api/verleihen/anfragen`, Karte `leihanfrageKarte` aus `gemeinsam.js`): Annehmen (beim Verschenken mit Rückfrage) / Ablehnen. Neuigkeiten noch Beispieldaten mit „Neu“, „Mehr lesen“ und „Alle gelesen“ |
| `verliehen.html` | Freunde-Leih Verleihansicht, Leih-Detailansicht | Beispieldaten (für alle Freunde statt für einen); Klick auf einen Eintrag öffnet die Leihdetails, „überfällig“ wird aus dem Rückgabedatum berechnet |
| `avatar-konfigurator.html` | kein Mockup | Avatar mit Schiebereglern einstellen (3D, Three.js), cm-Maße live am Avatar; Entwurf nur im Browser, bis das Modul figuren steht. Erreichbar über die Avatar-Kachel im Hauptmenü, „Mein Avatar“ im Profil und das Zahnrad am Avatar in `outfits.html`. Details: `../src/avatar-editor/README.md` |
| `profil.html` | Mein Profil | Profilbild live: hochladen, mit der Kamera aufnehmen, entfernen; Name und „Mitglied seit“ live; „Nutzer wechseln“ meldet ab; Zeile „Impressum“ |
| `impressum.html` | kein Mockup | Impressum (§ 5 DDG, § 18 Abs. 2 MStV) im Aufbau der Passwort-Seiten, ohne Backend. Gelb markierte Platzhalter (Namen, Anschrift, Kontakt, Projekt, Bildnachweise) vor dem Online-Stellen ersetzen. Verlinkt unter dem Anmeldeformular und im Profil (`?von=profil` → Zurück-Link führt ins Profil) |

**Anmeldung (seit 27.10.2026):** Alle Seiten mit Kopfzeile laden über `seitenkopf()` den angemeldeten Nutzer (`ich()` in `gemeinsam.js`) und zeigen dessen Namen. Ohne Anmeldung leitet `api()` zu `index.html` weiter. Knöpfe und Links mit `data-abmelden` melden ab (Hauptmenü „Abmelden“, Profil „Nutzer wechseln“). Ohne Anmeldung erreichbar sind nur `index.html`, die beiden Passwort-Seiten und `impressum.html` (muss gesetzlich ohne Login erreichbar sein).

Seit 27.10.2026 hat jedes Desktop-Mockup eine Seite oder ein Fenster. Fenster (Mockups „Overlay“/„Fenster“) sind `<dialog>`-Elemente in der Seite, aus der sie geöffnet werden. Noch nicht angelegt: Angebote (kein Mockup, laut ERM „kommen später“).

Wo die Mockups vom ERM abweichen, gilt das ERM: Farbe „Mint“ gibt es nicht (Beispiel jetzt Grün), Outfits zeigen Kategorien statt Anlass, Outfit-Detail zeigt zusätzlich „Privat“.

Beispieldaten für alles ohne Backend stehen gesammelt in `../static/js/beispieldaten.js` und fliegen raus, sobald die Module stehen.

Schriften (DM Sans, Fraunces) kommen von Google Fonts; ohne Internet fallen die Seiten auf Systemschriften zurück.

## Aufbau

- `../static/css/stil.css`: das gesamte Aussehen. Ganz oben stehen alle Farben, Schrift, Rundungen und Abstände als Variablen (`:root`). **Design ändern = zuerst diese Variablen ändern, dann die Bausteine darunter.** Alle Seiten ziehen automatisch mit.
- `../static/js/beispieldaten.js`: Beispieldaten für Freunde, Teile und Outfits eines Freundes, Leihanfragen und Neuigkeiten.
- `../static/js/anfrage.js`: Fenster „Anfrage an …“ (Teil eines Freundes anfragen), genutzt von `freund-schrank.html` und `freund-garderobe.html`.
- `../static/js/gemeinsam.js`: Backend-Adresse, Beschriftungen der Auswahlwerte (wie im Backend: Kleidungsarten, Farben, Materialien, Saisons, Status, Messpunkte), vorgegebene Kategorien, Symbole als SVG, Kopfzeile (`seitenkopf`), Tab-Leiste unten für Handy und Tablet (`tableiste`, kommt automatisch mit `seitenkopf`; Tabs in `TABS`; mit `nur: "handy"`/`"tablet"` steht ein Tab nur in einer der beiden Ansichten, z. B. Handy „Freunde“, Tablet „Nachrichten“) und Fußleiste (`fussleiste`; Knöpfe mit gleichem Ziel und Symbol wie ein Tab blendet sie auf Handy/Tablet aus), Hilfsfunktionen (`holeJson`, `kleidungsKarte`, `leihanfrageKarte` …). Für Rückfragen vor dem Löschen `bestaetigen({ titel, text, ja })` statt `confirm()`: Fenster im Stil der Mockup-Fenster, liefert `true`/`false` (seit 08.12.2026, genutzt beim Löschen eines Outfits). `bildVergroessern(img)` macht ein Foto antippbar und ergänzt einen Knopf zum Großansehen (bildschirmfüllendes `<dialog>`, schließen per Kreuz, Tippen oder Esc; seit 08.12.2026 in `kleidungsstueck.html`). `kameraFoto({ titel })` öffnet ein Kamera-Fenster (`getUserMedia`) und liefert eine JPEG-Datei, `"datei"` (lieber Datei wählen) oder `null` (seit 22.12.2026, genutzt in `kleidung-hochladen.html` am Desktop).
- Je Seite eine HTML-Datei hier in `templates/` mit nur dem, was die Seite selbst braucht. Sie binden `../static/css/stil.css` und `../static/js/gemeinsam.js` ein.

## Weiterverwenden mit React oder Vue

- `stil.css` kann fast unverändert übernommen werden (Klassennamen bleiben).
- Das HTML jeder Seite wird zur Seiten-Komponente (z. B. in `Sharely_programm/frontend/src/seiten/`), wiederkehrende Teile (Kachel, Kopf- und Fußleiste) zu Komponenten (z. B. `src/komponenten/`). In React wird dabei z. B. `class` zu `className`.
- Die Backend-Aufrufe aus `gemeinsam.js` und den Seiten wandern in ein eigenes Modul (z. B. `src/api/`).

Bleibt das Team ohne Framework, können die Seiten direkt weiterentwickelt werden.

## Starten

**Kurzweg (seit 29.10.2026):** Im Ordner `Sharely_programm` `python start.py` ausführen. Das startet Backend und Seiten-Server zusammen, öffnet http://localhost:5173/ und beendet mit Strg+C beides. Voraussetzung ist die einmalige Einrichtung des Backends (`.venv`, `.env`, siehe `Sharely_programm/backend/README.md`); fehlt etwas, sagt das Skript, was. Die einzelnen Schritte darunter funktionieren weiterhin.

1. MongoDB und Backend starten (siehe `Sharely_programm/backend/README.md`).
2. In einem zweiten Terminal den Seiten-Server auf Port 5173 starten:

   ```bash
   cd Sharely_programm
   python seiten_server.py
   ```

   Er arbeitet wie `python -m http.server 5173 --bind 127.0.0.1` (nur auf dem eigenen Rechner erreichbar), sagt dem Browser aber, dass er bei jeder Datei nachfragen soll, ob sie sich geändert hat. Mit `http.server` lief nach einem `git pull` sonst oft noch die alte `gemeinsam.js` aus dem Browser-Zwischenspeicher (14.10. und 27.10.2026).

   Das Backend erlaubt Zugriffe nur von dieser Adresse (CORS, `FRONTEND_URLS` in `.env`).

3. Im Browser öffnen: http://localhost:5173/ (leitet zur Anmeldung weiter) oder direkt http://localhost:5173/frontend/templates/. `localhost` verwenden, nicht `127.0.0.1`, sonst klappt die Anmeldung nicht. Sieht eine Seite trotzdem nach einem alten Stand aus: **Strg+F5**.

Direktes Öffnen per Doppelklick (`file://…`) funktioniert nicht, weil der Browser die Anfragen ans Backend dann blockiert.
