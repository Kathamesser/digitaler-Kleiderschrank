"""Tests für app/core/bilder.py: Fotos werden ohne Metadaten (z. B. GPS-Ort) gespeichert."""

import io

import pytest
from PIL import Image

from app.core.bilder import BildDefekt, ohne_metadaten
from tests.bilder_hilfe import bild, bild_mit_gps

FORMATE = [("JPEG", "jpg"), ("PNG", "png"), ("WEBP", "webp")]


def oeffnen(daten: bytes) -> Image.Image:
    return Image.open(io.BytesIO(daten))


@pytest.mark.parametrize("format_, endung", FORMATE)
def test_gps_und_geraet_werden_entfernt(format_, endung):
    vorher = bild_mit_gps(format_)
    assert len(oeffnen(vorher).getexif()) > 0 and b"Testhandy" in vorher  # Ausgangslage: Metadaten drin
    nachher = ohne_metadaten(vorher, endung)
    assert len(oeffnen(nachher).getexif()) == 0
    assert b"Testhandy" not in nachher
    assert oeffnen(nachher).format == format_  # Format bleibt


@pytest.mark.parametrize("format_, endung", FORMATE)
def test_hochkant_foto_wird_vorher_aufgerichtet(format_, endung):
    """Drehung 6 heißt „um 90° drehen“: Aus 40 × 20 wird 20 × 40, sonst läge das Foto
    nach dem Entfernen der Angabe auf der Seite."""
    nachher = ohne_metadaten(bild_mit_gps(format_, drehung=6), endung)
    assert oeffnen(nachher).size == (20, 40)


@pytest.mark.parametrize("format_, endung", FORMATE)
def test_bild_ohne_metadaten_bleibt_unveraendert(format_, endung):
    """Z. B. ein Foto aus dem Kamera-Fenster: kein Neuspeichern, kein Qualitätsverlust."""
    sauber = bild(format_)
    assert ohne_metadaten(sauber, endung) is sauber or ohne_metadaten(sauber, endung) == sauber


def test_jpeg_kommentar_wird_entfernt():
    vorher = bild("JPEG", comment=b"Bei Oma im Garten")
    assert b"Oma" not in ohne_metadaten(vorher, "jpg")


def test_png_textfeld_wird_entfernt():
    from PIL.PngImagePlugin import PngInfo
    text = PngInfo()
    text.add_text("Comment", "Musterstraße 1")
    nachher = ohne_metadaten(bild("PNG", pnginfo=text), "png")
    assert "Musterstraße".encode() not in nachher and "Musterstra".encode() not in nachher


@pytest.mark.parametrize("daten, endung", [
    (b"\xff\xd8\xff\xe0" + b"\x00" * 100, "jpg"),      # Anfang wie JPEG, dahinter kein Bild
    (b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "png"),
    (bild("PNG"), "jpg"),                               # Format passt nicht zur Endung
])
def test_kaputtes_bild_wird_erkannt(daten, endung):
    with pytest.raises(BildDefekt):
        ohne_metadaten(daten, endung)


def test_skript_bereinigt_alte_fotos_nur_mit_ausfuehren(monkeypatch, tmp_path):
    """app/bilder_bereinigen.py: ohne --ausfuehren nur zählen, mit --ausfuehren zurückschreiben;
    Fotos ohne Metadaten bleiben unberührt."""
    import asyncio

    from app.bilder_bereinigen import bereinigen
    from app.core import bildspeicher
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "bildspeicher", "ordner")
    monkeypatch.setattr(get_settings(), "upload_ordner", str(tmp_path))
    alt, sauber = bild_mit_gps("JPEG"), bild("PNG")
    asyncio.run(bildspeicher.speichern("n1/alt.jpg", alt))
    asyncio.run(bildspeicher.speichern("n1/sauber.png", sauber))

    z = asyncio.run(bereinigen(["n1/alt.jpg", "n1/sauber.png", "n1/weg.jpg"], ausfuehren=False))
    assert (z["mit_metadaten"], z["bereinigt"], z["fehlt"]) == (1, 0, 1)
    assert (tmp_path / "n1" / "alt.jpg").read_bytes() == alt  # nichts geändert

    z = asyncio.run(bereinigen(["n1/alt.jpg", "n1/sauber.png"], ausfuehren=True))
    assert z["bereinigt"] == 1
    assert b"Testhandy" not in (tmp_path / "n1" / "alt.jpg").read_bytes()
    assert (tmp_path / "n1" / "sauber.png").read_bytes() == sauber
