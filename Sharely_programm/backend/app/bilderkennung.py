"""Werkzeug zur Bilderkennung (app/module/kleidung/erkennung.py). Aufruf im Ordner backend:

    python -m app.bilderkennung texte            Text-Vektoren neu berechnen (nach Änderung der Beschreibungen).
                                                 Braucht einmalig `pip install tokenizers` und lädt 440 MB.
    python -m app.bilderkennung testen ORDNER    Trefferquote messen. Im ORDNER liegt je Kleidungsart ein
                                                 Unterordner mit Fotos (tops, t_shirts, hosen …).
"""

import json
import sys
import time
from pathlib import Path

from app.module.kleidung import erkennung as e

FOTOS = {".jpg", ".jpeg", ".png", ".webp"}


def texte() -> None:
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    zerlegen = Tokenizer.from_file(str(e.datei_holen("tokenizer.json")))
    zerlegen.enable_truncation(64)
    zerlegen.enable_padding(length=64, pad_id=1, pad_token="</s>")  # so wurde das Modell trainiert
    modell = ort.InferenceSession(str(e.datei_holen("onnx/text_model.onnx")), providers=["CPUExecutionProvider"])
    vektoren = {}
    for art, saetze in e.BESCHREIBUNGEN.items():
        ids = np.array([k.ids for k in zerlegen.encode_batch(saetze)], dtype=np.int64)
        [v] = modell.run(["text_embeds"], {"input_ids": ids})
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
        vektoren[art] = [[round(float(x), 5) for x in zeile] for zeile in v]
    e.TEXTE_DATEI.write_text(
        json.dumps({"beschreibungen": e.BESCHREIBUNGEN, "vektoren": vektoren}, ensure_ascii=False), encoding="utf-8")
    print(f"Geschrieben: {e.TEXTE_DATEI}")


def testen(ordner: Path) -> None:
    unbekannt = [o.name for o in ordner.iterdir() if o.is_dir() and o.name not in e.BESCHREIBUNGEN]
    if unbekannt:
        sys.exit(f"Unbekannte Kleidungsarten: {', '.join(unbekannt)}. Möglich: {', '.join(e.BESCHREIBUNGEN)}")
    fotos = [f for f in sorted(ordner.glob("*/*")) if f.suffix.lower() in FOTOS]
    if not fotos:
        sys.exit("Keine Fotos gefunden.")
    erkenner = e.Erkenner(e.datei_holen(e.MODELL_DATEI, e.MODELL_SHA256))
    richtig = in_drei = sicher = sicher_richtig = 0
    start = time.perf_counter()
    for foto in fotos:
        art = foto.parent.name
        bewertung = erkenner.bewerten(foto.read_bytes())
        erste, wert = bewertung[0]
        richtig += erste == art
        in_drei += art in [a for a, _ in bewertung[:3]]
        if wert >= e.SICHER_AB:
            sicher += 1
            sicher_richtig += erste == art
        print(f"{'ok    ' if erste == art else 'FALSCH'} {art:13} erkannt: "
              + ", ".join(f"{a} {w:.0%}" for a, w in bewertung[:3]) + f"   {foto.name}")
    dauer = (time.perf_counter() - start) / len(fotos) * 1000
    print(f"\n{len(fotos)} Fotos, {dauer:.0f} ms je Foto\nErster Vorschlag richtig: {richtig}"
          f"\nUnter den ersten drei: {in_drei}\nVorgewählt (ab {e.SICHER_AB:.0%}): {sicher}, davon richtig: {sicher_richtig}")


if __name__ == "__main__":
    if sys.argv[1:] == ["texte"]:
        texte()
    elif len(sys.argv) == 3 and sys.argv[1] == "testen":
        testen(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
