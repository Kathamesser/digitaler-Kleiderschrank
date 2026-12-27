"""Pydantic-Modelle des Moduls kleidung: wie Daten in die API hinein- und herauskommen.

Typisch je Objekt: ein Modell zum Anlegen, eins zum Ändern, eins für die Antwort.
Die Felder richten sich nach Manuels ERM vom 20.10.2026
(docs/datenmodell/ERM-SHARELY.md, Abschnitt 3, 6 und 10).

Einfach erklärt: Ein Modell ist ein Formular-Vordruck mit festen Feldern und Typen. Pydantic
prüft jede Anfrage dagegen und lehnt falsche Werte ab (Fehler 422).
Ein „Enum“ (z. B. Kleidungsart, Farbe) ist eine feste Auswahlliste: Nur genau diese Werte
sind erlaubt, alles andere wird abgelehnt. „@field_validator“ markiert eine Zusatzprüfung
für ein Feld (z. B. „Kaufdatum darf nicht in der Zukunft liegen“).
"""

from datetime import date, datetime
from enum import Enum
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core import wertelisten as wl
from app.module.kleidung import masse_berechnen


class Kleidungsart(str, Enum):
    """Pflicht-Einordnung, feste Liste (ERM 20.10.2026). Die Anzeigenamen und
    die 3D-Vorlage kommen später aus der Collection `kleidungsarten`."""

    tops = "tops"
    t_shirts = "t_shirts"
    blusen = "blusen"
    hemden = "hemden"
    pullover = "pullover"
    hosen = "hosen"
    shorts = "shorts"
    roecke = "roecke"
    kleider = "kleider"
    jacken = "jacken"
    schuhe = "schuhe"
    socken = "socken"
    unterwaesche = "unterwaesche"
    einteiler = "einteiler"
    accessoires = "accessoires"


class Farbe(str, Enum):
    schwarz = "schwarz"
    weiss = "weiss"
    grau = "grau"
    beige = "beige"
    braun = "braun"
    rot = "rot"
    rosa = "rosa"
    orange = "orange"
    gelb = "gelb"
    gruen = "gruen"
    blau = "blau"
    dunkelblau = "dunkelblau"
    lila = "lila"
    bunt = "bunt"


# Material: die Werte kommen aus wertelisten.py (eine Stelle für Code und Datenbank-Prüfregel).
# Enum("Material", {...}) baut dieselbe feste Auswahlliste wie oben bei Farbe, nur automatisch.
Material = Enum("Material", {schluessel: schluessel for schluessel in wl.MATERIALIEN}, type=str)


class Saison(str, Enum):
    fruehling = "fruehling"
    sommer = "sommer"
    herbst = "herbst"
    winter = "winter"
    ganzjaehrig = "ganzjaehrig"


class Status(str, Enum):
    """Statuswerte laut ERM (Manuel, 20.10.2026). Verschenken ist ein
    Besitzwechsel und deshalb kein Status."""

    im_schrank = "im_schrank"
    geliehen = "geliehen"
    verliehen = "verliehen"
    wunsch = "wunsch"


class StatusBeimAnlegen(str, Enum):
    """Was der Nutzer beim Anlegen wählen darf. „verliehen“ setzt nur das
    Modul verleihen, wenn eine Leihe beginnt."""

    im_schrank = "im_schrank"
    geliehen = "geliehen"
    wunsch = "wunsch"


class Messpunkt(str, Enum):
    """Die 24 Messbänder der Avatar-GLB, Schlüssel wie in
    docs/avatar/messpunkte.json (ein Test prüft, dass beide gleich sind)."""

    neck_circ = "neck-circ"
    neck_height = "neck-height"
    upperarm_circ = "upperarm-circ"
    upperarm_length = "upperarm-length"
    lowerarm_length = "lowerarm-length"
    wrist_circ = "wrist-circ"
    frontchest_dist = "frontchest-dist"
    bust_circ = "bust-circ"
    underbust_circ = "underbust-circ"
    waist_circ = "waist-circ"
    napetowaist_dist = "napetowaist-dist"
    waisttohip_dist = "waisttohip-dist"
    shoulder_dist = "shoulder-dist"
    hips_circ = "hips-circ"
    upperleg_height = "upperleg-height"
    thigh_circ = "thigh-circ"
    lowerleg_height = "lowerleg-height"
    calf_circ = "calf-circ"
    ankle_circ = "ankle-circ"
    knee_circ = "knee-circ"
    schrittlaenge = "schrittlaenge"
    fusslaenge = "fusslaenge"
    schulterbreite_ruecken = "schulterbreite_ruecken"
    armlaenge = "armlaenge"


# ---------------------------------------------------------------- Maßeingabe (08.12.2026)
# Die Auswahllisten kommen direkt aus app/core/wertelisten.py (eine Quelle für Code und
# Datenbank-Prüfregeln). Beschreibung: docs/datenmodell/MASSEINGABE.md.

Abteilung = Enum("Abteilung", {k: k for k in wl.ABTEILUNGEN}, type=str)
GroessenSystem = Enum("GroessenSystem", {k: k for k in wl.GROESSEN_SYSTEME}, type=str)
MassHerkunft = Enum("MassHerkunft", {k: k for k in wl.MASS_HERKUNFT}, type=str)


def _ganzzahl(wert, name: str, bereich: tuple[int, int], schritt: int = 1) -> int:
    """Ganze Zahl im gültigen Bereich, sonst ein verständlicher Fehler."""
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or wert != int(wert):
        raise ValueError(f"{name} muss eine ganze Zahl sein.")
    von, bis = bereich
    if not von <= wert <= bis or (wert - von) % schritt:
        schritte = f" in {schritt}er-Schritten" if schritt > 1 else ""
        raise ValueError(f"{name} liegt zwischen {von} und {bis}{schritte}.")
    return int(wert)


class Groesse(BaseModel):
    """Größe vom Etikett. Wie `wert` aussieht, hängt am `system` (wl.GROESSEN_SYSTEME)."""

    abteilung: Abteilung | None = None
    system: GroessenSystem
    wert: Any

    @model_validator(mode="after")
    def wert_pruefen(self):
        system, w = self.system.value, self.wert
        if system in wl.SYSTEME_MIT_ABTEILUNG and self.abteilung is None:
            raise ValueError("Bitte Damen, Herren oder Unisex wählen.")
        if system not in wl.SYSTEME_MIT_ABTEILUNG:
            self.abteilung = None
        if system == "buchstabe":
            if w not in wl.BUCHSTABENGROESSEN:
                raise ValueError(f"Größe muss eine von {', '.join(wl.BUCHSTABENGROESSEN)} sein.")
        elif system == "zahl":
            tabelle = wl.GROESSENTABELLE_DAMEN if self.abteilung.value == "damen" else wl.GROESSENTABELLE_HERREN
            if isinstance(w, bool) or w not in tabelle:
                raise ValueError(f"Zahlengröße liegt zwischen {min(tabelle)} und {max(tabelle)} (gerade Zahlen).")
        elif system == "wl":
            if not isinstance(w, dict) or "w" not in w:
                raise ValueError("Bei W/L ist mindestens W nötig, z. B. {\"w\": 32, \"l\": 32}.")
            neu = {"w": _ganzzahl(w["w"], "W", wl.BEREICHE["w"])}
            if w.get("l") is not None:
                neu["l"] = _ganzzahl(w["l"], "L", wl.BEREICHE["l"])
            self.wert = neu
        elif system == "kragenweite":
            if self.abteilung.value == "damen":
                raise ValueError("Die Kragenweite gibt es nur bei Herren- und Unisex-Hemden.")
            self.wert = _ganzzahl(w, "Kragenweite", wl.BEREICHE["kragenweite"])
        elif system == "bh":
            if not isinstance(w, dict) or w.get("cup") not in wl.BH_CUPS:
                raise ValueError(f"BH-Größe braucht Unterbrustband und Cup ({wl.BH_CUPS[0]} bis {wl.BH_CUPS[-1]}).")
            self.wert = {"band": _ganzzahl(w.get("band"), "Unterbrustband", wl.BEREICHE["bh_band"], 5), "cup": w["cup"]}
        elif system == "socken":
            if not isinstance(w, dict):
                raise ValueError("Sockengröße als Bereich angeben, z. B. 39–42.")
            von = _ganzzahl(w.get("von"), "Sockengröße", wl.BEREICHE["socken"])
            bis = _ganzzahl(w.get("bis"), "Sockengröße", wl.BEREICHE["socken"])
            if von >= bis:
                raise ValueError("Bei der Sockengröße muss „von“ kleiner als „bis“ sein.")
            self.wert = {"von": von, "bis": bis}
        elif system == "eu":
            von, bis = wl.BEREICHE["eu"]
            if isinstance(w, bool) or not isinstance(w, (int, float)) or not von <= w <= bis or (w * 2) != int(w * 2):
                raise ValueError(f"Schuhgröße liegt zwischen {von} und {bis}, halbe Größen sind erlaubt.")
            self.wert = float(w) if w != int(w) else int(w)
        elif system == "innenlaenge":
            von, bis = wl.BEREICHE["innenlaenge"]
            if isinstance(w, bool) or not isinstance(w, (int, float)) or not von <= w <= bis:
                raise ValueError(f"Innenlänge liegt zwischen {von} und {bis} cm.")
            self.wert = round(float(w), 1)
        return self


# Eigenschaften: alle Auswahlfelder aus wl.EIGENSCHAFTEN, dazu dehnbar und die Zahlenfelder.
_Auswahl = {name: Enum(name.capitalize(), {k: k for k in werte}, type=str) for name, werte in wl.EIGENSCHAFTEN.items()}


class Eigenschaften(BaseModel):
    """Schnitt, Ärmel, Länge … Welche Felder und Werte zu einer Kleidungsart passen,
    prüft KleidungsstueckAngaben (wl.EINGABE_JE_KLEIDUNGSART)."""

    schnitt: _Auswahl["schnitt"] | None = None
    aermel: _Auswahl["aermel"] | None = None
    kragen: _Auswahl["kragen"] | None = None
    laenge: _Auswahl["laenge"] | None = None
    beinlaenge: _Auswahl["beinlaenge"] | None = None
    bundhoehe: _Auswahl["bundhoehe"] | None = None
    groessenvariante: _Auswahl["groessenvariante"] | None = None
    faellt_aus: _Auswahl["faellt_aus"] | None = None
    unterart: _Auswahl["unterart"] | None = None
    schuhart: _Auswahl["schuhart"] | None = None
    schaftweite: _Auswahl["schaftweite"] | None = None
    dehnbar: bool | None = None
    laenge_cm: float | None = None
    schaftweite_cm: float | None = None
    rumpflaenge_cm: float | None = None


class Mass(BaseModel):
    """Ein Maß des Kleidungsstücks in cm (ERM: Kleidungsmass). Von Hand eingetragene
    Maße sind „gemessen“; „groesse“ und „hochgerechnet“ setzt die App selbst."""

    messpunkt: Messpunkt
    wert_cm: float = Field(gt=0, le=300)
    herkunft: MassHerkunft = MassHerkunft.gemessen

    @field_validator("wert_cm")
    @classmethod
    def auf_mm_runden(cls, wert):
        return round(wert, 1)


class KleidungsstueckAngaben(BaseModel):
    """Eigenschaften eines Kleidungsstücks nach dem ERM vom 20.10.2026.
    Pflicht ist nur die Kleidungsart, dazu kommt beim Anlegen das Foto.
    Ohne Namen zeigt die App die Kleidungsart an."""

    kleidungsart: Kleidungsart
    name: str | None = Field(None, max_length=100)
    favorit: bool = False
    # privat: nur der Nutzer selbst sieht es; sonst auch seine Freunde
    privat: bool = False
    farbe: Farbe | None = None
    # Höchstens ein Material (Entscheidung Katha, 22.12.2026, wegen der späteren Stoff-Simulation)
    material: Material | None = None
    saison: list[Saison] = []
    preis: float | None = Field(None, ge=0, le=100_000, description="in Euro")
    kaufdatum: date | None = None
    # Vorbereitet, noch ohne eigene Logik: Kategorien kommen mit eigenem
    # Modul; ob die IDs existieren und dem Nutzer gehören, prüft erst das.
    kategorie_ids: list[str] = []
    # Maßeingabe (08.12.2026): Größe vom Etikett und Eigenschaften, daraus später die Maße
    groesse: Groesse | None = None
    eigenschaften: Eigenschaften = Eigenschaften()
    masse: list[Mass] = []

    @field_validator("name", mode="before")
    @classmethod
    def leer_ist_none(cls, wert):
        if isinstance(wert, str):
            wert = wert.strip()
        return wert or None

    @field_validator("preis")
    @classmethod
    def auf_cent_runden(cls, wert):
        return round(wert, 2) if wert is not None else None

    @field_validator("material", mode="before")
    @classmethod
    def material_aus_liste(cls, wert):
        # Teile, die vom 21. bis 22.12.2026 gespeichert wurden, haben eine Liste mit höchstens
        # einem Material; mehr als eins lehnt die Prüfung ab
        if isinstance(wert, list):
            if len(wert) > 1:
                raise ValueError("Bitte nur ein Material auswählen.")
            return wert[0] if wert else None
        return wert

    @field_validator("saison")
    @classmethod
    def saison_pruefen(cls, wert):
        wert = list(dict.fromkeys(wert))
        if Saison.ganzjaehrig in wert and len(wert) > 1:
            raise ValueError("„Ganzjährig“ kann nicht mit einzelnen Saisons kombiniert werden.")
        return wert

    @field_validator("kaufdatum")
    @classmethod
    def nicht_in_zukunft(cls, wert):
        if wert is not None and wert > date.today():
            raise ValueError("Das Kaufdatum darf nicht in der Zukunft liegen.")
        return wert

    @field_validator("kategorie_ids")
    @classmethod
    def kategorie_ids_pruefen(cls, wert):
        wert = list(dict.fromkeys(wert))
        for kategorie_id in wert:
            if not ObjectId.is_valid(kategorie_id):
                raise ValueError(f"Ungültige Kategorie-ID: {kategorie_id}")
        return wert

    @field_validator("masse")
    @classmethod
    def je_messpunkt_ein_wert(cls, wert):
        messpunkte = [m.messpunkt for m in wert]
        if len(messpunkte) != len(set(messpunkte)):
            raise ValueError("Jeder Messpunkt darf nur einmal vorkommen.")
        return wert


class KleidungsstueckNeu(KleidungsstueckAngaben):
    """Angaben beim Anlegen: zusätzlich der Status, den der Nutzer wählt."""

    status: StatusBeimAnlegen = StatusBeimAnlegen.im_schrank

    # Nur beim Anlegen und Bearbeiten, nicht beim Lesen: Teile von vor dem 08.12.2026 haben
    # noch Maße an beliebigen Messpunkten und keine Eigenschaften, die sollen lesbar bleiben.
    @model_validator(mode="after")
    def passt_zur_kleidungsart(self):
        """Größe, Eigenschaften und Maße müssen zur Kleidungsart passen (MASSEINGABE.md).
        Nicht angegebene Eigenschaften bekommen die Vorauswahl der Kleidungsart."""
        art = self.kleidungsart.value
        eingabe = wl.EINGABE_JE_KLEIDUNGSART[art]
        name = wl.KLEIDUNGSARTEN[art]
        angegeben = self.eigenschaften.model_dump(exclude_none=True)

        # Eigenschaften: nur die der Kleidungsart, nur deren Werte; Fehlendes mit Vorauswahl füllen
        erlaubt = set(eingabe["eigenschaften"]) | set(eingabe["zahlen"])
        if eingabe["dehnbar"] is not None and art != "unterwaesche":
            erlaubt.add("dehnbar")
        for feld, wert in angegeben.items():
            if feld not in erlaubt:
                raise ValueError(f"„{feld}“ gibt es bei „{name}“ nicht.")
            if feld in eingabe["eigenschaften"] and wert.value not in eingabe["eigenschaften"][feld]["werte"]:
                werte = ", ".join(eingabe["eigenschaften"][feld]["werte"])
                raise ValueError(f"{feld} „{wert.value}“ passt nicht zu „{name}“ (möglich: {werte}).")
            if feld in eingabe["zahlen"]:
                von, bis = eingabe["zahlen"][feld]
                if not von <= wert <= bis:
                    raise ValueError(f"{feld} liegt bei „{name}“ zwischen {von} und {bis} cm.")
                setattr(self.eigenschaften, feld, round(wert, 1))
        for feld, d in eingabe["eigenschaften"].items():
            if feld not in angegeben:
                setattr(self.eigenschaften, feld, _Auswahl[feld](d["vorauswahl"]))
        if self.eigenschaften.dehnbar is None and eingabe["dehnbar"] is not None:
            self.eigenschaften.dehnbar = eingabe["dehnbar"]

        # Größe: nur Schreibweisen, die die Kleidungsart (bei Unterwäsche: die Unterart) kennt
        if self.groesse is not None:
            systeme = eingabe["groessen_systeme"]
            if art == "unterwaesche":
                systeme = wl.GROESSEN_SYSTEME_JE_UNTERART[self.eigenschaften.unterart.value]
            if self.groesse.system.value not in systeme:
                moeglich = ", ".join(wl.GROESSEN_SYSTEME[s] for s in systeme) or "keine"
                raise ValueError(f"{wl.GROESSEN_SYSTEME[self.groesse.system.value]} passt nicht zu „{name}“ "
                                 f"(möglich: {moeglich}).")

        # Maße: nur Messpunkte, die bei der Kleidungsart geprüft werden
        punkte = wl.MESSPUNKTE_JE_KLEIDUNGSART[art]
        for mass in self.masse:
            if mass.messpunkt.value not in punkte:
                raise ValueError(f"{wl.MESSPUNKTE[mass.messpunkt.value]} wird bei „{name}“ nicht gemessen.")

        # Selbst gemessene Maße: großzügige Spanne um die gewählte Größe, ohne Größe die Spanne
        # aller Größen (Wunsch Christian, 08.12.2026; masse_berechnen.grenzen)
        if self.masse:
            spannen = masse_berechnen.grenzen(
                art, self.groesse.model_dump(mode="json") if self.groesse else None,
                self.eigenschaften.model_dump(mode="json", exclude_none=True))
            for mass in self.masse:
                mp = mass.messpunkt.value
                von, bis = spannen[mp]
                if not von <= mass.wert_cm <= bis:
                    feld = (wl.MASSFELDER_JE_KLEIDUNGSART.get(art, {}).get(mp) or wl.MASSFELDER[mp])[0]
                    bezug = "zur gewählten Größe" if self.groesse else "zu „" + name + "“"
                    flach = f", flach gemessen {von / 2:g}–{bis / 2:g} cm" if mp.endswith("-circ") else ""
                    raise ValueError(f"{feld} {mass.wert_cm:g} cm passt nicht {bezug} "
                                     f"(möglich {von}–{bis} cm{flach}).")
        return self


class KleidungsstueckAntwort(KleidungsstueckAngaben):
    """Ein Kleidungsstück, wie es die API zurückgibt. Statt des Dateipfads gibt
    es die Adresse, unter der das Bild abgerufen werden kann."""

    id: str
    status: Status
    # setzt nur das System, wenn ein Teil über einen Leihvorgang geliehen ist
    leihvorgang_id: str | None = None
    bild_url: str
    erstellt_am: datetime
