"""Pydantic-Modelle des Moduls freunde: wie Daten in die API hinein- und herauskommen.

Die Felder richten sich nach dem ERM (docs/datenmodell/ERM-SHARELY.md, Entität Freundschaft):
ein Datensatz je Paar mit Anfragendem, Angefragtem, Status und „beantwortet am“ („Freunde seit“).
"""

from datetime import datetime

from pydantic import BaseModel


class AnfrageNeu(BaseModel):
    """Was der Browser beim Klick auf „Anfrage senden“ schickt: die ID aus der Nutzersuche."""

    nutzer_id: str


class Person(BaseModel):
    """Der andere Nutzer einer Freundschaft oder Anfrage; wie bei der Suche nur ID und Nutzername."""

    id: str
    nutzername: str


class FreundschaftAntwort(BaseModel):
    """Eine Freundschaft oder Anfrage aus Sicht des angemeldeten Nutzers."""

    id: str
    person: Person
    # angefragt, angenommen oder abgelehnt (blockiert kommt später)
    status: str
    # True: der angemeldete Nutzer hat die Anfrage gestellt
    selbst_angefragt: bool
    angefragt_am: datetime
    # bei „angenommen“: Freunde seit
    beantwortet_am: datetime | None = None


class FreundeUebersicht(BaseModel):
    """Alles für die Seite „Meine Freunde“ in einer Antwort."""

    freunde: list[FreundschaftAntwort]
    # Anfragen an mich, die ich annehmen oder ablehnen kann
    erhalten: list[FreundschaftAntwort]
    # meine Anfragen, auf die noch keine Antwort kam
    gesendet: list[FreundschaftAntwort]
