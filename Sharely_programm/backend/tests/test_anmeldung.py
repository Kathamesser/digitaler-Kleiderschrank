"""Tests für Registrierung, Login, Logout und Passwort zurücksetzen (User Story 6 und 7,
ERM-Entscheidung 13, Issues #7 und #17).

Nutzer, Sitzungen und Reset-Links liegen in einem Speicher im Arbeitsspeicher. So laufen die
Tests ohne MongoDB; Mails werden nicht verschickt, sondern in client.mails gesammelt.
"""

from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError

from email_validator import EmailUndeliverableError

from app.core import mail, sicherheit
from app.main import app
from app.module.nutzer import repository, service

PASSWORT = "geheim!123"
NEU = {"email": "Lena@Beispiel.de", "nutzername": "lena.k", "passwort": PASSWORT}


class SitzungenSpeicher:
    """Ersatz für die Collection `sitzungen`, kann genau die Abfragen aus sicherheit.py."""

    def __init__(self):
        self.eintraege: list[dict] = []

    async def insert_one(self, dok):
        self.eintraege.append(dok)

    async def find_one(self, filter):
        for e in self.eintraege:
            if e["token_hash"] == filter["token_hash"] and e["laeuft_ab_am"] > filter["laeuft_ab_am"]["$gt"]:
                return e
        return None

    async def delete_one(self, filter):
        self.eintraege = [e for e in self.eintraege if e["token_hash"] != filter["token_hash"]]

    async def delete_many(self, filter):
        self.eintraege = [e for e in self.eintraege if e["nutzer_id"] != filter["nutzer_id"]]


@pytest.fixture
def client(monkeypatch):
    nutzer: dict[str, dict] = {}
    sitzungen = SitzungenSpeicher()

    async def finden(nutzer_id):
        return nutzer.get(nutzer_id)

    async def finden_per_nutzername(name):
        return next((n for n in nutzer.values() if n["nutzername"].lower() == name.lower()), None)

    async def finden_per_email(email):
        return next((n for n in nutzer.values() if n["email"] == email), None)

    async def anlegen(daten):
        if any(n["email"] == daten["email"] for n in nutzer.values()):
            raise DuplicateKeyError("email")
        nutzer_id = str(ObjectId())
        nutzer[nutzer_id] = {**daten, "_id": ObjectId(nutzer_id)}
        return nutzer_id

    # Ersatz für die Collection passwort_resets (gleiche Regeln wie repository.py)
    resets: list[dict] = []
    mails: list[mail.Nachricht] = []

    async def passwort_setzen(nutzer_id, passwort_hash, geaendert_am):
        nutzer[nutzer_id]["passwort_hash"] = passwort_hash

    async def reset_kuerzlich(nutzer_id, seit):
        return any(r["nutzer_id"] == nutzer_id and r["erstellt_am"] > seit for r in resets)

    async def resets_verwerfen(nutzer_id):
        resets[:] = [r for r in resets if not (r["nutzer_id"] == nutzer_id and r["eingeloest_am"] is None)]

    async def reset_anlegen(daten):
        resets.append(daten)

    async def reset_einloesen(token_hash, jetzt):
        for r in resets:
            if r["token_hash"] == token_hash and r["eingeloest_am"] is None and r["laeuft_ab_am"] > jetzt:
                r["eingeloest_am"] = jetzt
                return r
        return None

    async def senden(nachricht):
        mails.append(nachricht)
        return True

    for name, ersatz in [("finden", finden), ("finden_per_nutzername", finden_per_nutzername),
                         ("finden_per_email", finden_per_email), ("anlegen", anlegen),
                         ("passwort_setzen", passwort_setzen), ("reset_kuerzlich", reset_kuerzlich),
                         ("resets_verwerfen", resets_verwerfen), ("reset_anlegen", reset_anlegen),
                         ("reset_einloesen", reset_einloesen)]:
        monkeypatch.setattr(repository, name, ersatz)
    monkeypatch.setattr(sicherheit, "get_db", lambda: {"sitzungen": sitzungen})
    monkeypatch.setattr(mail, "senden", senden)
    with TestClient(app) as c:
        c.nutzer, c.sitzungen, c.resets, c.mails = nutzer, sitzungen, resets, mails
        yield c


def registrieren(client, **felder):
    return client.post("/api/nutzer/registrieren", json={**NEU, **felder})


def test_ohne_anmeldung_kein_zugriff(client):
    antwort = client.get("/api/nutzer/ich")
    assert antwort.status_code == 401
    assert antwort.json()["detail"] == "Bitte melde dich an."
    assert client.get("/api/kleidung").status_code == 401


def test_registrieren_meldet_gleich_an(client):
    antwort = registrieren(client)
    assert antwort.status_code == 201
    profil = antwort.json()
    assert profil["nutzername"] == "lena.k"
    assert profil["email"] == "lena@beispiel.de"  # kleingeschrieben gespeichert
    assert profil["mitglied_seit"] is not None
    assert client.get("/api/nutzer/ich").json()["id"] == profil["id"]


def test_passwort_nur_als_argon2_hash(client):
    registrieren(client)
    gespeichert = next(iter(client.nutzer.values()))
    assert gespeichert["passwort_hash"].startswith("$argon2id$")
    assert PASSWORT not in str(gespeichert)


def test_cookie_ist_httponly_und_token_nur_als_hash(client):
    antwort = registrieren(client)
    cookie = antwort.headers["set-cookie"]
    assert cookie.startswith("sharely_sitzung=")
    assert "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    # kein Ablaufdatum: endet, wenn der Browser geschlossen wird
    assert "max-age" not in cookie.lower() and "expires" not in cookie.lower()
    token = client.cookies["sharely_sitzung"]
    assert len(client.sitzungen.eintraege) == 1
    assert token not in str(client.sitzungen.eintraege)


@pytest.mark.parametrize("felder, text", [
    ({"email": "keine-adresse"}, "E-Mail"),
    ({"nutzername": "ab"}, "Nutzername"),
    ({"nutzername": "mit leerzeichen"}, "Nutzername"),
    ({"passwort": "kurz!"}, "8 Zeichen"),
    ({"passwort": "ohnesonderzeichen1"}, "Sonderzeichen"),
])
def test_registrieren_prueft_eingaben(client, felder, text):
    antwort = registrieren(client, **felder)
    assert antwort.status_code == 422
    assert text in antwort.json()["detail"]
    assert client.nutzer == {}


def test_email_und_nutzername_nur_einmal(client):
    registrieren(client)
    client.cookies.clear()
    doppelt = registrieren(client, email="LENA@beispiel.de", nutzername="anders")
    assert doppelt.status_code == 409 and "E-Mail" in doppelt.json()["detail"]
    doppelt = registrieren(client, email="neu@beispiel.de", nutzername="Lena.K")
    assert doppelt.status_code == 409 and "Nutzername" in doppelt.json()["detail"]
    assert len(client.nutzer) == 1


def test_anmelden_und_abmelden(client):
    registrieren(client)
    client.post("/api/nutzer/abmelden")
    assert client.get("/api/nutzer/ich").status_code == 401

    antwort = client.post("/api/nutzer/anmelden", json={"nutzername": "LENA.K", "passwort": PASSWORT})
    assert antwort.status_code == 200
    assert antwort.json()["nutzername"] == "lena.k"
    assert client.get("/api/nutzer/ich").status_code == 200

    assert client.post("/api/nutzer/abmelden").status_code == 204
    assert client.sitzungen.eintraege == []  # Sitzung ist in der Datenbank gelöscht
    assert client.get("/api/nutzer/ich").status_code == 401


def test_abmelden_ohne_sitzung_klappt(client):
    assert client.post("/api/nutzer/abmelden").status_code == 204


@pytest.mark.parametrize("nutzername, passwort", [("lena.k", "falsch!123"), ("gibtsnicht", PASSWORT)])
def test_falsche_anmeldung_gleiche_meldung(client, nutzername, passwort):
    registrieren(client)
    client.cookies.clear()
    antwort = client.post("/api/nutzer/anmelden", json={"nutzername": nutzername, "passwort": passwort})
    assert antwort.status_code == 401
    assert antwort.json()["detail"] == "Nutzername oder Passwort ist falsch."
    assert "sharely_sitzung" not in client.cookies


def test_test_nutzer_kann_sich_nicht_anmelden(client):
    """Der Platzhalter-Test-Nutzer aus dem Einrichtungsskript hat keinen echten Hash."""
    client.nutzer[sicherheit.TEST_NUTZER_ID] = {
        "_id": ObjectId(sicherheit.TEST_NUTZER_ID), "nutzername": "testnutzer_platzhalter",
        "email": "test-nutzer@sharely.invalid", "passwort_hash": "!kein-login-platzhalter",
    }
    antwort = client.post("/api/nutzer/anmelden", json={"nutzername": "testnutzer_platzhalter", "passwort": "!kein-login-platzhalter"})
    assert antwort.status_code == 401


def test_abgelaufene_sitzung_gilt_nicht(client):
    registrieren(client)
    client.sitzungen.eintraege[0]["laeuft_ab_am"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert client.get("/api/nutzer/ich").status_code == 401


# ---------- E-Mail beim Registrieren prüfen (Issue #17) ----------

@pytest.mark.parametrize("email", ["lena@@beispiel.de", "lena@beispiel", "lena beispiel@beispiel.de", "lena@sharely.test"])
def test_registrieren_lehnt_falsche_schreibweise_ab(client, email):
    antwort = registrieren(client, email=email)
    assert antwort.status_code == 422
    assert antwort.json()["detail"] == "Bitte eine gültige E-Mail-Adresse eingeben."
    assert client.nutzer == {}


def test_registrieren_lehnt_domain_ohne_mailserver_ab(client, monkeypatch):
    """Gibt es die Domain nicht (z. B. Tippfehler „gmial.con“), antwortet validate_email mit
    EmailUndeliverableError. Hier eine Attrappe statt einer echten Nachfrage im DNS."""
    aufrufe = []

    def validate_email_attrappe(email, **optionen):
        aufrufe.append(optionen)
        raise EmailUndeliverableError("The domain name gmial.con does not exist.")

    monkeypatch.setattr(service, "validate_email", validate_email_attrappe)
    monkeypatch.setattr(service.get_settings(), "email_domain_pruefen", True)
    antwort = registrieren(client, email="lena@gmial.con")
    assert antwort.status_code == 422
    assert "keine Mails" in antwort.json()["detail"]
    assert aufrufe[0]["check_deliverability"] is True  # die Domain wird wirklich gefragt
    assert client.nutzer == {}


def test_bestehende_test_konten_brauchen_keine_echte_mail(client):
    """Maxmustermann und Lisamusterfrau gibt es schon (ausgedachte Adressen). Die E-Mail-Prüfung
    gilt nur beim Registrieren, Anmelden geht weiter nur mit Nutzername und Passwort."""
    nutzer_id = str(ObjectId())
    client.nutzer[nutzer_id] = {
        "_id": ObjectId(nutzer_id), "nutzername": "Maxmustermann", "email": "max@mustermann.invalid",
        "passwort_hash": sicherheit.passwort_hashen(PASSWORT),
    }
    antwort = client.post("/api/nutzer/anmelden", json={"nutzername": "Maxmustermann", "passwort": PASSWORT})
    assert antwort.status_code == 200


# ---------- Passwort zurücksetzen (Issue #7) ----------

NEUES_PASSWORT = "neu-und-sicher!7"


def link_anfordern(client, email="lena@beispiel.de"):
    return client.post("/api/nutzer/passwort-vergessen", json={"email": email})


def token_aus_mail(nachricht: mail.Nachricht) -> str:
    """Das Token steht in der Mail im Link hinter „?token=“."""
    link = next(z for z in nachricht.text.splitlines() if "?token=" in z)
    return link.split("?token=")[1]


def zuruecksetzen(client, token, passwort=NEUES_PASSWORT):
    return client.post("/api/nutzer/passwort-zuruecksetzen", json={"token": token, "passwort": passwort})


def test_passwort_zuruecksetzen_ganzer_ablauf(client):
    registrieren(client)  # dabei angemeldet: eine Sitzung
    antwort = link_anfordern(client, email=" LENA@beispiel.de ")
    assert antwort.status_code == 202
    assert len(client.mails) == 1
    nachricht = client.mails[0]
    assert nachricht.an == "lena@beispiel.de"
    assert "/frontend/templates/passwort-neu.html?token=" in nachricht.text
    token = token_aus_mail(nachricht)
    assert token not in str(client.resets)  # in der Datenbank nur der Hash

    assert zuruecksetzen(client, token).status_code == 204
    assert client.sitzungen.eintraege == []  # überall abgemeldet
    assert client.get("/api/nutzer/ich").status_code == 401
    alt = client.post("/api/nutzer/anmelden", json={"nutzername": "lena.k", "passwort": PASSWORT})
    assert alt.status_code == 401
    neu = client.post("/api/nutzer/anmelden", json={"nutzername": "lena.k", "passwort": NEUES_PASSWORT})
    assert neu.status_code == 200


def test_gleiche_antwort_ob_konto_existiert_oder_nicht(client):
    registrieren(client)
    mit_konto = link_anfordern(client)
    ohne_konto = link_anfordern(client, email="niemand@beispiel.de")
    assert mit_konto.status_code == ohne_konto.status_code == 202
    assert mit_konto.json() == ohne_konto.json()
    assert len(client.mails) == 1  # nur an das echte Konto


def test_link_nur_einmal_gueltig(client):
    registrieren(client)
    link_anfordern(client)
    token = token_aus_mail(client.mails[0])
    assert zuruecksetzen(client, token).status_code == 204
    zweites_mal = zuruecksetzen(client, token, passwort="noch-eins!99")
    assert zweites_mal.status_code == 400
    assert "ungültig" in zweites_mal.json()["detail"]


def test_abgelaufener_link_gilt_nicht(client):
    registrieren(client)
    link_anfordern(client)
    client.resets[0]["laeuft_ab_am"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert zuruecksetzen(client, token_aus_mail(client.mails[0])).status_code == 400


def test_unbekannter_link_gilt_nicht(client):
    assert zuruecksetzen(client, "ausgedacht").status_code == 400


def test_schwaches_passwort_verbraucht_den_link_nicht(client):
    registrieren(client)
    link_anfordern(client)
    token = token_aus_mail(client.mails[0])
    schwach = zuruecksetzen(client, token, passwort="kurz")
    assert schwach.status_code == 422 and "8 Zeichen" in schwach.json()["detail"]
    assert zuruecksetzen(client, token).status_code == 204  # Link gilt noch


def test_hoechstens_ein_link_pro_minute_und_nur_der_neueste_gilt(client):
    registrieren(client)
    link_anfordern(client)
    link_anfordern(client)  # gleich nochmal: keine zweite Mail
    assert len(client.mails) == 1
    alter_token = token_aus_mail(client.mails[0])
    # eine Minute später erneut angefordert: neue Mail, der alte Link gilt nicht mehr
    client.resets[0]["erstellt_am"] -= timedelta(minutes=2)
    link_anfordern(client)
    assert len(client.mails) == 2
    assert zuruecksetzen(client, alter_token).status_code == 400
    assert zuruecksetzen(client, token_aus_mail(client.mails[1])).status_code == 204


def test_link_nutzt_feste_adresse_statt_anfrage(client, monkeypatch):
    """Die Adresse im Link kommt aus OEFFENTLICHE_URL, nicht aus der Anfrage (Host-Header)."""
    monkeypatch.setattr(service.get_settings(), "oeffentliche_url", "https://sharely.up.railway.app/")
    registrieren(client)
    client.post("/api/nutzer/passwort-vergessen", json={"email": "lena@beispiel.de"},
                headers={"Host": "boese.example"})
    assert "https://sharely.up.railway.app/frontend/templates/passwort-neu.html?token=" in client.mails[0].text
