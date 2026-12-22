"""Geschäftslogik des Moduls kleidung (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?"),
Obergrenzen und Berechnungen. Datenbankzugriffe laufen über repository.py.

In diesem Modul: Kleidungsstück mit Foto anlegen („digitalisieren“), bearbeiten,
als Favorit markieren, auflisten, einzeln anzeigen und sein Bild ausliefern.
Dazu die Prüfungen fürs Foto: Ist es wirklich ein Bild? Ist es zu groß? Ist noch Platz frei?
(Aufbau der Module wie im Restaurant, siehe Erklärung oben in nutzer/router.py.)
"""

import uuid
from datetime import datetime, time, timezone

from pydantic import ValidationError

from app.core import bilder, bildspeicher
from app.core.config import get_settings
from app.core import wertelisten as wl
from app.module.kleidung import masse_berechnen, repository
from app.module.outfits import repository as outfits_repository
from app.module.verleihen import repository as verleihen_repository
from app.module.kleidung.schemas import Eigenschaften, Groesse, KleidungsstueckAntwort, KleidungsstueckNeu


# Eigene Fehlerarten: Die Küche meldet damit, was schiefging; router.py macht daraus die Antwort.
class BildUngueltig(Exception):
    """Datei ist kein unterstütztes Bild (JPEG, PNG, WebP)."""


class BildZuGross(Exception):
    """Datei ist größer als max_bild_mb."""


class SpeicherVoll(Exception):
    """Mit dem neuen Bild wäre der Speicher des Nutzers (max_speicher_mb_pro_nutzer) überschritten."""


def speichergrenze_text() -> str:
    """Für Meldungen: „1 GB“ statt „1024 MB“."""
    mb = get_settings().max_speicher_mb_pro_nutzer
    return f"{mb // 1024} GB" if mb % 1024 == 0 else f"{mb} MB"


async def platz_pruefen(nutzer_id: str, neu: int, frei_wird: int = 0) -> None:
    """Speicherlimit je Nutzer (1 GB, Vorschlag Christian 24.11.2026). `frei_wird`: Größe
    eines Bildes, das durch das neue ersetzt wird (z. B. altes Profilbild)."""
    grenze = get_settings().max_speicher_mb_pro_nutzer * 1024 * 1024  # MB in Byte umrechnen
    # schon belegt − was frei wird + was neu dazukommt; ist das mehr als erlaubt → Fehler
    if await bildspeicher.belegt(nutzer_id) - frei_wird + neu > grenze:
        raise SpeicherVoll()


class NichtGefunden(Exception):
    """Kleidungsstück gibt es nicht oder es gehört einem anderen Nutzer."""


class GeradeVerliehen(Exception):
    """Das Teil hängt an einem laufenden Leihvorgang und darf deshalb nicht gelöscht werden."""


def bild_format(daten: bytes) -> str:
    """Erkennt das Bildformat am Dateianfang und liefert die Dateiendung.

    Bewusst nicht der Dateiname oder der vom Browser gemeldete Typ: Beides kann
    beliebig sein. HEIC (iPhone-Standard) fehlt noch, Browser wandeln beim
    Hochladen aus der Galerie aber meist in JPEG um.

    Jedes Bildformat beginnt mit einer festen „Signatur“ aus ein paar Bytes (wie ein Stempel
    am Dateianfang). Daran erkennen wir das Format, egal wie die Datei heißt.
    """
    if daten.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if daten.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "webp"
    raise BildUngueltig()


def metadaten_entfernen(bild: bytes, endung: str) -> bytes:
    """Foto ohne versteckte Angaben wie den GPS-Ort (app/core/bilder.py); auch fürs Profilbild.
    Ein Bild, das sich trotz passendem Dateianfang nicht lesen lässt, gilt als ungültig (415)."""
    try:
        return bilder.ohne_metadaten(bild, endung)
    except bilder.BildDefekt:
        raise BildUngueltig()


def _antwort(kleidungsstueck: dict) -> KleidungsstueckAntwort:
    """Datenbank-Eintrag → Antwort für den Browser. Statt des internen Bildpfads bekommt der
    Browser die Adresse, unter der er das Bild abrufen kann (bild_url)."""
    kaufdatum = kleidungsstueck.get("kaufdatum")
    return KleidungsstueckAntwort(
        **{**kleidungsstueck, "kaufdatum": kaufdatum.date() if kaufdatum else None},
        # ?v=… ändert sich mit jedem neuen Foto (z. B. nach dem Bearbeiten), damit der Browser
        # nie ein altes Bild aus seinem Zwischenspeicher zeigt (wie beim Profilbild)
        bild_url=f"/api/kleidung/{kleidungsstueck['id']}/bild?v={bildspeicher.version(kleidungsstueck['bild_pfad'])}",
    )


async def _bild_speichern(nutzer_id: str, bild: bytes, frei_wird: int = 0) -> str:
    """Bild prüfen (Größe, Format, Speicherlimit) und im Bildspeicher
    (app/core/bildspeicher.py) ablegen; liefert den Schlüssel `<nutzer_id>/<zufall>.<endung>`.
    `frei_wird`: Größe eines Bildes, das durch das neue ersetzt wird."""
    if len(bild) > get_settings().max_bild_mb * 1024 * 1024:
        raise BildZuGross()
    endung = bild_format(bild)
    bild = metadaten_entfernen(bild, endung)  # z. B. GPS-Ort des Fotos, siehe app/core/bilder.py
    await platz_pruefen(nutzer_id, len(bild), frei_wird)
    # Dateiname wird nie vom Nutzer übernommen, sondern zufällig erzeugt.
    bild_pfad = f"{nutzer_id}/{uuid.uuid4().hex}.{endung}"
    await bildspeicher.speichern(bild_pfad, bild)
    return bild_pfad


async def _groesse(schluessel: str) -> int:
    """Größe eines gespeicherten Bildes in Byte; 0, wenn es fehlt."""
    try:
        return len(await bildspeicher.laden(schluessel))
    except bildspeicher.BildFehlt:
        return 0


def _fuer_datenbank(angaben: KleidungsstueckNeu) -> dict:
    """Die geprüften Angaben in die Form bringen, in der sie in der Datenbank gespeichert werden."""
    daten = angaben.model_dump(mode="json")  # Modell → einfaches Wörterbuch (Feldname: Wert)
    # Maßeingabe (08.12.2026): Was der Nutzer selbst einträgt, ist „gemessen“; dazu kommen die Maße
    # aus Größe und Eigenschaften (masse_berechnen.py). Bei jedem Speichern neu berechnet.
    gemessen = [{"messpunkt": m["messpunkt"], "wert_cm": m["wert_cm"]} for m in daten["masse"]]
    daten["masse"] = masse_berechnen.berechnen(daten["kleidungsart"], daten["groesse"], daten["eigenschaften"], gemessen)
    # MongoDB kennt nur Zeitpunkte, kein reines Datum: Kaufdatum als 00:00 UTC
    if angaben.kaufdatum:
        daten["kaufdatum"] = datetime.combine(angaben.kaufdatum, time(), timezone.utc)
    return daten


async def digitalisieren(
    nutzer_id: str,
    angaben: KleidungsstueckNeu,
    bild: bytes,
) -> KleidungsstueckAntwort:
    """User Story 8: Foto prüfen, im Bildspeicher (app/core/bildspeicher.py) ablegen und das
    Kleidungsstück anlegen. Den Status wählt der Nutzer (Eigenes, Geliehen,
    Wunschartikel); `leihvorgang_id` bleibt leer, das setzt nur das Modul
    verleihen."""
    bild_pfad = await _bild_speichern(nutzer_id, bild)  # 1. Foto ablegen
    daten = _fuer_datenbank(angaben)
    # 2. Eintrag in der Datenbank anlegen (Angaben + wem es gehört + wo das Foto liegt)
    try:
        kleidungsstueck = await repository.anlegen({
            **daten,
            "nutzer_id": nutzer_id,
            "leihvorgang_id": None,
            "bild_pfad": bild_pfad,
            "erstellt_am": datetime.now(timezone.utc),
        })
    except Exception:
        await bildspeicher.loeschen(bild_pfad)  # kein verwaistes Bild ohne Eintrag
        raise
    return _antwort(kleidungsstueck)


async def aendern(
    kleidungsstueck_id: str,
    nutzer_id: str,
    angaben: KleidungsstueckNeu,
    bild: bytes | None = None,
) -> KleidungsstueckAntwort:
    """Kleidungsstück bearbeiten (Wunsch Katha, 24.11.2026). Alle Angaben werden
    ersetzt, wie beim Anlegen: Was fehlt, ist danach leer. Ein neues Foto ist
    freiwillig und ersetzt das alte, das dann gelöscht wird.

    Ist das Teil gerade verliehen oder über einen Leihvorgang geliehen, bleibt
    der Status, wie er ist: Den ändert nur das Modul verleihen."""
    # Gibt es das Teil, und gehört es diesem Nutzer? Sonst „nicht gefunden“.
    alt = await repository.finden(kleidungsstueck_id, nutzer_id)
    if alt is None:
        raise NichtGefunden()
    alter_pfad = alt["bild_pfad"]  # vorher merken, das Speichern überschreibt ihn

    daten = _fuer_datenbank(angaben)
    # Status von verliehenen Teilen nicht anfassen
    if alt["status"] == "verliehen" or alt.get("leihvorgang_id"):
        daten["status"] = alt["status"]
    neuer_pfad = None
    if bild is not None:
        # Das alte Foto wird ersetzt und zählt beim Speicherlimit nicht doppelt
        neuer_pfad = await _bild_speichern(nutzer_id, bild, frei_wird=await _groesse(alter_pfad))
        daten["bild_pfad"] = neuer_pfad

    # Speichern; geht das schief, das gerade abgelegte neue Foto wieder wegräumen
    try:
        neu = await repository.aendern(kleidungsstueck_id, nutzer_id, daten)
    except Exception:
        if neuer_pfad:
            await bildspeicher.loeschen(neuer_pfad)
        raise
    if neu is None:  # in der Zwischenzeit gelöscht
        if neuer_pfad:
            await bildspeicher.loeschen(neuer_pfad)
        raise NichtGefunden()
    if neuer_pfad:
        await bildspeicher.loeschen(alter_pfad)  # erst jetzt, wo alles geklappt hat, das alte Foto löschen
    return _antwort(neu)


async def favorit_setzen(kleidungsstueck_id: str, nutzer_id: str, favorit: bool) -> KleidungsstueckAntwort:
    """Nur das Herz umschalten, alles andere bleibt (Wunsch Katha, 24.11.2026)."""
    neu = await repository.aendern(kleidungsstueck_id, nutzer_id, {"favorit": favorit})
    if neu is None:
        raise NichtGefunden()
    return _antwort(neu)


async def loeschen(kleidungsstueck_id: str, nutzer_id: str) -> None:
    """Kleidungsstück löschen (Wunsch Katha, 24.11.2026): erst den Eintrag in der Datenbank,
    dann das Foto im Bildspeicher (Datenschutz: keine verwaisten Bilder).

    Das Teil verschwindet auch aus allen Outfits (seit 01.12.2026, Modul outfits).

    Nicht erlaubt bei Teilen, die gerade verliehen oder über einen Leihvorgang geliehen sind:
    Sonst zeigte der Leihvorgang auf ein Teil, das es nicht mehr gibt. Erst zurückgeben, dann löschen."""
    # Gibt es das Teil, und gehört es diesem Nutzer?
    teil = await repository.finden(kleidungsstueck_id, nutzer_id)
    if teil is None:
        raise NichtGefunden()
    if teil["status"] == "verliehen" or teil.get("leihvorgang_id"):
        raise GeradeVerliehen()
    # Zuerst der Eintrag: Klappt das nicht, bleibt das Foto erhalten und nichts ist halb gelöscht
    if not await repository.loeschen(kleidungsstueck_id, nutzer_id):
        raise NichtGefunden()  # in der Zwischenzeit schon gelöscht
    # Aus allen Outfits nehmen, auch aus denen von Freunden (Teile von Freunden in Outfits, 22.12.2026); ein Outfit, das nur noch aus diesem Teil bestand, verschwindet mit
    await outfits_repository.teil_entfernen(kleidungsstueck_id)
    # Anfragen und Verlauf zu dem Teil (Leihvorgänge) gehen mit (ERM Abschnitt 8)
    await verleihen_repository.loeschen_zum_teil(kleidungsstueck_id)
    await bildspeicher.loeschen(teil["bild_pfad"])


async def reihenfolge_setzen(ids: list[str], nutzer_id: str) -> None:
    """Eigene Reihenfolge im Schrank speichern (Drag & Drop, Wunsch Katha, 08.12.2026).
    `ids` = alle Teile in der neuen Reihenfolge. Doppelte IDs zählen nur beim ersten Mal."""
    await repository.reihenfolge_setzen(list(dict.fromkeys(ids)), nutzer_id)


async def alle(nutzer_id: str) -> list[KleidungsstueckAntwort]:
    """Alle Kleidungsstücke des Nutzers (für die Schrank-Übersicht)."""
    # „[… for k in …]“ heißt: für jedes Teil aus der Datenbank eine Antwort bauen, als Liste
    return [_antwort(k) for k in await repository.alle_des_nutzers(nutzer_id)]


async def eins(kleidungsstueck_id: str, nutzer_id: str) -> KleidungsstueckAntwort:
    """Ein einzelnes Kleidungsstück (für die Detailansicht), nur wenn es dem Nutzer gehört."""
    kleidungsstueck = await repository.finden(kleidungsstueck_id, nutzer_id)
    if kleidungsstueck is None:
        raise NichtGefunden()
    return _antwort(kleidungsstueck)


async def bild(kleidungsstueck_id: str, nutzer_id: str) -> tuple[bytes, str, str]:
    """Bildinhalt, Medientyp und Bildschlüssel, nur für den Besitzer des Kleidungsstücks."""
    kleidungsstueck = await repository.finden(kleidungsstueck_id, nutzer_id)
    if kleidungsstueck is None:
        raise NichtGefunden()
    schluessel = kleidungsstueck["bild_pfad"]
    try:
        return await bildspeicher.laden(schluessel), bildspeicher.medientyp(schluessel), schluessel
    except bildspeicher.BildFehlt:
        raise NichtGefunden()


# Für Freunde sichtbar (22.12.2026, Wunsch Katha): nur Teile mit privat = false (ERM Entscheidung 10),
# und nur, was wirklich im Schrank des Besitzers ist oder von ihm verliehen wurde. Wunschartikel und
# Teile, die er sich selbst geliehen hat, gehören nicht zu seinem Schrank und bleiben verborgen.
FUER_FREUNDE_STATUS = ["im_schrank", "verliehen"]


def fuer_freunde_sichtbar(kleidungsstueck: dict) -> bool:
    """Darf ein Freund des Besitzers dieses Teil sehen? (privat = false, im Schrank oder verliehen)"""
    return kleidungsstueck.get("privat") is False and kleidungsstueck.get("status") in FUER_FREUNDE_STATUS


async def fuer_freunde(besitzer_id: str) -> list[dict]:
    """Für das Modul freunde: die geteilten Teile eines Nutzers (Datenbank-Einträge). Ob der Fragende
    wirklich befreundet ist, prüft freunde/service.py vorher. Doppelt gesichert: die Datenbank-Abfrage
    filtert schon, fuer_freunde_sichtbar prüft jeden Eintrag noch einmal."""
    return [k for k in await repository.geteilte_des_nutzers(besitzer_id, FUER_FREUNDE_STATUS) if fuer_freunde_sichtbar(k)]


async def nach_ids(ids: list[str]) -> list[dict]:
    """Für das Modul outfits: Kleidungsstücke über ihre IDs, egal wem sie gehören (Datenbank-Einträge).
    Nicht an den Browser geben: Was der Nutzer davon sehen darf, prüft outfits/service.py."""
    return await repository.nach_ids(ids)


# ---------- Verschenken (22.12.2026, Wunsch Katha; ERM Entscheidung 4, Regeln 5 und 6) ----------

class NichtMehrMoeglich(Exception):
    """Das Teil gehört nicht mehr dem Schenkenden oder ist nicht mehr verschenkbar (privat, verliehen …)."""


# Was verschenkt werden darf: nur eigene Teile im Schrank, die Freunde sehen dürfen (nicht privat).
# Wunschartikel, geliehene und gerade verliehene Teile nicht (ERM Regeln 5 und 6).
VERSCHENKBAR = {"status": "im_schrank", "privat": False}


def verschenkbar(kleidungsstueck: dict) -> bool:
    return all(kleidungsstueck.get(k) == v for k, v in VERSCHENKBAR.items())


async def eins_roh(kleidungsstueck_id: str) -> dict | None:
    """Für das Modul verleihen: ein Teil (Datenbank-Eintrag), egal wem es gehört. Nicht an den Browser geben."""
    treffer = await repository.nach_ids([kleidungsstueck_id])
    return treffer[0] if treffer else None


async def verschenken(kleidungsstueck_id: str, von: str, an: str, heute: datetime) -> dict:
    """Besitzwechsel: Das Teil gehört danach `an` (ERM Entscheidung 4, kein Archiv, keine Kopie).

    - Foto wird in den Bereich des Empfängers kopiert (zählt dann zu seinem Speicherlimit;
      SpeicherVoll, wenn sein Platz nicht reicht), danach das alte gelöscht.
    - Kategorien des Schenkenden weg (ERM Regel 6), Herz weg, eigene Sortierung weg.
    - Preis weg, Kaufdatum = Tag der Übergabe (Entscheidung Katha, 22.12.2026).
    - Aus den Outfits des Schenkenden nimmt es outfits/service.teil_verschenkt (ruft verleihen auf)."""
    teil = await repository.finden(kleidungsstueck_id, von)
    if teil is None or not verschenkbar(teil):
        raise NichtMehrMoeglich()
    alt = teil["bild_pfad"]
    try:
        bild = await bildspeicher.laden(alt)
    except bildspeicher.BildFehlt:
        bild = None
    neu_pfad = alt
    if bild is not None:
        await platz_pruefen(an, len(bild))
        neu_pfad = f"{an}/{uuid.uuid4().hex}.{alt.rsplit('.', 1)[-1]}"
        await bildspeicher.speichern(neu_pfad, bild)
    neu = await repository.uebergeben(kleidungsstueck_id, von, an, {
        "bild_pfad": neu_pfad,
        "kategorie_ids": [],
        "favorit": False,
        "preis": None,
        "kaufdatum": datetime.combine(heute.date(), time(), timezone.utc),
        "geaendert_am": heute,
    }, nur_wenn=VERSCHENKBAR)
    if neu is None:  # in der Zwischenzeit geändert: neue Kopie wieder weg, nichts ist halb passiert
        if neu_pfad != alt:
            await bildspeicher.loeschen(neu_pfad)
        raise NichtMehrMoeglich()
    if neu_pfad != alt:
        await bildspeicher.loeschen(alt)
    return neu


async def bild_fuer_freunde(besitzer_id: str, kleidungsstueck_id: str) -> tuple[bytes, str]:
    """Bild eines geteilten Teils (Inhalt, Medientyp). NichtGefunden, wenn das Teil privat ist,
    nicht dem Besitzer gehört, nicht geteilt wird oder kein Bild hat."""
    kleidungsstueck = await repository.finden(kleidungsstueck_id, besitzer_id)
    if kleidungsstueck is None or not fuer_freunde_sichtbar(kleidungsstueck):
        raise NichtGefunden()
    try:
        schluessel = kleidungsstueck["bild_pfad"]
        return await bildspeicher.laden(schluessel), bildspeicher.medientyp(schluessel)
    except bildspeicher.BildFehlt:
        raise NichtGefunden()


def grenzen(art: str, groesse: dict | None, eigenschaften: dict) -> dict:
    """Spannen für „Genaue Maße“ (masse_berechnen.grenzen). Unvollständige Angaben, wie sie beim
    Tippen entstehen, zählen als nicht angegeben statt einen Fehler zu liefern."""
    try:
        g = Groesse(**groesse).model_dump(mode="json") if groesse else None
    except (ValidationError, TypeError):
        g = None
    try:
        e = Eigenschaften(**eigenschaften).model_dump(mode="json", exclude_none=True)
    except (ValidationError, TypeError):
        e = {}
    spannen = masse_berechnen.grenzen(art, g, e)
    return {"aus_groesse": g is not None,
            "grenzen": {mp: {"von": von, "bis": bis} for mp, (von, bis) in spannen.items()}}


def eingabe() -> dict:
    """Was die Seite „Kleidung hinzufügen“ je Kleidungsart fragt (MASSEINGABE.md Abschnitt 2 und 6),
    mit Anzeigetexten. Kommt komplett aus wertelisten.py, damit Seite und Backend gleich prüfen."""
    def massfeld(art: str, mp: str) -> dict:
        name, hinweis = wl.MASSFELDER_JE_KLEIDUNGSART.get(art, {}).get(mp) or wl.MASSFELDER[mp]
        return {"messpunkt": mp, "name": name, "hinweis": hinweis, "umfang": mp.endswith("-circ")}

    arten = {}
    for art, name in wl.KLEIDUNGSARTEN.items():
        e = wl.EINGABE_JE_KLEIDUNGSART[art]
        arten[art] = {
            "name": name,
            "groessen_systeme": e["groessen_systeme"],
            "abteilung": e["abteilung"],
            "eigenschaften": [
                {"name": feld, "pflicht": d["pflicht"], "vorauswahl": d["vorauswahl"],
                 "werte": [{"wert": w, "text": wl.EIGENSCHAFTEN[feld][w]} for w in d["werte"]]}
                for feld, d in e["eigenschaften"].items()
            ],
            "dehnbar": e["dehnbar"] if art != "unterwaesche" else None,
            "zahlen": {feld: {"name": wl.EIGENSCHAFTEN_ZAHL[feld], "von": von, "bis": bis}
                       for feld, (von, bis) in e["zahlen"].items()},
            "massfelder": [massfeld(art, mp) for mp in wl.MESSPUNKTE_JE_KLEIDUNGSART[art]],
        }
    return {
        "kleidungsarten": arten,
        "abteilungen": wl.ABTEILUNGEN,
        "groessen_systeme": wl.GROESSEN_SYSTEME,
        "groessen_systeme_je_unterart": wl.GROESSEN_SYSTEME_JE_UNTERART,
        "systeme_mit_abteilung": wl.SYSTEME_MIT_ABTEILUNG,
        "eigenschaft_titel": wl.EIGENSCHAFT_TITEL,
        "buchstaben": wl.BUCHSTABENGROESSEN,
        "zahlen": {"damen": sorted(wl.GROESSENTABELLE_DAMEN), "herren": sorted(wl.GROESSENTABELLE_HERREN)},
        "kragenweiten": sorted(wl.KRAGENWEITE_ZU_BUCHSTABE),
        "bh_cups": wl.BH_CUPS,
        "bereiche": wl.BEREICHE,
        "standard_laenge": {"roecke": wl.STANDARD_LAENGE_ROCK_CM, "kleider": wl.STANDARD_LAENGE_KLEID_CM},
        "standard_schaftweite": wl.STANDARD_SCHAFTWEITE_CM,
    }
