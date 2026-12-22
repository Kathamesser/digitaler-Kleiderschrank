"""HTTP-Endpunkte des Moduls freunde.

Aufgabe: Freunde finden (Suche liegt in nutzer: GET /api/nutzer/suche), Anfragen senden,
annehmen und ablehnen, Freundesliste (umgesetzt 22.12.2026, Wunsch Katha, nach Manuels ERM).
Später: Blockieren, Freund entfernen, Kleiderschrank von Freunden einsehen.
Grundlage: User Story 2, Konzeption 1.4, Wireframes 17 und 19.

Hier nur Anfragen entgegennehmen, prüfen lassen (schemas.py) und an service.py
weitergeben. Keine Geschäftslogik und keine Datenbankzugriffe in dieser Datei.
(Aufbau wie im Restaurant und Bedeutung der Statuscodes: siehe oben in nutzer/router.py.)

Adressen in dieser Datei (alle mit /api/freunde davor):
- GET  ""                          Freunde, erhaltene und gesendete Anfragen
- POST "/anfragen"                 Anfrage senden, JSON {"nutzer_id": "…"}
- POST "/anfragen/{id}/annehmen"   erhaltene Anfrage annehmen
- POST "/anfragen/{id}/ablehnen"   erhaltene Anfrage ablehnen
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.sicherheit import aktueller_nutzer
from app.module.freunde import service
from app.module.freunde.schemas import AnfrageNeu, FreundeUebersicht, FreundschaftAntwort

router = APIRouter(prefix="/freunde", tags=["freunde"])

# „Nutzer“ = nur für Angemeldete; liefert die ID des angemeldeten Nutzers (siehe core/sicherheit.py)
Nutzer = Annotated[str, Depends(aktueller_nutzer)]


@router.get("")
async def freunde_uebersicht(nutzer_id: Nutzer) -> FreundeUebersicht:
    """Alles für „Meine Freunde“: Freunde (alphabetisch), erhaltene und gesendete offene Anfragen."""
    return await service.uebersicht(nutzer_id)


@router.post("/anfragen", status_code=status.HTTP_201_CREATED)
async def anfrage_senden(anfrage: AnfrageNeu, nutzer_id: Nutzer) -> FreundschaftAntwort:
    """Freundschaftsanfrage senden. Hatte der andere schon angefragt, seid ihr damit Freunde
    (Status „angenommen“). 404 = Nutzer unbekannt, 409 = schon Freunde oder schon angefragt,
    422 = an sich selbst, 403 = nicht möglich."""
    try:
        return await service.anfrage_senden(nutzer_id, anfrage.nutzer_id)
    except service.SichSelbst:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Du kannst dir nicht selbst eine Anfrage schicken.")
    except service.NutzerUnbekannt:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Diesen Nutzer gibt es nicht.")
    except service.SchonFreunde:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ihr seid schon befreundet.")
    except service.SchonAngefragt:
        raise HTTPException(status.HTTP_409_CONFLICT, "Du hast schon eine Anfrage geschickt. Warte auf die Antwort.")
    except service.NichtMoeglich:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Eine Anfrage an diesen Nutzer ist nicht möglich.")


async def _beantworten(nutzer_id: str, freundschaft_id: str, annehmen: bool) -> FreundschaftAntwort:
    try:
        return await service.beantworten(nutzer_id, freundschaft_id, annehmen)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Diese Anfrage gibt es nicht (mehr).")


@router.post("/anfragen/{freundschaft_id}/annehmen")
async def anfrage_annehmen(freundschaft_id: str, nutzer_id: Nutzer) -> FreundschaftAntwort:
    """Erhaltene Anfrage annehmen: ab jetzt Freunde. 404, wenn sie nicht an dich ging oder schon beantwortet ist."""
    return await _beantworten(nutzer_id, freundschaft_id, annehmen=True)


@router.post("/anfragen/{freundschaft_id}/ablehnen")
async def anfrage_ablehnen(freundschaft_id: str, nutzer_id: Nutzer) -> FreundschaftAntwort:
    """Erhaltene Anfrage ablehnen. Der andere darf später neu anfragen."""
    return await _beantworten(nutzer_id, freundschaft_id, annehmen=False)
