"""Tests für Freundschaftsanfragen (Modul freunde, ERM Entscheidung 7 und Regel 4), ohne MongoDB.

Die Collection `freundschaften` wird durch einen Speicher im Arbeitsspeicher ersetzt, die Nutzer
durch drei feste Konten. Wer gerade angemeldet ist, stellt `als(...)` um.
"""

from datetime import datetime, timezone

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.sicherheit import aktueller_nutzer
from app.main import app
from app.module.freunde import repository
from app.module.nutzer import repository as nutzer_repository

ANNA, BEN, CARL = (str(ObjectId()) for _ in range(3))
NAMEN = {ANNA: "anna", BEN: "ben", CARL: "carl"}


@pytest.fixture
def client(monkeypatch):
    speicher: dict[str, dict] = {}

    async def paar_finden(a, b):
        for f in speicher.values():
            if {f["anfragender_id"], f["angefragter_id"]} == {a, b}:
                return dict(f)
        return None

    async def finden(freundschaft_id):
        return dict(speicher[freundschaft_id]) if freundschaft_id in speicher else None

    async def anlegen(daten):
        eintrag = {**daten, "id": str(ObjectId())}
        speicher[eintrag["id"]] = eintrag
        return dict(eintrag)

    async def aendern(freundschaft_id, felder, nur_wenn=None):
        eintrag = speicher.get(freundschaft_id)
        if eintrag is None or any(eintrag.get(k) != v for k, v in (nur_wenn or {}).items()):
            return None
        eintrag.update(felder)
        return dict(eintrag)

    async def alle_von(nutzer_id, status):
        treffer = [dict(f) for f in speicher.values()
                   if nutzer_id in (f["anfragender_id"], f["angefragter_id"]) and f["status"] in status]
        return sorted(treffer, key=lambda f: f["angefragt_am"], reverse=True)

    async def loeschen(freundschaft_id, nur_wenn=None):
        eintrag = speicher.get(freundschaft_id)
        if eintrag is None or any(eintrag.get(k) != v for k, v in (nur_wenn or {}).items()):
            return False
        del speicher[freundschaft_id]
        return True

    async def nutzernamen(ids):
        return {i: NAMEN[i] for i in ids if i in NAMEN}

    for name, funktion in [("paar_finden", paar_finden), ("finden", finden), ("anlegen", anlegen),
                           ("aendern", aendern), ("alle_von", alle_von), ("loeschen", loeschen)]:
        monkeypatch.setattr(repository, name, funktion)
    monkeypatch.setattr(nutzer_repository, "nutzernamen", nutzernamen)
    with TestClient(app) as c:
        c.speicher = speicher
        yield c
    app.dependency_overrides.pop(aktueller_nutzer, None)


def als(nutzer_id):
    app.dependency_overrides[aktueller_nutzer] = lambda: nutzer_id


def senden(client, an):
    return client.post("/api/freunde/anfragen", json={"nutzer_id": an})


def uebersicht(client):
    antwort = client.get("/api/freunde")
    assert antwort.status_code == 200
    daten = antwort.json()
    return {teil: [e["person"]["nutzername"] for e in daten[teil]] for teil in ("freunde", "erhalten", "gesendet")}, daten


def test_anfrage_senden_und_annehmen(client):
    als(ANNA)
    antwort = senden(client, BEN)
    assert antwort.status_code == 201
    anfrage = antwort.json()
    assert anfrage["status"] == "angefragt" and anfrage["selbst_angefragt"] is True
    assert anfrage["person"] == {"id": BEN, "nutzername": "ben"}
    assert uebersicht(client)[0] == {"freunde": [], "erhalten": [], "gesendet": ["ben"]}

    als(BEN)
    namen, daten = uebersicht(client)
    assert namen == {"freunde": [], "erhalten": ["anna"], "gesendet": []}
    antwort = client.post(f"/api/freunde/anfragen/{daten['erhalten'][0]['id']}/annehmen")
    assert antwort.status_code == 200
    assert antwort.json()["status"] == "angenommen" and antwort.json()["beantwortet_am"]

    assert uebersicht(client)[0] == {"freunde": ["anna"], "erhalten": [], "gesendet": []}
    als(ANNA)
    assert uebersicht(client)[0] == {"freunde": ["ben"], "erhalten": [], "gesendet": []}


def test_ablehnen_und_neu_anfragen(client):
    als(ANNA)
    anfrage_id = senden(client, BEN).json()["id"]
    als(BEN)
    antwort = client.post(f"/api/freunde/anfragen/{anfrage_id}/ablehnen")
    assert antwort.status_code == 200 and antwort.json()["status"] == "abgelehnt"
    assert uebersicht(client)[0] == {"freunde": [], "erhalten": [], "gesendet": []}
    als(ANNA)
    assert uebersicht(client)[0] == {"freunde": [], "erhalten": [], "gesendet": []}

    # Nach einer Ablehnung darf neu angefragt werden, auch in der anderen Richtung; ein Datensatz je Paar
    als(BEN)
    antwort = senden(client, ANNA)
    assert antwort.status_code == 201 and antwort.json()["status"] == "angefragt"
    assert len(client.speicher) == 1
    eintrag = next(iter(client.speicher.values()))
    assert (eintrag["anfragender_id"], eintrag["angefragter_id"], eintrag["beantwortet_am"]) == (BEN, ANNA, None)


def test_gegenseitige_anfrage_ist_annahme(client):
    als(ANNA)
    senden(client, BEN)
    als(BEN)
    antwort = senden(client, ANNA)
    assert antwort.status_code == 201 and antwort.json()["status"] == "angenommen"
    assert len(client.speicher) == 1
    assert uebersicht(client)[0]["freunde"] == ["anna"]


@pytest.mark.parametrize("vorher, code", [("angefragt", 409), ("angenommen", 409), ("blockiert", 403)])
def test_doppelt_oder_blockiert(client, vorher, code):
    als(ANNA)
    anfrage_id = senden(client, BEN).json()["id"]
    client.speicher[anfrage_id]["status"] = vorher
    assert senden(client, BEN).status_code == code
    assert len(client.speicher) == 1


def test_nicht_an_sich_selbst_oder_unbekannte(client):
    als(ANNA)
    assert senden(client, ANNA).status_code == 422
    assert senden(client, str(ObjectId())).status_code == 404
    assert senden(client, "keine-id").status_code == 404
    assert client.speicher == {}


def test_nur_der_angefragte_darf_antworten(client):
    als(ANNA)
    anfrage_id = senden(client, BEN).json()["id"]
    for wer in (ANNA, CARL):  # der Anfragende selbst und ein Unbeteiligter
        als(wer)
        assert client.post(f"/api/freunde/anfragen/{anfrage_id}/annehmen").status_code == 404
        assert client.post(f"/api/freunde/anfragen/{anfrage_id}/ablehnen").status_code == 404
    assert client.speicher[anfrage_id]["status"] == "angefragt"
    als(BEN)
    assert client.post(f"/api/freunde/anfragen/{anfrage_id}/annehmen").status_code == 200
    # schon beantwortet: kein zweites Mal
    assert client.post(f"/api/freunde/anfragen/{anfrage_id}/ablehnen").status_code == 404
    assert client.post("/api/freunde/anfragen/unbekannt/annehmen").status_code == 404


def test_freunde_alphabetisch_und_geloeschte_fehlen(client):
    als(CARL)
    for wer in (BEN, ANNA):
        senden(client, wer)
    for f in list(client.speicher.values()):
        f.update(status="angenommen", beantwortet_am=datetime.now(timezone.utc))
    assert uebersicht(client)[0]["freunde"] == ["anna", "ben"]
    NAMEN.pop(BEN)  # Konto von Ben gelöscht
    try:
        assert uebersicht(client)[0]["freunde"] == ["anna"]
    finally:
        NAMEN[BEN] = "ben"


def test_ohne_anmeldung_401():
    with TestClient(app) as c:
        assert c.get("/api/freunde").status_code == 401
        assert c.post("/api/freunde/anfragen", json={"nutzer_id": ANNA}).status_code == 401


def test_gespeicherte_anfrage_passt_zur_pruefregel(client):
    """Was das Modul speichert, muss die Prüfregel `freundschaften` erfüllen (wie im echten MongoDB)."""
    from app.core.datenbank_struktur import COLLECTIONS
    from tests.test_datenbank_struktur import verstoesse

    als(ANNA)
    senden(client, BEN)
    eintrag = next(iter(client.speicher.values()))
    dokument = {k: v for k, v in eintrag.items() if k != "id"}
    dokument.update(anfragender_id=ObjectId(dokument["anfragender_id"]), angefragter_id=ObjectId(dokument["angefragter_id"]))
    assert verstoesse(dokument, COLLECTIONS["freundschaften"]["pruefregel"]["$jsonSchema"]) == []


# ---------- Kleiderschrank eines Freundes: nur geteilte Teile (privat = false) ----------

from app.core import bildspeicher  # noqa: E402
from app.module.kleidung import repository as kleidung_repository  # noqa: E402

JETZT = datetime(2026, 12, 22, tzinfo=timezone.utc)


def teil(besitzer, name, privat=False, status="im_schrank", **mehr):
    return {"id": str(ObjectId()), "nutzer_id": besitzer, "name": name, "kleidungsart": "pullover",
            "farbe": "rot", "material": "wolle", "saison": ["winter"], "status": status, "privat": privat,
            "favorit": True, "preis": 99.0, "kaufdatum": JETZT, "kategorie_ids": [str(ObjectId())],
            "bild_pfad": f"{besitzer}/{ObjectId()}.png", "erstellt_am": JETZT, **mehr}


@pytest.fixture
def schrank(client, monkeypatch):
    """Bens Schrank: geteilt, privat, verliehen, Wunschartikel, selbst geliehen, ohne privat-Feld."""
    teile = [
        teil(BEN, "Geteilter Pulli"),
        teil(BEN, "Privater Pulli", privat=True),
        teil(BEN, "Verliehener Pulli", status="verliehen"),
        teil(BEN, "Wunsch-Pulli", status="wunsch"),
        teil(BEN, "Geliehener Pulli", status="geliehen"),
        {k: v for k, v in teil(BEN, "Pulli ohne privat-Feld").items() if k != "privat"},
        teil(CARL, "Carls Pulli"),
    ]

    # Absichtlich OHNE Filter: Selbst wenn die Datenbank-Abfrage einmal zu viel liefert,
    # muss kleidung/service.py private und fremde Teile noch aussortieren.
    async def geteilte_des_nutzers(nutzer_id, status):
        return [dict(t) for t in teile if t["nutzer_id"] == nutzer_id]

    async def finden(teil_id, nutzer_id):
        return next((dict(t) for t in teile if t["id"] == teil_id and t["nutzer_id"] == nutzer_id), None)

    async def laden(schluessel):
        return b"\x89PNG-" + schluessel.encode()

    monkeypatch.setattr(kleidung_repository, "geteilte_des_nutzers", geteilte_des_nutzers)
    monkeypatch.setattr(kleidung_repository, "finden", finden)
    monkeypatch.setattr(bildspeicher, "laden", laden)
    return {t["name"]: t for t in teile}


def befreunden(client, a, b):
    als(a)
    anfrage_id = senden(client, b).json()["id"]
    als(b)
    assert client.post(f"/api/freunde/anfragen/{anfrage_id}/annehmen").status_code == 200


def test_freund_sieht_nur_geteilte_teile(client, schrank):
    befreunden(client, ANNA, BEN)
    als(ANNA)
    antwort = client.get(f"/api/freunde/{BEN}/kleidung")
    assert antwort.status_code == 200
    daten = antwort.json()
    assert daten["freund"] == {"id": BEN, "nutzername": "ben"} and daten["freunde_seit"]
    assert [(t["name"], t["verfuegbarkeit"]) for t in daten["teile"]] == [
        ("Geteilter Pulli", "verfuegbar"), ("Verliehener Pulli", "verliehen")]
    # Was dem Besitzer gehört, kommt nicht mit
    for t in daten["teile"]:
        assert not {"privat", "favorit", "preis", "kaufdatum", "kategorie_ids", "nutzer_id", "bild_pfad", "status"} & set(t)
        assert t["bild_url"].startswith(f"/api/freunde/{BEN}/kleidung/{t['id']}/bild?v=")


def test_bild_nur_fuer_geteilte_teile(client, schrank):
    befreunden(client, ANNA, BEN)
    als(ANNA)
    geteilt = schrank["Geteilter Pulli"]
    antwort = client.get(f"/api/freunde/{BEN}/kleidung/{geteilt['id']}/bild")
    assert antwort.status_code == 200 and antwort.headers["cache-control"] == "no-store"
    for name in ("Privater Pulli", "Wunsch-Pulli", "Geliehener Pulli", "Pulli ohne privat-Feld"):
        assert client.get(f"/api/freunde/{BEN}/kleidung/{schrank[name]['id']}/bild").status_code == 404, name
    # Carls Teil über Bens Adresse: gehört nicht Ben
    assert client.get(f"/api/freunde/{BEN}/kleidung/{schrank['Carls Pulli']['id']}/bild").status_code == 404


def test_teil_wird_privat_dann_sofort_weg(client, schrank):
    befreunden(client, ANNA, BEN)
    als(ANNA)
    geteilt = schrank["Geteilter Pulli"]
    geteilt["privat"] = True
    assert "Geteilter Pulli" not in [t["name"] for t in client.get(f"/api/freunde/{BEN}/kleidung").json()["teile"]]
    assert client.get(f"/api/freunde/{BEN}/kleidung/{geteilt['id']}/bild").status_code == 404


@pytest.mark.parametrize("stand", [None, "angefragt", "abgelehnt", "blockiert"])
def test_ohne_freundschaft_nichts_zu_sehen(client, schrank, stand):
    als(ANNA)
    if stand:
        anfrage_id = senden(client, BEN).json()["id"]
        client.speicher[anfrage_id]["status"] = stand
    geteilt = schrank["Geteilter Pulli"]
    assert client.get(f"/api/freunde/{BEN}/kleidung").status_code == 404
    assert client.get(f"/api/freunde/{BEN}/kleidung/{geteilt['id']}/bild").status_code == 404
    # Auch der eigene Schrank und unsinnige IDs gehen hier nicht
    assert client.get(f"/api/freunde/{ANNA}/kleidung").status_code == 404
    assert client.get("/api/freunde/keine-id/kleidung").status_code == 404


def test_unbeteiligter_sieht_nichts(client, schrank):
    befreunden(client, ANNA, BEN)
    als(CARL)
    assert client.get(f"/api/freunde/{BEN}/kleidung").status_code == 404


@pytest.mark.anyio
async def test_datenbank_abfrage_filtert_privat(monkeypatch):
    """Die Abfrage selbst verlangt privat = false und nur die erlaubten Status."""
    gesehen = {}

    class Zeiger:
        def sort(self, *a):
            return self

        def __aiter__(self):
            async def leer():
                return
                yield
            return leer()

    class Collection:
        def find(self, filter):
            gesehen["filter"] = filter
            return Zeiger()

    monkeypatch.setattr(kleidung_repository, "_collection", lambda: Collection())
    assert await kleidung_repository.geteilte_des_nutzers(BEN, ["im_schrank", "verliehen"]) == []
    assert gesehen["filter"] == {"nutzer_id": ObjectId(BEN), "privat": False, "status": {"$in": ["im_schrank", "verliehen"]}}


# ---------- Freund entfernen (22.12.2026, Wunsch Katha) ----------

@pytest.mark.parametrize("wer", ["anfragender", "angefragter"])
def test_freund_entfernen_beide_seiten(client, schrank, wer):
    befreunden(client, ANNA, BEN)
    ich, freund = (ANNA, BEN) if wer == "anfragender" else (BEN, ANNA)
    als(ich)
    assert client.delete(f"/api/freunde/{freund}").status_code == 204
    assert client.speicher == {}
    # Für beide ist die Freundschaft weg, und der Schrank ist sofort zu
    for nutzer, anderer in ((ANNA, BEN), (BEN, ANNA)):
        als(nutzer)
        assert uebersicht(client)[0] == {"freunde": [], "erhalten": [], "gesendet": []}
        assert client.get(f"/api/freunde/{anderer}/kleidung").status_code == 404
    als(ANNA)
    assert client.get(f"/api/freunde/{BEN}/kleidung/{schrank['Geteilter Pulli']['id']}/bild").status_code == 404
    # Nochmal entfernen geht nicht, neu anfragen schon
    assert client.delete(f"/api/freunde/{BEN}").status_code == 404
    assert senden(client, BEN).status_code == 201


@pytest.mark.parametrize("stand", [None, "angefragt", "abgelehnt", "blockiert"])
def test_entfernen_nur_bei_freunden(client, stand):
    als(ANNA)
    if stand:
        anfrage_id = senden(client, BEN).json()["id"]
        client.speicher[anfrage_id]["status"] = stand
    vorher = {k: dict(v) for k, v in client.speicher.items()}
    for ziel in (BEN, ANNA, CARL, "keine-id"):
        assert client.delete(f"/api/freunde/{ziel}").status_code == 404, ziel
    assert client.speicher == vorher  # nichts gelöscht, auch keine offene Anfrage


def test_unbeteiligter_kann_nicht_entfernen(client):
    befreunden(client, ANNA, BEN)
    als(CARL)
    assert client.delete(f"/api/freunde/{BEN}").status_code == 404
    assert client.delete(f"/api/freunde/{ANNA}").status_code == 404
    als(ANNA)
    assert uebersicht(client)[0]["freunde"] == ["ben"]
