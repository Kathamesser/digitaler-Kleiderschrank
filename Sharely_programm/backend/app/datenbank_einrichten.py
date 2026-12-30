"""Richtet die MongoDB-Datenbank nach dem ERM ein: Collections, Prüfregeln, Indizes.

Aufruf im Ordner backend/ mit aktivierter .venv:

    python -m app.datenbank_einrichten               # einrichten bzw. aktualisieren
    python -m app.datenbank_einrichten --pruefen     # nur anzeigen, was fehlt oder abweicht
    python -m app.datenbank_einrichten --stammdaten  # zusätzlich Kleidungsarten (mit
                                                     # Messpunkten) und vorgegebene
                                                     # Kategorien einspielen

Die Verbindung kommt aus backend/.env (MONGODB_URL, MONGODB_DATENBANK).
Das Skript kann beliebig oft laufen: Vorhandenes bleibt, Fehlendes kommt dazu,
geänderte Prüfregeln werden übernommen. Es legt ohne `--stammdaten` keine Daten
an und löscht nie etwas, auch keine Collections, die nicht im ERM stehen.

Was eingerichtet wird, steht in app/core/datenbank_struktur.py.
"""

import argparse
import sys

from bson import ObjectId
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import OperationFailure, PyMongoError

from app.core import wertelisten as wl
from app.core.config import get_settings
from app.core.datenbank_struktur import COLLECTIONS, index_name, stammdaten
from app.core.sicherheit import TEST_NUTZER_ID

# „moderate“: Bereits gespeicherte Dokumente, die nicht passen, bleiben änderbar.
# Neue und korrekte Dokumente werden voll geprüft.
PRUEFUNG = {"validationLevel": "moderate", "validationAction": "error"}


def _adresse_ohne_zugangsdaten(url: str) -> str:
    """Für Meldungen: Benutzername und Passwort aus der Adresse entfernen."""
    schema, _, rest = url.partition("://")
    return f"{schema}://{rest.rsplit('@', 1)[-1]}"


def _index_optionen(index: dict) -> dict:
    """Unsere Index-Beschreibung (aus datenbank_struktur.py) in die Begriffe übersetzen, die MongoDB erwartet."""
    optionen = {"name": index_name(index)}
    if index.get("unique"):
        optionen["unique"] = True
    if "ttl" in index:
        optionen["expireAfterSeconds"] = index["ttl"]
    if "nur_wenn" in index:
        optionen["partialFilterExpression"] = index["nur_wenn"]
    return optionen


def _aktuelle_pruefregel(db: Database, name: str) -> dict | None:
    """Die Prüfregel, die gerade in der Datenbank für diese Collection gilt (zum Vergleichen)."""
    antwort = db.command("listCollections", filter={"name": name})
    return antwort["cursor"]["firstBatch"][0].get("options", {}).get("validator")


def einrichten(db: Database, nur_pruefen: bool = False) -> tuple[list[str], list[str]]:
    """Gleicht die Datenbank mit COLLECTIONS ab. Liefert (Meldungen, Fehler)."""
    meldungen: list[str] = []
    fehler: list[str] = []
    vorhanden = set(db.list_collection_names())

    # Für jede Collection aus dem Bauplan: fehlt sie → anlegen; weicht die Prüfregel ab → aktualisieren;
    # fehlt ein Index → anlegen. Mit nur_pruefen=True wird nichts geändert, nur gemeldet.
    for name, teil in COLLECTIONS.items():
        regel = teil["pruefregel"]

        if name not in vorhanden:
            if nur_pruefen:
                meldungen.append(f"{name}: Collection fehlt")
                continue
            db.create_collection(name, validator=regel, **PRUEFUNG)
            meldungen.append(f"{name}: Collection angelegt")
        elif _aktuelle_pruefregel(db, name) != regel:
            if nur_pruefen:
                meldungen.append(f"{name}: Prüfregel weicht ab")
            else:
                db.command("collMod", name, validator=regel, **PRUEFUNG)
                meldungen.append(f"{name}: Prüfregel aktualisiert")

        bestehende = db[name].index_information() if name in vorhanden else {}
        for index in teil["indizes"]:
            iname = index_name(index)
            if iname in bestehende:
                continue
            if nur_pruefen:
                meldungen.append(f"{name}: Index {iname} fehlt")
                continue
            try:
                db[name].create_index(index["felder"], **_index_optionen(index))
                meldungen.append(f"{name}: Index {iname} angelegt")
            except OperationFailure as e:
                # z. B. doppelte Werte bei einem eindeutigen Index oder ein
                # gleicher Index unter anderem Namen
                fehler.append(f"{name}: Index {iname} nicht angelegt: {(e.details or {}).get('errmsg', e)}")

    # Den alten Platzhalter-Test-Nutzer (bis 24.11.2026 per --stammdaten angelegt) nur melden,
    # nie selbst löschen: Wegräumen per Hand, Anleitung in backend/README.md
    if "nutzer" in vorhanden and db["nutzer"].find_one({"_id": ObjectId(TEST_NUTZER_ID)}, {"_id": 1}):
        meldungen.append("nutzer: alter Test-Nutzer (Platzhalter) ist noch da und wird nicht mehr gebraucht; "
                         "Wegräumen siehe backend/README.md")

    # Collections, die es in der Datenbank gibt, aber nicht im Bauplan: nur melden, nie löschen
    for name in sorted(vorhanden - COLLECTIONS.keys()):
        if not name.startswith("system."):
            meldungen.append(f"{name}: steht nicht im ERM (bleibt unverändert)")

    return meldungen, fehler


def stammdaten_einspielen(db: Database) -> list[str]:
    """Kleidungsarten und vorgegebene Kategorien anlegen, falls sie fehlen.
    Vorhandene Einträge bleiben, eine schon gesetzte 3D-Vorlage wird nicht überschrieben.
    Name, Reihenfolge, Messpunkte und Eingabe kommen immer aus dem Code."""
    daten = stammdaten()
    neu_arten = 0
    # „upsert“ = update + insert: Gibt es den Eintrag schon, wird er aktualisiert, sonst neu angelegt.
    # „$setOnInsert“ setzt einen Wert nur beim Neuanlegen, nicht bei schon vorhandenen Einträgen.
    for art in daten["kleidungsarten"]:
        ergebnis = db["kleidungsarten"].update_one(
            {"_id": art["_id"]},
            {"$set": {"name": art["name"], "reihenfolge": art["reihenfolge"], "messpunkte": art["messpunkte"],
                     "eingabe": art["eingabe"]},
             "$setOnInsert": {"vorlage_id": art["vorlage_id"]}},
            upsert=True,
        )
        neu_arten += ergebnis.upserted_id is not None
    # Socken waren bis 15.12.2026 eine Unterart der Unterwäsche, jetzt eine eigene Kleidungsart
    # (Entscheidung Christian): vorhandene Teile umziehen, Größe und Maße bleiben.
    umgezogen = db["kleidungsstuecke"].update_many(
        {"kleidungsart": "unterwaesche", "eigenschaften.unterart": "socken"},
        {"$set": {"kleidungsart": "socken"}, "$unset": {"eigenschaften.unterart": ""}},
    ).modified_count
    # Zusammengelegte Kleidungsarten (T-Shirts → Shirts, 27.12.2026): Teile umziehen,
    # Größe, Eigenschaften und Maße bleiben. Alte Einträge in `kleidungsarten` nur melden, nie löschen.
    zusammengelegt = 0
    for alt, neu in wl.FRUEHERE_KLEIDUNGSARTEN.items():
        zusammengelegt += db["kleidungsstuecke"].update_many(
            {"kleidungsart": alt}, {"$set": {"kleidungsart": neu}}).modified_count
    # Unterwäsche → BHs und Unterhosen (27.12.2026); Unterhemden werden Tops.
    # Zuletzt alles Übrige: Slips, Boxershorts und Teile ohne Unterart.
    aufgeteilt = 0
    for suche, neu in [
        ({"eigenschaften.unterart": "bh"}, {"kleidungsart": "bhs"}),
        ({"eigenschaften.unterart": "unterhemd"}, {"kleidungsart": "tops", "eigenschaften.aermel": "ohne"}),
        ({}, {"kleidungsart": "unterhosen"}),
    ]:
        aufgeteilt += db["kleidungsstuecke"].update_many(
            {"kleidungsart": "unterwaesche", **suche},
            {"$set": neu, "$unset": {"eigenschaften.unterart": ""}}).modified_count
    # Tops sind seit 30.12.2026 die ärmellosen Shirts: nach der Angabe „Ärmel“ einsortieren.
    # Teile ohne diese Angabe bleiben, wo sie sind.
    einsortiert = 0
    for suche, neu in [
        ({"kleidungsart": "shirts", "eigenschaften.aermel": "ohne"}, "tops"),
        ({"kleidungsart": "tops", "eigenschaften.aermel": {"$in": wl.AERMEL_VON_SHIRTS}}, "shirts"),
    ]:
        einsortiert += db["kleidungsstuecke"].update_many(suche, {"$set": {"kleidungsart": neu}}).modified_count
    veraltet = [a["_id"] for a in db["kleidungsarten"].find({"_id": {"$in": [*wl.FRUEHERE_KLEIDUNGSARTEN, "unterwaesche"]}}, {"_id": 1})]
    neu_kategorien = 0
    for kategorie in daten["kategorien"]:
        ergebnis = db["kategorien"].update_one(kategorie, {"$setOnInsert": kategorie}, upsert=True)
        neu_kategorien += ergebnis.upserted_id is not None
    return [
        f"kleidungsarten: {neu_arten} neu, {len(daten['kleidungsarten']) - neu_arten} schon vorhanden",
        f"kategorien (vorgegeben): {neu_kategorien} neu, {len(daten['kategorien']) - neu_kategorien} schon vorhanden",
        *([f"kleidungsstuecke: {umgezogen} Socken von Unterwäsche nach Socken umgezogen"] if umgezogen else []),
        *([f"kleidungsstuecke: {zusammengelegt} T-Shirts nach Shirts umgezogen"] if zusammengelegt else []),
        *([f"kleidungsstuecke: {aufgeteilt} Teile Unterwäsche auf BHs, Unterhosen und Tops verteilt"] if aufgeteilt else []),
        *([f"kleidungsstuecke: {einsortiert} Teile nach den Ärmeln in Tops oder Shirts einsortiert"] if einsortiert else []),
        *([f"kleidungsarten: {', '.join(veraltet)} werden nicht mehr gebraucht (bleiben unverändert)"] if veraltet else []),
    ]


def main() -> int:
    """Ablauf: Optionen lesen → mit der Datenbank verbinden → einrichten (und ggf. Stammdaten) → Ergebnis ausgeben."""
    parser = argparse.ArgumentParser(description="MongoDB-Datenbank nach dem ERM einrichten.")
    parser.add_argument("--pruefen", action="store_true", help="nichts ändern, nur Abweichungen anzeigen")
    parser.add_argument("--stammdaten", action="store_true", help="Kleidungsarten und vorgegebene Kategorien einspielen")
    args = parser.parse_args()

    settings = get_settings()
    adresse = _adresse_ohne_zugangsdaten(settings.mongodb_url)
    print(f"Datenbank „{settings.mongodb_datenbank}“ auf {adresse}")

    client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=5000, tz_aware=True)
    try:
        client.admin.command("ping")  # kurz anklopfen: Ist die Datenbank erreichbar?
        db = client[settings.mongodb_datenbank]
        meldungen, fehler = einrichten(db, nur_pruefen=args.pruefen)
        if args.stammdaten and not args.pruefen and not fehler:
            meldungen += stammdaten_einspielen(db)
    except PyMongoError as e:
        print(f"MongoDB nicht erreichbar oder Fehler: {e}")
        print("Läuft MongoDB? Stimmt MONGODB_URL in backend/.env?")
        return 1
    finally:
        client.close()

    for zeile in meldungen:
        print(f"  {zeile}")
    for zeile in fehler:
        print(f"  FEHLER {zeile}")
    if not meldungen and not fehler:
        print("  Alles schon auf dem Stand des ERM.")
    print("Fertig." if not fehler else "Fertig, aber mit Fehlern (siehe oben).")
    return 1 if fehler else 0


# Nur beim direkten Aufruf (python -m app.datenbank_einrichten) ausführen
if __name__ == "__main__":
    sys.exit(main())
