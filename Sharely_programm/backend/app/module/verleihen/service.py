"""Geschäftslogik des Moduls verleihen (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?").
Datenbankzugriffe laufen über repository.py; Kleidung, Freunde, Outfits und Nutzernamen über
deren service.py.

Verschenken (umgesetzt 22.12.2026, Wunsch Katha) nach Manuels ERM (Entscheidung 4, Regeln 5 und 6):
- Der Besitzer bietet ein Teil einem Freund an („Verschenken“), oder ein Freund wünscht sich ein Teil
  („Geschenkt bekommen“). Die jeweils andere Seite nimmt an oder lehnt ab; wer gefragt hat, kann
  zurückziehen (der Vorgang wird dann gelöscht).
- Nur zwischen angenommenen Freunden, nur eigene Teile im Schrank, die nicht privat sind.
  Höchstens ein offener Vorgang je Teil.
- Beim Annehmen wird alles noch einmal geprüft (Freundschaft, Teil noch da und verschenkbar).
  Dann gehört das Teil dem Empfänger (kleidung/service.verschenken), der Vorgang ist „abgeschlossen“
  und bleibt als Verlauf. Preis weg, Kaufdatum = Tag der Übergabe (Entscheidung Katha).
Leihen kommt später (Status „aktiv“, „zurueckgegeben“ sind in der Prüfregel schon vorgesehen).
"""

from datetime import datetime, timezone

from app.core import bildspeicher
from app.module.freunde import service as freunde_service
from app.module.freunde.schemas import Person
from app.module.kleidung import service as kleidung_service
from app.module.nutzer import service as nutzer_service
from app.module.outfits import service as outfits_service
from app.module.verleihen import repository
from app.module.verleihen.schemas import AnfrageNeu, AnfragenUebersicht, LeihTeil, LeihvorgangAntwort


# Eigene Fehlerarten: Die Küche meldet damit, was schiefging; router.py macht daraus die Antwort.
class LeihenKommtNoch(Exception):
    """Leihen ist noch nicht umgesetzt."""


class TeilNichtGefunden(Exception):
    """Teil gibt es nicht, oder der Nutzer darf es nicht sehen (bewusst nicht unterscheidbar)."""


class KeinFreund(Exception):
    """Der andere ist kein angenommener Freund (oder man meint sich selbst)."""


class NichtVerschenkbar(Exception):
    """Teil ist privat, ein Wunschartikel, geliehen oder gerade verliehen."""


class SchonOffen(Exception):
    """Zu dem Teil läuft schon eine Anfrage."""


class NichtGefunden(Exception):
    """Diese Anfrage gibt es nicht, sie geht dich nichts an oder ist schon beantwortet."""


class NichtMehrMoeglich(Exception):
    """Beim Annehmen passt etwas nicht mehr (Teil privat gestellt, gelöscht, keine Freunde mehr)."""


class SpeicherVoll(Exception):
    """Der Empfänger hat keinen Platz mehr für das Foto."""


def _jetzt() -> datetime:
    return datetime.now(timezone.utc)


async def _sind_freunde(a: str, b: str) -> bool:
    return a != b and b in await freunde_service.freunde_ids(a)


def _wer_antwortet(vorgang: dict) -> str:
    """Bietet der Besitzer an, antwortet der Empfänger, und umgekehrt."""
    return vorgang["empfaenger_id"] if vorgang["angefragt_von"] == "besitzer" else vorgang["besitzer_id"]


def _wer_fragt(vorgang: dict) -> str:
    return vorgang["besitzer_id"] if vorgang["angefragt_von"] == "besitzer" else vorgang["empfaenger_id"]


def _bild_url(teil: dict, nutzer_id: str) -> str:
    """Der Besitzer sieht sein Bild über die eigene Adresse, der andere über die Freundes-Adresse
    (die bei jedem Abruf prüft, ob er es sehen darf)."""
    v = bildspeicher.version(teil["bild_pfad"])
    if teil["nutzer_id"] == nutzer_id:
        return f"/api/kleidung/{teil['id']}/bild?v={v}"
    return f"/api/freunde/{teil['nutzer_id']}/kleidung/{teil['id']}/bild?v={v}"


async def _antworten(nutzer_id: str, vorgaenge: list[dict]) -> list[LeihvorgangAntwort]:
    """Vorgänge → Antworten aus Sicht von nutzer_id. Vorgänge, deren Teil fehlt oder nicht mehr dem
    Besitzer gehört oder deren anderer Nutzer kein Freund mehr ist, fallen weg (sie lassen sich
    nicht mehr annehmen)."""
    if not vorgaenge:
        return []
    teile = {k["id"]: k for k in await kleidung_service.nach_ids([v["kleidungsstueck_id"] for v in vorgaenge])}
    freunde = await freunde_service.freunde_ids(nutzer_id)
    namen = await nutzer_service.nutzernamen(list({v[f] for v in vorgaenge for f in ("besitzer_id", "empfaenger_id")}))
    antworten = []
    for v in vorgaenge:
        teil = teile.get(v["kleidungsstueck_id"])
        anderer = v["empfaenger_id"] if v["besitzer_id"] == nutzer_id else v["besitzer_id"]
        if (teil is None or teil["nutzer_id"] != v["besitzer_id"] or anderer not in freunde
                or v["besitzer_id"] not in namen or v["empfaenger_id"] not in namen):
            continue
        antworten.append(LeihvorgangAntwort(
            id=v["id"], typ=v["typ"], status=v["status"], angefragt_von=v["angefragt_von"],
            selbst_angefragt=_wer_fragt(v) == nutzer_id,
            besitzer=Person(id=v["besitzer_id"], nutzername=namen[v["besitzer_id"]]),
            empfaenger=Person(id=v["empfaenger_id"], nutzername=namen[v["empfaenger_id"]]),
            teil=LeihTeil(id=teil["id"], name=teil.get("name"), kleidungsart=teil["kleidungsart"],
                          bild_url=_bild_url(teil, nutzer_id)),
            notiz=v.get("notiz"), angefragt_am=v["angefragt_am"], beantwortet_am=v.get("beantwortet_am"),
        ))
    return antworten


async def anfrage_stellen(nutzer_id: str, angaben: AnfrageNeu) -> LeihvorgangAntwort:
    """Eigenes Teil einem Freund anbieten (mit empfaenger_id) oder Teil eines Freundes wünschen (ohne)."""
    if angaben.typ != "verschenken":
        raise LeihenKommtNoch()
    teil = await kleidung_service.eins_roh(angaben.kleidungsstueck_id)
    if teil is None:
        raise TeilNichtGefunden()
    if teil["nutzer_id"] == nutzer_id:
        # Verschenken: ich bin der Besitzer
        if angaben.empfaenger_id is None or not await _sind_freunde(nutzer_id, angaben.empfaenger_id):
            raise KeinFreund()
        besitzer, empfaenger, von = nutzer_id, angaben.empfaenger_id, "besitzer"
    else:
        # Geschenkt bekommen: nur für sich selbst, nur Teile eines Freundes, die er mir zeigt
        # (sonst wie „gibt es nicht“). Fremde Teile an Dritte verschenken geht nicht.
        if angaben.empfaenger_id not in (None, nutzer_id):
            raise TeilNichtGefunden()
        if not await _sind_freunde(nutzer_id, teil["nutzer_id"]) or not kleidung_service.fuer_freunde_sichtbar(teil):
            raise TeilNichtGefunden()
        besitzer, empfaenger, von = teil["nutzer_id"], nutzer_id, "empfaenger"
    if not kleidung_service.verschenkbar(teil):
        raise NichtVerschenkbar()
    if await repository.offen_zum_teil(teil["id"]) is not None:
        raise SchonOffen()
    vorgang = await repository.anlegen({
        "kleidungsstueck_id": teil["id"], "besitzer_id": besitzer, "empfaenger_id": empfaenger,
        "typ": "verschenken", "angefragt_von": von, "status": "angefragt",
        "von": None, "bis": None, "notiz": angaben.notiz,
        "angefragt_am": _jetzt(), "beantwortet_am": None, "abgeschlossen_am": None,
    })
    return (await _antworten(nutzer_id, [vorgang]))[0]


async def uebersicht(nutzer_id: str) -> AnfragenUebersicht:
    """Offene Anfragen: die, auf die der Nutzer antworten muss, und die, die er selbst gestellt hat."""
    antworten = await _antworten(nutzer_id, await repository.offene_von(nutzer_id))
    return AnfragenUebersicht(
        erhalten=[a for a in antworten if not a.selbst_angefragt],
        gesendet=[a for a in antworten if a.selbst_angefragt],
    )


async def _offen_fuer(nutzer_id: str, leihvorgang_id: str, rolle) -> dict:
    vorgang = await repository.finden(leihvorgang_id)
    if vorgang is None or vorgang["status"] != "angefragt" or rolle(vorgang) != nutzer_id:
        raise NichtGefunden()
    return vorgang


async def ablehnen(nutzer_id: str, leihvorgang_id: str) -> None:
    """Anfrage oder Angebot ablehnen (nur wer antworten muss). Bleibt als Verlauf mit „abgelehnt“."""
    await _offen_fuer(nutzer_id, leihvorgang_id, _wer_antwortet)
    if await repository.aendern(leihvorgang_id, {"status": "abgelehnt", "beantwortet_am": _jetzt()},
                                nur_wenn={"status": "angefragt"}) is None:
        raise NichtGefunden()


async def zurueckziehen(nutzer_id: str, leihvorgang_id: str) -> None:
    """Eigene, noch offene Anfrage zurückziehen: Der Vorgang wird gelöscht."""
    await _offen_fuer(nutzer_id, leihvorgang_id, _wer_fragt)
    if not await repository.loeschen(leihvorgang_id, nur_wenn={"status": "angefragt"}):
        raise NichtGefunden()


async def annehmen(nutzer_id: str, leihvorgang_id: str) -> LeihvorgangAntwort:
    """Annehmen (nur wer antworten muss). Danach gehört das Teil dem Empfänger.

    Reihenfolge gegen Doppelklicks: Erst den Vorgang von „angefragt“ auf „abgeschlossen“ setzen
    (das klappt nur einmal), dann das Teil übergeben. Klappt die Übergabe nicht, wird der Vorgang
    zurückgesetzt und nichts ist halb passiert."""
    vorgang = await _offen_fuer(nutzer_id, leihvorgang_id, _wer_antwortet)
    if not await _sind_freunde(vorgang["besitzer_id"], vorgang["empfaenger_id"]):
        raise NichtMehrMoeglich()
    jetzt = _jetzt()
    erledigt = await repository.aendern(
        leihvorgang_id, {"status": "abgeschlossen", "beantwortet_am": jetzt, "abgeschlossen_am": jetzt},
        nur_wenn={"status": "angefragt"})
    if erledigt is None:
        raise NichtGefunden()
    try:
        await kleidung_service.verschenken(vorgang["kleidungsstueck_id"], vorgang["besitzer_id"], vorgang["empfaenger_id"], jetzt)
    except (kleidung_service.NichtMehrMoeglich, kleidung_service.SpeicherVoll) as fehler:
        await repository.aendern(leihvorgang_id, {"status": "angefragt", "beantwortet_am": None, "abgeschlossen_am": None})
        raise SpeicherVoll() if isinstance(fehler, kleidung_service.SpeicherVoll) else NichtMehrMoeglich()
    await outfits_service.teil_verschenkt(vorgang["kleidungsstueck_id"], vorgang["besitzer_id"])
    # Antwort von Hand bauen: Das Teil gehört jetzt dem Empfänger, _antworten würde den Vorgang aussortieren
    teil = await kleidung_service.eins_roh(vorgang["kleidungsstueck_id"])
    namen = await nutzer_service.nutzernamen([vorgang["besitzer_id"], vorgang["empfaenger_id"]])
    return LeihvorgangAntwort(
        id=erledigt["id"], typ=erledigt["typ"], status=erledigt["status"], angefragt_von=erledigt["angefragt_von"],
        selbst_angefragt=False,
        besitzer=Person(id=vorgang["besitzer_id"], nutzername=namen.get(vorgang["besitzer_id"], "")),
        empfaenger=Person(id=vorgang["empfaenger_id"], nutzername=namen.get(vorgang["empfaenger_id"], "")),
        teil=LeihTeil(id=teil["id"], name=teil.get("name"), kleidungsart=teil["kleidungsart"], bild_url=_bild_url(teil, nutzer_id)),
        notiz=erledigt.get("notiz"), angefragt_am=erledigt["angefragt_am"], beantwortet_am=erledigt["beantwortet_am"],
    )
