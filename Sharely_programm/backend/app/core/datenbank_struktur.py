"""Struktur der MongoDB-Datenbank: Collections, Prüfregeln und Indizes.

Grundlage ist das ERM vom 20.10.2026 (docs/datenmodell/ERM-SHARELY.md und
Reiter „MongoDB“ in ERM_Sharely.drawio). Eingerichtet wird die Datenbank mit
`python -m app.datenbank_einrichten` (im Ordner backend/).

Prüfregeln ($jsonSchema): MongoDB lehnt Dokumente ab, die nicht passen. Sie
prüfen nur das Grobe: Pflichtfelder, Datentypen und feste Wertelisten.
Feinere Regeln (höchstens 3 Figuren, Verweise auf andere Collections,
Sichtbarkeit) prüft das Backend, siehe ERM-SHARELY.md Abschnitt 7.
Zusätzliche Felder sind erlaubt, damit Erweiterungen (z. B. „Angebote“) keinen
Umbau der Datenbank brauchen.

Dieses Modul importiert absichtlich kein pymongo: Es ist reine Beschreibung
und lässt sich ohne laufende Datenbank testen.
"""

from app.core import wertelisten as wl

# ---------------------------------------------------------------- Bausteine

# Einfach erklärt: Diese Datei ist ein Bauplan der Datenbank, kein Ablauf. Für jede Collection
# („Karteikasten“, z. B. nutzer oder kleidungsstuecke) steht hier:
#   - die Prüfregel: welche Felder ein Eintrag haben MUSS und welchen Typ jedes Feld hat;
#     passt ein neuer Eintrag nicht dazu, weist MongoDB ihn ab (zusätzlicher Schutz neben dem Backend);
#   - die Indizes: wie ein Stichwortverzeichnis im Buch. Sie machen das Suchen schnell.
#     „unique“ = dieser Wert darf nur einmal vorkommen (z. B. jede E-Mail-Adresse nur einmal).
#     „ttl“ = Einträge löschen sich nach Ablauf von selbst (z. B. alte Anmeldungen).
#
# Die folgenden Kürzel sind Bausteine für die Prüfregeln. „bsonType“ ist der Datentyp in MongoDB:
# objectId = Kennung eines Eintrags, string = Text, date = Zeitpunkt, bool = ja/nein,
# int/long = ganze Zahl, double/decimal = Kommazahl, array = Liste, null = leer.

ID = {"bsonType": "objectId"}
ID_ODER_NULL = {"bsonType": ["objectId", "null"]}
TEXT = {"bsonType": "string"}
TEXT_ODER_NULL = {"bsonType": ["string", "null"]}
ZEITPUNKT = {"bsonType": "date"}
ZEITPUNKT_ODER_NULL = {"bsonType": ["date", "null"]}
JA_NEIN = {"bsonType": "bool"}
GANZZAHL = {"bsonType": ["int", "long"]}
ZAHL = {"bsonType": ["double", "int", "long", "decimal"]}
ZAHL_ODER_NULL = {"bsonType": ["double", "int", "long", "decimal", "null"]}
ID_LISTE = {"bsonType": "array", "uniqueItems": True, "items": ID}


def auswahl(werte, null_erlaubt: bool = False) -> dict:
    """Ein Wert aus einer festen Liste (z. B. Status)."""
    werte = list(werte)
    if null_erlaubt:
        return {"bsonType": ["string", "null"], "enum": [*werte, None]}
    return {"bsonType": "string", "enum": werte}


def mehrfachauswahl(werte) -> dict:
    """Liste aus einer festen Werteliste, ohne Doppelte (z. B. Saison)."""
    return {"bsonType": "array", "uniqueItems": True, "items": {"bsonType": "string", "enum": list(werte)}}


def dokument(pflicht: list[str], felder: dict) -> dict:
    """Prüfregel für eine Collection. `_id` vergibt MongoDB selbst (außer bei kleidungsarten)."""
    return {"$jsonSchema": {"bsonType": "object", "required": pflicht, "properties": felder}}


# ---------------------------------------------------------------- Collections

# Jede Collection: Prüfregel und Indizes.
# Index: {"felder": [(feld, 1 | -1)], optional "unique", "ttl" (Sekunden), "nur_wenn" (partialFilterExpression)}
COLLECTIONS: dict[str, dict] = {

    "nutzer": {
        "pruefregel": dokument(
            ["nutzername", "email", "passwort_hash", "erstellt_am"],
            {
                "nutzername": TEXT,  # eindeutig, darüber werden Freunde gefunden
                "email": TEXT,  # das Backend speichert sie kleingeschrieben
                "passwort_hash": TEXT,  # nur Argon2-Hash, nie das Passwort
                "profilbild_pfad": TEXT_ODER_NULL,
                # Nur direkt in der Datenbank gesetzt; die API ändert es nie.
                "ist_admin": JA_NEIN,
                "ausgeblendete_kategorie_ids": ID_LISTE,
                "erstellt_am": ZEITPUNKT,
                "geaendert_am": ZEITPUNKT,
            },
        ),
        "indizes": [
            {"felder": [("email", 1)], "unique": True},
            {"felder": [("nutzername", 1)], "unique": True},
        ],
    },

    "sitzungen": {
        "pruefregel": dokument(
            ["nutzer_id", "token_hash", "erstellt_am", "laeuft_ab_am"],
            {"nutzer_id": ID, "token_hash": TEXT, "erstellt_am": ZEITPUNKT, "laeuft_ab_am": ZEITPUNKT},
        ),
        "indizes": [
            {"felder": [("token_hash", 1)], "unique": True},
            {"felder": [("nutzer_id", 1)]},
            # TTL: MongoDB löscht die Sitzung automatisch, sobald laeuft_ab_am erreicht ist.
            {"felder": [("laeuft_ab_am", 1)], "ttl": 0},
        ],
    },

    "passwort_resets": {
        "pruefregel": dokument(
            ["nutzer_id", "token_hash", "erstellt_am", "laeuft_ab_am"],
            {
                "nutzer_id": ID,
                "token_hash": TEXT,
                "erstellt_am": ZEITPUNKT,
                "laeuft_ab_am": ZEITPUNKT,
                "eingeloest_am": ZEITPUNKT_ODER_NULL,
            },
        ),
        "indizes": [
            {"felder": [("token_hash", 1)], "unique": True},
            {"felder": [("nutzer_id", 1)]},
            {"felder": [("laeuft_ab_am", 1)], "ttl": 0},
        ],
    },

    "figuren": {
        # Felder nach docs/avatar/FIGUR-DATENMODELL.md; höchstens 3 je Nutzer prüft das Backend.
        "pruefregel": dokument(
            ["nutzer_id", "name", "regler_version", "regler", "erstellt_am"],
            {
                "nutzer_id": ID,
                "name": TEXT,
                "ist_standard": JA_NEIN,
                "fuer_freunde_sichtbar": JA_NEIN,
                "regler_version": GANZZAHL,
                # Reglerwerte −100 … +100; fehlende Regler gelten als 0.
                "regler": {
                    "bsonType": "object",
                    "additionalProperties": {"bsonType": ["int", "long"], "minimum": -100, "maximum": 100},
                },
                "figurtyp": {
                    "bsonType": ["object", "null"],
                    "required": ["typ", "staerke"],
                    "properties": {
                        "typ": TEXT,
                        "staerke": {"bsonType": ["int", "long"], "minimum": 0, "maximum": 100},
                    },
                },
                "erstellt_am": ZEITPUNKT,
                "geaendert_am": ZEITPUNKT,
            },
        ),
        "indizes": [{"felder": [("nutzer_id", 1)]}],
    },

    "freundschaften": {
        # Gegenseitige Freundschaft; ein Datensatz je Paar (beide Richtungen prüft das Backend).
        "pruefregel": dokument(
            ["anfragender_id", "angefragter_id", "status", "angefragt_am"],
            {
                "anfragender_id": ID,
                "angefragter_id": ID,
                "status": auswahl(wl.FREUNDSCHAFT_STATUS),
                "angefragt_am": ZEITPUNKT,
                "beantwortet_am": ZEITPUNKT_ODER_NULL,  # „Freunde seit“
            },
        ),
        "indizes": [
            {"felder": [("anfragender_id", 1), ("angefragter_id", 1)], "unique": True},
            {"felder": [("angefragter_id", 1)]},
        ],
    },

    "leihvorgaenge": {
        "pruefregel": dokument(
            ["kleidungsstueck_id", "besitzer_id", "empfaenger_id", "typ", "angefragt_von", "status", "angefragt_am"],
            {
                "kleidungsstueck_id": ID,
                "besitzer_id": ID_ODER_NULL,  # null = gelöschter Nutzer (Verlauf bleibt)
                "empfaenger_id": ID_ODER_NULL,
                "typ": auswahl(wl.LEIH_TYPEN),
                "angefragt_von": auswahl(wl.LEIH_ANGEFRAGT_VON),
                "status": auswahl(wl.LEIH_STATUS),
                "von": ZEITPUNKT_ODER_NULL,
                "bis": ZEITPUNKT_ODER_NULL,  # null = unbefristet
                "notiz": TEXT_ODER_NULL,
                "angefragt_am": ZEITPUNKT,
                "beantwortet_am": ZEITPUNKT_ODER_NULL,
                "abgeschlossen_am": ZEITPUNKT_ODER_NULL,
            },
        ),
        "indizes": [
            {"felder": [("kleidungsstueck_id", 1)]},
            {"felder": [("besitzer_id", 1)]},
            {"felder": [("empfaenger_id", 1)]},
        ],
    },

    "kleidungsstuecke": {
        "pruefregel": dokument(
            ["nutzer_id", "kleidungsart", "bild_pfad", "status", "erstellt_am"],
            {
                "nutzer_id": ID,
                "kleidungsart": auswahl(wl.KLEIDUNGSARTEN),
                "kategorie_ids": ID_LISTE,
                # Nur bei Status „geliehen“ über Sharely: Verweis auf den Leihvorgang.
                "leihvorgang_id": ID_ODER_NULL,
                "name": TEXT_ODER_NULL,
                "bild_pfad": TEXT,
                "status": auswahl(wl.STATUS),
                "favorit": JA_NEIN,
                "privat": JA_NEIN,
                "farbe": auswahl(wl.FARBEN, null_erlaubt=True),
                # Höchstens ein Material (22.12.2026; vom 21. bis 22.12.2026 war es kurz eine Liste)
                "material": auswahl(wl.MATERIALIEN, null_erlaubt=True),
                "saison": mehrfachauswahl(wl.SAISONS),
                "kaufdatum": ZEITPUNKT_ODER_NULL,  # Datum als 00:00 UTC
                "preis": {**ZAHL_ODER_NULL, "minimum": 0},
                "erstellt_am": ZEITPUNKT,
                "geaendert_am": ZEITPUNKT,
                # Platz im Schrank, wenn der Nutzer die Teile per Drag & Drop selbst sortiert hat
                # (0 = ganz vorn, 08.12.2026). Fehlt bei neuen Teilen: Die stehen vorn, neueste zuerst.
                "position": {**GANZZAHL, "minimum": 0},
                # Größe vom Etikett, wie der Nutzer sie angegeben hat (Maßeingabe, 08.12.2026).
                # wert je nach system: "M", 40, {w, l}, {band, cup}, {von, bis}, 38.5 (MASSEINGABE.md)
                "groesse": {
                    "bsonType": ["object", "null"],
                    "required": ["system", "wert"],
                    "properties": {
                        "abteilung": auswahl(wl.ABTEILUNGEN, null_erlaubt=True),
                        "system": auswahl(wl.GROESSEN_SYSTEME),
                        "wert": {"bsonType": ["string", "int", "long", "double", "object"]},
                    },
                },
                # Schnitt, Ärmel, Länge … (welche Werte je Kleidungsart erlaubt sind, prüft das Backend)
                "eigenschaften": {
                    "bsonType": "object",
                    "properties": {
                        **{name: auswahl(werte, null_erlaubt=True) for name, werte in wl.EIGENSCHAFTEN.items()},
                        **{name: {"bsonType": ["bool", "null"]} for name in wl.EIGENSCHAFTEN_JA_NEIN},
                        **{name: {**ZAHL_ODER_NULL, "minimum": 0} for name in wl.EIGENSCHAFTEN_ZAHL},
                    },
                },
                # Maße an den Messbändern der Avatar-GLB; herkunft entscheidet, ob ein Maß in die
                # Ampel zählt (groesse, gemessen) oder nur ein Hinweis ist (hochgerechnet).
                # Teile von vor dem 08.12.2026 haben keine herkunft, sie gelten als gemessen.
                "masse": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "object",
                        "required": ["messpunkt", "wert_cm"],
                        "properties": {
                            "messpunkt": auswahl(wl.MESSPUNKTE),
                            "wert_cm": {**ZAHL, "minimum": 0},
                            "herkunft": auswahl(wl.MASS_HERKUNFT),
                        },
                    },
                },
                # Nur bei importierten Wunschartikeln (KI-Import kommt später)
                "quelle": {
                    "bsonType": ["object", "null"],
                    "properties": {
                        "url": TEXT,
                        "shop": TEXT,
                        "importiert_am": ZEITPUNKT,
                        "importiert_per": auswahl(wl.IMPORTIERT_PER),
                    },
                },
            },
        ),
        "indizes": [
            {"felder": [("nutzer_id", 1), ("erstellt_am", -1)]},  # Schrank, neueste zuerst
            {"felder": [("nutzer_id", 1), ("status", 1), ("kleidungsart", 1)]},
            {"felder": [("nutzer_id", 1), ("favorit", 1)]},
            {"felder": [("nutzer_id", 1), ("privat", 1)]},  # Schrank-Ansicht für Freunde
            {"felder": [("kategorie_ids", 1)]},
            {"felder": [("leihvorgang_id", 1)], "nur_wenn": {"leihvorgang_id": {"$type": "objectId"}}},
        ],
    },

    "kleidungsarten": {
        # Feste Liste; _id ist der Schlüssel (z. B. "jacken"). Daran hängt die 3D-Vorlage.
        "pruefregel": dokument(
            ["_id", "name", "reihenfolge"],
            {
                "_id": auswahl(wl.KLEIDUNGSARTEN),
                "name": TEXT,
                "reihenfolge": GANZZAHL,
                "vorlage_id": ID_ODER_NULL,
                # Prüfpunkte für die Passform, siehe wl.MESSPUNKTE_JE_KLEIDUNGSART
                # (seit 08.12.2026 „richtung“ statt „pflicht“; zugabe_max leer bei „nur_eng“)
                "messpunkte": {
                    "bsonType": "array",
                    "items": {
                        "bsonType": "object",
                        "required": ["messpunkt", "richtung", "zugabe_min", "zugabe_max", "einheit"],
                        "properties": {
                            "messpunkt": auswahl(wl.MESSPUNKTE),
                            "richtung": auswahl(wl.PRUEF_RICHTUNGEN),
                            "zugabe_min": ZAHL,
                            "zugabe_max": ZAHL_ODER_NULL,
                            "einheit": auswahl(["prozent", "cm"]),
                        },
                    },
                },
                # Was beim Anlegen abgefragt wird, siehe wl.EINGABE_JE_KLEIDUNGSART
                "eingabe": {
                    "bsonType": "object",
                    "required": ["groessen_systeme", "eigenschaften"],
                    "properties": {
                        "groessen_systeme": mehrfachauswahl(wl.GROESSEN_SYSTEME),
                        "abteilung": auswahl(["avatar", *wl.ABTEILUNGEN], null_erlaubt=True),
                        "eigenschaften": {
                            "bsonType": "array",
                            "items": {
                                "bsonType": "object",
                                "required": ["name", "werte", "vorauswahl", "pflicht"],
                                "properties": {
                                    "name": auswahl(wl.EIGENSCHAFTEN),
                                    "werte": {"bsonType": "array", "items": TEXT},
                                    "vorauswahl": TEXT,
                                    "pflicht": JA_NEIN,
                                },
                            },
                        },
                        "dehnbar": {"bsonType": ["bool", "null"]},
                        "zahlen": {"bsonType": "object"},
                    },
                },
            },
        ),
        "indizes": [],
    },

    "kleidungsvorlagen": {
        "pruefregel": dokument(
            ["name", "modell_datei", "ebene"],
            {"name": TEXT, "modell_datei": TEXT, "ebene": GANZZAHL},
        ),
        "indizes": [{"felder": [("name", 1)], "unique": True}],
    },

    "kategorien": {
        # nutzer_id = null: vorgegebene Kategorie für alle; sonst eigene Kategorie des Nutzers.
        "pruefregel": dokument(
            ["name"],
            {"nutzer_id": ID_ODER_NULL, "name": TEXT},
        ),
        "indizes": [{"felder": [("nutzer_id", 1), ("name", 1)], "unique": True}],
    },

    "outfits": {
        "pruefregel": dokument(
            ["nutzer_id", "name", "teile", "erstellt_am"],
            {
                "nutzer_id": ID,
                "name": TEXT,
                "favorit": JA_NEIN,
                "privat": JA_NEIN,
                "kategorie_ids": ID_LISTE,
                "teile": {
                    "bsonType": "array",
                    "minItems": 1,
                    "items": {
                        "bsonType": "object",
                        "required": ["kleidungsstueck_id"],
                        "properties": {"kleidungsstueck_id": ID, "position": GANZZAHL},
                    },
                },
                "erstellt_am": ZEITPUNKT,
                "geaendert_am": ZEITPUNKT,
            },
        ),
        "indizes": [
            {"felder": [("nutzer_id", 1)]},
            {"felder": [("kategorie_ids", 1)]},
            {"felder": [("teile.kleidungsstueck_id", 1)]},  # „in welchen Outfits steckt das Teil?“
        ],
    },

    "neuigkeiten": {
        # Anlegen dürfen nur Admins (nutzer.ist_admin), prüft das Backend.
        "pruefregel": dokument(
            ["typ", "titel", "text", "veroeffentlicht_am"],
            {"typ": auswahl(wl.NEUIGKEIT_TYPEN), "titel": TEXT, "text": TEXT, "veroeffentlicht_am": ZEITPUNKT},
        ),
        "indizes": [{"felder": [("veroeffentlicht_am", -1)]}],
    },

    "gelesene_neuigkeiten": {
        "pruefregel": dokument(
            ["neuigkeit_id", "nutzer_id", "gelesen_am"],
            {"neuigkeit_id": ID, "nutzer_id": ID, "gelesen_am": ZEITPUNKT},
        ),
        "indizes": [{"felder": [("nutzer_id", 1), ("neuigkeit_id", 1)], "unique": True}],
    },
}


def index_name(index: dict) -> str:
    """Fester, lesbarer Name, damit das Einrichten wiederholt werden kann."""
    return "_".join(f"{feld}_{richtung}" for feld, richtung in index["felder"])


def _eingabe(kleidungsart: str) -> dict:
    """wl.EINGABE_JE_KLEIDUNGSART als Dokument-Teil (Eigenschaften als Liste, Bereiche als [von, bis])."""
    e = wl.EINGABE_JE_KLEIDUNGSART[kleidungsart]
    return {
        "groessen_systeme": e["groessen_systeme"],
        "abteilung": e["abteilung"],
        "eigenschaften": [{"name": name, **d} for name, d in e["eigenschaften"].items()],
        "dehnbar": e["dehnbar"],
        "zahlen": {name: list(bereich) for name, bereich in e["zahlen"].items()},
    }


def stammdaten() -> dict[str, list[dict]]:
    """Feste Einträge, die die App braucht: Kleidungsarten und vorgegebene
    Kategorien. Werden nur mit `--stammdaten` eingespielt.

    Bis 24.11.2026 kam hier noch ein Platzhalter-Test-Nutzer dazu (für die Zeit vor der
    Anmeldung). Seit es Registrierung und Login gibt, braucht ihn niemand mehr; zum Testen
    legt man normale Konten über „Registrieren“ an (Entscheidung Manuel, 24.11.2026)."""
    # Die Listen werden aus wertelisten.py gebaut: für jede Kleidungsart ein Eintrag mit
    # Reihenfolge (1, 2, 3 …), den Prüfpunkten der Passform und dem, was beim Anlegen gefragt wird
    return {
        "kleidungsarten": [
            {"_id": schluessel, "name": name, "reihenfolge": i, "vorlage_id": None,
             "messpunkte": [{"messpunkt": m, "richtung": r, "zugabe_min": lo, "zugabe_max": hi,
                             "einheit": wl.einheit_der_zugabe(m)}
                            for m, (r, lo, hi) in wl.MESSPUNKTE_JE_KLEIDUNGSART[schluessel].items()],
             "eingabe": _eingabe(schluessel)}
            for i, (schluessel, name) in enumerate(wl.KLEIDUNGSARTEN.items(), start=1)
        ],
        "kategorien": [{"nutzer_id": None, "name": name} for name in wl.VORGEGEBENE_KATEGORIEN],
    }
