"""HTTP-Endpunkte des Moduls verleihen.

Aufgabe: Leih- und Schenkanfragen stellen, annehmen, ablehnen; Rückgabe markieren; Übersicht verliehen/ausgeliehen.
Grundlage: User Story 9 und 10, Konzeption 1.4, Wireframes 13–16.
Seit 22.12.2026 (Wunsch Katha): Verschenken. Leihen kommt später.

Hier nur Anfragen entgegennehmen, prüfen lassen (schemas.py) und an service.py
weitergeben. Keine Geschäftslogik und keine Datenbankzugriffe in dieser Datei.
(Aufbau wie im Restaurant und Bedeutung der Statuscodes: siehe oben in nutzer/router.py.)

Adressen in dieser Datei (alle mit /api/verleihen davor):
- GET    "/anfragen"                  offene Anfragen: erhalten (du antwortest) und gesendet
- POST   "/anfragen"                  verschenken (eigenes Teil, mit empfaenger_id) oder wünschen (Teil eines Freundes)
- POST   "/anfragen/{id}/annehmen"    annehmen: das Teil wechselt den Besitzer
- POST   "/anfragen/{id}/ablehnen"    ablehnen
- DELETE "/anfragen/{id}"             eigene offene Anfrage zurückziehen
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.sicherheit import aktueller_nutzer
from app.module.verleihen import service
from app.module.verleihen.schemas import AnfrageNeu, AnfragenUebersicht, LeihvorgangAntwort

router = APIRouter(prefix="/verleihen", tags=["verleihen"])

# „Nutzer“ = nur für Angemeldete; liefert die ID des angemeldeten Nutzers (siehe core/sicherheit.py)
Nutzer = Annotated[str, Depends(aktueller_nutzer)]

NICHT_GEFUNDEN = HTTPException(status.HTTP_404_NOT_FOUND, "Diese Anfrage gibt es nicht (mehr).")


@router.get("/anfragen")
async def anfragen(nutzer_id: Nutzer) -> AnfragenUebersicht:
    """Offene Geschenkanfragen und -angebote: `erhalten` (du antwortest), `gesendet` (du wartest)."""
    return await service.uebersicht(nutzer_id)


@router.post("/anfragen", status_code=status.HTTP_201_CREATED)
async def anfrage_stellen(angaben: AnfrageNeu, nutzer_id: Nutzer) -> LeihvorgangAntwort:
    """Eigenes Teil einem Freund schenken (`empfaenger_id`) oder ein Teil eines Freundes wünschen (ohne).
    404 = Teil unbekannt/nicht sichtbar, 403 = kein Freund, 422 = nicht verschenkbar oder Leihen,
    409 = zu dem Teil läuft schon eine Anfrage."""
    try:
        return await service.anfrage_stellen(nutzer_id, angaben)
    except service.LeihenKommtNoch:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Leihen kommt noch. Verschenken geht schon.")
    except service.TeilNichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dieses Kleidungsstück gibt es nicht (mehr).")
    except service.KeinFreund:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verschenken geht nur an Freunde.")
    except service.NichtVerschenkbar:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "Verschenken geht nur mit Teilen aus dem Schrank, die nicht privat sind.")
    except service.SchonOffen:
        raise HTTPException(status.HTTP_409_CONFLICT, "Zu diesem Kleidungsstück läuft schon eine Anfrage.")


@router.post("/anfragen/{leihvorgang_id}/annehmen")
async def annehmen(leihvorgang_id: str, nutzer_id: Nutzer) -> LeihvorgangAntwort:
    """Annehmen: Das Teil gehört danach dem Empfänger. 404 = nicht deine Anfrage oder schon beantwortet,
    409 = geht nicht mehr (Teil privat/gelöscht/keine Freunde mehr), 413 = Speicher des Empfängers voll."""
    try:
        return await service.annehmen(nutzer_id, leihvorgang_id)
    except service.NichtGefunden:
        raise NICHT_GEFUNDEN
    except service.NichtMehrMoeglich:
        raise HTTPException(status.HTTP_409_CONFLICT, "Das geht nicht mehr: Das Kleidungsstück ist nicht mehr verschenkbar.")
    except service.SpeicherVoll:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Für das Foto ist beim Empfänger kein Platz mehr.")


@router.post("/anfragen/{leihvorgang_id}/ablehnen", status_code=status.HTTP_204_NO_CONTENT)
async def ablehnen(leihvorgang_id: str, nutzer_id: Nutzer) -> None:
    """Ablehnen. 404 = nicht deine Anfrage oder schon beantwortet."""
    try:
        await service.ablehnen(nutzer_id, leihvorgang_id)
    except service.NichtGefunden:
        raise NICHT_GEFUNDEN


@router.delete("/anfragen/{leihvorgang_id}", status_code=status.HTTP_204_NO_CONTENT)
async def zurueckziehen(leihvorgang_id: str, nutzer_id: Nutzer) -> None:
    """Eigene offene Anfrage zurückziehen. 404 = nicht deine oder schon beantwortet."""
    try:
        await service.zurueckziehen(nutzer_id, leihvorgang_id)
    except service.NichtGefunden:
        raise NICHT_GEFUNDEN
