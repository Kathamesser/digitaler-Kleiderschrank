"""HTTP-Endpunkte des Moduls outfits.

Aufgabe: Outfits aus Kleidungsstücken zusammenstellen, anzeigen, als Favorit markieren, bearbeiten,
löschen (umgesetzt 01.12.2026, Wunsch Katha). Seit 22.12.2026 auch mit geteilten Teilen von Freunden. „Heute getragen“ kommt später.
Grundlage: User Story 3 und 4, Konzeption 1.3, Wireframes 9–12.

Hier nur Anfragen entgegennehmen, prüfen lassen (schemas.py) und an service.py
weitergeben. Keine Geschäftslogik und keine Datenbankzugriffe in dieser Datei.
(Aufbau wie im Restaurant und Bedeutung der Statuscodes: siehe oben in nutzer/router.py.)

Adressen in dieser Datei (alle mit /api/outfits davor):
- POST   ""                 neues Outfit anlegen (JSON)
- GET    ""                 alle eigenen Outfits, neueste zuerst
- GET    "/{id}"            ein Outfit
- PUT    "/{id}"            Outfit bearbeiten (dieselben Felder wie beim Anlegen, alle werden ersetzt)
- PATCH  "/{id}/favorit"    nur das Herz (Favorit) umschalten
- DELETE "/{id}"            Outfit löschen (die Kleidungsstücke bleiben)
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.sicherheit import aktueller_nutzer
from app.module.outfits import service
from app.module.outfits.schemas import OutfitAntwort, OutfitNeu

router = APIRouter(prefix="/outfits", tags=["outfits"])

# „Nutzer“ = nur für Angemeldete; liefert die ID des angemeldeten Nutzers (siehe core/sicherheit.py)
Nutzer = Annotated[str, Depends(aktueller_nutzer)]


@router.post("", status_code=status.HTTP_201_CREATED)
async def outfit_anlegen(angaben: OutfitNeu, nutzer_id: Nutzer) -> OutfitAntwort:
    """Outfit speichern. JSON, z. B. `{"name": "Büro", "teile": ["<id1>", "<id2>"]}`.
    Mindestens zwei Kleidungsstücke, eigene oder geteilte von Freunden (seit 22.12.2026); 422, wenn ein
    Teil fehlt, privat ist oder jemandem gehört, mit dem man nicht befreundet ist."""
    try:
        return await service.anlegen(nutzer_id, angaben)
    except service.FremdesTeil:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Mindestens ein Kleidungsstück gibt es nicht (mehr) in deinem Schrank oder dem deiner Freunde.",
        )


@router.get("")
async def outfits_auflisten(nutzer_id: Nutzer) -> list[OutfitAntwort]:
    """Alle eigenen Outfits, neueste zuerst (für die Garderobe)."""
    return await service.alle(nutzer_id)


@router.get("/{outfit_id}")
async def outfit_anzeigen(outfit_id: str, nutzer_id: Nutzer) -> OutfitAntwort:
    """Ein Outfit. 404, wenn es nicht existiert oder jemand anderem gehört."""
    try:
        return await service.eins(outfit_id, nutzer_id)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Outfit nicht gefunden.")


@router.put("/{outfit_id}")
async def outfit_aendern(outfit_id: str, angaben: OutfitNeu, nutzer_id: Nutzer) -> OutfitAntwort:
    """Outfit bearbeiten. Dieselben Felder wie beim Anlegen; alle Angaben werden ersetzt
    (fehlende Felder wie `favorit` sind danach false). 404 bei fremden/unbekannten Outfits,
    422, wenn ein Teil fehlt oder jemand anderem gehört."""
    try:
        return await service.aendern(outfit_id, nutzer_id, angaben)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Outfit nicht gefunden.")
    except service.FremdesTeil:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Mindestens ein Kleidungsstück gibt es nicht (mehr) in deinem Schrank oder dem deiner Freunde.",
        )


class FavoritAnfrage(BaseModel):
    """Was der Browser beim Herz schickt: nur {"favorit": true} oder {"favorit": false}."""
    favorit: bool


@router.patch("/{outfit_id}/favorit")
async def favorit_setzen(outfit_id: str, anfrage: FavoritAnfrage, nutzer_id: Nutzer) -> OutfitAntwort:
    """Herz im Detailfenster: nur `favorit` setzen, alles andere bleibt."""
    try:
        return await service.favorit_setzen(outfit_id, nutzer_id, anfrage.favorit)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Outfit nicht gefunden.")


@router.delete("/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def outfit_loeschen(outfit_id: str, nutzer_id: Nutzer) -> None:
    """Outfit löschen. 204 = gelöscht, 404 = gibt es nicht bzw. gehört jemand anderem."""
    try:
        await service.loeschen(outfit_id, nutzer_id)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Outfit nicht gefunden.")
