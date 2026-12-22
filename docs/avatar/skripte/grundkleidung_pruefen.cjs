// Prüft die Sharely-Grundkleidung auf die Regel von Christian (21.12.2026):
// „Ein Kleidungsstück ist niemals an einer Stelle abgetrennt und ändert nie seinen Aufbau.“
//
// Für jede Figur und jedes Teil wird NUR das Kleidungsstück gerendert (Körper und Augen unsichtbar),
// von vorne und von hinten. Geprüft wird:
//   1. Zusammenhang: das größte zusammenhängende Pixelstück enthält ≥ 99 % der Kleidungspixel
//      (Socken: die zwei größten Stücke, je Fuß eins).
//   2. Spiegelgleichheit: das Bild deckt sich mit seinem Spiegelbild (IoU ≥ 0,97), also sehen
//      linke und rechte Seite gleich aus und nichts springt nur auf einer Seite.
//
// Aufruf (Seitenserver muss laufen: python Sharely_programm/start.py oder seiten_server.py):
//   npm install playwright   (einmalig, irgendwo; dann NODE_PATH setzen oder hier installieren)
//   node docs/avatar/skripte/grundkleidung_pruefen.cjs [http://127.0.0.1:5173]
// Optional THREE_LOKAL=/pfad/zu/node_modules/three, wenn jsDelivr nicht erreichbar ist.
// Ende mit Code 0 = alles bestanden, 1 = mindestens ein Fehler.

const { chromium } = require("playwright");
const path = require("node:path");

(async () => {

const basis = process.argv[2] || "http://127.0.0.1:5173";
const ZUSAMMENHANG = 0.99;
const SPIEGEL = 0.97;

// Figuren: Grundfiguren und einige Extremwerte (Reglerwerte −100…+100, siehe AVATAR-REGLER.md)
const FIGUREN = [
  { name: "weiblich", geschlecht: -100, regler: {} },
  { name: "neutral", geschlecht: 0, regler: {} },
  { name: "männlich", geschlecht: 100, regler: {} },
  { name: "weiblich kräftig", geschlecht: -100, regler: { gewicht: 100, bauch: 100, brustgroesse: 100, po: 100 } },
  { name: "männlich schlank", geschlecht: 100, regler: { gewicht: -100 } },
  { name: "männlich muskulös", geschlecht: 100, regler: { muskeln: 100, brustmuskeln: 100, oberarme: 100 } },
];
const TEILE = { unterhose: 1, bh: 1, socken: 2, hose: 1, shirt: 1 }; // erwartete Stückzahl

const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const seite = await browser.newPage({ viewport: { width: 1400, height: 1200 } });
seite.on("pageerror", (e) => console.log("Seitenfehler:", e.message));
if (process.env.THREE_LOKAL) {
  await seite.route(/cdn\.jsdelivr\.net\/npm\/three@[^/]+\/(.*)/, (r) =>
    r.fulfill({ path: path.join(process.env.THREE_LOKAL, r.request().url().replace(/.*three@[^/]+\//, "")), contentType: "application/javascript" }));
}
await seite.goto(`${basis}/frontend/templates/avatar-konfigurator.html`);
await seite.waitForFunction(() => document.getElementById("laden")?.hidden === true, null, { timeout: 120000 });
// warten, bis Schnittmasken (Bild + Anschlusswerte) geladen sind
await seite.waitForFunction(() => {
  const w = window.avatarKonfigurator.ansicht.kleidung?.werte;
  return w && w.kBhTraeger.value.z > 0 && w.kBhMaske.value.image?.complete;
}, null, { timeout: 60000 });

let fehler = 0;
for (const figur of FIGUREN) {
  for (const [teil, stuecke] of Object.entries(TEILE)) {
    const erg = await seite.evaluate(([figur, teil, stuecke]) => {
      const k = window.avatarKonfigurator, a = k.ansicht;
      k.standardoutfitSetzen(false);
      k.neuAnfangen(figur.geschlecht);
      for (const [s, v] of Object.entries(figur.regler)) k.reglerSetzen(s, v);
      a.renderer.setAnimationLoop(null);
      // nur das Kleidungsstück zeigen
      a.szene.traverse((o) => { if (o.isMesh && o !== a.kleidung.mesh && o !== a.kleidung.shirtMesh) o.material.visible = false; });
      a.kleidung.anziehen({ [teil]: true });
      a.kleidung.formRechnen(); // lockere Shirt-Hülle sofort an die Figur anpassen
      const gl = a.renderer.getContext();
      const ergebnisse = {};
      for (const [blick, z] of [["vorne", 1], ["hinten", -1]]) {
        // Kamera genau auf der Mittelebene x = 0, damit links/rechts spiegelgleich abgebildet werden
        const y = { unterhose: 0.85, bh: 1.2, socken: 0.1, hose: 0.5, shirt: 1.15 }[teil];
        const abstand = { unterhose: 1.0, bh: 0.9, socken: 1.0, hose: 2.2, shirt: 1.6 }[teil];
        const hoehe = teil === "socken" ? 0.45 : y; // Socken leicht von oben, sonst nur die Fußspitze sichtbar
        a.steuerung.minDistance = 0.2;
        a.kamera.position.set(0, hoehe, z * abstand);
        a.steuerung.target.set(0, y, 0);
        a.steuerung.update();
        a.renderer.setClearColor(0x000000, 0);
        a.renderer.render(a.szene, a.kamera);
        const b = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
        const px = new Uint8Array(b * h * 4);
        gl.readPixels(0, 0, b, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
        const maske = new Uint8Array(b * h);
        let summe = 0;
        for (let i = 0; i < b * h; i++) if (px[i * 4 + 3] > 128) { maske[i] = 1; summe++; }
        // zusammenhängende Stücke (4er-Nachbarschaft)
        const marke = new Int32Array(b * h), groessen = [];
        const stapel = [];
        for (let i = 0; i < b * h; i++) {
          if (!maske[i] || marke[i]) continue;
          const nr = groessen.length + 1; let n = 0;
          stapel.push(i); marke[i] = nr;
          while (stapel.length) {
            const j = stapel.pop(); n++;
            const x = j % b, yy = (j / b) | 0;
            for (const q of [x > 0 ? j - 1 : -1, x < b - 1 ? j + 1 : -1, yy > 0 ? j - b : -1, yy < h - 1 ? j + b : -1])
              if (q >= 0 && maske[q] && !marke[q]) { marke[q] = nr; stapel.push(q); }
          }
          groessen.push(n);
        }
        groessen.sort((p, q) => q - p);
        const gross = groessen.slice(0, stuecke).reduce((s, n) => s + n, 0);
        // Spiegel-IoU um die Bildmitte
        let schnitt = 0, vereinigung = 0;
        for (let yy = 0; yy < h; yy++) for (let x = 0; x < b; x++) {
          const p = maske[yy * b + x], q = maske[yy * b + (b - 1 - x)];
          if (p && q) schnitt++; if (p || q) vereinigung++;
        }
        ergebnisse[blick] = { pixel: summe, anteil: summe ? gross / summe : 0, stuecke: groessen.filter((n) => n > summe * 0.002).length, spiegel: vereinigung ? schnitt / vereinigung : 0 };
      }
      a.szene.traverse((o) => { if (o.isMesh) o.material.visible = true; });
      return ergebnisse;
    }, [figur, teil, stuecke]);
    for (const [blick, e] of Object.entries(erg)) {
      const ok = e.pixel > 500 && e.anteil >= ZUSAMMENHANG && e.spiegel >= SPIEGEL;
      if (!ok) fehler++;
      console.log(`${ok ? "OK    " : "FEHLER"} ${figur.name.padEnd(18)} ${teil.padEnd(9)} ${blick.padEnd(6)} ` +
        `zusammenhängend ${(e.anteil * 100).toFixed(1)} % (${e.stuecke} Stück, erwartet ${stuecke}), spiegelgleich ${(e.spiegel * 100).toFixed(1)} %`);
    }
  }
}
await browser.close();
console.log(fehler ? `${fehler} Prüfungen fehlgeschlagen.` : "Alle Prüfungen bestanden.");
process.exit(fehler ? 1 : 0);
})();
