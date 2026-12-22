"""Echte kleine Beispielbilder für die Tests.

Seit Fotos vor dem Speichern auf Metadaten geprüft werden (app/core/bilder.py), muss ein
Testbild ein lesbares Bild sein; ein Dateianfang mit Nullen dahinter reicht nicht mehr.
Bilder ohne Metadaten speichert das Backend unverändert, darum können Tests weiterhin
vergleichen, ob genau diese Bytes zurückkommen.
"""

import io

from PIL import Image


def bild(format_: str, groesse=(8, 8), farbe=(200, 30, 30), **speichern) -> bytes:
    """Ein einfarbiges Bild im Format "PNG", "JPEG" oder "WEBP" als Bytes."""
    ziel = io.BytesIO()
    Image.new("RGB", groesse, farbe).save(ziel, format_, **speichern)
    return ziel.getvalue()


def bild_mit_gps(format_: str, drehung: int | None = None) -> bytes:
    """Ein Foto wie vom Handy: mit GPS-Ort, Gerätename und auf Wunsch einer Drehungs-Angabe
    (6 = „um 90° drehen“, Handy hochkant gehalten). Das Bild selbst ist 40 × 20 Pixel groß."""
    exif = Image.Exif()
    exif[0x8825] = {1: "N", 2: (49.0, 27.0, 10.0), 3: "E", 4: (11.0, 4.0, 30.0)}  # GPS: Nürnberg
    exif[0x0110] = "Testhandy 15"  # Gerätename
    if drehung:
        exif[0x0112] = drehung
    return bild(format_, groesse=(40, 20), exif=exif.tobytes())


PNG = bild("PNG")
JPEG = bild("JPEG")
