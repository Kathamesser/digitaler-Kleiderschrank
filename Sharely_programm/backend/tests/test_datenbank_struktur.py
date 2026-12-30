"""Tests für die Datenbankstruktur (app/core/datenbank_struktur.py), ohne MongoDB.

Ein kleiner Nachbau der MongoDB-Prüfung (`verstoesse`) prüft Beispieldokumente
gegen die Prüfregeln. So fällt ein Fehler in einer Prüfregel hier auf und nicht
erst, wenn MongoDB das Speichern ablehnt.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from bson import ObjectId

from app.core import wertelisten as wl
from app.core.datenbank_struktur import COLLECTIONS, index_name, stammdaten
from app.datenbank_einrichten import stammdaten_einspielen
from app.module.kleidung import repository as kleidung_repository

REPO = Path(__file__).resolve().parents[3]  # tests → backend → Sharely_programm → Repo
JETZT = datetime.now(timezone.utc)

# Collections laut ERM vom 20.10.2026 (docs/datenmodell/ERM-SHARELY.md, Abschnitt 6)
ERM_COLLECTIONS = {
    "nutzer", "sitzungen", "passwort_resets", "figuren", "freundschaften", "leihvorgaenge",
    "kleidungsstuecke", "kleidungsarten", "kleidungsvorlagen", "kategorien", "outfits",
    "neuigkeiten", "gelesene_neuigkeiten",
}

BSON_TYPEN = {
    ObjectId: "objectId", str: "string", bool: "bool", int: "int", float: "double",
    datetime: "date", type(None): "null", list: "array", dict: "object",
}


def verstoesse(wert, regel: dict, pfad: str = "") -> list[str]:
    """Nachbau der MongoDB-Prüfung für die Schlüsselwörter, die wir nutzen."""
    fehler = []
    erlaubt = regel.get("bsonType")
    if erlaubt is not None:
        erlaubt = [erlaubt] if isinstance(erlaubt, str) else erlaubt
        typ = BSON_TYPEN.get(type(wert))
        if typ not in erlaubt and not (typ == "int" and "long" in erlaubt):
            return [f"{pfad or 'Dokument'}: Typ {typ}, erlaubt {erlaubt}"]
    if "enum" in regel and wert not in regel["enum"]:
        fehler.append(f"{pfad}: {wert!r} nicht in der Liste")
    if isinstance(wert, (int, float)) and not isinstance(wert, bool):
        if "minimum" in regel and wert < regel["minimum"]:
            fehler.append(f"{pfad}: {wert} < {regel['minimum']}")
        if "maximum" in regel and wert > regel["maximum"]:
            fehler.append(f"{pfad}: {wert} > {regel['maximum']}")
    if isinstance(wert, dict):
        for feld in regel.get("required", []):
            if feld not in wert:
                fehler.append(f"{pfad}.{feld}: Pflichtfeld fehlt")
        for feld, unterregel in regel.get("properties", {}).items():
            if feld in wert:
                fehler += verstoesse(wert[feld], unterregel, f"{pfad}.{feld}")
        if isinstance(regel.get("additionalProperties"), dict):
            for feld, w in wert.items():
                if feld not in regel.get("properties", {}):
                    fehler += verstoesse(w, regel["additionalProperties"], f"{pfad}.{feld}")
    if isinstance(wert, list):
        if len(wert) < regel.get("minItems", 0):
            fehler.append(f"{pfad}: weniger als {regel['minItems']} Einträge")
        if regel.get("uniqueItems") and len(wert) != len({repr(w) for w in wert}):
            fehler.append(f"{pfad}: doppelte Einträge")
        if "items" in regel:
            for i, eintrag in enumerate(wert):
                fehler += verstoesse(eintrag, regel["items"], f"{pfad}[{i}]")
    return fehler


def schema(name: str) -> dict:
    return COLLECTIONS[name]["pruefregel"]["$jsonSchema"]


# Ein gültiges Beispiel je Collection, so wie das Backend speichern soll.
BEISPIELE = {
    "nutzer": {"nutzername": "chris", "email": "chris@example.org", "passwort_hash": "$argon2id$…",
               "profilbild_pfad": None, "ist_admin": False, "ausgeblendete_kategorie_ids": [ObjectId()],
               "erstellt_am": JETZT, "geaendert_am": JETZT},
    "sitzungen": {"nutzer_id": ObjectId(), "token_hash": "abc", "erstellt_am": JETZT, "laeuft_ab_am": JETZT},
    "passwort_resets": {"nutzer_id": ObjectId(), "token_hash": "abc", "erstellt_am": JETZT,
                        "laeuft_ab_am": JETZT, "eingeloest_am": None},
    "figuren": {"nutzer_id": ObjectId(), "name": "Meine Figur", "ist_standard": True,
                "fuer_freunde_sichtbar": False, "regler_version": 1,
                "regler": {"geschlecht": -80, "taillenumfang": -20},
                "figurtyp": {"typ": "frau_sanduhr-kurvig", "staerke": 40},
                "erstellt_am": JETZT, "geaendert_am": JETZT},
    "freundschaften": {"anfragender_id": ObjectId(), "angefragter_id": ObjectId(), "status": "angenommen",
                       "angefragt_am": JETZT, "beantwortet_am": JETZT},
    "leihvorgaenge": {"kleidungsstueck_id": ObjectId(), "besitzer_id": ObjectId(), "empfaenger_id": ObjectId(),
                      "typ": "leihen", "angefragt_von": "empfaenger", "status": "aktiv", "von": JETZT,
                      "bis": None, "notiz": "Bitte nur chemisch reinigen.", "angefragt_am": JETZT,
                      "beantwortet_am": JETZT, "abgeschlossen_am": None},
    "kleidungsstuecke": {"nutzer_id": ObjectId(), "kleidungsart": "jacken", "kategorie_ids": [ObjectId()],
                         "leihvorgang_id": None, "name": "Wintermantel", "bild_pfad": "x/y.png",
                         "status": "im_schrank", "favorit": True, "privat": False, "farbe": "beige",
                         "material": "polyester", "saison": ["herbst", "winter"], "kaufdatum": JETZT,
                         "preis": 149.0, "erstellt_am": JETZT, "geaendert_am": JETZT,
                         "groesse": {"abteilung": "damen", "system": "zahl", "wert": 40},
                         "eigenschaften": {"schnitt": "gerade", "laenge": "lang", "aermel": "lang",
                                           "dehnbar": False, "laenge_cm": None},
                         "masse": [{"messpunkt": "bust-circ", "wert_cm": 104.5, "herkunft": "groesse"}],
                         "quelle": None},
    "kleidungsarten": {"_id": "jacken", "name": "Jacken", "reihenfolge": 6, "vorlage_id": None,
                       "messpunkte": [{"messpunkt": "bust-circ", "richtung": "beidseitig", "zugabe_min": 10,
                                       "zugabe_max": 25, "einheit": "prozent"},
                                      {"messpunkt": "hips-circ", "richtung": "nur_eng", "zugabe_min": 5,
                                       "zugabe_max": None, "einheit": "prozent"}],
                       "eingabe": {"groessen_systeme": ["buchstabe", "zahl"], "abteilung": "avatar",
                                   "eigenschaften": [{"name": "schnitt", "werte": ["tailliert", "gerade"],
                                                      "vorauswahl": "gerade", "pflicht": True}],
                                   "dehnbar": False, "zahlen": {}}},
    "kleidungsvorlagen": {"name": "Jacke", "modell_datei": "assets/kleidung/jacke.glb", "ebene": 3},
    "kategorien": {"nutzer_id": None, "name": "Business"},
    "outfits": {"nutzer_id": ObjectId(), "name": "Business Look", "favorit": True, "privat": False,
                "kategorie_ids": [ObjectId()], "teile": [{"kleidungsstueck_id": ObjectId(), "position": 1}],
                "erstellt_am": JETZT, "geaendert_am": JETZT},
    "neuigkeiten": {"typ": "update", "titel": "Neu: Filter", "text": "…", "veroeffentlicht_am": JETZT},
    "gelesene_neuigkeiten": {"neuigkeit_id": ObjectId(), "nutzer_id": ObjectId(), "gelesen_am": JETZT},
}


def test_alle_collections_aus_dem_erm():
    assert set(COLLECTIONS) == ERM_COLLECTIONS


@pytest.mark.parametrize("name", sorted(ERM_COLLECTIONS))
def test_pflichtfelder_sind_beschrieben(name):
    assert set(schema(name)["required"]) <= set(schema(name)["properties"])


@pytest.mark.parametrize("name", sorted(ERM_COLLECTIONS))
def test_beispiel_erfuellt_pruefregel(name):
    assert verstoesse(BEISPIELE[name], schema(name)) == []


def test_indexnamen_eindeutig():
    for name, teil in COLLECTIONS.items():
        namen = [index_name(i) for i in teil["indizes"]]
        assert len(namen) == len(set(namen)), name


def test_messpunkte_wie_in_der_glb():
    """Die Messpunkte müssen genau die Messbänder der Avatar-GLB sein."""
    datei = json.loads((REPO / "docs/avatar/messpunkte.json").read_text(encoding="utf-8"))
    assert set(wl.MESSPUNKTE) == set(datei["masse"])


def test_messpunkte_je_kleidungsart():
    """Jede Kleidungsart hat eine Liste, nur bekannte Messpunkte, gültige Richtung und Zugabe."""
    assert set(wl.MESSPUNKTE_JE_KLEIDUNGSART) == set(wl.KLEIDUNGSARTEN)
    for art, punkte in wl.MESSPUNKTE_JE_KLEIDUNGSART.items():
        assert set(punkte) <= set(wl.MESSPUNKTE), art
    assert wl.MESSPUNKTE_JE_KLEIDUNGSART["accessoires"] == {}
    assert wl.MESSPUNKTE_JE_KLEIDUNGSART["hosen"]["waist-circ"] == ("beidseitig", 0, 5)
    for art, punkte in wl.MESSPUNKTE_JE_KLEIDUNGSART.items():
        for messpunkt, (richtung, lo, hi) in punkte.items():
            assert richtung in wl.PRUEF_RICHTUNGEN, (art, messpunkt)
            # „nur zu eng“ hat kein Maximum, alle anderen eine echte Spanne
            assert (hi is None) if richtung == "nur_eng" else (lo < hi), (art, messpunkt)
            # Längen-Prüfung nur an Längen, Umfänge nie als Länge
            assert (richtung == "laenge") <= (wl.einheit_der_zugabe(messpunkt) == "cm"), (art, messpunkt)


def test_eingabe_je_kleidungsart():
    """Maßeingabe 08.12.2026: jede Kleidungsart beschrieben, nur bekannte Werte, Vorauswahl gültig."""
    assert set(wl.EINGABE_JE_KLEIDUNGSART) == set(wl.KLEIDUNGSARTEN)
    for art, e in wl.EINGABE_JE_KLEIDUNGSART.items():
        assert set(e["groessen_systeme"]) <= set(wl.GROESSEN_SYSTEME), art
        assert e["abteilung"] in (None, "avatar", *wl.ABTEILUNGEN), art
        for name, d in e["eigenschaften"].items():
            assert set(d["werte"]) <= set(wl.EIGENSCHAFTEN[name]), (art, name)
            assert d["vorauswahl"] in d["werte"], (art, name)
        assert set(e["zahlen"]) <= set(wl.EIGENSCHAFTEN_ZAHL), art
    assert all(wl.EINGABE_JE_KLEIDUNGSART[art]["dehnbar"] is True for art in wl.IMMER_DEHNBAR)


def test_groessentabellen():
    """Jede Buchstabengröße zeigt auf vorhandene Zeilen; die Maße wachsen von Größe zu Größe."""
    for abteilung, tabelle in (("damen", wl.GROESSENTABELLE_DAMEN), ("herren", wl.GROESSENTABELLE_HERREN)):
        assert list(wl.BUCHSTABE_ZU_ZAHL[abteilung]) == wl.BUCHSTABENGROESSEN
        for zahlen in wl.BUCHSTABE_ZU_ZAHL[abteilung].values():
            assert all(z in tabelle for z in zahlen), (abteilung, zahlen)
        groessen = sorted(tabelle)
        for klein, gross in zip(groessen, groessen[1:]):
            for messpunkt, (von, bis) in tabelle[klein].items():
                assert von <= bis <= tabelle[gross][messpunkt][0] + 1, (abteilung, klein, messpunkt)
    assert set(wl.KRAGENWEITE_ZU_BUCHSTABE.values()) <= set(wl.BUCHSTABENGROESSEN)


def test_einheit_der_zugabe_passt_zur_messart():
    """Umfänge in Prozent, Längen in cm, wie die Messart in messpunkte.json."""
    datei = json.loads((REPO / "docs/avatar/messpunkte.json").read_text(encoding="utf-8"))
    for messpunkt, band in datei["masse"].items():
        erwartet = "prozent" if band["art"] == "umfang" else "cm"
        assert wl.einheit_der_zugabe(messpunkt) == erwartet, messpunkt


def test_kein_platzhalter_nutzer_mehr():
    """Seit es Registrierung und Login gibt, legt --stammdaten keinen Platzhalter-Nutzer
    mehr an (Entscheidung Manuel, 24.11.2026); zum Testen gibt es normale Konten."""
    assert "nutzer" not in stammdaten()


def test_stammdaten_erfuellen_pruefregeln():
    for name, eintraege in stammdaten().items():
        for eintrag in eintraege:
            assert verstoesse(eintrag, schema(name)) == [], eintrag
    assert len(stammdaten()["kleidungsarten"]) == len(wl.KLEIDUNGSARTEN)


@pytest.mark.parametrize("name, falsch, feld", [
    ("kleidungsstuecke", {"status": "verschenkt"}, "status"),
    ("kleidungsstuecke", {"kleidungsart": "pyjama"}, "kleidungsart"),
    ("kleidungsstuecke", {"farbe": "tuerkis"}, "farbe"),
    ("kleidungsstuecke", {"masse": [{"messpunkt": "nase", "wert_cm": 3}]}, "messpunkt"),
    ("kleidungsstuecke", {"saison": ["winter", "winter"]}, "saison"),
    ("kleidungsstuecke", {"material": ["leder"]}, "material"),
    ("kleidungsstuecke", {"material": "kunststoff"}, "material"),
    ("kleidungsstuecke", {"nutzer_id": "kein ObjectId"}, "nutzer_id"),
    ("outfits", {"teile": []}, "teile"),
    ("figuren", {"regler": {"gewicht": 150}}, "gewicht"),
    ("freundschaften", {"status": "folgt"}, "status"),
    ("kleidungsarten", {"messpunkte": [{"messpunkt": "waist-circ", "richtung": "beidseitig"}]}, "zugabe_min"),
    ("kleidungsarten", {"messpunkte": [{"messpunkt": "nase", "richtung": "beidseitig", "zugabe_min": 0,
                                    "zugabe_max": 5, "einheit": "cm"}]}, "messpunkt"),
    ("kleidungsarten", {"messpunkte": [{"messpunkt": "waist-circ", "pflicht": True, "zugabe_min": 0,
                                    "zugabe_max": 5, "einheit": "prozent"}]}, "richtung"),
    ("kleidungsstuecke", {"groesse": {"abteilung": "kinder", "system": "zahl", "wert": 40}}, "abteilung"),
    ("kleidungsstuecke", {"groesse": {"system": "us", "wert": 8}}, "system"),
    ("kleidungsstuecke", {"groesse": {"system": "zahl"}}, "wert"),
    ("kleidungsstuecke", {"eigenschaften": {"schnitt": "quer"}}, "schnitt"),
    ("kleidungsstuecke", {"eigenschaften": {"dehnbar": "ja"}}, "dehnbar"),
    ("kleidungsstuecke", {"masse": [{"messpunkt": "bust-circ", "wert_cm": 90, "herkunft": "geraten"}]}, "herkunft"),
])
def test_pruefregel_lehnt_falsches_ab(name, falsch, feld):
    """Gegenprobe: Falsche Werte werden erkannt."""
    fehler = verstoesse({**BEISPIELE[name], **falsch}, schema(name))
    assert any(feld in f for f in fehler), fehler


def test_pflichtfeld_fehlt_wird_erkannt():
    dokument = {k: v for k, v in BEISPIELE["kleidungsstuecke"].items() if k != "kleidungsart"}
    assert any("kleidungsart" in f for f in verstoesse(dokument, schema("kleidungsstuecke")))


# ---------------------------------------------------------------- Zusammenspiel mit dem Modul kleidung

def _kleidung_nach_erm_20_10() -> bool:
    from app.module.kleidung.schemas import KleidungsstueckAngaben
    return "kleidungsart" in KleidungsstueckAngaben.model_fields


@pytest.mark.skipif(not _kleidung_nach_erm_20_10(),
                    reason="Modul kleidung ist noch nicht auf das ERM vom 20.10.2026 umgestellt")
def test_modul_kleidung_speichert_passend(monkeypatch, tmp_path, als_test_nutzer):
    """Ein Kleidungsstück, wie das Repository es wirklich an MongoDB schickt,
    muss die Prüfregel erfüllen. Läuft, sobald das Modul umgestellt ist."""
    from fastapi.testclient import TestClient

    from app.core.config import get_settings
    from app.main import app
    from app.module.kleidung import repository

    gespeichert: list[dict] = []

    class Ergebnis:
        inserted_id = ObjectId()

    class FakeCollection:
        async def insert_one(self, dokument):
            gespeichert.append(dict(dokument))
            return Ergebnis()

    monkeypatch.setattr(repository, "_collection", lambda: FakeCollection())
    monkeypatch.setattr(get_settings(), "upload_ordner", str(tmp_path))
    from tests.bilder_hilfe import PNG as png  # echtes kleines Bild
    with TestClient(app) as client:
        antwort = client.post("/api/kleidung", data={"kleidungsart": "jacken"}, files={"bild": ("teil.png", png)})
    assert antwort.status_code == 201, antwort.text
    assert verstoesse(gespeichert[0], schema("kleidungsstuecke")) == []


def test_registrierung_speichert_passend(monkeypatch):
    """Nutzer und Sitzung, wie die Registrierung sie wirklich an MongoDB schickt,
    müssen die Prüfregeln erfüllen."""
    from fastapi.testclient import TestClient

    from app.core import sicherheit
    from app.main import app
    from app.module.nutzer import repository

    gespeichert: dict[str, list[dict]] = {"nutzer": [], "sitzungen": []}

    class Ergebnis:
        inserted_id = ObjectId()

    class FakeCollection:
        def __init__(self, name):
            self.name = name

        async def find_one(self, filter, **kwargs):
            # E-Mail und Nutzername sind frei; nach dem Anlegen findet finden() den neuen Nutzer
            return gespeichert["nutzer"][-1] if "_id" in filter and gespeichert["nutzer"] else None

        async def insert_one(self, dokument):
            gespeichert[self.name].append(dict(dokument))
            return Ergebnis()

    monkeypatch.setattr(repository, "_collection", lambda: FakeCollection("nutzer"))
    monkeypatch.setattr(sicherheit, "get_db", lambda: {"sitzungen": FakeCollection("sitzungen")})
    with TestClient(app) as client:
        antwort = client.post("/api/nutzer/registrieren",
                              json={"email": "a@b.de", "nutzername": "anna", "passwort": "geheim!123"})
    assert antwort.status_code == 201, antwort.text
    assert verstoesse(gespeichert["nutzer"][0], schema("nutzer")) == []
    assert verstoesse(gespeichert["sitzungen"][0], schema("sitzungen")) == []


def test_fruehere_kleidungsarten_werden_shirts():
    """T-Shirts sind seit 27.12.2026 Shirts, Ärmelloses seit 30.12.2026 Tops: beim Lesen übersetzt."""
    assert wl.FRUEHERE_KLEIDUNGSARTEN == {"t_shirts": "shirts"}
    assert not set(wl.FRUEHERE_KLEIDUNGSARTEN) & set(wl.KLEIDUNGSARTEN)
    for gespeichert, aermel, gelesen in [
        ("t_shirts", None, "shirts"), ("t_shirts", "ohne", "tops"), ("shirts", None, "shirts"), ("shirts", "kurz", "shirts"),
        ("shirts", "ohne", "tops"), ("tops", "ohne", "tops"), ("tops", None, "tops"), ("tops", "lang", "shirts"),
        ("blusen", "ohne", "blusen"), ("hosen", None, "hosen"),
    ]:
        teil = {"_id": ObjectId(), "nutzer_id": ObjectId(), "kleidungsart": gespeichert,
                "eigenschaften": {"aermel": aermel} if aermel else None}
        assert kleidung_repository._als_dict(teil)["kleidungsart"] == gelesen


def test_fruehere_unterwaesche_wird_aufgeteilt():
    """Unterwäsche ist seit 27.12.2026 in BHs und Unterhosen aufgeteilt, Unterhemden sind Tops."""
    assert set(wl.UNTERWAESCHE_NACH_UNTERART.values()) <= set(wl.KLEIDUNGSARTEN)
    for eigenschaften, gelesen in [({"unterart": "bh"}, "bhs"), ({"unterart": "slip"}, "unterhosen"),
                                   ({"unterart": "unterhemd"}, "tops"), ({"unterart": "socken"}, "socken"),
                                   ({}, "unterhosen"), (None, "unterhosen")]:
        teil = {"_id": ObjectId(), "nutzer_id": ObjectId(), "kleidungsart": "unterwaesche", "eigenschaften": eigenschaften}
        assert kleidung_repository._als_dict(teil)["kleidungsart"] == gelesen


def test_stammdaten_ziehen_fruehere_kleidungsarten_um():
    """`--stammdaten` stellt vorhandene Teile auf die heutigen Kleidungsarten um und meldet, was veraltet ist."""
    umzuege = []

    class Karteikasten:
        def __init__(self, name):
            self.name = name

        def update_one(self, suche, aenderung, upsert):
            return SimpleNamespace(upserted_id=None)

        def update_many(self, suche, aenderung):
            umzuege.append((self.name, suche, aenderung))
            return SimpleNamespace(modified_count=2 if suche["kleidungsart"] in wl.FRUEHERE_KLEIDUNGSARTEN else 0)

        def find(self, suche, felder):
            return [{"_id": "t_shirts"}]

    meldungen = stammdaten_einspielen({n: Karteikasten(n) for n in ("kleidungsarten", "kleidungsstuecke", "kategorien")})
    assert ("kleidungsstuecke", {"kleidungsart": "t_shirts"}, {"$set": {"kleidungsart": "shirts"}}) in umzuege
    # Zuletzt nach den Ärmeln: ärmellose Shirts → Tops, Tops mit Ärmeln → Shirts
    assert umzuege[-2:] == [
        ("kleidungsstuecke", {"kleidungsart": "shirts", "eigenschaften.aermel": "ohne"}, {"$set": {"kleidungsart": "tops"}}),
        ("kleidungsstuecke", {"kleidungsart": "tops", "eigenschaften.aermel": {"$in": ["lang", "kurz"]}},
         {"$set": {"kleidungsart": "shirts"}}),
    ]
    ohne_unterart = {"$unset": {"eigenschaften.unterart": ""}}
    assert [u for u in umzuege if u[1]["kleidungsart"] == "unterwaesche"][1:] == [  # [0] = Socken, seit 15.12.2026
        ("kleidungsstuecke", {"kleidungsart": "unterwaesche", "eigenschaften.unterart": "bh"},
         {"$set": {"kleidungsart": "bhs"}, **ohne_unterart}),
        ("kleidungsstuecke", {"kleidungsart": "unterwaesche", "eigenschaften.unterart": "unterhemd"},
         {"$set": {"kleidungsart": "tops", "eigenschaften.aermel": "ohne"}, **ohne_unterart}),
        ("kleidungsstuecke", {"kleidungsart": "unterwaesche"}, {"$set": {"kleidungsart": "unterhosen"}, **ohne_unterart}),
    ]
    assert "kleidungsstuecke: 2 T-Shirts nach Shirts umgezogen" in meldungen
    assert "kleidungsarten: t_shirts werden nicht mehr gebraucht (bleiben unverändert)" in meldungen
