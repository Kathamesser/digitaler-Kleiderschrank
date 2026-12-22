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
import { fussVermessen } from "./socken-foto.js";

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

// Sitz des Shirts (Christian, 22.12.2026). Das Shirt hat eine eigene Hülle, die auf dem Prozessor aus der
// verformten Figur berechnet wird. Boden sind die Dreiecke der Haut darunter: Jeder Punkt liegt über seinem
// Hautpunkt, entlang der Oberflächenrichtung, am Rumpf 1 cm, auf Schultern und Ärmeln 0,5 cm. So bleiben
// Brust, Zwischenraum und Abfall unter der Brust sichtbar. Nur in engen Mulden (Achsel, Unterbrustfalte,
// zwischen großen Brüsten) würden sich die Stoffflächen sonst durchdringen; dort wird der Stoff ein wenig
// nach außen gespannt („im Zweifel lieber etwas weiter weg oder gestreckt“, Christian).
const SHIRT = { rumpf: 0.01, aermel: 0.005, schritte: 16 };

// Lagenkette (Christian, 22.12.2026): Jede Lage bezieht sich auf die äußerste Lage darunter, nicht nur auf die Haut.
//   Brust:   Haut →1 cm→ BH-Körbchen →1 cm→ Shirt   (Körbchen zum Rand hin auf 4 mm dünner; nur als Unterlage
//            für das Shirt, gezeichnet wird der BH wie online mit 4 mm)
//   Band:    Haut →4 mm→ BH-Band →1 cm→ Shirt       Träger: Haut →4 mm→ Träger →0,5 cm→ Shirt
//   Bund:    Haut →4 mm→ Hose →1 cm→ Shirt          Bauch:  Haut →1 cm→ Shirt
//   Hüfte:   Haut →4 mm→ Unterhose = Hose (gleiche Höhe, kein Unterhosenrand)
// POLSTER = was das Körbchen in der Mitte über die 4 mm hinaus aufträgt; RAND = Breite, auf der es ausläuft.
const POLSTER = 0.006, POLSTER_RAND = 0.01;
// Unter der Brust (Regel Christian, 22.12.2026): Mit y als Senkrechte nach unten geht das Shirt ab der Brustspitze
// nicht mehr enger zum Körper als 90°, es fällt also höchstens senkrecht. HANG = wie viel Meter es je Meter nach
// unten trotzdem zurück dürfte; 0 = genau diese Regel. Später je Material einstellbar (weicher Stoff etwas mehr).
const HANG = 0;
// BH-Form unter dem Shirt (Christian, 22.12.2026): Unter dem Shirt gilt der BH als gepolstertes Körbchen, in dem die
// Nippel größtenteils verschwinden (auffuellen = Glättungsschritte). Das Shirt richtet sich dort nach dieser Form,
// nicht nach der Haut. Der BH selbst wird unverändert gezeichnet (4 mm über der Haut, Aussehen wie online). (Zusammenschieben der Brüste wurde ausprobiert und auf Wunsch von Christian wieder entfernt.)
const BH_FORM = { auffuellen: 40 };
// Hosenbündchen am Bein (Vorlage Christian, 22.12.2026): Höhe des Bündchens und Länge, auf der sich der Stoff
// darüber aufbauscht (bis „dicke“ weiter außen), in Metern
// Socken an den Zehen (Christian, 22.12.2026): Der Stoff umschließt vorne alle Zehen zusammen, einzelne Zehen sind
// nicht zu sehen. Dafür liegt über dem Vorfuß eine eigene Kappe (wie die verstärkte Spitze einer Socke): eine glatte
// Fläche, die von einem Punkt im Vorfuß aus in jeder Richtung bis knapp über den äußersten Punkt der Socke reicht.
// spitze = Abstand dieses Punkts hinter der Fußspitze, winkel = wie weit die Kappe nach hinten reicht (Grad ab vorne),
// ringe/teile = Auflösung, luft = Abstand über der Socke (Mitte … Rand).
const KAPPE = { spitze: 0.045, winkel: 100, ringe: 20, teile: 56, luft: [0.0015, 0.0004] };
const BUENDCHEN = { hoehe: 0.07, bausch: 0.14, dicke: 0.012 };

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
uniform sampler2D kSockenMuster; // eigene Socken: Schnittmuster aus dem Foto (socken-foto.js)
uniform vec3 kSockenFoto;       // an (0/1), Höhe des Bündchens über dem Knick, Länge des Musters (Meter)
varying vec2 kSocke;            // s = Weg entlang der Socke, t = Anteil rund herum (0 vorne … 1 hinten)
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
      // Beinbündchen nach Vorlage (Christian, 22.12.2026): 7 cm elastischer Strick, eng anliegend, mit
      // waagerechten Raffungen (leicht gewellt) und feinen senkrechten Rippen, oben eine Naht. Darüber bauscht
      // sich der Stoff etwas auf (Form im Vertex-Shader, BUENDCHEN), mit weichen senkrechten Falten.
      float winkel = atan(kNorm.z, kNorm.x);                      // rund ums Bein, aus der Flächenrichtung
      float hb = p.y - saum;
      if (hb < ${BUENDCHEN.hoehe.toFixed(3)}) {
        float welle = p.y + 0.0012 * sin(winkel * 9.0);
        farbe *= 0.92 * (0.72 + 0.28 * smoothstep(-0.7, 0.8, sin(welle * 6.2832 / 0.008)));
        farbe *= 0.9 + 0.1 * smoothstep(-0.4, 0.4, sin(winkel * 60.0));
        farbe *= mix(0.55, 1.0, smoothstep(0.002, 0.006, ${BUENDCHEN.hoehe.toFixed(3)} - hb));   // Naht und Schatten oben
        farbe *= mix(0.8, 1.0, smoothstep(0.0, 0.006, hb));       // Kante unten
      } else if (hb < ${(BUENDCHEN.hoehe + BUENDCHEN.bausch).toFixed(3)}) {
        float t = (hb - ${BUENDCHEN.hoehe.toFixed(3)}) / ${BUENDCHEN.bausch.toFixed(3)};
        farbe *= 1.0 - 0.14 * (1.0 - t) * (0.5 + 0.5 * sin(winkel * 7.0 + hb * 25.0));
      }
      // Seitentaschen nach Vorlage: schräger Eingriff knapp vor der Seitennaht, 3 cm unter dem Bund beginnend,
      // 15 cm lang. Gemessen wird rund um die Hüfte über die Flächenrichtung (0 = vorne, 90° = Seite).
      if (rumpf && kNorm.z > -0.2) {
        float seite = atan(abs(kNorm.x), kNorm.z);
        float oben = bund - 0.03, unten = bund - 0.18;
        if (p.y < oben + 0.004 && p.y > unten - 0.004) {
          float t = clamp((oben - p.y) / (oben - unten), 0.0, 1.0);
          float linie = 0.98 + 0.22 * t;                           // Eingriff läuft nach unten zur Seite
          float d = (seite - linie) * 0.16;                       // ungefähr in Metern (Hüftradius 16 cm)
          float ende = max(p.y - oben, unten - p.y);              // über/unter dem Eingriff
          float dist = max(abs(d), ende);
          farbe *= mix(0.45, 1.0, smoothstep(0.001, 0.003, dist));                  // Eingriff
          if (d > 0.0 && d < 0.015 && ende < 0.0) farbe *= 0.8 + 0.2 * smoothstep(0.0, 0.015, d); // Schatten dahinter
          if (d < 0.0 && d > -0.005 && ende < 0.0) farbe *= 1.12;                      // Kante der Tasche
        }
      }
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
  if (kAn[2] > 0.5 && kSockenFoto.x > 0.5) {
    // Eigene Socken aus einem Foto: Farbe aus dem Schnittmuster, Höhe aus dem Foto
    if ((rumpf || fuss) && kSocke.x < kSockenFoto.y) {
      vec4 m = texture2D(kSockenMuster, vec2(kSocke.y, 1.0 - (kSockenFoto.y - kSocke.x) / kSockenFoto.z));
      farbe = pow(m.rgb, vec3(2.2)) * naht(kSockenFoto.y - kSocke.x);
      return 1.0;
    }
  } else if (kAn[2] > 0.5 && (rumpf || fuss)) {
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
attribute vec2 socke;
varying vec2 kSocke;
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
    // Lage auf der Socke (s, t) je Eckpunkt, für eigene Socken aus einem Foto. Oberhalb der Knie: s sehr groß = keine Socke
    this.fuss = fussVermessen(g.attributes.position.array, g.index.array);
    const socke = new Float32Array(2 * g.attributes.position.count);
    for (let i = 0, p = g.attributes.position.array; i < socke.length / 2; i++) {
      const [s, t] = p[3 * i + 1] < marke.schritt - 0.1 ? this.fuss.st(p[3 * i], p[3 * i + 1], p[3 * i + 2]) : [p[3 * i + 1], 0];
      socke[2 * i] = s; socke[2 * i + 1] = t;
    }
    g.setAttribute("socke", new THREE.BufferAttribute(socke, 2));
    // Polster der BH-Körbchen je Eckpunkt (Meter über die 4 mm hinaus), berechnet sobald die Maske geladen ist
    g.setAttribute("polster", new THREE.BufferAttribute(new Float32Array(g.attributes.position.count), 1));

    const laden = (name, fertig) => {
      const t = new THREE.TextureLoader().load(BILD(name), fertig);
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
      kBhMaske: { value: laden("bh_maske.png", () => this.polsterBerechnen()) },
      kBhRahmen: { value: new THREE.Vector4(0, 0, 1, 1) },
      kBhTraeger: { value: new THREE.Vector3(0, 0, -1) },
      kBhBand: { value: new THREE.Vector3(0, 0, 1) },
      kSockenMuster: { value: null }, kSockenFoto: { value: new THREE.Vector3(0, 0, 1) },
    };
    fetch(BILD("bh_maske.json"))
      .then((antwort) => antwort.json())
      .then((w) => {
        const [x, y, b, h] = w.rahmen;
        this.werte.kBhRahmen.value.set(x + b / 2, y + h / 2, b, h);
        this.werte.kBhTraeger.value.set(w.traeger_x, w.traeger_halbe_breite, w.traeger_oben_y);
        this.werte.kBhBand.value.set(w.band_unten, w.band_oben, w.seitennaht_x);
        this.bhWerte = w;
        this.polsterBerechnen();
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

    // Zehenkappe der Socken (siehe KAPPE), Form je Figur in kappeRechnen()
    this.kappeVorbereiten(g);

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
    this.kappeMesh.visible = an[2] > 0.5;
    this.formAnpassen();
  }

  /**
   * Eigene Socken aus einem Foto (Ergebnis von sockeAusschneiden) statt der Sharely-Socken, null = wieder Sharely-Socken.
   * Angezogen werden sie wie bisher mit anziehen({ socken: true }).
   */
  sockenAusFoto(schnitt) {
    this.werte.kSockenMuster.value?.dispose();
    const stoff = this.kappeMesh.material;
    stoff.map?.dispose();
    const bild = (farbraum) => {
      const t = new THREE.CanvasTexture(schnitt.muster);
      t.anisotropy = 4; t.colorSpace = farbraum;
      return t;
    };
    // Der Kleidungs-Shader rechnet die Bildfarben selbst um (wie bei den anderen Bildern), die Zehenkappe überlässt es Three.js
    this.werte.kSockenMuster.value = schnitt ? bild(THREE.NoColorSpace) : null;
    this.werte.kSockenFoto.value.set(schnitt ? 1 : 0, schnitt?.oben ?? 0, schnitt?.laenge ?? 1);
    stoff.map = schnitt ? bild(THREE.SRGBColorSpace) : null;
    stoff.vertexColors = !schnitt;   // die dunklere Naht gehört zu den Sharely-Socken
    stoff.needsUpdate = true;
    if (schnitt) this.kappeMuster(schnitt);
  }

  /** Lage der Zehenkappe auf dem Schnittmuster: einmal an der Standardfigur bestimmt, gilt dann für jede Figur. */
  kappeMuster(schnitt) {
    const g = this.koerper.geometry, geo = this.kappeMesh.geometry, n = geo.attributes.position.count;
    this.kappeRechnen(g.attributes.position.array, g.attributes.normal.array);
    const q = geo.attributes.position.array, uv = new Float32Array(2 * n);
    for (let i = 0; i < n; i++) {
      const [s, t] = this.fuss.st(q[3 * i], q[3 * i + 1], q[3 * i + 2]);
      uv[2 * i] = t;
      uv[2 * i + 1] = Math.max(0.002, 1 - (schnitt.oben - s) / schnitt.laenge);
    }
    geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    this.formAnpassen(); // Form wieder für die aktuelle Figur
  }

  /**
   * Shader einbauen. art: "haut" (Körper; nicht zeichnen, wo Unterwäsche oder Hose liegt), "huelle"
   * (Lagen 1–2 dicht auf der Haut) oder "shirt" (Lage 3 auf der eigenen, lockeren Hülle).
   */
  einbauen(shader, art) {
    Object.assign(shader.uniforms, this.werte);
    const istShirt = art === "shirt";
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\n${VERT_KOPF}${istShirt ? "attribute vec3 kOrt, kOrtNormale;" : "uniform float kAn[5];\nuniform float kKnoechel;"}`)
      .replace("#include <morphtarget_vertex>", `#include <morphtarget_vertex>
        kTeil = teil; kSocke = socke;
        ${istShirt ? "kPos = kOrt; kNorm = kOrtNormale;" : "kPos = position; kNorm = normal;"}
        ${art === "huelle" ? `float kBausch = 0.0;
        if (kAn[3] > 0.5) {   // Hose: über dem Beinbündchen bauscht sich der Stoff auf (BUENDCHEN)
          float hb = position.y - kKnoechel - 0.012 - ${BUENDCHEN.hoehe.toFixed(3)};
          kBausch = ${BUENDCHEN.dicke.toFixed(4)} * smoothstep(-0.004, 0.008, hb) * (1.0 - smoothstep(0.0, ${BUENDCHEN.bausch.toFixed(3)}, hb));
        }
        transformed += normalize(objectNormal) * (${ABSTAND.toFixed(4)} + kBausch);` : ""}`);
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

  /**
   * Einmalig, sobald BH-Maske (Bild) und Anschlusswerte (JSON) da sind: je Eckpunkt der Standardfigur
   * - polster: wie dick das Körbchen dort über die 4 mm hinaus aufträgt (0 … POLSTER, zum Rand hin auslaufend)
   * - bhDa: ob dort ein Teil des BH liegt (Körbchen, Band, Träger). Gleiche Regeln wie im Shader (Abschnitt BH).
   */
  polsterBerechnen() {
    const w = this.bhWerte, bild = this.werte.kBhMaske.value.image;
    if (!w || !bild?.naturalWidth || this.bhDa) return;
    const B = bild.naturalWidth, H = bild.naturalHeight;
    const leinwand = document.createElement("canvas");
    leinwand.width = B; leinwand.height = H;
    const ctx = leinwand.getContext("2d");
    ctx.drawImage(bild, 0, 0);
    const px = ctx.getImageData(0, 0, B, H).data;
    const [rx, ry, rb, rh] = w.rahmen; // links, unten, Breite, Höhe in Metern
    const zeile = (y) => Math.round((1 - (y - ry) / rh) * H - 0.5); // Bildzeile 0 = oben
    const spalte = (x) => Math.round(((x - rx) / rb) * B - 0.5);
    // Körbchen = Maske oberhalb des Bands; weichgezeichnet (Kasten, RAND breit), damit die Dicke ausläuft
    const korb = new Float32Array(B * H);
    const bandOben = zeile(w.band_oben);
    for (let j = 0; j < Math.min(H, bandOben); j++) for (let i = 0; i < B; i++) korb[j * B + i] = px[4 * (j * B + i) + 3] > 127 ? 1 : 0;
    const r = Math.max(1, Math.round((POLSTER_RAND / rb) * B));
    const weich = (feld, quer) => {
      const aus = new Float32Array(B * H);
      for (let j = 0; j < H; j++) for (let i = 0; i < B; i++) {
        let summe = 0;
        for (let d = -r; d <= r; d++) {
          const ii = quer ? i + d : i, jj = quer ? j : j + d;
          if (ii >= 0 && ii < B && jj >= 0 && jj < H) summe += feld[jj * B + ii];
        }
        aus[j * B + i] = summe / (2 * r + 1);
      }
      return aus;
    };
    const dick = weich(weich(korb, true), false);
    const g = this.koerper.geometry, pos = g.attributes.position.array, teil = g.attributes.teil.array;
    const n = g.attributes.position.count;
    const polster = g.attributes.polster.array;
    this.bhDa = new Uint8Array(n);
    for (let k = 0; k < n; k++) {
      if (teil[k] !== TEIL.rumpf) continue;
      const x = pos[3 * k], y = pos[3 * k + 1], z = pos[3 * k + 2], ax = Math.abs(x), vorne = z > 0;
      let da = false;
      if (vorne && y < w.traeger_oben_y) {
        const i = spalte(x), j = zeile(y);
        if (i >= 0 && i < B && j >= 0 && j < H) {
          if (px[4 * (j * B + i) + 3] > 127) da = true;
          // Körbchen: nur innen voll dick, ab der Seitennaht nicht mehr
          if (ax < w.seitennaht_x) polster[k] = POLSTER * Math.min(1, Math.max(0, (dick[j * B + i] - 0.5) * 2));
        }
      }
      if (Math.abs(ax - w.traeger_x) < w.traeger_halbe_breite && y < this.marke.schulter + 0.06 && y >= (vorne ? w.traeger_oben_y : w.band_unten)) da = true;
      if (!vorne && y > w.band_unten && y < w.band_oben) da = true;
      this.bhDa[k] = da ? 1 : 0;
    }
    g.attributes.polster.needsUpdate = true;
    this.formAnpassen();
  }

  /**
   * Boden für das Shirt je Eckpunkt: wie weit die äußerste angezogene Lage darunter über der Haut liegt
   * (0 = Haut, 4 mm = Unterwäsche/Hose, bis 1 cm = BH-Körbchen). Gleiche Höhen wie im Shader.
   */
  unterlage(k, basis, teil) {
    if (teil[k] !== TEIL.rumpf) return 0;
    const an = this.werte.kAn.value, y = basis[3 * k + 1], m = this.marke;
    if (an[1] > 0.5 && this.bhDa?.[k]) return ABSTAND + this.koerper.geometry.attributes.polster.array[k];
    if (an[3] > 0.5 && y < m.taille - 0.015 && y > m.knoechel + 0.012) return ABSTAND; // Hose
    if (an[0] > 0.5 && y < m.taille - 0.035 && y > m.schritt - 0.085) return ABSTAND; // Unterhose
    return 0;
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

  /** Einmalig: Punkte des Vorfußes je Seite und das Netz der Kappe (Ringe um die Fußrichtung, beide Füße). */
  kappeVorbereiten(g) {
    const n = g.attributes.position.count, pos = g.attributes.position.array, teil = g.attributes.teil.array;
    let spitze = -1e9;
    for (let i = 0; i < n; i++) if (teil[i] === TEIL.fuss) spitze = Math.max(spitze, pos[3 * i + 2]);
    const seiten = [[], []];
    for (let i = 0; i < n; i++) {
      if (teil[i] === TEIL.fuss && pos[3 * i + 2] > spitze - 2 * KAPPE.spitze) seiten[pos[3 * i] > 0 ? 0 : 1].push(i);
    }
    const { ringe, teile } = KAPPE, jeFuss = (ringe + 1) * teile;
    const index = [];
    for (let f = 0; f < 2; f++) for (let r = 0; r < ringe; r++) for (let t = 0; t < teile; t++) {
      const a = f * jeFuss + r * teile + t, b = f * jeFuss + r * teile + (t + 1) % teile;
      index.push(a, a + teile, b, b, a + teile, b + teile);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(3 * 2 * jeFuss), 3));
    // Am Rand eine etwas dunklere Naht, wie bei einer eingesetzten Spitze
    const farbe = new Float32Array(3 * 2 * jeFuss), grund = new THREE.Color(FARBEN.socken);
    for (let f = 0; f < 2; f++) for (let r = 0; r <= ringe; r++) for (let t = 0; t < teile; t++) {
      const h = r >= ringe - 1 ? 0.78 : 0.95;
      farbe.set([grund.r * h, grund.g * h, grund.b * h], 3 * (f * jeFuss + r * teile + t));
    }
    geo.setAttribute("color", new THREE.BufferAttribute(farbe, 3));
    geo.setIndex(index);
    this.kappeMesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0 }));
    this.kappeMesh.frustumCulled = false;
    this.kappeMesh.visible = false;
    this.koerper.add(this.kappeMesh);
    this.kappeNetz = { seiten };
  }

  /** Form der Zehenkappe für die aktuelle Figur. p = verformte Figur, nrm = Oberflächenrichtungen. */
  kappeRechnen(p, nrm) {
    const { ringe, teile, winkel, luft } = KAPPE, jeFuss = (ringe + 1) * teile;
    const grenze = (winkel * Math.PI) / 180;
    const q = this.kappeMesh.geometry.attributes.position.array;
    this.kappeNetz.seiten.forEach((punkte, f) => {
      // Sockenfläche (4 mm über der Haut) der Punkte im Vorfuß
      const s = punkte.map((i) => [0, 1, 2].map((c) => p[3 * i + c] + nrm[3 * this.shirtNetz.vertreter[i] + c] * ABSTAND));
      let cx = 0, unten = 1e9, oben = -1e9, vorn = -1e9;
      for (const [x, y, z] of s) { cx += x; vorn = Math.max(vorn, z); }
      cx /= s.length;
      for (const [x, y, z] of s) if (z > vorn - 2 * KAPPE.spitze + 0.01) { unten = Math.min(unten, y); oben = Math.max(oben, y); }
      const c = [cx, (unten + oben) / 2, vorn - KAPPE.spitze];
      // je Richtung (Ring = Winkel ab vorne, Teil = rund herum) der weiteste Punkt
      const weit = new Float32Array(jeFuss);
      const zelle = (dx, dy, dz) => {
        const r = Math.hypot(dx, dy, dz), al = Math.acos(Math.max(-1, Math.min(1, dz / r)));
        const be = Math.atan2(dy, dx);
        return [Math.round((al / grenze) * ringe), ((Math.round((be / (2 * Math.PI)) * teile) % teile) + teile) % teile, r];
      };
      for (const [x, y, z] of s) {
        const [ri, ti, r] = zelle(x - c[0], y - c[1], z - c[2]);
        if (ri > ringe + 1) continue;
        for (let dr = -1; dr <= 1; dr++) for (let dt = -1; dt <= 1; dt++) {    // auch die Nachbarzellen, damit nichts durchsticht
          const rr = ri + dr, tt = (ti + dt + teile) % teile;
          if (rr < 0 || rr > ringe) continue;
          weit[rr * teile + tt] = Math.max(weit[rr * teile + tt], r);
        }
      }
      // Lücken füllen und weich machen, nie kleiner werden
      let h = weit;
      for (let it = 0; it < 12; it++) {
        const neu = Float32Array.from(h);
        for (let r = 0; r <= ringe; r++) for (let t = 0; t < teile; t++) {
          let sum = 0, m = 0;
          for (let dr = -1; dr <= 1; dr++) for (let dt = -1; dt <= 1; dt++) {
            const rr = r + dr, tt = (t + dt + teile) % teile;
            if (rr < 0 || rr > ringe || !h[rr * teile + tt]) continue;
            sum += h[rr * teile + tt]; m++;
          }
          if (m) neu[r * teile + t] = Math.max(weit[r * teile + t], sum / m);
        }
        h = neu;
      }
      for (let r = 0; r <= ringe; r++) for (let t = 0; t < teile; t++) {
        const al = (r / ringe) * grenze, be = (t / teile) * 2 * Math.PI;
        const d = [Math.sin(al) * Math.cos(be), Math.sin(al) * Math.sin(be), Math.cos(al)];
        const rad = (h[r * teile + t] || 0) + luft[0] + (luft[1] - luft[0]) * (r / ringe);
        const k = 3 * (f * jeFuss + r * teile + t);
        for (let a = 0; a < 3; a++) q[k + a] = c[a] + d[a] * rad;
      }
    });
    const geo = this.kappeMesh.geometry;
    geo.attributes.position.needsUpdate = true;
    geo.computeVertexNormals();
  }

  /**
   * BH-Form für die aktuelle Figur (siehe BH_FORM). p = verformte Figur, nrm = Oberflächenrichtungen (je Vertreter).
   * Gibt die Verschiebung gegenüber Haut + Lagenkette zurück und setzt nrm im Körbchen auf die Richtung der
   * geformten Fläche. Nur für das Shirt: Der sichtbare BH bleibt so, wie er ist (Aussehen wie online,
   * Christian 22.12.2026); das Shirt legt sich aber über ein gepolstertes, glattes Körbchen.
   */
  bhFormRechnen(p, nrm) {
    const g = this.koerper.geometry, n = g.attributes.position.count;
    const { start, nachbar, vertreter } = this.shirtNetz;
    const polster = g.attributes.polster.array;
    const korb = [];
    for (let i = 0; i < n; i++) if (vertreter[i] === i && polster[i] > 0) korb.push(i);
    const imKorb = new Uint8Array(n);
    for (const i of korb) imKorb[i] = 1;
    // Fläche des Körbchens (Haut + 4 mm + Polster)
    const a = new Float32Array(3 * n);
    for (const i of korb) {
      const k = 3 * i, d = ABSTAND + polster[i];
      a[k] = p[k] + nrm[k] * d; a[k + 1] = p[k + 1] + nrm[k + 1] * d; a[k + 2] = p[k + 2] + nrm[k + 2] * d;
    }
    // a) Nippel auspolstern: Das Körbchen wird zu einer glatten Kuppel. Glätten in Paaren aus einem Schritt zur
    //    Mitte der Nachbarn und einem etwas größeren zurück (Taubin), so verschwinden kleine Buckel wie der
    //    Nippel, die Brust als Ganzes schrumpft aber nicht. Zum Körbchenrand hin wirkt es immer schwächer.
    const b = new Float32Array(3 * n);
    for (let s = 0; s < 2 * BH_FORM.auffuellen; s++) {
      const f = s % 2 ? -0.53 : 0.5;
      for (const i of korb) {
        let mx = 0, my = 0, mz = 0, m = 0;
        for (let k = start[i]; k < start[i + 1]; k++) {
          const j = nachbar[k];
          if (!imKorb[j]) continue;
          mx += a[3 * j]; my += a[3 * j + 1]; mz += a[3 * j + 2]; m++;
        }
        const k = 3 * i, w = m ? f * (polster[i] / POLSTER) : 0;
        b[k] = a[k] + w * (mx / (m || 1) - a[k]); b[k + 1] = a[k + 1] + w * (my / (m || 1) - a[k + 1]); b[k + 2] = a[k + 2] + w * (mz / (m || 1) - a[k + 2]);
      }
      for (const i of korb) { const k = 3 * i; a[k] = b[k]; a[k + 1] = b[k + 1]; a[k + 2] = b[k + 2]; }
    }
    // Richtung der geformten Fläche
    const fn = new Float32Array(3 * n), idx = g.index.array;
    for (let t = 0; t < idx.length; t += 3) {
      const [i0, i1, i2] = [vertreter[idx[t]], vertreter[idx[t + 1]], vertreter[idx[t + 2]]];
      if (!imKorb[i0] || !imKorb[i1] || !imKorb[i2]) continue;
      const A = 3 * i0, B = 3 * i1, C = 3 * i2;
      const ux = a[B] - a[A], uy = a[B + 1] - a[A + 1], uz = a[B + 2] - a[A + 2];
      const vx = a[C] - a[A], vy = a[C + 1] - a[A + 1], vz = a[C + 2] - a[A + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      for (const e of [A, B, C]) { fn[e] += nx; fn[e + 1] += ny; fn[e + 2] += nz; }
    }
    // Ab hier gilt für das Shirt die Richtung der BH-Fläche (sonst brächte der Abstand entlang der Hautrichtung den Nippel zurück)
    for (const i of korb) {
      const k = 3 * i, l = Math.hypot(fn[k], fn[k + 1], fn[k + 2]);
      if (l > 0) { nrm[k] = fn[k] / l; nrm[k + 1] = fn[k + 1] / l; nrm[k + 2] = fn[k + 2] / l; }
    }
    // Ergebnis: Verschiebung gegenüber Haut + Lagenkette
    const extra = new Float32Array(3 * n);
    for (const i of korb) {
      const k = 3 * i, d = ABSTAND + polster[i];
      for (let c = 0; c < 3; c++) extra[k + c] = a[k + c] - (p[k + c] + nrm[k + c] * d);
    }
    return extra;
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
      const an = this.werte.kAn.value;
      if (an[2] > 0.5 || an[4] > 0.5) this.formRechnen();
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
    for (let i = 0; i < n; i++) {
      if (vertreter[i] !== i) continue;
      const k = 3 * i, l = Math.hypot(nrm[k], nrm[k + 1], nrm[k + 2]) || 1;
      nrm[k] /= l; nrm[k + 1] /= l; nrm[k + 2] /= l;
    }
    const teil = g.attributes.teil.array;
    const basis = g.attributes.position.array;
    if (this.werte.kAn.value[2] > 0.5) this.kappeRechnen(p, nrm);
    const extra = this.werte.kAn.value[1] > 0.5 && this.bhDa ? this.bhFormRechnen(p, nrm) : null;
    // 3. Abstand: Boden ist die äußerste Lage darunter (Lagenkette oben), darauf Rumpf 1 cm, Ärmel 0,5 cm;
    //    je mehr die Fläche nach oben zeigt (Schultern), desto näher liegt der Stoff, bis 0,5 cm.
    //    Der Boden wird über die Nachbarn leicht weich gemacht, damit BH- und Bundkanten als Kontur
    //    durchscheinen statt als harte Stufe (nur ein Schritt, damit sich der BH sichtbar abhebt, Christian 22.12.2026).
    let boden = new Float32Array(n);
    for (let i = 0; i < n; i++) if (dabei[i] && vertreter[i] === i) boden[i] = this.unterlage(i, basis, teil);
    for (let i = 0; i < n; i++) if (vertreter[i] !== i) boden[vertreter[i]] = Math.max(boden[vertreter[i]], this.unterlage(i, basis, teil));
    const bhHier = new Uint8Array(n);
    for (let i = 0; i < n; i++) if (dabei[i] && vertreter[i] === i && extra && this.bhDa[i] && teil[i] === TEIL.rumpf) bhHier[i] = 1;
    for (let s = 0; s < 1; s++) {
      const neu = Float32Array.from(boden);
      for (let i = 0; i < n; i++) {
        if (!dabei[i] || vertreter[i] !== i || start[i] === start[i + 1]) continue;
        let summe = boden[i];
        for (let k = start[i]; k < start[i + 1]; k++) summe += boden[nachbar[k]];
        neu[i] = summe / (start[i + 1] - start[i] + 1);
      }
      boden = neu;
    }
    const q = this.shirtGeo.attributes.position.array;
    for (let i = 0; i < n; i++) {
      const k = 3 * i, v = 3 * vertreter[i];
      const nx = nrm[v], ny = nrm[v + 1], nz = nrm[v + 2];
      let d = ABSTAND;
      if (dabei[i]) d = boden[vertreter[i]] + (teil[i] === TEIL.arm ? SHIRT.aermel : SHIRT.rumpf - (SHIRT.rumpf - SHIRT.aermel) * Math.max(0, ny));
      q[k] = p[k] + nx * d; q[k + 1] = p[k + 1] + ny * d; q[k + 2] = p[k + 2] + nz * d;
      // über dem BH folgt das Shirt dessen Form (ausgepolstert), nicht der Haut
      if (extra && dabei[i]) { q[k] += extra[v]; q[k + 1] += extra[v + 1]; q[k + 2] += extra[v + 2]; }
    }
    // 3b. Unter der Brust herabhängen (Christian, 22.12.2026): Vorne fällt der Stoff von der Brust nach unten nur
    //     langsam zurück, höchstens HANG Meter nach hinten je Meter nach unten, statt in die Unterbrustfalte zu
    //     ziehen. Je weiter die Brust vorsteht, desto länger hängt der Stoff, ganz von selbst.
    //     a) je senkrechtem Streifen (1 cm) den Punkt suchen, von dem der Stoff herabhängt (größtes z − HANG·y),
    //     b) daraus je Punkt ausrechnen, wie weit er nach vorne muss,
    //     c) quer zu den Seiten hin abfallen lassen und leicht weich machen (sonst reißt es an der Brustseite auf),
    //     d) den Stoff nur nach vorne schieben.
    {
      const { brust, taille } = this.marke;
      const zone = [];
      for (let i = 0; i < n; i++) {
        if (!dabei[i] || vertreter[i] !== i || teil[i] !== TEIL.rumpf || start[i] === start[i + 1]) continue;
        const yb = basis[3 * i + 1];
        if (yb < brust.y + 0.03 && yb > taille - 0.15 && basis[3 * i + 2] > 0) zone.push(i);
      }
      // a) je Streifen der vorderste Punkt (bei HANG = 0 die Brustspitze dieses Streifens) und seine Höhe
      const roh = new Map();
      const nr = (k) => Math.round(q[k] / 0.01);
      for (const i of zone) {
        const k = 3 * i, wert = q[k + 2] - HANG * q[k + 1], alt = roh.get(nr(k));
        if (!alt || wert > alt.m) roh.set(nr(k), { m: wert, y: q[k + 1] });
      }
      // b) quer weich machen: Der Vorhang fällt zur Seite hin höchstens 45° ab (1 cm je cm), so legt sich der Stoff
      //    um die Seite der Brust herum, statt dort eine offene Kante zu bilden
      const streifen = new Map();
      for (const s of roh.keys()) {
        let best = null;
        for (const [t, v] of roh) {
          const m = v.m - 0.01 * Math.abs(s - t);
          if (!best || m > best.m) best = { m, y: v.y };
        }
        streifen.set(s, best);
      }
      let schub = new Float32Array(n);
      for (const i of zone) {
        const k = 3 * i, st = streifen.get(nr(k));
        // an den Flanken (Haut zeigt zur Seite) läuft die Regel aus, dort hängt nichts herab
        const vorne = Math.min(1, Math.max(0, (Math.max(nrm[k + 2], -nrm[k + 1]) - 0.2) / 0.4));
        if (st && q[k + 1] < st.y) schub[i] = Math.max(0, st.m + HANG * q[k + 1] - q[k + 2]) * vorne;
      }
      // c) leicht weich machen; unter dem Saum läuft die Verschiebung auf 0 aus
      const imRand = new Uint8Array(n), zoneDa = new Uint8Array(n);
      for (const i of zone) zoneDa[i] = 1;
      for (const i of zone) if (basis[3 * i + 1] < taille - 0.13) imRand[i] = 1;
      for (let s = 0; s < 6; s++) {
        const neu = Float32Array.from(schub);
        for (const i of zone) {
          if (imRand[i]) continue;
          let summe = schub[i], m = 1;
          for (let k = start[i]; k < start[i + 1]; k++) { const j = nachbar[k]; if (zoneDa[j]) { summe += schub[j]; m++; } }
          neu[i] = summe / m;
        }
        schub = neu;
      }
      // d) nur nach vorne schieben
      for (const i of zone) q[3 * i + 2] += imRand[i] ? 0 : schub[i];
      // e) BH vor Shirt (Christian, 22.12.2026): Der BH liegt über der Haut, das Shirt über dem BH. Kommt ein
      //    Punkt des Shirts der Oberfläche darunter (BH, sonst Haut) zu nah oder liegt er dahinter, wird er
      //    darüber geschoben, im Zweifel mit einer kleinen Wölbung. Gesucht wird in einem Raster aus 2-cm-Würfeln.
      {
        const ZELLE = 0.035, LUFT = 0.006;
        const zelle = (x, y, z) => `${Math.floor(x / ZELLE)},${Math.floor(y / ZELLE)},${Math.floor(z / ZELLE)}`;
        const raster = new Map();
        for (let j = 0; j < n; j++) {
          if (teil[j] !== TEIL.rumpf || vertreter[j] !== j) continue;
          const yb = basis[3 * j + 1];
          if (yb > brust.y + 0.12 || yb < taille - 0.17) continue;
          const k = 3 * j, d = this.unterlage(j, basis, teil);
          const b = [p[k] + nrm[k] * d, p[k + 1] + nrm[k + 1] * d, p[k + 2] + nrm[k + 2] * d];
          if (extra && d > 0) { b[0] += extra[k]; b[1] += extra[k + 1]; b[2] += extra[k + 2]; }
          const key = zelle(...b);
          if (!raster.has(key)) raster.set(key, []);
          raster.get(key).push(j, b);
        }
        for (let i = 0; i < n; i++) {
          if (!dabei[i] || vertreter[i] !== i || teil[i] !== TEIL.rumpf) continue;
          const yb = basis[3 * i + 1];
          if (yb > brust.y + 0.1 || yb < taille - 0.15) continue;
          const k = 3 * i;
          const cx = Math.floor(q[k] / ZELLE), cy = Math.floor(q[k + 1] / ZELLE), cz = Math.floor(q[k + 2] / ZELLE);
          for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) {
            const liste = raster.get(`${cx + dx},${cy + dy},${cz + dz}`);
            if (!liste) continue;
            for (let m = 0; m < liste.length; m += 2) {
              const j = 3 * liste[m], b = liste[m + 1];
              const ex = q[k] - b[0], ey = q[k + 1] - b[1], ez = q[k + 2] - b[2];
              const hoehe = ex * nrm[j] + ey * nrm[j + 1] + ez * nrm[j + 2];           // über dem BH-Punkt
              const quer = Math.hypot(ex - hoehe * nrm[j], ey - hoehe * nrm[j + 1], ez - hoehe * nrm[j + 2]);
              // auch etwas entfernte Hautpunkte zählen, weil ein gedehntes Dreieck sonst zwischen seinen Ecken durchsticht
              if (quer < 0.035 && hoehe < LUFT && hoehe > -0.04) {
                const t = (LUFT - hoehe) * (1 - quer / 0.035);
                q[k] += nrm[j] * t; q[k + 1] += nrm[j + 1] * t; q[k + 2] += nrm[j + 2] * t;
              }
            }
          }
        }
      }
    }
    // 4. Schutzregel für enge Mulden: Liegt der Mittelpunkt der Nachbarn weiter außen, rückt der Punkt entlang
    //    seiner Oberflächenrichtung nach außen (nie seitlich, damit Saum und Aufdruck nicht verrutschen). Mit
    //    wenigen Schritten wirkt das nur in engen Falten; breite Formen wie die Brust bleiben erhalten. Dabei
    //    gleicht sich auch der Übergang Rumpf 1 cm → Ärmel 0,5 cm an der Achsel fließend aus.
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
        // über dem BH nur kurz weich machen, damit dessen Kanten im Licht sichtbar bleiben
        if (!dabei[i] || vertreter[i] !== i || (bhHier[i] && s >= 2)) continue;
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
