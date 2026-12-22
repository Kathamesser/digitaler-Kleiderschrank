// Oberfläche des Avatar-Konfigurators (Seite templates/avatar-konfigurator.html):
// Schieberegler bauen, Werte auf den Avatar übertragen, Maße in cm anzeigen und eingeben, Entwurf merken.
//
// So hängt alles zusammen:
//   regler.js       = welche Regler es gibt und wie aus Reglerwerten Verformungen werden
//   avatar.js       = die 3D-Figur selbst (zeichnen, verformen, in cm messen)
//   konfigurator.js = diese Datei: baut die Regler auf der Seite und verbindet sie mit der Figur.
// Ablauf: Regler bewegen → zustand ändern → aktualisieren() → Figur verformen → Maße neu messen → anzeigen.

import { AvatarAnsicht, MESSPUNKTE_URL } from "./avatar.js";
import { bildLesen, sockeAusschneiden, SockenFehler } from "./socken-foto.js";
import {
  GRUPPEN, REGLER, GESAMTUMFANG, FIGURTYPEN, FUER_BEIDE, REGLER_VERSION, morphWerte,
  GESCHLECHT_STUFEN, geschlechtStufe, wirkungSetzen, figurUmrechnen, groesseDurchRegler, reglerFuerGroesse, groessenreglerOffen,
  moeglicherBereich, bisMoeglich, halten, geht, istGesperrt, modellBand, BESITZER, figurtypAnwenden,
} from "./regler.js";

// Gesperrte Maße (Schlösser) merkt sich nur dieser Browser, nicht die Datenbank (Entscheidung Christian, 01.12.2026)
const SCHLOSS_SCHLUESSEL = "sharely.avatar.schloesser";
const SYMBOL_ZU = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/></svg>';
const SYMBOL_AUF = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 7.7-1.6"/></svg>';

// Bis es /api/figuren gibt, bleibt die Figur nur in diesem Browser (localStorage).
const SPEICHER_SCHLUESSEL = "sharely.avatar.entwurf";
// Ob das Sharely-Standardoutfit an ist (nur Anzeige, gehört nicht zur Figur, deshalb eigener Eintrag)
const OUTFIT_SCHLUESSEL = "sharely.avatar.standardoutfit";

// Maße in der Übersicht neben dem Avatar: [Schlüssel in messpunkte.json bzw. koerpergroesse, Anzeige]
const UEBERSICHT = [
  ["koerpergroesse", "Körpergröße"],
  ["bust-circ", "Brustumfang"],
  ["underbust-circ", "Unterbrust"],
  ["waist-circ", "Taille"],
  ["hips-circ", "Hüfte"],
  ["schulterbreite_ruecken", "Schulterbreite"],
  ["armlaenge", "Armlänge"],
  ["schrittlaenge", "Schrittlänge"],
  ["fusslaenge", "Fußlänge"],
];

// Der aktuelle Stand der Figur: Name und alle Reglerwerte (anfangs 0 = neutral)
const zustand = {
  name: "Meine Figur",
  regler: Object.fromEntries(REGLER.map((r) => [r.schluessel, 0])),
  // Figurtypen werden seit 01.12.2026 nur noch angewendet (verschieben Regler) und nicht gemerkt, daher immer null
  figurtyp: null,
};
let gesamtumfangVorher = 0;
let messpunkte = null;
// Feste Körpergröße: Größe der Standardfigur (beim Laden gemessen) und der nachgemessene Rest in cm,
// den morphWerte zusätzlich ausgleicht (siehe regler.js, berechnen/hoeheVerteilen)
let basisGroesse = null;
let groessenKorrektur = 0;
// Schlösser: groesseFest = Körpergröße gesperrt; ziele = gesperrte Maße mit Sollwert im Rechenmodell,
// sollCm = derselbe Sollwert in echten cm (beim Sperren gemessen). Anfangs ist nur die Körpergröße gesperrt.
const sperre = { groesseFest: true, ziele: {} };
const sollCm = {};
const morphs = () => morphWerte(zustand.regler, zustand.figurtyp, groessenKorrektur, sperre);
const bandGesperrt = (band) => (band === "koerpergroesse" ? sperre.groesseFest : band in sperre.ziele);
let cm = {};
const zeilen = {}; // schluessel → { eingabe, wert, ruecksetzen, cmFeld }

// Abkürzung: $("x") holt das Element mit id="x" aus der Seite
const $ = (id) => document.getElementById(id);
// Die 3D-Anzeige in den Bereich „buehne“ setzen (siehe avatar.js)
const ansicht = new AvatarAnsicht($("buehne"));

// ---------- Oberfläche aufbauen ----------

// Eine Zeile mit Schieberegler bauen: Name, aktueller Wert, Zurücksetzen-Knopf, Beschriftung links/rechts
// und (falls der Regler ein Maß hat) ein Feld, in das man direkt Zentimeter eingeben kann.
// beiAenderung ist die Funktion, die beim Bewegen des Reglers mit dem neuen Wert aufgerufen wird.
function reglerZeile({ schluessel, name, links, rechts, min, max, band }, beiAenderung) {
  const zeile = document.createElement("div");
  zeile.className = "regler-zeile";
  zeile.innerHTML = `
    <div class="regler-kopf">
      <label for="r-${schluessel}"></label>
      <span class="regler-wert"></span>
      <button type="button" class="regler-null" title="Auf neutral zurücksetzen" aria-label="${name} zurücksetzen">↺</button>
    </div>
    <input type="range" id="r-${schluessel}" min="${min}" max="${max}" step="1" value="0">
    <div class="regler-enden"><span></span><span></span></div>`;
  zeile.querySelector("label").textContent = name;
  const [l, r] = zeile.querySelectorAll(".regler-enden span");
  l.textContent = links;
  r.textContent = rechts;

  const eingabe = zeile.querySelector("input");
  eingabe.style.setProperty("--null", `${(-min / (max - min)) * 100}%`);
  eingabe.addEventListener("input", () => beiAenderung(Number(eingabe.value)));
  eingabe.addEventListener("dblclick", () => beiAenderung(0));
  const ruecksetzen = zeile.querySelector(".regler-null");
  ruecksetzen.onclick = () => beiAenderung(0);

  // cm-Feld mit Schloss: Ein gesperrtes Maß bleibt fest, egal was andere Regler tun
  let cmFeld = null, schloss = null;
  if (band) {
    const box = document.createElement("div");
    box.className = "regler-cm";
    box.innerHTML = `<span>Gemessen</span><input type="number" step="0.5" inputmode="decimal"> <span>cm</span>
      <button type="button" class="regler-schloss" aria-pressed="false"></button>`;
    cmFeld = box.querySelector("input");
    cmFeld.setAttribute("aria-label", `${name} in Zentimetern`);
    cmFeld.addEventListener("change", () => zentimeterEingeben(schluessel, band, Number(cmFeld.value.replace(",", "."))));
    schloss = box.querySelector("button");
    schloss.onclick = () => schlossUmschalten(band);
    zeile.append(box);
  }
  const regler = REGLER.find((x) => x.schluessel === schluessel); // fehlt bei Gesamtumfang und Stärke
  zeilen[schluessel] = { eingabe, wert: zeile.querySelector(".regler-wert"), ruecksetzen, cmFeld, schloss, band, min, max, links, rechts, regler };
  return zeile;
}

// Geschlecht ist kein Schieberegler, sondern eine Auswahl aus drei Knöpfen (Weiblich, Neutral, Männlich).
// Die Körpergröße ändert sich dabei nicht (Ausgleich in regler.js, morphWerte).
function geschlechtZeile({ schluessel, name }) {
  const zeile = document.createElement("div");
  zeile.className = "regler-zeile";
  zeile.innerHTML = `<div class="regler-kopf"><span class="feldname-fett"></span></div><div class="pillen geschlecht-auswahl" role="radiogroup"></div>`;
  zeile.querySelector(".feldname-fett").textContent = name;
  zeile.querySelector(".pillen").setAttribute("aria-label", name);
  const knoepfe = GESCHLECHT_STUFEN.map(({ wert, name: text }) => {
    const label = document.createElement("label");
    const eingabe = Object.assign(document.createElement("input"), { type: "radio", name: "geschlecht", value: wert });
    eingabe.onchange = () => geschlechtWechseln(wert);
    const span = document.createElement("span");
    span.textContent = text;
    label.append(eingabe, span);
    zeile.querySelector(".pillen").append(label);
    return eingabe;
  });
  zeilen[schluessel] = { auswahl: knoepfe, min: -100, max: 100 };
  return zeile;
}

// Einen aufklappbaren Bereich (z. B. „Maße“) anlegen; liefert die Liste, in die die Regler kommen
function bereich(titel, offen, hinweis) {
  const d = document.createElement("details");
  d.className = "regler-bereich";
  d.open = offen;
  d.innerHTML = `<summary></summary><div class="regler-liste"></div>`;
  d.querySelector("summary").textContent = titel;
  if (hinweis) {
    const p = document.createElement("p");
    p.className = "leise";
    p.textContent = hinweis;
    d.querySelector(".regler-liste").append(p);
  }
  $("regler").append(d);
  return d.querySelector(".regler-liste");
}

// Alle Bereiche mit allen Reglern einmal beim Start aufbauen
function oberflaecheBauen() {
  // Geschlecht steht als eigene Karte über der Grundform (Entscheidung Christian, 01.12.2026)
  const oben = document.createElement("div");
  oben.className = "regler-bereich konf-geschlecht";
  oben.innerHTML = `<div class="regler-liste"><p class="leise">Wählst du ein anderes Geschlecht, beginnt die Figur neu mit dessen Grundmaßen.</p></div>`;
  const g = REGLER.find((r) => r.schluessel === "geschlecht");
  oben.firstChild.prepend(geschlechtZeile(g));
  $("regler").append(oben);
  geschlechtFensterBauen();
  for (const gruppe of GRUPPEN) {
    if (gruppe.id === "masse") figurtypBereich();
    const liste = bereich(gruppe.name, gruppe.id === "grundform"); // ohne Erklärtext (Wunsch Christian, 01.12.2026)
    if (gruppe.id === "masse") {
      // Verknüpfter Regler: bewegt alle Umfänge gleichzeitig, wird nicht gespeichert
      const zeile = reglerZeile(
        { schluessel: "gesamtumfang", name: "Gesamtumfang (alle Umfänge)", links: "schmaler", rechts: "breiter", min: -100, max: 100 },
        gesamtumfangSetzen,
      );
      zeile.classList.add("verknuepft");
      liste.append(zeile);
    }
    for (const r of gruppe.regler) {
      if (r.schluessel !== "geschlecht") liste.append(reglerZeile(r, (v) => reglerSetzen(r.schluessel, v)));
    }
  }
}

// Zuletzt angewendeter Figurtyp in dieser Sitzung (nur für die Markierung und die Stärke, wird nicht gespeichert)
let letzterTyp = null;
let staerkeWahl = 60;

function figurtypBereich() {
  const liste = bereich("Figurtyp", false);
  liste.insertAdjacentHTML("beforeend", `
    <p class="feldname" id="figurtypen-a-titel"></p>
    <div class="pillen" id="figurtypen-a"></div>
    <p class="feldname" id="figurtypen-b-titel"></p>
    <div class="pillen" id="figurtypen-b"></div>`);
  const staerke = reglerZeile(
    { schluessel: "figurtyp_staerke", name: "Stärke", links: "schwach", rechts: "voll", min: 0, max: 100 },
    staerkeSetzen,
  );
  liste.append(staerke);
}

/**
 * Welche Figurtypen zum gewählten Geschlecht passen (Entscheidung Christian, 01.12.2026):
 * Weiblich → nur die weiblichen (plus „Hüftbetont“), Männlich → nur die männlichen, Neutral → alle.
 */
function figurtypSaetze() {
  const g = zustand.regler.geschlecht;
  const frau = { titel: "Weibliche Figurtypen", typen: FIGURTYPEN.filter((f) => f.typ.startsWith("frau_")) };
  const mann = { titel: "Männliche Figurtypen", typen: FIGURTYPEN.filter((f) => f.typ.startsWith("mann_")) };
  if (g < 0) return [{ titel: "", typen: [...frau.typen, ...FIGURTYPEN.filter((f) => FUER_BEIDE.includes(f.typ))] }];
  if (g > 0) return [{ titel: "", typen: mann.typen }];
  return [frau, mann];
}

/** Figurtypen als Pillen zeigen. Passt der gewählte Typ nicht mehr zum Geschlecht, wird er abgewählt. */
function figurtypenZeigen() {
  const saetze = figurtypSaetze();
  if (letzterTyp && !saetze.some((s) => s.typen.some((f) => f.typ === letzterTyp))) letzterTyp = null;
  const pille = (f) => {
    const label = document.createElement("label");
    label.title = f.bild;
    const eingabe = Object.assign(document.createElement("input"), { type: "radio", name: "figurtyp", value: f.typ });
    eingabe.checked = letzterTyp === f.typ;
    // click statt change, damit ein erneuter Klick auf denselben Typ ihn noch einmal anwendet
    eingabe.onclick = () => figurtypWaehlen(f.typ);
    const text = document.createElement("span");
    text.textContent = f.name;
    label.append(eingabe, text);
    return label;
  };
  for (const [i, id] of [[0, "a"], [1, "b"]]) {
    const satz = saetze[i];
    $(`figurtypen-${id}-titel`).textContent = satz?.titel || "";
    $(`figurtypen-${id}-titel`).hidden = !satz?.titel;
    $(`figurtypen-${id}`).replaceChildren(...(satz ? satz.typen.map(pille) : []));
    $(`figurtypen-${id}`).hidden = !satz;
  }
}

// ---------- Werte ändern ----------

// Wert auf eine ganze Zahl runden und in die festen Grenzen des Reglers zwingen (ohne Schlösser, z. B. beim Laden)
function begrenzt(schluessel, v) {
  const { min, max } = zeilen[schluessel];
  if (schluessel === "geschlecht") return geschlechtStufe(v);
  return Math.max(min, Math.min(max, Math.round(v)));
}

/**
 * Neuen Stand übernehmen, wenn er mit den Schlössern geht: halten() stellt die Besitzer der gesperrten Maße nach.
 * Liefert false (und ändert nichts), wenn ein gesperrtes Maß oder die Größe nicht zu halten wäre.
 */
function uebernehmen(regler, figurtyp) {
  const ergebnis = halten(regler, figurtyp, sperre, Infinity);
  const jetzt = halten(zustand.regler, zustand.figurtyp, sperre, Infinity).fehler;
  if (ergebnis.fehler > Math.max(0.3, jetzt + 0.05)) return false;
  zustand.regler = ergebnis.regler;
  zustand.figurtyp = figurtyp;
  return true;
}

/**
 * Geschlecht wechseln (Entscheidung Christian, 01.12.2026): Die Figur fängt mit den Grundmaßen des neuen Geschlechts
 * neu an, alle Regler gehen auf neutral und die Schlösser auf den Anfang (nur die Körpergröße gesperrt). Ist schon
 * etwas eingestellt oder gesperrt, fragt ein Fenster vorher nach. Sonst könnten Schlösser aus einer männlichen Figur
 * den Wechsel zu weiblich blockieren.
 */
function geschlechtWechseln(wert) {
  if (wert === zustand.regler.geschlecht) return;
  const eingestellt = Object.entries(zustand.regler).some(([k, v]) => k !== "geschlecht" && v !== 0);
  const gesperrt = Object.keys(sperre.ziele).length > 0 || !sperre.groesseFest;
  if (!eingestellt && !gesperrt) return neuAnfangen(wert);
  const fenster = $("geschlecht-fenster");
  fenster.dataset.wert = wert;
  zeilenZeigen(); // Auswahl zeigt bis zur Bestätigung weiter das bisherige Geschlecht
  fenster.showModal();
}

function neuAnfangen(wert) {
  for (const k of Object.keys(zustand.regler)) zustand.regler[k] = 0;
  zustand.regler.geschlecht = geschlechtStufe(wert);
  sperre.groesseFest = true;
  sperre.ziele = {};
  for (const k of Object.keys(sollCm)) delete sollCm[k];
  groessenKorrektur = 0;
  gesamtumfangVorher = 0;
  letzterTyp = null;
  schloesserSpeichern();
  figurtypenZeigen();
  aktualisieren();
}

// Bestätigungsfenster für den Geschlechtswechsel (wie die anderen Fenster der App ein <dialog class="blatt">)
function geschlechtFensterBauen() {
  const fenster = document.createElement("dialog");
  fenster.className = "blatt schmal konf-fenster";
  fenster.id = "geschlecht-fenster";
  fenster.setAttribute("aria-labelledby", "geschlecht-fenster-titel");
  fenster.innerHTML = `
    <header class="blatt-kopf"><h2 id="geschlecht-fenster-titel">Figur neu anfangen?</h2></header>
    <div class="blatt-inhalt"><p>Beim Wechsel des Geschlechts beginnt die Figur neu mit dessen Grundmaßen. Alle Regler gehen auf neutral und alle Schlösser werden aufgehoben (nur die Körpergröße ist wieder gesperrt).</p></div>
    <div class="blatt-fuss">
      <button type="button" class="knopf-rand" data-nein>Abbrechen</button>
      <button type="button" class="knopf" data-ja>Zurücksetzen und wechseln</button>
    </div>`;
  fenster.querySelector("[data-nein]").onclick = () => fenster.close();
  fenster.querySelector("[data-ja]").onclick = () => {
    fenster.close();
    neuAnfangen(Number(fenster.dataset.wert));
  };
  fenster.addEventListener("close", () => zeilenZeigen());
  document.body.append(fenster);
}

// Einen Regler setzen. Ein gesperrter Regler bewegt sich nicht; sonst geht er höchstens bis zur möglichen
// Grenze (regler.js, bisMoeglich). Ändert sich das Geschlecht, passt die Auswahl der Figurtypen an.
function reglerSetzen(schluessel, v) {
  const r = REGLER.find((x) => x.schluessel === schluessel);
  const vorher = zustand.regler.geschlecht;
  if (!istGesperrt(r, sperre)) {
    v = begrenzt(schluessel, v);
    if (schluessel === "geschlecht") {
      if (!geht(zustand.regler, zustand.figurtyp, sperre, r, v)) v = vorher;
    } else {
      v = bisMoeglich(zustand.regler, zustand.figurtyp, sperre, r, v);
    }
    uebernehmen({ ...zustand.regler, [schluessel]: v }, zustand.figurtyp);
  }
  if (schluessel === "geschlecht" && vorher !== zustand.regler.geschlecht) figurtypenZeigen();
  aktualisieren();
}

// Größte Änderung von a Richtung b, die mit den Schlössern geht (für Gesamtumfang und Figurtyp-Stärke)
function bisMoeglichMit(stand, a, b) {
  const tol = Math.max(0.3, halten(stand(a).regler, stand(a).figurtyp, sperre, Infinity).fehler + 0.05);
  const geht = (x) => halten(stand(x).regler, stand(x).figurtyp, sperre, tol).ok;
  if (geht(b)) return b;
  let ok = a, nein = b;
  while (Math.abs(nein - ok) > 1) {
    const mitte = Math.round((ok + nein) / 2);
    if (geht(mitte)) ok = mitte; else nein = mitte;
  }
  return ok;
}

// Regler „Gesamtumfang“: um wie viel er sich seit dem letzten Mal bewegt hat, um so viel
// werden alle Umfang-Regler gleichzeitig verschoben (gesperrte bleiben stehen, sie halten ihr Maß)
function gesamtumfangSetzen(v) {
  const ausgang = { ...zustand.regler };
  const stand = (wert) => {
    const regler = { ...ausgang };
    for (const [schluessel, gewicht] of Object.entries(GESAMTUMFANG)) {
      const r = REGLER.find((x) => x.schluessel === schluessel);
      if (!istGesperrt(r, sperre)) regler[schluessel] = begrenzt(schluessel, ausgang[schluessel] + (wert - gesamtumfangVorher) * gewicht);
    }
    return { regler, figurtyp: zustand.figurtyp };
  };
  const wert = bisMoeglichMit(stand, gesamtumfangVorher, v);
  if (uebernehmen(stand(wert).regler, zustand.figurtyp)) gesamtumfangVorher = wert;
  aktualisieren();
}

/**
 * Figurtyp anwenden (Entscheidung Christian, 01.12.2026): einmalige Aktion ohne Merker, siehe regler.js figurtypAnwenden.
 * Freie Maße werden ganz, nicht ganz mögliche bis zur Grenze geändert, gesperrte bleiben.
 */
function figurtypWaehlen(typ) {
  if (!typ) return;
  letzterTyp = typ;
  const erg = figurtypAnwenden(zustand.regler, typ, staerkeWahl, sperre);
  if (!uebernehmen(erg.regler, null)) zustand.regler = erg.regler;
  const name = (band) => REGLER.find((r) => r.schluessel === BESITZER[band])?.name || band;
  const teile = [];
  if (erg.teilweise.length) teile.push(`nur bis zur Grenze geändert: ${erg.teilweise.map(name).join(", ")}`);
  if (erg.gesperrt.length) teile.push(`gesperrt, nicht geändert: ${erg.gesperrt.map(name).join(", ")}`);
  if (teile.length) meldung(`Figurtyp angewendet, ${teile.join("; ")}.`);
  figurtypenZeigen();
  aktualisieren();
}

// Stärke für den nächsten Klick; war schon ein Typ angewendet, wird er mit der neuen Stärke erneut angewendet
function staerkeSetzen(v) {
  staerkeWahl = Math.max(0, Math.min(100, Math.round(v)));
  if (letzterTyp) figurtypWaehlen(letzterTyp);
  else aktualisieren();
}

// ---------- Schlösser ----------

// Maß sperren oder freigeben. Die Figur ändert sich dabei nicht: beim Sperren wird der jetzige Wert festgehalten.
function schlossUmschalten(band) {
  if (band === "koerpergroesse") {
    // Größenausgleich an- bzw. ausschalten, ohne dass die Figur springt: Der Größenregler wird so umgestellt,
    // dass die Größe vorher und nachher gleich ist.
    if (sperre.groesseFest) {
      const v = groessenreglerOffen(zustand.regler, zustand.figurtyp, groessenKorrektur, sperre);
      zustand.regler.koerpergroesse = begrenzt("koerpergroesse", v);
      sperre.groesseFest = false;
    } else if (basisGroesse !== null) {
      zustand.regler.koerpergroesse = begrenzt("koerpergroesse", reglerFuerGroesse(cm.koerpergroesse - basisGroesse));
      sperre.groesseFest = true;
    } else sperre.groesseFest = true;
    groessenKorrektur = 0;
  } else if (band in sperre.ziele) {
    delete sperre.ziele[band];
    delete sollCm[band];
  } else {
    if (!messpunkte) return;
    sperre.ziele[band] = modellBand(morphWerte(zustand.regler, zustand.figurtyp, 0, sperre), band);
    sollCm[band] = cm[band];
  }
  schloesserSpeichern();
  aktualisieren();
}

function schloesserSpeichern() {
  try {
    localStorage.setItem(SCHLOSS_SCHLUESSEL, JSON.stringify({ groesse: sperre.groesseFest, masse: Object.keys(sperre.ziele) }));
  } catch { /* privates Fenster o. Ä. */ }
}

// Gemerkte Schlösser nach dem Laden der Figur wieder setzen (Sollwerte = die jetzt gemessenen Werte)
function schloesserLaden() {
  try {
    const gemerkt = JSON.parse(localStorage.getItem(SCHLOSS_SCHLUESSEL));
    if (!gemerkt) return;
    sperre.groesseFest = gemerkt.groesse !== false;
    ansicht.setzeMorphWerte(morphs());
    cm = ansicht.messen(messpunkte);
    for (const band of gemerkt.masse || []) {
      if (!(band in BESITZER)) continue;
      sperre.ziele[band] = modellBand(morphWerte(zustand.regler, zustand.figurtyp, 0, sperre), band);
      sollCm[band] = cm[band];
    }
  } catch { /* nichts gemerkt */ }
}

/**
 * Wunschwert in cm → Reglerstellung (ZENTIMETER.md 5, „Eingabe in cm“): Steigung aus dem Rechenmodell
 * (mit Größenausgleich und Schlössern), Regler verschieben, neu messen, bis die Abweichung unter 0,3 cm liegt.
 */
// Einfach erklärt: Man tippt z. B. „80 cm Taille“ ein. Die Funktion schätzt, wie weit der Regler
// dafür wandern muss, verschiebt ihn, misst nach und korrigiert, höchstens acht Runden lang.
function zentimeterEingeben(schluessel, band, ziel) {
  if (!Number.isFinite(ziel) || !messpunkte || bandGesperrt(band)) return;
  const r = REGLER.find((x) => x.schluessel === schluessel);
  const modell = (regler) => modellBand(morphWerte(halten(regler, zustand.figurtyp, sperre).regler, zustand.figurtyp, 0, sperre), band);
  for (let runde = 0; runde < 8; runde++) {
    cm = ansicht.messen(messpunkte);
    const fehlt = ziel - cm[band];
    if (Math.abs(fehlt) < 0.3) break;
    const v = zustand.regler[schluessel];
    // cm je Reglerschritt nach oben bzw. unten (im Modell); genommen wird die Seite, die zum Ziel führt
    const jetzt = modell(zustand.regler);
    const hoch = modell({ ...zustand.regler, [schluessel]: v + 1 }) - jetzt;
    const runter = jetzt - modell({ ...zustand.regler, [schluessel]: v - 1 });
    let schritt = 0;
    if (Math.abs(hoch) > 1e-3 && fehlt / hoch > 0) schritt = fehlt / hoch;
    else if (Math.abs(runter) > 1e-3 && fehlt / runter < 0) schritt = fehlt / runter;
    if (!schritt) break;
    let neu = begrenzt(schluessel, v + schritt);
    if (v !== 0 && Math.sign(neu) !== Math.sign(v) && neu !== 0) neu = 0; // erst bis neutral, dann die andere Seite
    neu = bisMoeglich(zustand.regler, zustand.figurtyp, sperre, r, neu);
    if (neu === v) break;
    uebernehmen({ ...zustand.regler, [schluessel]: neu }, zustand.figurtyp);
    ansicht.setzeMorphWerte(morphs());
  }
  cm = ansicht.messen(messpunkte);
  aktualisieren();
  const ergebnis = cm[band];
  if (Math.abs(ergebnis - ziel) >= 0.5) {
    meldung(`${r.name}: ${zahl(ziel)} cm geht mit dieser Figur nicht ganz, am nächsten kommt ${zahl(ergebnis)} cm.`);
  }
}

// ---------- Anzeige ----------

// Nach jeder Änderung: Figur verformen, alle Regler und Werte anzeigen, Entwurf speichern und die
// Maße neu messen. Gemessen wird höchstens einmal pro gezeichnetem Bild (requestAnimationFrame),
// damit schnelles Ziehen am Regler den Browser nicht ausbremst.
let messungGeplant = false;
function aktualisieren() {
  ansicht.setzeMorphWerte(morphs());
  kleidungZeigen();
  zeilenZeigen();
  speichern();
  if (!messungGeplant && messpunkte) {
    messungGeplant = true;
    requestAnimationFrame(() => { messungGeplant = false; masseZeigen(); });
  }
  bereicheSpaeter();
}

// ---------- Grundkleidung (Entscheidung Christian, 21.12.2026; docs/avatar/GRUNDKLEIDUNG.md) ----------
// Immer: Unterhose, bei Geschlecht weiblich auch BH. Mit dem Knopf „Standardoutfit“ kommen T-Shirt, Hose
// und Socken dazu, für alle Geschlechter gleich. Alle Teile wachsen mit der Figur mit.
let standardoutfit = false;
try { standardoutfit = localStorage.getItem(OUTFIT_SCHLUESSEL) === "1"; } catch { /* privates Fenster o. Ä. */ }

function kleidungZeigen() {
  const weiblich = zustand.regler.geschlecht < 0;
  ansicht.anziehen({ unterhose: true, bh: weiblich, shirt: standardoutfit, hose: standardoutfit, socken: standardoutfit || fotosocken });
  const knopf = $("standardoutfit");
  knopf.classList.toggle("aktiv", standardoutfit);
  knopf.setAttribute("aria-pressed", String(standardoutfit));
  knopf.textContent = standardoutfit ? "Standardoutfit ausziehen" : "Standardoutfit anziehen";
}

function standardoutfitSetzen(an) {
  standardoutfit = an;
  try { localStorage.setItem(OUTFIT_SCHLUESSEL, an ? "1" : "0"); } catch { /* privates Fenster o. Ä. */ }
  kleidungZeigen();
}

// Eigene Socken aus einem Foto (Christian, 22.12.2026; docs/avatar/SOCKEN-AUS-FOTO.md). Erster Versuch: Das Foto wird
// nur in diesem Browser verarbeitet, nicht hochgeladen und nicht gespeichert; nach dem Neuladen ist es wieder weg.
let fotosocken = false;

async function sockenFotoWaehlen(datei) {
  const meldung = $("socken-meldung");
  try {
    if (!ansicht.kleidung) throw new SockenFehler("Der Avatar wird noch geladen, bitte kurz warten.");
    ansicht.kleidung.sockenAusFoto(sockeAusschneiden(await bildLesen(datei), ansicht.kleidung.fuss));
    fotosocken = true;
    meldung.hidden = true;
  } catch (fehler) {
    if (!(fehler instanceof SockenFehler)) console.error(fehler);
    meldung.textContent = fehler instanceof SockenFehler ? fehler.message : "Das Foto konnte nicht verarbeitet werden.";
    meldung.hidden = false;
  }
  $("socken-weg").hidden = !fotosocken;
  kleidungZeigen();
}

function sockenFotoWeg() {
  fotosocken = false;
  ansicht.kleidung.sockenAusFoto(null);
  $("socken-weg").hidden = true;
  $("socken-meldung").hidden = true;
  kleidungZeigen();
}

// Alle Regler, Werte und Schlösser so zeigen, wie sie in zustand und sperre stehen
function zeilenZeigen() {
  for (const [schluessel, z] of Object.entries(zeilen)) {
    if (z.auswahl) {
      for (const k of z.auswahl) {
        k.checked = Number(k.value) === zustand.regler[schluessel];
        k.disabled = false; // Geschlecht ist immer wählbar, ein Wechsel fängt neu an (geschlechtWechseln)
      }
      continue;
    }
    const v = schluessel === "gesamtumfang" ? gesamtumfangVorher
      : schluessel === "figurtyp_staerke" ? staerkeWahl
      : zustand.regler[schluessel];
    z.eingabe.value = v;
    z.eingabe.style.setProperty("--wert", `${((v - z.min) / (z.max - z.min)) * 100}%`);
    // Mögliche Grenze auf der Spur anzeigen: Bereiche außerhalb sind dunkler
    const frei = (z.regler && bereiche[schluessel]) || { min: z.min, max: z.max };
    z.eingabe.style.setProperty("--frei-links", `${((frei.min - z.min) / (z.max - z.min)) * 100}%`);
    z.eingabe.style.setProperty("--frei-rechts", `${((frei.max - z.min) / (z.max - z.min)) * 100}%`);
    const gesperrt = z.regler ? istGesperrt(z.regler, sperre) : false;
    z.eingabe.disabled = gesperrt;
    z.wert.textContent = wertText(schluessel, v, z);
    z.ruecksetzen.hidden = v === 0 || schluessel === "figurtyp_staerke" || gesperrt;
    if (z.schloss) {
      const zu = bandGesperrt(z.band);
      z.schloss.innerHTML = zu ? SYMBOL_ZU : SYMBOL_AUF;
      z.schloss.setAttribute("aria-pressed", String(zu));
      z.schloss.title = zu ? "Gesperrt: Dieses Maß bleibt fest. Klicken zum Freigeben."
        : "Frei: Dieses Maß darf sich mit anderen Reglern ändern. Klicken zum Sperren.";
      z.schloss.setAttribute("aria-label", `${z.regler?.name || ""} ${zu ? "freigeben" : "sperren"}`);
      z.cmFeld.disabled = zu;
      z.eingabe.closest(".regler-zeile").classList.toggle("gesperrt", zu);
    }
  }
}

// Mögliche Bereiche aller Regler (für die dunkle Markierung auf der Spur). Das Durchrechnen dauert mit Schlössern
// etwas, deshalb erst, wenn eine Weile (120 ms) nichts mehr bewegt wurde.
let bereiche = {};
let bereicheZeit;
function bereicheSpaeter() {
  clearTimeout(bereicheZeit);
  bereicheZeit = setTimeout(() => {
    const neu = {};
    for (const r of REGLER) {
      if (r.schluessel !== "geschlecht") neu[r.schluessel] = moeglicherBereich(zustand.regler, zustand.figurtyp, sperre, r);
    }
    bereiche = neu;
    zeilenZeigen();
  }, 120);
}

// Text neben dem Regler: „neutral“, „fülliger 40“, beim Alter „≈ 32 Jahre“, bei der Stärke „60 %“
function wertText(schluessel, v, z) {
  if (schluessel === "figurtyp_staerke") {
    return `${v} %`;
  }
  if (v === 0) return "neutral";
  return `${v < 0 ? z.links : z.rechts} ${Math.abs(v)}`;
}

const zahl = (x) => x.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

// Figur messen und die cm-Werte in die Felder an den Reglern und in die Übersicht schreiben
// (ein Feld, in das man gerade tippt, wird dabei nicht überschrieben)
function masseZeigen() {
  cm = ansicht.messen(messpunkte);
  // Feste Körpergröße: weicht die gemessene Größe von der Sollgröße ab (Rest der Näherung), nachregeln
  // Gesperrte Maße ebenso: Das Rechenmodell ist eine Näherung, den gemessenen Rest gleicht ein angepasster
  // Sollwert im Modell aus, danach stellt halten() die Besitzer-Regler neu ein.
  let verschoben = false;
  for (let runde = 0; runde < 3; runde++) {
    let fertig = true;
    if (basisGroesse !== null && sperre.groesseFest) {
      const abweichung = cm.koerpergroesse - (basisGroesse + groesseDurchRegler(zustand.regler.koerpergroesse));
      if (Math.abs(abweichung) >= 0.05) { groessenKorrektur += abweichung; fertig = false; }
    }
    // Sollwert im Modell = was das Modell jetzt rechnet + was in echt noch fehlt (sammelt sich nicht auf)
    const werteJetzt = morphWerte(zustand.regler, zustand.figurtyp, 0, sperre);
    for (const band of Object.keys(sperre.ziele)) {
      const fehlt = sollCm[band] - cm[band];
      if (Math.abs(fehlt) >= 0.15) { sperre.ziele[band] = modellBand(werteJetzt, band) + fehlt; fertig = false; }
    }
    if (fertig) break;
    const ergebnis = halten(zustand.regler, zustand.figurtyp, sperre);
    if (ergebnis.ok) { zustand.regler = ergebnis.regler; verschoben = true; }
    ansicht.setzeMorphWerte(morphs());
    cm = ansicht.messen(messpunkte);
  }
  if (verschoben) { zeilenZeigen(); speichern(); }
  for (const r of REGLER) {
    const feld = zeilen[r.schluessel]?.cmFeld;
    if (feld && document.activeElement !== feld) feld.value = cm[r.band].toFixed(1);
  }
  const liste = $("masse-liste");
  liste.replaceChildren();
  for (const [schluessel, name] of UEBERSICHT) {
    const dt = document.createElement("dt");
    dt.textContent = name;
    const dd = document.createElement("dd");
    dd.textContent = `${zahl(cm[schluessel])} cm`;
    liste.append(dt, dd);
  }
}

// Hinweis über den Reglern zeigen, der nach 6 Sekunden von selbst verschwindet
let meldungsZeit;
function meldung(text) {
  const el = $("konf-meldung");
  el.textContent = text;
  el.hidden = false;
  clearTimeout(meldungsZeit);
  meldungsZeit = setTimeout(() => (el.hidden = true), 6000);
}

// ---------- Entwurf merken (Format wie FIGUR-DATENMODELL.md) ----------

/** Figur im Speicherformat: nur Reglerwerte ≠ 0, dazu Name und regler_version (figurtyp immer null, siehe oben). */
export function alsFigur() {
  return {
    name: zustand.name,
    regler_version: REGLER_VERSION,
    regler: Object.fromEntries(Object.entries(zustand.regler).filter(([, v]) => v !== 0)),
    figurtyp: null,
  };
}

// Entwurf im Browser merken (localStorage = kleiner Speicher im Browser, bleibt nach dem Schließen erhalten)
function speichern() {
  try { localStorage.setItem(SPEICHER_SCHLUESSEL, JSON.stringify(alsFigur())); } catch { /* privates Fenster o. Ä. */ }
}

let alterFigurtyp = null;
// Gemerkten Entwurf beim Öffnen wieder laden; passt er nicht zur aktuellen Regler-Version, wird er ignoriert
function entwurfLaden() {
  try {
    const figur = figurUmrechnen(JSON.parse(localStorage.getItem(SPEICHER_SCHLUESSEL)));
    if (!figur) return;
    zustand.name = figur.name || zustand.name;
    for (const [schluessel, v] of Object.entries(figur.regler || {})) {
      if (schluessel in zustand.regler) zustand.regler[schluessel] = begrenzt(schluessel, v);
    }
    // Ältere Entwürfe mit Figurtyp als eigener Form: wird nach dem Laden einmal über die Regler angewendet
    if (figur.figurtyp && FIGURTYPEN.some((f) => f.typ === figur.figurtyp.typ)) alterFigurtyp = figur.figurtyp;
  } catch { /* kein oder kaputter Entwurf: Standardfigur */ }
}

// ---------- Start ----------

oberflaecheBauen();
entwurfLaden();
$("figur-name").value = zustand.name;
$("figur-name").addEventListener("input", (e) => { zustand.name = e.target.value.trim() || "Meine Figur"; speichern(); });
for (const knopf of document.querySelectorAll("[data-ansicht]")) knopf.onclick = () => ansicht.ansicht(knopf.dataset.ansicht);
$("standardoutfit").onclick = () => standardoutfitSetzen(!standardoutfit);
$("socken-foto").onclick = () => $("socken-datei").click();
$("socken-datei").onchange = (e) => {
  const datei = e.target.files[0];
  e.target.value = ""; // damit dasselbe Foto noch einmal gewählt werden kann
  if (datei) sockenFotoWaehlen(datei);
};
$("socken-weg").onclick = sockenFotoWeg;
figurtypenZeigen();
aktualisieren();

// Figur (GLB) und Messpunkte gleichzeitig laden (Promise.all wartet auf beides), dabei Fortschritt in % zeigen
try {
  const [, antwort] = await Promise.all([
    ansicht.laden((anteil) => ($("laden-text").textContent = `Avatar wird geladen … ${Math.round(anteil * 100)} %`)),
    fetch(MESSPUNKTE_URL),
  ]);
  messpunkte = await antwort.json();
  wirkungSetzen(messpunkte);
  ansicht.kleidungAnlegen(messpunkte);
  ansicht.setzeMorphWerte(morphWerte({}, null));
  basisGroesse = ansicht.messen(messpunkte).koerpergroesse;
  schloesserLaden();
  if (alterFigurtyp) {
    staerkeWahl = alterFigurtyp.staerke ?? 60;
    figurtypWaehlen(alterFigurtyp.typ);
  }
  $("laden").hidden = true;
  aktualisieren();
} catch (fehler) {
  console.error(fehler);
  $("laden-text").textContent = "Der Avatar konnte nicht geladen werden. Läuft der Seiten-Server im Ordner Sharely_programm?";
}

// Für Tests und spätere Speicherung über die API
window.avatarKonfigurator = {
  zustand, sperre, alsFigur, reglerSetzen, morphWerte, figurtypWaehlen, zentimeterEingeben, schlossUmschalten,
  gesamtumfangSetzen, staerkeSetzen, messen: () => ansicht.messen(messpunkte), bereiche: () => bereiche,
  setzeMorphWerte: (w) => ansicht.setzeMorphWerte(w), standardoutfitSetzen, neuAnfangen, ansicht,
  sockenFotoWaehlen, sockenFotoWeg,
};
