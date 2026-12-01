// Oberfläche des Avatar-Konfigurators (Seite templates/avatar-konfigurator.html):
// Schieberegler bauen, Werte auf den Avatar übertragen, Maße in cm anzeigen und eingeben, Entwurf merken.
//
// So hängt alles zusammen:
//   regler.js       = welche Regler es gibt und wie aus Reglerwerten Verformungen werden
//   avatar.js       = die 3D-Figur selbst (zeichnen, verformen, in cm messen)
//   konfigurator.js = diese Datei: baut die Regler auf der Seite und verbindet sie mit der Figur.
// Ablauf: Regler bewegen → zustand ändern → aktualisieren() → Figur verformen → Maße neu messen → anzeigen.

import { AvatarAnsicht, MESSPUNKTE_URL } from "./avatar.js";
import {
  GRUPPEN, REGLER, GESAMTUMFANG, FIGURTYPEN, FUER_BEIDE, REGLER_VERSION, morphWerte,
  GESCHLECHT_STUFEN, geschlechtStufe, groessenWirkungSetzen, figurUmrechnen, groesseDurchRegler,
  moeglicherBereich, wirktAufGroesse,
} from "./regler.js";

// Bis es /api/figuren gibt, bleibt die Figur nur in diesem Browser (localStorage).
const SPEICHER_SCHLUESSEL = "sharely.avatar.entwurf";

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

// Der aktuelle Stand der Figur: Name, alle Reglerwerte (anfangs 0 = neutral) und ein gewählter Figurtyp
const zustand = {
  name: "Meine Figur",
  regler: Object.fromEntries(REGLER.map((r) => [r.schluessel, 0])),
  figurtyp: null, // { typ, staerke }
};
let gesamtumfangVorher = 0;
let messpunkte = null;
// Feste Körpergröße: Größe der Standardfigur (beim Laden gemessen) und der nachgemessene Rest in cm,
// den morphWerte zusätzlich ausgleicht (siehe regler.js, groesseAusgleichen)
let basisGroesse = null;
let groessenKorrektur = 0;
const morphs = () => morphWerte(zustand.regler, zustand.figurtyp, groessenKorrektur);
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

  let cmFeld = null;
  if (band) {
    const box = document.createElement("label");
    box.className = "regler-cm";
    box.innerHTML = `<span>Gemessen</span><input type="number" step="0.5" inputmode="decimal"> <span>cm</span>`;
    box.querySelector("input").setAttribute("aria-label", `${name} in Zentimetern`);
    cmFeld = box.querySelector("input");
    cmFeld.addEventListener("change", () => zentimeterEingeben(schluessel, band, Number(cmFeld.value.replace(",", "."))));
    zeile.append(box);
  }
  const regler = REGLER.find((x) => x.schluessel === schluessel); // fehlt bei Gesamtumfang und Stärke
  zeilen[schluessel] = { eingabe, wert: zeile.querySelector(".regler-wert"), ruecksetzen, cmFeld, min, max, links, rechts, regler };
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
    eingabe.onchange = () => reglerSetzen(schluessel, wert);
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
  const hinweise = {
    grundform: "Fang hier an: Diese Regler bestimmen die Figur im Großen. Doppelklick auf einen Regler setzt ihn auf neutral.",
    masse: "Wie die Spalten einer Größentabelle. Du kannst auch direkt einen Wert in cm eintragen, der Regler stellt sich dann passend ein.",
    koerperform: "Feinschliff der Silhouette.",
    arme_beine: null,
  };
  for (const gruppe of GRUPPEN) {
    if (gruppe.id === "masse") figurtypBereich();
    const liste = bereich(gruppe.name, gruppe.id === "grundform", hinweise[gruppe.id]);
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
      liste.append(r.schluessel === "geschlecht" ? geschlechtZeile(r) : reglerZeile(r, (v) => reglerSetzen(r.schluessel, v)));
    }
  }
}

function figurtypBereich() {
  const liste = bereich("Figurtyp", false,
    "Fertige Körperform als Schnellauswahl. Es ist immer nur ein Typ aktiv, die Stärke bestimmt, wie deutlich er wirkt.");
  liste.insertAdjacentHTML("beforeend", `
    <div class="pillen" id="figurtyp-keiner"></div>
    <p class="feldname" id="figurtypen-a-titel"></p>
    <div class="pillen" id="figurtypen-a"></div>
    <p class="feldname" id="figurtypen-b-titel"></p>
    <div class="pillen" id="figurtypen-b"></div>`);
  const staerke = reglerZeile(
    { schluessel: "figurtyp_staerke", name: "Stärke", links: "schwach", rechts: "voll", min: 0, max: 100 },
    (v) => { if (zustand.figurtyp) zustand.figurtyp.staerke = v; aktualisieren(); },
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
  if (zustand.figurtyp && !saetze.some((s) => s.typen.some((f) => f.typ === zustand.figurtyp.typ))) zustand.figurtyp = null;
  const pille = (f) => {
    const label = document.createElement("label");
    label.title = f.bild;
    const eingabe = Object.assign(document.createElement("input"), { type: "radio", name: "figurtyp", value: f.typ });
    eingabe.checked = (zustand.figurtyp?.typ || "") === f.typ;
    eingabe.onchange = () => figurtypWaehlen(f.typ);
    const text = document.createElement("span");
    text.textContent = f.name;
    label.append(eingabe, text);
    return label;
  };
  $("figurtyp-keiner").replaceChildren(pille({ typ: "", name: "Keiner", bild: "nur die Regler" }));
  for (const [i, id] of [[0, "a"], [1, "b"]]) {
    const satz = saetze[i];
    $(`figurtypen-${id}-titel`).textContent = satz?.titel || "";
    $(`figurtypen-${id}-titel`).hidden = !satz?.titel;
    $(`figurtypen-${id}`).replaceChildren(...(satz ? satz.typen.map(pille) : []));
    $(`figurtypen-${id}`).hidden = !satz;
  }
}

// ---------- Werte ändern ----------

// Wert auf eine ganze Zahl runden und in die Grenzen des Reglers zwingen
// Zusätzlich die mögliche Grenze bei widersprüchlichen Einstellungen (regler.js, moeglicherBereich):
// Der Regler bleibt dann an der Grenze stehen statt bis zum Anschlag zu gehen.
function begrenzt(schluessel, v) {
  const r = REGLER.find((x) => x.schluessel === schluessel);
  const { min, max } = r ? moeglicherBereich(zustand.regler, zustand.figurtyp, r) : zeilen[schluessel];
  if (schluessel === "geschlecht") {
    const stufe = geschlechtStufe(v);
    return stufe >= min && stufe <= max ? stufe : zustand.regler.geschlecht;
  }
  return Math.max(min, Math.min(max, Math.round(v)));
}

// Einen Regler setzen. Ändert sich das Geschlecht, passt die Auswahl der Figurtypen an.
function reglerSetzen(schluessel, v) {
  const vorher = zustand.regler.geschlecht;
  zustand.regler[schluessel] = begrenzt(schluessel, v);
  if (schluessel === "geschlecht" && vorher !== zustand.regler.geschlecht) figurtypenZeigen();
  aktualisieren();
}

// Regler „Gesamtumfang“: um wie viel er sich seit dem letzten Mal bewegt hat, um so viel
// werden alle Umfang-Regler gleichzeitig verschoben
function gesamtumfangSetzen(v) {
  const schritt = v - gesamtumfangVorher;
  gesamtumfangVorher = v;
  for (const [schluessel, gewicht] of Object.entries(GESAMTUMFANG)) {
    zustand.regler[schluessel] = begrenzt(schluessel, zustand.regler[schluessel] + schritt * gewicht);
  }
  aktualisieren();
}

// Figurtyp (z. B. „Sanduhr“) wählen oder abwählen; die Stärke bleibt erhalten, anfangs 60 %
function figurtypWaehlen(typ) {
  zustand.figurtyp = typ ? { typ, staerke: zustand.figurtyp?.staerke || 60 } : null;
  aktualisieren();
}

/**
 * Wunschwert in cm → Reglerstellung (ZENTIMETER.md 5, „Eingabe in cm“): Steigung aus messpunkte.json,
 * Regler verschieben, neu messen, bis die Abweichung unter 0,3 cm liegt.
 */
// Einfach erklärt: Man tippt z. B. „80 cm Taille“ ein. Die Funktion schätzt, wie weit der Regler
// dafür wandern muss, verschiebt ihn, misst nach und korrigiert, höchstens sechs Runden lang.
function zentimeterEingeben(schluessel, band, ziel) {
  if (!Number.isFinite(ziel) || !messpunkte) return;
  const r = REGLER.find((x) => x.schluessel === schluessel);
  const wirkung = messpunkte.wirkung_je_target_cm;
  for (let runde = 0; runde < 6; runde++) {
    cm = ansicht.messen(messpunkte);
    const fehlt = ziel - cm[band];
    if (Math.abs(fehlt) < 0.3) break;
    const v = zustand.regler[schluessel];
    // cm je Reglerschritt auf der Seite, auf der der Regler steht bzw. in die er sich bewegt
    const seiteMax = v > 0 || (v === 0 && fehlt * (wirkung[`max_${r.target}`]?.[band] || 0) > 0);
    const steigung = seiteMax ? (wirkung[`max_${r.target}`]?.[band] || 0) / 100 : -(wirkung[`min_${r.target}`]?.[band] || 0) / 100;
    if (Math.abs(steigung) < 1e-3) break;
    let neu = begrenzt(schluessel, v + fehlt / steigung);
    if (v !== 0 && Math.sign(neu) !== Math.sign(v) && neu !== 0) neu = 0; // erst bis neutral, dann die andere Seite
    if (neu === v) break;
    zustand.regler[schluessel] = neu;
    ansicht.setzeMorphWerte(morphs());
  }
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
  for (const [schluessel, z] of Object.entries(zeilen)) {
    if (z.auswahl) {
      const r = REGLER.find((x) => x.schluessel === schluessel);
      const bereich = moeglicherBereich(zustand.regler, zustand.figurtyp, r);
      for (const k of z.auswahl) {
        k.checked = Number(k.value) === zustand.regler[schluessel];
        k.disabled = Number(k.value) < bereich.min || Number(k.value) > bereich.max;
        k.parentElement.title = k.disabled ? "Geht mit den übrigen Einstellungen nicht (Körpergröße)" : "";
      }
      continue;
    }
    const v = schluessel === "gesamtumfang" ? gesamtumfangVorher
      : schluessel === "figurtyp_staerke" ? (zustand.figurtyp?.staerke ?? 0)
      : zustand.regler[schluessel];
    z.eingabe.value = v;
    z.eingabe.style.setProperty("--wert", `${((v - z.min) / (z.max - z.min)) * 100}%`);
    // Mögliche Grenze auf der Spur anzeigen: Bereiche außerhalb sind ausgegraut
    const r = z.regler;
    const frei = r && wirktAufGroesse(r) ? moeglicherBereich(zustand.regler, zustand.figurtyp, r) : { min: z.min, max: z.max };
    z.eingabe.style.setProperty("--frei-links", `${((frei.min - z.min) / (z.max - z.min)) * 100}%`);
    z.eingabe.style.setProperty("--frei-rechts", `${((frei.max - z.min) / (z.max - z.min)) * 100}%`);
    z.eingabe.closest(".regler-zeile").classList.toggle("an-grenze", frei.min > z.min || frei.max < z.max);
    z.wert.textContent = wertText(schluessel, v, z);
    z.ruecksetzen.hidden = v === 0 || schluessel === "figurtyp_staerke";
  }
  zeilen.figurtyp_staerke.eingabe.disabled = !zustand.figurtyp;
  speichern();
  if (!messungGeplant && messpunkte) {
    messungGeplant = true;
    requestAnimationFrame(() => { messungGeplant = false; masseZeigen(); });
  }
}

// Text neben dem Regler: „neutral“, „fülliger 40“, beim Alter „≈ 32 Jahre“, bei der Stärke „60 %“
function wertText(schluessel, v, z) {
  if (schluessel === "figurtyp_staerke") return `${v} %`;
  if (v === 0) return "neutral";
  return `${v < 0 ? z.links : z.rechts} ${Math.abs(v)}`;
}

const zahl = (x) => x.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

// Figur messen und die cm-Werte in die Felder an den Reglern und in die Übersicht schreiben
// (ein Feld, in das man gerade tippt, wird dabei nicht überschrieben)
function masseZeigen() {
  cm = ansicht.messen(messpunkte);
  // Feste Körpergröße: weicht die gemessene Größe von der Sollgröße ab (Rest der Näherung), nachregeln
  if (basisGroesse !== null) {
    const soll = basisGroesse + groesseDurchRegler(zustand.regler.koerpergroesse);
    for (let runde = 0; runde < 3; runde++) {
      const abweichung = cm.koerpergroesse - soll;
      if (Math.abs(abweichung) < 0.05) break;
      groessenKorrektur += abweichung;
      ansicht.setzeMorphWerte(morphs());
      cm = ansicht.messen(messpunkte);
    }
  }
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

/** Figur im Speicherformat: nur Reglerwerte ≠ 0, dazu Name, Figurtyp und regler_version. */
export function alsFigur() {
  return {
    name: zustand.name,
    regler_version: REGLER_VERSION,
    regler: Object.fromEntries(Object.entries(zustand.regler).filter(([, v]) => v !== 0)),
    figurtyp: zustand.figurtyp,
  };
}

// Entwurf im Browser merken (localStorage = kleiner Speicher im Browser, bleibt nach dem Schließen erhalten)
function speichern() {
  try { localStorage.setItem(SPEICHER_SCHLUESSEL, JSON.stringify(alsFigur())); } catch { /* privates Fenster o. Ä. */ }
}

// Gemerkten Entwurf beim Öffnen wieder laden; passt er nicht zur aktuellen Regler-Version, wird er ignoriert
function entwurfLaden() {
  try {
    const figur = figurUmrechnen(JSON.parse(localStorage.getItem(SPEICHER_SCHLUESSEL)));
    if (!figur) return;
    zustand.name = figur.name || zustand.name;
    for (const [schluessel, v] of Object.entries(figur.regler || {})) {
      if (schluessel in zustand.regler) zustand.regler[schluessel] = begrenzt(schluessel, v);
    }
    if (figur.figurtyp && FIGURTYPEN.some((f) => f.typ === figur.figurtyp.typ)) zustand.figurtyp = figur.figurtyp;
  } catch { /* kein oder kaputter Entwurf: Standardfigur */ }
}

// ---------- Start ----------

oberflaecheBauen();
entwurfLaden();
$("figur-name").value = zustand.name;
$("figur-name").addEventListener("input", (e) => { zustand.name = e.target.value.trim() || "Meine Figur"; speichern(); });
for (const knopf of document.querySelectorAll("[data-ansicht]")) knopf.onclick = () => ansicht.ansicht(knopf.dataset.ansicht);
figurtypenZeigen();
aktualisieren();

// Figur (GLB) und Messpunkte gleichzeitig laden (Promise.all wartet auf beides), dabei Fortschritt in % zeigen
try {
  const [, antwort] = await Promise.all([
    ansicht.laden((anteil) => ($("laden-text").textContent = `Avatar wird geladen … ${Math.round(anteil * 100)} %`)),
    fetch(MESSPUNKTE_URL),
  ]);
  messpunkte = await antwort.json();
  groessenWirkungSetzen(messpunkte.wirkung_je_target_cm);
  ansicht.setzeMorphWerte(morphWerte({}, null));
  basisGroesse = ansicht.messen(messpunkte).koerpergroesse;
  $("laden").hidden = true;
  aktualisieren();
} catch (fehler) {
  console.error(fehler);
  $("laden-text").textContent = "Der Avatar konnte nicht geladen werden. Läuft der Seiten-Server im Ordner Sharely_programm?";
}

// Für Tests und spätere Speicherung über die API
window.avatarKonfigurator = { zustand, alsFigur, reglerSetzen, morphWerte, figurtypWaehlen, zentimeterEingeben, messen: () => ansicht.messen(messpunkte) };
