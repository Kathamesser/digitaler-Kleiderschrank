// Eigene Socken aus einem Foto (Christian, 22.12.2026; docs/avatar/SOCKEN-AUS-FOTO.md).
//
// Idee: Eine flach liegende Socke ist ein plattgedrückter Schlauch. Vorderkante und Hinterkante im Foto sind am
// Bein die Linie vorne und hinten, dazwischen liegt genau eine Hälfte rund ums Bein. Jeder Punkt der Socke hat
// deshalb zwei Zahlen, die es im Foto und am Avatar gibt:
//   s = wie weit entlang der Socke (Bündchen → Knick am Spann/Ferse → Zehen)
//   t = wie weit herum (0 = vorne bzw. oben auf dem Fuß, 1 = hinten bzw. Fußsohle)
// Das Foto wird einmal in ein rechteckiges „Schnittmuster“ (Spalten t, Zeilen s) umgerechnet. Am Avatar kennt
// jeder Eckpunkt sein s und t und holt sich dort die Farbe. Innen- und Außenseite bekommen dasselbe Foto.
//
// Alles läuft im Browser, das Foto wird nirgendwohin geschickt und nicht gespeichert.

/** Verständliche Fehlermeldung für den Nutzer (z. B. „keine Socke erkannt“). */
export class SockenFehler extends Error {}

// Bogenlänge, mit der die Ecke Spann/Ferse am Avatar zählt (Radius in Metern × Winkel)
const ECKE = 0.06 * (Math.PI / 2);
// Der Drehpunkt der Ecke liegt etwas vor dem Stoff. Läge er genau auf dem Knick, würde das Muster dort zu einem
// Punkt zusammenlaufen und am Spann verschmieren.
const DREHPUNKT = 0.02;         // Meter vor dem Knick, je Richtung (hoch und nach vorne)
const STATION = 0.005;          // Abstand der Querschnitte am Avatar (Meter)
const MUSTER = { breite: 256, zeilenProMeter: 1600, rand: 0.035 }; // rand: so viel der Breite bleibt am Fotorand weg
const MAX_HOEHE = 0.46;         // höher als bis unters Knie geht es noch nicht (Meter, Standardfigur)

// ---------- Avatar: s und t je Punkt ----------

/**
 * Vermisst Unterschenkel und Fuß der Standardfigur. Rückgabe: { fussLaenge, ende, knickY, st(x, y, z) → [s, t] }.
 * s in Metern: über dem Knick positiv (Schaft), darunter negativ (Ferse, dann Fuß bis zur Spitze).
 */
export function fussVermessen(pos, index) {
  // Punkte entlang der Dreieckskanten, damit auch zwischen den Eckpunkten genug Messpunkte liegen
  const proben = [];
  for (let k = 0; k < index.length; k += 3) for (let e = 0; e < 3; e++) {
    const a = 3 * index[k + e], b = 3 * index[k + ((e + 1) % 3)];
    if (pos[a] < 0.02 || pos[a] > 0.3 || pos[a + 1] > MAX_HOEHE + 0.1) continue;
    for (let i = 0; i < 10; i++) {
      const f = i / 10;
      proben.push([0, 1, 2].map((c) => pos[a + c] + (pos[b + c] - pos[a + c]) * f));
    }
  }
  // Knick Q: die Stelle vorne, an der das Schienbein in den Spann übergeht (y + z am kleinsten)
  const vorn = new Map();
  for (const [, y, z] of proben) {
    const r = Math.round(y / 0.005);
    if (y > 0.04 && y < 0.2 && z > (vorn.get(r)?.z ?? -1)) vorn.set(r, { y, z });
  }
  const q = [...vorn.values()].reduce((a, b) => (b.y + b.z < a.y + a.z ? b : a));
  const Q = { y: q.y + DREHPUNKT, z: q.z + DREHPUNKT };
  // s und Tiefe r (Abstand von der Vorderlinie nach hinten bzw. unten)
  const lage = (y, z) => {
    if (y >= Q.y) return [y - Q.y, Q.z - z];
    if (z >= Q.z) return [-ECKE - (z - Q.z), Q.y - y];
    return [-ECKE * (Math.atan2(Q.y - y, Q.z - z) / (Math.PI / 2)), Math.hypot(Q.y - y, Q.z - z)];
  };
  // Querschnitte: je Station die Grenzen in Tiefe und Breite, daraus eine Ellipse
  const faecher = new Map();
  let ende = 0, ferse = 0;
  for (const [x, y, z] of proben) {
    const [s, r] = lage(y, z), i = Math.round(s / STATION);
    ende = Math.min(ende, s); ferse = Math.max(ferse, Q.z - z);
    const f = faecher.get(i) ?? { r0: 1, r1: -1, x0: 1, x1: -1 };
    f.r0 = Math.min(f.r0, r); f.r1 = Math.max(f.r1, r); f.x0 = Math.min(f.x0, x); f.x1 = Math.max(f.x1, x);
    faecher.set(i, f);
  }
  const erste = Math.min(...faecher.keys()), letzte = Math.max(...faecher.keys());
  const schnitt = (i) => {
    i = Math.max(erste, Math.min(letzte, i));
    // über drei Stationen gemittelt, damit kein Querschnitt springt
    const m = { r0: 0, r1: 0, x0: 0, x1: 0 }; let n = 0;
    for (let d = -1; d <= 1; d++) {
      const f = faecher.get(i + d);
      if (f) { for (const k in m) m[k] += f[k]; n++; }
    }
    for (const k in m) m[k] /= n || 1;
    return m;
  };
  const st = (x, y, z) => {
    const [s, r] = lage(y, z), f = schnitt(Math.round(s / STATION));
    const a = Math.max(1e-4, (f.x1 - f.x0) / 2), b = Math.max(1e-4, (f.r1 - f.r0) / 2);
    const winkel = Math.atan2(Math.abs(Math.abs(x) - (f.x0 + f.x1) / 2) / a, ((f.r0 + f.r1) / 2 - r) / b);
    // Winkel → Anteil am Umfang (Stoff liegt gleichmäßig um den Querschnitt, nicht gleichmäßig im Winkel)
    const N = 48; let bis = 0, ganz = 0;
    for (let k = 0; k < N; k++) {
      const w = ((k + 0.5) / N) * Math.PI, l = Math.hypot(a * Math.cos(w), b * Math.sin(w));
      ganz += l; bis += l * Math.max(0, Math.min(1, (winkel / Math.PI) * N - k));
    }
    return [s, bis / ganz];
  };
  // hinterster Punkt der Ferse bis Zehenspitze, für den Maßstab
  const fuss = proben.filter(([, y]) => y < 0.05).map((p) => p[2]);
  const spitze = fuss.reduce((a, b) => Math.max(a, b)), hinten = fuss.reduce((a, b) => Math.min(a, b));
  return { st, ende, knickY: Q.y, fussLaenge: spitze - hinten };
}

// ---------- Foto: Socke freistellen ----------

/** Freistellen: 1 = Socke, 0 = Hintergrund. Transparente Bilder werden so genommen, wie sie sind. */
function freistellen({ data, width: B, height: H }) {
  const n = B * H, maske = new Uint8Array(n);
  let durchsichtig = 0;
  for (let i = 0; i < n; i++) if (data[4 * i + 3] < 128) durchsichtig++;
  if (durchsichtig > 0.05 * n) {
    for (let i = 0; i < n; i++) maske[i] = data[4 * i + 3] >= 128 ? 1 : 0;
    return maske;
  }
  // Farben als Helligkeit + zwei Farbachsen; leicht weichgezeichnet gegen Rauschen und Holzmaserung
  const roh = [new Float32Array(n), new Float32Array(n), new Float32Array(n)];
  for (let i = 0; i < n; i++) {
    const r = data[4 * i], g = data[4 * i + 1], b = data[4 * i + 2];
    roh[0][i] = 0.3 * r + 0.59 * g + 0.11 * b; roh[1][i] = r - g; roh[2][i] = (r + g) / 2 - b;
  }
  const [L, U, V] = roh.map((k) => weich(k, B, H, 2));
  // Hintergrundfarben: Bildrand in bis zu vier Farbgruppen (k-Means)
  const rand = [], br = Math.max(3, Math.round(Math.min(B, H) * 0.02));
  for (let y = 0; y < H; y++) for (let x = 0; x < B; x++) {
    if ((x < br || y < br || x >= B - br || y >= H - br) && (x + y) % 3 === 0) rand.push(y * B + x);
  }
  rand.sort((a, b) => L[a] - L[b]);
  let gruppen = [0.1, 0.37, 0.63, 0.9].map((f) => { const i = rand[Math.floor(f * (rand.length - 1))]; return [L[i], U[i], V[i]]; });
  const abstand = (i, g) => Math.hypot(0.6 * (L[i] - g[0]), 1.3 * (U[i] - g[1]), 1.3 * (V[i] - g[2]));
  const naechste = (i) => { let d = 1e9; for (const g of gruppen) d = Math.min(d, abstand(i, g)); return d; };
  for (let runde = 0; runde < 8; runde++) {
    const summe = gruppen.map(() => [0, 0, 0, 0]);
    for (const i of rand) {
      let k = 0; gruppen.forEach((g, j) => { if (abstand(i, g) < abstand(i, gruppen[k])) k = j; });
      summe[k][0] += L[i]; summe[k][1] += U[i]; summe[k][2] += V[i]; summe[k][3]++;
    }
    gruppen = summe.map((s, j) => (s[3] ? [s[0] / s[3], s[1] / s[3], s[2] / s[3]] : gruppen[j]));
  }
  const streuung = rand.map(naechste).sort((a, b) => a - b)[Math.floor(rand.length * 0.97)];
  const sicher = Math.max(7, streuung * 1.4), schatten = Math.max(38, sicher * 2);
  // Vom Bildrand aus fluten: Hintergrundfarbe, oder weicher Schatten (gleicher Farbton, dunkler, ohne harte Kante).
  // Helle Muster innerhalb der Socke bleiben so erhalten, auch wenn sie die Farbe des Hintergrunds haben.
  const flut = new Uint8Array(n), stapel = [];
  const ton = (i) => Math.min(...gruppen.map((g) => (L[i] < g[0] + 4 ? Math.hypot(U[i] - g[1] * (L[i] / Math.max(1, g[0])), V[i] - g[2] * (L[i] / Math.max(1, g[0]))) : 1e9)));
  const nimm = (i, von) => {
    if (flut[i]) return;
    const d = naechste(i);
    if (d < sicher || (von >= 0 && d < schatten && ton(i) < 7 && Math.abs(L[i] - L[von]) < 3.2)) { flut[i] = 1; stapel.push(i); }
  };
  for (let x = 0; x < B; x++) { nimm(x, -1); nimm((H - 1) * B + x, -1); }
  for (let y = 0; y < H; y++) { nimm(y * B, -1); nimm(y * B + B - 1, -1); }
  while (stapel.length) {
    const i = stapel.pop(), x = i % B;
    if (x > 0) nimm(i - 1, i); if (x < B - 1) nimm(i + 1, i); if (i >= B) nimm(i - B, i); if (i < n - B) nimm(i + B, i);
  }
  for (let i = 0; i < n; i++) maske[i] = flut[i] ? 0 : 1;
  // Kleine Reste entfernen und Kante glätten (Mehrheit im Umkreis)
  const glatt = weich(Float32Array.from(maske), B, H, Math.max(2, Math.round(Math.max(B, H) / 250)));
  for (let i = 0; i < n; i++) maske[i] = glatt[i] > 0.55 ? 1 : 0;
  return maske;
}

function weich(feld, B, H, r) {
  const quer = new Float32Array(B * H), aus = new Float32Array(B * H), k = 2 * r + 1;
  for (let y = 0; y < H; y++) {
    let s = 0;
    for (let d = -r; d <= r; d++) s += feld[y * B + Math.min(B - 1, Math.max(0, d))];
    for (let x = 0; x < B; x++) {
      quer[y * B + x] = s / k;
      s += feld[y * B + Math.min(B - 1, x + r + 1)] - feld[y * B + Math.max(0, x - r)];
    }
  }
  for (let x = 0; x < B; x++) {
    let s = 0;
    for (let d = -r; d <= r; d++) s += quer[Math.min(H - 1, Math.max(0, d)) * B + x];
    for (let y = 0; y < H; y++) {
      aus[y * B + x] = s / k;
      s += quer[Math.min(H - 1, y + r + 1) * B + x] - quer[Math.max(0, y - r) * B + x];
    }
  }
  return aus;
}

/** Zusammenhängende Stücke, größtes zuerst. Löcher im Stück werden gefüllt. */
function stuecke(maske, B, H) {
  const n = B * H, nr = new Int32Array(n), liste = [];
  for (let i = 0; i < n; i++) {
    if (!maske[i] || nr[i]) continue;
    const id = liste.length + 1, stapel = [i]; let zahl = 0, amRand = 0; nr[i] = id;
    while (stapel.length) {
      const j = stapel.pop(), x = j % B; zahl++;
      if (x === 0 || x === B - 1 || j < B || j >= n - B) amRand++;
      for (const k of [x > 0 ? j - 1 : -1, x < B - 1 ? j + 1 : -1, j - B, j + B]) if (k >= 0 && k < n && maske[k] && !nr[k]) { nr[k] = id; stapel.push(k); }
    }
    liste.push({ id, zahl, amRand });
  }
  liste.sort((a, b) => b.zahl - a.zahl);
  return liste.filter((s) => s.zahl > 0.025 * n && s.zahl > 0.3 * liste[0].zahl).map((s) => {
    // alles, was vom Rand aus nicht erreichbar ist, gehört zum Stück
    const aussen = new Uint8Array(n), stapel = [];
    const nimm = (i) => { if (!aussen[i] && nr[i] !== s.id) { aussen[i] = 1; stapel.push(i); } };
    for (let x = 0; x < B; x++) { nimm(x); nimm(n - B + x); }
    for (let y = 0; y < H; y++) { nimm(y * B); nimm(y * B + B - 1); }
    while (stapel.length) { const j = stapel.pop(), x = j % B; if (x > 0) nimm(j - 1); if (x < B - 1) nimm(j + 1); if (j >= B) nimm(j - B); if (j < n - B) nimm(j + B); }
    return { maske: schliessen(aussen.map((a) => 1 - a), B, H, Math.round(0.045 * Math.sqrt(s.zahl))), zahl: s.zahl, amRand: s.amRand };
  });
}

/**
 * Kleine Kerben am Rand schließen, z. B. wo ein weißer Streifen am weißen Untergrund angefressen wurde: das Stück um
 * r Pixel dicker machen und danach wieder um r Pixel abtragen. Läuft je Stück, damit zwei Socken getrennt bleiben.
 */
function schliessen(m, B, H, r) {
  // Abstand jedes Pixels zum nächsten Pixel mit dem Wert ziel (Schätzung in zwei Durchläufen)
  const abstand = (feld, ziel) => {
    const d = Float32Array.from(feld, (v) => (v === ziel ? 0 : 1e6)), D = Math.SQRT2;
    for (let y = 0; y < H; y++) for (let x = 0; x < B; x++) {
      const i = y * B + x;
      if (x > 0) d[i] = Math.min(d[i], d[i - 1] + 1);
      if (y > 0) d[i] = Math.min(d[i], d[i - B] + 1, x > 0 ? d[i - B - 1] + D : 1e6, x < B - 1 ? d[i - B + 1] + D : 1e6);
    }
    for (let y = H - 1; y >= 0; y--) for (let x = B - 1; x >= 0; x--) {
      const i = y * B + x;
      if (x < B - 1) d[i] = Math.min(d[i], d[i + 1] + 1);
      if (y < H - 1) d[i] = Math.min(d[i], d[i + B] + 1, x > 0 ? d[i + B - 1] + D : 1e6, x < B - 1 ? d[i + B + 1] + D : 1e6);
    }
    return d;
  };
  const dick = Uint8Array.from(abstand(m, 1), (d) => (d <= r ? 1 : 0));
  return Uint8Array.from(abstand(dick, 0), (d) => (d > r ? 1 : 0));
}

/** Umriss eines Stücks als geordnete Punktliste (Moore-Nachbarschaft). */
function umriss(m, B, H) {
  const drin = (x, y) => x >= 0 && y >= 0 && x < B && y < H && m[y * B + x];
  const start = m.indexOf(1), sx = start % B, sy = (start / B) | 0;
  const R = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
  const punkte = []; let x = sx, y = sy, dir = 0;
  for (let schritt = 0; schritt < 8 * (B + H) * 4; schritt++) {
    punkte.push([x, y]);
    let k = 0;
    for (; k < 8; k++) { const d = (dir + 6 + k) % 8; if (drin(x + R[d][0], y + R[d][1])) { dir = d; break; } }
    if (k === 8) break;
    x += R[dir][0]; y += R[dir][1];
    if (x === sx && y === sy) break;
  }
  return punkte;
}

/** Knick der Socke: tiefste Einbuchtung des Umrisses gegenüber einem gespannten Gummiband (konvexe Hülle). */
function knickFinden(u) {
  const ordnung = u.map((p, i) => i).sort((a, b) => u[a][0] - u[b][0] || u[a][1] - u[b][1]);
  const kreuz = (o, a, b) => (u[a][0] - u[o][0]) * (u[b][1] - u[o][1]) - (u[a][1] - u[o][1]) * (u[b][0] - u[o][0]);
  const halb = (l) => { const h = []; for (const i of l) { while (h.length > 1 && kreuz(h[h.length - 2], h[h.length - 1], i) <= 0) h.pop(); h.push(i); } return h; };
  const huelle = [...new Set([...halb(ordnung), ...halb([...ordnung].reverse())])].sort((a, b) => a - b);
  let best = { tiefe: 0 };
  huelle.forEach((a, k) => {
    const b = huelle[(k + 1) % huelle.length], l = Math.hypot(u[b][0] - u[a][0], u[b][1] - u[a][1]);
    if (l < 8) return;
    for (let i = a; i !== b; i = (i + 1) % u.length) {
      const d = Math.abs(kreuz(a, b, i)) / l;
      if (d > best.tiefe) best = { tiefe: d, i, a, b };
    }
  });
  return best;
}

const V = {
  minus: (a, b) => [a[0] - b[0], a[1] - b[1]], punkt: (a, b) => a[0] * b[0] + a[1] * b[1],
  norm: (a) => { const l = Math.hypot(a[0], a[1]) || 1; return [a[0] / l, a[1] / l]; },
  geh: (p, d, l) => [p[0] + d[0] * l, p[1] + d[1] * l],
};

/** Richtung eines Schenkels: Ausgleichsgerade durch die Vorderkante zwischen Knick und Ende der Einbuchtung. */
function richtung(u, von, bis, schritt) {
  const teil = [];
  for (let i = von; i !== bis; i = (i + schritt + u.length) % u.length) teil.push(u[i]);
  const p = teil.slice(Math.floor(teil.length * 0.2), Math.max(3, Math.ceil(teil.length * 0.85)));
  const m = [0, 1].map((c) => p.reduce((s, q) => s + q[c], 0) / p.length);
  let xx = 0, xy = 0, yy = 0;
  for (const q of p) { const dx = q[0] - m[0], dy = q[1] - m[1]; xx += dx * dx; xy += dx * dy; yy += dy * dy; }
  const w = 0.5 * Math.atan2(2 * xy, xx - yy), d = [Math.cos(w), Math.sin(w)];
  return V.punkt(d, V.minus(u[bis], u[von])) < 0 ? [-d[0], -d[1]] : d;
}

/** Legt eine freigestellte Socke fest: Knick, Schaft- und Fußrichtung, Kantenpaare je Station. */
function sockeVermessen(st, B, H, fussLaengeAvatar) {
  const m = st.maske, u = umriss(m, B, H), groesse = Math.sqrt(st.zahl), k = knickFinden(u);
  if (k.tiefe < 0.09 * groesse) return null; // kein Knick: liegt gerade oder ist keine Socke
  const drin = (p) => { const x = Math.round(p[0]), y = Math.round(p[1]); return x >= 0 && y >= 0 && x < B && y < H && m[y * B + x] === 1; };
  const e1 = richtung(u, k.i, k.b, 1), e2 = richtung(u, k.i, k.a, -1);
  const I = u[k.i];
  // Fußlänge im Foto: Ferse (weitester Punkt gegen die Fußrichtung) bis Spitze; d = Fußrichtung, h = Schaftrichtung
  const fussLaenge = (d, h) => {
    let hinten = 1e9, vorne = -1e9;
    for (const p of u) { const l = V.punkt(V.minus(p, I), d); vorne = Math.max(vorne, l); if (V.punkt(V.minus(p, I), h) < 0) hinten = Math.min(hinten, l); }
    return vorne - hinten;
  };
  // Drehpunkt wie am Avatar ein Stück vor den Stoff setzen (der Maßstab ist hier noch grob, das reicht dafür)
  const vor = (DREHPUNKT / fussLaengeAvatar) * Math.min(fussLaenge(e1, e2), fussLaenge(e2, e1));
  const Q = V.geh(I, V.norm([e1[0] + e2[0], e1[1] + e2[1]]), vor * 1.4);
  const quer = (d, andere) => { const n = [-d[1], d[0]]; return V.punkt(n, andere) < 0 ? n : [-n[0], -n[1]]; };
  // Kanten auf einer Querlinie: das Stück Stoff, das dem Startpunkt am nächsten liegt
  const kanten = (start, n) => {
    let best = null, von = null;
    for (let r = -0.7 * groesse; r <= 1.6 * groesse; r += 1) {
      const da = drin(V.geh(start, n, r));
      if (da && von === null) von = r;
      if (!da && von !== null) {
        const weg = von > 0 ? von : r < 0 ? -r : 0;
        if (r - von > 3 && (!best || weg < best.weg)) best = { r0: von, r1: r - 1, weg };
        von = null;
      }
    }
    return best;
  };
  const schenkel = (d, andere) => {
    const n = quer(d, andere), reihen = [];
    let fehlt = 0;
    for (let s = 0; s < 6 * groesse && fehlt < 4; s += 1) {
      const e = kanten(V.geh(Q, d, s), n);
      if (!e) { fehlt++; continue; }
      const letzte = reihen[reihen.length - 1];
      if (letzte && (e.r0 > letzte.r1 || e.r1 < letzte.r0)) break;
      reihen.push({ s, p0: V.geh(V.geh(Q, d, s), n, e.r0), p1: V.geh(V.geh(Q, d, s), n, e.r1), breite: e.r1 - e.r0 });
    }
    return { d, n, reihen };
  };
  const a = schenkel(e1, e2), b = schenkel(e2, e1);
  if (a.reihen.length < 0.06 * groesse || b.reihen.length < 0.06 * groesse) return null;
  // Bündchen oder Spitze? Das Bündchen ist gerade abgeschnitten, die Spitze läuft rund zu: Wie voll ist das letzte Stück?
  const voll = (x) => {
    const r = x.reihen, mitte = r.map((q) => q.breite).sort((p, q) => p - q)[Math.floor(r.length / 2)];
    const ende = r.slice(-Math.max(4, Math.round(mitte * 0.35)));
    return ende.reduce((s, q) => s + q.breite, 0) / ende.length / mitte;
  };
  const va = voll(a) - 0.12 * a.d[1], vb = voll(b) - 0.12 * b.d[1]; // bei Gleichstand: Bündchen liegt meist oben
  const [schaft, fuss] = va > vb ? [a, b] : [b, a];
  // Bündchen: Es liegt oft etwas schräg. Deshalb bekommt jede Kante ihre eigene Länge bis zur Ecke des Bündchens
  // (Ecke = Punkt am weitesten außen in Schaftrichtung und zu dieser Seite), dazwischen wird gleichmäßig verteilt.
  const letzte = schaft.reihen.length - 1;
  const eckpunkt = (seite) => Math.max(...u.reduce((best, p) => {
    const q = V.minus(p, Q), w = V.punkt(q, schaft.d) + seite * V.punkt(q, schaft.n);
    return w > best[0] && V.punkt(q, schaft.d) > 0.5 * letzte && V.punkt(q, fuss.d) < V.punkt(V.minus(I, Q), fuss.d) + 0.15 * groesse ? [w, V.punkt(q, schaft.d)] : best;
  }, [-1e9, 0]).slice(1), 3);
  const hoch = [eckpunkt(-1), eckpunkt(1)].map((s) => Math.min(letzte, s * 0.985));
  const alt = schaft.reihen;
  schaft.reihen = alt.map((_, i) => ({ p0: alt[Math.round((i / letzte) * hoch[0])].p0, p1: alt[Math.round((i / letzte) * hoch[1])].p1 }));
  schaft.laenge = (hoch[0] + hoch[1]) / 2;
  // Ferse: Querlinien vom Knick aus, gedreht von der Schaft- zur Fußrichtung
  const w1 = Math.atan2(schaft.n[1], schaft.n[0]);
  let dw = Math.atan2(fuss.n[1], fuss.n[0]) - w1;
  while (dw > Math.PI) dw -= 2 * Math.PI; while (dw < -Math.PI) dw += 2 * Math.PI;
  const ecke = [];
  for (let i = 0; i <= 40; i++) {
    const w = w1 + (dw * i) / 40, n = [Math.cos(w), Math.sin(w)], e = kanten(Q, n);
    if (e) ecke.push({ p0: V.geh(Q, n, e.r0), p1: V.geh(Q, n, e.r1) });
  }
  if (ecke.length < 20) return null;
  // Sieht das aus wie eine Socke? Ein Fuß ist etwa zwei- bis viermal so lang wie breit, der Schaft nicht viel breiter
  const breite = (x) => x.map((q) => Math.hypot(q.p1[0] - q.p0[0], q.p1[1] - q.p0[1])).sort((p, q) => p - q)[Math.floor(x.length / 2)];
  const bf = breite(fuss.reihen), bs = breite(schaft.reihen), lang = fussLaenge(fuss.d, schaft.d) / bf;
  if (lang < 1.6 || lang > 5 || bs / bf < 0.5 || bs / bf > 2.2) return null;
  return { umriss: u, Q, schaft, fuss, ecke, fussLaenge: fussLaenge(fuss.d, schaft.d) };
}

/**
 * Schneidet eine Socke aus dem Foto und legt sie als Schnittmuster aus.
 * @param {ImageData} bild  Foto (am besten höchstens ca. 1000 Pixel breit)
 * @param lage              Ergebnis von fussVermessen()
 * @returns {{ muster: HTMLCanvasElement, oben: number, laenge: number, messung: object }} oben = Höhe des Bündchens
 *          über dem Knick, laenge = Länge des Musters (Meter an der Standardfigur)
 */
export function sockeAusschneiden(bild, lage) {
  const { data, width: B, height: H } = bild;
  const gefunden = stuecke(freistellen(bild), B, H);
  if (!gefunden.length) throw new SockenFehler("Auf dem Foto ist keine Socke zu erkennen. Am besten klappt ein einfarbiger Untergrund in einer anderen Farbe als die Socke.");
  const ganz = gefunden.filter((s) => s.amRand < 0.02 * Math.sqrt(s.zahl) * 4);
  if (!ganz.length) throw new SockenFehler("Die Socke ließ sich nicht vom Untergrund trennen. Bitte ein Foto nehmen, auf dem sie ganz zu sehen ist und sich deutlich vom Untergrund abhebt.");
  let messung = null;
  for (const s of ganz) if ((messung = sockeVermessen(s, B, H, lage.fussLaenge))) break;
  if (!messung) throw new SockenFehler("Bitte die Socke so hinlegen, dass der Fuß zur Seite zeigt (wie ein L). Zwei Socken dürfen sich nicht überdecken.");

  // Maßstab: Fuß im Foto = Fuß am Avatar. Daraus folgt, wie hoch der Schaft reicht.
  const meterProPixel = lage.fussLaenge / messung.fussLaenge;
  const { schaft, fuss, ecke } = messung;
  const oben = Math.min(MAX_HOEHE - lage.knickY, Math.max(0.005, schaft.laenge * meterProPixel));
  const laenge = oben - lage.ende;
  const muster = document.createElement("canvas");
  muster.width = MUSTER.breite; muster.height = Math.round(laenge * MUSTER.zeilenProMeter);
  const ctx = muster.getContext("2d"), ziel = ctx.createImageData(muster.width, muster.height);
  const reihe = (liste, f) => {
    const x = Math.max(0, Math.min(1, f)) * (liste.length - 1), i = Math.floor(x), g = x - i, p = liste[i], q = liste[Math.min(liste.length - 1, i + 1)];
    const mix = (a, b) => [a[0] + (b[0] - a[0]) * g, a[1] + (b[1] - a[1]) * g];
    return [mix(p.p0, q.p0), mix(p.p1, q.p1)];
  };
  // die äußersten Zeilen an Bündchen und Spitze weglassen (weiche Fotokante)
  const spitze = fuss.reihen.slice(0, Math.max(3, Math.round(fuss.reihen.length * 0.955)));
  for (let j = 0; j < muster.height; j++) {
    const s = oben - ((j + 0.5) / muster.height) * laenge;
    // Schäfte über Kniehöhe werden auf MAX_HOEHE gestaucht, damit das Bündchen sichtbar bleibt
    const [p0, p1] = s >= 0 ? reihe(schaft.reihen, s / oben) : s > -ECKE ? reihe(ecke, -s / ECKE) : reihe(spitze, (-ECKE - s) / (-ECKE - lage.ende));
    for (let i = 0; i < muster.width; i++) {
      const t = MUSTER.rand + ((i + 0.5) / muster.width) * (1 - 2 * MUSTER.rand);
      const x = p0[0] + (p1[0] - p0[0]) * t, y = p0[1] + (p1[1] - p0[1]) * t;
      const x0 = Math.max(0, Math.min(B - 2, Math.floor(x))), y0 = Math.max(0, Math.min(H - 2, Math.floor(y))), fx = x - x0, fy = y - y0;
      for (let c = 0; c < 3; c++) {
        const w = (xx, yy) => data[4 * (yy * B + xx) + c];
        ziel.data[4 * (j * muster.width + i) + c] = (w(x0, y0) * (1 - fx) + w(x0 + 1, y0) * fx) * (1 - fy) + (w(x0, y0 + 1) * (1 - fx) + w(x0 + 1, y0 + 1) * fx) * fy;
      }
      ziel.data[4 * (j * muster.width + i) + 3] = 255;
    }
  }
  ctx.putImageData(ziel, 0, 0);
  return { muster, oben, laenge, messung };
}

/** Bilddatei einlesen und auf eine handliche Größe bringen. */
export async function bildLesen(datei, max = 1000) {
  let bild;
  try { bild = await createImageBitmap(datei); } catch { throw new SockenFehler("Die Datei ist kein Bild, das der Browser öffnen kann (JPG, PNG oder WebP)."); }
  const f = Math.min(1, max / Math.max(bild.width, bild.height));
  const c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(bild.width * f)); c.height = Math.max(1, Math.round(bild.height * f));
  const ctx = c.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(bild, 0, 0, c.width, c.height);
  return ctx.getImageData(0, 0, c.width, c.height);
}
