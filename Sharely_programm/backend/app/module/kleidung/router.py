"""HTTP-Endpunkte des Moduls kleidung.

Aufgabe: Kleidungsstücke anlegen (mit Foto), anzeigen, bearbeiten, löschen; Filter nach Kleidungsart, Suche, Favoriten.
Grundlage: User Story 1, 4, 5 und 8, Konzeption 1.3, Wireframes 5–8.

Hier nur Anfragen entgegennehmen, prüfen lassen (schemas.py) und an service.py
weitergeben. Keine Geschäftslogik und keine Datenbankzugriffe in dieser Datei.
(Aufbau wie im Restaurant und Bedeutung der Statuscodes: siehe oben in nutzer/router.py.)

Adressen in dieser Datei (alle mit /api/kleidung davor):
- POST   ""                 neues Kleidungsstück mit Foto anlegen
- PUT    "/reihenfolge"     eigene Reihenfolge im Schrank speichern (Drag & Drop)
- PUT    "/{id}"            Kleidungsstück bearbeiten
- PATCH  "/{id}/favorit"    nur das Herz (Favorit) umschalten
- DELETE "/{id}"            Kleidungsstück samt Foto löschen
- GET    ""                 alle eigenen Kleidungsstücke
- GET    "/eingabe"         was beim Anlegen je Kleidungsart gefragt wird
- POST   "/eingabe/grenzen" erlaubte Spanne der genauen Maße zur gewählten Größe
- POST   "/erkennen"       Kleidungsart aus einem Foto vorschlagen (Bilderkennung)
- GET    "/{id}"            ein Kleidungsstück
- GET    "/{id}/bild"       das Foto dazu
POST = anlegen, PUT = komplett ersetzen, PATCH = einen Teil ändern, GET = abrufen, DELETE = löschen.
„{id}“ ist ein Platzhalter für die Kennung des Kleidungsstücks.
"""

import asyncio
import json
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from bson import ObjectId
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.core import bildspeicher
from app.core.config import get_settings
from app.core.sicherheit import aktueller_nutzer
from app.module.kleidung import erkennung, service
from app.module.kleidung.schemas import (
    Farbe,
    Kleidungsart,
    KleidungsstueckAntwort,
    KleidungsstueckNeu,
    Material,
    Saison,
    StatusBeimAnlegen,
)

router = APIRouter(prefix="/kleidung", tags=["kleidung"])

# „Nutzer“ = nur für Angemeldete; liefert die ID des angemeldeten Nutzers (siehe core/sicherheit.py)
Nutzer = Annotated[str, Depends(aktueller_nutzer)]


@router.get("/eingabe")
def eingabe_je_kleidungsart() -> dict:
    """Was beim Anlegen je Kleidungsart gefragt wird (Größen-Schreibweisen, Eigenschaften mit
    Vorauswahl, gültige Bereiche, Maßfelder). Feste Listen, deshalb ohne Anmeldung.
    Steht vor „/{id}“, damit „eingabe“ nicht als Kennung gelesen wird."""
    return service.eingabe()


class GrenzenAnfrage(BaseModel):
    kleidungsart: Kleidungsart
    groesse: dict | None = None
    eigenschaften: dict = Field(default_factory=dict)


@router.post("/eingabe/grenzen")
def grenzen_der_masse(anfrage: GrenzenAnfrage) -> dict:
    """Erlaubte Spanne (ganze cm) je Messpunkt für „Genaue Maße“, passend zur gewählten Größe.
    Ohne oder mit unvollständiger Größe die Spanne aller Größen. Nur Rechnen, ohne Anmeldung."""
    return service.grenzen(anfrage.kleidungsart.value, anfrage.groesse, anfrage.eigenschaften)


@router.post("/erkennen")
async def kleidungsart_erkennen(
    nutzer_id: Nutzer, bild: Annotated[UploadFile, File(description="Foto, JPEG/PNG/WebP")]
) -> dict:
    """Bilderkennung (Issue #108): schlägt zum Foto die Kleidungsart vor. Speichert nichts und
    schickt das Foto nirgendwohin, das Modell läuft auf diesem Server (erkennung.py)."""
    daten = await bild.read(get_settings().max_bild_mb * 1024 * 1024 + 1)
    if len(daten) > get_settings().max_bild_mb * 1024 * 1024:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Das Bild ist zu groß. Erlaubt sind höchstens {get_settings().max_bild_mb} MB.",
        )
    try:
        service.bild_format(daten)
        # to_thread: Das Rechnen blockiert so nicht das ganze Backend
        return await asyncio.to_thread(erkennung.vorschlagen, daten)
    except (service.BildUngueltig, erkennung.BildUnlesbar):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Die Datei ist kein unterstütztes Bild. Erlaubt sind JPEG, PNG und WebP.",
        )


def angaben_aus_formular(
    kleidungsart: Annotated[Kleidungsart, Form()],
    name: Annotated[str | None, Form()] = None,
    favorit: Annotated[bool, Form()] = False,
    privat: Annotated[bool, Form()] = False,
    farbe: Annotated[Farbe | None, Form()] = None,
    # Als Liste angenommen, damit zwei mitgeschickte Materialien auffallen (422) statt still
    # das letzte zu nehmen; erlaubt ist höchstens eins (Prüfung im Schema)
    material: Annotated[list[Material] | None, Form()] = None,
    saison: Annotated[list[Saison] | None, Form()] = None,
    preis: Annotated[float | None, Form(description="in Euro")] = None,
    kaufdatum: Annotated[date | None, Form()] = None,
    status_: Annotated[
        StatusBeimAnlegen, Form(alias="status", description="im_schrank (Eigenes), geliehen oder wunsch")
    ] = StatusBeimAnlegen.im_schrank,
    kategorie_ids: Annotated[list[str] | None, Form()] = None,
    masse: Annotated[
        str | None, Form(description='JSON-Liste, z. B. [{"messpunkt": "waist-circ", "wert_cm": 80}]')
    ] = None,
    groesse: Annotated[
        str | None, Form(description='JSON, z. B. {"abteilung": "damen", "system": "buchstabe", "wert": "M"}')
    ] = None,
    eigenschaften: Annotated[
        str | None, Form(description='JSON, z. B. {"schnitt": "gerade", "aermel": "lang"}')
    ] = None,
) -> KleidungsstueckNeu:
    """Formularfelder → KleidungsstueckNeu. Nötig, weil FastAPI ein
    Formular-Modell nicht zusammen mit einer Datei annimmt. Regelverstöße aus
    dem Modell (z. B. Kaufdatum in der Zukunft) werden zu einer 422-Antwort.

    Hintergrund: Weil ein Foto dabei ist, schickt der Browser die Angaben als Formular
    (wie beim Absenden eines Formulars auf einer Website), nicht als JSON. Diese Funktion
    sammelt die einzelnen Formularfelder ein und baut daraus ein geprüftes Kleidungsstück-Modell."""
    # Maße, Größe und Eigenschaften kommen als Text im JSON-Format; json.loads macht daraus Python-Werte
    def aus_json(feld: str, text: str | None, leer, meldung: str):
        try:
            return json.loads(text) if text else leer
        except json.JSONDecodeError:
            raise RequestValidationError([{"type": "json_invalid", "loc": ("body", feld), "msg": meldung, "input": text}])

    masse_liste = aus_json("masse", masse, [], "Maße müssen eine JSON-Liste sein.")
    groesse_daten = aus_json("groesse", groesse, None, "Die Größe muss JSON sein.")
    eigenschaften_daten = aus_json("eigenschaften", eigenschaften, {}, "Die Eigenschaften müssen JSON sein.")
    try:
        return KleidungsstueckNeu(
            kleidungsart=kleidungsart, name=name, favorit=favorit, privat=privat,
            farbe=farbe, material=material, saison=saison or [], preis=preis,
            kaufdatum=kaufdatum, status=status_, kategorie_ids=kategorie_ids or [],
            masse=masse_liste, groesse=groesse_daten, eigenschaften=eigenschaften_daten,
        )
    except ValidationError as fehler:
        raise RequestValidationError(fehler.errors(include_url=False, include_context=False))


@router.post("", status_code=status.HTTP_201_CREATED)
async def kleidungsstueck_digitalisieren(
    nutzer_id: Nutzer,
    bild: Annotated[UploadFile, File(description="Foto, JPEG/PNG/WebP")],
    angaben: Annotated[KleidungsstueckNeu, Depends(angaben_aus_formular)],
) -> KleidungsstueckAntwort:
    """User Story 8: Foto hochladen und als Kleidungsstück anlegen.

    Pflicht sind nur `bild` und `kleidungsart`. Mehrfachauswahl (`saison`,
    `kategorie_ids`) wird als wiederholtes Feld geschickt:
    `saison=herbst&saison=winter`. `masse`, `groesse` und `eigenschaften` kommen als JSON-Text
    (Werte je Kleidungsart: docs/datenmodell/MASSEINGABE.md).
    """
    # Ein Byte mehr als erlaubt lesen, damit der Service "zu groß" erkennt,
    # ohne beliebig große Dateien in den Speicher zu holen.
    daten = await bild.read(get_settings().max_bild_mb * 1024 * 1024 + 1)
    try:
        return await service.digitalisieren(nutzer_id, angaben, daten)
    except service.BildZuGross:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Das Bild ist zu groß. Erlaubt sind höchstens {get_settings().max_bild_mb} MB.",
        )
    except service.SpeicherVoll:
        raise HTTPException(
            status.HTTP_507_INSUFFICIENT_STORAGE,
            f"Dein Speicher für Bilder ist voll (höchstens {service.speichergrenze_text()})."
        )
    except service.BildUngueltig:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Die Datei ist kein unterstütztes Bild. Erlaubt sind JPEG, PNG und WebP.",
        )


class ReihenfolgeAnfrage(BaseModel):
    """Was der Browser nach dem Verschieben schickt: alle Teile in der neuen Reihenfolge."""
    ids: list[str] = Field(max_length=5000)

    @field_validator("ids")
    @classmethod
    def nur_gueltige_ids(cls, ids: list[str]) -> list[str]:
        for k in ids:
            if not ObjectId.is_valid(k):
                raise ValueError(f"Ungültige ID: {k}")
        return ids


@router.put("/reihenfolge", status_code=status.HTTP_204_NO_CONTENT)
async def reihenfolge_setzen(anfrage: ReihenfolgeAnfrage, nutzer_id: Nutzer) -> None:
    """Eigene Reihenfolge im Schrank speichern (Drag & Drop). Steht vor PUT "/{id}",
    sonst hielte FastAPI „reihenfolge“ für die ID eines Kleidungsstücks."""
    await service.reihenfolge_setzen(anfrage.ids, nutzer_id)


@router.put("/{kleidungsstueck_id}")
async def kleidungsstueck_aendern(
    kleidungsstueck_id: str,
    nutzer_id: Nutzer,
    angaben: Annotated[KleidungsstueckNeu, Depends(angaben_aus_formular)],
    bild: Annotated[UploadFile | None, File(description="Neues Foto (freiwillig), JPEG/PNG/WebP")] = None,
) -> KleidungsstueckAntwort:
    """Kleidungsstück bearbeiten. Dieselben Felder wie beim Anlegen; alle
    Angaben werden ersetzt (fehlende Felder sind danach leer bzw. false).
    `bild` ist freiwillig und ersetzt das alte Foto. Bei verliehenen Teilen
    bleibt der Status unverändert."""
    daten = await bild.read(get_settings().max_bild_mb * 1024 * 1024 + 1) if bild else None
    try:
        return await service.aendern(kleidungsstueck_id, nutzer_id, angaben, daten)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kleidungsstück nicht gefunden.")
    except service.BildZuGross:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Das Bild ist zu groß. Erlaubt sind höchstens {get_settings().max_bild_mb} MB.",
        )
    except service.SpeicherVoll:
        raise HTTPException(
            status.HTTP_507_INSUFFICIENT_STORAGE,
            f"Dein Speicher für Bilder ist voll (höchstens {service.speichergrenze_text()}).",
        )
    except service.BildUngueltig:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Die Datei ist kein unterstütztes Bild. Erlaubt sind JPEG, PNG und WebP.",
        )


class FavoritAnfrage(BaseModel):
    """Was der Browser beim Herz schickt: nur {"favorit": true} oder {"favorit": false}."""
    favorit: bool


@router.patch("/{kleidungsstueck_id}/favorit")
async def favorit_setzen(
    kleidungsstueck_id: str, anfrage: FavoritAnfrage, nutzer_id: Nutzer
) -> KleidungsstueckAntwort:
    """Herz in der Schrank-Übersicht: nur `favorit` setzen (JSON `{"favorit": true}`), alles andere bleibt."""
    try:
        return await service.favorit_setzen(kleidungsstueck_id, nutzer_id, anfrage.favorit)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kleidungsstück nicht gefunden.")


@router.delete("/{kleidungsstueck_id}", status_code=status.HTTP_204_NO_CONTENT)
async def kleidungsstueck_loeschen(kleidungsstueck_id: str, nutzer_id: Nutzer) -> None:
    """Kleidungsstück samt Foto löschen. Antwort 204 = gelöscht (ohne Inhalt),
    404 = gibt es nicht bzw. gehört jemand anderem, 409 = gerade verliehen, erst zurückgeben."""
    try:
        await service.loeschen(kleidungsstueck_id, nutzer_id)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kleidungsstück nicht gefunden.")
    except service.GeradeVerliehen:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Das Teil ist gerade verliehen. Du kannst es löschen, sobald es zurück ist.",
        )


@router.get("")
async def kleidungsstuecke_auflisten(nutzer_id: Nutzer) -> list[KleidungsstueckAntwort]:
    """Alle eigenen Kleidungsstücke in Schrank-Reihenfolge: selbst sortierte nach ihrem Platz,
    neue (noch ohne Platz) vorn, neueste zuerst."""
    return await service.alle(nutzer_id)


@router.get("/{kleidungsstueck_id}")
async def kleidungsstueck_anzeigen(kleidungsstueck_id: str, nutzer_id: Nutzer) -> KleidungsstueckAntwort:
    """Ein Kleidungsstück (für die Detailansicht). 404, wenn es nicht existiert oder jemand anderem gehört."""
    try:
        return await service.eins(kleidungsstueck_id, nutzer_id)
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kleidungsstück nicht gefunden.")


@router.get("/{kleidungsstueck_id}/bild", response_class=Response)
async def kleidungsstueck_bild(kleidungsstueck_id: str, nutzer_id: Nutzer, v: str | None = None):
    """Bild nur für den Besitzer (kein öffentlicher Bildspeicher, Datenschutz)."""
    try:
        daten, medientyp, schluessel = await service.bild(kleidungsstueck_id, nutzer_id)
        # Mit passendem ?v= darf der Browser das Bild lange behalten, sonst gar nicht
        # (Regeln in bildspeicher.cache_anweisung)
        return Response(daten, media_type=medientyp,
                        headers={"Cache-Control": bildspeicher.cache_anweisung(schluessel, v)})
    except service.NichtGefunden:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bild nicht gefunden.")
