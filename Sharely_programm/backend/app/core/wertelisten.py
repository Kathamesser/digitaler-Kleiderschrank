"""Feste Wertelisten aus dem ERM (docs/datenmodell/ERM-SHARELY.md, Stand 20.10.2026).

Eine Stelle für alle Listen, die sich nur mit einer Code-Änderung ändern:
Die Datenbank-Prüfregeln (app/core/datenbank_struktur.py) nutzen sie, und die
Module (z. B. kleidung/schemas.py) sollen ihre Enums daraus bauen, damit Code
und Datenbank nie auseinanderlaufen.

Schlüssel: klein, ohne Umlaute, mit `_` getrennt. Anzeigenamen stehen daneben.

Einfach erklärt: Die Listen sind „Wörterbücher“ in der Form {"schluessel": "Anzeigename"}.
Gespeichert wird immer der Schlüssel (z. B. "roecke"), angezeigt der Name (z. B. "Röcke").
So bleibt die Datenbank stabil, auch wenn sich mal ein Anzeigename ändert.
"""

# Kleidungsart: Pflicht-Einordnung eines Kleidungsstücks („eine Auswahl“), in
# dieser Reihenfolge in Auswahl und Filter. Liegt zusätzlich als Collection
# `kleidungsarten` vor, weil daran die 3D-Vorlage hängt.
KLEIDUNGSARTEN = {
    "shirts": "Shirts",
    "tops": "Tops",
    "blusen": "Blusen",
    "hemden": "Hemden",
    "pullover": "Pullover",
    "hosen": "Hosen",
    "shorts": "Shorts",
    "roecke": "Röcke",
    "kleider": "Kleider",
    "jacken": "Jacken",
    "schuhe": "Schuhe",
    "socken": "Socken",
    "bhs": "BHs",
    "unterhosen": "Unterhosen",
    "einteiler": "Einteiler",
    "accessoires": "Accessoires",
}

# Frühere Kleidungsarten und wie sie jetzt heißen: T-Shirts sind seit 27.12.2026 Shirts
# (Entscheidung Christian). Alte Teile zieht `datenbank_einrichten --stammdaten` um; bis dahin
# übersetzt sie kleidung/repository.py beim Lesen.
FRUEHERE_KLEIDUNGSARTEN = {"t_shirts": "shirts"}
# Tops sind seit 30.12.2026 wieder eine eigene Art, jetzt mit klarem Merkmal (Entscheidung Christian):
# ärmellose Oberteile zum Überziehen, vorne nicht durchgehend zu öffnen. Alles mit Ärmeln ist ein Shirt.
# Teile von vorher werden nach der Angabe „Ärmel“ einsortiert (siehe heutige_kleidungsart).
AERMEL_VON_SHIRTS = ["lang", "kurz"]
# Unterwäsche ist seit 27.12.2026 aufgeteilt in BHs und Unterhosen, weil beide später eigene
# Schnitte am Avatar bekommen (Entscheidung Christian). Wohin ein altes Teil gehört, stand in
# `eigenschaften.unterart`; Slips, Boxershorts und Teile ohne Unterart werden Unterhosen.
UNTERWAESCHE_NACH_UNTERART = {"bh": "bhs", "unterhemd": "tops", "socken": "socken"}


def heutige_kleidungsart(art: str | None, eigenschaften: dict | None) -> str | None:
    """Die heutige Kleidungsart zu einer gespeicherten, vielleicht früheren (z. B. "t_shirts" → "shirts")."""
    if art == "unterwaesche":
        return UNTERWAESCHE_NACH_UNTERART.get((eigenschaften or {}).get("unterart"), "unterhosen")
    aermel = (eigenschaften or {}).get("aermel")
    if art in ("shirts", "t_shirts") and aermel == "ohne":
        return "tops"
    if art == "tops" and aermel in AERMEL_VON_SHIRTS:
        return "shirts"
    return FRUEHERE_KLEIDUNGSARTEN.get(art, art)


# Kleidungsarten, die der Nutzer zum Suchen und Zuordnen eigens auswählen kann, die das Backend
# aber wie eine andere Art behandelt (Messpunkte, Zugaben, Maße berechnen, Passform).
# Entschieden von Christian (15.12.2026): Socken wie Schuhe (Fußlänge);
# (27.12.2026): Blusen und Hemden wie Shirts, Shorts wie Hosen; (30.12.2026): Tops wie Shirts.
REGELN_WIE = {"tops": "shirts", "blusen": "shirts", "hemden": "shirts", "shorts": "hosen", "socken": "schuhe"}


def regel_art(kleidungsart: str) -> str:
    """Die Kleidungsart, deren Regeln gelten (z. B. "hemden" → "shirts"; sonst die Art selbst)."""
    return REGELN_WIE.get(kleidungsart, kleidungsart)


# Farbe: feste Palette aus dem Mockup „Kleidung filtern“ (Name, Farbwert für die Farbkreise).
FARBEN = {
    "schwarz": ("Schwarz", "#1F1F1F"),
    "weiss": ("Weiß", "#FFFFFF"),
    "grau": ("Grau", "#9E9E9E"),
    "beige": ("Beige", "#E3CBA8"),
    "braun": ("Braun", "#8B5A3C"),
    "rot": ("Rot", "#C8463D"),
    "rosa": ("Rosa", "#F2A7B5"),
    "orange": ("Orange", "#EE8A3A"),
    "gelb": ("Gelb", "#F2C53D"),
    "gruen": ("Grün", "#4E9A5B"),
    "blau": ("Blau", "#3A6FC4"),
    "dunkelblau": ("Dunkelblau", "#2C3A5E"),
    "lila": ("Lila", "#8E5BB5"),
    "bunt": ("Bunt", None),  # Farbverlauf in der Oberfläche
}

# Material: höchstens eins je Kleidungsstück (Entscheidung Katha, 22.12.2026: eindeutig für die spätere
# Stoff-Simulation am Avatar; die Mehrfachauswahl vom 21.12.2026 ist zurückgenommen). Liste am
# 21.12.2026 von 8 + Sonstiges erweitert. Reihenfolge = Anzeige: Naturfasern, Chemiefasern, Stoffarten,
# Leder und Ähnliches. Neue Werte nur hinten in ihrer Gruppe ergänzen, Schlüssel nie umbenennen
# (stehen so in der Datenbank).
MATERIALIEN = {
    # Naturfasern
    "baumwolle": "Baumwolle",
    "leinen": "Leinen",
    "wolle": "Wolle",
    "kaschmir": "Kaschmir",
    "seide": "Seide",
    # Chemiefasern
    "polyester": "Polyester",
    "polyamid": "Polyamid (Nylon)",
    "elasthan": "Elasthan",
    "acryl": "Acryl",
    "viskose": "Viskose",
    "modal": "Modal",
    "lyocell": "Lyocell",
    # Stoffarten
    "jeans": "Jeans (Denim)",
    "cord": "Cord",
    "samt": "Samt",
    "satin": "Satin",
    "fleece": "Fleece",
    "spitze": "Spitze",
    # Leder und Ähnliches
    "leder": "Leder",
    "wildleder": "Wildleder",
    "kunstleder": "Kunstleder",
    "kunstpelz": "Kunstpelz",
    "daunen": "Daunen",
    "gummi": "Gummi",
    "sonstiges": "Sonstiges",
}

SAISONS = {
    "fruehling": "Frühling",
    "sommer": "Sommer",
    "herbst": "Herbst",
    "winter": "Winter",
    "ganzjaehrig": "Ganzjährig",
}

# Status eines Kleidungsstücks. „geliehen“: Teil eines Freundes (oder von
# jemandem ohne Sharely) im eigenen Schrank; „verliehen“ setzt nur das Leihen.
STATUS = {
    "im_schrank": "Eigenes",
    "geliehen": "Geliehen",
    "verliehen": "Verliehen",
    "wunsch": "Wunschartikel",
}

# Messpunkte: die 24 Messbänder der Avatar-GLB (docs/avatar/messpunkte.json).
# Maße von Kleidungsstücken werden an denselben Stellen genommen.
MESSPUNKTE = {
    "neck-circ": "Halsumfang",
    "neck-height": "Halslänge",
    "upperarm-circ": "Oberarmumfang",
    "upperarm-length": "Oberarmlänge",
    "lowerarm-length": "Unterarmlänge",
    "wrist-circ": "Handgelenkumfang",
    "frontchest-dist": "Brustbreite vorn",
    "bust-circ": "Brustumfang",
    "underbust-circ": "Unterbrustumfang",
    "waist-circ": "Taillenumfang",
    "napetowaist-dist": "Rückenlänge",
    "waisttohip-dist": "Abstand Taille bis Hüfte",
    "shoulder-dist": "Schulterbreite",
    "hips-circ": "Hüftumfang",
    "upperleg-height": "Oberschenkellänge",
    "thigh-circ": "Oberschenkelumfang",
    "lowerleg-height": "Unterschenkellänge",
    "calf-circ": "Wadenumfang",
    "ankle-circ": "Knöchelumfang",
    "knee-circ": "Knieumfang",
    "schrittlaenge": "Schrittlänge",
    "fusslaenge": "Fußlänge",
    "schulterbreite_ruecken": "Schulterbreite",
    "armlaenge": "Armlänge",
}

# Welche Messpunkte bei einer Kleidungsart für die Passform verglichen werden,
# in welche Richtung und mit welcher Zugabe (Prüfpunkte überarbeitet von Christian,
# 08.12.2026, docs/datenmodell/MASSEINGABE.md Abschnitt 5; Zugaben-Startwerte vom
# 26.10.2026, Herleitung docs/datenmodell/ZUGABEN.md).
#   (richtung, zugabe_min, zugabe_max)
#   richtung: "beidseitig" = eng / passt / weit, "nur_eng" = nur „zu eng“ wird gemeldet,
#             "laenge" = zu kurz / zu lang (zu lang ist immer nur ein Hinweis)
#   zugabe = Maß Kleidungsstück − Maß Figur, bei Umfängen in Prozent des Körpermaßes,
#            bei Längen in cm (siehe einheit_der_zugabe); bei "nur_eng" gibt es kein Maximum (None).
# Die Richtung gilt für den Grundschnitt. Was der Schnitt daran ändert (z. B. „gerade“: Taille
# nur „zu eng“, „oversize“: nie „weit“), und ob ein Punkt in die Ampel zählt oder nur ein Hinweis
# ist (hängt an der Herkunft des Werts, MASS_HERKUNFT), regelt später das Modul passform.
# Liegt zusätzlich in `kleidungsarten.messpunkte`.
_OBERTEIL_ARME = {"schulterbreite_ruecken": ("beidseitig", -1, 3), "upperarm-circ": ("nur_eng", 8, None),
                  "armlaenge": ("laenge", -3, 3)}
MESSPUNKTE_JE_KLEIDUNGSART = {
    "shirts": {
        "bust-circ": ("beidseitig", 4, 15), "waist-circ": ("beidseitig", 3, 25), "hips-circ": ("nur_eng", 0, None),
        **_OBERTEIL_ARME, "neck-circ": ("nur_eng", 2, None),  # Hals nur bei Hemdkragen
    },
    "pullover": {
        "bust-circ": ("beidseitig", 6, 25), "waist-circ": ("beidseitig", 5, 35), "hips-circ": ("nur_eng", 0, None),
        "schulterbreite_ruecken": ("beidseitig", -1, 6), "upperarm-circ": ("nur_eng", 10, None),
        "armlaenge": ("laenge", -2, 4), "neck-circ": ("nur_eng", 2, None),  # Hals nur bei Rollkragen
    },
    "jacken": {
        "bust-circ": ("beidseitig", 10, 25), "waist-circ": ("beidseitig", 10, 35), "hips-circ": ("nur_eng", 5, None),
        "schulterbreite_ruecken": ("beidseitig", 0, 4), "upperarm-circ": ("nur_eng", 25, None),
        "armlaenge": ("laenge", 0, 4),
    },
    # Schrittlänge negativ, weil das Körpermaß bis zum Boden geht.
    "hosen": {
        "waist-circ": ("beidseitig", 0, 5), "hips-circ": ("beidseitig", 3, 15), "thigh-circ": ("nur_eng", 5, None),
        "knee-circ": ("nur_eng", 0, None), "calf-circ": ("nur_eng", 0, None), "ankle-circ": ("nur_eng", 0, None),
        "schrittlaenge": ("laenge", -6, 0),
    },
    "roecke": {"waist-circ": ("beidseitig", 0, 5), "hips-circ": ("beidseitig", 3, 20), "thigh-circ": ("nur_eng", 0, None)},
    "kleider": {
        "bust-circ": ("beidseitig", 5, 15), "underbust-circ": ("beidseitig", 3, 15), "waist-circ": ("beidseitig", 3, 20),
        "hips-circ": ("beidseitig", 4, 25), **_OBERTEIL_ARME,
    },
    "einteiler": {
        "bust-circ": ("beidseitig", 5, 20), "waist-circ": ("beidseitig", 3, 25), "hips-circ": ("beidseitig", 4, 20),
        "thigh-circ": ("nur_eng", 5, None), "schrittlaenge": ("laenge", -6, 0), **_OBERTEIL_ARME,
    },
    "bhs": {"underbust-circ": ("beidseitig", -10, 0), "bust-circ": ("beidseitig", -5, 5)},
    "unterhosen": {"hips-circ": ("beidseitig", -15, 0), "thigh-circ": ("nur_eng", -10, None)},
    # Innenlänge Schuh = Fußlänge + 1,5 cm (Pariser Stich)
    "schuhe": {"fusslaenge": ("beidseitig", 1, 2), "calf-circ": ("nur_eng", 0, None)},
    "accessoires": {},
}
# Gleiche Prüfpunkte wie die Art, deren Regeln gelten (REGELN_WIE); Socken nur die Fußlänge,
# der Schaft gilt bei Schuhen nur für Stiefel.
for _art in ("tops", "blusen", "hemden", "shorts"):
    MESSPUNKTE_JE_KLEIDUNGSART[_art] = MESSPUNKTE_JE_KLEIDUNGSART[REGELN_WIE[_art]]
MESSPUNKTE_JE_KLEIDUNGSART["socken"] = {"fusslaenge": MESSPUNKTE_JE_KLEIDUNGSART["schuhe"]["fusslaenge"]}
PRUEF_RICHTUNGEN = ["beidseitig", "nur_eng", "laenge"]


def einheit_der_zugabe(messpunkt: str) -> str:
    """Umfänge (Schlüssel endet auf -circ) in Prozent, alles andere in cm."""
    return "prozent" if messpunkt.endswith("-circ") else "cm"

# Vorgegebene Kategorien (für alle Nutzer, Nutzer können sie ausblenden und
# eigene ergänzen). Liegen in der Collection `kategorien` mit nutzer_id = null.
VORGEGEBENE_KATEGORIEN = [
    "Business", "Freizeit", "Abend", "Sport", "Party", "Urlaub", "Feiertage",
    "Winterkleidung", "Sommerkleidung", "Lieblingsteile", "Second Hand", "Geschenk",
]

FREUNDSCHAFT_STATUS = ["angefragt", "angenommen", "abgelehnt", "blockiert"]
LEIH_TYPEN = ["leihen", "verschenken"]
LEIH_ANGEFRAGT_VON = ["besitzer", "empfaenger"]
LEIH_STATUS = ["angefragt", "aktiv", "abgelehnt", "zurueckgegeben", "abgeschlossen"]
NEUIGKEIT_TYPEN = ["update", "hinweis", "info"]
IMPORTIERT_PER = ["link", "beschreibung"]


# ================================================================ Maßeingabe (08.12.2026)
# Der Nutzer gibt die Größe vom Etikett an (S/M/L, Zahl, W/L …) und wenige Eigenschaften
# (Schnitt, Ärmel, Länge …); daraus entstehen im Hintergrund die Maße an den Messpunkten.
# Entschieden von Christian (08.12.2026), Datenbank-Überarbeitung vom Team freigegeben.
# Beschreibung und Begründungen: docs/datenmodell/MASSEINGABE.md.

ABTEILUNGEN = {"damen": "Damen", "herren": "Herren", "unisex": "Unisex"}  # Unisex nutzt die Herren-Tabelle

# Wie die Größe angegeben ist (groesse.system) und wie groesse.wert dann aussieht
GROESSEN_SYSTEME = {
    "buchstabe": "Buchstabengröße",    # wert: "M"
    "zahl": "Zahlengröße",             # wert: 40
    "wl": "Jeans W/L",                 # wert: {"w": 32, "l": 32} (l darf fehlen)
    "kragenweite": "Kragenweite",      # wert: 40 (Herren-Hemden; 39/40 → 40)
    "bh": "BH-Größe",                  # wert: {"band": 75, "cup": "B"}
    "socken": "Sockengröße",           # wert: {"von": 39, "bis": 42}
    "eu": "Schuhgröße EU",             # wert: 38.5
    "innenlaenge": "Innenlänge in cm",  # wert: 25.5 (Schuhe)
}
BUCHSTABENGROESSEN = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]
BH_CUPS = ["AA", "A", "B", "C", "D", "E", "F", "G", "H"]

# Gültige Zahlenbereiche der Eingaben (je einschließlich)
BEREICHE = {
    "w": (22, 48), "l": (26, 38),          # Zoll, ganze Zahlen
    "kragenweite": (35, 48),
    "bh_band": (60, 110),                  # in 5er-Schritten
    "eu": (16, 50),                        # halbe Größen erlaubt
    "innenlaenge": (10, 35),               # cm
    "socken": (16, 50),
    "schaftweite_cm": (25, 60),
    "laenge_cm_oberteil": (30, 120),       # Kragen hinten bis Saum
    "laenge_cm_rock": (25, 120),           # Bund bis Saum
    "laenge_cm_kleid": (60, 160),          # Schulternaht bis Saum
    "rumpflaenge_cm": (50, 100),           # Einteiler: Schulter bis Schritt (senkrecht)
}

# Mögliche Werte der Eigenschaften (alle Kleidungsarten zusammen); welche Werte
# eine Kleidungsart anbietet, steht in EINGABE_JE_KLEIDUNGSART.
EIGENSCHAFTEN = {
    "schnitt": {
        "tailliert": "tailliert", "gerade": "gerade", "oversize": "oversize",
        "skinny": "skinny", "slim": "slim", "weit": "weit",
        "eng": "eng (Bleistift)", "ausgestellt": "ausgestellt",
        "etui": "Etui / eng anliegend", "a_linie": "A-Linie", "empire": "Empire",
    },
    "aermel": {"lang": "lang", "dreiviertel": "3/4", "kurz": "kurz", "ohne": "ohne"},
    "kragen": {"normal": "normal", "rollkragen": "Rollkragen", "ohne": "ohne", "hemdkragen": "Hemdkragen"},
    "laenge": {
        "normal": "normal", "cropped": "cropped",
        "kurz": "kurz (bis Taille)", "hueftlang": "hüftlang", "lang": "lang / Mantel",
        "mini": "Mini", "knielang": "knielang", "midi": "Midi", "maxi": "Maxi",
    },
    "beinlaenge": {"lang": "lang", "siebenachtel": "7/8", "knielang": "knielang", "shorts": "Shorts"},
    "bundhoehe": {"high_waist": "high waist", "normal": "normal", "tief": "tief (hüftig)"},
    "groessenvariante": {"normal": "Normalgröße", "kurz": "Kurzgröße", "lang": "Langgröße"},
    "faellt_aus": {"klein": "fällt klein aus", "normal": "normal", "gross": "fällt groß aus"},
    "schuhart": {"sneaker": "Sneaker / Halbschuh", "sandale": "Sandale", "stiefelette": "Stiefelette", "stiefel": "Stiefel"},
    "schaftweite": {"normal": "normal", "weit": "weit", "xl": "XL"},
}
# Überschriften der Eigenschaften auf der Seite
EIGENSCHAFT_TITEL = {
    "schnitt": "Schnitt", "aermel": "Ärmel", "kragen": "Kragen", "laenge": "Länge", "beinlaenge": "Beinlänge",
    "bundhoehe": "Bundhöhe", "groessenvariante": "Kurz- oder Langgröße", "faellt_aus": "Fällt aus",
    "schuhart": "Schuhart", "schaftweite": "Schaftweite", "dehnbar": "Dehnbarer Stoff",
}
# Ja/Nein- und Zahlen-Eigenschaften (kein fester Wertevorrat)
EIGENSCHAFTEN_JA_NEIN = ["dehnbar"]
EIGENSCHAFTEN_ZAHL = {"laenge_cm": "Länge in cm", "schaftweite_cm": "Schaftweite in cm", "rumpflaenge_cm": "Rumpflänge in cm"}

# Woher ein Maß stammt (masse[].herkunft). Davon hängt ab, ob es in die Ampel zählt:
# "groesse" und "gemessen" sind verlässlich (Ampel), "hochgerechnet" nur ein Hinweis.
MASS_HERKUNFT = {
    "groesse": "aus der Größentabelle bzw. einer Größenangabe (W/L, BH, EU …)",
    "hochgerechnet": "von der Standardfigur hochgerechnet",
    "gemessen": "selbst gemessen",
}


def _e(werte: str, vorauswahl, pflicht: bool = False) -> dict:
    """Eine Eigenschaft einer Kleidungsart: angebotene Werte, Vorauswahl, Pflicht (= immer sichtbar)."""
    return {"werte": werte.split(), "vorauswahl": vorauswahl, "pflicht": pflicht}


_FAELLT_AUS = _e("klein normal gross", "normal")
# Was beim Anlegen je Kleidungsart abgefragt wird (MASSEINGABE.md Abschnitt 2).
#   groessen_systeme: erlaubte Schreibweisen der Größe
#   abteilung: Vorauswahl der Abteilung ("avatar" = nach dem Geschlecht des Avatars), None = wird nicht gefragt
#   eigenschaften: {name: werte/vorauswahl/pflicht}; dehnbar: {"vorauswahl": bool}; zahlen: {name: Bereich}
EINGABE_JE_KLEIDUNGSART = {
    "pullover": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "avatar",
        "eigenschaften": {
            "schnitt": _e("tailliert gerade oversize", "gerade", True),
            "aermel": _e("lang dreiviertel ohne", "lang"),
            "kragen": _e("normal rollkragen", "normal"),
            "laenge": _e("normal cropped", "normal"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": True, "zahlen": {"laenge_cm": BEREICHE["laenge_cm_oberteil"]},
    },
    "shirts": {
        "groessen_systeme": ["buchstabe", "zahl", "kragenweite"], "abteilung": "avatar",
        "eigenschaften": {
            "schnitt": _e("tailliert gerade oversize", "gerade", True),
            "aermel": _e("lang kurz", "kurz"),  # ärmellos = Tops
            "kragen": _e("ohne hemdkragen", "ohne"),
            "laenge": _e("normal cropped", "normal"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": True, "zahlen": {"laenge_cm": BEREICHE["laenge_cm_oberteil"]},
    },
    "jacken": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "avatar",
        "eigenschaften": {
            "schnitt": _e("tailliert gerade oversize", "gerade", True),
            "laenge": _e("kurz hueftlang lang", "hueftlang", True),
            "aermel": _e("lang ohne", "lang"),  # ohne = Weste
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": False, "zahlen": {},
    },
    "hosen": {
        "groessen_systeme": ["buchstabe", "zahl", "wl"], "abteilung": "avatar",
        "eigenschaften": {
            "schnitt": _e("skinny slim gerade weit", "gerade", True),
            "beinlaenge": _e("lang siebenachtel knielang shorts", "lang", True),
            "bundhoehe": _e("high_waist normal tief", "normal"),
            "groessenvariante": _e("normal kurz lang", "normal"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": False, "zahlen": {},
    },
    "roecke": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "damen",
        "eigenschaften": {
            "schnitt": _e("eng gerade ausgestellt", "gerade", True),
            "laenge": _e("mini knielang midi maxi", "knielang", True),
            "bundhoehe": _e("high_waist normal tief", "normal"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": False, "zahlen": {"laenge_cm": BEREICHE["laenge_cm_rock"]},
    },
    "kleider": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "damen",
        "eigenschaften": {
            "schnitt": _e("etui a_linie empire gerade", "gerade", True),
            "laenge": _e("mini knielang midi maxi", "knielang", True),
            "aermel": _e("lang kurz ohne", "ohne"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": False, "zahlen": {"laenge_cm": BEREICHE["laenge_cm_kleid"]},
    },
    "einteiler": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "avatar",
        "eigenschaften": {
            "schnitt": _e("tailliert gerade weit", "gerade", True),
            "beinlaenge": _e("lang siebenachtel shorts", "lang", True),
            "aermel": _e("lang kurz ohne", "ohne"),
            "groessenvariante": _e("normal kurz lang", "normal"),
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": False, "zahlen": {"rumpflaenge_cm": BEREICHE["rumpflaenge_cm"]},
    },
    # dehnbar wird bei BHs und Unterhosen nicht gefragt (IMMER_DEHNBAR)
    "bhs": {
        "groessen_systeme": ["bh"], "abteilung": None,
        "eigenschaften": {"faellt_aus": _FAELLT_AUS}, "dehnbar": True, "zahlen": {},
    },
    "unterhosen": {
        "groessen_systeme": ["buchstabe", "zahl"], "abteilung": "avatar",
        "eigenschaften": {"faellt_aus": _FAELLT_AUS}, "dehnbar": True, "zahlen": {},
    },
    "schuhe": {
        "groessen_systeme": ["eu", "innenlaenge"], "abteilung": None,
        "eigenschaften": {
            "schuhart": _e("sneaker sandale stiefelette stiefel", "sneaker", True),
            "schaftweite": _e("normal weit xl", "normal"),  # nur bei Stiefeln
            "faellt_aus": _FAELLT_AUS,
        },
        "dehnbar": None, "zahlen": {"schaftweite_cm": BEREICHE["schaftweite_cm"]},
    },
    "accessoires": {"groessen_systeme": [], "abteilung": None, "eigenschaften": {}, "dehnbar": None, "zahlen": {}},
}
# Tops fragen dasselbe wie Shirts, sind aber immer ärmellos (nur ein Wert, die Seite fragt nicht danach).
EINGABE_JE_KLEIDUNGSART["tops"] = {
    **EINGABE_JE_KLEIDUNGSART["shirts"],
    "eigenschaften": {**EINGABE_JE_KLEIDUNGSART["shirts"]["eigenschaften"], "aermel": _e("ohne", "ohne")},
}
# Blusen und Hemden fragen dasselbe wie Shirts, nur anders vorausgewählt: lange Ärmel, nicht dehnbar,
# Hemden mit Hemdkragen, Blusen in der Abteilung Damen.
EINGABE_JE_KLEIDUNGSART["blusen"] = {
    **EINGABE_JE_KLEIDUNGSART["shirts"], "abteilung": "damen", "dehnbar": False,
    "eigenschaften": {**EINGABE_JE_KLEIDUNGSART["shirts"]["eigenschaften"], "aermel": _e("lang kurz ohne", "lang")},
}
EINGABE_JE_KLEIDUNGSART["hemden"] = {
    **EINGABE_JE_KLEIDUNGSART["shirts"], "dehnbar": False,
    "eigenschaften": {**EINGABE_JE_KLEIDUNGSART["shirts"]["eigenschaften"],
                      "aermel": _e("lang kurz ohne", "lang"), "kragen": _e("ohne hemdkragen", "hemdkragen")},
}
# Shorts fragen dasselbe wie Hosen, als Beinlänge aber nur knielang oder Shorts.
EINGABE_JE_KLEIDUNGSART["shorts"] = {
    **EINGABE_JE_KLEIDUNGSART["hosen"],
    "eigenschaften": {**EINGABE_JE_KLEIDUNGSART["hosen"]["eigenschaften"],
                      "beinlaenge": _e("knielang shorts", "shorts", True)},
}
# Socken: geprüft wie Schuhe (Fußlänge), aber ohne Schuhart und Schaftweite; Größe als
# Sockengröße (39–42) oder einzelne Schuhgröße.
EINGABE_JE_KLEIDUNGSART["socken"] = {
    "groessen_systeme": ["socken", "eu"], "abteilung": None,
    "eigenschaften": {"faellt_aus": _FAELLT_AUS}, "dehnbar": None, "zahlen": {},
}
# Hier ist der Stoff immer dehnbar, die Seite fragt nicht danach
IMMER_DEHNBAR = {"bhs", "unterhosen"}
# Systeme, bei denen die Abteilung gebraucht wird (sonst bleibt sie leer)
SYSTEME_MIT_ABTEILUNG = ["buchstabe", "zahl", "wl", "kragenweite"]

# Standardwerte, wenn der Nutzer nur die Stufe wählt (cm; typische Handelswerte, mit echten
# Teilen nachprüfen). Rock: Bund bis Saum, Kleid: Schulternaht bis Saum, Schaft: Umfang.
STANDARD_LAENGE_ROCK_CM = {"mini": 40, "knielang": 58, "midi": 75, "maxi": 98}
STANDARD_LAENGE_KLEID_CM = {"mini": 80, "knielang": 95, "midi": 110, "maxi": 135}
STANDARD_SCHAFTWEITE_CM = {"normal": 37, "weit": 41, "xl": 45}
BH_CUP_ERSTER_ZUSCHLAG_CM = 13  # Brust = Unterbrust + 13 cm bei Cup A …
BH_CUP_SCHRITT_CM = 2           # … und je Cup-Stufe 2 cm mehr (AA = 11 cm)
GROESSENVARIANTE_INNENBEIN_CM = {"normal": 0, "kurz": -5, "lang": 5}
FAELLT_AUS_UMFANG_CM = {"klein": -2, "normal": 0, "gross": 2}   # halbe Größe
FAELLT_AUS_SCHUHGROESSE = {"klein": -0.5, "normal": 0, "gross": 0.5}

# Größentabellen: Körpermaße in cm (von, bis) je Zahlengröße. Quelle: Otto-Größentabellen
# (Damen: Kleider/Blazer für die Brust, Hosen/Röcke für Taille und Hüfte; Herren: Shirts/
# Pullover für die Brust, Hosen für Bund und Schrittlänge), abgerufen am 08.12.2026.
# Mit * markierte Zeilen stehen dort nicht und sind von der Nachbargröße fortgeschrieben.
GROESSENTABELLE_DAMEN = {
    #     Brust       Taille      Hüfte
    30: {"bust-circ": (70, 73), "waist-circ": (58, 60), "hips-circ": (80, 83)},  # *
    32: {"bust-circ": (74, 77), "waist-circ": (61, 63), "hips-circ": (84, 87)},
    34: {"bust-circ": (78, 81), "waist-circ": (64, 66), "hips-circ": (88, 91)},
    36: {"bust-circ": (82, 85), "waist-circ": (67, 70), "hips-circ": (92, 95)},
    38: {"bust-circ": (86, 89), "waist-circ": (71, 74), "hips-circ": (96, 98)},
    40: {"bust-circ": (90, 93), "waist-circ": (75, 78), "hips-circ": (99, 101)},
    42: {"bust-circ": (94, 97), "waist-circ": (79, 82), "hips-circ": (102, 104)},
    44: {"bust-circ": (98, 102), "waist-circ": (83, 87), "hips-circ": (105, 108)},
    46: {"bust-circ": (103, 107), "waist-circ": (88, 93), "hips-circ": (109, 112)},
    48: {"bust-circ": (108, 113), "waist-circ": (94, 99), "hips-circ": (113, 116)},
    50: {"bust-circ": (114, 119), "waist-circ": (100, 106), "hips-circ": (117, 121)},
    52: {"bust-circ": (120, 125), "waist-circ": (107, 112), "hips-circ": (122, 126)},
    54: {"bust-circ": (126, 131), "waist-circ": (113, 119), "hips-circ": (127, 132)},
    56: {"bust-circ": (132, 137), "waist-circ": (120, 126), "hips-circ": (133, 138)},
    58: {"bust-circ": (138, 143), "waist-circ": (127, 133), "hips-circ": (139, 144)},
}
# Herren: Hüfte steht in keiner der Tabellen → wird hochgerechnet (Herkunft "hochgerechnet").
GROESSENTABELLE_HERREN = {
    #     Brust       Bund (Taille)   Schrittlänge
    38: {"bust-circ": (74, 77), "waist-circ": (62, 65), "schrittlaenge": (75, 77)},  # *
    40: {"bust-circ": (78, 81), "waist-circ": (66, 69), "schrittlaenge": (76, 78)},
    42: {"bust-circ": (82, 85), "waist-circ": (70, 73), "schrittlaenge": (77, 79)},
    44: {"bust-circ": (86, 89), "waist-circ": (74, 77), "schrittlaenge": (78, 80)},
    46: {"bust-circ": (90, 93), "waist-circ": (78, 81), "schrittlaenge": (79, 81)},
    48: {"bust-circ": (94, 97), "waist-circ": (82, 85), "schrittlaenge": (80, 82)},
    50: {"bust-circ": (98, 101), "waist-circ": (86, 89), "schrittlaenge": (81, 83)},
    52: {"bust-circ": (102, 105), "waist-circ": (90, 94), "schrittlaenge": (82, 84)},
    54: {"bust-circ": (106, 109), "waist-circ": (95, 99), "schrittlaenge": (83, 85)},
    56: {"bust-circ": (110, 113), "waist-circ": (100, 104), "schrittlaenge": (84, 86)},
    58: {"bust-circ": (114, 117), "waist-circ": (105, 109), "schrittlaenge": (85, 87)},
    60: {"bust-circ": (118, 121), "waist-circ": (110, 114), "schrittlaenge": (86, 88)},
    62: {"bust-circ": (122, 125), "waist-circ": (115, 119), "schrittlaenge": (87, 89)},
    64: {"bust-circ": (126, 129), "waist-circ": (120, 124), "schrittlaenge": (88, 90)},
    66: {"bust-circ": (130, 133), "waist-circ": (125, 129), "schrittlaenge": (89, 91)},
}
# Buchstabe → Zahlengrößen (die App nimmt die Mitte der beiden Zeilen)
BUCHSTABE_ZU_ZAHL = {
    "damen": {"XXS": (30,), "XS": (32, 34), "S": (36, 38), "M": (40, 42), "L": (44, 46),
              "XL": (48, 50), "XXL": (52, 54), "XXXL": (56, 58)},
    "herren": {"XXS": (38,), "XS": (40, 42), "S": (44, 46), "M": (48, 50), "L": (52, 54),
               "XL": (56, 58), "XXL": (60, 62), "XXXL": (64, 66)},
}
# Kragenweite (Herren-Hemd) → Buchstabengröße; der Wert selbst ist der Halsumfang
KRAGENWEITE_ZU_BUCHSTABE = {35: "XS", 36: "XS", 37: "S", 38: "S", 39: "M", 40: "M", 41: "L", 42: "L",
                            43: "XL", 44: "XL", 45: "XXL", 46: "XXL", 47: "XXXL", 48: "XXXL"}

# Standardfiguren des Avatars (cm), aus docs/avatar/messpunkte.json: Standardfigur + Wirkung von
# min_gender (weiblich) bzw. max_gender (männlich). Die weibliche entspricht etwa Damen 36, die
# männliche etwa Herren 46 (ZENTIMETER.md). Daraus werden Maße hochgerechnet, die in keiner
# Größentabelle stehen (Schulter, Oberarm, Armlänge …). Ein Test prüft sie gegen messpunkte.json.
STANDARDFIGUR_DAMEN = {
    "neck-circ": 28.1, "upperarm-circ": 24.5, "wrist-circ": 12.3, "bust-circ": 82.5, "underbust-circ": 67.7,
    "waist-circ": 70.0, "hips-circ": 92.5, "thigh-circ": 50.7, "calf-circ": 35.0, "ankle-circ": 17.3,
    "knee-circ": 33.5, "schrittlaenge": 73.5, "fusslaenge": 21.0, "schulterbreite_ruecken": 36.0, "armlaenge": 47.8,
}
STANDARDFIGUR_HERREN = {
    "neck-circ": 37.2, "upperarm-circ": 29.2, "wrist-circ": 14.9, "bust-circ": 91.9, "underbust-circ": 83.4,
    "waist-circ": 75.4, "hips-circ": 91.6, "thigh-circ": 54.4, "calf-circ": 38.2, "ankle-circ": 22.5,
    "knee-circ": 35.5, "schrittlaenge": 83.3, "fusslaenge": 25.8, "schulterbreite_ruecken": 42.9, "armlaenge": 56.7,
}

# Bezeichnungen der Maße in der Sprache der Kleidung (Seite „Kleidung hinzufügen“, Bereich
# „Genaue Maße“), dazu ein kurzer Messhinweis. Umfänge misst man am liegenden Teil quer
# (halbe Weite), die Seite verdoppelt den Wert.
MASSFELDER = {
    "bust-circ": ("Brustweite", "2 cm unter den Ärmeln, von Naht zu Naht"),
    "underbust-circ": ("Unterbrustweite", "Unterbrustband bzw. Naht unter der Brust"),
    "waist-circ": ("Taillenweite", "schmalste Stelle"),
    "hips-circ": ("Hüftweite", "breiteste Stelle bzw. Saum"),
    "neck-circ": ("Kragenweite", "Kragen geschlossen, Knopf bis Knopfloch"),
    "upperarm-circ": ("Oberarmweite", "Ärmel direkt unter dem Arm"),
    "thigh-circ": ("Oberschenkelweite", "Hosenbein 2 cm unter dem Schritt"),
    "knee-circ": ("Kniebreite", "Hosenbein auf Kniehöhe"),
    "calf-circ": ("Wadenweite", "Hosenbein an der Wade"),
    "ankle-circ": ("Saumweite", "Hosenbein unten"),
    "schulterbreite_ruecken": ("Schulterbreite", "Schulternaht zu Schulternaht über den Rücken"),
    "armlaenge": ("Ärmellänge", "Schulternaht bis Ärmelende"),
    "schrittlaenge": ("Innenbeinlänge", "Schritt bis Saum, innen"),
    "fusslaenge": ("Innenlänge", "Innenlänge des Schuhs"),
}
# Abweichende Bezeichnungen je Kleidungsart
MASSFELDER_JE_KLEIDUNGSART = {
    "hosen": {"waist-circ": ("Bundweite", "Bund geschlossen, von Kante zu Kante")},
    "roecke": {"waist-circ": ("Bundweite", "Bund geschlossen, von Kante zu Kante")},
    "einteiler": {"thigh-circ": ("Oberschenkelweite", "Bein 2 cm unter dem Schritt")},
    "schuhe": {"calf-circ": ("Schaftweite", "Stiefelschaft an der weitesten Stelle")},
    "unterhosen": {"thigh-circ": ("Beinweite", "Beinabschluss der Boxershorts")},
    "socken": {"fusslaenge": ("Fußlänge", "Länge der Sohle")},
}
MASSFELDER_JE_KLEIDUNGSART["shorts"] = MASSFELDER_JE_KLEIDUNGSART["hosen"]
