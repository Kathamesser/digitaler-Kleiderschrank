"""Bilderkennung: aus dem Foto die Kleidungsart vorschlagen (Issue #108, Christian).

Entscheidung Christian, 27.12.2026: Das Modell läuft auf dem eigenen Server, nicht bei einem
KI-Anbieter. So verlässt kein Kleidungsfoto Sharely. Das Ergebnis ist nur ein Vorschlag; der
Nutzer kann ihn auf der Hochladen-Seite jederzeit ändern. Das Foto wird hier nicht gespeichert.

So funktioniert es, einfach erklärt:
- Das fertige Modell **Marqo-FashionSigLIP** (frei nutzbar, Apache 2.0) macht aus einem Foto eine
  Zahlenreihe („Vektor“), die beschreibt, was zu sehen ist. Aus einem Text wie „a jacket“ kann es
  ebenfalls einen Vektor machen. Passen Bild und Text zusammen, sind sich beide Vektoren ähnlich.
- Die Vektoren der Texte ändern sich nie. Sie sind deshalb einmal vorab berechnet und liegen in
  erkennung_texte.json. Der Server braucht nur den Teil des Modells, der Bilder liest.
- Gewonnen hat die Kleidungsart, deren Text dem Foto am ähnlichsten ist.

Texte neu berechnen und Trefferquote messen: app/bilderkennung.py.
"""

import hashlib
import io
import json
import threading
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings

# Feste Version des Modells (Commit bei Hugging Face), damit sich nie unbemerkt etwas ändert
QUELLE = "https://huggingface.co/Marqo/marqo-fashionSigLIP/resolve/c56244cc94f92419e8369fa71efdaf403b124ce8"
MODELL_DATEI = "onnx/vision_model_uint8.onnx"  # verkleinerte Fassung, 94 MB
# Prüfsumme: stimmt sie nicht, ist die Datei beschädigt oder ausgetauscht und wird nicht benutzt
MODELL_SHA256 = "f1009cfce0eedd409f601e8351eedab72e8529641105eee6517821a9a634a2f4"

TEXTE_DATEI = Path(__file__).with_name("erkennung_texte.json")

# Beschreibungen je Kleidungsart. Englisch, weil das Modell damit trainiert wurde. Mehrere je Art,
# weil z. B. unter „Jacken“ auch Mäntel, Blazer und Westen fallen; es zählt die ähnlichste.
# Nach einer Änderung hier: python -m app.bilderkennung texte
BESCHREIBUNGEN = {
    "tops": ["a tank top", "a blouse", "a button-up shirt", "a crop top", "a camisole", "a long sleeve top"],
    "t_shirts": ["a t-shirt", "a polo shirt"],
    "pullover": ["a sweater", "a hoodie", "a sweatshirt", "a cardigan"],
    "hosen": ["pants", "jeans", "shorts", "leggings", "sweatpants"],
    "roecke": ["a skirt", "a mini skirt", "a long skirt"],
    "kleider": ["a dress", "a long evening dress", "a summer dress"],
    "jacken": ["a jacket", "a coat", "a blazer", "a vest", "a puffer jacket"],
    "schuhe": ["shoes", "sneakers", "boots", "sandals", "high heels"],
    "socken": ["socks", "a pair of socks", "knee high socks"],
    "unterwaesche": ["underwear", "a bra", "panties", "boxer shorts"],
    "einteiler": ["a jumpsuit", "overalls", "a romper", "a one-piece swimsuit"],
    "accessoires": ["a hat", "a cap", "a scarf", "a belt", "a handbag", "sunglasses", "gloves", "jewelry", "a tie"],
}

# Ab dieser Sicherheit (0 bis 1) wählt die Seite die Kleidungsart vor
SICHER_AB = 0.6
# So stark zieht das Modell ähnliche und unähnliche Texte auseinander (Vorgabe des Herstellers)
SCHAERFE = 100.0
KANTE = 224  # Bildgröße, mit der das Modell arbeitet


class BildUnlesbar(Exception):
    """Die Datei lässt sich nicht als Bild lesen."""


class Erkenner:
    """Das geladene Modell samt Text-Vektoren."""

    def __init__(self, modell: Path, texte: Path = TEXTE_DATEI):
        import numpy as np
        import onnxruntime as ort

        optionen = ort.SessionOptions()
        optionen.intra_op_num_threads = 2  # dem restlichen Backend Rechenzeit lassen
        optionen.enable_cpu_mem_arena = False  # Arbeitsspeicher nach jedem Bild wieder freigeben
        self._modell = ort.InferenceSession(str(modell), optionen, providers=["CPUExecutionProvider"])
        self._eingang = self._modell.get_inputs()[0].name
        daten = json.loads(texte.read_text(encoding="utf-8"))
        if daten["beschreibungen"] != BESCHREIBUNGEN:
            raise ValueError("erkennung_texte.json passt nicht zu BESCHREIBUNGEN: python -m app.bilderkennung texte")
        self._texte = {art: np.array(vektoren, dtype=np.float32) for art, vektoren in daten["vektoren"].items()}

    def bewerten(self, foto: bytes) -> list[tuple[str, float]]:
        """Alle Kleidungsarten mit ihrer Sicherheit (zusammen 1), die beste zuerst."""
        import numpy as np

        [ergebnis] = self._modell.run(["image_embeds"], {self._eingang: bild_vorbereiten(foto)})
        vektor = ergebnis[0] / np.linalg.norm(ergebnis[0])
        punkte = np.array([(v @ vektor).max() for v in self._texte.values()]) * SCHAERFE
        anteile = np.exp(punkte - punkte.max())  # Softmax: aus Ähnlichkeiten werden Anteile
        anteile /= anteile.sum()
        return sorted(zip(self._texte, anteile.tolist()), key=lambda paar: -paar[1])


def bild_vorbereiten(foto: bytes):
    """Foto → Zahlen, wie das Modell sie erwartet: aufgerichtet, 224 × 224 Pixel, Werte von -1 bis 1."""
    import numpy as np

    try:
        with Image.open(io.BytesIO(foto)) as bild:
            bild = ImageOps.exif_transpose(bild)  # Handy-Hochkantfotos aufrichten
            if bild.has_transparency_data:  # freigestellte Teile auf Weiß statt auf Schwarz
                bild = bild.convert("RGBA")
                bild = Image.alpha_composite(Image.new("RGBA", bild.size, "white"), bild)
            bild = bild.convert("RGB").resize((KANTE, KANTE), Image.Resampling.BICUBIC)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as fehler:
        raise BildUnlesbar() from fehler
    werte = np.asarray(bild, dtype=np.float32) / 127.5 - 1.0
    return werte.transpose(2, 0, 1)[None]  # Reihenfolge Farbe, Höhe, Breite; davor „1 Bild“


# ---------------------------------------------------------------- Modell holen und laden

_erkenner: Erkenner | None = None


def datei_holen(datei: str, sha256: str = "") -> Path:
    """Datei des Modells aus dem Modell-Ordner; fehlt sie, einmalig herunterladen."""
    ziel = Path(get_settings().modell_ordner) / Path(datei).name
    if not ziel.exists():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        halb = ziel.with_name(ziel.name + ".teil")  # erst fertig geladen bekommt sie den richtigen Namen
        with urllib.request.urlopen(f"{QUELLE}/{datei}", timeout=60) as antwort, halb.open("wb") as f:
            while stueck := antwort.read(1024 * 1024):
                f.write(stueck)
        halb.replace(ziel)
    if sha256:
        with ziel.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != sha256:
                raise ValueError(f"Prüfsumme von {ziel.name} stimmt nicht. Datei löschen und neu starten.")
    return ziel


def _laden() -> None:
    global _erkenner
    try:
        _erkenner = Erkenner(datei_holen(MODELL_DATEI, MODELL_SHA256))
        print("Bilderkennung bereit.", flush=True)
    except Exception as fehler:  # ohne Modell läuft Sharely weiter, nur ohne Vorschlag
        print(f"HINWEIS: Bilderkennung nicht verfügbar: {fehler}", flush=True)


def starten() -> None:
    """Beim Start der App: Modell im Hintergrund laden, damit der Start nicht darauf wartet."""
    if get_settings().bilderkennung:
        threading.Thread(target=_laden, daemon=True).start()


def vorschlagen(foto: bytes) -> dict:
    """Antwort für die Hochladen-Seite: die drei wahrscheinlichsten Kleidungsarten.
    `verfuegbar` ist False, solange das Modell noch lädt oder abgeschaltet ist."""
    if _erkenner is None:
        return {"verfuegbar": False, "sicher": False, "vorschlaege": []}
    beste = _erkenner.bewerten(foto)[:3]
    return {
        "verfuegbar": True,
        "sicher": beste[0][1] >= SICHER_AB,
        "vorschlaege": [{"kleidungsart": art, "sicherheit": round(wert, 3)} for art, wert in beste],
    }
