"""Tests für das Modul outfits (Outfit anlegen, anzeigen, Favorit, bearbeiten, löschen; Katha 01.12.2026).

Die Datenbank wird durch einen Speicher im Arbeitsspeicher ersetzt (siehe conftest.py),
so laufen die Tests ohne MongoDB. Kleidungsstücke liegen in einem eigenen kleinen Speicher,
damit der Service prüfen kann, ob die Teile dem Nutzer gehören.

Kurz erklärt:
- Eine *Fixture* (@pytest.fixture) bereitet etwas vor, das ein Test braucht. Ein Test
  bekommt sie, indem er ihren Namen als Parameter nennt, z. B. `def test_…(client, schrank)`.
  Für jeden Test wird sie neu erzeugt, die Tests stören sich also nicht gegenseitig.
- `assert` heißt „muss stimmen“. Stimmt es nicht, schlägt der Test fehl.
- Statuscodes: 200 = ok, 201 = angelegt, 204 = gelöscht (ohne Inhalt), 401 = nicht angemeldet,
  404 = nicht gefunden, 422 = Angaben ungültig.
"""

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.sicherheit import TEST_NUTZER_ID
from app.main import app
from app.module.kleidung import repository as kleidung_repository
from app.module.outfits import repository

# Die ID eines anderen Nutzers, um zu prüfen, dass man nicht an fremde Sachen kommt.
# ObjectId() erzeugt eine neue, zufällige ID im Format von MongoDB.
FREMDER_NUTZER = str(ObjectId())


@pytest.fixture
def schrank():
    """Ein kleiner Kleiderschrank zum Testen: drei Kleidungsstücke des Test-Nutzers
    und eins, das einem anderen Nutzer gehört."""
    eigene = [str(ObjectId()) for _ in range(3)]  # drei neue IDs
    fremd = str(ObjectId())
    # Nachschlagetabelle ID → Kleidungsstück (mehr als ID und Besitzer brauchen die Tests nicht)
    teile = {i: {"id": i, "nutzer_id": TEST_NUTZER_ID} for i in eigene}
    teile[fremd] = {"id": fremd, "nutzer_id": FREMDER_NUTZER}
    return {"eigene": eigene, "fremd": fremd, "teile": teile}


@pytest.fixture
def client(monkeypatch, schrank, als_test_nutzer):
    """Der „Test-Browser“, mit dem die Tests Anfragen an die API schicken.

    Statt der echten Datenbank nimmt er ein einfaches dict (`speicher`). Dafür werden die
    Funktionen aus repository.py (die einzigen, die mit MongoDB reden) durch die kleinen
    Ersatzfunktionen unten ausgetauscht. Sie verhalten sich wie das Original, nur im Arbeitsspeicher.
    `als_test_nutzer` (aus conftest.py) überspringt die Anmeldung: Alle Anfragen gelten als
    vom Test-Nutzer."""
    speicher: dict[str, dict] = {}  # Outfit-ID → Outfit, ersetzt die Collection „outfits“

    async def kleidung_finden(kleidungsstueck_id, nutzer_id):
        """Ersatz für kleidung_repository.finden: das Teil nur, wenn es dem Nutzer gehört."""
        teil = schrank["teile"].get(kleidungsstueck_id)
        return teil if teil and teil["nutzer_id"] == nutzer_id else None

    async def anlegen(daten):
        """Ersatz fürs Speichern: neue ID vergeben und ablegen."""
        eintrag = {**daten, "id": str(ObjectId())}
        speicher[eintrag["id"]] = eintrag
        return eintrag

    async def finden(outfit_id, nutzer_id):
        """Ein Outfit, aber nur, wenn es dem Nutzer gehört (sonst None, wie in der Datenbank)."""
        eintrag = speicher.get(outfit_id)
        return eintrag if eintrag and eintrag["nutzer_id"] == nutzer_id else None

    async def alle_des_nutzers(nutzer_id):
        """Alle Outfits des Nutzers, neueste zuerst, wie die echte Datenbank."""
        eigene = [e for e in speicher.values() if e["nutzer_id"] == nutzer_id]
        return sorted(eigene, key=lambda e: e["erstellt_am"], reverse=True)

    async def aendern(outfit_id, nutzer_id, daten):
        """Die übergebenen Felder überschreiben; None, wenn es kein Outfit des Nutzers ist."""
        eintrag = await finden(outfit_id, nutzer_id)
        if eintrag is None:
            return None
        eintrag.update(daten)
        return eintrag

    async def loeschen(outfit_id, nutzer_id):
        """Löschen; True nur, wenn wirklich ein eigenes Outfit gelöscht wurde."""
        if await finden(outfit_id, nutzer_id) is None:
            return False
        del speicher[outfit_id]
        return True

    # monkeypatch tauscht die echten Funktionen nur für diesen einen Test aus
    # und stellt danach automatisch alles wieder her.
    monkeypatch.setattr(kleidung_repository, "finden", kleidung_finden)
    monkeypatch.setattr(repository, "anlegen", anlegen)
    monkeypatch.setattr(repository, "finden", finden)
    monkeypatch.setattr(repository, "alle_des_nutzers", alle_des_nutzers)
    monkeypatch.setattr(repository, "aendern", aendern)
    monkeypatch.setattr(repository, "loeschen", loeschen)
    with TestClient(app) as c:
        c.speicher = speicher  # damit Tests auch direkt hineinschauen können
        yield c  # yield: hier läuft der Test, danach wird aufgeräumt


def anlegen(client, teile, **felder):
    """Abkürzung für die Tests: Outfit über die API anlegen. Name ist „Büro“, außer ein Test
    gibt etwas anderes mit; **felder nimmt weitere Angaben wie favorit=True auf."""
    return client.post("/api/outfits", json={"name": "Büro", "teile": teile, **felder})


def test_outfit_anlegen_und_auflisten(client, schrank):
    """Der Normalfall: Outfit anlegen, dann taucht es in der Liste und einzeln auf."""
    a, b, c = schrank["eigene"]
    antwort = anlegen(client, [b, a, c], name="  Winterspaziergang ")
    assert antwort.status_code == 201
    o = antwort.json()
    assert o["name"] == "Winterspaziergang"  # Leerzeichen am Rand werden entfernt
    # Ohne Angabe: kein Favorit, nicht privat, keine Kategorien
    assert o["favorit"] is False and o["privat"] is False and o["kategorie_ids"] == []
    # Reihenfolge wie ausgewählt
    assert [t["kleidungsstueck_id"] for t in o["teile"]] == [b, a, c]
    assert [t["position"] for t in o["teile"]] == [0, 1, 2]
    assert "nutzer_id" not in o  # interne Angabe, geht nicht an den Browser
    liste = client.get("/api/outfits").json()
    assert [x["id"] for x in liste] == [o["id"]]
    assert client.get(f"/api/outfits/{o['id']}").json()["name"] == "Winterspaziergang"


def test_neuestes_outfit_zuerst(client, schrank):
    """Die Garderobe zeigt das zuletzt angelegte Outfit ganz vorne."""
    a, b, _ = schrank["eigene"]  # _ = „brauchen wir hier nicht“
    erstes = anlegen(client, [a, b], name="Erstes").json()
    zweites = anlegen(client, [a, b], name="Zweites").json()
    assert [o["id"] for o in client.get("/api/outfits").json()] == [zweites["id"], erstes["id"]]


def test_doppelte_teile_zaehlen_einmal(client, schrank):
    """Wird ein Teil zweimal geschickt, steht es nur einmal im Outfit."""
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b, a]).json()
    assert [t["kleidungsstueck_id"] for t in o["teile"]] == [a, b]


def test_mindestens_zwei_teile(client, schrank):
    """Ein Outfit braucht mindestens zwei verschiedene Kleidungsstücke."""
    a, _, _ = schrank["eigene"]
    assert anlegen(client, [a]).status_code == 422
    assert anlegen(client, [a, a]).status_code == 422  # doppelt zählt nur einmal
    assert anlegen(client, []).status_code == 422


def test_name_ist_pflicht(client, schrank):
    """Der Name darf nicht leer sein (auch nicht nur Leerzeichen) und höchstens 100 Zeichen haben."""
    a, b, _ = schrank["eigene"]
    assert anlegen(client, [a, b], name="   ").status_code == 422
    assert anlegen(client, [a, b], name="x" * 101).status_code == 422  # 101 × „x“
    assert client.post("/api/outfits", json={"teile": [a, b]}).status_code == 422  # Name fehlt ganz


def test_ungueltige_ids_werden_abgelehnt(client, schrank):
    """IDs, die gar nicht wie eine MongoDB-ID aussehen, werden sofort abgelehnt."""
    a, _, _ = schrank["eigene"]
    assert anlegen(client, [a, "keine-id"]).status_code == 422
    assert anlegen(client, schrank["eigene"][:2], kategorie_ids=["keine-id"]).status_code == 422


def test_fremde_oder_unbekannte_teile_gehen_nicht(client, schrank):
    """Sicherheit: Man kann keine Kleidungsstücke anderer Nutzer (oder solche, die es nicht
    gibt) in sein Outfit holen."""
    a, _, _ = schrank["eigene"]
    antwort = anlegen(client, [a, schrank["fremd"]])
    assert antwort.status_code == 422
    assert "Schrank" in antwort.json()["detail"]  # verständliche Fehlermeldung
    assert anlegen(client, [a, str(ObjectId())]).status_code == 422  # gültige ID, aber kein Teil dazu
    assert client.speicher == {}  # nichts gespeichert


def test_favorit_und_privat(client, schrank):
    """Favorit und Privat lassen sich beim Anlegen setzen; das Herz lässt sich danach
    einzeln umschalten, ohne den Rest zu ändern."""
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b], favorit=True, privat=True).json()
    assert o["favorit"] is True and o["privat"] is True
    antwort = client.patch(f"/api/outfits/{o['id']}/favorit", json={"favorit": False})
    assert antwort.status_code == 200
    assert antwort.json()["favorit"] is False
    assert antwort.json()["geaendert_am"] is not None  # Änderungszeitpunkt wird gemerkt
    assert antwort.json()["name"] == "Büro"  # alles andere bleibt
    assert client.patch(f"/api/outfits/{o['id']}/favorit", json={}).status_code == 422  # Angabe fehlt


def test_bearbeiten(client, schrank):
    """Outfit bearbeiten: Name, Teile und Privat ändern sich, ID und Erstelldatum bleiben."""
    a, b, c = schrank["eigene"]
    o = anlegen(client, [a, b], favorit=True).json()
    antwort = client.put(f"/api/outfits/{o['id']}", json={"name": " Abend ", "teile": [c, a], "privat": True, "favorit": True})
    assert antwort.status_code == 200
    neu = antwort.json()
    assert neu["id"] == o["id"]  # dasselbe Outfit, kein neues
    assert neu["name"] == "Abend"
    assert [t["kleidungsstueck_id"] for t in neu["teile"]] == [c, a]  # neue Teile in neuer Reihenfolge
    assert [t["position"] for t in neu["teile"]] == [0, 1]
    assert neu["privat"] is True and neu["favorit"] is True
    assert neu["erstellt_am"] == o["erstellt_am"]
    assert neu["geaendert_am"] is not None
    assert client.get(f"/api/outfits/{o['id']}").json()["name"] == "Abend"  # wirklich gespeichert


def test_bearbeiten_mit_denselben_regeln_wie_anlegen(client, schrank):
    """Beim Bearbeiten gelten dieselben Regeln wie beim Anlegen; bei einem Fehler bleibt
    das Outfit unverändert."""
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    adresse = f"/api/outfits/{o['id']}"
    assert client.put(adresse, json={"name": "x", "teile": [a]}).status_code == 422  # nur ein Teil
    assert client.put(adresse, json={"name": "  ", "teile": [a, b]}).status_code == 422  # leerer Name
    assert client.put(adresse, json={"name": "x", "teile": [a, schrank["fremd"]]}).status_code == 422  # fremdes Teil
    assert client.get(adresse).json()["name"] == "Büro"  # nichts geändert


def test_loeschen(client, schrank):
    """Ein gelöschtes Outfit ist danach weder einzeln noch in der Liste zu finden."""
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    assert client.delete(f"/api/outfits/{o['id']}").status_code == 204
    assert client.get(f"/api/outfits/{o['id']}").status_code == 404
    assert client.get("/api/outfits").json() == []


def test_fremde_oder_unbekannte_outfits_geben_404(client, schrank):
    """Sicherheit: An fremde Outfits kommt man auf keinem Weg heran (anzeigen, Herz,
    bearbeiten, löschen). Die Antwort ist dieselbe wie bei Outfits, die es nicht gibt (404),
    damit man nicht einmal erfährt, dass es das Outfit gibt."""
    a, b, _ = schrank["eigene"]
    o = anlegen(client, [a, b]).json()
    client.speicher[o["id"]]["nutzer_id"] = FREMDER_NUTZER  # gehört jetzt jemand anderem
    # drei Fälle: fremdes Outfit, ungültige ID, gültige ID ohne Outfit
    for adresse in (f"/api/outfits/{o['id']}", "/api/outfits/keine-id", f"/api/outfits/{ObjectId()}"):
        assert client.get(adresse).status_code == 404
        assert client.patch(f"{adresse}/favorit", json={"favorit": True}).status_code == 404
        assert client.put(adresse, json={"name": "x", "teile": [a, b]}).status_code == 404
        assert client.delete(adresse).status_code == 404
    assert client.get("/api/outfits").json() == []  # fremde Outfits stehen nicht in der eigenen Liste
    assert o["id"] in client.speicher  # das fremde Outfit ist nicht gelöscht


def test_ohne_anmeldung_401():
    """Ohne Anmeldung gibt es gar nichts. Dieser Test nutzt bewusst nicht die Fixture
    `client`, weil die die Anmeldung überspringt."""
    with TestClient(app) as c:
        assert c.get("/api/outfits").status_code == 401
        assert c.post("/api/outfits", json={"name": "x", "teile": []}).status_code == 401
