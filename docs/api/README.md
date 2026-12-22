# API

Das Backend erzeugt die API-Beschreibung automatisch aus dem Code. Bei laufendem Backend:

- http://localhost:8000/docs (interaktiv, Swagger UI)
- http://localhost:8000/redoc

Alle Endpunkte liegen unter `/api/<modul>`, z. B. `/api/kleidung`, `/api/outfits`. Absprachen zur API, die nicht aus dem Code hervorgehen (Fehlerformat, Paginierung, Anmeldung), kommen in diese Datei.

## Absprachen

- **Fehlermeldungen:** Fehler kommen im FastAPI-Format `{"detail": "…"}`. Bei fachlichen Fehlern ist `detail` ein deutscher Satz, den das Frontend direkt anzeigen kann (z. B. „Das Bild ist zu groß. Erlaubt sind höchstens 10 MB.“). Bei Eingabefehlern (Status 422) ist `detail` eine Liste mit den betroffenen Feldern.
- **Anmeldung (seit 27.10.2026, ERM-Entscheidung 13):** Registrieren oder Anmelden setzt das Cookie `sharely_sitzung` (httpOnly, SameSite=Lax, ohne Ablaufdatum: endet beim Schließen des Browsers; im Backend läuft die Sitzung nach 8 Stunden ab). Alle übrigen Endpunkte holen den Nutzer über `Depends(aktueller_nutzer)` (`Sharely_programm/backend/app/core/sicherheit.py`) und antworten ohne gültige Sitzung mit **401** „Bitte melde dich an.“. Das Frontend schickt das Cookie mit `credentials: "include"` (Funktion `api()` in `gemeinsam.js`) und leitet bei 401 zur Anmeldeseite. Wichtig: Das Frontend unter `http://localhost:5173` öffnen, nicht unter `127.0.0.1`, sonst gilt das Cookie von `localhost:8000` als fremde Website und wird nicht mitgeschickt.
- **Bilder:** Hochgeladene Bilder sind nicht öffentlich erreichbar. Sie werden über den Endpunkt des Objekts abgerufen (z. B. `GET /api/kleidung/{id}/bild`), der prüft, ob das Bild dem Nutzer gehört. Die Adresse steht in der Antwort als `bild_url`. Die `bild_url` enthält `?v=<Bildname>`; jedes neu hochgeladene Bild bekommt einen neuen Zufallsnamen und damit eine neue Adresse. Passt `?v=` zum aktuellen Bild, trägt die Antwort `Cache-Control: private, max-age=31536000, immutable` (der Browser behält das Bild, ohne erneut zu laden); fehlt `?v=` oder ist es veraltet, kommt `no-store` (Entscheidung Christian, 25.11.2026; vorher immer `no-store`). Gespeichert sind die Bilder seit 24.11.2026 im gemeinsamen Railway Storage Bucket (`backend/README.md` Abschnitt „Bilder“); an den Endpunkten ändert das nichts. Je Nutzer gilt ein Speicherlimit für Bilder (Vorgabe 1 GB, `MAX_SPEICHER_MB_PRO_NUTZER`); beim Hochladen darüber hinaus kommt Status 507 mit einer Meldung in `detail`.

- **Kleidungsstück-Felder (ERM vom 20.10.2026, umgesetzt am 20.10.2026):**
  - `kleidungsart` (Pflicht): `tops`, `t_shirts`, `pullover`, `hosen`, `roecke`, `kleider`, `jacken`, `schuhe`, `socken`, `unterwaesche`, `einteiler`, `accessoires` (`t_shirts` und `socken` seit 15.12.2026: Eingabe und Prüfung wie Tops bzw. Schuhe)
  - `name`: optional, bis 100 Zeichen (z. B. „Wintermantel“). Ohne Namen zeigt das Frontend die Kleidungsart an.
  - `farbe`: optional, `schwarz`, `weiss`, `grau`, `beige`, `braun`, `rot`, `rosa`, `orange`, `gelb`, `gruen`, `blau`, `dunkelblau`, `lila`, `bunt`
  - `material`: optional, höchstens eins (seit 22.12.2026; zwei mitgeschickte Werte → 422) aus `baumwolle`, `leinen`, `wolle`, `kaschmir`, `seide`, `polyester`, `polyamid`, `elasthan`, `acryl`, `viskose`, `modal`, `lyocell`, `jeans`, `cord`, `samt`, `satin`, `fleece`, `spitze`, `leder`, `wildleder`, `kunstleder`, `kunstpelz`, `daunen`, `gummi`, `sonstiges`
  - `saison`: Mehrfachauswahl als wiederholtes Feld (`saison=herbst&saison=winter`) aus `fruehling`, `sommer`, `herbst`, `winter`, `ganzjaehrig`; `ganzjaehrig` nur allein
  - `status`: beim Anlegen `im_schrank` (Standard, „Eigenes“), `geliehen` oder `wunsch`. `verliehen` setzt nur das Modul `verleihen`; in Antworten kommen alle vier Werte vor.
  - `kategorie_ids`: wiederholtes Feld mit IDs aus der Collection `kategorien`. Vorbereitet: Das Backend prüft nur das ID-Format, ob die Kategorie existiert, prüft erst das Modul Kategorien.
  - `masse`: JSON-Text, z. B. `[{"messpunkt": "waist-circ", "wert_cm": 80}]`. Messpunkte: die 24 Schlüssel aus `docs/avatar/messpunkte.json`, aber nur die, die bei der Kleidungsart geprüft werden (`wertelisten.MESSPUNKTE_JE_KLEIDUNGSART`), je Messpunkt höchstens ein Wert, cm auf eine Nachkommastelle. Von Hand eingetragene Maße bekommen `herkunft: "gemessen"` (sonst `groesse` oder `hochgerechnet`, setzt die App).
  - `groesse` (seit 08.12.2026): JSON-Text, z. B. `{"abteilung": "damen", "system": "buchstabe", "wert": "M"}`, `{"abteilung": "herren", "system": "wl", "wert": {"w": 32, "l": 32}}`, `{"system": "bh", "wert": {"band": 75, "cup": "B"}}`, `{"system": "eu", "wert": 38.5}`. Welche Schreibweise zu welcher Kleidungsart passt und die gültigen Bereiche: `docs/datenmodell/MASSEINGABE.md` Abschnitt 6.
  - `eigenschaften` (seit 08.12.2026): JSON-Text, z. B. `{"schnitt": "gerade", "aermel": "lang"}`. Nur die Felder und Werte der Kleidungsart (`wertelisten.EINGABE_JE_KLEIDUNGSART`); fehlende bekommen die Vorauswahl.
  - `leihvorgang_id`: nur in Antworten, setzt nur das System bei geliehenen Teilen (wird beim Anlegen ignoriert).
  - Entfallen: `kategorie` (jetzt `kleidungsart`), `anlass` (geht in den Kategorien auf), `groesse`, `marke`, `herkunft`, `notiz`; Status `verschenkt` (Verschenken ist ein Besitzwechsel).

## Endpunkte (Überblick)

| Methode | Pfad | Zweck | User Story |
|---|---|---|---|
| POST | `/api/kleidung` | Kleidungsstück mit Foto anlegen (multipart). Pflicht: `bild`, `kleidungsart`. Optional: `name`, `favorit`, `privat` (true/false, Standard false), `farbe`, `material`, `saison`, `preis` (Euro), `kaufdatum` (JJJJ-MM-TT), `status`, `kategorie_ids`, `masse`, `groesse`, `eigenschaften`. Werte siehe unten | 8 |
| GET | `/api/kleidung` | Alle Kleidungsstücke des Nutzers in Schrank-Reihenfolge: zuerst Teile ohne eigene Position (neu hinzugekommen), neueste zuerst, dann die selbst sortierten nach `position` | 1 (Grundform), Reihenfolge Wunsch Katha 08.12.2026 |
| PUT | `/api/kleidung/reihenfolge` | Eigene Reihenfolge im Schrank speichern (Drag & Drop). JSON `{"ids": ["…", …]}` mit allen Teilen in der neuen Reihenfolge; jedes bekommt `position` 0, 1, 2 … 204 = gespeichert, 422 bei ungültiger ID. Fremde oder unbekannte IDs ändern nichts | Wunsch Katha, 08.12.2026 |
| GET | `/api/kleidung/eingabe` | Fragen der Maßeingabe je Kleidungsart (Größensysteme, Eigenschaften mit Vorauswahl, Zahlenbereiche, Felder für genaue Maße, Größentabellen-Schlüssel). Ohne Anmeldung. Aus `masse` macht der Server beim Speichern immer `herkunft: gemessen` und berechnet die übrigen Messpunkte aus `groesse` + `eigenschaften` (`docs/datenmodell/MASSEINGABE.md`) | Maßeingabe, 08.12.2026 |
| POST | `/api/kleidung/eingabe/grenzen` | Erlaubte Spanne der genauen Maße je Messpunkt. JSON `{"kleidungsart", "groesse", "eigenschaften"}` → `{"aus_groesse": true/false, "grenzen": {"bust-circ": {"von": 70, "bis": 141}, …}}` (ganze cm, volle Weite). Ohne oder mit unvollständiger Größe die Spanne aller Größen. Ohne Anmeldung. Beim Speichern prüft das Backend dieselben Grenzen (422) | Wunsch Christian, 08.12.2026 |
| GET | `/api/kleidung/{id}` | Ein Kleidungsstück | 1 |
| GET | `/api/kleidung/{id}/bild` | Bild eines Kleidungsstücks; die Adresse aus `bild_url` enthält `?v=…`, das sich mit jedem neuen Foto ändert | 8 |
| DELETE | `/api/kleidung/{id}` | Kleidungsstück samt Foto löschen. 204 = gelöscht, 404 bei fremden/unbekannten Teilen, 409, solange das Teil verliehen ist oder an einem Leihvorgang hängt | Wunsch Katha, 24.11.2026 |
| PATCH | `/api/kleidung/{id}/favorit` | Nur das Herz setzen (JSON `{"favorit": true}` bzw. `false`), alle anderen Angaben bleiben. 404 bei fremden/unbekannten Teilen | Wunsch Katha, 24.11.2026 |
| PUT | `/api/kleidung/{id}` | Kleidungsstück bearbeiten (multipart, dieselben Felder wie beim Anlegen). Alle Angaben werden ersetzt: Nicht mitgeschickte Felder sind danach leer bzw. false. `bild` ist freiwillig und ersetzt das alte Foto (das alte wird gelöscht). Ist das Teil verliehen oder über einen Leihvorgang geliehen, bleibt der Status unverändert. 404, wenn es das Teil nicht gibt oder es einem anderen Nutzer gehört | Wunsch Katha, 24.11.2026 |
| POST | `/api/outfits` | Outfit speichern (JSON: `name` Pflicht, 1–100 Zeichen; `teile` = Liste von Kleidungsstück-IDs in der gewählten Reihenfolge, mindestens 2, doppelte zählen einmal; optional `favorit`, `privat`, `kategorie_ids`). 201; 422, wenn ein Teil nicht dem Nutzer gehört oder fehlt | US 3/4, Wunsch Katha, 01.12.2026 |
| GET | `/api/outfits` | Alle Outfits des Nutzers, neueste zuerst. `teile` enthält nur `kleidungsstueck_id` und `position`; Bild und Namen holt das Frontend über `GET /api/kleidung` | Wunsch Katha, 01.12.2026 |
| GET | `/api/outfits/{id}` | Ein Outfit; 404 bei fremden/unbekannten Outfits | Wunsch Katha, 01.12.2026 |
| PUT | `/api/outfits/{id}` | Outfit bearbeiten (JSON wie beim Anlegen; alle Felder werden ersetzt, fehlende wie `favorit` sind danach `false`, `erstellt_am` bleibt, setzt `geaendert_am`). 200; 404 bei fremden/unbekannten Outfits, 422 bei fremden/fehlenden Teilen oder weniger als 2 Teilen | US 4, Wunsch Katha, 01.12.2026 |
| PATCH | `/api/outfits/{id}/favorit` | Nur das Herz setzen (JSON `{"favorit": true}` bzw. `false`), setzt `geaendert_am` | US 4, Wunsch Katha, 01.12.2026 |
| DELETE | `/api/outfits/{id}` | Outfit löschen, die Kleidungsstücke bleiben. 204; 404 bei fremden/unbekannten Outfits. Wird ein Kleidungsstück gelöscht, verschwindet es aus allen Outfits; ein Outfit ohne Teile wird mitgelöscht | Wunsch Katha, 01.12.2026 |
| POST | `/api/nutzer/registrieren` | Konto anlegen (JSON: `email`, `nutzername`, `passwort`) und gleich angemeldet sein; 201, 422 bei falschem Format oder wenn die Domain der E-Mail-Adresse keine Mails annimmt (seit 01.12.2026, Issue #17), 409 wenn E-Mail oder Nutzername vergeben ist | US 6, Desktop 2 |
| POST | `/api/nutzer/anmelden` | Anmelden (JSON: `nutzername`, `passwort`; Groß-/Kleinschreibung des Namens egal); 401 „Nutzername oder Passwort ist falsch.“ | US 6, Desktop 1 |
| POST | `/api/nutzer/abmelden` | Sitzung löschen, Cookie entfernen; 204, klappt auch ohne Sitzung | US 6 |
| POST | `/api/nutzer/passwort-vergessen` | Link zum Zurücksetzen per Mail anfordern (JSON: `email`), ohne Anmeldung; immer 202 mit derselben Meldung, egal ob es das Konto gibt | US 7, Desktop 3 |
| POST | `/api/nutzer/passwort-zuruecksetzen` | Neues Passwort über den Link setzen (JSON: `token` aus dem Link, `passwort`), ohne Anmeldung; 204, danach auf allen Geräten abgemeldet; 400 Link ungültig, benutzt oder abgelaufen; 422 Passwortregeln | US 7, Desktop 4 |
| GET | `/api/nutzer/suche?q=…` | Andere Nutzer finden (seit 22.12.2026): Nutzernamen, die mit `q` beginnen, Groß-/Kleinschreibung egal, ab 2 Zeichen (sonst leere Liste), höchstens 10, alphabetisch, ohne einen selbst. Antwort: Liste aus `{id, nutzername}`, sonst nichts (Datenschutz) | Seite „Freunde“ |
| GET | `/api/freunde` | Seite „Meine Freunde“ (seit 22.12.2026): `{freunde, erhalten, gesendet}`, je Eintrag `id` (der Freundschaft), `person` `{id, nutzername}`, `status`, `selbst_angefragt`, `angefragt_am`, `beantwortet_am` („Freunde seit“). Freunde alphabetisch, Anfragen neueste zuerst | Mockup „Meine Freunde“ |
| POST | `/api/freunde/anfragen` | Freundschaftsanfrage senden, JSON `{"nutzer_id": "…"}` (ID aus der Suche) → 201. Hatte der andere schon angefragt, gilt das als Annahme (`status` = `angenommen`). 404 Nutzer unbekannt, 409 schon Freunde oder schon angefragt, 422 an sich selbst, 403 nicht möglich (blockiert). Nach einer Ablehnung darf neu angefragt werden | ERM Entscheidung 7, Regel 4 |
| POST | `/api/freunde/anfragen/{id}/annehmen` | Erhaltene Anfrage annehmen (nur der Angefragte, nur solange offen; sonst 404) | Mockup „Meine Freunde“ |
| POST | `/api/freunde/anfragen/{id}/ablehnen` | Erhaltene Anfrage ablehnen (wie annehmen) | Mockup „Meine Freunde“ |
| GET | `/api/nutzer/ich` | Eigenes Profil: `id`, `nutzername`, `email`, `mitglied_seit`, `profilbild_url` (`null` ohne Bild) | Mockup „Mein Profil“ |
| PUT | `/api/nutzer/ich/profilbild` | Profilbild hochladen oder ersetzen (multipart, Feld `bild`, JPEG/PNG/WebP, höchstens `MAX_BILD_MB`); das alte Bild wird gelöscht | Mockup „Mein Profil“ |
| DELETE | `/api/nutzer/ich/profilbild` | Profilbild löschen (Datei und Verweis) | Mockup „Mein Profil“ |
| GET | `/api/nutzer/ich/profilbild` | Das Profilbild selbst, nur für den Nutzer; die Adresse aus `profilbild_url` enthält `?v=…`, das sich mit jedem neuen Bild ändert | Mockup „Mein Profil“ |
