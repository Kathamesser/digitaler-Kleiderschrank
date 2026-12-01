"""E-Mails verschicken. Zuerst nur eine: der Link zum Zurücksetzen des Passworts (User Story 7, Issue #7).

Warum kein SMTP (der „klassische“ Mail-Weg)? Railway sperrt im Hobby-Tarif die SMTP-Ports
25/465/587 gegen Spam. Deshalb schickt das Backend die Mail per HTTPS an den Mail-Dienst
**Brevo** (Firma in Frankreich, Daten in der EU, kostenlos bis 300 Mails am Tag; Entscheidung
Manuel 01.12.2026, siehe backend/README.md Abschnitt „E-Mails“). Brevo stellt sie dann zu.

Ohne MAIL_API_KEY (lokal, in den Tests oder solange kein Brevo-Zugang eingerichtet ist) wird
nichts verschickt. Lokal steht die Mail dann im Backend-Fenster, so kann man den Ablauf auch
mit den Test-Konten (Maxmustermann, Lisamusterfrau – ohne echte Adresse) ausprobieren.
Auf dem Server steht dort nur ein Hinweis, nie der Link: Wer die Logs lesen kann, soll
damit kein fremdes Passwort ändern können.

Einfach erklärt:
- „API“: eine Adresse im Internet, die ein Programm (statt eines Menschen) aufruft. Hier
  schicken wir Brevo Absender, Empfänger, Betreff und Text als JSON.
- „API-Key“: ein geheimer Schlüssel, an dem Brevo erkennt, dass die Anfrage von uns kommt.
  Er steht nur in backend/.env bzw. als Railway-Variable, nie im Repo.
"""

import asyncio
import html
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from app.core.config import get_settings

BREVO_URL = "https://api.brevo.com/v3/smtp/email"
# Höchstens so lange auf Brevo warten (Sekunden)
WARTEZEIT = 10


@dataclass
class Nachricht:
    """Eine fertige Mail: an wen, Betreff und Text (ohne Formatierung)."""

    an: str
    betreff: str
    text: str


def fehlende_einstellungen() -> str | None:
    """Hinweis für den Start (main.py), wenn kein Mail-Dienst eingerichtet ist, sonst None."""
    s = get_settings()
    if not s.mail_api_key:
        return ("Kein MAIL_API_KEY: E-Mails (Passwort zurücksetzen) werden nicht verschickt"
                + (", sondern hier im Fenster angezeigt." if _lokal() else "."))
    if not s.mail_absender:
        return "MAIL_ABSENDER fehlt: Brevo braucht eine bestätigte Absender-Adresse, Mails gehen sonst nicht raus."
    return None


def _lokal() -> bool:
    """Läuft das Backend auf dem eigenen Rechner (und nicht auf Railway)?"""
    return get_settings().oeffentliche_url.startswith(("http://localhost", "http://127.0.0.1"))


def _als_html(text: str) -> str:
    """Den Text als einfache HTML-Mail (Brevo verlangt eine HTML-Fassung). Links werden anklickbar."""
    zeilen = []
    for zeile in text.split("\n"):
        sicher = html.escape(zeile)  # <, > und & unschädlich machen
        if zeile.startswith("http"):
            sicher = f'<a href="{sicher}">{sicher}</a>'
        zeilen.append(sicher)
    return "<p>" + "<br>".join(zeilen) + "</p>"


def _an_brevo(nachricht: Nachricht) -> None:
    """Die Mail an Brevo übergeben. Läuft in einem eigenen Thread (siehe senden), weil
    urllib solange wartet, bis Brevo antwortet."""
    s = get_settings()
    daten = {
        "sender": {"name": s.mail_absender_name, "email": s.mail_absender},
        "to": [{"email": nachricht.an}],
        "subject": nachricht.betreff,
        "textContent": nachricht.text,
        "htmlContent": _als_html(nachricht.text),
    }
    anfrage = urllib.request.Request(
        BREVO_URL,
        data=json.dumps(daten).encode(),
        method="POST",
        headers={"api-key": s.mail_api_key, "content-type": "application/json", "accept": "application/json"},
    )
    with urllib.request.urlopen(anfrage, timeout=WARTEZEIT):
        pass  # Antwort 201 = Brevo hat die Mail angenommen; Fehler lösen eine Exception aus


async def senden(nachricht: Nachricht) -> bool:
    """Mail verschicken; True, wenn Brevo sie angenommen hat. Wirft nie einen Fehler,
    damit der Browser nicht erfährt, ob es ein Konto gibt (er bekommt immer dieselbe Antwort)."""
    if not get_settings().mail_api_key:
        if _lokal():
            print(f"MAIL (nicht verschickt, kein MAIL_API_KEY) an {nachricht.an}\n"
                  f"Betreff: {nachricht.betreff}\n{nachricht.text}", flush=True)
        else:
            print("WARNUNG: Mail nicht verschickt, MAIL_API_KEY fehlt.", flush=True)
        return False
    try:
        # to_thread: das Warten auf Brevo blockiert so nicht das ganze Backend
        await asyncio.to_thread(_an_brevo, nachricht)
        return True
    except urllib.error.HTTPError as fehler:
        # Brevo hat abgelehnt (z. B. Schlüssel falsch, Absender nicht bestätigt, Tageslimit erreicht)
        print(f"WARNUNG: Brevo hat die Mail abgelehnt ({fehler.code}): {fehler.read()[:300]!r}", flush=True)
    except OSError as fehler:  # keine Verbindung, Zeit abgelaufen
        print(f"WARNUNG: Brevo nicht erreichbar: {fehler}", flush=True)
    return False
