"""Datenbankzugriffe des Moduls outfits: MongoDB-Collection `outfits`.

Nur hier wird die Collection gelesen und geschrieben. Die Verbindung kommt aus
app/core/datenbank.py.

Wichtig für die Sicherheit: Jede Suche enthält auch die nutzer_id. So findet ein Nutzer
nur seine eigenen Outfits, selbst wenn er die ID eines fremden Outfits kennt.
"""

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument

from app.core.datenbank import get_db

COLLECTION = "outfits"


def _collection():
    """Den „Karteikasten“ outfits in der Datenbank holen."""
    return get_db()[COLLECTION]


def _als_dict(dokument: dict) -> dict:
    """MongoDB-Dokument → einfaches dict, alle Verweise (`…_id`) als Text
    (MongoDB speichert IDs als ObjectId, der Rest der App arbeitet mit Text)."""
    dokument = dict(dokument)
    dokument["id"] = str(dokument.pop("_id"))
    dokument["nutzer_id"] = str(dokument["nutzer_id"])
    dokument["kategorie_ids"] = [str(k) for k in dokument.get("kategorie_ids", [])]
    dokument["teile"] = [
        {**t, "kleidungsstueck_id": str(t["kleidungsstueck_id"])} for t in dokument.get("teile", [])
    ]
    return dokument


def _oid(text: str) -> ObjectId | None:
    """Text → ObjectId, oder None, wenn der Text keine gültige ID ist."""
    try:
        return ObjectId(text)
    except (InvalidId, TypeError):
        return None


async def anlegen(daten: dict) -> dict:
    """Neues Outfit speichern. Verweise werden als ObjectId gespeichert (ERM, Reiter „MongoDB“)."""
    daten = {
        **daten,
        "nutzer_id": ObjectId(daten["nutzer_id"]),
        "kategorie_ids": [ObjectId(k) for k in daten.get("kategorie_ids", [])],
        "teile": [{**t, "kleidungsstueck_id": ObjectId(t["kleidungsstueck_id"])} for t in daten["teile"]],
    }
    ergebnis = await _collection().insert_one(daten)
    return _als_dict({**daten, "_id": ergebnis.inserted_id})


async def finden(outfit_id: str, nutzer_id: str) -> dict | None:
    """Ein Outfit des Nutzers, oder None (auch bei ungültiger ID)."""
    oid = _oid(outfit_id)
    if oid is None:
        return None
    dokument = await _collection().find_one({"_id": oid, "nutzer_id": ObjectId(nutzer_id)})
    return _als_dict(dokument) if dokument else None


async def alle_des_nutzers(nutzer_id: str) -> list[dict]:
    """Alle Outfits des Nutzers, neueste zuerst."""
    zeiger = _collection().find({"nutzer_id": ObjectId(nutzer_id)}).sort("erstellt_am", -1)
    return [_als_dict(d) async for d in zeiger]


async def aendern(outfit_id: str, nutzer_id: str, daten: dict) -> dict | None:
    """Die übergebenen Felder eines Outfits des Nutzers überschreiben (andere bleiben);
    das geänderte Outfit zurück, oder None, wenn es keins des Nutzers gibt."""
    oid = _oid(outfit_id)
    if oid is None:
        return None
    # Verweise wie beim Anlegen als ObjectId speichern (nur, wenn sie mitgeschickt werden)
    daten = dict(daten)
    if "kategorie_ids" in daten:
        daten["kategorie_ids"] = [ObjectId(k) for k in daten["kategorie_ids"]]
    if "teile" in daten:
        daten["teile"] = [{**t, "kleidungsstueck_id": ObjectId(t["kleidungsstueck_id"])} for t in daten["teile"]]
    dokument = await _collection().find_one_and_update(
        {"_id": oid, "nutzer_id": ObjectId(nutzer_id)},
        {"$set": daten},
        return_document=ReturnDocument.AFTER,
    )
    return _als_dict(dokument) if dokument else None


async def loeschen(outfit_id: str, nutzer_id: str) -> bool:
    """Ein Outfit des Nutzers löschen. True, wenn wirklich etwas gelöscht wurde."""
    oid = _oid(outfit_id)
    if oid is None:
        return False
    ergebnis = await _collection().delete_one({"_id": oid, "nutzer_id": ObjectId(nutzer_id)})
    return ergebnis.deleted_count == 1


async def teil_entfernen(kleidungsstueck_id: str, nur_nutzer_id: str | None = None) -> None:
    """Ein Kleidungsstück aus Outfits nehmen.

    Ohne `nur_nutzer_id` (Teil gelöscht): aus allen Outfits, auch aus denen von Freunden (seit
    22.12.2026 dürfen Outfits Teile von Freunden enthalten); kleidung/service.py ruft das erst auf,
    nachdem der Besitzer sein Teil gelöscht hat. Mit `nur_nutzer_id` (Teil verschenkt, ERM Regel 6):
    nur aus den Outfits dieses Nutzers.

    Reihenfolge ist wichtig: Die Prüfregel verlangt mindestens ein Teil pro Outfit. Deshalb
    zuerst die Outfits löschen, die nur noch aus diesem Teil bestehen, dann das Teil aus den
    übrigen herausnehmen ($pull = „aus der Liste entfernen“)."""
    teil = ObjectId(kleidungsstueck_id)
    wer = {"nutzer_id": ObjectId(nur_nutzer_id)} if nur_nutzer_id else {}
    await _collection().delete_many({
        **wer,
        "teile": {"$size": 1},
        "teile.kleidungsstueck_id": teil,
    })
    await _collection().update_many(
        {**wer, "teile.kleidungsstueck_id": teil},
        {"$pull": {"teile": {"kleidungsstueck_id": teil}}},
    )
