"""Geschäftslogik des Moduls freunde (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?").
Datenbankzugriffe laufen über repository.py, Nutzernamen kommen über nutzer/service.py.

Freundschaft nach Manuels ERM (Entscheidung 7 und Regel 4, umgesetzt 22.12.2026, Wunsch Katha):
- Man sucht einen anderen Nutzer und schickt ihm eine Anfrage (Status „angefragt“).
- Der andere nimmt an („angenommen“, ab dann Freunde, beantwortet_am = „Freunde seit“) oder lehnt ab („abgelehnt“).
- Ein Datensatz je Paar, nicht mit sich selbst. Nach einer Ablehnung darf neu angefragt werden;
  der Datensatz wird dann wiederverwendet. Haben beide sich gegenseitig angefragt, gilt die
  zweite Anfrage als Annahme. „Blockiert“ kennt die Prüfregel schon, Blockieren kommt später.
"""

from datetime import datetime, timezone

from bson import ObjectId

from app.core import bildspeicher
from app.module.freunde import repository
from app.module.freunde.schemas import FreundeUebersicht, FreundSchrank, FreundschaftAntwort, FreundTeil, Person
from app.module.kleidung import service as kleidung_service
from app.module.nutzer import service as nutzer_service


# Eigene Fehlerarten: Die Küche meldet damit, was schiefging; router.py macht daraus die Antwort.
class NutzerUnbekannt(Exception):
    """Den angefragten Nutzer gibt es nicht."""


class SichSelbst(Exception):
    """Man kann sich nicht selbst anfragen."""


class SchonFreunde(Exception):
    """Die beiden sind schon befreundet."""


class SchonAngefragt(Exception):
    """Die eigene Anfrage an diesen Nutzer ist noch offen."""


class NichtMoeglich(Exception):
    """Anfrage geht nicht (z. B. blockiert); bewusst ohne Grund, damit niemand erfährt, dass er blockiert ist."""


class NichtGefunden(Exception):
    """Diese Anfrage gibt es nicht, sie ist nicht an den Nutzer gerichtet oder schon beantwortet."""


class KeinFreund(Exception):
    """Kein (angenommener) Freund. Bewusst dieselbe Antwort wie „gibt es nicht“, damit niemand
    über fremde IDs herausfindet, wer ein Konto hat."""


class TeilNichtGefunden(Exception):
    """Das Teil gibt es nicht, es ist privat oder gehört nicht diesem Freund."""


def _jetzt() -> datetime:
    return datetime.now(timezone.utc)


def _antwort(freundschaft: dict, nutzer_id: str, namen: dict[str, str]) -> FreundschaftAntwort | None:
    """Datensatz → Antwort aus Sicht von nutzer_id. None, wenn der andere Nutzer nicht mehr existiert."""
    selbst = freundschaft["anfragender_id"] == nutzer_id
    andere_id = freundschaft["angefragter_id"] if selbst else freundschaft["anfragender_id"]
    if andere_id not in namen:
        return None
    return FreundschaftAntwort(
        id=freundschaft["id"],
        person=Person(id=andere_id, nutzername=namen[andere_id]),
        status=freundschaft["status"],
        selbst_angefragt=selbst,
        angefragt_am=freundschaft["angefragt_am"],
        beantwortet_am=freundschaft.get("beantwortet_am"),
    )


async def _einzeln(freundschaft: dict, nutzer_id: str) -> FreundschaftAntwort:
    andere = freundschaft["angefragter_id"] if freundschaft["anfragender_id"] == nutzer_id else freundschaft["anfragender_id"]
    return _antwort(freundschaft, nutzer_id, await nutzer_service.nutzernamen([andere]))


async def anfrage_senden(nutzer_id: str, ziel_id: str) -> FreundschaftAntwort:
    """Freundschaftsanfrage an ziel_id. Liefert den Datensatz danach (meist „angefragt“,
    „angenommen“, wenn ziel_id selbst schon angefragt hatte)."""
    if ziel_id == nutzer_id:
        raise SichSelbst()
    if not ObjectId.is_valid(ziel_id) or not await nutzer_service.nutzernamen([ziel_id]):
        raise NutzerUnbekannt()

    paar = await repository.paar_finden(nutzer_id, ziel_id)
    if paar is None:
        neu = await repository.anlegen({
            "anfragender_id": nutzer_id, "angefragter_id": ziel_id,
            "status": "angefragt", "angefragt_am": _jetzt(), "beantwortet_am": None,
        })
        return await _einzeln(neu, nutzer_id)

    if paar["status"] == "angenommen":
        raise SchonFreunde()
    if paar["status"] == "blockiert":
        raise NichtMoeglich()
    if paar["status"] == "angefragt":
        if paar["anfragender_id"] == nutzer_id:
            raise SchonAngefragt()
        # Der andere hat mich schon angefragt: meine Anfrage ist damit eine Annahme
        return await beantworten(nutzer_id, paar["id"], annehmen=True)

    # abgelehnt: neue Anfrage, derselbe Datensatz in der neuen Richtung
    neu = await repository.aendern(
        paar["id"],
        {"anfragender_id": nutzer_id, "angefragter_id": ziel_id, "status": "angefragt",
         "angefragt_am": _jetzt(), "beantwortet_am": None},
        nur_wenn={"status": "abgelehnt"},
    )
    if neu is None:  # gerade eben von jemand anderem geändert
        raise NichtMoeglich()
    return await _einzeln(neu, nutzer_id)


async def beantworten(nutzer_id: str, freundschaft_id: str, annehmen: bool) -> FreundschaftAntwort:
    """Anfrage annehmen oder ablehnen. Nur der Angefragte darf das, und nur solange sie offen ist."""
    freundschaft = await repository.finden(freundschaft_id)
    if freundschaft is None or freundschaft["angefragter_id"] != nutzer_id or freundschaft["status"] != "angefragt":
        raise NichtGefunden()
    neu = await repository.aendern(
        freundschaft_id,
        {"status": "angenommen" if annehmen else "abgelehnt", "beantwortet_am": _jetzt()},
        nur_wenn={"status": "angefragt"},
    )
    if neu is None:
        raise NichtGefunden()
    return await _einzeln(neu, nutzer_id)


async def uebersicht(nutzer_id: str) -> FreundeUebersicht:
    """Freunde (alphabetisch), erhaltene und gesendete offene Anfragen (neueste zuerst)."""
    alle = await repository.alle_von(nutzer_id, ["angefragt", "angenommen"])
    andere = [f["angefragter_id"] if f["anfragender_id"] == nutzer_id else f["anfragender_id"] for f in alle]
    namen = await nutzer_service.nutzernamen(andere)
    antworten = [a for a in (_antwort(f, nutzer_id, namen) for f in alle) if a is not None]
    return FreundeUebersicht(
        freunde=sorted((a for a in antworten if a.status == "angenommen"), key=lambda a: a.person.nutzername.lower()),
        erhalten=[a for a in antworten if a.status == "angefragt" and not a.selbst_angefragt],
        gesendet=[a for a in antworten if a.status == "angefragt" and a.selbst_angefragt],
    )


async def entfernen(nutzer_id: str, freund_id: str) -> None:
    """Freund entfernen (22.12.2026, Wunsch Katha). Beide Seiten dürfen das, ohne Rückfrage beim anderen.
    Der Datensatz wird gelöscht: Danach sieht keiner mehr den Schrank des anderen, und beide dürfen
    später neu anfragen. Der andere wird nicht benachrichtigt, er sieht nur, dass der Freund fehlt."""
    paar = await _freundschaft(nutzer_id, freund_id)
    if not await repository.loeschen(paar["id"], nur_wenn={"status": "angenommen"}):
        raise KeinFreund()  # gerade eben schon entfernt


# ---------- Kleiderschrank eines Freundes (22.12.2026, Wunsch Katha) ----------
# Nur für angenommene Freunde, nur Teile mit privat = false (kleidung/service.fuer_freunde).

VERFUEGBARKEIT = {"im_schrank": "verfuegbar", "verliehen": "verliehen"}


async def _freundschaft(nutzer_id: str, freund_id: str) -> dict:
    """Die angenommene Freundschaft zwischen beiden, sonst KeinFreund."""
    if freund_id == nutzer_id or not ObjectId.is_valid(freund_id):
        raise KeinFreund()
    paar = await repository.paar_finden(nutzer_id, freund_id)
    if paar is None or paar["status"] != "angenommen":
        raise KeinFreund()
    return paar


def _teil(freund_id: str, k: dict) -> FreundTeil:
    """Datenbank-Eintrag → was der Freund sehen darf (Felder einzeln übernommen, nichts Ungeplantes)."""
    return FreundTeil(
        id=k["id"], name=k.get("name"), kleidungsart=k["kleidungsart"], farbe=k.get("farbe"),
        material=k.get("material"), saison=k.get("saison") or [], groesse=k.get("groesse"),
        verfuegbarkeit=VERFUEGBARKEIT[k["status"]],
        bild_url=f"/api/freunde/{freund_id}/kleidung/{k['id']}/bild?v={bildspeicher.version(k['bild_pfad'])}",
    )


async def schrank(nutzer_id: str, freund_id: str) -> FreundSchrank:
    """Die geteilten Teile eines Freundes, mit Nutzername und „Freunde seit“."""
    paar = await _freundschaft(nutzer_id, freund_id)
    namen = await nutzer_service.nutzernamen([freund_id])
    if freund_id not in namen:  # Konto inzwischen gelöscht
        raise KeinFreund()
    teile = await kleidung_service.fuer_freunde(freund_id)
    return FreundSchrank(
        freund=Person(id=freund_id, nutzername=namen[freund_id]),
        freunde_seit=paar.get("beantwortet_am"),
        teile=[_teil(freund_id, k) for k in teile],
    )


async def freunde_ids(nutzer_id: str) -> set[str]:
    """Für andere Module (outfits, verleihen): die IDs aller angenommenen Freunde."""
    return {f["angefragter_id"] if f["anfragender_id"] == nutzer_id else f["anfragender_id"]
            for f in await repository.alle_von(nutzer_id, ["angenommen"])}


async def teile_fuer_outfit(nutzer_id: str, teile: list[dict]) -> dict[str, tuple[Person, FreundTeil]]:
    """Für das Modul outfits (22.12.2026, Wunsch Katha): Welche dieser fremden Kleidungsstücke darf
    nutzer_id gerade sehen? Nur Teile angenommener Freunde, die der Freund auch im Schrank-Einblick
    zeigt (privat = false, im Schrank oder verliehen). Ergebnis: Teil-ID → (Besitzer, Teil wie im
    Schrank des Freundes). Was fehlt, ist für den Nutzer gerade verborgen."""
    freunde = await freunde_ids(nutzer_id)
    erlaubt = [k for k in teile
               if k["nutzer_id"] in freunde and k["nutzer_id"] != nutzer_id and kleidung_service.fuer_freunde_sichtbar(k)]
    namen = await nutzer_service.nutzernamen(list({k["nutzer_id"] for k in erlaubt}))
    return {k["id"]: (Person(id=k["nutzer_id"], nutzername=namen[k["nutzer_id"]]), _teil(k["nutzer_id"], k))
            for k in erlaubt if k["nutzer_id"] in namen}


async def bild(nutzer_id: str, freund_id: str, kleidungsstueck_id: str) -> tuple[bytes, str]:
    """Bild eines geteilten Teils, nur für Freunde. Wird bei jedem Abruf neu geprüft."""
    await _freundschaft(nutzer_id, freund_id)
    try:
        return await kleidung_service.bild_fuer_freunde(freund_id, kleidungsstueck_id)
    except kleidung_service.NichtGefunden:
        raise TeilNichtGefunden()
