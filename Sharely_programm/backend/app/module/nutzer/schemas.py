"""Pydantic-Modelle des Moduls nutzer: wie Daten in die API hinein- und herauskommen.

Typisch je Objekt: ein Modell zum Anlegen, eins zum Ändern, eins für die Antwort.
Die Felder richten sich nach dem Datenmodell in docs/datenmodell/.

Ein „Modell“ ist wie ein Formular-Vordruck: Es legt fest, welche Felder es gibt und welchen
Typ sie haben (str = Text, datetime = Zeitpunkt, „| None“ = darf leer sein). Pydantic prüft
jede Anfrage automatisch dagegen und lehnt falsche Eingaben mit Fehler 422 ab.
Field(max_length=…) begrenzt die Länge, damit niemand riesige Texte schicken kann.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class RegistrierenAnfrage(BaseModel):
    """Mockup „Desktop 2 · Registrierung“. Die Regeln (Format, Länge, Sonderzeichen)
    prüft service.py, damit die Fehlermeldungen auf Deutsch und verständlich sind."""

    email: str = Field(max_length=254)
    nutzername: str = Field(max_length=100)
    passwort: str = Field(max_length=200)


class AnmeldenAnfrage(BaseModel):
    """Mockup „Desktop 1 · Anmeldung“: mit Nutzername und Passwort."""

    nutzername: str = Field(max_length=100)
    passwort: str = Field(max_length=200)


class PasswortVergessenAnfrage(BaseModel):
    """Mockup „Desktop 3 · Passwort zurücksetzen anfordern“: nur die E-Mail-Adresse."""

    email: str = Field(max_length=254)


class PasswortZuruecksetzenAnfrage(BaseModel):
    """Mockup „Desktop 4 · Neues Passwort setzen“: Token aus dem Link und das neue Passwort."""

    token: str = Field(max_length=200)
    passwort: str = Field(max_length=200)


class NutzerTreffer(BaseModel):
    """Ein Treffer der Nutzersuche (Freunde finden). Bewusst nur ID und Nutzername:
    E-Mail, Profilbild und „Mitglied seit“ sieht ein Fremder nicht (Datenschutz)."""

    id: str
    nutzername: str


class ProfilAntwort(BaseModel):
    """Das eigene Profil (ERM: Nutzer). Passwort-Hash und Ist_Admin gibt die API nie heraus."""

    id: str
    nutzername: str | None = None
    email: str | None = None
    # „Mitglied seit“ im Profil (ERM: erstellt am)
    mitglied_seit: datetime | None = None
    # Adresse des Bildes oder None, wenn keins hochgeladen ist
    profilbild_url: str | None = None
