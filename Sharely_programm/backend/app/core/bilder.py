"""Versteckte Angaben aus Fotos entfernen, bevor sie gespeichert werden (Datenschutz, Wunsch Manuel 22.12.2026).

Fotos vom Handy tragen oft „Metadaten“ in sich: unsichtbare Zusatzangaben in der Datei, zum Beispiel
GPS-Koordinaten (wo das Foto aufgenommen wurde), Handymodell, Aufnahmezeit oder Kommentare.
Wer das gespeicherte Bild in die Hände bekommt, könnte daraus ablesen, wo jemand wohnt.
Darum speichern wir solche Angaben gar nicht erst: Jedes Foto (Kleidung und Profilbild) läuft vor dem
Speichern durch ohne_metadaten().

So funktioniert es:
- Hat ein Foto keine solchen Angaben (z. B. ein Foto aus dem Kamera-Fenster am Laptop), bleibt es
  Byte für Byte, wie es ist: kein Qualitätsverlust.
- Sonst wird das Bild mit Pillow (Python-Bibliothek für Bilder) neu gespeichert, und zwar NUR mit den
  Bildpunkten und dem Farbprofil. Alles andere fällt weg. Vorher wird es aufgerichtet: Handys speichern
  Hochkant-Fotos oft quer und notieren nur „bitte drehen“ in den Metadaten. Ohne diesen Schritt läge
  das Foto nach dem Entfernen auf der Seite.
- Erlaubt bleiben nur Angaben, die nichts über die Person verraten (Liste HARMLOS), etwa Farbprofil
  oder Auflösung. Alles Unbekannte gilt vorsichtshalber als Metadaten.
"""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

# Dateiendung (wie bild_format() in kleidung/service.py sie liefert) → Formatname bei Pillow
PIL_FORMAT = {"jpg": "JPEG", "png": "PNG", "webp": "WEBP"}

# Angaben, die bleiben dürfen: Technik zur Darstellung, nichts über Ort, Gerät oder Person
HARMLOS = {
    "jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi", "icc_profile", "adobe", "adobe_transform",
    "progressive", "progression", "gamma", "transparency", "srgb", "chromaticity", "aspect", "interlace",
    "loop", "duration", "background", "timestamp",  # timestamp: Bildposition in einer WebP-Animation, keine Uhrzeit
}
# Abschnitte einer JPEG-Datei, die bleiben dürfen: APP0 (JFIF-Kopf), APP2 (Farbprofil), APP14 (Adobe-Farbangaben).
# APP1 (EXIF mit GPS, XMP), APP13 (IPTC) und COM (Kommentar) fallen weg.
JPEG_HARMLOS = {"APP0", "APP2", "APP14"}


class BildDefekt(Exception):
    """Die Datei sieht am Anfang wie ein Bild aus, lässt sich aber nicht als Bild lesen."""


def _hat_metadaten(bild: Image.Image) -> bool:
    """Steckt in der Datei irgendetwas außer den Bildpunkten und harmloser Technik?"""
    if len(bild.getexif()):  # EXIF: GPS, Gerät, Zeit, Drehung …
        return True
    if any(marker not in JPEG_HARMLOS for marker, _ in getattr(bild, "applist", [])):
        return True
    if getattr(bild, "text", None):  # PNG-Textfelder (Kommentare, Software, Autor …)
        return True
    return any(schluessel not in HARMLOS for schluessel in bild.info)


def ohne_metadaten(daten: bytes, endung: str) -> bytes:
    """Liefert das Foto ohne Metadaten (siehe oben). `endung` ist "jpg", "png" oder "webp".
    Wirft BildDefekt, wenn die Datei kein lesbares Bild dieses Formats ist."""
    try:
        with Image.open(io.BytesIO(daten)) as bild:
            if bild.format != PIL_FORMAT[endung]:
                raise BildDefekt()
            bild.load()  # einmal ganz lesen: Ist es wirklich ein vollständiges Bild?
            if not _hat_metadaten(bild):
                return daten
            # Aufrichten (siehe oben); liefert eine Kopie, deren Drehungs-Angabe schon entfernt ist
            sauber = ImageOps.exif_transpose(bild)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as fehler:
        # DecompressionBombError: riesige Pixelzahl in kleiner Datei (Angriff auf den Arbeitsspeicher)
        raise BildDefekt() from fehler

    farbprofil = sauber.info.get("icc_profile")
    sauber.info = {}  # alle übrigen Angaben vergessen, damit Pillow beim Speichern nichts davon mitschreibt
    optionen = {"icc_profile": farbprofil} if farbprofil else {}
    ziel = io.BytesIO()
    if endung == "jpg":
        if sauber.mode not in ("RGB", "L", "CMYK"):
            sauber = sauber.convert("RGB")
        sauber.save(ziel, "JPEG", quality=92, **optionen)
    elif endung == "png":
        sauber.save(ziel, "PNG", **optionen)
    else:
        sauber.save(ziel, "WEBP", quality=92, **optionen)
    return ziel.getvalue()
