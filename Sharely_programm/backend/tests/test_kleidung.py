"""Tests für User Story 8 (Kleidungsstück digitalisieren), Felder nach dem ERM vom 20.10.2026.

Die Datenbank wird durch einen Speicher im Arbeitsspeicher ersetzt, die Bilder
landen in einem temporären Ordner. So laufen die Tests ohne MongoDB.
"""

import asyncio
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core import wertelisten as wl
from app.core.config import get_settings
from app.core.sicherheit import TEST_NUTZER_ID
from app.main import app
from app.module.kleidung import repository
from app.module.outfits import repository as outfits_repository
from app.module.verleihen import repository as verleihen_repository
from app.module.kleidung.schemas import Messpunkt

from tests.bilder_hilfe import JPEG, PNG  # echte kleine Bilder (Metadaten-Prüfung, app/core/bilder.py)


@pytest.fixture
def client(monkeypatch, tmp_path, als_test_nutzer):
    speicher: dict[str, dict] = {}

    async def anlegen(daten):
        eintrag = {**daten, "id": str(ObjectId())}
        speicher[eintrag["id"]] = eintrag
        return eintrag

    async def finden(kleidungsstueck_id, nutzer_id):
        eintrag = speicher.get(kleidungsstueck_id)
        return eintrag if eintrag and eintrag["nutzer_id"] == nutzer_id else None

    async def alle_des_nutzers(nutzer_id):
        # wie die echte Datenbank: zuerst nach position (ohne position ganz vorn), dann neueste zuerst
        eigene = [e for e in speicher.values() if e["nutzer_id"] == nutzer_id]
        eigene.sort(key=lambda e: e["erstellt_am"], reverse=True)
        return sorted(eigene, key=lambda e: -1 if e.get("position") is None else e["position"])

    async def reihenfolge_setzen(ids, nutzer_id):
        for i, k in enumerate(ids):
            if k in speicher and speicher[k]["nutzer_id"] == nutzer_id:
                speicher[k]["position"] = i

    async def aendern(kleidungsstueck_id, nutzer_id, daten):
        eintrag = await finden(kleidungsstueck_id, nutzer_id)
        if eintrag is None:
            return None
        eintrag.update(daten)
        return eintrag

    async def loeschen(kleidungsstueck_id, nutzer_id):
        # wie die echte Datenbank: nur eigene Teile, True wenn etwas gelöscht wurde
        if await finden(kleidungsstueck_id, nutzer_id) is None:
            return False
        del speicher[kleidungsstueck_id]
        return True

    # Beim Löschen eines Teils räumt kleidung die Outfits auf; hier nur mitschreiben, welches Teil
    entfernt_aus_outfits: list[str] = []

    async def teil_entfernen(kleidungsstueck_id):
        entfernt_aus_outfits.append(kleidungsstueck_id)

    monkeypatch.setattr(outfits_repository, "teil_entfernen", teil_entfernen)
    # Leihvorgänge zum Teil werden mitgelöscht (ERM Abschnitt 8); hier nur mitschreiben
    vorgaenge_geloescht: list[str] = []

    async def loeschen_zum_teil(kleidungsstueck_id):
        vorgaenge_geloescht.append(kleidungsstueck_id)

    monkeypatch.setattr(verleihen_repository, "loeschen_zum_teil", loeschen_zum_teil)
    monkeypatch.setattr(repository, "loeschen", loeschen)
    monkeypatch.setattr(repository, "aendern", aendern)
    monkeypatch.setattr(repository, "anlegen", anlegen)
    monkeypatch.setattr(repository, "finden", finden)
    monkeypatch.setattr(repository, "alle_des_nutzers", alle_des_nutzers)
    monkeypatch.setattr(repository, "reihenfolge_setzen", reihenfolge_setzen)
    monkeypatch.setattr(get_settings(), "upload_ordner", str(tmp_path))
    with TestClient(app) as c:
        c.speicher = speicher  # für Tests, die alte Einträge direkt „in der Datenbank“ nachbauen
        yield c


def hochladen(client, bild=PNG, dateiname="shirt.png", **felder):
    daten = {"kleidungsart": "shirts", **felder}
    return client.post("/api/kleidung", data=daten, files={"bild": (dateiname, bild)})


def test_nur_bild_und_kleidungsart_genuegen(client, tmp_path):
    antwort = hochladen(client)
    assert antwort.status_code == 201
    k = antwort.json()
    assert k["kleidungsart"] == "shirts"
    assert k["name"] is None
    assert k["favorit"] is False
    assert k["privat"] is False
    assert k["saison"] == [] and k["kategorie_ids"] == [] and k["masse"] == []
    assert k["farbe"] is None and k["material"] is None and k["preis"] is None and k["kaufdatum"] is None
    assert k["status"] == "im_schrank"
    assert k["leihvorgang_id"] is None
    assert k["bild_url"].startswith(f"/api/kleidung/{k['id']}/bild?v=")
    assert len(list(tmp_path.rglob("*.png"))) == 1


def test_alle_eigenschaften(client):
    kategorie = str(ObjectId())
    antwort = hochladen(
        client,
        kleidungsart="jacken",
        name="  Wintermantel ",
        favorit="true",
        privat="true",
        farbe="dunkelblau",
        material="kaschmir",
        saison=["herbst", "winter"],
        preis="89.999",
        kaufdatum="2025-11-02",
        status="wunsch",
        kategorie_ids=[kategorie, kategorie],
        masse=json.dumps([
            {"messpunkt": "bust-circ", "wert_cm": 104.04},
            {"messpunkt": "upperarm-circ", "wert_cm": 34},
        ]),
        groesse=json.dumps({"abteilung": "unisex", "system": "buchstabe", "wert": "L"}),
        eigenschaften=json.dumps({"schnitt": "oversize", "laenge": "lang"}),
    )
    assert antwort.status_code == 201
    k = antwort.json()
    assert k["name"] == "Wintermantel"
    assert k["favorit"] is True and k["privat"] is True
    assert k["farbe"] == "dunkelblau"
    assert k["material"] == "kaschmir"
    assert k["saison"] == ["herbst", "winter"]
    assert k["preis"] == 90.0
    assert k["kaufdatum"] == "2025-11-02"
    assert k["status"] == "wunsch"
    assert k["kategorie_ids"] == [kategorie]
    masse = {m["messpunkt"]: m for m in k["masse"]}
    # selbst gemessen gewinnt, der Rest kommt aus der Größe (Unisex L = Herren 52/54)
    assert masse["bust-circ"] == {"messpunkt": "bust-circ", "wert_cm": 104.0, "herkunft": "gemessen"}
    assert masse["upperarm-circ"] == {"messpunkt": "upperarm-circ", "wert_cm": 34.0, "herkunft": "gemessen"}
    assert masse["waist-circ"] == {"messpunkt": "waist-circ", "wert_cm": 105.5, "herkunft": "groesse"}  # oversize: wie Brust
    assert masse["hips-circ"]["herkunft"] == "groesse" and masse["armlaenge"]["herkunft"] == "hochgerechnet"
    assert k["groesse"] == {"abteilung": "unisex", "system": "buchstabe", "wert": "L"}
    assert k["eigenschaften"]["schnitt"] == "oversize" and k["eigenschaften"]["laenge"] == "lang"
    assert k["eigenschaften"]["aermel"] == "lang"  # Vorauswahl der Kleidungsart
    assert k["eigenschaften"]["dehnbar"] is False


def test_entfallene_felder_werden_ignoriert(client):
    k = hochladen(client, marke="Vaude", anlass="sport", notiz="x", herkunft="laden").json()
    for feld in ("marke", "anlass", "notiz", "herkunft", "kategorie"):
        assert feld not in k


def test_leerer_name_wird_none(client):
    assert hochladen(client, name="   ").json()["name"] is None


def test_alle_kleidungsarten(client):
    for art in wl.KLEIDUNGSARTEN:
        assert hochladen(client, kleidungsart=art).status_code == 201
    assert hochladen(client, kleidungsart="oberteile").status_code == 422


def test_status_beim_anlegen(client):
    assert hochladen(client, status="geliehen").json()["status"] == "geliehen"
    assert hochladen(client, status="wunsch").json()["status"] == "wunsch"
    # verliehen setzt nur das Modul verleihen, verschenkt gibt es nicht mehr
    assert hochladen(client, status="verliehen").status_code == 422
    assert hochladen(client, status="verschenkt").status_code == 422


def test_leihvorgang_id_setzt_nur_das_system(client):
    k = hochladen(client, status="geliehen", leihvorgang_id=str(ObjectId())).json()
    assert k["leihvorgang_id"] is None


def test_ganzjaehrig(client):
    assert hochladen(client, saison=["ganzjaehrig"]).json()["saison"] == ["ganzjaehrig"]
    assert hochladen(client, saison=["ganzjaehrig", "sommer"]).status_code == 422


def test_kaufdatum_in_zukunft_wird_abgelehnt(client):
    morgen = (date.today() + timedelta(days=1)).isoformat()
    assert hochladen(client, kaufdatum=morgen).status_code == 422


def test_ungueltige_auswahl_wird_abgelehnt(client):
    assert hochladen(client, farbe="dunkelgrün").status_code == 422
    assert hochladen(client, material="Denim").status_code == 422
    assert hochladen(client, material=["baumwolle", "elasthan"]).status_code == 422  # nur eins
    assert hochladen(client, saison=["keine"]).status_code == 422
    assert hochladen(client, preis="-5").status_code == 422
    assert hochladen(client, kategorie_ids=["business"]).status_code == 422


def test_ungueltige_masse_werden_abgelehnt(client):
    def masse(*eintraege):
        return hochladen(client, masse=json.dumps(list(eintraege))).status_code

    assert masse({"messpunkt": "ellenbogen", "wert_cm": 30}) == 422
    assert masse({"messpunkt": "waist-circ", "wert_cm": 0}) == 422
    assert masse({"messpunkt": "waist-circ", "wert_cm": 80}, {"messpunkt": "waist-circ", "wert_cm": 82}) == 422
    assert hochladen(client, masse="kein json").status_code == 422


def test_masse_nur_an_messpunkten_der_kleidungsart(client):
    """Bei Shirts wird keine Fußlänge gemessen (wl.MESSPUNKTE_JE_KLEIDUNGSART)."""
    assert hochladen(client, masse=json.dumps([{"messpunkt": "fusslaenge", "wert_cm": 25}])).status_code == 422
    assert hochladen(client, kleidungsart="schuhe",
                     masse=json.dumps([{"messpunkt": "fusslaenge", "wert_cm": 25}])).status_code == 201


def groesse(**g):
    return json.dumps(g)


def test_groesse_je_schreibweise(client):
    """Maßeingabe 08.12.2026: jede Schreibweise wird angenommen und vereinheitlicht."""
    def k(art, g, **felder):
        antwort = hochladen(client, kleidungsart=art, groesse=g, **felder)
        assert antwort.status_code == 201, antwort.text
        return antwort.json()["groesse"]

    assert k("pullover", groesse(abteilung="damen", system="zahl", wert=40))["wert"] == 40
    assert k("hosen", groesse(abteilung="herren", system="wl", wert={"w": 32, "l": 32}))["wert"] == {"w": 32, "l": 32}
    assert k("hosen", groesse(abteilung="herren", system="wl", wert={"w": 32}))["wert"] == {"w": 32}
    assert k("shirts", groesse(abteilung="herren", system="kragenweite", wert=40))["wert"] == 40
    bh = k("bhs", groesse(system="bh", wert={"band": 75, "cup": "B"}))
    assert bh == {"abteilung": None, "system": "bh", "wert": {"band": 75, "cup": "B"}}
    assert k("socken", groesse(system="socken", wert={"von": 39, "bis": 42}))["wert"] == {"von": 39, "bis": 42}
    assert k("schuhe", groesse(system="eu", wert=38.5))["wert"] == 38.5
    assert k("schuhe", groesse(abteilung="damen", system="innenlaenge", wert=25.55))["abteilung"] is None


def test_ungueltige_groesse_wird_abgelehnt(client):
    def status(art, g, **felder):
        return hochladen(client, kleidungsart=art, groesse=g, **felder).status_code

    assert status("pullover", groesse(abteilung="damen", system="buchstabe", wert="XXXXL")) == 422
    assert status("pullover", groesse(system="buchstabe", wert="M")) == 422  # Abteilung fehlt
    assert status("pullover", groesse(abteilung="damen", system="zahl", wert=41)) == 422  # nur gerade
    assert status("pullover", groesse(abteilung="damen", system="wl", wert={"w": 30})) == 422  # W/L nur bei Hosen
    assert status("hosen", groesse(abteilung="damen", system="wl", wert={"w": 50})) == 422
    assert status("hosen", groesse(abteilung="damen", system="wl", wert={"w": 30, "l": 25})) == 422
    assert status("hosen", groesse(abteilung="damen", system="wl", wert={"w": 30.5})) == 422
    assert status("shirts", groesse(abteilung="damen", system="kragenweite", wert=38)) == 422
    assert status("bhs", groesse(system="bh", wert={"band": 77, "cup": "B"})) == 422
    assert status("unterhosen", groesse(system="bh", wert={"band": 75, "cup": "B"})) == 422
    assert status("schuhe", groesse(system="eu", wert=38.3)) == 422
    assert status("accessoires", groesse(system="eu", wert=38)) == 422
    assert hochladen(client, groesse="M").status_code == 422  # kein JSON


def test_eigenschaften_je_kleidungsart(client):
    k = hochladen(client, kleidungsart="hosen", eigenschaften='{"schnitt": "skinny"}').json()["eigenschaften"]
    assert (k["schnitt"], k["beinlaenge"], k["bundhoehe"], k["dehnbar"]) == ("skinny", "lang", "normal", False)
    assert k["aermel"] is None
    assert hochladen(client, kleidungsart="pullover").json()["eigenschaften"]["dehnbar"] is True
    rock = hochladen(client, kleidungsart="roecke", eigenschaften='{"laenge": "mini", "laenge_cm": 38.04}')
    assert rock.json()["eigenschaften"]["laenge_cm"] == 38.0

    def status(art, e):
        return hochladen(client, kleidungsart=art, eigenschaften=e).status_code

    assert status("hosen", '{"aermel": "lang"}') == 422          # gibt es bei Hosen nicht
    assert status("hosen", '{"schnitt": "oversize"}') == 422     # Wert passt nicht zu Hosen
    assert status("pullover", '{"schnitt": "quer"}') == 422      # unbekannter Wert
    assert status("roecke", '{"laenge_cm": 10}') == 422          # außerhalb 25 … 120 cm
    assert status("unterhosen", '{"dehnbar": false}') == 422     # wird bei Unterwäsche nicht gefragt
    assert status("pullover", "kein json") == 422


def test_altes_teil_ohne_neue_felder_bleibt_lesbar():
    """Teile von vor dem 08.12.2026: Maße an beliebigen Messpunkten, ohne herkunft und eigenschaften."""
    from datetime import datetime, timezone

    from app.module.kleidung.schemas import KleidungsstueckAntwort

    k = KleidungsstueckAntwort(id="1", kleidungsart="shirts", status="im_schrank", bild_url="/x",
                               erstellt_am=datetime.now(timezone.utc),
                               masse=[{"messpunkt": "napetowaist-dist", "wert_cm": 40}])
    assert k.masse[0].herkunft.value == "gemessen" and k.groesse is None


def test_eingabe_fuer_die_seite(client):
    """GET /api/kleidung/eingabe: Fragen je Kleidungsart, ohne Anmeldung."""
    from fastapi.testclient import TestClient

    from app.main import app

    antwort = TestClient(app).get("/api/kleidung/eingabe")
    assert antwort.status_code == 200
    e = antwort.json()
    assert set(e["kleidungsarten"]) == set(wl.KLEIDUNGSARTEN)
    hosen = e["kleidungsarten"]["hosen"]
    assert hosen["groessen_systeme"] == ["buchstabe", "zahl", "wl"]
    schnitt = next(f for f in hosen["eigenschaften"] if f["name"] == "schnitt")
    assert schnitt["vorauswahl"] == "gerade" and schnitt["pflicht"] is True
    assert {"wert": "skinny", "text": "skinny"} in schnitt["werte"]
    assert next(f for f in hosen["massfelder"] if f["messpunkt"] == "waist-circ")["name"] == "Bundweite"
    assert e["kleidungsarten"]["accessoires"]["massfelder"] == []
    assert e["bereiche"]["w"] == [22, 48]


def test_grenzen_der_genauen_masse(client):
    """POST /api/kleidung/eingabe/grenzen: Spanne zur Größe, ohne Größe die aller Größen."""
    from app.main import app

    t = TestClient(app)
    ohne = t.post("/api/kleidung/eingabe/grenzen", json={"kleidungsart": "pullover"}).json()
    mit = t.post("/api/kleidung/eingabe/grenzen", json={
        "kleidungsart": "pullover", "groesse": {"system": "buchstabe", "abteilung": "damen", "wert": "M"},
        "eigenschaften": {"schnitt": "gerade"}}).json()
    assert ohne["aus_groesse"] is False and mit["aus_groesse"] is True
    b_ohne, b_mit = ohne["grenzen"]["bust-circ"], mit["grenzen"]["bust-circ"]
    assert b_ohne["von"] < b_mit["von"] < 93.5 < b_mit["bis"] < b_ohne["bis"]
    # halb getippte Größe (W fehlt) liefert die Spanne aller Größen statt eines Fehlers
    halb = t.post("/api/kleidung/eingabe/grenzen", json={
        "kleidungsart": "hosen", "groesse": {"system": "wl", "abteilung": "herren", "wert": {}}}).json()
    assert halb["aus_groesse"] is False


def test_genaues_mass_ausserhalb_der_groesse(client):
    groesse = json.dumps({"system": "buchstabe", "abteilung": "damen", "wert": "M"})
    zu_gross = json.dumps([{"messpunkt": "bust-circ", "wert_cm": 180}])
    antwort = hochladen(client, kleidungsart="pullover", groesse=groesse, masse=zu_gross)
    assert antwort.status_code == 422 and "Brustweite" in antwort.text
    # ohne Größe gilt die Spanne aller Größen: 180 cm Brust ist dann möglich
    assert hochladen(client, kleidungsart="pullover", masse=zu_gross).status_code == 201
    passend = json.dumps([{"messpunkt": "bust-circ", "wert_cm": 110}])
    assert hochladen(client, kleidungsart="pullover", groesse=groesse, masse=passend).status_code == 201


def test_messpunkte_wie_in_der_glb():
    datei = Path(__file__).parents[3] / "docs" / "avatar" / "messpunkte.json"  # Repo-Hauptordner
    schluessel = json.loads(datei.read_text(encoding="utf-8"))["masse"].keys()
    assert {m.value for m in Messpunkt} == set(schluessel)


def test_bild_und_liste_abrufen(client):
    k = hochladen(client, bild=JPEG, dateiname="foto.jpg").json()
    bild = client.get(k["bild_url"])
    assert bild.status_code == 200
    assert bild.content == JPEG
    assert [e["id"] for e in client.get("/api/kleidung").json()] == [k["id"]]
    assert client.get(f"/api/kleidung/{k['id']}").json()["kleidungsart"] == "shirts"


def test_kein_bild_wird_abgelehnt(client, tmp_path):
    antwort = hochladen(client, bild=b"%PDF-1.7 kein Bild", dateiname="trick.png")
    assert antwort.status_code == 415
    assert "kein unterstütztes Bild" in antwort.json()["detail"]
    assert list(tmp_path.rglob("*.*")) == []


def test_zu_grosses_bild_wird_abgelehnt(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_bild_mb", 1)
    antwort = hochladen(client, bild=PNG + b"\x00" * (1024 * 1024))
    assert antwort.status_code == 413
    assert "zu groß" in antwort.json()["detail"]


def test_fehlende_kleidungsart_wird_abgelehnt(client):
    antwort = client.post("/api/kleidung", files={"bild": ("shirt.png", PNG)})
    assert antwort.status_code == 422


def test_fehlendes_bild_wird_abgelehnt(client):
    assert client.post("/api/kleidung", data={"kleidungsart": "hosen"}).status_code == 422


def test_unbekanntes_kleidungsstueck(client):
    assert client.get("/api/kleidung/gibtsnicht").status_code == 404
    assert client.get("/api/kleidung/gibtsnicht/bild").status_code == 404


# ---------- Bearbeiten: PUT /api/kleidung/{id} (Wunsch Katha, 24.11.2026) ----------


def aendern(client, kleidungsstueck_id, bild=None, **felder):
    daten = {"kleidungsart": "shirts", **felder}
    dateien = {"bild": ("neu.jpg", bild)} if bild is not None else None
    return client.put(f"/api/kleidung/{kleidungsstueck_id}", data=daten, files=dateien)


def test_bearbeiten_ersetzt_alle_angaben(client):
    alt = hochladen(client, name="Shirt", favorit="true", farbe="rot", saison=["sommer"], preis="10").json()
    antwort = aendern(client, alt["id"], kleidungsart="pullover", name="Strickpulli", material="wolle",
                      saison=["winter"], status="wunsch")
    assert antwort.status_code == 200
    k = antwort.json()
    assert (k["kleidungsart"], k["name"], k["material"], k["saison"], k["status"]) == (
        "pullover", "Strickpulli", "wolle", ["winter"], "wunsch")
    # nicht mitgeschickt = leer bzw. false, wie beim Anlegen
    assert k["favorit"] is False and k["farbe"] is None and k["preis"] is None
    assert k["id"] == alt["id"] and k["erstellt_am"] == alt["erstellt_am"]
    assert client.get(f"/api/kleidung/{alt['id']}").json()["name"] == "Strickpulli"


def test_bearbeiten_ohne_neues_bild_behaelt_das_foto(client, tmp_path):
    alt = hochladen(client).json()
    assert aendern(client, alt["id"], name="Neu").status_code == 200
    assert client.get(f"/api/kleidung/{alt['id']}/bild").content == PNG
    assert len(list(tmp_path.rglob("*.*"))) == 1


def test_bearbeiten_mit_neuem_bild_ersetzt_und_loescht_das_alte(client, tmp_path):
    alt = hochladen(client).json()
    assert aendern(client, alt["id"], bild=JPEG).status_code == 200
    assert client.get(f"/api/kleidung/{alt['id']}/bild").content == JPEG
    assert not list(tmp_path.rglob("*.png")) and len(list(tmp_path.rglob("*.jpg"))) == 1


def test_bearbeiten_mit_ungueltigem_bild_aendert_nichts(client, tmp_path):
    alt = hochladen(client, name="Shirt").json()
    assert aendern(client, alt["id"], bild=b"kein bild", name="Neu").status_code == 415
    assert client.get(f"/api/kleidung/{alt['id']}").json()["name"] == "Shirt"
    assert len(list(tmp_path.rglob("*.*"))) == 1


def test_bearbeiten_prueft_wie_beim_anlegen(client):
    alt = hochladen(client).json()
    morgen = (date.today() + timedelta(days=1)).isoformat()
    assert aendern(client, alt["id"], kaufdatum=morgen).status_code == 422
    assert aendern(client, alt["id"], status="verliehen").status_code == 422
    assert client.put(f"/api/kleidung/{alt['id']}", data={}).status_code == 422  # Kleidungsart fehlt


def test_bearbeiten_unbekannt_oder_fremd_gibt_404(client):
    assert aendern(client, str(ObjectId())).status_code == 404
    assert aendern(client, "keine-id").status_code == 404


def test_bearbeiten_laesst_status_verliehen_unveraendert(client):
    alt = hochladen(client).json()
    # Den Status „verliehen“ setzt sonst nur das Modul verleihen; hier direkt im Ersatz-Speicher
    asyncio.run(repository.aendern(alt["id"], TEST_NUTZER_ID, {"status": "verliehen"}))
    k = aendern(client, alt["id"], name="Neu", status="im_schrank").json()
    assert (k["name"], k["status"]) == ("Neu", "verliehen")


# ---------- Favorit-Herz: PATCH /api/kleidung/{id}/favorit (Wunsch Katha, 24.11.2026) ----------


def test_favorit_setzen_aendert_nur_das_herz(client):
    kategorie = str(ObjectId())
    alt = hochladen(client, name="Shirt", farbe="rot", kategorie_ids=[kategorie]).json()
    antwort = client.patch(f"/api/kleidung/{alt['id']}/favorit", json={"favorit": True})
    assert antwort.status_code == 200
    k = antwort.json()
    assert k["favorit"] is True
    assert (k["name"], k["farbe"], k["kategorie_ids"]) == ("Shirt", "rot", [kategorie])
    assert client.patch(f"/api/kleidung/{alt['id']}/favorit", json={"favorit": False}).json()["favorit"] is False


def test_favorit_setzen_prueft_eingaben(client):
    alt = hochladen(client).json()
    assert client.patch(f"/api/kleidung/{alt['id']}/favorit", json={}).status_code == 422
    assert client.patch(f"/api/kleidung/{ObjectId()}/favorit", json={"favorit": True}).status_code == 404


# ---------- Löschen: DELETE /api/kleidung/{id} (Wunsch Katha, 24.11.2026) ----------


def test_loeschen_entfernt_teil_und_foto(client, tmp_path):
    k = hochladen(client).json()
    assert len(list(tmp_path.rglob("*.png"))) == 1
    antwort = client.delete(f"/api/kleidung/{k['id']}")
    assert antwort.status_code == 204
    # danach ist das Teil weg: nicht mehr abrufbar, nicht mehr in der Liste, Foto gelöscht
    assert client.get(f"/api/kleidung/{k['id']}").status_code == 404
    assert client.get("/api/kleidung").json() == []
    assert not list(tmp_path.rglob("*.png"))


def test_loeschen_unbekannt_oder_fremd_gibt_404(client):
    assert client.delete(f"/api/kleidung/{ObjectId()}").status_code == 404
    assert client.delete("/api/kleidung/keine-id").status_code == 404


def test_loeschen_verliehener_teile_geht_nicht(client, tmp_path):
    k = hochladen(client).json()
    # Den Status „verliehen“ setzt sonst nur das Modul verleihen; hier direkt im Ersatz-Speicher
    asyncio.run(repository.aendern(k["id"], TEST_NUTZER_ID, {"status": "verliehen"}))
    antwort = client.delete(f"/api/kleidung/{k['id']}")
    assert antwort.status_code == 409
    assert "verliehen" in antwort.json()["detail"]
    # Teil und Foto sind noch da
    assert client.get(f"/api/kleidung/{k['id']}").status_code == 200
    assert len(list(tmp_path.rglob("*.png"))) == 1


def test_eigene_reihenfolge_und_neue_teile_vorn(client):
    """Drag & Drop im Schrank: Die gespeicherte Reihenfolge gilt, ein später hinzugefügtes Teil
    steht trotzdem ganz vorn (Datum des Hinzufügens bleibt die Grundsortierung)."""
    a, b, c = (hochladen(client, name=n).json()["id"] for n in "abc")
    namen = lambda: [k["name"] for k in client.get("/api/kleidung").json()]
    assert namen() == ["c", "b", "a"]  # ohne eigene Reihenfolge: neueste zuerst

    assert client.put("/api/kleidung/reihenfolge", json={"ids": [a, c, b]}).status_code == 204
    assert namen() == ["a", "c", "b"]

    hochladen(client, name="d")
    assert namen() == ["d", "a", "c", "b"]


def test_reihenfolge_prueft_ids(client):
    """Ungültige IDs → 422; fremde oder unbekannte IDs ändern nichts."""
    assert client.put("/api/kleidung/reihenfolge", json={"ids": ["kaputt"]}).status_code == 422
    assert client.put("/api/kleidung/reihenfolge", json={"ids": [str(ObjectId())]}).status_code == 204


def test_shirts_und_socken_anlegen(client):
    """Shirts (seit 27.12.2026 statt T-Shirts) und Socken mit Sockengröße."""
    e = client.get("/api/kleidung/eingabe").json()["kleidungsarten"]
    assert "t_shirts" not in e
    assert e["shirts"]["name"] == "Shirts" and e["socken"]["name"] == "Socken"
    assert [m["messpunkt"] for m in e["socken"]["massfelder"]] == ["fusslaenge"]
    t = hochladen(client, kleidungsart="shirts", groesse=json.dumps({"abteilung": "damen", "system": "buchstabe", "wert": "M"}))
    assert t.status_code == 201, t.text
    assert t.json()["eigenschaften"]["aermel"] == "kurz"
    s = hochladen(client, kleidungsart="socken", groesse=json.dumps({"system": "socken", "wert": {"von": 39, "bis": 42}}))
    assert s.status_code == 201, s.text
    assert hochladen(client, kleidungsart="socken", eigenschaften=json.dumps({"schuhart": "stiefel"})).status_code == 422
    assert hochladen(client, kleidungsart="unterwaesche").status_code == 422  # seit 27.12.2026 BHs und Unterhosen


def test_tops_sind_aermellos(client):
    """Tops (seit 30.12.2026) = ärmellos, sonst wie Shirts; Shirts haben immer Ärmel."""
    e = client.get("/api/kleidung/eingabe").json()["kleidungsarten"]
    assert e["tops"]["name"] == "Tops" and e["tops"]["massfelder"] == e["shirts"]["massfelder"]
    m = json.dumps({"abteilung": "damen", "system": "buchstabe", "wert": "M"})
    top = hochladen(client, kleidungsart="tops", groesse=m)
    assert top.status_code == 201, top.text
    assert (top.json()["kleidungsart"], top.json()["eigenschaften"]["aermel"]) == ("tops", "ohne")
    assert not {"armlaenge", "upperarm-circ"} & {x["messpunkt"] for x in top.json()["masse"]}
    assert hochladen(client, kleidungsart="tops", eigenschaften='{"aermel": "kurz"}').status_code == 422
    assert hochladen(client, kleidungsart="shirts", eigenschaften='{"aermel": "ohne"}').status_code == 422
    assert hochladen(client, kleidungsart="blusen", eigenschaften='{"aermel": "ohne"}').status_code == 201


def test_blusen_hemden_und_shorts_anlegen(client):
    """Neue Kleidungsarten (27.12.2026): Fragen wie Shirts bzw. Hosen, passend vorausgewählt."""
    e = client.get("/api/kleidung/eingabe").json()["kleidungsarten"]
    assert [e[a]["name"] for a in ("blusen", "hemden", "shorts")] == ["Blusen", "Hemden", "Shorts"]
    assert e["shorts"]["massfelder"] == e["hosen"]["massfelder"]
    m = json.dumps({"abteilung": "damen", "system": "buchstabe", "wert": "M"})
    bluse = hochladen(client, kleidungsart="blusen", groesse=m).json()["eigenschaften"]
    assert (bluse["aermel"], bluse["kragen"], bluse["dehnbar"]) == ("lang", "ohne", False)
    hemd = hochladen(client, kleidungsart="hemden",
                     groesse=json.dumps({"abteilung": "herren", "system": "kragenweite", "wert": 40})).json()
    assert (hemd["eigenschaften"]["kragen"], hemd["eigenschaften"]["dehnbar"]) == ("hemdkragen", False)
    assert "neck-circ" in [x["messpunkt"] for x in hemd["masse"]]
    kurz = hochladen(client, kleidungsart="shorts", groesse=m).json()
    assert kurz["eigenschaften"]["beinlaenge"] == "shorts"
    assert "schrittlaenge" not in [x["messpunkt"] for x in kurz["masse"]]
    assert hochladen(client, kleidungsart="shorts", eigenschaften='{"beinlaenge": "lang"}').status_code == 422


def test_material_als_liste_bleibt_lesbar(client):
    """Vom 21. bis 22.12.2026 wurde Material als Liste gespeichert (höchstens ein Eintrag)."""
    for alt, neu in [(["leder"], "leder"), ([], None), ("leder", "leder"), (None, None)]:
        k = hochladen(client).json()
        client.speicher[k["id"]]["material"] = alt
        assert client.get(f"/api/kleidung/{k['id']}").json()["material"] == neu


def test_foto_wird_ohne_gps_gespeichert(client):
    """Datenschutz (22.12.2026): Der Aufnahmeort aus dem Handyfoto landet nicht im Bildspeicher."""
    import io
    from PIL import Image
    from tests.bilder_hilfe import bild_mit_gps

    k = hochladen(client, bild=bild_mit_gps("JPEG"), dateiname="handy.jpg").json()
    gespeichert = client.get(k["bild_url"]).content
    assert len(Image.open(io.BytesIO(gespeichert)).getexif()) == 0
    assert b"Testhandy" not in gespeichert
