"""Tests für die Nutzersuche (Seite „Freunde“, GET /api/nutzer/suche), ohne MongoDB."""

import re

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.sicherheit import TEST_NUTZER_ID
from app.main import app
from app.module.nutzer import repository

ANDERE = ["AnnaK", "anna.m", "Annabell", "Ben_92", "anja"]


@pytest.fixture
def client(monkeypatch, als_test_nutzer):
    """Die Datenbank-Abfrage wird nachgebaut: Anfang des Namens, Groß-/Kleinschreibung egal, ohne sich selbst."""
    nutzer = [{"id": TEST_NUTZER_ID, "nutzername": "ich_selbst"}]
    nutzer += [{"id": str(ObjectId()), "nutzername": n} for n in ANDERE]

    async def suchen(anfang, ohne_id, anzahl):
        treffer = [n for n in nutzer if n["id"] != ohne_id and n["nutzername"].lower().startswith(anfang.lower())]
        return sorted(treffer, key=lambda n: n["nutzername"].lower())[:anzahl]

    monkeypatch.setattr(repository, "suchen", suchen)
    with TestClient(app) as c:
        yield c


def namen(antwort):
    assert antwort.status_code == 200
    return [t["nutzername"] for t in antwort.json()]


def test_findet_nutzer_am_anfang_des_namens(client):
    assert namen(client.get("/api/nutzer/suche", params={"q": "ann"})) == ["anna.m", "Annabell", "AnnaK"]
    assert namen(client.get("/api/nutzer/suche", params={"q": " BEN "})) == ["Ben_92"]


def test_nur_id_und_nutzername(client):
    treffer = client.get("/api/nutzer/suche", params={"q": "an"}).json()
    assert treffer and all(set(t) == {"id", "nutzername"} for t in treffer)


def test_zu_kurz_oder_leer_gibt_nichts(client):
    assert namen(client.get("/api/nutzer/suche", params={"q": "a"})) == []
    assert namen(client.get("/api/nutzer/suche")) == []


def test_sich_selbst_findet_man_nicht(client):
    assert namen(client.get("/api/nutzer/suche", params={"q": "ich"})) == []


def test_ohne_anmeldung_401():
    with TestClient(app) as c:
        assert c.get("/api/nutzer/suche", params={"q": "ann"}).status_code == 401


@pytest.mark.anyio
async def test_suchwort_wird_nicht_als_muster_gelesen(monkeypatch):
    """„a.n“ darf nicht „ann“ finden: Sonderzeichen im Suchwort gelten wörtlich (re.escape)."""
    gesehen = {}

    class Cursor:
        def sort(self, *a):
            return self

        def limit(self, anzahl):
            gesehen["anzahl"] = anzahl
            return self

        def __aiter__(self):
            async def leer():
                return
                yield
            return leer()

    class Collection:
        def find(self, filter, projektion, collation=None):
            gesehen.update(filter=filter, projektion=projektion)
            return Cursor()

    monkeypatch.setattr(repository, "_collection", lambda: Collection())
    eigene = str(ObjectId())
    assert await repository.suchen("a.n", eigene, 10) == []
    muster = gesehen["filter"]["nutzername"]["$regex"]
    assert re.match(muster, "a.nton") and not re.match(muster, "anna")
    assert gesehen["filter"]["_id"] == {"$ne": ObjectId(eigene)}
    assert gesehen["projektion"] == {"nutzername": 1}  # keine E-Mail, kein Passwort-Hash
    assert gesehen["anzahl"] == 10
