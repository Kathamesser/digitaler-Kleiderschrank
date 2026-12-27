"""Maße aus Größe und Eigenschaften (app/module/kleidung/masse_berechnen.py, MASSEINGABE.md).

Die erwarteten Zahlen kommen aus den Größentabellen in wertelisten.py: Bei Buchstaben ist es die
Mitte der beiden Zahlengrößen (Damen M = 40/42: Brust 90–93 und 94–97 → 93,5 cm).
"""

import json
from pathlib import Path

from app.core import wertelisten as wl
from app.module.kleidung.masse_berechnen import berechnen

REPO = Path(__file__).resolve().parents[3]
PULLI = {"schnitt": "gerade", "aermel": "lang", "kragen": "normal", "laenge": "normal", "faellt_aus": "normal"}


def als_dict(masse):
    return {m["messpunkt"]: (m["wert_cm"], m["herkunft"]) for m in masse}


def test_pullover_damen_m_gerade():
    m = als_dict(berechnen("pullover", {"abteilung": "damen", "system": "buchstabe", "wert": "M"}, PULLI, []))
    assert m["bust-circ"] == (93.5, "groesse")
    # gerader Schnitt: Taille und Saum so weit wie die Brust
    assert m["waist-circ"] == (93.5, "groesse") and m["hips-circ"] == (93.5, "groesse")
    assert m["schulterbreite_ruecken"][1] == m["upperarm-circ"][1] == m["armlaenge"][1] == "hochgerechnet"
    assert "neck-circ" not in m  # Hals nur bei Rollkragen


def test_tailliert_nimmt_die_taille_der_tabelle():
    m = als_dict(berechnen("pullover", {"abteilung": "damen", "system": "zahl", "wert": 40},
                           {**PULLI, "schnitt": "tailliert"}, []))
    assert m["waist-circ"] == (76.5, "groesse")


def test_unisex_ist_herren_und_faellt_aus():
    unisex = als_dict(berechnen("pullover", {"abteilung": "unisex", "system": "buchstabe", "wert": "M"}, PULLI, []))
    herren = als_dict(berechnen("pullover", {"abteilung": "herren", "system": "buchstabe", "wert": "M"}, PULLI, []))
    assert unisex == herren and herren["bust-circ"] == (97.5, "groesse")
    klein = als_dict(berechnen("pullover", {"abteilung": "herren", "system": "buchstabe", "wert": "M"},
                               {**PULLI, "faellt_aus": "klein"}, []))
    assert klein["bust-circ"] == (95.5, "groesse")


def test_aermel_kragen_und_cropped():
    g = {"abteilung": "damen", "system": "buchstabe", "wert": "S"}
    ohne = als_dict(berechnen("pullover", g, {**PULLI, "aermel": "ohne", "kragen": "rollkragen", "laenge": "cropped"}, []))
    assert "armlaenge" not in ohne and "upperarm-circ" not in ohne and "hips-circ" not in ohne
    assert ohne["neck-circ"][1] == "hochgerechnet"
    drei = als_dict(berechnen("pullover", g, {**PULLI, "aermel": "dreiviertel"}, []))
    assert "armlaenge" not in drei and "upperarm-circ" in drei


def test_hemd_mit_kragenweite():
    m = als_dict(berechnen("tops", {"abteilung": "herren", "system": "kragenweite", "wert": 40},
                           {"schnitt": "tailliert", "aermel": "lang", "kragen": "hemdkragen"}, []))
    assert m["neck-circ"] == (40.0, "groesse")
    assert m["bust-circ"] == (97.5, "groesse")  # 39/40 = M


def test_jeans_w_l():
    m = als_dict(berechnen("hosen", {"abteilung": "herren", "system": "wl", "wert": {"w": 32, "l": 32}},
                           {"schnitt": "skinny", "beinlaenge": "lang"}, []))
    assert m["waist-circ"] == (81.3, "groesse") and m["schrittlaenge"] == (81.3, "groesse")
    assert m["hips-circ"][1] == "hochgerechnet"  # keine Hüfte in der Herren-Tabelle
    assert {"knee-circ", "calf-circ", "ankle-circ"} <= set(m)
    gerade = als_dict(berechnen("hosen", {"abteilung": "damen", "system": "wl", "wert": {"w": 30}},
                                {"schnitt": "gerade", "beinlaenge": "shorts"}, []))
    assert "schrittlaenge" not in gerade and "ankle-circ" not in gerade and "knee-circ" not in gerade


def test_kurzgroesse_verschiebt_innenbein():
    g = {"abteilung": "herren", "system": "zahl", "wert": 50}
    normal = als_dict(berechnen("hosen", g, {"schnitt": "gerade", "beinlaenge": "lang"}, []))
    kurz = als_dict(berechnen("hosen", g, {"schnitt": "gerade", "beinlaenge": "lang", "groessenvariante": "kurz"}, []))
    assert normal["schrittlaenge"] == (82.0, "groesse") and kurz["schrittlaenge"] == (77.0, "groesse")


def test_rock_und_kleid_je_schnitt():
    g = {"abteilung": "damen", "system": "zahl", "wert": 38}
    ausgestellt = als_dict(berechnen("roecke", g, {"schnitt": "ausgestellt", "laenge": "mini"}, []))
    assert set(ausgestellt) == {"waist-circ"}
    eng = als_dict(berechnen("roecke", g, {"schnitt": "eng", "laenge": "mini"}, []))
    assert set(eng) == {"waist-circ", "hips-circ", "thigh-circ"}
    empire = als_dict(berechnen("kleider", g, {"schnitt": "empire", "aermel": "ohne"}, []))
    assert "hips-circ" not in empire and empire["underbust-circ"][1] == "hochgerechnet"
    assert empire["waist-circ"] == empire["bust-circ"]
    etui = als_dict(berechnen("kleider", g, {"schnitt": "etui", "aermel": "ohne"}, []))
    assert etui["hips-circ"] == (97.0, "groesse") and etui["waist-circ"] == (72.5, "groesse")


def test_bh_socken_schuhe():
    bh = als_dict(berechnen("unterwaesche", {"system": "bh", "wert": {"band": 75, "cup": "B"}}, {"unterart": "bh"}, []))
    assert bh == {"underbust-circ": (75.0, "groesse"), "bust-circ": (90.0, "groesse")}
    aa = als_dict(berechnen("unterwaesche", {"system": "bh", "wert": {"band": 70, "cup": "AA"}}, {"unterart": "bh"}, []))
    assert aa["bust-circ"] == (81.0, "groesse")
    socken = als_dict(berechnen("socken", {"system": "socken", "wert": {"von": 39, "bis": 42}}, {}, []))
    assert socken == {"fusslaenge": (27.0, "groesse")}
    schuh = als_dict(berechnen("schuhe", {"system": "eu", "wert": 39}, {"schuhart": "sneaker"}, []))
    assert schuh == {"fusslaenge": (26.0, "groesse")}
    stiefel = als_dict(berechnen("schuhe", {"system": "eu", "wert": 39}, {"schuhart": "stiefel", "schaftweite": "weit"}, []))
    assert stiefel["calf-circ"] == (41.0, "hochgerechnet")
    eigener = als_dict(berechnen("schuhe", {"system": "innenlaenge", "wert": 25.5},
                                 {"schuhart": "stiefel", "schaftweite_cm": 39}, []))
    assert eigener == {"fusslaenge": (25.5, "groesse"), "calf-circ": (39.0, "gemessen")}


def test_gemessen_gewinnt_und_ohne_groesse():
    m = als_dict(berechnen("pullover", {"abteilung": "damen", "system": "buchstabe", "wert": "M"}, PULLI,
                           [{"messpunkt": "bust-circ", "wert_cm": 100}]))
    assert m["bust-circ"] == (100.0, "gemessen")
    nur = als_dict(berechnen("pullover", None, PULLI, [{"messpunkt": "armlaenge", "wert_cm": 60}]))
    assert nur == {"armlaenge": (60.0, "gemessen")}
    assert berechnen("accessoires", None, {}, []) == []


def test_jede_kleidungsart_und_groesse_rechnet():
    """Keine Kombination aus Kleidungsart, Größe und Vorauswahl wirft einen Fehler."""
    for art, e in wl.EINGABE_JE_KLEIDUNGSART.items():
        vorauswahl = {f: d["vorauswahl"] for f, d in e["eigenschaften"].items()}
        for system in e["groessen_systeme"]:
            for abteilung in ("damen", "herren", "unisex"):
                if system == "buchstabe":
                    werte = wl.BUCHSTABENGROESSEN
                elif system == "zahl":
                    werte = sorted(wl.GROESSENTABELLE_DAMEN if abteilung == "damen" else wl.GROESSENTABELLE_HERREN)
                else:
                    continue
                for w in werte:
                    masse = berechnen(art, {"abteilung": abteilung, "system": system, "wert": w}, vorauswahl, [])
                    assert all(m["wert_cm"] > 0 for m in masse), (art, system, w)


def test_standardfiguren_wie_in_der_glb():
    """STANDARDFIGUR_DAMEN/HERREN = Standardfigur + Wirkung von min_gender/max_gender aus messpunkte.json."""
    datei = json.loads((REPO / "docs/avatar/messpunkte.json").read_text(encoding="utf-8"))
    for figur, target in ((wl.STANDARDFIGUR_DAMEN, "min_gender"), (wl.STANDARDFIGUR_HERREN, "max_gender")):
        for mp, cm in figur.items():
            erwartet = datei["masse"][mp]["standardfigur_cm"] + datei["wirkung_je_target_cm"][target].get(mp, 0)
            assert abs(cm - erwartet) < 0.06, (target, mp)
    for punkte in wl.MESSPUNKTE_JE_KLEIDUNGSART.values():
        assert set(punkte) <= set(wl.STANDARDFIGUR_DAMEN) and set(punkte) <= set(wl.MASSFELDER)


def test_blusen_hemden_und_shorts_nach_fremden_regeln():
    """Blusen und Hemden werden wie Tops berechnet, Shorts wie Hosen (Entscheidung Christian, 27.12.2026)."""
    groesse = {"abteilung": "herren", "system": "kragenweite", "wert": 40}
    e = {"schnitt": "tailliert", "aermel": "lang", "kragen": "hemdkragen"}
    assert berechnen("blusen", groesse, e, []) == berechnen("hemden", groesse, e, []) == berechnen("tops", groesse, e, [])
    groesse = {"abteilung": "damen", "system": "wl", "wert": {"w": 30}}
    e = {"schnitt": "slim", "beinlaenge": "shorts"}
    assert berechnen("shorts", groesse, e, []) == berechnen("hosen", groesse, e, [])


def test_t_shirts_und_socken_nach_fremden_regeln():
    """T-Shirts werden wie Tops berechnet, Socken wie Schuhe (Entscheidung Christian, 15.12.2026)."""
    groesse = {"abteilung": "herren", "system": "kragenweite", "wert": 40}
    e = {"schnitt": "gerade", "kragen": "hemdkragen"}
    assert berechnen("t_shirts", groesse, e, []) == berechnen("tops", groesse, e, [])
    assert wl.MESSPUNKTE_JE_KLEIDUNGSART["t_shirts"] == wl.MESSPUNKTE_JE_KLEIDUNGSART["tops"]
    socke = als_dict(berechnen("socken", {"system": "socken", "wert": {"von": 39, "bis": 42}}, {}, []))
    assert set(socke) == {"fusslaenge"} and socke["fusslaenge"][0] == round(40.5 / 1.5, 1)
    assert als_dict(berechnen("socken", {"system": "eu", "wert": 39}, {}, [])) == \
        als_dict(berechnen("schuhe", {"system": "eu", "wert": 39}, {"schuhart": "sneaker"}, []))
