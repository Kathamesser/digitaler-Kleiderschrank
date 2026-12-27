"""Tests der Bilderkennung (Issue #108). Statt des echten Modells (94 MB) rechnet eine Attrappe;
die Trefferquote mit echten Fotos misst `python -m app.bilderkennung testen`."""

import io
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core import wertelisten as wl
from app.main import app
from app.module.kleidung import erkennung
from tests.bilder_hilfe import JPEG, PNG, bild_mit_gps

ADRESSE = "/api/kleidung/erkennen"


class ErkennerAttrappe:
    def __init__(self, *bewertung):
        self.bewertung = list(bewertung)

    def bewerten(self, foto):
        erkennung.bild_vorbereiten(foto)
        return self.bewertung


def schicken(foto: bytes):
    return TestClient(app).post(ADRESSE, files={"bild": ("foto.jpg", foto)})


def test_jede_kleidungsart_hat_beschreibungen():
    assert list(erkennung.BESCHREIBUNGEN) == list(wl.KLEIDUNGSARTEN)
    assert all(erkennung.BESCHREIBUNGEN.values())


def test_text_vektoren_passen_zu_den_beschreibungen():
    daten = json.loads(erkennung.TEXTE_DATEI.read_text(encoding="utf-8"))
    assert daten["beschreibungen"] == erkennung.BESCHREIBUNGEN, "python -m app.bilderkennung texte ausführen"
    for art, saetze in erkennung.BESCHREIBUNGEN.items():
        v = np.array(daten["vektoren"][art])
        assert v.shape == (len(saetze), 768)
        assert np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-3)


def test_nur_angemeldet():
    assert schicken(JPEG).status_code == 401


def test_sicherer_vorschlag(monkeypatch, als_test_nutzer):
    monkeypatch.setattr(erkennung, "_erkenner", ErkennerAttrappe(("hosen", 0.9), ("roecke", 0.06), ("tops", 0.03), ("kleider", 0.01)))
    antwort = schicken(JPEG)
    assert antwort.status_code == 200
    assert antwort.json() == {"verfuegbar": True, "sicher": True, "vorschlaege": [
        {"kleidungsart": "hosen", "sicherheit": 0.9}, {"kleidungsart": "roecke", "sicherheit": 0.06},
        {"kleidungsart": "tops", "sicherheit": 0.03}]}


def test_unsicherer_vorschlag(monkeypatch, als_test_nutzer):
    monkeypatch.setattr(erkennung, "_erkenner", ErkennerAttrappe(("hosen", 0.4), ("roecke", 0.35)))
    assert schicken(PNG).json()["sicher"] is False


def test_ohne_modell_kein_vorschlag(monkeypatch, als_test_nutzer):
    monkeypatch.setattr(erkennung, "_erkenner", None)
    assert schicken(JPEG).json() == {"verfuegbar": False, "sicher": False, "vorschlaege": []}


@pytest.mark.parametrize("datei", [b"kein Bild", JPEG[:40]])
def test_kein_bild(monkeypatch, als_test_nutzer, datei):
    monkeypatch.setattr(erkennung, "_erkenner", ErkennerAttrappe(("hosen", 1.0)))
    assert schicken(datei).status_code == 415


def test_zu_grosses_bild(monkeypatch, als_test_nutzer):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "max_bild_mb", 0)
    assert schicken(JPEG).status_code == 413


def test_bild_vorbereiten():
    werte = erkennung.bild_vorbereiten(bild_mit_gps("JPEG", drehung=6))
    assert werte.shape == (1, 3, 224, 224) and werte.dtype == np.float32
    assert -1 <= werte.min() and werte.max() <= 1
    durchsichtig = io.BytesIO()
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(durchsichtig, "PNG")
    assert erkennung.bild_vorbereiten(durchsichtig.getvalue()).min() == 1  # weiß, nicht schwarz


def test_beschaedigte_modelldatei_wird_nicht_benutzt(monkeypatch, tmp_path):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "modell_ordner", str(tmp_path))
    (tmp_path / "modell.onnx").write_bytes(b"kaputt")
    with pytest.raises(ValueError, match="Prüfsumme"):
        erkennung.datei_holen("onnx/modell.onnx", "0" * 64)
