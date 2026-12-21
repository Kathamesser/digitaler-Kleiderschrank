"""Schnittmaske aus einem Vorlagenbild erstellen (Regel „Schnittmaske mit Ankerpunkten“, 21.12.2026).

Die Form eines Kleidungsstücks kommt 1:1 aus dem Vorlagenbild: Was im Foto Stoff ist, ist am Avatar Stoff.
Ankerpunkte, die es auf dem Foto und an der Standardfigur gibt, legen fest, wohin das Foto auf die
Vorderansicht der Standardfigur gelegt wird. Dazwischen wird glatt verzerrt (Thin-Plate-Spline),
nie zerschnitten. Das Foto wird an der Mitte gespiegelt, damit links und rechts gleich sind.

Ergebnis:
  <maske>.png  Farbe + Deckkraft im Körperrahmen (Vorderansicht der Standardfigur)
  <werte>.json Rahmen und Anschlusswerte für die Regeln, die das Foto nicht zeigt
               (Träger über die Schulter, Band hinten herum), damit dort nichts abreißt.

Aufruf: python docs/avatar/skripte/schnittmaske_erstellen.py Sharely_programm/assets/avatar/grundkleidung/vorlagen/bh_anker.json
Braucht numpy, scipy, Pillow.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import label, map_coordinates


def main(anker_datei: str) -> None:
    pfad = Path(anker_datei)
    cfg = json.loads(pfad.read_text(encoding="utf-8"))
    foto = np.asarray(Image.open(pfad.parent / cfg["vorlage"]).convert("RGBA")).astype(np.float32)
    h, b = foto.shape[:2]
    mitte = cfg["mitte_x"]

    # 1. Zuschnitt: Teile entfernen, die am Körper woanders liegen (kommen aus festen Regeln)
    for e in cfg["entfernen"]:
        x0, x1 = e["x"]
        y0, y1 = e["y"]
        foto[y0:y1, x0:x1, 3] = 0
    # Nur das größte zusammenhängende Stück behalten: Reste vom Zuschnitt dürfen nicht als Inseln übrig bleiben
    stuecke, n = label(foto[..., 3] > 128)
    if n > 1:
        groesste = np.argmax(np.bincount(stuecke.ravel())[1:]) + 1
        foto[stuecke != groesste, 3] = 0
    # 2. Symmetrie: linke Hälfte gespiegelt auf die rechte
    links = foto[:, : mitte + 1]
    spiegel = links[:, ::-1][:, 1:]
    breite = min(spiegel.shape[1], b - mitte - 1)
    foto[:, mitte + 1 : mitte + 1 + breite] = spiegel[:, :breite]

    # 3. Ankerpunkte beidseitig (Körper x > 0 = rechts im Bild)
    fp, kp = [], []
    for a in cfg["anker"]:
        (fx, fy), (kx, ky) = a["foto"], a["koerper"]
        fp.append((fx, fy)); kp.append((-kx, ky))
        if kx > 0:
            fp.append((2 * mitte - fx, fy)); kp.append((kx, ky))
    fp, kp = np.array(fp, float), np.array(kp, float)
    nach_foto = RBFInterpolator(kp, fp, kernel="thin_plate_spline")

    # 4. Für jeden Pixel des Körperrahmens die Stelle im Foto suchen
    r = cfg["rahmen"]
    ppm = r["pixel_pro_meter"]
    nx = int(round((r["x"][1] - r["x"][0]) * ppm)); ny = int(round((r["y"][1] - r["y"][0]) * ppm))
    xs = r["x"][0] + (np.arange(nx) + 0.5) / ppm
    ys = r["y"][1] - (np.arange(ny) + 0.5) / ppm  # Bildzeile 0 = oben
    X, Y = np.meshgrid(xs, ys)
    # Seite: ab seite_ab_x läuft das Teil waagerecht weiter (so schließt das Band hinten nahtlos an)
    seite = cfg["seite_ab_x"]
    Xk = np.clip(X, -seite, seite)
    q = nach_foto(np.column_stack([Xk.ravel(), Y.ravel()]))
    maske = np.stack([map_coordinates(foto[..., k], [q[:, 1], q[:, 0]], order=1, cval=0).reshape(ny, nx) for k in range(4)], -1)

    # 5. Helligkeit: Stoff so aufhellen, dass der Median fast weiß ist (Licht kommt am Avatar dazu)
    deckt = maske[..., 3] > 128
    hell = np.median(maske[deckt][:, :3].mean(1))
    maske[..., :3] = np.clip(maske[..., :3] * (240.0 / hell), 0, 255)
    maske[..., 3] = np.where(deckt, 255, 0)

    # 6. Anschlusswerte für die Regeln
    def zeile_y(y):
        return int(round((r["y"][1] - y) * ppm))
    def spalte_x(x):
        return int(round((x - r["x"][0]) * ppm))
    zt = zeile_y(cfg["traeger_oben_y"]) + 2
    reihe = np.where(deckt[zt, spalte_x(0.0):])[0]
    tx0, tx1 = reihe.min(), reihe.max()
    spalte = np.where(deckt[:, spalte_x(seite)])[0]
    werte = {
        "rahmen": [r["x"][0], r["y"][0], r["x"][1] - r["x"][0], r["y"][1] - r["y"][0]],
        "traeger_oben_y": cfg["traeger_oben_y"],
        "traeger_x": round(((tx0 + tx1 + 1) / 2) / ppm, 4),
        "traeger_halbe_breite": round(((tx1 - tx0 + 1) / 2) / ppm, 4),
        "band_unten": round(r["y"][1] - (spalte.max() + 1) / ppm, 4),
        "band_oben": round(r["y"][1] - spalte.min() / ppm, 4),
        "seitennaht_x": seite,
        "hinweis": "Erzeugt von docs/avatar/skripte/schnittmaske_erstellen.py, nicht von Hand ändern.",
    }
    Image.fromarray(maske.astype(np.uint8), "RGBA").save(pfad.parent / cfg["maske"])
    (pfad.parent / cfg["werte"]).write_text(json.dumps(werte, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(werte, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
