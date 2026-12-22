"""Datenbankzugriffe des Moduls nutzer: MongoDB-Collections `nutzer` und `passwort_resets`.

Nur hier wird die Collection gelesen und geschrieben. Die Verbindung kommt aus
app/core/datenbank.py. Die Sitzungen (Collection `sitzungen`) verwaltet
app/core/sicherheit.py, weil jeder Endpunkt sie über `aktueller_nutzer` prüft.
"""

import re
from datetime import datetime

from bson import ObjectId

from app.core.datenbank import get_db

COLLECTION = "nutzer"
# Links „Passwort zurücksetzen“ (ERM-Entscheidung 13): nur der Hash des Tokens, Ablaufzeit, ob schon benutzt.
# Abgelaufene löscht MongoDB selbst (TTL-Index auf laeuft_ab_am, core/datenbank_struktur.py).
RESETS = "passwort_resets"

# Groß-/Kleinschreibung egal: „AnnaK“ und „annak“ gelten als derselbe Nutzername.
OHNE_GROSS_KLEIN = {"locale": "de", "strength": 2}


def _collection():
    """Den „Karteikasten“ nutzer in der Datenbank holen."""
    return get_db()[COLLECTION]


# „async“/„await“: Datenbankanfragen dauern einen Moment. Mit await wartet die Funktion auf
# die Antwort, während das Backend in der Zwischenzeit andere Anfragen bearbeiten kann.


async def finden(nutzer_id: str) -> dict | None:
    """Einen Nutzer über seine ID finden; None, wenn es ihn nicht gibt.
    ObjectId(...) wandelt den Text in das ID-Format um, das MongoDB verwendet."""
    return await _collection().find_one({"_id": ObjectId(nutzer_id)})


async def finden_per_nutzername(nutzername: str) -> dict | None:
    """Einen Nutzer über seinen Nutzernamen finden (Groß-/Kleinschreibung egal)."""
    return await _collection().find_one({"nutzername": nutzername}, collation=OHNE_GROSS_KLEIN)


async def suchen(anfang: str, ohne_id: str, anzahl: int) -> list[dict]:
    """Nutzer, deren Nutzername mit `anfang` beginnt (Groß-/Kleinschreibung egal), alphabetisch,
    ohne den Nutzer selbst. Es kommen nur ID und Nutzername zurück, nie E-Mail oder anderes.
    re.escape: Zeichen wie „.“ im Suchwort gelten als normales Zeichen, nicht als Platzhalter."""
    cursor = _collection().find(
        {"nutzername": {"$regex": f"^{re.escape(anfang)}", "$options": "i"}, "_id": {"$ne": ObjectId(ohne_id)}},
        {"nutzername": 1},
        collation=OHNE_GROSS_KLEIN,
    ).sort("nutzername", 1).limit(anzahl)
    return [{"id": str(n["_id"]), "nutzername": n["nutzername"]} async for n in cursor]


async def nutzernamen(nutzer_ids: list[str]) -> dict[str, str]:
    """Zu mehreren Nutzer-IDs die Nutzernamen ({id: nutzername}); unbekannte IDs fehlen einfach."""
    oids = [ObjectId(i) for i in nutzer_ids if ObjectId.is_valid(i)]
    cursor = _collection().find({"_id": {"$in": oids}}, {"nutzername": 1})
    return {str(n["_id"]): n["nutzername"] async for n in cursor}


async def finden_per_email(email: str) -> dict | None:
    """Einen Nutzer über seine E-Mail-Adresse finden."""
    return await _collection().find_one({"email": email})


async def anlegen(daten: dict) -> str:
    """Neuen Nutzer speichern. Doppelte E-Mail oder doppelter Nutzername löst über
    die eindeutigen Indizes `DuplicateKeyError` aus."""
    ergebnis = await _collection().insert_one(daten)
    return str(ergebnis.inserted_id)


async def profilbild_setzen(nutzer_id: str, bild_pfad: str | None, geaendert_am: datetime) -> None:
    """Den Verweis auf das Profilbild ändern (None = kein Bild). „$set“ ändert nur diese Felder."""
    await _collection().update_one(
        {"_id": ObjectId(nutzer_id)}, {"$set": {"profilbild_pfad": bild_pfad, "geaendert_am": geaendert_am}}
    )


async def passwort_setzen(nutzer_id: str, passwort_hash: str, geaendert_am: datetime) -> None:
    """Neues Passwort speichern (nur den Hash, nie das Passwort selbst)."""
    await _collection().update_one(
        {"_id": ObjectId(nutzer_id)}, {"$set": {"passwort_hash": passwort_hash, "geaendert_am": geaendert_am}}
    )


# ---------- Links „Passwort zurücksetzen“ ----------

def _resets():
    return get_db()[RESETS]


async def reset_kuerzlich(nutzer_id: ObjectId, seit: datetime) -> bool:
    """Wurde für diesen Nutzer nach dem Zeitpunkt „seit“ schon ein Link verschickt?"""
    return await _resets().find_one({"nutzer_id": nutzer_id, "erstellt_am": {"$gt": seit}}, {"_id": 1}) is not None


async def resets_verwerfen(nutzer_id: ObjectId) -> None:
    """Noch nicht benutzte Links des Nutzers löschen: Es gilt immer nur der neueste."""
    await _resets().delete_many({"nutzer_id": nutzer_id, "eingeloest_am": None})


async def reset_anlegen(daten: dict) -> None:
    """Neuen Link speichern (mit token_hash, nutzer_id, erstellt_am, laeuft_ab_am, eingeloest_am=None)."""
    await _resets().insert_one(daten)


async def reset_einloesen(token_hash: str, jetzt: datetime) -> dict | None:
    """Gültigen, unbenutzten Link finden und im selben Schritt als benutzt markieren.
    In einem Schritt („atomar“), damit derselbe Link auch bei zwei gleichzeitigen Klicks
    nur einmal funktioniert. None = unbekannt, schon benutzt oder abgelaufen."""
    return await _resets().find_one_and_update(
        {"token_hash": token_hash, "eingeloest_am": None, "laeuft_ab_am": {"$gt": jetzt}},
        {"$set": {"eingeloest_am": jetzt}},
    )
