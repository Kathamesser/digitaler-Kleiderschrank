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

float kleidung(out vec3 farbe) {
  vec3 p = kPos;
  bool rumpf = kTeil < 0.5;                       // Rumpf, Hals und Beine
  bool arm = kTeil > 0.5 && kTeil < 1.5;
  bool fuss = kTeil > 3.5;
  vec3 q = vec3(abs(p.x), p.y, p.z);              // rechte und linke Seite gleich behandeln
  float s = dot(q - kArmPunkt, kArmRichtung);     // Abstand entlang des Arms ab der Achselnaht

  // ---- Lage 3: T-Shirt ----
  if (kAn[4] > 0.5) {
    // Rundhals: frei bleibt ein Kreis um den Hals (Radius 8,5 cm) oberhalb der Ausschnitthöhe, vorne tiefer
    float ausschnitt = kHals - 0.028 * smoothstep(0.0, 0.07, p.z - kHalsZ);
    bool hals = length(p.xz - vec2(0.0, kHalsZ)) < 0.085 && p.y > ausschnitt;
    float saum = kHuefte + 0.035;
    float aermel = 0.14;
    bool koerperTeil = rumpf && p.y > saum && !hals;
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
      if (kAn[4] > 0.5) farbe *= mix(0.6, 1.0, smoothstep(0.0, 0.015, kHuefte + 0.035 - p.y)); // Schatten unter dem Shirt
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
    stoff.onBeforeCompile = (shader) => this.einbauen(shader, true);
    stoff.customProgramCacheKey = () => "sharely-kleidung";
    this.mesh = new THREE.Mesh(huelle, stoff);
    // Gleiche Morph-Werte wie der Körper: dieselbe Liste wird geteilt, setzeMorphWerte() wirkt also auf beide
    this.mesh.morphTargetInfluences = koerper.morphTargetInfluences;
    this.mesh.morphTargetDictionary = koerper.morphTargetDictionary;
    this.mesh.frustumCulled = false;
    koerper.add(this.mesh);

    // Haut: wo Kleidung liegt, wird sie nicht gezeichnet (sonst könnte sie bei extremen Reglern durchstechen)
    const haut = koerper.material;
    haut.onBeforeCompile = (shader) => this.einbauen(shader, false);
    haut.customProgramCacheKey = () => "sharely-haut";
    haut.needsUpdate = true;
  }

  /** Welche Teile angezogen sind, z. B. { unterhose: true, bh: false, shirt: true, hose: true, socken: true } */
  anziehen(teile) {
    const an = this.werte.kAn.value;
    ["unterhose", "bh", "socken", "hose", "shirt"].forEach((name, i) => (an[i] = teile[name] ? 1 : 0));
  }

  einbauen(shader, istKleidung) {
    Object.assign(shader.uniforms, this.werte);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\n${VERT_KOPF}`)
      .replace("#include <morphtarget_vertex>", `#include <morphtarget_vertex>
        kPos = position; kNorm = normal; kTeil = teil;
        ${istKleidung ? `transformed += normalize(objectNormal) * ${ABSTAND.toFixed(4)};` : ""}`);
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>\n${GLSL_KLEIDUNG}`)
      .replace("#include <color_fragment>", `#include <color_fragment>
        vec3 kFarbe = vec3(0.0);
        float kLage = kleidung(kFarbe);
        ${istKleidung ? "if (kLage < 0.5) discard; diffuseColor.rgb = kFarbe;" : "if (kLage > 0.5) discard;"}`);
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
