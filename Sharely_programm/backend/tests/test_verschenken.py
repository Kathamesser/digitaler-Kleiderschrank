"""Tests für Verschenken (Modul verleihen, ERM Entscheidung 4, Regeln 5 und 6; Katha 22.12.2026), ohne MongoDB.

Leihvorgänge, Freundschaften, Kleidungsstücke, Outfits und der Bildspeicher werden durch kleine
Speicher im Arbeitsspeicher ersetzt. Anna und Ben sind befreundet, Carl ist mit niemandem befreundet.
Wer gerade angemeldet ist, stellt `als(...)` um.
"""

from datetime import datetime, timezone

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from app.core import bildspeicher
from app.core.sicherheit import aktueller_nutzer
from app.main import app
from app.module.freunde import repository as freunde_repository
from app.module.kleidung import repository as kleidung_repository
from app.module.kleidung import service as kleidung_service
from app.module.nutzer import repository as nutzer_repository
from app.module.outfits import repository as outfits_repository
from app.module.verleihen import repository

ANNA, BEN, CARL = (str(ObjectId()) for _ in range(3))
NAMEN = {ANNA: "anna", BEN: "ben", CARL: "carl"}


def als(nutzer_id):
    app.dependency_overrides[aktueller_nutzer] = lambda: nutzer_id


@pytest.fixture
def welt(monkeypatch):
    vorgaenge: dict[str, dict] = {}
    teile: dict[str, dict] = {}
    bilder: dict[str, bytes] = {}
    freunde = {frozenset((ANNA, BEN))}
    aus_outfits: list[tuple] = []
    belegt_extra: dict[str, int] = {}

    def passt(eintrag, bedingungen):
        return all(eintrag.get(k) == v for k, v in (bedingungen or {}).items())

    # --- Leihvorgänge
    async def anlegen(daten):
        e = {**daten, "id": str(ObjectId())}
        vorgaenge[e["id"]] = e
        return dict(e)

    async def finden(i):
        return dict(vorgaenge[i]) if i in vorgaenge else None

    async def offen_zum_teil(k):
        return next((dict(v) for v in vorgaenge.values() if v["kleidungsstueck_id"] == k and v["status"] in ("angefragt", "aktiv")), None)

    async def offene_von(n):
        return [dict(v) for v in vorgaenge.values() if n in (v["besitzer_id"], v["empfaenger_id"]) and v["status"] == "angefragt"]

    async def aendern(i, felder, nur_wenn=None):
        if i not in vorgaenge or not passt(vorgaenge[i], nur_wenn):
            return None
        vorgaenge[i].update(felder)
        return dict(vorgaenge[i])

    async def loeschen(i, nur_wenn=None):
        if i not in vorgaenge or not passt(vorgaenge[i], nur_wenn):
            return False
        del vorgaenge[i]
        return True

    for name, f in [("anlegen", anlegen), ("finden", finden), ("offen_zum_teil", offen_zum_teil),
                    ("offene_von", offene_von), ("aendern", aendern), ("loeschen", loeschen)]:
        monkeypatch.setattr(repository, name, f)

    # --- Freunde und Namen
    async def alle_von(n, status):
        return [{"anfragender_id": n, "angefragter_id": next(iter(p - {n})), "status": "angenommen"} for p in freunde if n in p]

    async def nutzernamen(ids):
        return {i: NAMEN[i] for i in ids if i in NAMEN}

    monkeypatch.setattr(freunde_repository, "alle_von", alle_von)
    monkeypatch.setattr(nutzer_repository, "nutzernamen", nutzernamen)

    # --- Kleidung
    async def nach_ids(ids):
        return [dict(teile[i]) for i in ids if i in teile]

    async def k_finden(i, n):
        return dict(teile[i]) if i in teile and teile[i]["nutzer_id"] == n else None

    async def uebergeben(i, von, an, felder, nur_wenn):
        t = teile.get(i)
        if t is None or t["nutzer_id"] != von or not passt(t, nur_wenn):
            return None
        t.update(felder, nutzer_id=an)
        t.pop("position", None)
        return dict(t)

    monkeypatch.setattr(kleidung_repository, "nach_ids", nach_ids)
    monkeypatch.setattr(kleidung_repository, "finden", k_finden)
    monkeypatch.setattr(kleidung_repository, "uebergeben", uebergeben)

    # --- Bildspeicher und Outfits
    async def laden(s):
        if s not in bilder:
            raise bildspeicher.BildFehlt()
        return bilder[s]

    async def speichern(s, d):
        bilder[s] = d

    async def b_loeschen(s):
        bilder.pop(s, None)

    async def belegt(n):
        return sum(len(d) for s, d in bilder.items() if s.startswith(f"{n}/")) + belegt_extra.get(n, 0)

    async def teil_entfernen(k, nur=None):
        aus_outfits.append((k, nur))

    monkeypatch.setattr(bildspeicher, "laden", laden)
    monkeypatch.setattr(bildspeicher, "speichern", speichern)
    monkeypatch.setattr(bildspeicher, "loeschen", b_loeschen)
    monkeypatch.setattr(bildspeicher, "belegt", belegt)
    monkeypatch.setattr(outfits_repository, "teil_entfernen", teil_entfernen)

    def teil(besitzer, name="Pulli", **mehr):
        i = str(ObjectId())
        pfad = f"{besitzer}/{i}.jpg"
        bilder[pfad] = b"bild-" + name.encode()
        teile[i] = {"id": i, "nutzer_id": besitzer, "name": name, "kleidungsart": "pullover", "status": "im_schrank",
                    "privat": False, "favorit": True, "bild_pfad": pfad, "kategorie_ids": [str(ObjectId())],
                    "preis": 49.9, "kaufdatum": datetime(2025, 3, 1, tzinfo=timezone.utc), "position": 3,
                    "erstellt_am": datetime(2025, 3, 1, tzinfo=timezone.utc), **mehr}
        return i

    with TestClient(app) as c:
        c.vorgaenge, c.teile, c.bilder, c.freunde, c.aus_outfits, c.belegt_extra, c.teil = (
            vorgaenge, teile, bilder, freunde, aus_outfits, belegt_extra, teil)
        yield c
    app.dependency_overrides.pop(aktueller_nutzer, None)


def schenken(c, teil_id, an=None, **mehr):
    return c.post("/api/verleihen/anfragen", json={"kleidungsstueck_id": teil_id, "empfaenger_id": an, **mehr})


def offen(c):
    d = c.get("/api/verleihen/anfragen").json()
    return [a["teil"]["id"] for a in d["erhalten"]], [a["teil"]["id"] for a in d["gesendet"]]


def test_verschenken_angebot_annehmen(welt):
    """Anna schenkt Ben ihren Pulli, Ben nimmt an: Der Pulli gehört Ben (Besitzwechsel, kein Archiv)."""
    p = welt.teil(ANNA)
    alter_pfad = welt.teile[p]["bild_pfad"]
    als(ANNA)
    antwort = schenken(welt, p, BEN, notiz="Steht dir besser")
    assert antwort.status_code == 201
    a = antwort.json()
    assert (a["angefragt_von"], a["selbst_angefragt"], a["empfaenger"]["nutzername"], a["notiz"]) == ("besitzer", True, "ben", "Steht dir besser")
    assert a["teil"]["bild_url"].startswith(f"/api/kleidung/{p}/bild")
    assert offen(welt) == ([], [p])
    als(BEN)
    assert offen(welt) == ([p], [])
    erhalten = welt.get("/api/verleihen/anfragen").json()["erhalten"][0]
    assert erhalten["teil"]["bild_url"].startswith(f"/api/freunde/{ANNA}/kleidung/{p}/bild")  # Ben sieht es über die Freundes-Adresse
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code == 200

    t = welt.teile[p]
    heute = datetime.now(timezone.utc).date()
    assert t["nutzer_id"] == BEN and t["status"] == "im_schrank"
    assert t["preis"] is None and t["kaufdatum"].date() == heute  # Entscheidung Katha
    assert t["kategorie_ids"] == [] and t["favorit"] is False and "position" not in t
    assert t["bild_pfad"].startswith(f"{BEN}/") and alter_pfad not in welt.bilder and welt.bilder[t["bild_pfad"]] == b"bild-Pulli"
    assert welt.aus_outfits == [(p, ANNA)]  # nur aus Annas Outfits
    assert welt.vorgaenge[a["id"]]["status"] == "abgeschlossen" and welt.vorgaenge[a["id"]]["abgeschlossen_am"]
    assert offen(welt) == ([], [])


def test_geschenkt_bekommen_anfragen(welt):
    """Ben wünscht sich Annas Pulli, Anna nimmt an."""
    p = welt.teil(ANNA)
    als(BEN)
    a = schenken(welt, p).json()
    assert (a["angefragt_von"], a["selbst_angefragt"]) == ("empfaenger", True)
    # Ben kann seine eigene Anfrage nicht selbst annehmen
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code == 404
    als(ANNA)
    assert offen(welt) == ([p], [])
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code == 200
    assert welt.teile[p]["nutzer_id"] == BEN


def test_ablehnen_und_neu_anfragen(welt):
    p = welt.teil(ANNA)
    als(BEN)
    a = schenken(welt, p).json()
    als(ANNA)
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/ablehnen").status_code == 204
    assert welt.vorgaenge[a["id"]]["status"] == "abgelehnt" and welt.teile[p]["nutzer_id"] == ANNA
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code == 404  # schon beantwortet
    als(BEN)
    assert schenken(welt, p).status_code == 201  # danach darf neu angefragt werden


def test_zurueckziehen_nur_wer_gefragt_hat(welt):
    p = welt.teil(ANNA)
    als(ANNA)
    a = schenken(welt, p, BEN).json()
    als(BEN)
    assert welt.delete(f"/api/verleihen/anfragen/{a['id']}").status_code == 404
    als(CARL)
    assert welt.delete(f"/api/verleihen/anfragen/{a['id']}").status_code == 404
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/ablehnen").status_code == 404
    als(ANNA)
    assert welt.delete(f"/api/verleihen/anfragen/{a['id']}").status_code == 204
    assert welt.vorgaenge == {}


@pytest.mark.parametrize("mehr, code", [
    ({"privat": True}, 422), ({"status": "wunsch"}, 422), ({"status": "verliehen"}, 422), ({"status": "geliehen"}, 422)])
def test_nicht_verschenkbare_teile(welt, mehr, code):
    """ERM Regeln 5 und 6: keine privaten Teile, keine Wunschartikel, nichts Geliehenes oder Verliehenes."""
    p = welt.teil(ANNA, **mehr)
    als(ANNA)
    assert schenken(welt, p, BEN).status_code == code
    assert welt.vorgaenge == {}


def test_nur_zwischen_freunden(welt):
    p = welt.teil(ANNA)
    c = welt.teil(CARL)
    als(ANNA)
    assert schenken(welt, p, CARL).status_code == 403    # Carl ist kein Freund
    assert schenken(welt, p, ANNA).status_code == 403    # nicht an sich selbst
    assert schenken(welt, p).status_code == 403          # ohne Empfänger
    assert schenken(welt, c).status_code == 404          # Carls Teil: kein Freund, wie „gibt es nicht“
    als(BEN)
    assert schenken(welt, p, CARL).status_code == 404    # Annas Teil an Carl verschenken: geht Ben nichts an
    assert schenken(welt, str(ObjectId())).status_code == 404
    assert schenken(welt, "keine-id").status_code == 422
    assert welt.vorgaenge == {}


def test_privates_teil_eines_freundes_nicht_wuenschbar(welt):
    p = welt.teil(ANNA, privat=True)
    als(BEN)
    assert schenken(welt, p).status_code == 404  # privat sieht Ben nicht, also „gibt es nicht“


def test_hoechstens_eine_offene_anfrage_und_kein_leihen(welt):
    p = welt.teil(ANNA)
    als(ANNA)
    assert schenken(welt, p, BEN).status_code == 201
    als(BEN)
    assert schenken(welt, p).status_code == 409
    assert schenken(welt, welt.teil(ANNA), typ="leihen").status_code == 422


@pytest.mark.parametrize("was", ["privat", "freundschaft_endet", "geloescht"])
def test_beim_annehmen_wird_neu_geprueft(welt, was):
    p = welt.teil(ANNA)
    als(ANNA)
    a = schenken(welt, p, BEN).json()
    if was == "privat":
        welt.teile[p]["privat"] = True
    elif was == "freundschaft_endet":
        welt.freunde.clear()
    else:
        del welt.teile[p]
    als(BEN)
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code in (404, 409)
    if was != "geloescht":
        assert welt.teile[p]["nutzer_id"] == ANNA
        assert welt.vorgaenge[a["id"]]["status"] == "angefragt"  # nichts halb passiert
    # Solche Anfragen tauchen in der Übersicht nicht mehr auf
    if was != "privat":
        assert offen(welt) == ([], [])


def test_speicher_des_empfaengers_voll(welt):
    p = welt.teil(ANNA)
    als(ANNA)
    a = schenken(welt, p, BEN).json()
    welt.belegt_extra[BEN] = 10 * 1024 ** 4  # weit über jeder Grenze
    als(BEN)
    assert welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen").status_code == 413
    assert welt.teile[p]["nutzer_id"] == ANNA and welt.vorgaenge[a["id"]]["status"] == "angefragt"
    assert not any(s.startswith(f"{BEN}/") for s in welt.bilder)


def test_ohne_anmeldung_401():
    with TestClient(app) as c:
        assert c.get("/api/verleihen/anfragen").status_code == 401


def test_gespeicherter_vorgang_passt_zur_pruefregel(welt):
    """Was das Modul speichert, muss die Prüfregel `leihvorgaenge` erfüllen (vorher und nach dem Annehmen)."""
    from app.core.datenbank_struktur import COLLECTIONS
    from tests.test_datenbank_struktur import verstoesse

    regel = COLLECTIONS["leihvorgaenge"]["pruefregel"]["$jsonSchema"]

    def dokument():
        e = next(iter(welt.vorgaenge.values()))
        d = {k: v for k, v in e.items() if k != "id"}
        return {**d, **{f: ObjectId(d[f]) for f in ("kleidungsstueck_id", "besitzer_id", "empfaenger_id")}}

    p = welt.teil(ANNA)
    als(ANNA)
    a = schenken(welt, p, BEN, notiz="Für dich").json()
    assert verstoesse(dokument(), regel) == []
    als(BEN)
    welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen")
    assert verstoesse(dokument(), regel) == []


def test_verschenktes_teil_passt_zur_pruefregel(welt):
    """Das Teil nach dem Besitzwechsel erfüllt die Prüfregel `kleidungsstuecke`."""
    from app.core.datenbank_struktur import COLLECTIONS
    from tests.test_datenbank_struktur import verstoesse

    p = welt.teil(ANNA, saison=[], material=None, farbe=None)
    als(ANNA)
    a = schenken(welt, p, BEN).json()
    als(BEN)
    welt.post(f"/api/verleihen/anfragen/{a['id']}/annehmen")
    t = {k: v for k, v in welt.teile[p].items() if k != "id"}
    t.update(nutzer_id=ObjectId(t["nutzer_id"]), kategorie_ids=[ObjectId(k) for k in t["kategorie_ids"]])
    assert verstoesse(t, COLLECTIONS["kleidungsstuecke"]["pruefregel"]["$jsonSchema"]) == []
