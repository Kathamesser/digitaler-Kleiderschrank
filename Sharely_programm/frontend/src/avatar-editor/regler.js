// Alle Regler des Avatar-Konfigurators: Schlüssel, Beschriftung und Morph Target.
// Verbindliche Quelle ist docs/avatar/AVATAR-REGLER.md, die Schlüssel kommen aus
// docs/avatar/FIGUR-DATENMODELL.md. Wer hier etwas ändert, zieht beide Dokumente nach.
//
// Einfach erklärt: Jeder Schieberegler geht von −100 bis +100, 0 ist die Mitte (Standardfigur).
// Nach links verformt er die Figur in die eine Richtung (z. B. schlanker), nach rechts in die andere
// (z. B. fülliger). Dazu gehören je zwei Verformungen im 3D-Modell: min_… (links) und max_… (rechts).
// Diese Datei ist nur eine Liste mit Rechenregeln, sie zeichnet nichts selbst.

/**
 * Version der Regler-Zuordnung, wird mit jeder Figur gespeichert (FIGUR-DATENMODELL.md).
 * 2 (01.12.2026): Geschlecht nur noch −100/0/+100; die Körpergröße stellt allein der Regler „Körpergröße“ ein,
 * alle anderen Regler ändern sie nicht mehr (siehe GROESSE_CM). „Alter“ heißt jetzt „Körperhaltung“ (Schlüssel `alter`).
 * 3 (15.12.2026): Der Regler „Körpergröße“ hat eine neue Skala in cm (GROESSE_REGLER_CM), damit er von 110 bis 220 cm reicht.
 * Figuren mit Version 1 und 2 rechnet figurUmrechnen() um.
 */
export const REGLER_VERSION = 4;

/**
 * Geschlecht ist eine Auswahl aus drei Stufen statt eines stufenlosen Reglers (Entscheidung Christian, 01.12.2026).
 * Gespeichert wird weiter ein Reglerwert, aber nur −100, 0 oder +100.
 */
export const GESCHLECHT_STUFEN = [
  { wert: -100, name: "Weiblich" },
  { wert: 0, name: "Neutral" },
  { wert: 100, name: "Männlich" },
];

/** Nächste erlaubte Geschlecht-Stufe zu einem beliebigen Wert (für alte Figuren mit Zwischenwerten). */
export function geschlechtStufe(v) {
  return GESCHLECHT_STUFEN.reduce((a, b) => (Math.abs(b.wert - v) < Math.abs(a.wert - v) ? b : a)).wert;
}

/**
 * Feste Körpergröße (Entscheidung Christian, 01.12.2026): Die Größe stellt allein der Regler „Körpergröße“ ein.
 * Viele andere Targets verändern in MakeHuman nebenbei auch die Größe, z. B. Geschlecht (±7 cm),
 * Körperhaltung/age (bis −105,8 cm), Beinlängen (bis +10,4 cm), Oberkörper-Länge, Rückenlänge, Halslänge.
 * Diese Größenänderung wird über das height-Target wieder herausgerechnet. Wer also die Beine länger macht,
 * bekommt längere Beine bei gleicher Gesamtgröße: Der ganze Körper wird dafür gleichmäßig etwas kleiner skaliert.
 * Werte = cm Körpergröße bei vollem Target (wirkung_je_target_cm in messpunkte.json). Die Zahlen hier sind
 * der Stand der GLB vom 12.10.2026 (alle ab 0,3 cm); der Konfigurator überschreibt sie beim Laden mit
 * groessenWirkungSetzen(), dann zählen alle Targets aus messpunkte.json.
 */
const GROESSE_CM = {
  min_height: -36.7, max_height: 72.3,
  min_gender: -7.0, max_gender: 7.1, min_age: -105.8, max_age: -2.2,
  "max_armslegs_upperlegs-height-decr-incr": 10.4, "min_armslegs_upperlegs-height-decr-incr": -7.5,
  "max_measure_upperleg-height-decr-incr": 10.4, "min_measure_upperleg-height-decr-incr": -7.5,
  "max_armslegs_lowerlegs-height-decr-incr": 8.1, "min_armslegs_lowerlegs-height-decr-incr": -5.9,
  "max_measure_lowerleg-height-decr-incr": 8.1, "min_measure_lowerleg-height-decr-incr": -5.9,
  "max_torso_scale-vert-decr-incr": 10.3, "min_torso_scale-vert-decr-incr": -4.3,
  "max_measure_napetowaist-dist-decr-incr": 7.8, "min_measure_napetowaist-dist-decr-incr": -4.6,
  "max_measure_waisttohip-dist-decr-incr": 7.6, "min_measure_waisttohip-dist-decr-incr": -4.8,
  "max_measure_neck-height-decr-incr": 3.0, "min_measure_neck-height-decr-incr": -3.0,
  max_bodyproportions: 0.5, min_bodyproportions: -0.3, "min_armslegs_foot-scale-decr-incr": 0.3,
};

/**
 * Wirkung jedes Targets auf alle Messstellen in cm (wirkung_je_target_cm aus messpunkte.json) und die Maße der
 * Standardfigur. Damit rechnet das Rechenmodell für die Schlösser (siehe halten()). Vor dem Laden kennt es nur
 * die Körpergröße (GROESSE_CM).
 */
const WIRKUNG = {};
const STANDARD_CM = {};
for (const [t, cm] of Object.entries(GROESSE_CM)) WIRKUNG[t] = { koerpergroesse: cm };

/** Aktuelle Werte aus messpunkte.json übernehmen (nach einem Neubau der GLB stimmen sie dann automatisch). */
export function wirkungSetzen(messpunkte) {
  for (const [t, w] of Object.entries(messpunkte?.wirkung_je_target_cm || {})) {
    WIRKUNG[t] = { ...w };
    if (Number.isFinite(w?.koerpergroesse)) GROESSE_CM[t] = w.koerpergroesse;
  }
  for (const [band, m] of Object.entries(messpunkte?.masse || {})) STANDARD_CM[band] = m.standardfigur_cm;
  STANDARD_CM.koerpergroesse = messpunkte?.koerpergroesse?.standardfigur_cm;
  beinGewichteSetzen();
}

/**
 * Grenzen einzelner Regler, wo die volle Spanne −100…+100 keinen erwachsenen Menschen ergibt.
 * Noch ein VORSCHLAG, die Entscheidung im Team ist offen (BRAIN.md, offene Fragen):
 * - alter (Regler „Körperhaltung“): −31 entspricht min_age = 0,31, in MakeHuman etwa 18 Jahre (AVATAR-REGLER.md 3.1)
 * Die Körpergröße hat keine Reglergrenze mehr, sondern eine Grenze in cm (GROESSE_GRENZEN_CM).
 */
export const GRENZEN = {
  alter: { min: -31, max: 100 },
};

/**
 * Erlaubte Körpergröße in cm je Geschlecht (Entscheidung Christian, 15.12.2026), mit und ohne Schloss an der Größe.
 * Neutral deckt alles ab, was Frau und Mann können. Vorher war der Regler fest auf −40 bis +45 begrenzt. Das war als
 * „etwa 144 bis 205 cm“ gedacht, hing aber vom Geschlecht ab, weil bei offenem Schloss gender die Größe mitverändert
 * (Mann ging nur bis 158 cm). Jetzt geht der Größenregler (und bei offenem Schloss jeder andere Regler, der die Größe
 * ändert) nur so weit, bis die Figur diese Grenze erreicht; der Rest der Spur ist dunkel wie bei den anderen Grenzen.
 * Wie so kleine bzw. große Figuren entstehen, steht bei GROESSE_STUFE2.
 */
export const GROESSE_GRENZEN_CM = {
  weiblich: { min: 110, max: 210 },
  maennlich: { min: 120, max: 220 },
  neutral: { min: 110, max: 220 },
};

/** Grenzen für das Geschlecht dieser Reglerwerte (Stufe −100/0/+100). */
export function groesseGrenzen(regler) {
  const g = geschlechtStufe(regler?.geschlecht || 0);
  return GROESSE_GRENZEN_CM[g < 0 ? "weiblich" : g > 0 ? "maennlich" : "neutral"];
}

/**
 * Skala des Reglers „Körpergröße“ (seit regler_version 3): cm gegenüber der Standardfigur (165,9 cm) bei −100 bzw. +100.
 * Gewählt so, dass −100 = 110 cm und +100 = 220 cm ist (kleinste bzw. größte Grenze oben). Bei festem Schloss ist das
 * genau die Größe der Figur, bei offenem Schloss kommt hinzu, was andere Regler (z. B. Geschlecht) an Größe ändern.
 */
const GROESSE_REGLER_CM = { min: -55.9, max: 54.1 };

// Ein Eintrag: [schluessel, Anzeige, Target ohne min_/max_, links, rechts, Messband aus messpunkte.json]
const GRUNDFORM = [
  ["geschlecht", "Geschlecht", "gender", "weiblich", "männlich"],
  ["alter", "Körperhaltung", "age", "straffer", "gebeugter"],
  ["gewicht", "Gewicht", "weight", "schlanker", "fülliger"],
  ["muskeln", "Muskeln", "muscle", "weniger", "mehr"],
  ["koerpergroesse", "Körpergröße", "height", "kleiner", "größer", "koerpergroesse"],
  ["proportionen", "Proportionen", "bodyproportions", "weniger idealisiert", "idealisierter"],
];

// Maße: Target measure_<band>-decr-incr, links kleiner/kürzer, rechts größer/länger
const MASSE = [
  ["brustumfang", "Brustumfang", "bust-circ"],
  ["unterbrustumfang", "Unterbrustumfang", "underbust-circ"],
  ["taillenumfang", "Taillenumfang", "waist-circ"],
  ["hueftumfang", "Hüftumfang", "hips-circ"],
  ["halsumfang", "Halsumfang", "neck-circ"],
  ["halslaenge", "Halslänge", "neck-height"],
  ["schulterbreite", "Schulterbreite", "shoulder-dist"],
  ["brustbreite_vorn", "Brustbreite vorn", "frontchest-dist"],
  ["rueckenlaenge", "Rückenlänge", "napetowaist-dist"],
  ["abstand_taille_huefte", "Abstand Taille bis Hüfte", "waisttohip-dist"],
  ["oberarmumfang", "Oberarmumfang", "upperarm-circ"],
  ["oberarmlaenge", "Oberarmlänge", "upperarm-length"],
  ["unterarmlaenge", "Unterarmlänge", "lowerarm-length"],
  ["handgelenkumfang", "Handgelenkumfang", "wrist-circ"],
  ["oberschenkelumfang", "Oberschenkelumfang", "thigh-circ"],
  ["knieumfang", "Knieumfang", "knee-circ"],
  ["wadenumfang", "Wadenumfang", "calf-circ"],
  ["knoechelumfang", "Knöchelumfang", "ankle-circ"],
].map(([schluessel, name, band]) => [schluessel, name, `measure_${band}-decr-incr`, "kleiner", "größer", band]);

/**
 * Verknüpfter Regler „Beinlänge“ (Entscheidung Christian, 01.12.2026): ersetzt die Regler Oberschenkellänge und
 * Unterschenkellänge (Maße) sowie Oberschenkel-Länge und Unterschenkel-Länge (Arme, Beine), die in MakeHuman
 * doppelt vorkamen und gleich wirkten. Er bewegt measure_upperleg-height und measure_lowerleg-height so, dass
 * Ober- und Unterschenkel um denselben Prozentsatz länger bzw. kürzer werden (Gewichte siehe beinGewichteSetzen).
 * cm-Wert und Schloss: Schrittlänge.
 */
const BEIN_OBEN = "measure_upperleg-height-decr-incr";
const BEIN_UNTEN = "measure_lowerleg-height-decr-incr";
const BEINLAENGE = ["beinlaenge", "Beinlänge", null, "kürzer", "länger", "schrittlaenge"];
// Stand GLB 12.10.2026; beinGewichteSetzen() rechnet sie nach dem Laden aus messpunkte.json neu
const BEIN_ZIELE = [
  { target: BEIN_OBEN, min: 0.56, max: 0.53 },
  { target: BEIN_UNTEN, min: 1, max: 1 },
];
function beinGewichteSetzen() {
  const ob = STANDARD_CM["upperleg-height"], un = STANDARD_CM["lowerleg-height"];
  for (const seite of ["min", "max"]) {
    const po = Math.abs(WIRKUNG[`${seite}_${BEIN_OBEN}`]?.["upperleg-height"] || 0) / ob;
    const pu = Math.abs(WIRKUNG[`${seite}_${BEIN_UNTEN}`]?.["lowerleg-height"] || 0) / un;
    if (!(po > 0 && pu > 0)) continue;
    // Der Teil mit der stärkeren prozentualen Wirkung wird abgeschwächt, der andere wirkt voll
    BEIN_ZIELE[0][seite] = po > pu ? pu / po : 1;
    BEIN_ZIELE[1][seite] = po > pu ? 1 : po / pu;
  }
}

/**
 * Zweite Stufe der Körpergröße (Entscheidung Christian, 15.12.2026): Das height-Target allein reicht nur bis ca. 137 cm
 * (Mann) bzw. 123 cm (Frau). Ist es zu 97 % ausgeschöpft (GRENZE_ANTEIL), kürzt bzw. verlängert der Größenregler
 * zusätzlich Halslänge, Rückenlänge, Oberkörper-Länge, Abstand Taille–Hüfte, Oberschenkel und Unterschenkel, und zwar
 * gleichmäßig: alle Abschnitte um denselben Anteil ihrer Standardlänge. Rückenlänge und Oberkörper-Länge wirken auf
 * denselben Abschnitt (Nacken bis Taille) und teilen sich seinen Anteil je zur Hälfte (teilen: 2), sonst würde der
 * Rücken doppelt so stark kürzer. Ist einer am Anschlag, machen die anderen allein weiter. Gesperrte Maße bleiben (ist die Schrittlänge gesperrt, bleiben die Beine, wie sie sind).
 * Die Reglerwerte dieser Regler ändern sich dabei nicht, die Verkürzung kommt nur aus dem Größenregler dazu.
 */
const GROESSE_STUFE2 = [
  { target: "measure_napetowaist-dist-decr-incr", band: "napetowaist-dist", schloesser: ["napetowaist-dist"], teilen: 2 },
  { target: "torso_scale-vert-decr-incr", band: "napetowaist-dist", schloesser: ["napetowaist-dist"], teilen: 2 },
  { target: "measure_waisttohip-dist-decr-incr", band: "waisttohip-dist", schloesser: ["waisttohip-dist"] },
  { target: "measure_neck-height-decr-incr", band: "neck-height", schloesser: ["neck-height"] },
  { target: BEIN_OBEN, band: "upperleg-height", schloesser: ["schrittlaenge", "upperleg-height"] },
  { target: BEIN_UNTEN, band: "lowerleg-height", schloesser: ["schrittlaenge", "lowerleg-height"] },
];

const KOERPERFORM = [
  ["oberkoerper_tiefe", "Oberkörper Tiefe", "torso_scale-depth-decr-incr", "flacher", "tiefer"],
  ["oberkoerper_laenge", "Oberkörper Länge", "torso_scale-vert-decr-incr", "kürzer", "länger", "napetowaist-dist"],
  ["v_form", "V-Form", "torso_vshape-decr-incr", "weniger", "mehr", "schulterbreite_ruecken"],
  ["brustmuskeln", "Brustmuskeln", "torso_muscle-pectoral-decr-incr", "weniger", "mehr"],
  ["rueckenmuskeln", "Rückenmuskeln", "torso_muscle-dorsi-decr-incr", "weniger", "mehr"],
  ["huefte_breite", "Hüfte Breite", "hip_scale-horiz-decr-incr", "schmaler", "breiter", "hips-circ"],
  ["huefte_tiefe", "Hüfte Tiefe", "hip_scale-depth-decr-incr", "flacher", "tiefer"],
  ["huefte_hoehe", "Hüfte Höhe", "hip_scale-vert-decr-incr", "niedriger", "höher"],
  ["bauch", "Bauch", "stomach_pregnant-decr-incr", "flacher", "runder", "waist-circ"],
  ["po", "Po", "buttocks_volume-decr-incr", "kleiner", "größer", "hips-circ"],
  ["brustgroesse", "Brustgröße", "breast_breastsize", "kleiner", "größer", "bust-circ"],
  ["brustform", "Brustform", "breast_breastfirmness", "weicher", "fester"],
  ["brusthoehe", "Brusthöhe", "breast_trans-down-up", "tiefer", "höher"],
];

/**
 * Brustgröße bei Geschlecht weiblich weiter nach oben (Christian, 22.12.2026): +100 entspricht dort dem
 * 1,7-fachen max_breast_breastsize (Morph Targets wirken linear, über 1 ist erlaubt). Darüber wird die Form kantig.
 * Seit regler_version 4.
 */
export const BRUST_MAX_WEIBLICH = 1.7;

/**
 * Brusthöhe (Christian, 22.12.2026): Die Standardfigur hat die Brust zu tief. Der Regler deckt deshalb
 * 0 … 2 × max_breast_trans-down-up ab: −100 = Form der Standardfigur, 0 = 1 × (Brust ca. 1,8 cm höher),
 * +100 = 2 ×. min_breast_trans-down-up (noch tiefer) wird nicht benutzt.
 */
export const BRUSTHOEHE_VERSATZ = 100;

const ARME_BEINE = [
  ["fussgroesse", "Fußgröße", "armslegs_foot-scale-decr-incr", "kleiner", "größer", "fusslaenge"],
  ["oberarme", "Oberarme", "armslegs_upperarm-fat-decr-incr", "schlanker", "kräftiger", "upperarm-circ"],
  ["oberschenkel", "Oberschenkel", "armslegs_upperleg-fat-decr-incr", "schlanker", "kräftiger", "thigh-circ"],
  ["unterschenkel", "Unterschenkel", "armslegs_lowerleg-fat-decr-incr", "schlanker", "kräftiger", "calf-circ"],
];

/**
 * Targets ohne eigenen Regler mehr: bleiben immer 0. Ober-/Unterschenkellänge (Doppelungen, ersetzt durch
 * „Beinlänge“); Oberkörper Breite, Taillenhöhe und Beinstellung (Entscheidung Christian, 01.12.2026: abgedeckt
 * durch die Maße-Regler bzw. für die Passform ohne Bedeutung).
 */
const STILLGELEGT = [
  "armslegs_upperlegs-height-decr-incr", "armslegs_lowerlegs-height-decr-incr",
  "torso_scale-horiz-decr-incr", "hip_waist-down-up", "armslegs_leg-valgus-decr-incr",
];
// Schlüssel dieser gelöschten Regler, fallen beim Umrechnen alter Figuren weg
const GELOESCHT = ["oberkoerper_breite", "taillenhoehe", "beinstellung"];

// Macht aus einer Listenzeile (siehe oben) einen Regler mit benannten Feldern und seinen Grenzen
// (Standard −100 bis +100, für die Körperhaltung die engere Grenze aus GRENZEN)
// ziele = welche Targets der Regler bewegt und wie stark (Gewicht je Seite); normal genau eins mit Gewicht 1
const alsRegler = (gruppe) => ([schluessel, name, target, links, rechts, band]) => ({
  schluessel, name, target, links, rechts, band, gruppe, ...(GRENZEN[schluessel] || { min: -100, max: 100 }),
  ziele: schluessel === "beinlaenge" ? BEIN_ZIELE : [{ target, min: 1, max: 1 }],
});

// Fachliche Gruppen: Davon hängt die Logik ab (Besitzer eines Maßes ist der Regler aus „masse“, der Figurtyp stellt
// nur Maße-Regler ein, seine Grundform sind die „grundform“-Regler). Wo ein Regler angezeigt wird, steht in GRUPPEN.
const FACHLICH = {
  grundform: GRUNDFORM.map(alsRegler("grundform")),
  masse: [...MASSE, BEINLAENGE].map(alsRegler("masse")),
  koerperform: KOERPERFORM.map(alsRegler("koerperform")),
  arme_beine: ARME_BEINE.map(alsRegler("arme_beine")),
};

/** Alle 41 Regler als flache Liste. */
export const REGLER = Object.values(FACHLICH).flat();
const NACH_SCHLUESSEL = Object.fromEntries(REGLER.map((r) => [r.schluessel, r]));

/**
 * Bereiche des Editors in Anzeige-Reihenfolge (Einsortierung Christian, 01.12.2026): Die Arm- und Bein-Maße stehen
 * unter „Arme, Beine, Füße“ (Arme, dann Beine, dann Fuß), unter „Maße“ bleibt der Rumpf. Fachlich bleiben sie Maße.
 */
const ARME_BEINE_ANZEIGE = [
  "oberarmumfang", "oberarme", "oberarmlaenge", "unterarmlaenge", "handgelenkumfang",
  "beinlaenge", "oberschenkelumfang", "oberschenkel", "knieumfang", "wadenumfang", "unterschenkel", "knoechelumfang",
  "fussgroesse",
];
export const GRUPPEN = [
  { id: "grundform", name: "Grundform", regler: FACHLICH.grundform },
  { id: "masse", name: "Maße", regler: FACHLICH.masse.filter((r) => !ARME_BEINE_ANZEIGE.includes(r.schluessel)) },
  { id: "koerperform", name: "Körperform", regler: FACHLICH.koerperform },
  { id: "arme_beine", name: "Arme, Beine, Füße", regler: ARME_BEINE_ANZEIGE.map((k) => NACH_SCHLUESSEL[k]) },
];

/**
 * Schlösser (Entscheidung Christian, 01.12.2026): Gesperrt wird ein Maß (Messband), nicht ein Regler. Den Wert
 * hält dann sein „Besitzer“: der Regler unter „Maße“ mit diesem Band, sonst der erste Regler mit diesem Band.
 * Andere Regler mit demselben Band (z. B. „Po“ beim Hüftumfang) bleiben beweglich, der Besitzer gleicht aus.
 * Die Körpergröße hält kein Regler, sondern der Größenausgleich über height.
 */
export const BESITZER = {};
for (const r of [...REGLER.filter((x) => x.gruppe === "masse"), ...REGLER]) {
  if (r.band && !(r.band in BESITZER)) BESITZER[r.band] = r.schluessel;
}

/**
 * Verknüpfter Regler „Gesamtumfang“ (AVATAR-REGLER.md Abschnitt 4, Vorschlag): verschiebt alle
 * Umfang-Maße gleichzeitig, jeweils mit Gewicht 1,0. Er ist nur eine Bedienhilfe und wird nicht gespeichert.
 */
export const GESAMTUMFANG = {
  brustumfang: 1, unterbrustumfang: 1, taillenumfang: 1, hueftumfang: 1, halsumfang: 1, oberarmumfang: 1,
  handgelenkumfang: 1, oberschenkelumfang: 1, knieumfang: 1, wadenumfang: 1, knoechelumfang: 1,
};

/** Die 20 Figurtypen (AVATAR-REGLER.md 3.5). Schlüssel = Target ohne max_figur_. */
export const FIGURTYPEN = [
  ["frau_apfel", "Apfel", "Mitte fülliger, Beine schlank"],
  ["frau_birne", "Birne", "Hüfte breiter als Schultern"],
  ["frau_birne-kraeftig", "Birne, kräftig", "breite Hüften, kräftige Oberschenkel"],
  ["frau_sanduhr-kurvig", "Sanduhr, kurvig", "schmale Taille, kurvige Brust und Hüfte"],
  ["frau_sanduhr-schlank", "Sanduhr, schlank", "schmale Taille, schlanker"],
  ["frau_v-form", "V-Form", "Schultern betont, Hüfte schmal"],
  ["frau_rechteck", "Rechteck", "Taille kaum betont"],
  ["frau_raute", "Raute", "Mitte und Hüfte etwas breiter, Schultern schmal"],
  ["frau_saeule", "Schlanke Säule", "schlank, gerade"],
  ["frau_bauchbetont", "Bauchbetont", "runder Bauch, sonst schlank"],
  ["frau_vollschlank", "Vollschlank", "rundum füllig"],
  ["mann_apfel", "Apfel", "Bauch und Brust fülliger"],
  ["mann_birne", "Birne", "Hüfte breiter als Schultern"],
  ["mann_hueftbetont", "Hüftbetont", "Hüfte und Oberschenkel weicher"],
  ["mann_v-form", "V-Form", "breite Schultern, schmale Hüfte"],
  ["mann_trapez", "Trapez (athletisch)", "breite Schultern, mittlere Taille"],
  ["mann_rechteck", "Rechteck", "gerade, Taille kaum abgesetzt"],
  ["mann_saeule", "Schlanke Säule", "schlank, gerade"],
  ["mann_bauchbetont", "Bauchbetont", "runder Bauch"],
  ["mann_vollschlank", "Vollschlank", "sehr füllig, großer Bauch"],
].map(([typ, name, bild]) => ({ typ, name, bild, target: `max_figur_${typ}` }));

/** „Hüftbetont“ gibt es nur als mann_-Target, es wird bei beiden Geschlechtern angeboten. */
export const FUER_BEIDE = ["mann_hueftbetont"];

/**
 * Reglerstellung → Morph-Werte (AVATAR-REGLER.md Abschnitt 1):
 * v < 0 → min_ = −v/100, v > 0 → max_ = v/100, nie beide. Figurtyp: max_figur_<typ> = staerke/100.
 * Fehlende Regler zählen als 0. Ergebnis enthält alle Targets, auch die auf 0.
 */
// Beispiel: Regler „Gewicht“ auf −40 → min_weight = 0,4 und max_weight = 0 (40 % in Richtung „schlanker“).
// sperre: { groesseFest, ziele } wie im Konfigurator (oder nur true/false für groesseFest).
// groesseFest = false: Körpergröße nicht gesperrt, dann gibt es keinen Ausgleich und andere Regler ändern die Größe mit.
export function morphWerte(regler, figurtyp, korrekturCm = 0, sperre = true) {
  return berechnen(regler, figurtyp, korrekturCm, sperre).werte;
}

/**
 * Morph-Werte samt Größe: werte = alle Targets, hoeheCm = was height und zweite Stufe zusammen an Größe liefern,
 * rest = cm, die nicht mehr gehen (height und zweite Stufe am Anschlag; 0 = geht).
 */
function berechnen(regler, figurtyp, korrekturCm = 0, sperre = true) {
  const fest = typeof sperre === "object" ? !!sperre?.groesseFest : !!sperre;
  const gesperrt = new Set(typeof sperre === "object" ? Object.keys(sperre?.ziele || {}) : []);
  const werte = rohWerte(regler, figurtyp);
  // Fest: height gleicht alles aus, was andere Regler an Größe ändern; offen: nur die Wirkung des Größenreglers
  const cm = fest ? groessenBedarf(werte) - korrekturCm
    : werte.min_height * GROESSE_CM.min_height + werte.max_height * GROESSE_CM.max_height;
  const rest = hoeheVerteilen(werte, cm, gesperrt);
  return { werte, hoeheCm: cm, rest: Math.abs(rest) };
}

/** Morph-Werte direkt aus den Reglern, noch ohne Größenausgleich (height = Wirkung des Größenreglers). */
function rohWerte(regler, figurtyp) {
  const werte = {};
  for (const r of REGLER) {
    let v = Math.max(r.min, Math.min(r.max, regler[r.schluessel] || 0));
    if (r.schluessel === "geschlecht") v = geschlechtStufe(v);
    for (const z of r.ziele) {
      werte[`min_${z.target}`] = v < 0 ? (-v / 100) * z.min : 0;
      werte[`max_${z.target}`] = v > 0 ? (v / 100) * z.max : 0;
    }
  }
  // Größenregler: Skala in cm (GROESSE_REGLER_CM), daraus der Anteil am height-Target (kann über 1 liegen,
  // den Teil darüber übernimmt hoeheVerteilen mit der zweiten Stufe)
  const cm = groesseDurchRegler(Math.max(-100, Math.min(100, regler.koerpergroesse || 0)));
  werte.min_height = cm < 0 ? cm / GROESSE_CM.min_height : 0;
  werte.max_height = cm > 0 ? cm / GROESSE_CM.max_height : 0;
  if (geschlechtStufe(regler.geschlecht || 0) === -100) werte.max_breast_breastsize *= BRUST_MAX_WEIBLICH;
  const hoehe = Math.max(-100, Math.min(100, regler.brusthoehe || 0)) + BRUSTHOEHE_VERSATZ;
  werte["min_breast_trans-down-up"] = 0;
  werte["max_breast_trans-down-up"] = hoehe / 100;
  for (const t of STILLGELEGT) { werte[`min_${t}`] = 0; werte[`max_${t}`] = 0; }
  for (const f of FIGURTYPEN) werte[f.target] = 0;
  // Figurtypen wirken seit 01.12.2026 nicht mehr als eigene Form, sondern über Reglerwerte (figurtypAnwenden)
  return werte;
}

/**
 * Größenausgleich (siehe GROESSE_CM): Was alle anderen Targets an cm dazu- oder wegnehmen, wird
 * zur Wirkung des Größenreglers gegengerechnet und wieder auf min_height ODER max_height verteilt
 * (nie beide, AVATAR-REGLER.md Abschnitt 1). Der gespeicherte Reglerwert „koerpergroesse“ bleibt unverändert.
 * Die Targets wirken nicht ganz unabhängig voneinander, bei vielen verstellten Reglern bleibt so ein Rest von
 * bis zu ~1 cm. korrekturCm ist dieser nachgemessene Rest (der Konfigurator misst nach und gleicht ihn aus).
 */
// Beispiel: weiblich (min_gender = 1) macht 7,0 cm kleiner → max_height = 7,0 / 72,3 ≈ 0,097 gleicht das aus.

/** Wie viele cm das height-Target liefern muss: Wirkung des Größenreglers minus alles, was andere Targets ändern. */
function groessenBedarf(werte) {
  let cm = werte.min_height * GROESSE_CM.min_height + werte.max_height * GROESSE_CM.max_height;
  for (const [t, wert] of Object.entries(werte)) {
    if (t !== "min_height" && t !== "max_height" && wert) cm -= wert * (GROESSE_CM[t] || 0);
  }
  return cm;
}

/**
 * Mögliche Grenze bei widersprüchlichen Einstellungen (Entscheidung Christian, 01.12.2026): height wird höchstens
 * zu 97 % genutzt (GRENZE_ANTEIL, der Rest bleibt für den nachgemessenen Ausgleich frei), darüber hilft die zweite
 * Stufe (GROESSE_STUFE2). Reicht auch die nicht, etwa „sehr groß“ und zugleich Körperhaltung ganz links, geht ein
 * Regler nur noch bis zur möglichen Grenze.
 */
const GRENZE_ANTEIL = 0.97;

/**
 * cm auf height verteilen (bis GRENZE_ANTEIL), den Rest gleichmäßig auf die zweite Stufe. Liefert die cm, die
 * trotzdem fehlen; die legt es als Sicherheitsnetz für alte Entwürfe noch auf height (bis 1,5).
 * Gesperrte Beine (Wunsch Christian, 15.12.2026: Ist ein Teil gesperrt, gehen die übrigen allein so weit wie möglich):
 * height nimmt 62 % seiner Wirkung aus den Beinen, die müsste dann der Regler „Beinlänge“ wieder ausgleichen, und der
 * ist schnell am Anschlag (Mann kam so nur bis ca. 158 cm). Deshalb gehen bei gesperrter Schrittlänge zuerst die
 * freien Teile der zweiten Stufe (Hals, Rücken, Oberkörper, Taille–Hüfte) und erst danach height.
 */
function hoeheVerteilen(werte, cm, gesperrt) {
  const seite = cm < 0 ? "min" : "max";
  const voll = GROESSE_CM[`${seite}_height`];
  werte.min_height = 0;
  werte.max_height = 0;
  let rest = cm;
  if (GROESSE_STUFE2.some((t) => t.band.endsWith("leg-height") && t.schloesser.some((b) => gesperrt.has(b)))) {
    rest -= stufeZwei(werte, rest, gesperrt);
  }
  const anteil = rest ? Math.max(0, Math.min(GRENZE_ANTEIL, rest / voll)) : 0;
  werte[`${seite}_height`] = anteil;
  rest -= anteil * voll;
  if (Math.abs(rest) < 1e-6) return 0;
  rest -= stufeZwei(werte, rest, gesperrt);
  if (Math.abs(rest) > 1e-6) werte[`${seite}_height`] = Math.min(1.5, anteil + rest / voll);
  return Math.abs(rest) < 0.01 ? 0 : rest;
}

// Zweite Stufe: Größenänderung cm (negativ = kleiner) gleichmäßig auf die freien Längen verteilen, liefert die
// erreichten cm. Gesucht wird der gemeinsame Anteil s (Anteil der Standardlänge) per Halbierung.
function stufeZwei(werte, cm, gesperrt) {
  const richtung = Math.sign(cm);
  const teile = GROESSE_STUFE2.filter((t) => !t.schloesser.some((b) => gesperrt.has(b))).map((t) => {
    const lMin = WIRKUNG[`min_${t.target}`]?.[t.band] ?? GROESSE_CM[`min_${t.target}`] ?? 0;
    const lMax = WIRKUNG[`max_${t.target}`]?.[t.band] ?? GROESSE_CM[`max_${t.target}`] ?? 0;
    const hMin = GROESSE_CM[`min_${t.target}`] || 0, hMax = GROESSE_CM[`max_${t.target}`] || 0;
    const netto = (werte[`max_${t.target}`] || 0) - (werte[`min_${t.target}`] || 0);
    const laenge = (n) => (n > 0 ? n * lMax : -n * lMin);
    const hoehe = (n) => (n > 0 ? n * hMax : -n * hMin);
    const netto2 = (l) => (l > 0 ? l / lMax : -l / lMin); // Länge → Nettowert
    return { t, netto, laenge, hoehe, netto2, std: (STANDARD_CM[t.band] || 100) / (t.teilen || 1), lMin, lMax };
  }).filter((x) => x.lMin < 0 && x.lMax > 0);
  if (!teile.length) return 0;
  // Nettowert jedes Teils beim gemeinsamen Anteil s (am Anschlag −1 bzw. +1)
  const stand = (x, s) => Math.max(-1, Math.min(1, x.netto2(x.laenge(x.netto) + richtung * s * x.std)));
  const erreicht = (s) => teile.reduce((summe, x) => summe + x.hoehe(stand(x, s)) - x.hoehe(x.netto), 0);
  let lo = 0, hi = 2;
  if (Math.abs(erreicht(hi)) <= Math.abs(cm)) lo = hi;
  else for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (Math.abs(erreicht(m)) < Math.abs(cm)) lo = m; else hi = m; }
  for (const x of teile) {
    const n = stand(x, lo);
    werte[`min_${x.t.target}`] = n < 0 ? -n : 0;
    werte[`max_${x.t.target}`] = n > 0 ? n : 0;
  }
  return erreicht(lo);
}

// Wie viele cm die Körpergröße außerhalb ihrer Grenzen (GROESSE_GRENZEN_CM) läge (0 = geht). Bei festem Größenschloss
// zählt die Sollgröße des Größenreglers, bei offenem Schloss die Größe aus allen Targets (Rechenmodell).
function groesseAusserhalb(regler, figurtyp, sperre) {
  const standard = STANDARD_CM.koerpergroesse || 165.9;
  const cm = standard + (sperre.groesseFest
    ? groesseDurchRegler(regler.koerpergroesse || 0)
    : modellBand(berechnen(regler, figurtyp, 0, sperre).werte, "koerpergroesse"));
  const g = groesseGrenzen(regler);
  return Math.max(0, g.min - cm, cm - g.max);
}

/**
 * Wert des Größenreglers bei offenem Schloss, der die Figur genau so lässt wie jetzt mit festem Schloss
 * (zum Öffnen des Schlosses ohne Sprung).
 */
export function groessenreglerOffen(regler, figurtyp, korrekturCm, sperre) {
  return reglerFuerGroesse(berechnen(regler, figurtyp, korrekturCm, { ...sperre, groesseFest: true }).hoeheCm);
}

/** Rechenmodell: Änderung eines Maßes gegenüber der Standardfigur in cm, linear aus wirkung_je_target_cm. */
export function modellBand(werte, band) {
  let cm = 0;
  for (const [t, w] of Object.entries(werte)) if (w) cm += w * (WIRKUNG[t]?.[band] || 0);
  return cm;
}

/**
 * Gesperrte Maße halten: Stellt die Besitzer-Regler der gesperrten Maße so ein, dass das Rechenmodell für jedes
 * Maß seinen Sollwert trifft. sperre = { groesseFest, ziele: { band: Sollwert im Modell } }.
 * Liefert { regler, ok, fehler }; fehler = größte Abweichung in cm (gesperrtes Maß oder Größenausgleich über
 * seiner Grenze), ok = fehler höchstens toleranz. Nicht ok heißt: Ein Besitzer müsste über seinen Anschlag. Das Ergebnis misst der Konfigurator danach noch am echten Modell nach.
 */
// mitHelfern: Kommt der Besitzer an seinen Anschlag, übernehmen weitere freie Regler mit demselben Maß den Rest
// (z. B. „Bauch“ beim Taillenumfang); nur für Figurtypen, damit Schlösser keine fremden Regler bewegen.
export function halten(regler, figurtyp, sperre, toleranz = 0.3, mitHelfern = false) {
  const r = { ...regler };
  const gesperrteBesitzer = new Set(Object.keys(sperre.ziele || {}).map((band) => BESITZER[band]));
  const liste = Object.entries(sperre.ziele || {}).map(([band, soll]) => {
    const b = NACH_SCHLUESSEL[BESITZER[band]];
    const helfer = mitHelfern ? REGLER.filter((x) => x.band === band && x !== b && !gesperrteBesitzer.has(x.schluessel)) : [];
    return { band, soll, b, besitzer: b ? [b, ...helfer] : [] };
  }).filter((e) => e.b);
  const ist = (x, band) => modellBand(morphWerte(x, figurtyp, 0, sperre), band);
  for (let runde = 0; runde < 12 && liste.length; runde++) {
    let groessterFehler = 0;
    for (const e of liste) {
      const jetzt = ist(r, e.band);
      const fehl = e.soll - jetzt;
      groessterFehler = Math.max(groessterFehler, Math.abs(fehl));
      if (Math.abs(fehl) < 0.01) continue;
      // Wer stellt nach: der erste Regler (Besitzer, dann Helfer), der in die nötige Richtung noch Platz hat
      let x = e.b;
      for (const kandidat of e.besitzer) {
        const vk = r[kandidat.schluessel];
        const hochK = ist({ ...r, [kandidat.schluessel]: vk + 1 }, e.band) - jetzt;
        const runterK = jetzt - ist({ ...r, [kandidat.schluessel]: vk - 1 }, e.band);
        const kannHoch = vk < kandidat.max && hochK && fehl / hochK > 0;
        const kannRunter = vk > kandidat.min && runterK && fehl / runterK < 0;
        if (kannHoch || kannRunter) { x = kandidat; break; }
      }
      const k = x.schluessel;
      const v = r[k];
      // Steigung (cm je Reglerschritt) nach oben und nach unten, im Modell gemessen
      const hoch = ist({ ...r, [k]: v + 1 }, e.band) - jetzt;
      const runter = jetzt - ist({ ...r, [k]: v - 1 }, e.band);
      let neu = v;
      if (hoch && fehl / hoch > 0) neu = v + fehl / hoch;
      else if (runter && fehl / runter < 0) neu = v + fehl / runter;
      if (v > 0 && neu < 0) neu = 0; // über neutral hinweg: erst bis 0, dann mit der Steigung der anderen Seite
      if (v < 0 && neu > 0) neu = 0;
      r[k] = Math.max(x.min, Math.min(x.max, neu));
    }
    if (groessterFehler < 0.02) break;
  }
  let fehler = 0;
  for (const e of liste) for (const x of e.besitzer) r[x.schluessel] = Math.round(r[x.schluessel]);
  for (const e of liste) {
    fehler = Math.max(fehler, Math.abs(e.soll - ist(r, e.band)));
  }
  fehler = Math.max(fehler, berechnen(r, figurtyp, 0, sperre).rest, groesseAusserhalb(r, figurtyp, sperre));
  return { regler: r, ok: fehler <= toleranz, fehler };
}

/**
 * Figurtyp als einmalige Aktion (Entscheidung Christian, 01.12.2026): Ein Figurtyp ist keine eigene Form und wird nicht
 * gemerkt. Anwenden stellt die Maße so ein, wie der Figurtyp sie bei dieser Stärke hätte: Maß der Figur nur mit der
 * Grundform (Geschlecht, Gewicht, Muskeln …) + Wirkung des Figurtyps (wirkung_je_target_cm von max_figur_<typ> × Stärke).
 * Eingestellt wird über den Regler des Maßes (BESITZER), am Anschlag helfen andere freie Regler mit demselben Maß.
 * Gesperrte Maße bleiben, was nicht ganz geht, wird bis zur möglichen Grenze geändert. Weil das Ziel nicht vom
 * jetzigen Stand abhängt, ergibt erneutes Anwenden (z. B. nach dem Öffnen eines Schlosses) dasselbe Ziel.
 * Bänder unter MINDEST_CM bleiben weg, damit nicht jeder Regler ein bisschen wandert.
 * Liefert { regler, teilweise: [Maße nicht ganz erreicht], gesperrt: [gesperrte Maße, die er ändern würde] }.
 */
const MINDEST_CM = 0.3;
export function figurtypAnwenden(regler, typ, staerke, sperre) {
  const basis = { ...Object.fromEntries(REGLER.map((r) => [r.schluessel, 0])), ...regler };
  const grund = Object.fromEntries(REGLER.filter((r) => r.gruppe === "grundform").map((r) => [r.schluessel, basis[r.schluessel]]));
  const grundWerte = morphWerte(grund, null, 0, sperre);
  const wirkung = WIRKUNG[`max_figur_${typ}`] || {};
  const ziele = {};
  const gesperrt = [];
  for (const [band, cmJe] of Object.entries(wirkung)) {
    const cm = cmJe * (staerke / 100);
    const b = NACH_SCHLUESSEL[BESITZER[band]];
    // Auswahl nach der vollen Wirkung (bei 100 %), damit Stärke 0 die Maße auch wieder auf die Grundform stellt
    // Nur Maße mit eigenem Regler unter „Maße“: Bänder wie die Rückenbreite hängen an Körperform-Reglern, die
    // gegen die Schulterbreite arbeiten und sich gegenseitig an den Anschlag treiben würden
    if (band === "koerpergroesse" || !b || b.gruppe !== "masse" || Math.abs(cmJe) < MINDEST_CM) continue;
    if (band in (sperre.ziele || {}) || istGesperrt(b, sperre)) { if (Math.abs(cm) >= MINDEST_CM) gesperrt.push(band); }
    else ziele[band] = modellBand(grundWerte, band) + cm;
  }
  const fehlerVorher = halten(basis, null, sperre, Infinity).fehler;
  const versuch = (anteil) => {
    // anteil < 1 nur, falls sonst ein Schloss oder die Größe nicht zu halten wäre: dann alle Änderungen kürzer
    const jetzt = morphWerte(basis, null, 0, sperre);
    const z = { ...(sperre.ziele || {}) };
    for (const [band, soll] of Object.entries(ziele)) z[band] = modellBand(jetzt, band) + anteil * (soll - modellBand(jetzt, band));
    const erg = halten(basis, null, { groesseFest: sperre.groesseFest, ziele: z }, Infinity, true);
    const schloesser = halten(erg.regler, null, sperre, Infinity).fehler;
    return { regler: erg.regler, ok: schloesser <= Math.max(MINDEST_CM, fehlerVorher + 0.05) };
  };
  let erg = versuch(1);
  if (!erg.ok) {
    let ok = 0, nein = 1;
    for (let i = 0; i < 7; i++) { const m = (ok + nein) / 2; if (versuch(m).ok) ok = m; else nein = m; }
    erg = ok > 0 ? versuch(ok) : { regler: basis };
  }
  const werte = morphWerte(erg.regler, null, 0, sperre);
  const teilweise = Object.keys(ziele).filter((band) => Math.abs(ziele[band] - modellBand(werte, band)) > MINDEST_CM);
  return { regler: erg.regler, teilweise, gesperrt };
}

/** Ob Regler r gerade gesperrt ist (er hält ein gesperrtes Maß bzw. ist die gesperrte Körpergröße). */
export function istGesperrt(r, sperre) {
  if (r.schluessel === "koerpergroesse") return !!sperre.groesseFest;
  return Object.keys(sperre.ziele || {}).some((band) => BESITZER[band] === r.schluessel);
}

/** Ob Regler r die Figur auf v stellen kann, ohne dass ein gesperrtes Maß oder die Größe nicht mehr zu halten ist. */
export function geht(regler, figurtyp, sperre, r, v, toleranz = 0.3) {
  return halten({ ...regler, [r.schluessel]: v }, figurtyp, sperre, toleranz).ok;
}

// Toleranz für Bewegungen: 0,3 cm, oder etwas mehr, wenn der jetzige Stand schon knapp darüber liegt (z. B. weil
// das Nachmessen den Sollwert verschoben hat). So bleibt ein Regler an der Grenze beweglich, statt alles freizugeben.
function toleranzJetzt(regler, figurtyp, sperre) {
  return Math.max(0.3, halten(regler, figurtyp, sperre, Infinity).fehler + 0.05);
}

/**
 * Mögliche Grenze bei widersprüchlichen Einstellungen (Entscheidung Christian, 01.12.2026): Bereich {min, max},
 * in dem sich Regler r bei den übrigen aktuellen Werten und Schlössern bewegen kann. Gesucht wird vom aktuellen
 * Wert aus in beide Richtungen, erst in 5er-Schritten, dann genau. Ein gesperrter Regler steht fest.
 */
export function moeglicherBereich(regler, figurtyp, sperre, r) {
  const jetzt = Math.max(r.min, Math.min(r.max, Math.round(regler[r.schluessel] || 0)));
  if (istGesperrt(r, sperre)) return { min: jetzt, max: jetzt };
  // Ohne Schlösser zählt nur die erlaubte Körpergröße (GROESSE_GRENZEN_CM); Regler ohne Wirkung auf die Größe sind frei
  const ohneSchloss = !sperre.groesseFest && !Object.keys(sperre.ziele || {}).length;
  if (ohneSchloss && !r.ziele.some((z) => GROESSE_CM[`min_${z.target}`] || GROESSE_CM[`max_${z.target}`])) {
    return { min: r.min, max: r.max };
  }
  const tol = toleranzJetzt(regler, figurtyp, sperre);
  const rand = (richtung, grenze) => {
    let ok = jetzt;
    for (let v = jetzt + 5 * richtung; richtung > 0 ? v <= grenze : v >= grenze; v += 5 * richtung) {
      if (!geht(regler, figurtyp, sperre, r, v, tol)) break;
      ok = v;
    }
    while (ok !== grenze && geht(regler, figurtyp, sperre, r, ok + richtung, tol)) ok += richtung;
    return ok;
  };
  return { min: rand(-1, r.min), max: rand(1, r.max) };
}

/** Wie weit Regler r von seinem jetzigen Wert Richtung ziel gehen kann (bleibt an der möglichen Grenze stehen). */
export function bisMoeglich(regler, figurtyp, sperre, r, ziel) {
  const jetzt = Math.round(regler[r.schluessel] || 0);
  const tol = toleranzJetzt(regler, figurtyp, sperre);
  if (geht(regler, figurtyp, sperre, r, ziel, tol)) return ziel;
  let ok = jetzt, nein = ziel; // binäre Suche zwischen machbar und nicht machbar
  while (Math.abs(nein - ok) > 1) {
    const mitte = Math.round((ok + nein) / 2);
    if (geht(regler, figurtyp, sperre, r, mitte, tol)) ok = mitte; else nein = mitte;
  }
  return ok;
}

/**
 * Um wie viele cm der Regler „Körpergröße“ die Figur gegenüber der Standardfigur größer (+) oder kleiner (−) macht.
 * Das ist die Sollgröße, die alle anderen Regler nicht verändern sollen.
 */
export function groesseDurchRegler(v) {
  return v < 0 ? (v / 100) * -GROESSE_REGLER_CM.min : (v / 100) * GROESSE_REGLER_CM.max;
}

/** Umkehrung: Reglerwert „Körpergröße“, der die Figur um cm größer (+) oder kleiner (−) macht (nicht gerundet). */
export function reglerFuerGroesse(cm) {
  return cm < 0 ? (cm / -GROESSE_REGLER_CM.min) * 100 : (cm / GROESSE_REGLER_CM.max) * 100;
}

/**
 * Ältere gespeicherte Figur auf die aktuelle REGLER_VERSION bringen.
 * 1 → 2: Geschlecht auf die nächste Stufe (−100/0/+100) runden. 2 → 3: Körpergröße auf die neue Skala umrechnen
 * (gleiche Größe in cm), alte Längenregler zu „Beinlänge“. 3 → 4: Brustgröße weiblich auf die größere Skala.
 * Liefert null, wenn die Version unbekannt ist.
 */
export function figurUmrechnen(figur) {
  if (!figur) return null;
  const version = figur.regler_version;
  if (version === REGLER_VERSION) return { ...figur, regler: { ...(figur.regler || {}) } };
  if (![1, 2, 3].includes(version)) return null;
  let regler = { ...(figur.regler || {}) };
  if (version <= 2) {
    if (version === 1 && "geschlecht" in regler) regler.geschlecht = geschlechtStufe(regler.geschlecht);
    // 2 → 3: alte Skala der Körpergröße war das height-Target (−36,7 cm bei −100, +72,3 cm bei +100, GLB 12.10.2026)
    if (regler.koerpergroesse) {
      const v = regler.koerpergroesse;
      regler.koerpergroesse = Math.round(reglerFuerGroesse(v < 0 ? (v / 100) * 36.7 : (v / 100) * 72.3));
    }
    regler = beinlaengeUmrechnen(regler);
  }
  // 3 → 4: Brustgröße weiblich hat eine größere Skala, gleiche Form = kleinerer Reglerwert
  if (geschlechtStufe(regler.geschlecht || 0) === -100 && regler.brustgroesse > 0) {
    regler.brustgroesse = Math.round(regler.brustgroesse / BRUST_MAX_WEIBLICH);
  }
  return { ...figur, regler, regler_version: REGLER_VERSION };
}

/** Alte Längenregler (Ober-/Unterschenkel, je zweimal) → ein Wert „beinlaenge“ = Mittelwert der vorhandenen. */
function beinlaengeUmrechnen(regler) {
  for (const k of GELOESCHT) delete regler[k];
  const alt = ["oberschenkellaenge_mass", "unterschenkellaenge_mass", "oberschenkel_laenge", "unterschenkel_laenge"];
  const werte = alt.filter((k) => k in regler).map((k) => regler[k]);
  for (const k of alt) delete regler[k];
  if (werte.length && !("beinlaenge" in regler)) {
    regler.beinlaenge = Math.max(-100, Math.min(100, Math.round(werte.reduce((a, b) => a + b, 0) / werte.length)));
  }
  return regler;
}

/**
 * Alter in Jahren zur Anzeige. MakeHuman: age 0 = 1 Jahr, 0,1875 = 11, 0,5 = 25 (Standard), 1 = 90.
 * Der Regler verschiebt age von 0,5 aus nach links bis 0 bzw. nach rechts bis 1.
 */
// Gerechnet wird stückweise geradlinig zwischen diesen festen Punkten (1, 11, 25 und 90 Jahre).
export function alterInJahren(v) {
  const age = 0.5 + v / 200;
  if (age < 0.1875) return 1 + (age / 0.1875) * 10;
  if (age < 0.5) return 11 + ((age - 0.1875) / 0.3125) * 14;
  return 25 + ((age - 0.5) / 0.5) * 65;
}
