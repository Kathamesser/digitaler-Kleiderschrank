"""Geschäftslogik des Moduls outfits (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?").
Datenbankzugriffe laufen über repository.py.

In diesem Modul (Wunsch Katha, 01.12.2026): Outfit aus eigenen Kleidungsstücken anlegen,
auflisten, einzeln anzeigen, als Favorit markieren, bearbeiten und löschen.
(Aufbau der Module wie im Restaurant, siehe Erklärung oben in nutzer/router.py.)
"""

from datetime import datetime, timezone

from app.module.kleidung import repository as kleidung_repository
from app.module.outfits import repository
from app.module.outfits.schemas import OutfitAntwort, OutfitNeu


# Eigene Fehlerarten: Die Küche meldet damit, was schiefging; router.py macht daraus die Antwort.
class NichtGefunden(Exception):
    """Outfit gibt es nicht oder es gehört einem anderen Nutzer."""


class FremdesTeil(Exception):
    """Mindestens ein ausgewähltes Kleidungsstück gibt es nicht oder es gehört jemand anderem."""


def _antwort(outfit: dict) -> OutfitAntwort:
    """Datenbank-Eintrag → Antwort für den Browser (ohne nutzer_id)."""
    return OutfitAntwort(**{k: v for k, v in outfit.items() if k != "nutzer_id"})


async def _felder(nutzer_id: str, angaben: OutfitNeu) -> dict:
    """Die Angaben aus dem Browser → Felder für die Datenbank (gleich beim Anlegen und Bearbeiten).

    Alle Teile müssen Kleidungsstücke des Nutzers sein, sonst könnte man über die ID fremde
    Teile in sein Outfit holen (und so deren Bilder abrufen wollen)."""
    for teil_id in angaben.teile:
        if await kleidung_repository.finden(teil_id, nutzer_id) is None:
            raise FremdesTeil()
    return {
        "name": angaben.name,
        "favorit": angaben.favorit,
        "privat": angaben.privat,
        "kategorie_ids": angaben.kategorie_ids,
        # Reihenfolge wie ausgewählt; position = 0, 1, 2 … (enumerate zählt mit)
        "teile": [{"kleidungsstueck_id": t, "position": i} for i, t in enumerate(angaben.teile)],
    }


async def anlegen(nutzer_id: str, angaben: OutfitNeu) -> OutfitAntwort:
    """Neues Outfit speichern."""
    daten = {
        "nutzer_id": nutzer_id,
        **await _felder(nutzer_id, angaben),
        "erstellt_am": datetime.now(timezone.utc),
    }
    return _antwort(await repository.anlegen(daten))


async def aendern(outfit_id: str, nutzer_id: str, angaben: OutfitNeu) -> OutfitAntwort:
    """Outfit bearbeiten (Wunsch Katha, 01.12.2026): Name, Teile, Favorit, Privat und Kategorien
    werden ersetzt, wie beim Bearbeiten eines Kleidungsstücks. erstellt_am bleibt.
    Erst prüfen, ob es das Outfit gibt, damit ein fremdes Outfit immer 404 gibt (nie 422)."""
    if await repository.finden(outfit_id, nutzer_id) is None:
        raise NichtGefunden()
    daten = {**await _felder(nutzer_id, angaben), "geaendert_am": datetime.now(timezone.utc)}
    neu = await repository.aendern(outfit_id, nutzer_id, daten)
    if neu is None:  # in der Zwischenzeit gelöscht
        raise NichtGefunden()
    return _antwort(neu)


async def alle(nutzer_id: str) -> list[OutfitAntwort]:
    """Alle Outfits des Nutzers, neueste zuerst (für die Garderobe)."""
    return [_antwort(o) for o in await repository.alle_des_nutzers(nutzer_id)]


async def eins(outfit_id: str, nutzer_id: str) -> OutfitAntwort:
    """Ein einzelnes Outfit, nur wenn es dem Nutzer gehört."""
    outfit = await repository.finden(outfit_id, nutzer_id)
    if outfit is None:
        raise NichtGefunden()
    return _antwort(outfit)


async def favorit_setzen(outfit_id: str, nutzer_id: str, favorit: bool) -> OutfitAntwort:
    """Nur das Herz umschalten, alles andere bleibt."""
    neu = await repository.aendern(
        outfit_id, nutzer_id, {"favorit": favorit, "geaendert_am": datetime.now(timezone.utc)}
    )
    if neu is None:
        raise NichtGefunden()
    return _antwort(neu)


async def loeschen(outfit_id: str, nutzer_id: str) -> None:
    """Outfit löschen. Die Kleidungsstücke bleiben im Schrank."""
    if not await repository.loeschen(outfit_id, nutzer_id):
        raise NichtGefunden()
