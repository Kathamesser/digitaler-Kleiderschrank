// Sharely-Grundkleidung als „zweite Haut“ (Entscheidung Christian, 21.12.2026; docs/avatar/GRUNDKLEIDUNG.md).
//
// Idee: Die Kleidung ist eine Kopie der Körperoberfläche, die ein paar Millimeter nach außen geschoben
// wird. Sie benutzt dieselben Eckpunkte und dieselben Morph Targets wie der Körper, verformt sich also
// bei jedem Reglerwert genau mit und passt immer. Welche Stelle der Haut zu welchem Kleidungsstück gehört,
// entscheidet ein kleines Programm auf der Grafikkarte (Shader) für jeden Bildpunkt anhand der Position
// auf der Standardfigur, z. B. „unterhalb der Taille und oberhalb des Knöchels = Hose“. Dadurch sind
// Säume glatte Linien und hängen nicht an den Dreiecken.
//
// Lagen (Entscheidung Christian, 21.12.2026): 0 Haut · 1 Unterwäsche, BH, Socken · 2 Hose, Rock ·
// 3 Shirt, Top, Kleid, Pullover · 4 Jacke, Mantel. Wo mehrere Teile übereinander liegen, ist nur das
// mit der höchsten Lage zu sehen; die Haut darunter wird nicht gezeichnet, damit nichts durchscheint.
//
// Für Einsteiger: Ein Shader ist ein kleines Programm in der Sprache GLSL, das die Grafikkarte für jeden
// Eckpunkt (Vertex-Shader) und für jeden Bildpunkt (Fragment-Shader) ausführt. Three.js baut aus seinem
// Standard-Material einen fertigen Shader; mit onBeforeCompile schieben wir eigene Zeilen hinein.

import * as THREE from "three";

const BILD = (name) => new URL(`../../../assets/avatar/grundkleidung/${name}`, import.meta.url).href;

/** Die Teile der Grundkleidung mit ihrer Lage. Die Reihenfolge ist egal, es zählt die Lage. */
export const TEILE = {
  unterhose: { name: "Unterhose", lage: 1 },
  bh: { name: "BH", lage: 1 },
  socken: { name: "Socken", lage: 1 },
  hose: { name: "Hose", lage: 2 },
  shirt: { name: "T-Shirt", lage: 3 },
};

// Farben aus den Vorlagen von Christian (Ordner Kleidungsbilder\Standartoutfit)
const FARBEN = {
  shirt: 0xe9d8c4, hose: 0x222b44, socken: 0x039e8f, sockenPunkte: 0x91ded7, weiss: 0xf6f4f6, bund: 0xdedde3,
};

// Abstand der Kleidung zur Haut in Metern (4 mm). Alle Teile liegen auf derselben Hülle; welches Teil
// sichtbar ist, entscheidet die Lage im Shader.
const ABSTAND = 0.004;

// Lockerer Sitz des Shirts (Christian, 22.12.2026: „zu sehr körperbetont“). Das Shirt hat eine eigene Hülle,
// die auf dem Prozessor aus der verformten Figur berechnet wird: erst ein Abstand zur Haut (Rumpf mehr,
// Ärmel weniger, auf Schultern fast keiner, weil der Stoff dort aufliegt), dann werden Mulden aufgefüllt,
// sodass sich der Stoff über Vertiefungen spannt (zwischen den Brüsten, unter der Brust, am Rücken), statt
// hineinzufallen. Konvexe Stellen bleiben, wie sie sind. Ergebnis: eine geschlossene, glatte Fläche.
// Unterhalb der Brust fällt der Stoff fast gerade nach unten (höchstens „fall“ Meter nach innen je Meter).
const SHIRT = { rumpf: 0.012, aermel: 0.008, schritte: 60, fall: 0.25, winkel: 96 };

// Körperteile je Eckpunkt (Attribut „teil“), damit z. B. Ärmel und Rumpf getrennt geschnitten werden können
const TEIL = { rumpf: 0, arm: 1, hand: 2, kopf: 3, fuss: 4 };

// Der gemeinsame Shader-Teil: entscheidet für einen Punkt der Standardfigur, welches Kleidungsstück dort
// liegt (Rückgabe = Lage, 0 = keines) und welche Farbe es hat. Wird in Kleidung UND Haut eingebaut.
const GLSL_KLEIDUNG = /* glsl */ `
uniform float kAn[5];          // unterhose, bh, socken, hose, shirt (1 = angezogen)
uniform vec3 kArmPunkt;        // Achselnaht rechts (x > 0); links gespiegelt
uniform vec3 kArmRichtung;     // Richtung des Oberarms
uniform float kHals, kHalsZ, kSchulter, kUnterbrust, kBrustY, kBrustX, kBrustZ, kTaille, kHuefte, kSchritt, kKnoechel;
uniform vec3 kFarbeShirt, kFarbeHose, kFarbeSocken, kFarbePunkte, kFarbeWeiss, kFarbeBund;
uniform sampler2D kVorne, kHinten;
uniform vec4 kVorneRahmen, kHintenRahmen; // Mitte x, Mitte y, Breite, Höhe (Meter, Standardfigur)
uniform sampler2D kBhMaske;     // BH-Schnittmaske (Vorderansicht der Standardfigur)
uniform vec4 kBhRahmen;        // Rahmen der Maske wie oben
uniform vec3 kBhTraeger;       // Träger: Abstand zur Mitte, halbe Breite, Höhe ab der die Regel übernimmt
uniform vec3 kBhBand;          // Band: Unterkante, Oberkante, Seitennaht (ab hier gleiches Band wie hinten)
varying vec3 kPos;   // Position auf der Standardfigur (vor allen Reglern)
varying vec3 kNorm;  // Richtung der Oberfläche auf der Standardfigur
varying float kTeil;

// 1 innerhalb eines Saums, mit dünner dunkler Nahtlinie an der Kante (d = Abstand zur Kante in Metern)
float naht(float d) { return mix(0.78, 1.0, smoothstep(0.002, 0.0045, d)); }

vec4 bildAuf(sampler2D bild, vec4 rahmen, float x) {
  vec2 uv = vec2((x - rahmen.x) / rahmen.z + 0.5, (kPos.y - rahmen.y) / rahmen.w + 0.5);
  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) return vec4(0.0);
  vec4 t = texture2D(bild, uv);
  return vec4(pow(t.rgb, vec3(2.2)), t.a); // Bild ist sRGB, gerechnet wird linear
}

float kleidung(out vec3 farbe, bool mitShirt) {
  vec3 p = kPos;
  bool rumpf = kTeil < 0.5;                       // Rumpf, Hals und Beine
  bool arm = kTeil > 0.5 && kTeil < 1.5;
  bool fuss = kTeil > 3.5;
  vec3 q = vec3(abs(p.x), p.y, p.z);              // rechte und linke Seite gleich behandeln
  float s = dot(q - kArmPunkt, kArmRichtung);     // Abstand entlang des Arms ab der Achselnaht

  // ---- Lage 3: T-Shirt ----
  if (kAn[4] > 0.5 && mitShirt) {
    // Rundhals: frei bleibt ein Kreis um den Hals (Radius 8,5 cm) oberhalb der Ausschnitthöhe, vorne tiefer
    float ausschnitt = kHals - 0.028 * smoothstep(0.0, 0.07, p.z - kHalsZ);
    bool hals = length(p.xz - vec2(0.0, kHalsZ)) < 0.085 && p.y > ausschnitt;
    float saum = kTaille - 0.07;   // Linie von Christian (22.12.2026): etwa Bauchnabelhöhe, Hose beginnt darunter
    float aermel = 0.14;
    // Am Oberarm gibt es Rumpf-Punkte (dicke Rückseite nahe der Achsel), die hinter dem Ärmelsaum liegen.
    // Sie gehören nicht zum Shirt, sonst steht dort ein Stück Stoff ab (Christian, 22.12.2026).
    bool amArm = s > aermel && length(q - kArmPunkt - s * kArmRichtung) < 0.085;
    bool koerperTeil = rumpf && p.y > saum && !hals && !amArm;
    bool aermelTeil = arm && s < aermel;
    if (koerperTeil || aermelTeil) {
      farbe = kFarbeShirt;
      if (koerperTeil) {
        if (kNorm.z > 0.5) { vec4 b = bildAuf(kVorne, kVorneRahmen, p.x); farbe = mix(farbe, b.rgb, b.a); }
        if (kNorm.z < -0.5) { vec4 b = bildAuf(kHinten, kHintenRahmen, -p.x); farbe = mix(farbe, b.rgb, b.a); }
        float kragen = p.y > ausschnitt - 0.015 ? max(ausschnitt - p.y, length(p.xz - vec2(0.0, kHalsZ)) - 0.085) : 1.0;
        farbe *= naht(p.y - saum) * naht(kragen);
        if (kragen < 0.012) farbe *= 0.93;   // Kragenbündchen
      } else {
        farbe *= naht(aermel - s);
      }
      return 3.0;
    }
  }
  // ---- Lage 2: Hose ----
  if (kAn[3] > 0.5) {
    float bund = kTaille - 0.015;
    float saum = kKnoechel + 0.012;
    if ((rumpf || fuss) && p.y < bund && p.y > saum) {
      farbe = kFarbeHose;
      if (bund - p.y < 0.035) farbe *= 1.12;                      // Bund
      if (p.y - saum < 0.04) farbe *= 0.86 + 0.06 * step(0.5, fract(atan(p.z, p.x - sign(p.x) * 0.1) * 40.0)); // Bündchen
      farbe *= naht(bund - p.y) * naht(p.y - saum);
      if (kAn[4] > 0.5) farbe *= mix(0.6, 1.0, smoothstep(0.0, 0.015, kTaille - 0.07 - p.y)); // Schatten unter dem Shirt
      return 2.0;
    }
  }
  // ---- Lage 1: BH, Unterhose, Socken ----
  if (kAn[1] > 0.5 && rumpf) {
    // BH nach Vorlage (Regel „Schnittmaske mit Ankerpunkten“, Christian 21.12.2026): Vorne kommt die Form 1:1
    // aus dem Vorlagenbild, das über Ankerpunkte auf die Standardfigur gelegt wurde (bh_maske.png, erzeugt mit
    // docs/avatar/skripte/schnittmaske_erstellen.py). Was das Foto nicht zeigt, ergänzen feste Regeln mit den
    // Anschlusswerten aus bh_maske.json: Träger über die Schulter und Band hinten herum. So reißt nichts ab
    // (Regel: ein Teil wird nie getrennt und ändert nie seinen Aufbau).
    float ax = abs(p.x);
    bool vorne = p.z > 0.0;
    if (vorne && p.y < kBhTraeger.z) {
      vec4 m = bildAuf(kBhMaske, kBhRahmen, p.x);
      if (m.a > 0.5) {
        farbe = m.rgb;
        // ab der Seitennaht sieht das Band aus wie hinten, damit es an der Seite ohne Wechsel weiterläuft
        farbe = mix(farbe, kFarbeWeiss * naht(p.y - kBhBand.x) * naht(kBhBand.y - p.y), smoothstep(kBhBand.z - 0.015, kBhBand.z, ax));
        return 1.0;
      }
    }
    bool traeger = abs(ax - kBhTraeger.x) < kBhTraeger.y && p.y < kSchulter + 0.06
      && p.y >= (vorne ? kBhTraeger.z : kBhBand.x);
    bool bandHinten = !vorne && p.y > kBhBand.x && p.y < kBhBand.y;
    if (traeger || bandHinten) {
      farbe = kFarbeWeiss;
      if (bandHinten) farbe *= naht(p.y - kBhBand.x) * naht(kBhBand.y - p.y);
      return 1.0;
    }
  }
  if (kAn[0] > 0.5 && rumpf) {
    float bund = kTaille - 0.035;
    float bein = kSchritt - 0.085;
    if (p.y < bund && p.y > bein) {
      farbe = kFarbeWeiss;
      if (bund - p.y < 0.03) farbe = kFarbeBund;
      farbe *= naht(bund - p.y) * naht(p.y - bein);
      return 1.0;
    }
  }
  if (kAn[2] > 0.5 && (rumpf || fuss)) {
    float oben = kKnoechel + 0.09;
    if (p.y < oben) {
      // Punkte: Kugeln auf einem räumlichen Raster (2 cm), die Oberfläche schneidet sie als runde Punkte.
      // Keine Projektion je Blickrichtung, also keine Kante, an der Punkte abgeschnitten würden.
      vec3 zelle = p / 0.02;
      zelle.x += 0.5 * mod(floor(zelle.y), 2.0);
      float punkt = 1.0 - smoothstep(0.26, 0.32, length(fract(zelle) - 0.5));
      farbe = mix(kFarbeSocken, kFarbePunkte, punkt);
      if (oben - p.y < 0.02) farbe = kFarbeSocken * 0.9;        // Bündchen
      farbe *= naht(oben - p.y);
      return 1.0;
    }
  }
  return 0.0;
}
`;

const VERT_KOPF = /* glsl */ `
attribute float teil;
varying vec3 kPos;
varying vec3 kNorm;
varying float kTeil;
`;

/** Baut die Kleidung für den geladenen Körper. messpunkte = Inhalt von messpunkte.json. */
export class Kleidung {
  constructor(koerper, messpunkte) {
    this.koerper = koerper;
    const g = koerper.geometry;
    const marke = landmarken(g.attributes.position.array, messpunkte);
    this.marke = marke;
    g.setAttribute("teil", new THREE.BufferAttribute(koerperteile(g, marke), 1));

    const laden = (name) => {
      const t = new THREE.TextureLoader().load(BILD(name));
      t.anisotropy = 4;
      return t;
    };
    // Werte, die der Shader bekommt (uniforms). Gemeinsam für Kleidung und Haut, damit beide immer gleich schneiden.
    this.werte = {
      kAn: { value: [1, 0, 0, 0, 0] },
      kArmPunkt: { value: marke.armPunkt },
      kArmRichtung: { value: marke.armRichtung },
      kHals: { value: marke.hals }, kHalsZ: { value: marke.halsZ }, kSchulter: { value: marke.schulter }, kUnterbrust: { value: marke.unterbrust },
      kBrustY: { value: marke.brust.y }, kBrustX: { value: marke.brust.x }, kBrustZ: { value: marke.brust.z },
      kTaille: { value: marke.taille }, kHuefte: { value: marke.huefte }, kSchritt: { value: marke.schritt },
      kKnoechel: { value: marke.knoechel },
      kFarbeShirt: { value: new THREE.Color(FARBEN.shirt) }, kFarbeHose: { value: new THREE.Color(FARBEN.hose) },
      kFarbeSocken: { value: new THREE.Color(FARBEN.socken) }, kFarbePunkte: { value: new THREE.Color(FARBEN.sockenPunkte) },
      kFarbeWeiss: { value: new THREE.Color(FARBEN.weiss) }, kFarbeBund: { value: new THREE.Color(FARBEN.bund) },
      kVorne: { value: laden("shirt_vorne.png") }, kHinten: { value: laden("shirt_hinten.png") },
      // Schriftzug vorne 20 cm breit über der Brust, Logo hinten 22 cm breit zwischen den Schulterblättern
      kVorneRahmen: { value: new THREE.Vector4(0, marke.brust.y + 0.075, 0.2, 0.2 * 79 / 249) },
      kHintenRahmen: { value: new THREE.Vector4(0, marke.unterbrust + 0.09, 0.22, 0.22 * 280 / 247) },
      // BH-Schnittmaske und ihre Anschlusswerte (bis die Datei geladen ist, bleibt der BH unsichtbar)
      kBhMaske: { value: laden("bh_maske.png") },
      kBhRahmen: { value: new THREE.Vector4(0, 0, 1, 1) },
      kBhTraeger: { value: new THREE.Vector3(0, 0, -1) },
      kBhBand: { value: new THREE.Vector3(0, 0, 1) },
    };
    fetch(BILD("bh_maske.json"))
      .then((antwort) => antwort.json())
      .then((w) => {
        const [x, y, b, h] = w.rahmen;
        this.werte.kBhRahmen.value.set(x + b / 2, y + h / 2, b, h);
        this.werte.kBhTraeger.value.set(w.traeger_x, w.traeger_halbe_breite, w.traeger_oben_y);
        this.werte.kBhBand.value.set(w.band_unten, w.band_oben, w.seitennaht_x);
      });

    // Hülle: dieselbe Geometrie wie der Körper (gleiche Daten, kein zweiter Speicher), aber nur die Dreiecke
    // von Rumpf, Armen und Füßen. Kopf und Hände tragen keine Grundkleidung.
    const huelle = new THREE.BufferGeometry();
    for (const [name, attr] of Object.entries(g.attributes)) huelle.setAttribute(name, attr);
    huelle.morphAttributes = g.morphAttributes;
    huelle.morphTargetsRelative = g.morphTargetsRelative;
    huelle.setIndex(dreieckeOhne(g, [TEIL.kopf, TEIL.hand]));

    const stoff = new THREE.MeshStandardMaterial({ roughness: 0.92, metalness: 0, side: THREE.DoubleSide });
    stoff.onBeforeCompile = (shader) => this.einbauen(shader, "huelle");
    stoff.customProgramCacheKey = () => "sharely-kleidung";
    this.mesh = new THREE.Mesh(huelle, stoff);
    // Gleiche Morph-Werte wie der Körper: dieselbe Liste wird geteilt, setzeMorphWerte() wirkt also auf beide
    this.mesh.morphTargetInfluences = koerper.morphTargetInfluences;
    this.mesh.morphTargetDictionary = koerper.morphTargetDictionary;
    this.mesh.frustumCulled = false;
    koerper.add(this.mesh);

    // Shirt: eigene Hülle mit eigenen Positionen (siehe SHIRT oben), gleiche Dreiecke wie die Hülle
    this.shirtVorbereiten(g, huelle.index);
    const shirtStoff = stoff.clone();
    shirtStoff.onBeforeCompile = (shader) => this.einbauen(shader, "shirt");
    shirtStoff.customProgramCacheKey = () => "sharely-shirt";
    this.shirtMesh = new THREE.Mesh(this.shirtGeo, shirtStoff);
    this.shirtMesh.frustumCulled = false;
    koerper.add(this.shirtMesh);

    // Haut: wo Kleidung liegt, wird sie nicht gezeichnet (sonst könnte sie bei extremen Reglern durchstechen)
    const haut = koerper.material;
    haut.onBeforeCompile = (shader) => this.einbauen(shader, "haut");
    haut.customProgramCacheKey = () => "sharely-haut";
    haut.needsUpdate = true;
  }

  /** Welche Teile angezogen sind, z. B. { unterhose: true, bh: false, shirt: true, hose: true, socken: true } */
  anziehen(teile) {
    const an = this.werte.kAn.value;
    ["unterhose", "bh", "socken", "hose", "shirt"].forEach((name, i) => (an[i] = teile[name] ? 1 : 0));
    this.formAnpassen();
  }

  /**
   * Shader einbauen. art: "haut" (Körper; nicht zeichnen, wo Unterwäsche oder Hose liegt), "huelle"
   * (Lagen 1–2 dicht auf der Haut) oder "shirt" (Lage 3 auf der eigenen, lockeren Hülle).
   */
  einbauen(shader, art) {
    Object.assign(shader.uniforms, this.werte);
    const istShirt = art === "shirt";
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\n${VERT_KOPF}${istShirt ? "attribute vec3 kOrt, kOrtNormale;" : ""}`)
      .replace("#include <morphtarget_vertex>", `#include <morphtarget_vertex>
        kTeil = teil;
        ${istShirt ? "kPos = kOrt; kNorm = kOrtNormale;" : "kPos = position; kNorm = normal;"}
        ${art === "huelle" ? `transformed += normalize(objectNormal) * ${ABSTAND.toFixed(4)};` : ""}`);
    const regel = {
      haut: "if (kleidung(kFarbe, false) > 0.5) discard;",
      huelle: "if (kleidung(kFarbe, false) < 0.5) discard; diffuseColor.rgb = kFarbe;",
      shirt: "if (kleidung(kFarbe, true) < 2.5) discard; diffuseColor.rgb = kFarbe;",
    }[art];
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>\n${GLSL_KLEIDUNG}`)
      .replace("#include <color_fragment>", `#include <color_fragment>
        vec3 kFarbe = vec3(0.0);
        ${regel}`);
  }

  /** Wie amArm im Shader: Punkt i (Standardfigur) liegt am Oberarm hinter dem Ärmelsaum (14 cm). */
  amArm(basis, i) {
    const { armPunkt: J, armRichtung: D } = this.marke;
    const x = Math.abs(basis[3 * i]) - J.x, y = basis[3 * i + 1] - J.y, z = basis[3 * i + 2] - J.z;
    const s = x * D.x + y * D.y + z * D.z;
    return s > 0.14 && Math.hypot(x - s * D.x, y - s * D.y, z - s * D.z) < 0.085;
  }

  /** Einmalig: Geometrie der Shirt-Hülle und Nachbarschaften der Punkte, die zum Shirt gehören können. */
  shirtVorbereiten(g, index) {
    const n = g.attributes.position.count;
    const pos = g.attributes.position.array;
    const teil = g.attributes.teil.array;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    geo.setAttribute("kOrt", g.attributes.position);       // Ort auf der Standardfigur, für die Schnittregeln
    geo.setAttribute("kOrtNormale", g.attributes.normal);
    geo.setAttribute("teil", g.attributes.teil);
    if (g.attributes.uv) geo.setAttribute("uv", g.attributes.uv);
    geo.setIndex(index);
    this.shirtGeo = geo;
    // Kandidaten: Rumpf und Arme ab knapp unter dem Saum (Beine, Kopf und Hände brauchen keine Rechnung)
    const unten = this.marke.taille - 0.13;
    const dabei = new Uint8Array(n);
    for (let i = 0; i < n; i++) dabei[i] = teil[i] <= TEIL.arm && pos[3 * i + 1] > unten ? 1 : 0;
    // Die GLB hat an Textur-Nähten doppelte Punkte (gleicher Ort, zwei Nummern). Für die Rechnung zählt
    // je Ort ein Punkt („Vertreter“), sonst würde die Fläche an diesen Nähten aufreißen.
    const vertreter = new Uint32Array(n);
    const orte = new Map();
    for (let i = 0; i < n; i++) {
      const schluessel = `${Math.round(pos[3 * i] * 1e5)},${Math.round(pos[3 * i + 1] * 1e5)},${Math.round(pos[3 * i + 2] * 1e5)}`;
      if (!orte.has(schluessel)) orte.set(schluessel, i);
      vertreter[i] = orte.get(schluessel);
    }
    // Nachbarn je Punkt (nur unter Kandidaten), kompakt in zwei Feldern
    const listen = Array.from({ length: n }, () => new Set());
    const idx = g.index.array;
    for (let t = 0; t < idx.length; t += 3) {
      for (let k = 0; k < 3; k++) {
        const a = vertreter[idx[t + k]], b = vertreter[idx[t + (k + 1) % 3]];
        if (dabei[a] && dabei[b]) { listen[a].add(b); listen[b].add(a); }
      }
    }
    const start = new Uint32Array(n + 1);
    for (let i = 0; i < n; i++) start[i + 1] = start[i] + listen[i].size;
    const nachbar = new Uint32Array(start[n]);
    listen.forEach((l, i) => { let k = start[i]; for (const j of l) nachbar[k++] = j; });
    this.shirtNetz = { dabei, start, nachbar, vertreter };
  }

  /**
   * Shirt-Hülle an die aktuelle Figur anpassen. Nach jeder Änderung der Morph-Werte aufrufen. Gerechnet wird
   * höchstens einmal je Bild (beim Ziehen eines Reglers kommen viele Änderungen kurz hintereinander) und nur,
   * wenn das Shirt angezogen ist.
   */
  formAnpassen() {
    if (this.geplant) return;
    this.geplant = true;
    requestAnimationFrame(() => {
      this.geplant = false;
      if (this.werte.kAn.value[4] > 0.5) this.formRechnen();
    });
  }

  /** Die eigentliche Rechnung (ca. 10–40 ms), sofort. */
  formRechnen() {
    const g = this.koerper.geometry;
    const n = g.attributes.position.count;
    const p = Float32Array.from(g.attributes.position.array);
    // 1. Verformte Figur: Standardfigur + Summe der Targets × Wert (glTF-Targets sind Verschiebungen)
    const einfluss = this.koerper.morphTargetInfluences;
    g.morphAttributes.position.forEach((attr, t) => {
      const w = einfluss[t];
      if (!w) return;
      const d = attr.array;
      for (let i = 0; i < 3 * n; i++) p[i] += d[i] * w;
    });
    const { dabei, start, nachbar, vertreter } = this.shirtNetz;
    // 2. Richtung der Oberfläche je Punkt (über alle Dreiecke des Körpers)
    const nrm = new Float32Array(3 * n);
    const idx = g.index.array;
    for (let t = 0; t < idx.length; t += 3) {
      const a = 3 * idx[t], b = 3 * idx[t + 1], c = 3 * idx[t + 2];
      const ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2];
      const vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      for (const e of [a, b, c]) { const v = 3 * vertreter[e / 3]; nrm[v] += nx; nrm[v + 1] += ny; nrm[v + 2] += nz; }
    }
    // 3. Abstand zur Haut: Rumpf mehr als Ärmel; wo die Fläche nach oben zeigt (Schultern), liegt der Stoff auf
    const teil = g.attributes.teil.array;
    const q = this.shirtGeo.attributes.position.array;
    for (let i = 0; i < n; i++) {
      const k = 3 * i, v = 3 * vertreter[i];
      const l = Math.hypot(nrm[v], nrm[v + 1], nrm[v + 2]) || 1;
      const nx = nrm[v] / l, ny = nrm[v + 1] / l, nz = nrm[v + 2] / l;
      let d = ABSTAND;
      if (dabei[i]) d = (teil[i] === TEIL.arm ? SHIRT.aermel : SHIRT.rumpf) * (1 - 0.7 * Math.max(0, ny));
      q[k] = p[k] + nx * d; q[k + 1] = p[k + 1] + ny * d; q[k + 2] = p[k + 2] + nz * d;
      if (vertreter[i] === i) { nrm[k] = nx; nrm[k + 1] = ny; nrm[k + 2] = nz; }
    }
    // 4. Mulden auffüllen: Liegt der Mittelpunkt der Nachbarn weiter außen, rückt der Punkt entlang seiner
    //    Oberflächenrichtung nach außen (nie seitlich, damit Saum und Aufdruck nicht verrutschen).
    //    Nach außen gewölbte Stellen bleiben unverändert, die Fläche bleibt geschlossen.
    for (let s = 0; s < SHIRT.schritte; s++) {
      for (let i = 0; i < n; i++) {
        if (!dabei[i] || vertreter[i] !== i || start[i] === start[i + 1]) continue;
        let mx = 0, my = 0, mz = 0;
        for (let k = start[i]; k < start[i + 1]; k++) { const j = 3 * nachbar[k]; mx += q[j]; my += q[j + 1]; mz += q[j + 2]; }
        const m = start[i + 1] - start[i], k = 3 * i;
        mx = mx / m - q[k]; my = my / m - q[k + 1]; mz = mz / m - q[k + 2];
        const raus = mx * nrm[k] + my * nrm[k + 1] + mz * nrm[k + 2];
        if (raus > 0) { q[k] += nrm[k] * raus; q[k + 1] += nrm[k + 1] * raus; q[k + 2] += nrm[k + 2] * raus; }
      }
    }
    // 5. Unterhalb der Achseln: Querschnitte wie ein Maßband. Je Höhe (1 cm) wird die konvexe Hülle des
    //    Körperquerschnitts gebildet: Der Stoff spannt sich über Mulden (zwischen den Brüsten, Wirbelsäule).
    //    Nach unten darf die Hülle nur langsam enger werden: Der Stoff fällt von der Brust und den
    //    Schulterblättern fast gerade herab, statt sich in die Taille zu legen. Zum Schluss leicht weichzeichnen.
    const basis = g.attributes.position.array;
    const armY = this.marke.armPunkt.y;
    const gewicht = (yb) => Math.min(1, Math.max(0, (armY - 0.02 - yb) / 0.05)); // 1 = Querschnitt-Regel
    const W = SHIRT.winkel, SCHICHT = 0.01;
    const reihe = [];
    let yMin = Infinity, yMax = -Infinity;
    for (let i = 0; i < n; i++) {
      if (!dabei[i] || vertreter[i] !== i || teil[i] !== TEIL.rumpf || gewicht(basis[3 * i + 1]) <= 0) continue;
      if (this.amArm(basis, i)) continue; // Rumpf-Punkte am Oberarm würden den Querschnitt zur Seite ziehen
      reihe.push(i);
      yMin = Math.min(yMin, p[3 * i + 1]); yMax = Math.max(yMax, p[3 * i + 1]);
    }
    if (reihe.length) {
      const H = Math.floor((yMax - yMin) / SCHICHT) + 1;
      const schicht = (y) => Math.min(H - 1, Math.max(0, Math.floor((y - yMin) / SCHICHT)));
      // Mitte je Schicht (x = 0, z = Mitte zwischen vorne und hinten), über alle Schichten geglättet
      const zVorn = new Float32Array(H).fill(-Infinity), zHint = new Float32Array(H).fill(Infinity);
      const punkte = Array.from({ length: H }, () => []);
      // Jede Schicht sammelt die Punkte aus ±2,5 cm, sonst wären es zu wenige für einen runden Querschnitt
      for (const i of reihe) {
        const y = p[3 * i + 1];
        for (let h = schicht(y - 0.025); h <= schicht(y + 0.025); h++) {
          punkte[h].push(p[3 * i], p[3 * i + 2]);
          zVorn[h] = Math.max(zVorn[h], p[3 * i + 2]); zHint[h] = Math.min(zHint[h], p[3 * i + 2]);
        }
      }
      const zMitte = new Float32Array(H);
      for (let h = 0; h < H; h++) zMitte[h] = isFinite(zVorn[h]) ? (zVorn[h] + zHint[h]) / 2 : NaN;
      for (let h = 1; h < H; h++) if (isNaN(zMitte[h])) zMitte[h] = zMitte[h - 1];
      for (let h = H - 2; h >= 0; h--) if (isNaN(zMitte[h])) zMitte[h] = zMitte[h + 1];
      // Radius der Hülle je Schicht und Richtung
      const R = new Float32Array(H * W);
      for (let h = 0; h < H; h++) {
        const hull = konvexeHuelle(punkte[h].length ? punkte[h] : punkte[Math.max(0, h - 1)], zMitte[h]);
        for (let w = 0; w < W; w++) R[h * W + w] = strahlBisHuelle(hull, (2 * Math.PI * w) / W);
      }
      // nach unten nur langsam enger
      for (let h = H - 2; h >= 0; h--) {
        for (let w = 0; w < W; w++) R[h * W + w] = Math.max(R[h * W + w], R[(h + 1) * W + w] - SHIRT.fall * SCHICHT);
      }
      // weichzeichnen (rundum in der Richtung, begrenzt in der Höhe)
      const tmp = new Float32Array(H * W);
      for (let s = 0; s < 6; s++) {
        for (let h = 0; h < H; h++) {
          for (let w = 0; w < W; w++) {
            let sum = 0, cnt = 0;
            for (let dh = -1; dh <= 1; dh++) {
              const hh = h + dh;
              if (hh < 0 || hh >= H) continue;
              for (let dw = -1; dw <= 1; dw++) { sum += R[hh * W + (w + dw + W) % W]; cnt++; }
            }
            tmp[h * W + w] = sum / cnt;
          }
        }
        R.set(tmp);
      }
      // Radius der Hülle (+ Abstand) an Höhe y und Richtung (x, z) ablesen; Ergebnis: Mitte zm und Radius
      const ablesen = (x, y, zRoh) => {
        const f = (y - yMin) / SCHICHT - 0.5;
        const h0 = Math.min(H - 1, Math.max(0, Math.floor(f))), h1 = Math.min(H - 1, h0 + 1), th = Math.min(1, Math.max(0, f - h0));
        const zm = zMitte[h0] * (1 - th) + zMitte[h1] * th;
        const z = zRoh - zm;
        const a = ((Math.atan2(z, x) + 2 * Math.PI) % (2 * Math.PI)) / (2 * Math.PI) * W;
        const w0 = Math.floor(a) % W, w1 = (w0 + 1) % W, tw = a - Math.floor(a);
        const r = (R[h0 * W + w0] * (1 - tw) + R[h0 * W + w1] * tw) * (1 - th) + (R[h1 * W + w0] * (1 - tw) + R[h1 * W + w1] * tw) * th;
        return { zm, x, z, r };
      };
      // Punkte auf die Hülle setzen (Höhe bleibt, nur der Abstand zur Achse ändert sich)
      const huelleQ = new Float32Array(3 * n);
      const koerperR = new Float32Array(n);
      for (const i of reihe) {
        const k = 3 * i;
        const { zm, x, z, r } = ablesen(p[k], p[k + 1], p[k + 2]);
        const rz = Math.hypot(x, z) || 1, ziel = Math.max(r, rz) + SHIRT.rumpf;
        koerperR[i] = rz;
        huelleQ[k] = (x / rz) * ziel; huelleQ[k + 1] = p[k + 1]; huelleQ[k + 2] = (z / rz) * ziel + zm;
      }
      // Unter der Brust landen viele Punkte fast an derselben Stelle der Hülle, die Dreiecke falten sich und
      // man sähe eine Kante. Deshalb dort entspannen: Punkt zur Mitte seiner Nachbarn, dann zurück auf die Hülle.
      const oben = this.marke.brust.y, unten = this.marke.taille - 0.04;
      for (let s = 0; s < 15; s++) {
        for (const i of reihe) {
          const yb = basis[3 * i + 1];
          if (yb > oben || yb < unten || start[i] === start[i + 1]) continue;
          let mx = 0, my = 0, mz = 0, m = 0;
          for (let k = start[i]; k < start[i + 1]; k++) {
            const j = nachbar[k];
            if (!koerperR[j]) continue;
            mx += huelleQ[3 * j]; my += huelleQ[3 * j + 1]; mz += huelleQ[3 * j + 2]; m++;
          }
          if (!m) continue;
          const { zm, x, z, r } = ablesen(mx / m, my / m, mz / m);
          const rz = Math.hypot(x, z) || 1, ziel = r + SHIRT.rumpf;
          const k = 3 * i;
          huelleQ[k] = (x / rz) * ziel; huelleQ[k + 1] = my / m; huelleQ[k + 2] = (z / rz) * ziel + zm;
        }
      }
      for (const i of reihe) {
        const k = 3 * i, g1 = gewicht(basis[k + 1]);
        for (let c = 0; c < 3; c++) q[k + c] = q[k + c] * (1 - g1) + huelleQ[k + c] * g1;
      }
    }
    for (let i = 0; i < n; i++) {
      const v = vertreter[i];
      if (v !== i) { q[3 * i] = q[3 * v]; q[3 * i + 1] = q[3 * v + 1]; q[3 * i + 2] = q[3 * v + 2]; }
    }
    this.shirtGeo.attributes.position.needsUpdate = true;
    // Licht-Richtungen der Hülle: aus den Dreiecken, dann über die Nachbarn weich gemacht. Wo sich der Stoff
    // über eine Mulde spannt, liegen Dreiecke eng übereinander; ohne das Weichmachen sähe man dort Knicke.
    const geo = this.shirtGeo;
    if (!geo.attributes.normal) geo.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(3 * n), 3));
    const sn = new Float32Array(3 * n);
    const si = geo.index.array;
    for (let t = 0; t < si.length; t += 3) {
      const a = 3 * si[t], b = 3 * si[t + 1], c = 3 * si[t + 2];
      const ux = q[b] - q[a], uy = q[b + 1] - q[a + 1], uz = q[b + 2] - q[a + 2];
      const vx = q[c] - q[a], vy = q[c + 1] - q[a + 1], vz = q[c + 2] - q[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      for (const e of [a, b, c]) { const v = 3 * vertreter[e / 3]; sn[v] += nx; sn[v + 1] += ny; sn[v + 2] += nz; }
    }
    const neu = new Float32Array(3 * n);
    for (let s = 0; s < 6; s++) {
      neu.set(sn);
      for (let i = 0; i < n; i++) {
        if (!dabei[i] || vertreter[i] !== i) continue;
        const k = 3 * i;
        for (let m = start[i]; m < start[i + 1]; m++) { const j = 3 * nachbar[m]; neu[k] += sn[j]; neu[k + 1] += sn[j + 1]; neu[k + 2] += sn[j + 2]; }
      }
      for (let i = 0; i < 3 * n; i += 3) {
        const l = Math.hypot(neu[i], neu[i + 1], neu[i + 2]) || 1;
        sn[i] = neu[i] / l; sn[i + 1] = neu[i + 1] / l; sn[i + 2] = neu[i + 2] / l;
      }
    }
    const na = geo.attributes.normal.array;
    for (let i = 0; i < n; i++) { const v = 3 * vertreter[i]; na[3 * i] = sn[v]; na[3 * i + 1] = sn[v + 1]; na[3 * i + 2] = sn[v + 2]; }
    geo.attributes.normal.needsUpdate = true;
  }
}

// ---------- Vorbereitung auf der Standardfigur (läuft einmal beim Laden) ----------

/** Höhen und Punkte der Standardfigur aus den Messbändern (messpunkte.json, Indizes der GLB). */
function landmarken(pos, messpunkte) {
  const m = messpunkte.masse;
  const p = (i) => new THREE.Vector3(pos[3 * i], pos[3 * i + 1], pos[3 * i + 2]);
  const mitte = (name) => {
    const v = m[name].glb_vertices.map(p);
    return v.reduce((a, b) => a.add(b), new THREE.Vector3()).divideScalar(v.length);
  };
  const ringMitPunkt = (name, wahl) => m[name].glb_vertices.map(p).reduce((a, b) => (wahl(b, a) ? b : a));
  const [schulterIdx, ellbogenIdx, handgelenkIdx] = m.armlaenge.glb_vertices; // rechts: Schulter, Ellbogen, Handgelenk
  const schulter = p(schulterIdx);
  const ellbogen = p(ellbogenIdx);
  const armRichtung = ellbogen.clone().sub(schulter).normalize();
  // Achselnaht: etwas unterhalb und außerhalb des Schulterpunkts, quer zum Oberarm
  const armPunkt = schulter.clone().addScaledVector(armRichtung, 0.035);
  // Brustpunkt rechts = vorderster Punkt des Brustbands mit x > 0
  const brust = ringMitPunkt("bust-circ", (b, a) => b.x > 0 && (a.x <= 0 || b.z > a.z));
  return {
    hals: mitte("neck-circ").y - 0.035,
    halsZ: mitte("neck-circ").z,
    schulter: schulter.y,
    brust,
    unterbrust: mitte("underbust-circ").y,
    taille: mitte("waist-circ").y,
    huefte: mitte("hips-circ").y,
    schritt: p(m.schrittlaenge.glb_vertices[0]).y,
    knoechel: mitte("ankle-circ").y,
    ellbogenIdx,
    armPunkt, armRichtung,
    schulterPunkt: schulter, ellbogenPunkt: ellbogen, handgelenkPunkt: mitte("wrist-circ"),
  };
}

/** Teilt die Eckpunkte in Rumpf, Arm, Hand, Kopf und Fuß ein (Attribut „teil“). */
function koerperteile(g, marke) {
  const pos = g.attributes.position.array;
  const n = g.attributes.position.count;
  const idx = g.index.array;
  // Zusammenhängende Stücke („Inseln“): Kopf, Hände und Füße sind in der GLB eigene Inseln
  const eltern = Int32Array.from({ length: n }, (_, i) => i);
  const wurzel = (i) => { while (eltern[i] !== i) i = eltern[i] = eltern[eltern[i]]; return i; };
  for (let t = 0; t < idx.length; t += 3) {
    const a = wurzel(idx[t]);
    eltern[wurzel(idx[t + 1])] = a;
    eltern[wurzel(idx[t + 2])] = a;
  }
  const inseln = new Map();
  for (let i = 0; i < n; i++) {
    const w = wurzel(i);
    if (!inseln.has(w)) inseln.set(w, { anzahl: 0, yMin: Infinity, yMax: -Infinity, xMax: 0 });
    const s = inseln.get(w);
    s.anzahl++;
    s.yMin = Math.min(s.yMin, pos[3 * i + 1]);
    s.yMax = Math.max(s.yMax, pos[3 * i + 1]);
    s.xMax = Math.max(s.xMax, Math.abs(pos[3 * i]));
  }
  const rumpfInsel = [...inseln.entries()].sort((a, b) => b[1].anzahl - a[1].anzahl)[0][0];
  const teil = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const w = wurzel(i);
    if (w === rumpfInsel) continue;
    const s = inseln.get(w);
    teil[i] = s.yMin > marke.schulter ? TEIL.kopf : s.yMax < marke.knoechel ? TEIL.fuss : s.xMax > 0.3 ? TEIL.hand : TEIL.kopf;
  }
  // Arme: alles hinter der Achselnaht (in Armrichtung), was mit dem Ellbogen zusammenhängt
  const nachbarn = Array.from({ length: n }, () => []);
  for (let t = 0; t < idx.length; t += 3) {
    for (let k = 0; k < 3; k++) nachbarn[idx[t + k]].push(idx[t + (k + 1) % 3], idx[t + (k + 2) % 3]);
  }
  // Ein Punkt gehört zum Arm, wenn er hinter der Achselnaht liegt und nah am Oberarm oder Unterarm ist
  // (Abstand zur Linie Schulter–Ellbogen bzw. Ellbogen–Handgelenk). Ohne die Abstandsgrenze würde der
  // Arm über die Seite in Rumpf und Beine „durchlaufen“, weil diese auch hinter der Naht liegen.
  const { armPunkt: J, armRichtung: D, schulterPunkt: S, ellbogenPunkt: E, handgelenkPunkt: H } = marke;
  const v = new THREE.Vector3();
  const abstandZurStrecke = (a, b) => {
    const ab = b.clone().sub(a);
    const t = Math.min(1, Math.max(0, v.clone().sub(a).dot(ab) / ab.lengthSq()));
    return v.distanceTo(a.clone().addScaledVector(ab, t));
  };
  const hinterNaht = (i) => {
    v.set(Math.abs(pos[3 * i]), pos[3 * i + 1], pos[3 * i + 2]);
    if (v.clone().sub(J).dot(D) <= 0) return false;
    return abstandZurStrecke(S, E) < 0.075 || abstandZurStrecke(E, H) < 0.065;
  };
  const e = marke.ellbogenIdx;
  // Spiegelpunkt des Ellbogens auf der linken Seite suchen
  let links = -1, best = Infinity;
  for (let i = 0; i < n; i++) {
    const d = (pos[3 * i] + pos[3 * e]) ** 2 + (pos[3 * i + 1] - pos[3 * e + 1]) ** 2 + (pos[3 * i + 2] - pos[3 * e + 2]) ** 2;
    if (d < best) (best = d), (links = i);
  }
  for (const start of [e, links]) {
    const stapel = [start];
    teil[start] = TEIL.arm;
    while (stapel.length) {
      const i = stapel.pop();
      for (const j of nachbarn[i]) {
        if (teil[j] === 0 && wurzel(j) === rumpfInsel && hinterNaht(j)) {
          teil[j] = TEIL.arm;
          stapel.push(j);
        }
      }
    }
  }
  return teil;
}

/** Konvexe Hülle von Punkten (x, z) als Liste [x0, z0, x1, z1, …] relativ zur Mitte (0, zMitte), gegen den Uhrzeigersinn. */
function konvexeHuelle(xz, zMitte) {
  const pts = [];
  for (let i = 0; i < xz.length; i += 2) pts.push([xz[i], xz[i + 1] - zMitte]);
  pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (pts.length < 3) return pts;
  const kreuz = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const unten = [], oben = [];
  for (const q of pts) { while (unten.length >= 2 && kreuz(unten[unten.length - 2], unten[unten.length - 1], q) <= 0) unten.pop(); unten.push(q); }
  for (const q of pts.reverse()) { while (oben.length >= 2 && kreuz(oben[oben.length - 2], oben[oben.length - 1], q) <= 0) oben.pop(); oben.push(q); }
  return unten.slice(0, -1).concat(oben.slice(0, -1));
}

/** Abstand von der Mitte bis zum Rand der Hülle in Richtung winkel (Bogenmaß, 0 = +x, π/2 = +z). */
function strahlBisHuelle(hull, winkel) {
  const dx = Math.cos(winkel), dz = Math.sin(winkel);
  let best = 0;
  for (let i = 0; i < hull.length; i++) {
    const [ax, az] = hull[i], [bx, bz] = hull[(i + 1) % hull.length];
    const ex = bx - ax, ez = bz - az;
    const nenner = dx * ez - dz * ex;
    if (Math.abs(nenner) < 1e-12) continue;
    const t = (ax * ez - az * ex) / nenner, u = (ax * dz - az * dx) / nenner;
    if (t > 0 && u >= 0 && u <= 1) best = Math.max(best, t);
  }
  return best;
}

/** Dreiecksliste ohne die Dreiecke der genannten Körperteile. */
function dreieckeOhne(g, ohne) {
  const idx = g.index.array;
  const teil = g.attributes.teil.array;
  const behalten = [];
  for (let t = 0; t < idx.length; t += 3) {
    if (!ohne.includes(teil[idx[t]])) behalten.push(idx[t], idx[t + 1], idx[t + 2]);
  }
  return behalten;
}
