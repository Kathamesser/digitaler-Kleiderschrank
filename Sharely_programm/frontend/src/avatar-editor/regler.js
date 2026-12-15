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
 * Figuren mit Version 1 rechnet figurUmrechnen() um.
 */
export const REGLER_VERSION = 2;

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
 * Erlaubte Körpergröße in cm (Christian, 15.12.2026): gilt für jedes Geschlecht, mit und ohne Schloss an der Größe.
 * Vorher war der Regler fest auf −40 bis +45 begrenzt. Das war als „etwa 144 bis 205 cm“ gedacht, hing aber vom
 * Geschlecht ab, weil bei offenem Schloss gender die Größe mitverändert (Mann ging nur bis 158 cm, Frau nur bis 191 cm).
 * Jetzt geht der Größenregler (und bei offenem Schloss jeder andere Regler, der die Größe ändert) nur so weit,
 * bis die Figur diese Grenze erreicht; der Rest der Spur ist dunkel wie bei den anderen möglichen Grenzen.
 * Erreicht wird das allein über das height-Target, die Beine werden nicht zusätzlich gekürzt (min_height nimmt
 * schon 62 % der Verkleinerung aus den Beinen, die nur 47 % der Größe ausmachen).
 */
export const GROESSE_GRENZEN_CM = { min: 140, max: 205 };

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
];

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
// groesseFest = false: Körpergröße nicht gesperrt, dann gibt es keinen Ausgleich und andere Regler ändern die Größe mit.
export function morphWerte(regler, figurtyp, korrekturCm = 0, groesseFest = true) {
  const werte = rohWerte(regler, figurtyp);
  if (groesseFest) groesseAusgleichen(werte, korrekturCm);
  return werte;
}

/** Morph-Werte direkt aus den Reglern, noch ohne Größenausgleich. */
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
function groesseAusgleichen(werte, korrekturCm) {
  const cm = groessenBedarf(werte) - korrekturCm;
  // Bis 1,0 reicht im Editor immer, weil moeglicherBereich() widersprüchliche Einstellungen verhindert.
  // 1,5 ist nur ein Sicherheitsnetz für alte Entwürfe oder Werte, die nicht über den Editor kamen.
  werte.min_height = cm < 0 ? Math.min(1.5, cm / GROESSE_CM.min_height) : 0;
  werte.max_height = cm > 0 ? Math.min(1.5, cm / GROESSE_CM.max_height) : 0;
}

/** Wie viele cm das height-Target liefern muss: Wirkung des Größenreglers minus alles, was andere Targets ändern. */
function groessenBedarf(werte) {
  let cm = werte.min_height * GROESSE_CM.min_height + werte.max_height * GROESSE_CM.max_height;
  for (const [t, wert] of Object.entries(werte)) {
    if (t !== "min_height" && t !== "max_height" && wert) cm -= wert * (GROESSE_CM[t] || 0);
  }
  return cm;
}

/**
 * Mögliche Grenze bei widersprüchlichen Einstellungen (Entscheidung Christian, 01.12.2026): Der Ausgleich kann
 * höchstens das volle height-Target nutzen (−36,7 bis +72,3 cm). Verlangen die Regler zusammen mehr, etwa
 * „sehr groß“ und zugleich Körperhaltung ganz links, geht ein Regler nur noch bis zur möglichen Grenze.
 * Ein kleiner Rest (GRENZE_ANTEIL) bleibt für den nachgemessenen Ausgleich frei.
 */
const GRENZE_ANTEIL = 0.97;
// Wie viele cm der Größenausgleich über seiner Grenze läge (0 = geht)
function groesseUeberGrenze(werte) {
  const cm = groessenBedarf(werte);
  return Math.max(0, GRENZE_ANTEIL * GROESSE_CM.min_height - cm, cm - GRENZE_ANTEIL * GROESSE_CM.max_height);
}

// Wie viele cm die Körpergröße außerhalb von GROESSE_GRENZEN_CM läge (0 = geht). Bei festem Größenschloss zählt
// die Sollgröße des Größenreglers, bei offenem Schloss die Größe aus allen Targets (Rechenmodell, ohne Ausgleich).
function groesseAusserhalb(regler, figurtyp, groesseFest) {
  const standard = STANDARD_CM.koerpergroesse || 165.9;
  const cm = standard + (groesseFest
    ? groesseDurchRegler(regler.koerpergroesse || 0)
    : modellBand(rohWerte(regler, figurtyp), "koerpergroesse"));
  return Math.max(0, GROESSE_GRENZEN_CM.min - cm, cm - GROESSE_GRENZEN_CM.max);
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
  const ist = (x, band) => modellBand(morphWerte(x, figurtyp, 0, sperre.groesseFest), band);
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
  if (sperre.groesseFest) fehler = Math.max(fehler, groesseUeberGrenze(rohWerte(r, figurtyp)));
  fehler = Math.max(fehler, groesseAusserhalb(r, figurtyp, sperre.groesseFest));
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
  const grundWerte = morphWerte(grund, null, 0, sperre.groesseFest);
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
    const jetzt = morphWerte(basis, null, 0, sperre.groesseFest);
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
  const werte = morphWerte(erg.regler, null, 0, sperre.groesseFest);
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
  return v < 0 ? (-v / 100) * GROESSE_CM.min_height : (v / 100) * GROESSE_CM.max_height;
}

/** Umkehrung: Reglerwert „Körpergröße“, der die Figur um cm größer (+) oder kleiner (−) macht (nicht gerundet). */
export function reglerFuerGroesse(cm) {
  return cm < 0 ? (-cm / GROESSE_CM.min_height) * 100 : (cm / GROESSE_CM.max_height) * 100;
}

/**
 * Ältere gespeicherte Figur auf die aktuelle REGLER_VERSION bringen.
 * 1 → 2: Geschlecht auf die nächste Stufe (−100/0/+100) runden. Liefert null, wenn die Version unbekannt ist.
 */
export function figurUmrechnen(figur) {
  if (!figur) return null;
  // Entwürfe aus der Zeit vor „Beinlänge“ (gleiche Version 2, noch nicht hochgeladen) ebenfalls umrechnen
  if (figur.regler_version === REGLER_VERSION) return { ...figur, regler: beinlaengeUmrechnen({ ...(figur.regler || {}) }) };
  if (figur.regler_version === 1) {
    const regler = { ...(figur.regler || {}) };
    if ("geschlecht" in regler) regler.geschlecht = geschlechtStufe(regler.geschlecht);
    return { ...figur, regler: beinlaengeUmrechnen(regler), regler_version: REGLER_VERSION };
  }
  return null;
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
