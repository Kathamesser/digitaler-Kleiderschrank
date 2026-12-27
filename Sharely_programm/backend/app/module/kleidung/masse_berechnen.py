"""Maße eines Kleidungsstücks aus Größe und Eigenschaften berechnen (Maßeingabe, 08.12.2026).

Beschreibung: docs/datenmodell/MASSEINGABE.md (Abschnitt 4 bis 6). Reines Python, ohne Datenbank.

Einfach erklärt: Der Nutzer gibt „Damen, M, gerade geschnitten“ an. Hier wird daraus eine Liste
von Maßen an den Messpunkten des Avatars, z. B. Brust 91,5 cm. Jedes Maß bekommt eine Herkunft:
- "groesse": steht so in der Größentabelle oder folgt direkt aus der Angabe (W/L, BH, EU …),
- "hochgerechnet": steht in keiner Tabelle, sondern ist von der Standardfigur hochgerechnet,
- "gemessen": hat der Nutzer selbst eingetragen (überschreibt alles andere).
Werte aus der Größe sind Körpermaße („passt zu einem Körper mit …“); selbst gemessene Werte sind
Maße des Teils. Das Passform-Modul vergleicht beides unterschiedlich (MASSEINGABE.md Abschnitt 4).
"""

from math import sqrt

from app.core import wertelisten as wl

# Welche Größe zum Hochrechnen dient: Oberkörper über die Brust, Unterkörper über die Taille (Bund)
UNTERKOERPER = {"hosen", "roecke"}
OBERTEILE = {"shirts", "pullover", "jacken"}


def _mitte(spanne: tuple[float, float]) -> float:
    return (spanne[0] + spanne[1]) / 2


def _tabelle(abteilung: str) -> dict:
    return wl.GROESSENTABELLE_DAMEN if abteilung == "damen" else wl.GROESSENTABELLE_HERREN


def _zeile(abteilung: str, zahlen: tuple) -> dict[str, float]:
    """Körpermaße einer Größe; bei Buchstaben (zwei Zahlengrößen) der Mittelwert beider Zeilen."""
    tabelle = _tabelle(abteilung)
    zeilen = [{mp: _mitte(sp) for mp, sp in tabelle[z].items()} for z in zahlen]
    return {mp: sum(z[mp] for z in zeilen) / len(zeilen) for mp in zeilen[0]}


def _zeile_nach_wert(abteilung: str, messpunkt: str, wert: float) -> dict[str, float]:
    """Körpermaße der (gedachten) Größe, bei der `messpunkt` genau `wert` ist: zwischen zwei
    Tabellenzeilen wird gleichmäßig verteilt (für Jeans W/L über die Bundweite)."""
    reihen = [{mp: _mitte(sp) for mp, sp in z.items()} for _, z in sorted(_tabelle(abteilung).items())]
    if wert <= reihen[0][messpunkt]:
        return reihen[0]
    for a, b in zip(reihen, reihen[1:]):
        if wert <= b[messpunkt]:
            t = (wert - a[messpunkt]) / (b[messpunkt] - a[messpunkt])
            return {mp: a[mp] + t * (b[mp] - a[mp]) for mp in a}
    return reihen[-1]


def _koerper_der_groesse(art: str, groesse: dict) -> tuple[str, dict[str, float]]:
    """(Abteilung für die Standardfigur, Körpermaße aus der Tabelle) für Buchstabe, Zahl, W/L, Kragenweite."""
    abteilung = "damen" if groesse["abteilung"] == "damen" else "herren"  # Unisex = Herren
    system, wert = groesse["system"], groesse["wert"]
    if system == "buchstabe":
        return abteilung, _zeile(abteilung, wl.BUCHSTABE_ZU_ZAHL[abteilung][wert])
    if system == "zahl":
        return abteilung, _zeile(abteilung, (wert,))
    if system == "kragenweite":
        return abteilung, _zeile(abteilung, wl.BUCHSTABE_ZU_ZAHL[abteilung][wl.KRAGENWEITE_ZU_BUCHSTABE[wert]])
    if system == "wl":
        return abteilung, _zeile_nach_wert(abteilung, "waist-circ", wert["w"] * 2.54)
    raise ValueError(system)


def _hochrechnen(messpunkt: str, standard: dict, verhaeltnis: float) -> float:
    """Umfänge wachsen mit der Größe, Breiten schwächer (Wurzel), Längen gar nicht."""
    if messpunkt.endswith("-circ"):
        return standard[messpunkt] * verhaeltnis
    if messpunkt == "schulterbreite_ruecken":
        return standard[messpunkt] * sqrt(verhaeltnis)
    return standard[messpunkt]


def _welche_messpunkte(art: str, e: dict, system: str | None) -> list[str]:
    """Messpunkte der Kleidungsart, die bei diesen Eigenschaften gebraucht werden (Abschnitt 5)."""
    punkte = list(wl.MESSPUNKTE_JE_KLEIDUNGSART[art])
    art = wl.regel_art(art)  # z. B. Hemden wie Shirts, Shorts wie Hosen (wl.REGELN_WIE)
    weg = set()
    aermel = e.get("aermel")
    if aermel in ("kurz", "dreiviertel", "ohne"):
        weg.add("armlaenge")
    if aermel == "ohne":
        weg.add("upperarm-circ")
    if art == "pullover" and e.get("kragen") != "rollkragen":
        weg.add("neck-circ")
    if art == "shirts" and e.get("kragen") != "hemdkragen" and system != "kragenweite":
        weg.add("neck-circ")
    if art in ("shirts", "pullover") and e.get("laenge") == "cropped":
        weg.add("hips-circ")
    if art == "jacken" and e.get("laenge") == "kurz":
        weg.add("hips-circ")
    if art == "hosen":
        if e.get("beinlaenge") != "lang":
            weg.add("schrittlaenge")
        if e.get("schnitt") not in ("skinny", "slim"):
            weg |= {"knee-circ", "calf-circ"}
        if e.get("schnitt") != "skinny":
            weg.add("ankle-circ")
    if art == "roecke":
        if e.get("schnitt") == "ausgestellt":
            weg.add("hips-circ")
        if not (e.get("schnitt") == "eng" and e.get("laenge") in ("mini", "knielang")):
            weg.add("thigh-circ")
    if art == "kleider":
        if e.get("schnitt") in ("a_linie", "empire"):
            weg.add("hips-circ")
        if e.get("schnitt") != "empire":
            weg.add("underbust-circ")
    if art == "einteiler" and e.get("beinlaenge") != "lang":
        weg.add("schrittlaenge")
    if art == "unterwaesche":
        behalten = {"bh": {"underbust-circ", "bust-circ"}, "slip": {"hips-circ", "thigh-circ"},
                    "unterhemd": {"bust-circ"}}[e.get("unterart") or "slip"]
        weg |= set(punkte) - behalten
    if art == "schuhe" and e.get("schuhart") != "stiefel":
        weg.add("calf-circ")
    return [p for p in punkte if p not in weg]


def _aus_groesse(art: str, groesse: dict | None, e: dict, punkte: list[str]) -> dict[str, tuple[float, str]]:
    """Maße an `punkte`, die aus der Größe folgen: messpunkt → (cm, herkunft)."""
    art = wl.regel_art(art)  # z. B. Hemden wie Shirts, Shorts wie Hosen (wl.REGELN_WIE)
    system = groesse["system"] if groesse else None
    werte: dict[str, tuple[float, str]] = {}
    if groesse and system in ("buchstabe", "zahl", "wl", "kragenweite"):
        abteilung, koerper = _koerper_der_groesse(art, groesse)
        standard = wl.STANDARDFIGUR_DAMEN if abteilung == "damen" else wl.STANDARDFIGUR_HERREN
        verschiebung = wl.FAELLT_AUS_UMFANG_CM[e.get("faellt_aus") or "normal"]
        koerper = {mp: v + (verschiebung if mp.endswith("-circ") else 0) for mp, v in koerper.items()}
        bezug = "waist-circ" if art in UNTERKOERPER or (art == "unterwaesche" and e.get("unterart") == "slip") \
            else "bust-circ"
        verhaeltnis = koerper[bezug] / standard[bezug]
        # Gerader Schnitt (Abschnitt 4): Taille – bei Oberteilen und Kleidern auch Hüfte/Saum – so weit
        # wie die Brust. Beim Empire-Kleid fällt der Stoff ab der Unterbrust, die Taille ebenso.
        schnitt = e.get("schnitt")
        gerade = art not in UNTERKOERPER and (schnitt in ("gerade", "oversize", "weit")
                                              or (art == "kleider" and schnitt == "empire"))
        wie_brust = {"waist-circ"} | ({"hips-circ"} if art in OBERTEILE | {"kleider"} else set())
        for mp in punkte:
            if gerade and mp in wie_brust and "bust-circ" in koerper:
                werte[mp] = (koerper["bust-circ"], "groesse")
            elif art in ("shirts", "pullover") and mp == "hips-circ" and "bust-circ" in koerper:
                werte[mp] = (koerper["bust-circ"], "groesse")  # Saum eines taillierten Oberteils
            elif mp in koerper:
                werte[mp] = (koerper[mp], "groesse")
            elif mp in standard:
                werte[mp] = (_hochrechnen(mp, standard, verhaeltnis), "hochgerechnet")
        if "schrittlaenge" in punkte:
            if system == "wl" and "l" in groesse["wert"]:
                werte["schrittlaenge"] = (groesse["wert"]["l"] * 2.54, "groesse")
            elif "schrittlaenge" in werte:
                cm, herkunft = werte["schrittlaenge"]
                werte["schrittlaenge"] = (cm + wl.GROESSENVARIANTE_INNENBEIN_CM[e.get("groessenvariante") or "normal"],
                                          herkunft)
        if system == "kragenweite" and "neck-circ" in punkte:
            werte["neck-circ"] = (float(groesse["wert"]), "groesse")
    elif groesse and system == "bh":
        band, cup = groesse["wert"]["band"], groesse["wert"]["cup"]
        zuschlag = wl.BH_CUP_ERSTER_ZUSCHLAG_CM + (wl.BH_CUPS.index(cup) - 1) * wl.BH_CUP_SCHRITT_CM
        werte["underbust-circ"] = (float(band), "groesse")
        werte["bust-circ"] = (band + zuschlag, "groesse")
    elif groesse and system in ("eu", "socken", "innenlaenge"):
        if system == "innenlaenge":
            cm = groesse["wert"]
        else:
            eu = groesse["wert"] if system == "eu" else (groesse["wert"]["von"] + groesse["wert"]["bis"]) / 2
            eu += wl.FAELLT_AUS_SCHUHGROESSE[e.get("faellt_aus") or "normal"]
            cm = eu / 1.5  # Pariser Stich: Innenlänge = EU-Größe ÷ 1,5
        werte["fusslaenge"] = (cm, "groesse")
    return werte


def berechnen(art: str, groesse: dict | None, eigenschaften: dict, gemessen: list[dict]) -> list[dict]:
    """Alle Maße des Teils: aus der Größe, hochgerechnet und selbst gemessen (gemessen gewinnt).

    groesse und eigenschaften wie in der Datenbank (model_dump), gemessen = vom Nutzer eingetragene
    Maße [{messpunkt, wert_cm}]. Rückgabe sortiert wie MESSPUNKTE_JE_KLEIDUNGSART."""
    e = eigenschaften or {}
    system = groesse["system"] if groesse else None
    punkte = _welche_messpunkte(art, e, system)
    werte = _aus_groesse(art, groesse, e, punkte)

    # Schaft bei Stiefeln: eigener cm-Wert oder Standard der Stufe (nur Hinweis)
    if "calf-circ" in punkte and art == "schuhe":
        if e.get("schaftweite_cm"):
            werte["calf-circ"] = (e["schaftweite_cm"], "gemessen")
        else:
            werte["calf-circ"] = (wl.STANDARD_SCHAFTWEITE_CM[e.get("schaftweite") or "normal"], "hochgerechnet")

    for mass in gemessen:
        werte[mass["messpunkt"]] = (mass["wert_cm"], "gemessen")

    reihenfolge = list(wl.MESSPUNKTE_JE_KLEIDUNGSART[art])
    return [{"messpunkt": mp, "wert_cm": round(float(cm), 1), "herkunft": herkunft}
            for mp, (cm, herkunft) in sorted(werte.items(), key=lambda x: reihenfolge.index(x[0]))
            if mp in punkte or herkunft == "gemessen"]


# ---------------------------------------------------------------------------
# Grenzen für „Genaue Maße“ (Wunsch Christian, 08.12.2026)
# Ein selbst gemessener Wert muss zur gewählten Größe passen, aber großzügig: Teile fallen sehr
# unterschiedlich aus, oversize kann weit über dem Körpermaß liegen. Spielraum als Faktor auf das
# Maß der Größe. Ohne Größe gilt die ganze Spanne von der kleinsten bis zur größten Größe.
# ---------------------------------------------------------------------------

SPIELRAUM = {"umfang": (0.75, 1.5), "laenge": (0.75, 1.3), "fuss": (0.85, 1.2)}


def _spielraum(messpunkt: str) -> tuple[float, float]:
    if messpunkt == "fusslaenge":
        return SPIELRAUM["fuss"]
    return SPIELRAUM["umfang"] if messpunkt.endswith("-circ") else SPIELRAUM["laenge"]


def _spanne(messpunkt: str, cm: float) -> tuple[float, float]:
    unten, oben = _spielraum(messpunkt)
    return cm * unten, cm * oben


def _alle_groessen(art: str) -> list[dict]:
    """Kleinste bis größte Größe jeder Schreibweise der Kleidungsart (für die Spanne ohne Größe)."""
    systeme = set(wl.EINGABE_JE_KLEIDUNGSART[art]["groessen_systeme"])
    if art == "unterwaesche":
        systeme = {s for liste in wl.GROESSEN_SYSTEME_JE_UNTERART.values() for s in liste}
    groessen = []
    if systeme & {"buchstabe", "zahl", "wl", "kragenweite"}:
        groessen += [{"system": "zahl", "abteilung": abteilung, "wert": zahl}
                     for abteilung in ("damen", "herren") for zahl in _tabelle(abteilung)]
    if "bh" in systeme:
        band_von, band_bis = wl.BEREICHE["bh_band"][:2]
        groessen += [{"system": "bh", "wert": {"band": band_von, "cup": wl.BH_CUPS[0]}},
                     {"system": "bh", "wert": {"band": band_bis, "cup": wl.BH_CUPS[-1]}}]
    if systeme & {"eu", "socken", "innenlaenge"}:
        groessen += [{"system": "eu", "wert": w} for w in wl.BEREICHE["eu"][:2]]
        groessen += [{"system": "innenlaenge", "wert": w} for w in wl.BEREICHE["innenlaenge"][:2]]
    return groessen


def grenzen(art: str, groesse: dict | None, eigenschaften: dict | None) -> dict[str, tuple[int, int]]:
    """Erlaubte Spanne (von, bis) in ganzen cm für jedes selbst gemessene Maß der Kleidungsart.

    Mit Größe: Maß der Größe × Spielraum. Ohne Größe (oder wenn die Größe zu einem Messpunkt
    nichts sagt): von der kleinsten bis zur größten Größe, jeweils mit Spielraum."""
    e = eigenschaften or {}
    punkte = list(wl.MESSPUNKTE_JE_KLEIDUNGSART[art])
    gesamt: dict[str, tuple[float, float]] = {}
    for g in _alle_groessen(art):
        for mp, (cm, _) in _aus_groesse(art, g, e, punkte).items():
            von, bis = _spanne(mp, cm)
            alt = gesamt.get(mp, (von, bis))
            gesamt[mp] = (min(alt[0], von), max(alt[1], bis))
    if "calf-circ" in punkte and art == "schuhe":  # Schaftweite: eigene Spanne der Eingabe
        von, bis = wl.BEREICHE["schaftweite_cm"][:2]
        gesamt["calf-circ"] = _spanne("calf-circ", von)[0], _spanne("calf-circ", bis)[1]

    aus_groesse = _aus_groesse(art, groesse, e, punkte) if groesse else {}
    ergebnis = {}
    for mp in punkte:
        if mp in aus_groesse:
            von, bis = _spanne(mp, aus_groesse[mp][0])
        elif mp in gesamt:
            von, bis = gesamt[mp]
        else:
            von, bis = 1, 300
        ergebnis[mp] = (max(1, int(von)), min(300, int(-(-bis // 1))))
    return ergebnis
