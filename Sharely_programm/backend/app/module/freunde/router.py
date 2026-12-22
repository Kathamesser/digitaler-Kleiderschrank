"""HTTP-Endpunkte des Moduls freunde.

Aufgabe: Freunde finden (Suche liegt in nutzer: GET /api/nutzer/suche), Anfragen senden,
annehmen und ablehnen, Freundesliste (umgesetzt 22.12.2026, Wunsch Katha, nach Manuels ERM).
Freund entfernen und Kleiderschrank von Freunden einsehen ebenfalls 22.12.2026. Später: Blockieren.
Grundlage: User Story 2, Konzeption 1.4, Wireframes 17 und 19.

Hier nur Anfragen entgegennehmen, prüfen lassen (schemas.py) und an service.py
weitergeben. Keine Geschäftslogik und keine Datenbankzugriffe in dieser Datei.
(Aufbau wie im Restaurant und Bedeutung der Statuscodes: siehe oben in nutzer/router.py.)

Adressen in dieser Datei (alle mit /api/freunde davor):
- GET  ""                          Freunde, erhaltene und gesendete Anfragen
- POST "/anfragen"                 Anfrage senden, JSON {"nutzer_id": "…"}
- POST "/anfragen/{id}/annehmen"   erhaltene Anfrage annehmen
- POST "/anfragen/{id}/ablehnen"   erhaltene Anfrage ablehnen
- DELETE "/{freund_id}"            Freund entfernen (Freundschaft endet für beide)
- GET  "/{freund_id}/kleidung"     Kleiderschrank eines Freundes (nur geteilte Teile, privat = false)
- GET  "/{freund_id}/kleidung/{teil_id}/bild"   Foto eines geteilten Teils
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.sicherheit import aktueller_nutzer
from app.module.freunde import service
from app.module.freunde.schemas import AnfrageNeu, FreundeUebersicht, FreundSchrank, FreundschaftAntwort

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


@router.delete("/{freund_id}", status_code=status.HTTP_204_NO_CONTENT)
async def freund_entfernen(freund_id: str, nutzer_id: Nutzer) -> None:
    """Freund entfernen: Die Freundschaft endet für beide, keiner sieht mehr den Schrank des anderen.
    Später darf wieder angefragt werden. 404, wenn ihr nicht befreundet seid."""
    try:
        await service.entfernen(nutzer_id, freund_id)
    except service.KeinFreund:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ihr seid nicht befreundet.")


@router.get("/{freund_id}/kleidung")
async def schrank_eines_freundes(freund_id: str, nutzer_id: Nutzer) -> FreundSchrank:
    """Kleiderschrank eines Freundes: nur Teile mit privat = false, die im Schrank liegen oder verliehen sind.
    404, wenn ihr (noch) nicht befreundet seid (bewusst nicht unterscheidbar von „gibt es nicht“)."""
    try:
        return await service.schrank(nutzer_id, freund_id)
    except service.KeinFreund:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Diesen Kleiderschrank kannst du nicht ansehen.")


@router.get("/{freund_id}/kleidung/{teil_id}/bild", response_class=Response)
async def bild_eines_freundes(freund_id: str, teil_id: str, nutzer_id: Nutzer):
    """Foto eines geteilten Teils. „no-store“: Der Browser behält es nicht, jeder Abruf wird neu
    geprüft. Stellt der Freund das Teil auf privat oder endet die Freundschaft, ist das Bild sofort weg."""
    try:
        daten, medientyp = await service.bild(nutzer_id, freund_id, teil_id)
    except (service.KeinFreund, service.TeilNichtGefunden):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bild nicht gefunden.")
    return Response(daten, media_type=medientyp, headers={"Cache-Control": "no-store"})
