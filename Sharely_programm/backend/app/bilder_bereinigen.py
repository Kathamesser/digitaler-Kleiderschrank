"""Einmalig: Metadaten (z. B. GPS-Ort) aus den Fotos entfernen, die schon VOR dem 22.12.2026 gespeichert wurden.

Neue Fotos werden seit dem 22.12.2026 beim Hochladen bereinigt (app/core/bilder.py). Fotos, die vorher
hochgeladen wurden, können noch den Aufnahmeort enthalten. Dieses Skript geht alle Kleidungsfotos und
Profilbilder durch, die in der Datenbank eingetragen sind.

Aufruf im Ordner backend/ mit aktivierter .venv:

    python -m app.bilder_bereinigen               # nur zählen und anzeigen, ändert nichts
    python -m app.bilder_bereinigen --ausfuehren  # betroffene Fotos bereinigt zurückschreiben

Verbindung und Bildspeicher kommen aus backend/.env (MONGODB_URL, MONGODB_DATENBANK, BILDSPEICHER und
für den Bucket die BUCKET_…-Werte, dieselben wie auf Railway). Ein bereinigtes Foto ersetzt das alte unter
demselben Namen; Fotos ohne Metadaten bleiben unberührt. Das Skript kann beliebig oft laufen.
Es löscht keine Fotos und ändert nichts in der Datenbank.
"""

import argparse
import asyncio
import sys
from pathlib import PurePosixPath

from pymongo import MongoClient

from app.core import bilder, bildspeicher
from app.core.config import get_settings


def _gespeicherte_fotos(db) -> list[str]:
    """Alle Bild-Schlüssel aus der Datenbank: Kleidungsfotos und Profilbilder."""
    schluessel = [k["bild_pfad"] for k in db["kleidungsstuecke"].find({"bild_pfad": {"$type": "string"}}, {"bild_pfad": 1})]
    schluessel += [n["profilbild_pfad"] for n in db["nutzer"].find({"profilbild_pfad": {"$type": "string"}}, {"profilbild_pfad": 1})]
    return list(dict.fromkeys(schluessel))  # doppelte entfernen, Reihenfolge behalten


async def bereinigen(schluessel_liste: list[str], ausfuehren: bool) -> dict[str, int]:
    zaehler = {"geprueft": 0, "mit_metadaten": 0, "bereinigt": 0, "fehlt": 0, "unlesbar": 0}
    for schluessel in schluessel_liste:
        zaehler["geprueft"] += 1
        try:
            daten = await bildspeicher.laden(schluessel)
        except bildspeicher.BildFehlt:
            zaehler["fehlt"] += 1
            continue
        endung = PurePosixPath(schluessel).suffix.lstrip(".")
        try:
            sauber = bilder.ohne_metadaten(daten, endung)
        except (bilder.BildDefekt, KeyError):
            zaehler["unlesbar"] += 1
            print(f"  übersprungen (nicht lesbar): {schluessel}")
            continue
        if sauber == daten:
            continue
        zaehler["mit_metadaten"] += 1
        if ausfuehren:
            await bildspeicher.speichern(schluessel, sauber)
            zaehler["bereinigt"] += 1
    return zaehler


def main() -> int:
    parser = argparse.ArgumentParser(description="Metadaten (z. B. GPS-Ort) aus gespeicherten Fotos entfernen.")
    parser.add_argument("--ausfuehren", action="store_true", help="betroffene Fotos wirklich bereinigen")
    argumente = parser.parse_args()

    settings = get_settings()
    client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=5000, tz_aware=True)
    try:
        schluessel = _gespeicherte_fotos(client[settings.mongodb_datenbank])
    finally:
        client.close()
    print(f"{len(schluessel)} Fotos in der Datenbank eingetragen (Bildspeicher: {settings.bildspeicher}).")

    z = asyncio.run(bereinigen(schluessel, argumente.ausfuehren))
    print(f"Geprüft: {z['geprueft']}, mit Metadaten: {z['mit_metadaten']}, bereinigt: {z['bereinigt']}, "
          f"fehlen im Speicher: {z['fehlt']}, nicht lesbar: {z['unlesbar']}")
    if z["mit_metadaten"] and not argumente.ausfuehren:
        print("Nichts geändert. Zum Bereinigen: python -m app.bilder_bereinigen --ausfuehren")
    return 0


if __name__ == "__main__":
    sys.exit(main())
