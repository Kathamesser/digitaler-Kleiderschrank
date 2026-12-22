"""Datenbankzugriffe des Moduls freunde: MongoDB-Collection `freundschaften`.

Nur hier wird die Collection gelesen und geschrieben. Die Verbindung kommt aus
app/core/datenbank.py.

Ein Datensatz je Paar (ERM, Regel 4): Ob A an B oder B an A gefragt hat, ist dasselbe Paar.
Deshalb sucht `paar_finden` in beiden Richtungen. Verweise werden als ObjectId gespeichert
(ERM, Reiter „MongoDB“), der Rest der App arbeitet mit Text.
"""

from bson import ObjectId
from pymongo import ReturnDocument

from app.core.datenbank import get_db

COLLECTION = "freundschaften"


def _collection():
    """Den „Karteikasten“ freundschaften in der Datenbank holen."""
    return get_db()[COLLECTION]


def _als_dict(dokument: dict) -> dict:
    """MongoDB-Dokument → einfaches dict, alle IDs als Text."""
    dokument = dict(dokument)
    dokument["id"] = str(dokument.pop("_id"))
    dokument["anfragender_id"] = str(dokument["anfragender_id"])
    dokument["angefragter_id"] = str(dokument["angefragter_id"])
    return dokument


async def paar_finden(nutzer_a: str, nutzer_b: str) -> dict | None:
    """Den Datensatz zwischen zwei Nutzern, egal wer angefragt hat; None, wenn es keinen gibt."""
    a, b = ObjectId(nutzer_a), ObjectId(nutzer_b)
    dokument = await _collection().find_one({"$or": [
        {"anfragender_id": a, "angefragter_id": b},
        {"anfragender_id": b, "angefragter_id": a},
    ]})
    return _als_dict(dokument) if dokument else None


async def finden(freundschaft_id: str) -> dict | None:
    """Einen Datensatz über seine ID; None bei unbekannter oder ungültiger ID."""
    if not ObjectId.is_valid(freundschaft_id):
        return None
    dokument = await _collection().find_one({"_id": ObjectId(freundschaft_id)})
    return _als_dict(dokument) if dokument else None


async def anlegen(daten: dict) -> dict:
    """Neue Anfrage speichern."""
    daten = {**daten, "anfragender_id": ObjectId(daten["anfragender_id"]), "angefragter_id": ObjectId(daten["angefragter_id"])}
    ergebnis = await _collection().insert_one(daten)
    return _als_dict({**daten, "_id": ergebnis.inserted_id})


async def aendern(freundschaft_id: str, felder: dict, nur_wenn: dict | None = None) -> dict | None:
    """Felder eines Datensatzes überschreiben. `nur_wenn` sind Zusatzbedingungen (z. B. Status noch
    „angefragt“), damit zwei gleichzeitige Klicks nicht beide etwas ändern. None, wenn nichts passte."""
    for feld in ("anfragender_id", "angefragter_id"):
        if feld in felder:
            felder = {**felder, feld: ObjectId(felder[feld])}
    dokument = await _collection().find_one_and_update(
        {"_id": ObjectId(freundschaft_id), **(nur_wenn or {})},
        {"$set": felder},
        return_document=ReturnDocument.AFTER,
    )
    return _als_dict(dokument) if dokument else None


async def alle_von(nutzer_id: str, status: list[str]) -> list[dict]:
    """Alle Datensätze, an denen der Nutzer beteiligt ist (als Anfragender oder Angefragter),
    mit einem der Status; neueste Anfrage zuerst."""
    oid = ObjectId(nutzer_id)
    cursor = _collection().find(
        {"$or": [{"anfragender_id": oid}, {"angefragter_id": oid}], "status": {"$in": status}}
    ).sort("angefragt_am", -1)
    return [_als_dict(d) async for d in cursor]


async def loeschen(freundschaft_id: str, nur_wenn: dict | None = None) -> bool:
    """Datensatz löschen (Freund entfernen). `nur_wenn` wie bei aendern. True, wenn gelöscht."""
    ergebnis = await _collection().delete_one({"_id": ObjectId(freundschaft_id), **(nur_wenn or {})})
    return ergebnis.deleted_count == 1
