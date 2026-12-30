// Gemeinsame Bausteine aller Seiten (Templates): Backend-Adresse, Beschriftungen, Symbole, Kopf- und Fußleiste.
// Aussehen nach den Desktop-Mockups (docs/mockups/desktop/).
// Später in React/Vue: Aufrufe → src/api/, Symbole/Kopf/Fußleiste → src/komponenten/.
//
// Für Einsteiger:
// - JavaScript (JS) ist die Programmiersprache, die im Browser läuft. Sie macht die Seiten lebendig:
//   Daten vom Backend holen, Listen anzeigen, auf Klicks reagieren.
// - Jede Seite (z. B. schrank.html) lädt zuerst diese Datei. Alles, was hier steht, können dann
//   alle Seiten benutzen, ohne es selbst noch einmal zu schreiben.
// - „const“ legt einen festen Wert an, „let“ einen veränderlichen, „function“ eine Funktion
//   (ein benanntes Stück Ablauf, das man immer wieder aufrufen kann).
// - „document“ ist die geladene Seite. Mit document.createElement(…) baut man neue Teile der
//   Seite, mit .append(…) hängt man sie ein. Das nennt man das „DOM“ (der Seitenaufbau als Baum).
// - „async“/„await“: Anfragen ans Backend dauern einen Moment. await wartet auf die Antwort,
//   ohne dass die Seite dabei einfriert.

// Lokal (python start.py) kommen die Seiten vom Seiten-Server auf Port 5173 und das Backend
// läuft auf 8000. Auf dem Server (Railway) liefert das Backend die Seiten selbst aus, dann
// geht alles an dieselbe Adresse (leerer Text = gleiche Adresse wie die Seite).
// (Schreibweise „bedingung ? a : b“ heißt: wenn die Bedingung stimmt, dann a, sonst b.)
const BACKEND = location.port === "5173" ? "http://localhost:8000" : "";
const API = `${BACKEND}/api`;
const MAX_BILD_MB = 10; // wie max_bild_mb im Backend; das Backend prüft trotzdem selbst

// Der angemeldete Nutzer (GET /nutzer/ich), einmal je Seite geladen. Ohne Anmeldung
// leitet api() zur Anmeldeseite weiter.
let ichLaden;
// „??=“ heißt: nur beim ersten Aufruf laden, danach dieselbe (schon laufende) Anfrage wiederverwenden
function ich() {
  return (ichLaden ??= holeJson("/nutzer/ich"));
}

/** Abmelden: Sitzung im Backend beenden, dann zur Anmeldeseite. Jeder Knopf oder Link
 *  mit data-abmelden macht das (Hauptmenü „Abmelden“, Profil „Nutzer wechseln“). */
async function abmelden() {
  try {
    await api("/nutzer/abmelden", { method: "POST" });
  } finally {
    location.href = "index.html";
  }
}
// Auf jeden Klick auf der Seite lauschen; war es ein Abmelden-Knopf, abmelden statt dem Link zu folgen
document.addEventListener("click", (e) => {
  if (!e.target.closest("[data-abmelden]")) return;
  e.preventDefault();
  abmelden();
});

// ---------- Wertelisten: was gespeichert wird (links) und was angezeigt wird (rechts) ----------

// Werte wie in Sharely_programm/backend/app/module/kleidung/schemas.py (ERM vom 20.10.2026)
const KLEIDUNGSARTEN = {
  shirts: "Shirts", tops: "Tops", blusen: "Blusen", hemden: "Hemden", pullover: "Pullover", hosen: "Hosen", shorts: "Shorts", roecke: "Röcke", kleider: "Kleider",
  jacken: "Jacken", schuhe: "Schuhe", socken: "Socken", bhs: "BHs", unterhosen: "Unterhosen", einteiler: "Einteiler", accessoires: "Accessoires",
};
// Anzeigename, wenn ein Teil keinen Namen hat
const KLEIDUNGSART_EINZAHL = {
  shirts: "Shirt", tops: "Top", blusen: "Bluse", hemden: "Hemd", pullover: "Pullover", hosen: "Hose", shorts: "Shorts", roecke: "Rock", kleider: "Kleid",
  jacken: "Jacke", schuhe: "Schuhe", socken: "Socken", bhs: "BH", unterhosen: "Unterhose", einteiler: "Einteiler", accessoires: "Accessoire",
};
const SAISONS = { fruehling: "Frühling", sommer: "Sommer", herbst: "Herbst", winter: "Winter", ganzjaehrig: "Ganzjährig" };
// Status eines Kleidungsstücks mit Beschriftung und Symbol (Reihenfolge = Reihenfolge der Anzeige)
const STATUS = [
  { wert: "im_schrank", text: "Eigenes", symbol: "haus" },
  { wert: "geliehen", text: "Geliehen", symbol: "links" },
  { wert: "verliehen", text: "Verliehen", symbol: "rechts" },
  { wert: "wunsch", text: "Wunschartikel", symbol: "stern" },
];
// Vorgegebene Kategorien laut ERM. Gespeichert werden später kategorie_ids aus der Collection kategorien;
// solange es das Modul dafür nicht gibt, zeigen die Seiten die Liste nur an.
const KATEGORIEN_VORGABE = [
  "Business", "Freizeit", "Abend", "Sport", "Party", "Urlaub", "Feiertage",
  "Winterkleidung", "Sommerkleidung", "Lieblingsteile", "Second Hand", "Geschenk",
];

// Farben mit Anzeigename und dem Farbton für den Farbkreis (#rrggbb = Farbcode aus Rot-, Grün-, Blau-Anteil)
const FARBEN = [
  { wert: "schwarz", text: "Schwarz", farbe: "#2b2b2b" },
  { wert: "weiss", text: "Weiß", farbe: "#ffffff" },
  { wert: "grau", text: "Grau", farbe: "#9a9a9a" },
  { wert: "beige", text: "Beige", farbe: "#e3d3b4" },
  { wert: "braun", text: "Braun", farbe: "#8b5a3c" },
  { wert: "rot", text: "Rot", farbe: "#c94040" },
  { wert: "rosa", text: "Rosa", farbe: "#eda5b4" },
  { wert: "orange", text: "Orange", farbe: "#ef8c3a" },
  { wert: "gelb", text: "Gelb", farbe: "#f0c63c" },
  { wert: "gruen", text: "Grün", farbe: "#4f9a58" },
  { wert: "blau", text: "Blau", farbe: "#3a72c4" },
  { wert: "dunkelblau", text: "Dunkelblau", farbe: "#2c3a5e" },
  { wert: "lila", text: "Lila", farbe: "#8a5bb5" },
  { wert: "bunt", text: "Bunt", farbe: "conic-gradient(#c94040, #f0c63c, #4f9a58, #3a72c4, #8a5bb5, #c94040)" },
];
// Material: höchstens eins (22.12.2026), gleiche Liste und Reihenfolge wie MATERIALIEN in wertelisten.py
const MATERIALIEN = {
  // Naturfasern
  baumwolle: "Baumwolle", leinen: "Leinen", wolle: "Wolle", kaschmir: "Kaschmir", seide: "Seide",
  // Chemiefasern
  polyester: "Polyester", polyamid: "Polyamid (Nylon)", elasthan: "Elasthan", acryl: "Acryl",
  viskose: "Viskose", modal: "Modal", lyocell: "Lyocell",
  // Stoffarten
  jeans: "Jeans (Denim)", cord: "Cord", samt: "Samt", satin: "Satin", fleece: "Fleece", spitze: "Spitze",
  // Leder und Ähnliches
  leder: "Leder", wildleder: "Wildleder", kunstleder: "Kunstleder", kunstpelz: "Kunstpelz",
  daunen: "Daunen", gummi: "Gummi", sonstiges: "Sonstiges",
};
// Die 24 Messbänder der Avatar-GLB (docs/avatar/messpunkte.json), Reihenfolge von oben nach unten
const MESSPUNKTE = {
  "neck-circ": "Halsumfang", "neck-height": "Halslänge", "shoulder-dist": "Schulterbreite (eine Seite)",
  "schulterbreite_ruecken": "Schulterbreite (über den Rücken)", "armlaenge": "Armlänge",
  "frontchest-dist": "Brustbreite vorn", "bust-circ": "Brustumfang", "underbust-circ": "Unterbrustumfang",
  "upperarm-circ": "Oberarmumfang", "upperarm-length": "Oberarmlänge", "lowerarm-length": "Unterarmlänge",
  "wrist-circ": "Handgelenkumfang", "napetowaist-dist": "Rückenlänge", "waist-circ": "Taillenumfang",
  "waisttohip-dist": "Abstand Taille bis Hüfte", "hips-circ": "Hüftumfang", "schrittlaenge": "Schrittlänge (Innenbein)",
  "upperleg-height": "Oberschenkellänge", "thigh-circ": "Oberschenkelumfang", "knee-circ": "Knieumfang",
  "lowerleg-height": "Unterschenkellänge", "calf-circ": "Wadenumfang", "ankle-circ": "Knöchelumfang",
  "fusslaenge": "Fußlänge",
};

// ---------- Symbole ----------

// Alle Symbole (Herz, Schloss, Pfeile …) sind kleine Vektorgrafiken (SVG): eine Zeichenanweisung
// aus Linien und Kreisen statt eines Bildes. Sie bleiben in jeder Größe scharf und nehmen die
// Textfarbe an (currentColor). svg(...) baut den gemeinsamen Rahmen, darin steht nur die Zeichnung.
const svg = (inhalt, groesse = 18) =>
  `<svg width="${groesse}" height="${groesse}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inhalt}</svg>`;
// Benutzung auf den Seiten: SYMBOL.herz oder in HTML <span data-symbol="herz"></span>
const SYMBOL = {
  zurueck: svg('<path d="m15 5-7 7 7 7"/>'),
  weiter: svg('<path d="m9 5 7 7-7 7"/>', 16),
  unten: svg('<path d="m5 9 7 7 7-7"/>'),
  herz: svg('<path d="M12 20s-7.5-4.6-7.5-10A4.2 4.2 0 0 1 12 7.4 4.2 4.2 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10Z"/>'),
  herzVoll: '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7.5-4.6-7.5-10A4.2 4.2 0 0 1 12 7.4 4.2 4.2 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10Z" fill="#e05545"/></svg>',
  schloss: svg('<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>'),
  haken: svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>', 16),
  ok: svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),
  plus: svg('<path d="M12 5v14M5 12h14"/>', 20),
  filter: svg('<path d="M4 7h16M7 12h10M10 17h4"/>'),
  schliessen: svg('<path d="m6 6 12 12M18 6 6 18"/>'),
  haus: svg('<path d="M4 11 12 4l8 7v9H4Z"/>'),
  schrank: svg('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M12 3v18M10 11v2M14 11v2"/>'),
  buegel: svg('<path d="M12 7.5a2 2 0 1 1 2-2c0 1.2-2 1.6-2 3l8.6 6.4a1.2 1.2 0 0 1-.7 2.1H4.1a1.2 1.2 0 0 1-.7-2.1L12 8.5"/>'),
  links: svg('<path d="M19 12H5m6-6-6 6 6 6"/>'),
  rechts: svg('<path d="M5 12h14m-6-6 6 6-6 6"/>'),
  tausch: svg('<path d="M5 8h13l-3-3M19 16H6l3 3"/>'),
  stern: svg('<path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.8Z"/>'),
  ruecksetzen: svg('<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3M4.5 4v4h4"/>'),
  lupe: svg('<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/>', 20),
  zahnrad: svg('<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>', 20),
  kamera: svg('<path d="M4 8h3l2-2.5h6L17 8h3v11H4Z"/><circle cx="12" cy="13" r="3.5"/>'),
  hochladen: svg('<path d="M12 15V4m-4.5 4.5L12 4l4.5 4.5M5 15v4h14v-4"/>'),
  kalender: svg('<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/>', 16),
  etikett: svg('<path d="M3.5 12V4.5h7.5l9 9-7.5 7.5Z"/><circle cx="8" cy="8.5" r="1.2"/>', 16),
  senden: svg('<path d="M21 3 10 14M21 3l-7 18-4-7-7-4Z"/>'),
  muell: svg('<path d="M4 7h16M9 7V4h6v3M6.5 7l1 13h9l1-13"/>'),
  stift: svg('<path d="m4 20 1-4.5L16 4.5l3.5 3.5L8.5 19Z"/>'),
  person: svg('<circle cx="12" cy="8" r="4"/><path d="M4.5 21a7.5 7.5 0 0 1 15 0"/>'),
  personPlus: svg('<circle cx="10" cy="8" r="4"/><path d="M3 21a7 7 0 0 1 14 0M19 8v6M16 11h6"/>'),
  personWechsel: svg('<circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0M17 6h5m-2-2 2 2-2 2"/>'),
  anprobieren: svg('<circle cx="12" cy="4.5" r="2"/><path d="M8 21v-6.5L6 9.5l6-2.5 6 2.5-2 5V21M12 7v14"/>'),
  abmelden: svg('<path d="M10 4H5v16h5M14 8l4 4-4 4M18 12H9"/>'),
  brief: svg('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6 8.5 7 8.5-7"/>'),
  lineal: svg('<rect x="2.5" y="8" width="19" height="8" rx="1.5"/><path d="M6.5 8v3M10 8v4M13.5 8v3M17 8v4"/>'),
  auge: svg('<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>', 20),
  sperren: svg('<circle cx="12" cy="12" r="8"/><path d="m6.5 6.5 11 11"/>'),
  mehr: svg('<circle cx="5" cy="12" r=".8"/><circle cx="12" cy="12" r=".8"/><circle cx="19" cy="12" r=".8"/>'),
  ausdehnen: svg('<path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/>'),
  geschenk: svg('<rect x="4" y="9" width="16" height="11" rx="1.5"/><path d="M3 9h18M12 9v11M12 9S10.5 4 8 4.5 7.5 9 12 9Zm0 0s1.5-5 4-4.5S16.5 9 12 9Z"/>'),
  info: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 7.8v.2"/>'),
  warnung: svg('<path d="M12 4 2.8 19.5h18.4Z"/><path d="M12 10v4.5M12 17v.2"/>'),
  update: svg('<path d="M12 4v11m-4.5-4.5L12 15l4.5-4.5M5 19.5h14"/>'),
  freunde: svg('<circle cx="9" cy="8" r="3.5"/><circle cx="17" cy="9" r="2.8"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M15 14.5a5 5 0 0 1 6.5 4.8"/>'),
};

// ---------- Bausteine für die Seiten ----------

/** <dialog> verdrahten: Knöpfe mit data-schliessen und ein Klick neben das Fenster schließen es. */
// (<dialog> ist ein Fenster, das sich über die Seite legt, z. B. „Kleidung filtern“.)
function fensterVerdrahten(fenster) {
  for (const el of fenster.querySelectorAll("[data-schliessen]")) el.onclick = (e) => { e.preventDefault(); fenster.close(); };
  fenster.addEventListener("click", (e) => { if (e.target === fenster) fenster.close(); });
}

/** Foto groß ansehen (Wunsch Manuel, 08.12.2026): Ein Tippen aufs Bild oder auf den Knopf unten rechts öffnet es
 *  bildschirmfüllend in einem <dialog>. Schließen per Kreuz, Tippen aufs Bild oder Esc. Auf dem Handy lässt sich
 *  das Bild dort mit zwei Fingern weiter vergrößern. */
function bildVergroessern(img) {
  const oeffnen = () => {
    let fenster = document.getElementById("bildansicht");
    if (!fenster) {
      fenster = document.createElement("dialog");
      fenster.id = "bildansicht";
      fenster.className = "bildansicht";
      fenster.innerHTML = `<button type="button" class="symbolknopf" aria-label="Schließen">${SYMBOL.schliessen}</button><img alt="">`;
      // Jeder Klick im Fenster (Kreuz, Bild oder Rand) schließt es wieder
      fenster.addEventListener("click", () => fenster.close());
      document.body.append(fenster);
    }
    const gross = fenster.querySelector("img");
    gross.src = img.src;
    gross.alt = img.alt;
    fenster.showModal();
  };
  img.classList.add("vergroesserbar");
  img.addEventListener("click", oeffnen);
  // Sichtbarer Knopf, damit man auf dem Handy merkt, dass das Foto größer geht
  const knopf = document.createElement("button");
  knopf.type = "button";
  knopf.className = "bild-gross-knopf";
  knopf.setAttribute("aria-label", "Foto groß ansehen");
  knopf.innerHTML = SYMBOL.ausdehnen;
  knopf.addEventListener("click", oeffnen);
  img.after(knopf);
}

/** Bestätigungsfenster im Stil der Mockup-Fenster statt des grauen confirm() vom Browser
 *  (Wunsch Katha, 08.12.2026). Gibt ein Promise zurück: true = bestätigt, false = abgebrochen
 *  (Abbrechen, ✕, Esc oder Klick neben das Fenster). Benutzung:
 *    if (!(await bestaetigen({ titel: "Outfit löschen?", text: "…", ja: "Löschen" }))) return;
 *  Das Fenster wird jedes Mal neu gebaut und danach wieder entfernt; es legt sich auch über
 *  ein schon offenes Fenster (z. B. die Outfit-Details). */
function bestaetigen({ titel, text, ja = "Löschen", symbol = "muell" }) {
  return new Promise((fertig) => {
    const fenster = document.createElement("dialog");
    fenster.className = "blatt bestaetigen-fenster";
    fenster.setAttribute("aria-labelledby", "bestaetigen-titel");
    fenster.innerHTML = `
      <header class="blatt-kopf">
        <h2 id="bestaetigen-titel">${SYMBOL[symbol] || ""}<span></span></h2>
        <button type="button" class="symbolknopf" data-schliessen aria-label="Schließen">${SYMBOL.schliessen}</button>
      </header>
      <div class="blatt-inhalt"><p></p></div>
      <footer class="blatt-fuss">
        <button type="button" class="knopf-rand" data-schliessen>Abbrechen</button>
        <button type="button" class="knopf-rot" data-ja>${SYMBOL[symbol] || ""}<span></span></button>
      </footer>`;
    // Texte mit textContent einsetzen, damit z. B. ein Outfit-Name nie als HTML gelesen wird
    fenster.querySelector("h2 span").textContent = titel;
    fenster.querySelector(".blatt-inhalt p").textContent = text;
    fenster.querySelector("[data-ja] span").textContent = ja;
    let ergebnis = false;
    fenster.querySelector("[data-ja]").onclick = () => { ergebnis = true; fenster.close(); };
    fensterVerdrahten(fenster); // Abbrechen, ✕ und Klick daneben schließen
    // „close“ kommt bei jedem Schließen (auch Esc): Antwort geben und Fenster wegräumen
    fenster.addEventListener("close", () => { fenster.remove(); fertig(ergebnis); });
    document.body.append(fenster);
    fenster.showModal();
    fenster.querySelector("[data-schliessen].knopf-rand").focus(); // Enter löscht nicht aus Versehen
  });
}

/** Foto mit der Kamera des Laptops oder PCs aufnehmen (Fehler gefunden 22.12.2026: am Desktop ging
 *  „Foto aufnehmen“ nicht). Warum ein eigenes Fenster? Ein Datei-Feld mit capture öffnet nur auf dem
 *  Handy die Kamera; Desktop-Browser ignorieren capture und zeigen bloß die Dateiauswahl. Darum holen
 *  wir uns das Kamerabild hier selbst über getUserMedia (geht nur über https oder localhost; der Browser
 *  fragt beim ersten Mal, ob die Seite die Kamera benutzen darf).
 *  Gibt ein Promise zurück: eine JPEG-Datei, "datei" (lieber eine Datei wählen) oder null (abgebrochen).
 *    const foto = await kameraFoto({ titel: "Kleidungsstück fotografieren" });
 *  Das Foto wird nicht gespiegelt gespeichert, damit z. B. Schrift auf einem Shirt lesbar bleibt;
 *  nur die Vorschau einer Selfie-Kamera ist gespiegelt, wie man es vom Spiegel kennt. */
function kameraFoto({ titel = "Foto aufnehmen" } = {}) {
  return new Promise((fertig) => {
    const fenster = document.createElement("dialog");
    fenster.className = "blatt schmal";
    fenster.setAttribute("aria-labelledby", "kamerafoto-titel");
    fenster.innerHTML = `
      <header class="blatt-kopf">
        <h2 id="kamerafoto-titel">${SYMBOL.kamera}<span></span></h2>
        <button type="button" class="symbolknopf" data-schliessen aria-label="Kamera schließen">${SYMBOL.schliessen}</button>
      </header>
      <div class="blatt-inhalt">
        <div class="kamera-buehne breit">
          <video autoplay playsinline muted></video>
          <img alt="Aufgenommenes Foto" hidden>
          <p hidden></p>
        </div>
      </div>
      <footer class="blatt-fuss">
        <button type="button" class="knopf-rand" data-zweit>Abbrechen</button>
        <button type="button" class="knopf" data-haupt><span>${SYMBOL.kamera}</span> <span>Auslösen</span></button>
      </footer>`;
    fenster.querySelector("h2 span").textContent = titel;
    const buehne = fenster.querySelector(".kamera-buehne");
    const video = fenster.querySelector("video");
    const aufnahme = fenster.querySelector("img");
    const hinweis = fenster.querySelector(".kamera-buehne p");
    const haupt = fenster.querySelector("[data-haupt]");
    const zweit = fenster.querySelector("[data-zweit]");
    let strom = null;      // laufende Kamera
    let foto = null;       // aufgenommenes Foto (Datei)
    let ergebnis = null;   // was am Ende zurückgegeben wird

    // Drei Zustände wie beim Profilbild: "live" (Auslösen), "foto" (Übernehmen/Nochmal),
    // "hinweis" (keine Kamera möglich: Erklärung und „Bild aus Datei wählen“)
    function zustand(art, text) {
      video.hidden = art !== "live";
      aufnahme.hidden = art !== "foto";
      hinweis.hidden = art !== "hinweis";
      buehne.classList.toggle("ohne-rahmen", art === "hinweis");
      if (text) hinweis.textContent = text;
      haupt.lastElementChild.textContent = { live: "Auslösen", foto: "Übernehmen", hinweis: "Bild aus Datei wählen" }[art];
      haupt.firstElementChild.innerHTML = SYMBOL[{ live: "kamera", foto: "ok", hinweis: "hochladen" }[art]];
      haupt.disabled = false;
      zweit.textContent = art === "foto" ? "Nochmal" : "Abbrechen";
    }

    function kameraAus() {
      if (strom) strom.getTracks().forEach((spur) => spur.stop()); // Kamera-Licht geht aus
      strom = null;
    }

    async function kameraAn() {
      foto = null;
      if (!navigator.mediaDevices?.getUserMedia) {
        return zustand("hinweis", "Dieser Browser erlaubt hier keinen Kamerazugriff. Du kannst stattdessen ein Bild aus einer Datei wählen.");
      }
      haupt.disabled = true;
      try {
        // "environment" = Rückkamera, falls es eine gibt; ein Laptop nimmt einfach seine Webcam
        strom = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
          audio: false,
        });
        video.srcObject = strom;
        // Nur eine Rückkamera wird nicht gespiegelt; Webcams zeigen ihr Bild wie ein Spiegel
        const richtung = strom.getVideoTracks()[0]?.getSettings().facingMode;
        video.classList.toggle("gespiegelt", richtung !== "environment");
        zustand("live");
      } catch (fehler) {
        const text = fehler.name === "NotAllowedError"
          ? "Der Zugriff auf die Kamera wurde nicht erlaubt. Du kannst ihn in den Browser-Einstellungen (Schloss-Symbol neben der Adresse) freigeben oder ein Bild aus einer Datei wählen."
          : "Es wurde keine Kamera gefunden oder sie wird gerade von einem anderen Programm benutzt.";
        zustand("hinweis", text);
      }
    }

    // Das aktuelle Kamerabild in eine unsichtbare Zeichenfläche (canvas) malen und als JPEG speichern
    function ausloesen() {
      if (!video.videoWidth) return; // Kamera liefert noch kein Bild
      const leinwand = Object.assign(document.createElement("canvas"), { width: video.videoWidth, height: video.videoHeight });
      leinwand.getContext("2d").drawImage(video, 0, 0);
      leinwand.toBlob((blob) => {
        foto = new File([blob], "kamera.jpg", { type: "image/jpeg" });
        aufnahme.src = URL.createObjectURL(foto);
        kameraAus();
        zustand("foto");
      }, "image/jpeg", 0.9);
    }

    haupt.onclick = () => {
      if (!video.hidden) return ausloesen();
      ergebnis = foto || "datei"; // Übernehmen oder (im Hinweis-Zustand) lieber eine Datei
      fenster.close();
    };
    zweit.onclick = () => (foto ? kameraAn() : fenster.close());
    fensterVerdrahten(fenster); // ✕ und Klick neben das Fenster schließen
    // „close“ kommt bei jedem Schließen (auch Esc): Kamera aus, Antwort geben, Fenster wegräumen
    fenster.addEventListener("close", () => {
      kameraAus();
      if (aufnahme.src) URL.revokeObjectURL(aufnahme.src);
      fenster.remove();
      fertig(ergebnis);
    });
    document.body.append(fenster);
    fenster.showModal();
    kameraAn();
  });
}

/** „Lenas“, „Jonas’“: Vorname im Genitiv für Titel wie „Lenas Kleiderschrank“. */
// Endet der Vorname auf s, ß, x oder z, kommt nur ein Apostroph dran, sonst ein „s“.
function genitiv(name) {
  const vorname = name.split(" ")[0];
  return /[sßxz]$/i.test(vorname) ? `${vorname}’` : `${vorname}s`;
}

/** Kopfzeile wie in den Mockups: Logo mit SHARELY links, Seitentitel mittig, Nutzer rechts.
 *  titel: Text oder Funktion (nutzer) => Text oder Node, z. B. für „Hallo …!“.
 *  Lädt den Nutzer; ohne Anmeldung geht es damit auf jeder inneren Seite zur Anmeldung. */
function seitenkopf(titel) {
  // Die Kopfzeile als HTML-Text bauen und ganz oben in <main> einsetzen
  const kopf = document.createElement("header");
  kopf.className = "seitenkopf";
  kopf.innerHTML = `
    <a class="marke-klein" href="hauptmenue.html" aria-label="Sharely – zum Hauptmenü">
      <span class="logo-kachel"><img src="../../assets/branding/sharely-logo.png" alt=""></span>
      <span class="wortmarke">SHARELY</span>
    </a>
    <h1></h1>
    <a class="nutzer-chip" href="profil.html" aria-label="Mein Profil"><span class="initiale"></span><span class="name"></span></a>`;
  if (typeof titel === "string") kopf.querySelector("h1").textContent = titel;
  document.querySelector("main").prepend(kopf);
  tableiste();
  // Sobald das Profil vom Backend da ist: Name und Profilbild rechts oben eintragen
  ich()
    .then((nutzer) => {
      if (typeof titel === "function") {
        // Die Funktion darf Text liefern oder fertige Elemente (Node), z. B. „Hallo“ und Name getrennt
        const inhalt = titel(nutzer);
        if (inhalt instanceof Node) kopf.querySelector("h1").replaceChildren(inhalt);
        else kopf.querySelector("h1").textContent = inhalt;
      }
      kopf.querySelector(".name").textContent = nutzer.nutzername;
      return profilbildEinsetzen(kopf.querySelector(".initiale"), nutzer.profilbild_url);
    })
    .catch(() => {}); // ohne Backend bleibt der Kopf ohne Namen
}

/** Profilbild in einen Kreis (.initiale) setzen; ohne Bild steht dort der Anfangsbuchstabe.
 *  url: schon bekannte Adresse (nach dem Hochladen), sonst wird das Profil geladen. */
async function profilbildEinsetzen(kreis, url) {
  const nutzer = await ich();
  if (url === undefined) url = nutzer.profilbild_url;
  if (!url) {
    kreis.textContent = nutzer.nutzername[0].toUpperCase();
    return;
  }
  const img = Object.assign(document.createElement("img"), { src: BACKEND + url, alt: "" });
  kreis.replaceChildren(img);
}

/** Tab-Leiste unten auf Handy und Tablet (Mockups docs/mockups/handy/ und /tablet/). Am Desktop
 *  blendet stil.css sie aus. Kommt mit seitenkopf() auf jede innere Seite. Der Tab der aktuellen
 *  Seite ist hervorgehoben; Seiten, die zu keinem Tab gehören, heben keinen hervor. */
// Die Tabs: Beschriftung, Symbol, Ziel und auf welchen Seiten der Tab als „aktiv“ gilt.
// „nur“ (Wunsch Katha, 01.12.2026): Auf dem Handy steht an vierter Stelle „Freunde“, auf dem
// Tablet „Nachrichten“. Beide Tabs werden gebaut, stil.css blendet je nach Breite einen aus
// (Klassen tab-nur-handy / tab-nur-tablet). Die Neuigkeiten erreicht man am Handy über Profil → News.
const TABS = [
  { text: "Start", symbol: "haus", href: "hauptmenue.html", seiten: ["hauptmenue.html"] },
  { text: "Schrank", textLang: "Kleiderschrank", symbol: "schrank", href: "schrank.html",
    seiten: ["schrank.html", "kleidung-hochladen.html", "kleidungsstueck.html"] },
  { text: "Garderobe", symbol: "buegel", href: "outfits.html",
    seiten: ["outfits.html", "outfit-erstellen.html", "avatar-konfigurator.html"] },
  { text: "Nachrichten", symbol: "brief", href: "nachrichten.html", seiten: ["nachrichten.html"], nur: "tablet" },
  { text: "Freunde", symbol: "freunde", href: "freunde.html",
    seiten: ["freunde.html", "freund-schrank.html", "freund-garderobe.html"], nur: "handy" },
  { text: "Profil", symbol: "person", href: "profil.html", seiten: ["profil.html"] },
];

function tableiste() {
  // Name der aktuellen Seite aus der Adresse (z. B. "schrank.html")
  const seite = location.pathname.split("/").pop() || "hauptmenue.html";
  const leiste = document.createElement("nav");
  leiste.className = "tableiste";
  leiste.setAttribute("aria-label", "Hauptnavigation");
  // Für jeden Tab einen Link mit Symbol und Text bauen
  for (const tab of TABS) {
    const link = document.createElement("a");
    link.href = tab.href;
    if (tab.nur) link.classList.add(`tab-nur-${tab.nur}`);
    if (tab.seiten.includes(seite)) link.setAttribute("aria-current", "page");
    link.innerHTML = SYMBOL[tab.symbol];
    const text = document.createElement("span");
    text.className = "kurz";
    text.textContent = tab.text;
    link.append(text);
    if (tab.textLang) {
      const lang = document.createElement("span");
      lang.className = "lang";
      lang.textContent = tab.textLang;
      text.classList.add("mit-lang");
      link.append(lang);
    }
    // Zahl am Tab „Nachrichten“ (Tablet): offene Anfragen, auf die man antworten muss (live, 22.12.2026)
    // + ungelesene Neuigkeiten (noch aus beispieldaten.js, nur auf Seiten, die sie laden).
    // Am Tab „Freunde“ (Handy, dort stehen die Anfragen): nur die offenen Anfragen.
    if (tab.href === "nachrichten.html" || tab.href === "freunde.html") {
      const news = tab.href === "nachrichten.html" && typeof NEUIGKEITEN_BEISPIEL !== "undefined"
        ? NEUIGKEITEN_BEISPIEL.filter((n) => !n.gelesen).length : 0;
      offeneAnfragen().then(({ erhalten }) => {
        const neu = erhalten.length + news;
        if (neu) link.insertAdjacentHTML("beforeend", `<span class="tab-zahl" aria-label="${neu} neu">${neu}</span>`);
      });
    }
    leiste.append(link);
  }
  document.body.append(leiste);
  document.body.classList.add("mit-tableiste");
}

/** Leiste am Seitenende mit großen Knöpfen (Mockups: „Hauptmenü“, „Garderobe“ …).
 *  knoepfe: [{ text, symbol, href | onclick, art: "" | "dunkel" | "rand" }] */
function fussleiste(knoepfe) {
  const leiste = document.createElement("nav");
  leiste.className = "fussleiste";
  for (const { text, symbol, href, onclick, art = "", id } of knoepfe) {
    // Mit Ziel (href) wird es ein Link, sonst ein Knopf, der beim Klick onclick ausführt
    const knopf = document.createElement(href ? "a" : "button");
    if (href) knopf.href = href;
    else { knopf.type = "button"; knopf.onclick = onclick; }
    if (id) knopf.id = id;
    knopf.className = `knopf ${art}`;
    // Reine Navigationsknöpfe, die genauso in der Tab-Leiste stehen (gleiches Ziel und Symbol, z. B. „Hauptmenü“),
    // blendet stil.css auf Handy/Tablet aus. „Abbrechen“ → outfits.html bleibt, weil es ein anderes Symbol hat.
    // Tabs mit „nur“ zählen nicht, weil sie nicht auf Handy UND Tablet in der Leiste stehen.
    if (TABS.some((t) => !t.nur && t.href === href && t.symbol === symbol)) knopf.classList.add("wie-tab");
    knopf.innerHTML = SYMBOL[symbol] || "";
    knopf.append(` ${text}`);
    leiste.append(knopf);
  }
  document.querySelector("main").append(leiste);
}

/** Offene Leih- und Geschenkanfragen ({erhalten, gesendet}) aus GET /api/verleihen/anfragen, je Seite nur
 *  einmal geladen (Tab-Zahl, Hauptmenü, Nachrichten, Freunde). Ohne Anmeldung oder bei Fehlern: leer. */
let _offeneAnfragen = null;
function offeneAnfragen(neu = false) {
  if (neu || !_offeneAnfragen) {
    _offeneAnfragen = api("/verleihen/anfragen", { weiterleiten: false })
      .then((a) => (a.ok ? a.json() : { erhalten: [], gesendet: [] }))
      .catch(() => ({ erhalten: [], gesendet: [] }));
  }
  return _offeneAnfragen;
}

/** Karte für eine Geschenkanfrage, auf die man antworten muss (Nachrichten-Seite und, auf dem Handy,
 *  Freunde-Seite), live seit 22.12.2026. a: Eintrag aus GET /api/verleihen/anfragen („erhalten“).
 *  Zwei Fälle: Ein Freund wünscht sich ein eigenes Teil (angefragt_von = empfaenger), oder ein Freund
 *  möchte dir ein Teil schenken (angefragt_von = besitzer). „Annehmen“/„Ablehnen“ gehen ans Backend;
 *  danach ruft die Karte fertig(text, art) auf (art „ok“ oder „fehler“), die Seite lädt neu und zeigt den Text. */
function leihanfrageKarte(a, fertig) {
  const karte = document.createElement("article");
  karte.className = "anfrage-karte";
  const wunsch = a.angefragt_von === "empfaenger";           // Freund möchte MEIN Teil
  const person = wunsch ? a.empfaenger : a.besitzer;         // wer gefragt hat
  const teil = titelVon(a.teil);
  karte.innerHTML = `
    <span class="initiale ${tonVon(person.id)}"></span>
    <div class="text"><strong></strong><span></span><small></small></div>
    <span class="typ-marke ${a.typ}">${SYMBOL.geschenk} Geschenk</span>
    <div class="aktionen">
      <span class="teil"><span class="mini-kachel ${tonVon(a.teil.id)}"><img alt=""></span><span class="teil-name"></span></span>
      <button type="button" class="knopf">Annehmen</button>
      <button type="button" class="knopf-rand">Ablehnen</button>
    </div>`;
  // Namen und Texte per textContent, damit sie nie als HTML gelesen werden
  karte.querySelector(".initiale").textContent = person.nutzername[0].toUpperCase();
  karte.querySelector("strong").textContent = person.nutzername;
  karte.querySelector(".text span").textContent = wunsch
    ? `möchte „${teil}“ von dir geschenkt bekommen${a.notiz ? ` · „${a.notiz}“` : ""}`
    : `möchte dir „${teil}“ schenken${a.notiz ? ` · „${a.notiz}“` : ""}`;
  karte.querySelector("small").textContent = new Date(a.angefragt_am).toLocaleDateString("de-DE");
  karte.querySelector(".teil-name").textContent = teil;
  const img = karte.querySelector(".mini-kachel img");
  img.src = bildUrl(a.teil);
  img.onerror = () => { img.parentElement.innerHTML = SYMBOL.buegel; };

  async function antworten(annehmen) {
    if (annehmen && wunsch && !(await bestaetigen({ titel: "Wirklich verschenken?", symbol: "geschenk", ja: "Verschenken",
      text: `„${teil}“ gehört danach ${person.nutzername} und verschwindet aus deinem Schrank und deinen Outfits.` }))) return;
    for (const k of karte.querySelectorAll("button")) k.disabled = true;
    try {
      const antwort = await api(`/verleihen/anfragen/${encodeURIComponent(a.id)}/${annehmen ? "annehmen" : "ablehnen"}`, { method: "POST" });
      if (!antwort.ok) throw new Error(fehlerText(await antwort.json()));
      fertig(!annehmen ? `Anfrage von ${person.nutzername} abgelehnt.`
        : wunsch ? `„${teil}“ gehört jetzt ${person.nutzername}.`
        : `„${teil}“ gehört jetzt dir und ist in deinem Kleiderschrank.`, "ok");
    } catch (fehler) {
      fertig(fehler.message, "fehler");
    }
  }
  karte.querySelector(".knopf").onclick = () => antworten(true);
  karte.querySelector(".knopf-rand").onclick = () => antworten(false);
  return karte;
}

/** Symbole in Platzhalter-Elemente setzen: <span data-symbol="zurueck"></span> */
function symboleEinsetzen(wurzel = document) {
  for (const el of wurzel.querySelectorAll("[data-symbol]")) el.innerHTML = SYMBOL[el.dataset.symbol];
}
// Sobald die Seite fertig geladen ist („DOMContentLoaded“), alle Symbol-Platzhalter füllen
document.addEventListener("DOMContentLoaded", () => symboleEinsetzen());

/** Auswahl-Pillen in den Container mit der id `ziel` setzen (Hinzufügen, Filter im Schrank).
 *  werte: { wert: Beschriftung }, typ: "radio" oder "checkbox". */
// radio = genau eine Auswahl möglich, checkbox = mehrere Kästchen ankreuzbar
function pillen(ziel, name, werte, typ) {
  const box = document.getElementById(ziel);
  for (const [wert, text] of Object.entries(werte)) {
    const label = document.createElement("label");
    const eingabe = document.createElement("input");
    Object.assign(eingabe, { type: typ, name, value: wert });
    const span = document.createElement("span");
    span.textContent = text;
    label.append(eingabe, span);
    box.append(label);
  }
}

/** Farbkreise als Auswahl (Filter: mehrere, Hinzufügen: einer). */
function farbkreise(ziel, name, typ) {
  const box = document.getElementById(ziel);
  for (const { wert, text, farbe } of FARBEN) {
    const label = document.createElement("label");
    label.title = text;
    const eingabe = Object.assign(document.createElement("input"), { type: typ, name, value: wert });
    eingabe.setAttribute("aria-label", text);
    const kreis = document.createElement("span");
    kreis.style.background = farbe;
    label.append(eingabe, kreis);
    box.append(label);
  }
}

// ---------- Mit dem Backend sprechen ----------

/** GET ans Backend; wirft bei Fehlern eine Meldung, die man direkt anzeigen kann. */
/** Aufruf ans Backend mit dem Sitzungs-Cookie (credentials). Antwortet das Backend mit 401
 *  (nicht angemeldet), geht es zur Anmeldeseite; weiterleiten: false schaltet das ab
 *  (Anmeldeseite selbst, dort heißt 401 „Passwort falsch“). */
// fetch(...) ist der eingebaute Befehl des Browsers, um eine Adresse abzufragen.
// „throw new Error(...)“ meldet einen Fehler, den die aufrufende Seite abfangen und anzeigen kann.
async function api(pfad, { weiterleiten = true, ...optionen } = {}) {
  let antwort;
  try {
    antwort = await fetch(`${API}${pfad}`, { credentials: "include", ...optionen });
  } catch {
    throw new Error("Keine Verbindung zum Backend. Läuft es auf Port 8000?");
  }
  if (antwort.status === 401 && weiterleiten) {
    location.href = "index.html";
    throw new Error("Bitte melde dich an.");
  }
  // 500er: Das Backend schickt dann nur Text, kein JSON (z. B. wenn Atlas nicht erreichbar ist)
  if (antwort.status >= 500) {
    throw new Error(`Das Backend hat einen Fehler gemeldet (${antwort.status}). Ist die Datenbank erreichbar? Bitte gleich noch einmal versuchen.`);
  }
  return antwort;
}

// Daten vom Backend holen und gleich als JavaScript-Objekt zurückgeben.
// JSON ist das Textformat, in dem Backend und Browser Daten austauschen, z. B. {"name": "Shirt"}.
async function holeJson(pfad) {
  const antwort = await api(pfad);
  const inhalt = await antwort.json();
  if (!antwort.ok) throw new Error(fehlerText(inhalt));
  return inhalt;
}

/** Fehlerantwort des Backends ({"detail": …}) als lesbarer Text. */
function fehlerText(inhalt) {
  if (typeof inhalt.detail === "string") return inhalt.detail;
  if (Array.isArray(inhalt.detail)) {
    return inhalt.detail.map((f) => `${f.loc.at(-1)}: ${f.msg.replace(/^Value error, /, "")}`).join("\n");
  }
  return "Unbekannter Fehler.";
}

// Meldung in einem Kasten anzeigen; art "ok" = grün (hat geklappt), "fehler" = rot
function zeigeMeldung(el, text, art) {
  el.textContent = text;
  el.className = `meldung ${art}`;
}

// ---------- Kleidungsstücke anzeigen ----------

/** Anzeigename eines Kleidungsstücks: der Name, ohne Namen die Kleidungsart („Jacke“). */
function titelVon(k) {
  return k.name || KLEIDUNGSART_EINZAHL[k.kleidungsart] || k.kleidungsart;
}

// Vollständige Adresse des Fotos eines Kleidungsstücks
function bildUrl(k) {
  return BACKEND + k.bild_url;
}

/** Pastellton der Kachel wie in den Mockups, fest je Teil (aus der id berechnet). */
// Die Buchstaben der id werden zu einer Zahl zusammengezählt; der Rest beim Teilen durch 5
// wählt einen der fünf Töne. So hat dasselbe Teil immer dieselbe Farbe.
function tonVon(id) {
  const TOENE = ["ton-beige", "ton-tuerkis", "ton-gelb", "ton-rosa", "ton-minze"];
  let summe = 0;
  for (const zeichen of String(id)) summe += zeichen.charCodeAt(0);
  return TOENE[summe % TOENE.length];
}

/** Herz-Knopf auf einer Karte auf „Favorit“ bzw. „kein Favorit“ stellen. */
function herzZeigen(herz, favorit) {
  herz.innerHTML = favorit ? SYMBOL.herzVoll : SYMBOL.herz;
  // aria-…: Angaben für Bildschirmleser (Hilfsprogramme für blinde Menschen)
  herz.setAttribute("aria-pressed", String(favorit));
  herz.setAttribute("aria-label", favorit ? "Favorit, antippen zum Entfernen" : "Als Favorit markieren");
}

/** Kachel eines Kleidungsstücks (Schrank, Outfit erstellen): Bild, Herz, Name, Kleidungsart. */
/** favoritUmschalten: wenn angegeben, ist das Herz ein eigener Knopf (Schrank-Übersicht, 24.11.2026).
 *  Ein Klick darauf öffnet nicht das Teil, sondern ruft favoritUmschalten(k, herz) auf. */
function kleidungsKarte(k, { link = true, favoritUmschalten = null } = {}) {
  // Mit link=true ist die ganze Karte ein Link zur Detailansicht, sonst ein Knopf
  const karte = document.createElement(link ? "a" : "button");
  karte.className = "karte";
  if (link) karte.href = `kleidungsstueck.html?id=${encodeURIComponent(k.id)}`;
  else karte.type = "button";
  const kachel = document.createElement("div");
  kachel.className = `kachel ${tonVon(k.id)}`;
  const img = document.createElement("img");
  img.src = bildUrl(k);
  img.alt = titelVon(k);
  // lazy = Bild erst laden, wenn es beim Scrollen in Sicht kommt (spart Daten)
  img.loading = "lazy";
  img.onerror = () => { // Bild fehlt: Bügel wie im Mockup, Herz und Schloss bleiben
    const ersatz = document.createElement("template");
    ersatz.innerHTML = SYMBOL.buegel;
    img.replaceWith(ersatz.content);
  };
  kachel.append(img);
  if (link && favoritUmschalten) {
    // Kein <button> im Link (ungültiges HTML), deshalb span mit role="button", per Tastatur bedienbar
    const herz = document.createElement("span");
    herz.className = "abzeichen rechts herz-knopf";
    herz.setAttribute("role", "button");
    herz.tabIndex = 0;
    herzZeigen(herz, k.favorit);
    const umschalten = (e) => {
      e.preventDefault(); // nicht zur Detailansicht
      e.stopPropagation();
      favoritUmschalten(k, herz);
    };
    herz.onclick = umschalten;
    herz.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") umschalten(e); };
    kachel.append(herz);
  } else if (link) {
    // Herz nur als Anzeige (nicht anklickbar)
    kachel.insertAdjacentHTML("beforeend",
      `<span class="abzeichen rechts" ${k.favorit ? 'aria-label="Favorit"' : 'aria-hidden="true"'}>${k.favorit ? SYMBOL.herzVoll : SYMBOL.herz}</span>`);
  }
  // Schloss oben links, wenn das Teil privat ist (Freunde sehen es nicht)
  if (k.privat) kachel.insertAdjacentHTML("beforeend", `<span class="abzeichen links" aria-label="Privat">${SYMBOL.schloss}</span>`);
  const name = document.createElement("strong");
  name.textContent = titelVon(k);
  const art = document.createElement("small");
  art.textContent = KLEIDUNGSARTEN[k.kleidungsart];
  karte.append(kachel, name, art);
  return karte;
}
