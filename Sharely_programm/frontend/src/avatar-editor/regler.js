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

/** Aktuelle Werte aus messpunkte.json übernehmen (nach einem Neubau der GLB stimmen sie dann automatisch). */
export function groessenWirkungSetzen(wirkung) {
  for (const [t, w] of Object.entries(wirkung || {})) {
    const cm = w?.koerpergroesse;
    if (Number.isFinite(cm)) GROESSE_CM[t] = cm;
  }
}

/**
 * Grenzen einzelner Regler, wo die volle Spanne −100…+100 keinen erwachsenen Menschen ergibt.
 * Beide sind noch VORSCHLÄGE, die Entscheidung im Team ist offen (BRAIN.md, offene Fragen):
 * - alter (Regler „Körperhaltung“): −31 entspricht min_age = 0,31, in MakeHuman etwa 18 Jahre (AVATAR-REGLER.md 3.1)
 * - koerpergroesse: −40 bis +45, etwa 144 bis 205 cm (ZENTIMETER.md Abschnitt 4)
 */
export const GRENZEN = {
  alter: { min: -31, max: 100 },
  koerpergroesse: { min: -40, max: 45 },
};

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
  ["oberschenkellaenge_mass", "Oberschenkellänge", "upperleg-height"],
  ["unterschenkellaenge_mass", "Unterschenkellänge", "lowerleg-height"],
].map(([schluessel, name, band]) => [schluessel, name, `measure_${band}-decr-incr`, "kleiner", "größer", band]);

const KOERPERFORM = [
  ["oberkoerper_breite", "Oberkörper Breite", "torso_scale-horiz-decr-incr", "schmaler", "breiter"],
  ["oberkoerper_tiefe", "Oberkörper Tiefe", "torso_scale-depth-decr-incr", "flacher", "tiefer"],
  ["oberkoerper_laenge", "Oberkörper Länge", "torso_scale-vert-decr-incr", "kürzer", "länger"],
  ["v_form", "V-Form", "torso_vshape-decr-incr", "weniger", "mehr"],
  ["brustmuskeln", "Brustmuskeln", "torso_muscle-pectoral-decr-incr", "weniger", "mehr"],
  ["rueckenmuskeln", "Rückenmuskeln", "torso_muscle-dorsi-decr-incr", "weniger", "mehr"],
  ["huefte_breite", "Hüfte Breite", "hip_scale-horiz-decr-incr", "schmaler", "breiter"],
  ["huefte_tiefe", "Hüfte Tiefe", "hip_scale-depth-decr-incr", "flacher", "tiefer"],
  ["huefte_hoehe", "Hüfte Höhe", "hip_scale-vert-decr-incr", "niedriger", "höher"],
  ["taillenhoehe", "Taillenhöhe", "hip_waist-down-up", "tiefer", "höher"],
  ["bauch", "Bauch", "stomach_pregnant-decr-incr", "flacher", "runder"],
  ["po", "Po", "buttocks_volume-decr-incr", "kleiner", "größer"],
  ["brustgroesse", "Brustgröße", "breast_breastsize", "kleiner", "größer"],
  ["brustform", "Brustform", "breast_breastfirmness", "weicher", "fester"],
];

const ARME_BEINE = [
  ["fussgroesse", "Fußgröße", "armslegs_foot-scale-decr-incr", "kleiner", "größer", "fusslaenge"],
  ["oberarme", "Oberarme", "armslegs_upperarm-fat-decr-incr", "schlanker", "kräftiger"],
  ["oberschenkel", "Oberschenkel", "armslegs_upperleg-fat-decr-incr", "schlanker", "kräftiger"],
  ["unterschenkel", "Unterschenkel", "armslegs_lowerleg-fat-decr-incr", "schlanker", "kräftiger"],
  ["beinstellung", "Beinstellung", "armslegs_leg-valgus-decr-incr", "O-Beine", "X-Beine"],
  ["oberschenkel_laenge", "Oberschenkel-Länge", "armslegs_upperlegs-height-decr-incr", "kürzer", "länger"],
  ["unterschenkel_laenge", "Unterschenkel-Länge", "armslegs_lowerlegs-height-decr-incr", "kürzer", "länger"],
];

// Macht aus einer Listenzeile (siehe oben) einen Regler mit benannten Feldern und seinen Grenzen
// (Standard −100 bis +100, für Alter und Körpergröße die engeren Grenzen aus GRENZEN)
const alsRegler = (gruppe) => ([schluessel, name, target, links, rechts, band]) =>
  ({ schluessel, name, target, links, rechts, band, gruppe, ...(GRENZEN[schluessel] || { min: -100, max: 100 }) });

/** Bereiche des Editors in Anzeige-Reihenfolge. */
export const GRUPPEN = [
  { id: "grundform", name: "Grundform", regler: GRUNDFORM.map(alsRegler("grundform")) },
  { id: "masse", name: "Maße", regler: MASSE.map(alsRegler("masse")) },
  { id: "koerperform", name: "Körperform", regler: KOERPERFORM.map(alsRegler("koerperform")) },
  { id: "arme_beine", name: "Arme, Beine, Füße", regler: ARME_BEINE.map(alsRegler("arme_beine")) },
];

/** Alle 47 Regler als flache Liste. */
export const REGLER = GRUPPEN.flatMap((g) => g.regler);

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
export function morphWerte(regler, figurtyp, korrekturCm = 0) {
  const werte = rohWerte(regler, figurtyp);
  groesseAusgleichen(werte, korrekturCm);
  return werte;
}

/** Morph-Werte direkt aus den Reglern, noch ohne Größenausgleich. */
function rohWerte(regler, figurtyp) {
  const werte = {};
  for (const r of REGLER) {
    let v = Math.max(r.min, Math.min(r.max, regler[r.schluessel] || 0));
    if (r.schluessel === "geschlecht") v = geschlechtStufe(v);
    werte[`min_${r.target}`] = v < 0 ? -v / 100 : 0;
    werte[`max_${r.target}`] = v > 0 ? v / 100 : 0;
  }
  for (const f of FIGURTYPEN) werte[f.target] = 0;
  if (figurtyp && figurtyp.typ) werte[`max_figur_${figurtyp.typ}`] = (figurtyp.staerke || 0) / 100;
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
function machbar(regler, figurtyp) {
  const cm = groessenBedarf(rohWerte(regler, figurtyp));
  return cm >= GRENZE_ANTEIL * GROESSE_CM.min_height && cm <= GRENZE_ANTEIL * GROESSE_CM.max_height;
}

/** Ob ein Regler die Körpergröße beeinflusst (dann kann seine mögliche Spanne von den anderen abhängen). */
export function wirktAufGroesse(r) {
  return r.target === "height" || Math.abs(GROESSE_CM[`min_${r.target}`] || 0) >= 0.05
    || Math.abs(GROESSE_CM[`max_${r.target}`] || 0) >= 0.05;
}

/**
 * Bereich {min, max}, in dem sich Regler r bei den übrigen aktuellen Werten bewegen kann, ohne dass die Größe
 * nicht mehr ausgeglichen werden kann. Gesucht wird vom aktuellen Wert aus in beide Richtungen.
 * Ist schon der aktuelle Stand nicht machbar (alter Entwurf), gibt es keine Einschränkung.
 */
export function moeglicherBereich(regler, figurtyp, r) {
  if (!wirktAufGroesse(r)) return { min: r.min, max: r.max };
  const probe = { ...regler };
  const geht = (v) => { probe[r.schluessel] = v; return machbar(probe, figurtyp); };
  const jetzt = Math.max(r.min, Math.min(r.max, regler[r.schluessel] || 0));
  if (!geht(jetzt)) return { min: r.min, max: r.max };
  let min = jetzt, max = jetzt;
  while (min > r.min && geht(min - 1)) min--;
  while (max < r.max && geht(max + 1)) max++;
  return { min, max };
}

/**
 * Um wie viele cm der Regler „Körpergröße“ die Figur gegenüber der Standardfigur größer (+) oder kleiner (−) macht.
 * Das ist die Sollgröße, die alle anderen Regler nicht verändern sollen.
 */
export function groesseDurchRegler(v) {
  return v < 0 ? (-v / 100) * GROESSE_CM.min_height : (v / 100) * GROESSE_CM.max_height;
}

/**
 * Ältere gespeicherte Figur auf die aktuelle REGLER_VERSION bringen.
 * 1 → 2: Geschlecht auf die nächste Stufe (−100/0/+100) runden. Liefert null, wenn die Version unbekannt ist.
 */
export function figurUmrechnen(figur) {
  if (!figur) return null;
  if (figur.regler_version === REGLER_VERSION) return figur;
  if (figur.regler_version === 1) {
    const regler = { ...(figur.regler || {}) };
    if ("geschlecht" in regler) regler.geschlecht = geschlechtStufe(regler.geschlecht);
    return { ...figur, regler, regler_version: REGLER_VERSION };
  }
  return null;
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
