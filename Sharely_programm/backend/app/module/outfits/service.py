"""Geschäftslogik des Moduls outfits (reines Python, ohne HTTP).

Hier stehen Regeln und Abläufe, z. B. Berechtigungen ("gehört das dem Nutzer?").
Datenbankzugriffe laufen über repository.py.

In diesem Modul (Wunsch Katha, 01.12.2026): Outfit aus eigenen Kleidungsstücken (seit 22.12.2026
auch aus geteilten Teilen von Freunden) anlegen,
auflisten, einzeln anzeigen, als Favorit markieren, bearbeiten und löschen.
(Aufbau der Module wie im Restaurant, siehe Erklärung oben in nutzer/router.py.)
"""

from datetime import datetime, timezone

from app.module.freunde import service as freunde_service
from app.module.kleidung import service as kleidung_service
from app.module.outfits import repository
from app.module.outfits.schemas import OutfitAntwort, OutfitNeu, OutfitTeil

# Teile von Freunden im Outfit (22.12.2026, Entscheidungen Katha, ändert ERM Regel 3):
# - Erlaubt sind eigene Teile und Teile angenommener Freunde, die der Freund teilt (privat = false,
#   im Schrank oder verliehen). Mindestens zwei Teile, egal von wem.
# - Wird ein Teil eines Freundes privat, nicht mehr geteilt oder endet die Freundschaft, ist es im
#   Outfit verborgen, der Verweis bleibt. Ist es wieder sichtbar, ist es wieder da. Löscht der Freund
#   das Teil, verschwindet es endgültig (kleidung/service.loeschen).
# - Teile von Freunden sieht nur der Besitzer des Outfits, nie seine anderen Freunde (Datenschutz);
#   gilt, sobald Outfits von Freunden angezeigt werden (Garderobe eines Freundes, noch Beispieldaten).


# Eigene Fehlerarten: Die Küche meldet damit, was schiefging; router.py macht daraus die Antwort.
class NichtGefunden(Exception):
    """Outfit gibt es nicht oder es gehört einem anderen Nutzer."""


class FremdesTeil(Exception):
    """Mindestens ein ausgewähltes Kleidungsstück gibt es nicht, oder der Nutzer darf es nicht sehen
    (weder eigenes noch geteiltes Teil eines Freundes)."""


async def _sichtbar(nutzer_id: str, ids: list[str]) -> tuple[set[str], dict, set[str]]:
    """Welche dieser Teile darf der Nutzer gerade sehen?
    Ergebnis: (eigene IDs, Teile von Freunden {ID: (Besitzer, Teil)}, IDs, die es überhaupt noch gibt)."""
    teile = await kleidung_service.nach_ids(list(dict.fromkeys(ids)))
    eigene = {k["id"] for k in teile if k["nutzer_id"] == nutzer_id}
    fremde = [k for k in teile if k["nutzer_id"] != nutzer_id]
    von_freunden = await freunde_service.teile_fuer_outfit(nutzer_id, fremde) if fremde else {}
    return eigene, von_freunden, {k["id"] for k in teile}


async def _antworten(nutzer_id: str, outfits: list[dict]) -> list[OutfitAntwort]:
    """Datenbank-Einträge → Antworten für den Browser (ohne nutzer_id). Nur sichtbare Teile;
    Teile von Freunden mit Besitzer und Bild-Adresse, verborgene nur gezählt."""
    eigene, von_freunden, _ = await _sichtbar(nutzer_id, [t["kleidungsstueck_id"] for o in outfits for t in o["teile"]])
    antworten = []
    for o in outfits:
        teile = []
        for t in o["teile"]:
            tid = t["kleidungsstueck_id"]
            if tid in eigene:
                teile.append(OutfitTeil(kleidungsstueck_id=tid, position=t["position"]))
            elif tid in von_freunden:
                freund, teil = von_freunden[tid]
                teile.append(OutfitTeil(kleidungsstueck_id=tid, position=t["position"], freund=freund, teil=teil))
        felder = {k: v for k, v in o.items() if k not in ("nutzer_id", "teile")}
        antworten.append(OutfitAntwort(**felder, teile=teile, verborgen=len(o["teile"]) - len(teile)))
    return antworten


async def _antwort(nutzer_id: str, outfit: dict) -> OutfitAntwort:
    return (await _antworten(nutzer_id, [outfit]))[0]


async def _felder(nutzer_id: str, angaben: OutfitNeu, bisher: dict | None = None) -> dict:
    """Die Angaben aus dem Browser → Felder für die Datenbank (gleich beim Anlegen und Bearbeiten).

    Jedes Teil muss ein eigenes sein oder ein geteiltes Teil eines Freundes, sonst könnte man über
    die ID fremde Teile in sein Outfit holen (und so deren Bilder abrufen wollen).
    Beim Bearbeiten (`bisher`): Teile von Freunden, die gerade verborgen sind, kennt der Browser nicht.
    Sie bleiben hinten im Outfit erhalten, solange es sie noch gibt."""
    bisherige = [t["kleidungsstueck_id"] for t in sorted(bisher["teile"], key=lambda t: t["position"])] if bisher else []
    eigene, von_freunden, vorhanden = await _sichtbar(nutzer_id, angaben.teile + bisherige)
    sichtbar = eigene | set(von_freunden)
    if any(t not in sichtbar for t in angaben.teile):
        raise FremdesTeil()
    verborgen = [t for t in bisherige if t not in sichtbar and t in vorhanden and t not in angaben.teile]
    return {
        "name": angaben.name,
        "favorit": angaben.favorit,
        "privat": angaben.privat,
        "kategorie_ids": angaben.kategorie_ids,
        # Reihenfolge wie ausgewählt; position = 0, 1, 2 … (enumerate zählt mit)
        "teile": [{"kleidungsstueck_id": t, "position": i} for i, t in enumerate(angaben.teile + verborgen)],
    }


async def anlegen(nutzer_id: str, angaben: OutfitNeu) -> OutfitAntwort:
    """Neues Outfit speichern."""
    daten = {
        "nutzer_id": nutzer_id,
        **await _felder(nutzer_id, angaben),
        "erstellt_am": datetime.now(timezone.utc),
    }
    return await _antwort(nutzer_id, await repository.anlegen(daten))


async def aendern(outfit_id: str, nutzer_id: str, angaben: OutfitNeu) -> OutfitAntwort:
    """Outfit bearbeiten (Wunsch Katha, 01.12.2026): Name, Teile, Favorit, Privat und Kategorien
    werden ersetzt, wie beim Bearbeiten eines Kleidungsstücks. erstellt_am bleibt.
    Erst prüfen, ob es das Outfit gibt, damit ein fremdes Outfit immer 404 gibt (nie 422)."""
    bisher = await repository.finden(outfit_id, nutzer_id)
    if bisher is None:
        raise NichtGefunden()
    daten = {**await _felder(nutzer_id, angaben, bisher), "geaendert_am": datetime.now(timezone.utc)}
    neu = await repository.aendern(outfit_id, nutzer_id, daten)
    if neu is None:  # in der Zwischenzeit gelöscht
        raise NichtGefunden()
    return await _antwort(nutzer_id, neu)


async def alle(nutzer_id: str) -> list[OutfitAntwort]:
    """Alle Outfits des Nutzers, neueste zuerst (für die Garderobe)."""
    return await _antworten(nutzer_id, await repository.alle_des_nutzers(nutzer_id))


async def eins(outfit_id: str, nutzer_id: str) -> OutfitAntwort:
    """Ein einzelnes Outfit, nur wenn es dem Nutzer gehört."""
    outfit = await repository.finden(outfit_id, nutzer_id)
    if outfit is None:
        raise NichtGefunden()
    return await _antwort(nutzer_id, outfit)


async def favorit_setzen(outfit_id: str, nutzer_id: str, favorit: bool) -> OutfitAntwort:
    """Nur das Herz umschalten, alles andere bleibt."""
    neu = await repository.aendern(
        outfit_id, nutzer_id, {"favorit": favorit, "geaendert_am": datetime.now(timezone.utc)}
    )
    if neu is None:
        raise NichtGefunden()
    return await _antwort(nutzer_id, neu)


async def teil_verschenkt(kleidungsstueck_id: str, alter_besitzer_id: str) -> None:
    """Für das Modul verleihen: Ein verschenktes Teil verschwindet aus den Outfits des Schenkenden
    (ERM Regel 6). Outfits anderer, die es als Teil eines Freundes enthalten, prüfen beim Anzeigen
    selbst, ob sie es noch sehen dürfen."""
    await repository.teil_entfernen(kleidungsstueck_id, alter_besitzer_id)


async def loeschen(outfit_id: str, nutzer_id: str) -> None:
    """Outfit löschen. Die Kleidungsstücke bleiben im Schrank."""
    if not await repository.loeschen(outfit_id, nutzer_id):
        raise NichtGefunden()
