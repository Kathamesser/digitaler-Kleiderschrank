"""Datenbankzugriffe des Moduls verleihen: MongoDB-Collection `leihvorgaenge`.

Nur hier wird die Collection gelesen und geschrieben. Die Verbindung kommt aus
app/core/datenbank.py. Verweise werden als ObjectId gespeichert (ERM, Reiter „MongoDB“),
der Rest der App arbeitet mit Text.
"""

from bson import ObjectId
from pymongo import ReturnDocument

from app.core.datenbank import get_db

COLLECTION = "leihvorgaenge"
VERWEISE = ("kleidungsstueck_id", "besitzer_id", "empfaenger_id")


def _collection():
    """Den „Karteikasten“ leihvorgaenge in der Datenbank holen."""
    return get_db()[COLLECTION]


def _als_dict(dokument: dict) -> dict:
    """MongoDB-Dokument → einfaches dict, alle IDs als Text."""
    dokument = dict(dokument)
    dokument["id"] = str(dokument.pop("_id"))
    for feld in VERWEISE:
        if dokument.get(feld) is not None:
            dokument[feld] = str(dokument[feld])
    return dokument


def _oid(text: str) -> ObjectId | None:
    return ObjectId(text) if ObjectId.is_valid(text) else None


async def anlegen(daten: dict) -> dict:
    """Neuen Leihvorgang (Anfrage oder Angebot) speichern."""
    daten = {**daten, **{f: ObjectId(daten[f]) for f in VERWEISE}}
    ergebnis = await _collection().insert_one(daten)
    return _als_dict({**daten, "_id": ergebnis.inserted_id})


async def finden(leihvorgang_id: str) -> dict | None:
    """Einen Leihvorgang über seine ID; None bei unbekannter oder ungültiger ID."""
    oid = _oid(leihvorgang_id)
    dokument = await _collection().find_one({"_id": oid}) if oid else None
    return _als_dict(dokument) if dokument else None


async def offen_zum_teil(kleidungsstueck_id: str) -> dict | None:
    """Der laufende Vorgang zu einem Teil (angefragt oder aktiv), sonst None (ERM Regel 6: höchstens einer)."""
    dokument = await _collection().find_one(
        {"kleidungsstueck_id": ObjectId(kleidungsstueck_id), "status": {"$in": ["angefragt", "aktiv"]}})
    return _als_dict(dokument) if dokument else None


async def offene_von(nutzer_id: str) -> list[dict]:
    """Alle offenen Anfragen, an denen der Nutzer beteiligt ist (als Besitzer oder Empfänger), neueste zuerst."""
    oid = ObjectId(nutzer_id)
    zeiger = _collection().find(
        {"$or": [{"besitzer_id": oid}, {"empfaenger_id": oid}], "status": "angefragt"}
    ).sort("angefragt_am", -1)
    return [_als_dict(d) async for d in zeiger]


async def aendern(leihvorgang_id: str, felder: dict, nur_wenn: dict | None = None) -> dict | None:
    """Felder überschreiben. `nur_wenn` sind Zusatzbedingungen (z. B. Status noch „angefragt“),
    damit zwei gleichzeitige Klicks nicht beide etwas ändern. None, wenn nichts passte."""
    dokument = await _collection().find_one_and_update(
        {"_id": ObjectId(leihvorgang_id), **(nur_wenn or {})},
        {"$set": felder},
        return_document=ReturnDocument.AFTER,
    )
    return _als_dict(dokument) if dokument else None


async def loeschen(leihvorgang_id: str, nur_wenn: dict | None = None) -> bool:
    """Einen Vorgang löschen (Anfrage zurückziehen). True, wenn gelöscht."""
    ergebnis = await _collection().delete_one({"_id": ObjectId(leihvorgang_id), **(nur_wenn or {})})
    return ergebnis.deleted_count == 1


async def loeschen_zum_teil(kleidungsstueck_id: str) -> None:
    """Alle Vorgänge zu einem Teil löschen, wenn das Teil gelöscht wird (ERM Abschnitt 8)."""
    await _collection().delete_many({"kleidungsstueck_id": ObjectId(kleidungsstueck_id)})
