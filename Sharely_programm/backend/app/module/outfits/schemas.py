"""Pydantic-Modelle des Moduls outfits: wie Daten in die API hinein- und herauskommen.

Typisch je Objekt: ein Modell zum Anlegen, eins für die Antwort. Die Felder richten sich
nach Manuels ERM vom 20.10.2026 (docs/datenmodell/ERM-SHARELY.md) und der Prüfregel der
Collection `outfits` in app/core/datenbank_struktur.py.

Einfach erklärt: Ein Modell ist ein Formular-Vordruck mit festen Feldern und Typen. Pydantic
prüft jede Anfrage dagegen und lehnt falsche Werte ab (Fehler 422).
"""

from datetime import datetime

from bson import ObjectId
from pydantic import BaseModel, Field, field_validator

from app.module.freunde.schemas import FreundTeil, Person

# So viele Teile braucht ein Outfit mindestens (wie im Frontend: „mindestens zwei Kleidungsstücke“)
MINDESTENS_TEILE = 2


class OutfitNeu(BaseModel):
    """Was der Browser beim Speichern eines neuen Outfits schickt (JSON).

    `teile` sind die IDs der ausgewählten Kleidungsstücke in der gewählten Reihenfolge: eigene
    und (seit 22.12.2026) geteilte Teile von Freunden. Ob der Nutzer sie sehen darf, prüft service.py."""

    name: str = Field(min_length=1, max_length=100)
    teile: list[str]
    favorit: bool = False
    # privat: nur der Nutzer selbst sieht das Outfit; sonst auch seine Freunde (ERM 20.10.2026)
    privat: bool = False
    # Vorbereitet, noch ohne eigene Logik: Kategorien kommen mit eigenem Modul (wie bei kleidung)
    kategorie_ids: list[str] = []

    @field_validator("name", mode="before")
    @classmethod
    def leerzeichen_weg(cls, wert):
        """„  Winterspaziergang “ → „Winterspaziergang“; nur Leerzeichen zählt als leer."""
        return wert.strip() if isinstance(wert, str) else wert

    @field_validator("teile")
    @classmethod
    def teile_pruefen(cls, wert):
        # Doppelte entfernen, Reihenfolge behalten (dict.fromkeys merkt sich die Reihenfolge)
        wert = list(dict.fromkeys(wert))
        for teil_id in wert:
            if not ObjectId.is_valid(teil_id):
                raise ValueError(f"Ungültige Kleidungsstück-ID: {teil_id}")
        if len(wert) < MINDESTENS_TEILE:
            raise ValueError(f"Ein Outfit braucht mindestens {MINDESTENS_TEILE} Kleidungsstücke.")
        return wert

    @field_validator("kategorie_ids")
    @classmethod
    def kategorie_ids_pruefen(cls, wert):
        wert = list(dict.fromkeys(wert))
        for kategorie_id in wert:
            if not ObjectId.is_valid(kategorie_id):
                raise ValueError(f"Ungültige Kategorie-ID: {kategorie_id}")
        return wert


class OutfitTeil(BaseModel):
    """Ein Teil im Outfit: Verweis aufs Kleidungsstück und seine Stelle in der Reihenfolge.
    Eigene Teile: Bild, Name und Kleidungsart holt das Frontend über GET /api/kleidung.
    Teile eines Freundes (seit 22.12.2026): `freund` = Besitzer, `teil` = das Teil, wie es im
    Kleiderschrank des Freundes erscheint (mit bild_url). Bei eigenen Teilen sind beide leer."""

    kleidungsstueck_id: str
    position: int
    freund: Person | None = None
    teil: FreundTeil | None = None


class OutfitAntwort(BaseModel):
    """Ein Outfit, wie es die API zurückgibt."""

    id: str
    name: str
    favorit: bool = False
    privat: bool = False
    kategorie_ids: list[str] = []
    # Nur die Teile, die der Nutzer gerade sehen darf
    teile: list[OutfitTeil]
    # Teile von Freunden, die gerade verborgen sind (privat gestellt, nicht mehr im Schrank oder
    # keine Freunde mehr). Sie bleiben gespeichert und kommen zurück, wenn sie wieder sichtbar sind.
    verborgen: int = 0
    erstellt_am: datetime
    geaendert_am: datetime | None = None
