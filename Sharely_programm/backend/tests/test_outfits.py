"""Tests für das Modul outfits (Outfit anlegen, anzeigen, Favorit, löschen; Katha 01.12.2026).

Die Datenbank wird durch einen Speicher im Arbeitsspeicher ersetzt (siehe conftest.py),
so laufen die Tests ohne MongoDB. Kleidungsstücke liegen in einem eigenen kleinen Speicher,
damit der Service prüfen kann, ob die Teile dem Nutzer gehören.
"""

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.sicherheit import TEST_NUTZER_ID
from app.main import app
from app.module.kleidung import repository as kleidung_repository
from app.module.outfits import repository

FREMDER_NUTZER = str(ObjectId())


@pytest.fixture
def schrank():
    """Kleidungsstücke im Speicher: drei des Test-Nutzers, eins eines anderen Nutzers."""
    eigene = [str(ObjectId()) for _ in range(3)]
    fremd = str(ObjectId())
    teile = {i: {"id": i, "nutzer_id": TEST_NUTZER_ID} for i in eigene}
    teile[fremd] = {"id": fremd, "nutzer_id": FREMDER_NUTZER}
    return {"eigene": eigene, "fremd": fremd, "teile": teile}


@pytest.fixture
def client(monkeypatch, schrank, als_test_nutzer):
    speicher: dict[str, dict] = {}

    async def kleidung_finden(kleidungsstueck_id, nutzer_id):
        teil = schrank["teile"].get(kleidungsstueck_id)
        return teil if teil and teil["nutzer_id"] == nutzer_id else None

    async def anlegen(daten):
        eintrag = {**daten, "id": str(ObjectId())}
        speicher[eintrag["id"]] = eintrag
        return eintrag

    async def finden(outfit_id, nutzer_id):
        eintrag = speicher.get(outfit_id)
        return eintrag if eintrag and eintrag["nutzer_id"] == nutzer_id else None

    async def alle_des_nutzers(nutzer_id):
        # neueste zuerst, wie die echte Datenbank
        eigene = [e for e in speicher.values() if e["nutzer_id"] == nutzer_id]
        return sorted(eigene, key=lambda e: e["erstellt_am"], reverse=True)

    async def aendern(outfit_id, nutzer_id, daten):
        eintrag = await finden(outfit_id, nutzer_id)
        if eintrag is None:
            return None
        eintrag.update(daten)
        return eintrag

    async def loeschen(outfit_id, nutzer_id):
        if await finden(outfit_id, nutzer_id) is None:
            return False
        del speicher[outfit_id]
        return True

    monkeypatch.setattr(kleidung_repository, "finden", kleidung_finden)
    monkeypatch.setattr(repository, "anlegen", anlegen)
    monkeypatch.setattr(repository, "finden", finden)
    monkeypatch.setattr(repository, "alle_des_nutzers", alle_des_nutzers)
    monkeypatch.setattr(repository, "aendern", aendern)
    monkeypatch.setattr(repository, "loeschen", loeschen)
    with TestClient(app) as c:
        c.speicher = speicher  # damit Tests auch direkt hineinschauen können
        yield c


def anlegen(client, teile, **felder):
    return client.post("/api/outfits", json={"name": "Büro", "teile": teile, **felder})


def test_outfit_anlegen_und_auflisten(client, schrank):
    a, b, c = schrank["eigene"]
    antwort = anlegen(client, [b, a, c], name="  Winterspaziergang ")
    assert antwort.status_code == 201
    o = antwort.json()
    assert o["name"] == "Winterspaziergang"
    assert o["favorit"] is False and o["privat"] is False and o["kategorie_ids"] == []
    # Reihenfolge wie ausgewählt
    assert [t["kleidungsstueck_id"] for t in o["teile"]] == [b, a, c]
    assert [t["position"] for t in o["teile"]] == [0, 1, 2]
    assert "nutzer_id" not in o
    liste = client.get("/api/outfits").json()
    assert [x["id"] for x in liste] == [o["id"]]
    assert client.get(f"/api/outfits/{o['id']}").json()["name"] == "Winterspaziergang"


def test_neuestes_outfit_zuerst(client, schrank):
    a, b, _ = schrank["eigene"]
    erstes = anlegen(client, [a, b], name="Erstes").json()
    zweites = anlegen(client, [a, b], name="Zweites").json()
    assert [o["id"] for o in client.get("/api/outfits").json()] == [zweites["id"], erstes["id"]]


def test_doppelte_teile_zaehlen_einmal(client, schrank):
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b, a]).json()
    assert [t["kleidungsstueck_id"] for t in o["teile"]] == [a, b]


def test_mindestens_zwei_teile(client, schrank):
    a, _, _ = schrank["eigene"]
    assert anlegen(client, [a]).status_code == 422
    assert anlegen(client, [a, a]).status_code == 422  # doppelt zählt nur einmal
    assert anlegen(client, []).status_code == 422


def test_name_ist_pflicht(client, schrank):
    a, b, _ = schrank["eigene"]
    assert anlegen(client, [a, b], name="   ").status_code == 422
    assert anlegen(client, [a, b], name="x" * 101).status_code == 422
    assert client.post("/api/outfits", json={"teile": [a, b]}).status_code == 422


def test_ungueltige_ids_werden_abgelehnt(client, schrank):
    a, _, _ = schrank["eigene"]
    assert anlegen(client, [a, "keine-id"]).status_code == 422
    assert anlegen(client, schrank["eigene"][:2], kategorie_ids=["keine-id"]).status_code == 422


def test_fremde_oder_unbekannte_teile_gehen_nicht(client, schrank):
    a, _, _ = schrank["eigene"]
    antwort = anlegen(client, [a, schrank["fremd"]])
    assert antwort.status_code == 422
    assert "Schrank" in antwort.json()["detail"]
    assert anlegen(client, [a, str(ObjectId())]).status_code == 422
    assert client.speicher == {}  # nichts gespeichert


def test_favorit_und_privat(client, schrank):
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b], favorit=True, privat=True).json()
    assert o["favorit"] is True and o["privat"] is True
    antwort = client.patch(f"/api/outfits/{o['id']}/favorit", json={"favorit": False})
    assert antwort.status_code == 200
    assert antwort.json()["favorit"] is False
    assert antwort.json()["geaendert_am"] is not None
    assert antwort.json()["name"] == "Büro"  # alles andere bleibt
    assert client.patch(f"/api/outfits/{o['id']}/favorit", json={}).status_code == 422


def test_bearbeiten(client, schrank):
    a, b, c = schrank["eigene"]
    o = anlegen(client, [a, b], favorit=True).json()
    antwort = client.put(f"/api/outfits/{o['id']}", json={"name": " Abend ", "teile": [c, a], "privat": True, "favorit": True})
    assert antwort.status_code == 200
    neu = antwort.json()
    assert neu["id"] == o["id"]
    assert neu["name"] == "Abend"
    assert [t["kleidungsstueck_id"] for t in neu["teile"]] == [c, a]
    assert [t["position"] for t in neu["teile"]] == [0, 1]
    assert neu["privat"] is True and neu["favorit"] is True
    assert neu["erstellt_am"] == o["erstellt_am"]
    assert neu["geaendert_am"] is not None
    assert client.get(f"/api/outfits/{o['id']}").json()["name"] == "Abend"


def test_bearbeiten_mit_denselben_regeln_wie_anlegen(client, schrank):
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    adresse = f"/api/outfits/{o['id']}"
    assert client.put(adresse, json={"name": "x", "teile": [a]}).status_code == 422
    assert client.put(adresse, json={"name": "  ", "teile": [a, b]}).status_code == 422
    assert client.put(adresse, json={"name": "x", "teile": [a, schrank["fremd"]]}).status_code == 422
    assert client.get(adresse).json()["name"] == "Büro"  # nichts geändert


def test_loeschen(client, schrank):
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    assert client.delete(f"/api/outfits/{o['id']}").status_code == 204
    assert client.get(f"/api/outfits/{o['id']}").status_code == 404
    assert client.get("/api/outfits").json() == []


def test_fremde_oder_unbekannte_outfits_geben_404(client, schrank):
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    client.speicher[o["id"]]["nutzer_id"] = FREMDER_NUTZER  # gehört jetzt jemand anderem
    for adresse in (f"/api/outfits/{o['id']}", "/api/outfits/keine-id", f"/api/outfits/{ObjectId()}"):
        assert client.get(adresse).status_code == 404
        assert client.patch(f"{adresse}/favorit", json={"favorit": True}).status_code == 404
        assert client.put(adresse, json={"name": "x", "teile": [a, b]}).status_code == 404
        assert client.delete(adresse).status_code == 404
    assert client.get("/api/outfits").json() == []
    assert o["id"] in client.speicher  # das fremde Outfit ist nicht gelöscht


def test_ohne_anmeldung_401():
    with TestClient(app) as c:
        assert c.get("/api/outfits").status_code == 401
        assert c.post("/api/outfits", json={"name": "x", "teile": []}).status_code == 401
