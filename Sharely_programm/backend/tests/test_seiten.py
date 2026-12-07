"""Das Backend liefert die Seiten selbst aus (für Railway), aber nichts aus backend/ oder uploads/.

Worum es geht: Auf Railway gibt es nur einen Server. Das Backend beantwortet dort nicht nur
API-Anfragen (/api/…), sondern gibt auch die HTML-Seiten, CSS, JavaScript und das Logo heraus.
(Lokal mit start.py macht das der Seiten-Server auf Port 5173.) Diese Tests prüfen, dass
- die Seiten ankommen,
- Geheimes (z. B. die .env mit dem Datenbank-Passwort) niemals herausgegeben wird,
- die API dabei weiter funktioniert und
- Railway dieselben Pakete installiert wie wir lokal.

TestClient spielt einen Browser nach: Er schickt Anfragen direkt an die App, ohne dass ein
echter Server laufen muss. `antwort.status_code` ist der Statuscode (200 = ok, 404 = nicht
gefunden, 302/307 = Weiterleitung).
"""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_startadresse_fuehrt_zur_anmeldung():
    """Wer nur die Hauptadresse aufruft (z. B. https://sharely.up.railway.app/), soll zur
    Anmeldeseite weitergeleitet werden."""
    with TestClient(app) as client:
        # follow_redirects=False: der Weiterleitung NICHT folgen, wir wollen sie selbst ansehen
        antwort = client.get("/", follow_redirects=False)
    # 302/307 = „bitte woanders hingehen“
    assert antwort.status_code in (302, 307)
    # … und zwar zum Ordner der Seiten; dort liegt index.html = die Anmeldung
    assert antwort.headers["location"] == "/frontend/templates/"


def test_seiten_und_dateien_werden_ausgeliefert():
    """Anmeldeseite, Gestaltung (CSS), gemeinsames Skript und Logo müssen abrufbar sein."""
    with TestClient(app) as client:
        anmeldung = client.get("/frontend/templates/")
        stil = client.get("/frontend/static/css/stil.css")
        skript = client.get("/frontend/static/js/gemeinsam.js")
        logo = client.get("/assets/branding/sharely-logo.png")
    # Die Anmeldeseite kommt an und ist wirklich eine HTML-Seite
    assert anmeldung.status_code == 200 and "text/html" in anmeldung.headers["content-type"]
    # no-cache: Der Browser muss jedes Mal nachfragen, ob es etwas Neues gibt.
    # Sonst sieht man nach einem Update noch die alte Seite (siehe Wissensspeicher in BRAIN.md).
    assert anmeldung.headers["cache-control"] == "no-cache"
    assert stil.status_code == 200
    # In gemeinsam.js entscheidet diese Stelle, wohin API-Anfragen gehen:
    # lokal (Port 5173) an localhost:8000, auf Railway an dieselbe Adresse wie die Seite
    assert skript.status_code == 200 and 'location.port === "5173"' in skript.text
    assert logo.status_code == 200


def test_backend_und_uploads_bleiben_privat():
    """Sicherheit: Niemand darf über den Browser an den Code, die .env (Passwörter, Schlüssel)
    oder den uploads-Ordner kommen."""
    with TestClient(app) as client:
        # Direkte Versuche und „Ausbruch“-Tricks: „..“ heißt „einen Ordner nach oben“,
        # %2e%2e ist dasselbe, nur verschleiert. Damit versucht man, aus dem freigegebenen
        # Ordner (frontend/ bzw. assets/) in den geschützten Ordner backend/ zu kommen.
        for adresse in ("/backend/.env", "/backend/app/main.py", "/uploads/", "/frontend/../backend/.env",
                        "/frontend/%2e%2e/backend/.env", "/assets/../backend/.env"):
            antwort = client.get(adresse)
            # Jeder Versuch muss mit „nicht gefunden“ enden …
            assert antwort.status_code == 404, adresse
            # … und darf auf keinen Fall Inhalt der .env verraten (dort steht MONGODB_…)
            assert "MONGODB" not in antwort.text, adresse


def test_api_bleibt_vorrang():
    """Weil jetzt auch Dateien ausgeliefert werden, könnte die API aus Versehen „verdeckt“
    werden. Prüft, dass /api/… weiter vom Backend beantwortet wird."""
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}


def _pakete(datei: Path) -> set[str]:
    """Hilfsfunktion (kein Test, deshalb ohne test_ vorne): liest eine requirements.txt und
    gibt die Paketzeilen als Menge zurück. Leere Zeilen und Kommentare (#) werden übersprungen.
    Ab der Zeile „# Tests“ hört sie auf, weil danach nur Pakete für die Tests stehen
    (z. B. pytest), die der Server nicht braucht."""
    zeilen = datei.read_text(encoding="utf-8").splitlines()
    pakete = set()  # Menge: Reihenfolge egal, jedes Paket nur einmal
    for zeile in zeilen:
        zeile = zeile.strip()  # Leerzeichen am Anfang/Ende weg
        if zeile.startswith("# Tests"):
            break  # ab hier nur Test-Pakete, die Railway nicht braucht
        if zeile and not zeile.startswith("#"):
            pakete.add(zeile)
    return pakete


def test_railway_pakete_wie_im_backend():
    """Sharely_programm/requirements.txt (für Railway) muss dieselben Pakete nennen wie
    backend/requirements.txt, sonst fehlt auf dem Server etwas.

    Warum zwei Dateien? Railway liest nur die Datei in Sharely_programm/, wir lokal die in
    backend/. Wer ein neues Paket nur in eine einträgt, merkt es hier statt erst beim
    Absturz auf Railway (so ist der erste Build am 17.11.2026 gescheitert)."""
    # Ordner backend/ herausfinden: diese Datei liegt in backend/tests/, also eine Ebene höher
    backend = Path(__file__).resolve().parents[1]
    # backend.parent = Sharely_programm/; beide Listen müssen gleich sein
    assert _pakete(backend.parent / "requirements.txt") == _pakete(backend / "requirements.txt")
