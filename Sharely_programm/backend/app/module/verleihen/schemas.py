"""Pydantic-Modelle des Moduls verleihen: wie Daten in die API hinein- und herauskommen.

Die Felder richten sich nach Manuels ERM (Entität Leihvorgang, Entscheidungen 4 und 8, Regeln 5 und 6)
und der Prüfregel der Collection `leihvorgaenge` in app/core/datenbank_struktur.py.
Seit 22.12.2026 (Wunsch Katha) gibt es Verschenken; Leihen kommt später.
"""

from datetime import datetime
from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, Field, field_validator

from app.module.freunde.schemas import Person


class AnfrageNeu(BaseModel):
    """Was der Browser schickt.

    - Eigenes Teil verschenken („Verschenken“): `empfaenger_id` = der Freund, der es bekommen soll.
    - Teil eines Freundes wünschen („Geschenkt bekommen“): ohne `empfaenger_id`, man selbst ist der Empfänger.
    """

    kleidungsstueck_id: str
    typ: Literal["leihen", "verschenken"] = "verschenken"
    empfaenger_id: str | None = None
    notiz: str | None = Field(None, max_length=500)

    @field_validator("kleidungsstueck_id", "empfaenger_id")
    @classmethod
    def id_pruefen(cls, wert):
        if wert is not None and not ObjectId.is_valid(wert):
            raise ValueError("Ungültige ID.")
        return wert

    @field_validator("notiz", mode="before")
    @classmethod
    def notiz_kuerzen(cls, wert):
        """Leerzeichen weg; leere Notiz = keine Notiz."""
        if isinstance(wert, str):
            wert = wert.strip()
            return wert or None
        return wert


class LeihTeil(BaseModel):
    """Das Teil, um das es geht: nur was beide Seiten sehen dürfen."""

    id: str
    name: str | None = None
    kleidungsart: str
    bild_url: str


class LeihvorgangAntwort(BaseModel):
    """Ein Vorgang aus Sicht des angemeldeten Nutzers."""

    id: str
    typ: str
    status: str
    # „besitzer“ = der Besitzer bietet an, „empfaenger“ = der Freund hat angefragt
    angefragt_von: str
    # Hat der angemeldete Nutzer selbst angefragt/angeboten? (sonst muss er antworten)
    selbst_angefragt: bool
    besitzer: Person
    empfaenger: Person
    teil: LeihTeil
    notiz: str | None = None
    angefragt_am: datetime
    beantwortet_am: datetime | None = None


class AnfragenUebersicht(BaseModel):
    """Offene Anfragen: `erhalten` = du musst antworten, `gesendet` = du wartest auf die Antwort."""

    erhalten: list[LeihvorgangAntwort]
    gesendet: list[LeihvorgangAntwort]
