"""Geschäftslogik des Moduls nutzer (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?"),
Obergrenzen und Berechnungen. Datenbankzugriffe laufen über repository.py.

In diesem Modul: Registrieren (mit Prüfung von E-Mail, Nutzername und Passwort), Anmelden,
Passwort zurücksetzen per Link aus einer Mail und das Profilbild (hochladen, ersetzen, löschen, anzeigen).
"""

import asyncio
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from email_validator import EmailNotValidError, EmailUndeliverableError, validate_email
from pymongo.errors import DuplicateKeyError

from app.core import bildspeicher
from app.core.config import get_settings
from app.core.mail import Nachricht
from app.core.sicherheit import alle_sitzungen_beenden, passwort_hashen, passwort_pruefen, token_hash
# Bildprüfung wie beim Kleidungsstück, über dessen service.py (Regel in backend/README.md)
from app.module.kleidung.service import (
    BildUngueltig,
    BildZuGross,
    SpeicherVoll,
    bild_format,
    metadaten_entfernen,
    platz_pruefen,
    speichergrenze_text,
)
from app.module.nutzer import repository
from app.module.nutzer.schemas import NutzerTreffer, ProfilAntwort, RegistrierenAnfrage


# Eigene Fehlerarten („Exceptions“). Die Küche meldet damit, WAS schiefging; der Kellner
# (router.py) macht daraus die passende Antwort an den Browser.
class NichtGefunden(Exception):
    """Der Nutzer hat kein Profilbild."""


class EingabeUngueltig(Exception):
    """Registrierung mit falschem Format; die Nachricht wird so angezeigt."""


class SchonVergeben(Exception):
    """E-Mail oder Nutzername gehört schon zu einem Konto; die Nachricht wird so angezeigt."""


class AnmeldungFalsch(Exception):
    """Nutzername oder Passwort stimmt nicht."""


class LinkUngueltig(Exception):
    """Link „Passwort zurücksetzen“ unbekannt, schon benutzt oder abgelaufen."""


# Muster („reguläre Ausdrücke“) beschreiben, wie ein gültiger Wert aussehen muss.
# Buchstaben, Ziffern, Punkt, Unterstrich, Bindestrich (z. B. „kleiderliebe“, „paul.m“), 3 bis 30 Zeichen
NUTZERNAME_MUSTER = re.compile(r"[A-Za-z0-9._-]{3,30}")
# Wie im Formular: mindestens 8 Zeichen und ein Sonderzeichen
PASSWORT_MIN = 8
# So lange höchstens auf die Antwort zur Domain warten (Sekunden), siehe email_pruefen
EMAIL_DNS_WARTEZEIT = 5
# Höchstens ein Link „Passwort zurücksetzen“ pro Konto in dieser Zeit (gegen Mail-Fluten;
# Brevo verschickt kostenlos 300 Mails am Tag)
RESET_SPERRE = timedelta(minutes=1)


def _antwort(nutzer_id: str, nutzer: dict | None) -> ProfilAntwort:
    """Aus dem Datenbank-Eintrag die Antwort für den Browser bauen (ohne Passwort-Hash!)."""
    nutzer = nutzer or {}
    pfad = nutzer.get("profilbild_pfad")
    # ?v=… ändert sich mit jedem neuen Bild, damit der Browser nicht das alte aus dem Speicher zeigt
    url = f"/api/nutzer/ich/profilbild?v={bildspeicher.version(pfad)}" if pfad else None
    return ProfilAntwort(
        id=nutzer_id,
        nutzername=nutzer.get("nutzername"),
        email=nutzer.get("email"),
        mitglied_seit=nutzer.get("erstellt_am"),
        profilbild_url=url,
    )


async def email_pruefen(email: str) -> str:
    """Ist das eine richtige E-Mail-Adresse? Liefert sie bereinigt und kleingeschrieben (Issue #17).

    Zwei Stufen, beide mit dem Paket email-validator:
    1. Schreibweise nach den Regeln für E-Mail-Adressen (z. B. kein Leerzeichen, genau ein @,
       gültiger Domainname wie „gmx.de“; Namen wie „localhost“ oder „.test“ gehen nicht).
    2. Gibt es die Domain hinter dem @ wirklich und nimmt sie Mails an? Dazu wird im DNS (dem
       „Telefonbuch“ des Internets) nach ihrem Mail-Server (MX-Eintrag) gefragt. So fallen
       Tippfehler wie „name@gmial.con“ auf, ohne dass wir eine Mail schicken müssen.
    Ob es das Postfach selbst gibt, kann nur eine Bestätigungs-Mail zeigen (laut Issue #17 später).
    Antwortet das DNS nicht rechtzeitig, lassen wir die Adresse durch: Ein Netzproblem soll
    niemanden am Registrieren hindern.
    """
    try:
        # validate_email wartet auf das DNS; to_thread, damit das Backend so lange weiterarbeiten kann
        ergebnis = await asyncio.to_thread(
            validate_email,
            email.strip(),
            check_deliverability=get_settings().email_domain_pruefen,
            timeout=EMAIL_DNS_WARTEZEIT,
        )
    except EmailUndeliverableError:
        raise EingabeUngueltig(
            "An diese E-Mail-Adresse kann man keine Mails schicken. Bitte prüfe den Teil nach dem @."
        )
    except EmailNotValidError:
        raise EingabeUngueltig("Bitte eine gültige E-Mail-Adresse eingeben.")
    return ergebnis.normalized.lower()


def passwort_regeln_pruefen(passwort: str) -> None:
    """Mindestens 8 Zeichen und ein Sonderzeichen (beim Registrieren und beim Zurücksetzen)."""
    # isalnum() = „besteht nur aus Buchstaben und Ziffern“, also ohne Sonderzeichen
    if len(passwort) < PASSWORT_MIN or passwort.isalnum():
        raise EingabeUngueltig("Das Passwort braucht mindestens 8 Zeichen und ein Sonderzeichen.")


async def registrieren(anfrage: RegistrierenAnfrage) -> str:
    """Konto anlegen und seine ID liefern. Die E-Mail wird kleingeschrieben gespeichert.
    Bestehende Konten (z. B. die Test-Konten Maxmustermann und Lisamusterfrau) prüft das nicht
    nachträglich: Die E-Mail-Prüfung gilt nur beim Anlegen."""
    nutzername = anfrage.nutzername.strip()
    if not NUTZERNAME_MUSTER.fullmatch(nutzername):
        raise EingabeUngueltig(
            "Der Nutzername braucht 3 bis 30 Zeichen: Buchstaben, Ziffern, Punkt, Unterstrich oder Bindestrich."
        )
    passwort_regeln_pruefen(anfrage.passwort)
    # Zuletzt, weil sie (wegen der Nachfrage im DNS) am längsten dauert
    email = await email_pruefen(anfrage.email)
    if await repository.finden_per_email(email):
        raise SchonVergeben("Zu dieser E-Mail-Adresse gibt es schon ein Konto.")
    if await repository.finden_per_nutzername(nutzername):
        raise SchonVergeben("Dieser Nutzername ist schon vergeben.")
    jetzt = datetime.now(timezone.utc)
    # Neuen Nutzer speichern. Statt des Passworts nur sein Hash (siehe core/sicherheit.py).
    try:
        return await repository.anlegen({
            "nutzername": nutzername,
            "email": email,
            "passwort_hash": passwort_hashen(anfrage.passwort),
            "profilbild_pfad": None,
            "ist_admin": False,
            "ausgeblendete_kategorie_ids": [],
            "erstellt_am": jetzt,
            "geaendert_am": jetzt,
        })
    except DuplicateKeyError:
        # Zwei Registrierungen gleichzeitig mit denselben Daten: der eindeutige Index greift
        raise SchonVergeben("E-Mail-Adresse oder Nutzername ist schon vergeben.")


async def anmelden(nutzername: str, passwort: str) -> str:
    """Prüft Nutzername und Passwort und liefert die Nutzer-ID. Bewusst eine Meldung
    für beide Fälle, damit niemand ausprobieren kann, welche Nutzernamen es gibt."""
    nutzer = await repository.finden_per_nutzername(nutzername.strip())
    if not passwort_pruefen(passwort, (nutzer or {}).get("passwort_hash")):
        raise AnmeldungFalsch()
    return str(nutzer["_id"])


# Nutzersuche (Freunde finden, 22.12.2026): ab 2 Zeichen, höchstens 10 Treffer. Die Grenzen machen es
# mühsam, alle Nutzernamen auf einmal auszulesen (Datenschutz), und halten die Liste übersichtlich.
SUCHE_MIN_ZEICHEN = 2
SUCHE_MAX_TREFFER = 10


async def suchen(wort: str, nutzer_id: str) -> list[NutzerTreffer]:
    """Andere Nutzer, deren Nutzername mit dem Suchwort beginnt. Zu kurz → leere Liste."""
    wort = wort.strip()
    if len(wort) < SUCHE_MIN_ZEICHEN:
        return []
    return [NutzerTreffer(**n) for n in await repository.suchen(wort[:30], nutzer_id, SUCHE_MAX_TREFFER)]


async def nutzernamen(nutzer_ids: list[str]) -> dict[str, str]:
    """Für andere Module (z. B. freunde): Nutzernamen zu IDs, {id: nutzername}. Gelöschte/unbekannte fehlen."""
    if not nutzer_ids:
        return {}
    return await repository.nutzernamen(list(dict.fromkeys(nutzer_ids)))


async def profil(nutzer_id: str) -> ProfilAntwort:
    """Das Profil eines Nutzers aus der Datenbank holen und als Antwort aufbereiten."""
    return _antwort(nutzer_id, await repository.finden(nutzer_id))


async def profilbild_speichern(nutzer_id: str, bild: bytes) -> ProfilAntwort:
    """Neues Profilbild prüfen und ablegen, das alte löschen (Datenschutz: keine Altbilder)."""
    if len(bild) > get_settings().max_bild_mb * 1024 * 1024:
        raise BildZuGross()
    endung = bild_format(bild)  # prüft, ob es wirklich ein Bild ist, und liefert z. B. "jpg"
    bild = metadaten_entfernen(bild, endung)  # z. B. GPS-Ort des Fotos, siehe app/core/bilder.py

    # Gibt es schon ein Profilbild? Dann wird dessen Platz gleich frei und zählt nicht zum Speicherlimit.
    alt = (await repository.finden(nutzer_id) or {}).get("profilbild_pfad")
    frei_wird = 0
    if alt:
        try:
            frei_wird = len(await bildspeicher.laden(alt))
        except bildspeicher.BildFehlt:
            pass
    await platz_pruefen(nutzer_id, len(bild), frei_wird)
    # Dateiname wird nie vom Nutzer übernommen, sondern zufällig erzeugt.
    bild_pfad = f"{nutzer_id}/profilbild_{uuid.uuid4().hex}.{endung}"
    await bildspeicher.speichern(bild_pfad, bild)
    try:
        await repository.profilbild_setzen(nutzer_id, bild_pfad, datetime.now(timezone.utc))
    except Exception:
        await bildspeicher.loeschen(bild_pfad)  # kein verwaistes Bild ohne Eintrag
        raise
    if alt:
        await bildspeicher.loeschen(alt)
    return await profil(nutzer_id)


async def profilbild_entfernen(nutzer_id: str) -> ProfilAntwort:
    """Profilbild löschen: erst den Verweis im Nutzer-Eintrag entfernen, dann die Bilddatei."""
    alt =(await repository.finden(nutzer_id) or {}).get("profilbild_pfad")
    if alt:
        await repository.profilbild_setzen(nutzer_id, None, datetime.now(timezone.utc))
        await bildspeicher.loeschen(alt)
    return await profil(nutzer_id)


async def profilbild(nutzer_id: str) -> tuple[bytes, str, str]:
    """Bildinhalt, Medientyp und Bildschlüssel des eigenen Profilbilds."""
    pfad = (await repository.finden(nutzer_id) or {}).get("profilbild_pfad")
    if not pfad:
        raise NichtGefunden()
    try:
        return await bildspeicher.laden(pfad), bildspeicher.medientyp(pfad), pfad
    except bildspeicher.BildFehlt:
        raise NichtGefunden()


# ---------- Passwort zurücksetzen (User Story 7, Issue #7, ERM-Entscheidung 13) ----------
# Ablauf: 1. „Passwort vergessen?“ → E-Mail eingeben → passwort_vergessen() legt einen Link an
# (Zufalls-Token, gespeichert nur als Hash) und baut die Mail. 2. Klick auf den Link öffnet
# passwort-neu.html?token=… → passwort_zuruecksetzen() prüft das Token, setzt das neue
# Passwort und meldet den Nutzer überall ab. Der Link gilt passwort_reset_minuten lang und nur einmal.


def _reset_link(token: str) -> str:
    """Adresse der Seite „Neues Passwort“ mit dem Token. Die Grundadresse kommt aus den
    Einstellungen und nicht aus der Anfrage, damit niemand Links auf eine fremde Seite
    in unsere Mails schmuggeln kann („Host-Header-Angriff“)."""
    basis = get_settings().oeffentliche_url.rstrip("/")
    return f"{basis}/frontend/templates/passwort-neu.html?token={token}"


async def passwort_vergessen(email: str) -> Nachricht | None:
    """Link anlegen und die fertige Mail liefern; None, wenn es kein Konto gibt oder gerade
    erst ein Link verschickt wurde. Der Browser bekommt in jedem Fall dieselbe Antwort
    (router.py), damit niemand herausfinden kann, welche Adressen registriert sind."""
    nutzer = await repository.finden_per_email(email.strip().lower())
    if not nutzer:
        return None
    jetzt = datetime.now(timezone.utc)
    if await repository.reset_kuerzlich(nutzer["_id"], jetzt - RESET_SPERRE):
        return None
    minuten = get_settings().passwort_reset_minuten
    token = secrets.token_urlsafe(32)  # lange, nicht erratbare Zufallszeichenkette
    await repository.resets_verwerfen(nutzer["_id"])  # ältere Links gelten nicht mehr
    await repository.reset_anlegen({
        "nutzer_id": nutzer["_id"],
        "token_hash": token_hash(token),  # in der Datenbank nur der Hash, das Token steht nur in der Mail
        "erstellt_am": jetzt,
        "laeuft_ab_am": jetzt + timedelta(minutes=minuten),
        "eingeloest_am": None,
    })
    return Nachricht(
        an=nutzer["email"],
        betreff="Sharely – Passwort zurücksetzen",
        text=(
            f"Hallo {nutzer.get('nutzername') or ''},\n\n"
            "jemand (hoffentlich du) möchte das Passwort für dein Sharely-Konto zurücksetzen.\n"
            f"Über diesen Link vergibst du ein neues. Er gilt {minuten} Minuten und nur einmal:\n\n"
            f"{_reset_link(token)}\n\n"
            "Warst du das nicht? Dann ignoriere diese Mail einfach, dein Passwort bleibt, wie es ist.\n\n"
            "Dein Sharely-Team"
        ),
    )


async def passwort_zuruecksetzen(token: str, passwort: str) -> None:
    """Neues Passwort über den Link setzen. Danach ist der Link verbraucht und der Nutzer
    auf allen Geräten abgemeldet; er meldet sich mit dem neuen Passwort an."""
    passwort_regeln_pruefen(passwort)  # zuerst, damit ein Tippfehler den Link nicht verbraucht
    jetzt = datetime.now(timezone.utc)
    reset = await repository.reset_einloesen(token_hash(token), jetzt)
    if not reset:
        raise LinkUngueltig()
    nutzer_id = str(reset["nutzer_id"])
    await repository.passwort_setzen(nutzer_id, passwort_hashen(passwort), jetzt)
    await alle_sitzungen_beenden(nutzer_id)
