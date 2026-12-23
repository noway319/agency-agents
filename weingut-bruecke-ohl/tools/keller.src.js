// Version 3: begehbarer Gewölbekeller und drehbare Flasche (three.js)
import * as T from "three";

const ruhig = matchMedia("(prefers-reduced-motion: reduce)").matches;
const zufall = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();

function leinwand(w, h, male) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  male(c.getContext("2d"), w, h);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8;
  return t;
}
function steine(farben, fuge, zeilen, spalten) {
  const t = leinwand(1024, 1024, (g, w, h) => {
    g.fillStyle = fuge; g.fillRect(0, 0, w, h);
    const zh = h / zeilen, sw = w / spalten;
    for (let z = 0; z < zeilen; z++) for (let s = -1; s < spalten; s++) {
      const x = s * sw + (z % 2) * sw / 2 + 4, y = z * zh + 4;
      g.fillStyle = farben[Math.floor(zufall() * farben.length)];
      g.beginPath(); g.roundRect(x + zufall() * 6, y + zufall() * 6, sw - 12 - zufall() * 10, zh - 12 - zufall() * 8, 14 + zufall() * 16); g.fill();
    }
    for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${zufall() < .5 ? "0,0,0" : "255,220,170"},${zufall() * .12})`; g.fillRect(zufall() * w, zufall() * h, 2 + zufall() * 5, 2 + zufall() * 5); }
  });
  t.wrapS = t.wrapT = T.RepeatWrapping;
  return t;
}

/* ---------- Kellergang ---------- */
function gang() {
  const canvas = document.querySelector(".keller3d"), sektion = document.querySelector(".gang");
  const renderer = new T.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
  renderer.toneMapping = T.ACESFilmicToneMapping;
  const szene = new T.Scene();
  szene.background = new T.Color("#120806");
  szene.fog = new T.Fog("#120806", 9, 34);
  const kamera = new T.PerspectiveCamera(62, 1, .1, 80);

  const R = 4.2, LANG = 70, SCHRITT = 9;
  const wand = steine(["#8d6a4a", "#a07b54", "#74503a", "#b28c63", "#66483a"], "#2a1a12", 18, 11);
  wand.repeat.set(3, 14);
  const gewoelbe = new T.Mesh(new T.CylinderGeometry(R, R, LANG, 64, 1, true, Math.PI / 2, Math.PI), new T.MeshStandardMaterial({ map: wand, bumpMap: wand, bumpScale: 3, side: T.BackSide, roughness: .95 }));
  gewoelbe.rotation.x = Math.PI / 2; gewoelbe.position.set(0, 0, -LANG / 2 + 6);
  szene.add(gewoelbe);
  const boden = steine(["#4a3024", "#3c261d", "#553629"], "#160d09", 10, 6); boden.repeat.set(2, 16);
  const bm = new T.Mesh(new T.PlaneGeometry(R * 2, LANG), new T.MeshStandardMaterial({ map: boden, roughness: .7 }));
  bm.rotation.x = -Math.PI / 2; bm.position.set(0, -.02, -LANG / 2 + 6); szene.add(bm);

  // Gurtbögen und Glühbirnen
  const bogen = new T.TorusGeometry(R - .12, .2, 10, 48, Math.PI), bogenMat = new T.MeshStandardMaterial({ map: wand, color: "#d9b58c", roughness: .9 });
  const birne = new T.SphereGeometry(.04, 8, 8), birneMat = new T.MeshBasicMaterial({ color: "#ffd9a0", fog: false });
  for (let z = 1; z > -LANG + 10; z -= 4.5) {
    const b = new T.Mesh(bogen, bogenMat); b.position.z = z; szene.add(b);
    for (let i = 0; i < 14; i++) { const l = new T.Mesh(birne, birneMat); l.position.set((zufall() - .5) * 1.8, R - .45 - zufall() * .55, z - 2.2 + (zufall() - .5) * 1.6); szene.add(l); }
  }
  szene.add(new T.HemisphereLight("#ffe2bd", "#2a1209", .85));
  const lampen = [0, 1, 2, 3, 4].map(() => { const l = new T.PointLight("#ffab55", 16, 14, 1.6); szene.add(l); return l; });

  // Fotorahmen an den Stationen
  const lader = new T.TextureLoader(), rot = new T.MeshStandardMaterial({ color: "#a3201a", roughness: .5 });
  [["wand", 1, -1], ["wagen", 2, 1], ["keller", 3, -1], ["familie", 4, 1]].forEach(([foto, station, seite]) => {
    const tex = lader.load(window.FOTOS[foto], () => zeichne()); tex.colorSpace = T.SRGBColorSpace;
    const bild = new T.Group();
    bild.add(new T.Mesh(new T.BoxGeometry(3.64, 2.77, .08), rot));
    const f = new T.Mesh(new T.PlaneGeometry(3.45, 2.59), new T.MeshBasicMaterial({ map: tex, toneMapped: false, fog: false }));
    f.position.z = .05; bild.add(f);
    bild.position.set(seite * 1.9, 1.85, -station * SCHRITT - 1.2);
    bild.rotation.y = -seite * .42;
    szene.add(bild);
  });

  // Drei Fässer am Ende
  const holz = leinwand(256, 256, (g, w, h) => {
    for (let x = 0; x < w; x += 32) { g.fillStyle = ["#8a5326", "#9c612e", "#7b481f"][Math.floor(zufall() * 3)]; g.fillRect(x, 0, 31, h); }
    g.fillStyle = "#f3e7d6"; g.textAlign = "center"; g.font = "700 40px Georgia"; g.fillText("1903", w / 2, h / 2 + 14);
  });
  const ende = -5 * SCHRITT - 7;
  [-2.3, 0, 2.3].forEach(x => {
    const fass = new T.Mesh(new T.CircleGeometry(1.05, 48), new T.MeshStandardMaterial({ map: holz, roughness: .6 }));
    fass.scale.y = 1.25; fass.position.set(x, 1.55, ende);
    const ring = new T.Mesh(new T.TorusGeometry(1.07, .11, 12, 48), rot); ring.scale.y = 1.25; ring.position.copy(fass.position);
    szene.add(fass, ring);
  });
  const rueck = new T.Mesh(new T.PlaneGeometry(R * 2, R), bogenMat); rueck.position.set(0, R / 2, ende - .3); szene.add(rueck);

  const stationen = [...document.querySelectorAll(".station")];
  let ziel = 0, ist = 0, mausX = 0, mausY = 0, sichtbar = true;
  function zeichne() {
    const z = 6 - ist * 5 * SCHRITT;
    kamera.position.set(mausX * .5, 1.75 - mausY * .25, z);
    kamera.lookAt(mausX * 1.2, 1.8 - mausY * .5, z - 8);
    lampen.forEach((l, i) => l.position.set(i % 2 ? 1.6 : -1.6, 3, Math.round(z / 6) * 6 - i * 6 + 2));
    renderer.render(szene, kamera);
    stationen.forEach(s => s.classList.toggle("weg", Math.abs(ist * 5 - s.dataset.bei) > .42));
    document.querySelector(".hinweis").hidden = ist > .03;
  }
  function groesse() {
    const b = canvas.clientWidth, h = canvas.clientHeight;
    renderer.setSize(b, h, false);
    kamera.aspect = b / h; kamera.fov = b < h ? 78 : 62; kamera.updateProjectionMatrix();
    scroll();
  }
  function scroll() {
    const weg = sektion.offsetHeight - innerHeight;
    ziel = Math.min(1, Math.max(0, -sektion.getBoundingClientRect().top / weg));
  }
  addEventListener("scroll", scroll, { passive: true });
  addEventListener("resize", () => { groesse(); zeichne(); });
  addEventListener("pointermove", e => { if (e.pointerType === "mouse") { mausX = e.clientX / innerWidth - .5; mausY = e.clientY / innerHeight - .5; } });
  new IntersectionObserver(([e]) => { sichtbar = e.isIntersecting; }).observe(sektion);
  groesse(); ist = ziel; zeichne();
  let alt = "", zuvor = 0;
  renderer.setAnimationLoop(t => {
    const dt = zuvor ? t - zuvor : 16; zuvor = t;
    if (!sichtbar) return;
    ist += (ziel - ist) * (1 - Math.exp(-dt / 160)); // unabhängig von der Bildrate
    const neu = [ist.toFixed(4), mausX.toFixed(3), mausY.toFixed(3)].join();
    if (neu !== alt) { alt = neu; zeichne(); }
  });
}

/* ---------- Drehbare Flasche ---------- */
const TON = { weiss: ["#4d6b2a", "#c9a24a"], rose: ["#e8899a", "#f3c4bb"], rot: ["#2b0a12", "#8a1c17"], sekt: ["#14382a", "#e2b657"], brand: ["#cfe4e0", "#8a5a2b"] };
window.flasche = ([nr, art]) => `<svg data-nr="${nr}" data-art="${art}"></svg>`; // Liste ohne Zeichnung
function vitrine() {
  const canvas = document.querySelector(".flasche3d"), info = document.querySelector(".gewaehlt");
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const szene = new T.Scene(), kamera = new T.PerspectiveCamera(30, 1, .1, 50);
  kamera.position.set(0, 2.15, 10.6); kamera.lookAt(0, 2.15, 0);
  szene.add(new T.HemisphereLight("#fff2dd", "#3a1810", 1.6));
  [["#ffffff", 3, [4, 5, 5]], ["#ffb24a", 3.5, [-5, 2, -2]], ["#ff6a4a", 2, [5, 1, -3]]].forEach(([f, i, p]) => { const l = new T.DirectionalLight(f, i); l.position.set(...p); szene.add(l); });

  const profil = pts => pts.map(([x, y]) => new T.Vector2(x, y));
  const glas = new T.MeshPhysicalMaterial({ roughness: .08, metalness: .1, clearcoat: 1, clearcoatRoughness: .05, transparent: true, opacity: .94 });
  const gruppe = new T.Group(); szene.add(gruppe);
  gruppe.add(new T.Mesh(new T.LatheGeometry(profil([[0, .12], [.45, 0], [.7, .04], [.74, .2], [.74, 2.35], [.68, 2.7], [.42, 3.1], [.26, 3.45], [.23, 4.3], [.27, 4.34], [.27, 4.42], [0, 4.42]]), 72), glas));
  const kapselMat = new T.MeshStandardMaterial({ roughness: .3, metalness: .75 });
  const kapsel = new T.Mesh(new T.CylinderGeometry(.278, .262, .75, 48), kapselMat); kapsel.position.y = 4.1; gruppe.add(kapsel);
  const etikettMat = new T.MeshStandardMaterial({ roughness: .75 });
  const etikett = new T.Mesh(new T.CylinderGeometry(.748, .748, 1.55, 72, 1, true, -Math.PI * .36, Math.PI * .72), etikettMat); etikett.position.y = 1.35; gruppe.add(etikett);

  let gewaehlt = 23, dreh = -.3, schwung = 0, greift = false, letztes = 0, sichtbar = false;
  function etikettBild(w) {
    return leinwand(620, 560, (g, b, h) => {
      g.fillStyle = "#f6f1e6"; g.fillRect(0, 0, b, h);
      g.strokeStyle = TON[w[1]][1]; g.lineWidth = 12; g.strokeRect(20, 20, b - 40, h - 40);
      g.fillStyle = "#1f0f0c"; g.textAlign = "center";
      g.font = "700 38px Georgia"; g.fillText("WEINGUT BRÜCKE-OHL", b / 2, 105, 540);
      const worte = w[2].replace(", Flaschengärung", "").split(" "), zeilen = [""];
      worte.forEach(wort => { const z = (zeilen.at(-1) + " " + wort).trim(); g.font = "700 68px Georgia"; if (g.measureText(z).width > 540 && zeilen.at(-1)) zeilen.push(wort); else zeilen[zeilen.length - 1] = z; });
      zeilen.forEach((z, i) => { let px = 68; do { g.font = `700 ${px}px Georgia`; px -= 2; } while (g.measureText(z).width > 540); g.fillText(z, b / 2, 235 - (zeilen.length - 2) * 22 + i * 72); });
      g.fillStyle = "#8a1c17"; g.font = "italic 48px Georgia"; g.fillText([w[3], w[4]].filter(Boolean).join(" "), b / 2, 415);
      g.fillStyle = "#1f0f0c"; g.font = "32px Georgia"; g.fillText(w[5].startsWith("Perlwein") ? "Groß-Umstadt" : w[5] || "Groß-Umstadt", b / 2, 490);
    });
  }
  function waehle(nr, dreheMit) {
    const w = WEINE.find(x => x[0] == nr); if (!w) return;
    gewaehlt = w[0];
    glas.color.set(TON[w[1]][0]); glas.opacity = w[1] === "brand" ? .6 : .95;
    kapselMat.color.set(TON[w[1]][1]);
    etikettMat.map?.dispose(); etikettMat.map = etikettBild(w); etikettMat.needsUpdate = true;
    if (dreheMit && !ruhig) { dreh = -Math.PI * 2; schwung = 0; }
    info.innerHTML = `<h3>${w[2]}</h3><p>${[w[3], w[4]].filter(Boolean).join(" ")}, ${euro(w[7])} je ${w[6].toLocaleString("de-DE")} l</p>${w[8] ? "<p>Ausgetrunken.</p>" : `<button type="button" class="knopf" data-rein="${w[0]}">In den Korb</button>`}`;
    markiere(); zeichne();
  }
  const markiere = () => document.querySelectorAll(".weine li").forEach(li => li.classList.toggle("an", li.querySelector("svg").dataset.nr == gewaehlt));
  const zeichne = () => { gruppe.rotation.y = dreh; renderer.render(szene, kamera); };
  document.querySelector(".weine").addEventListener("click", e => { const li = e.target.closest("li"); if (li) waehle(li.querySelector("svg").dataset.nr, true); });
  document.querySelectorAll("[data-filter]").forEach(f => f.addEventListener("click", () => queueMicrotask(markiere)));
  canvas.addEventListener("pointerdown", e => { greift = true; letztes = e.clientX; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", e => { if (greift) { schwung = (e.clientX - letztes) * .012; dreh += schwung; letztes = e.clientX; zeichne(); } });
  ["pointerup", "pointercancel"].forEach(n => canvas.addEventListener(n, () => { greift = false; }));
  new ResizeObserver(() => { const b = canvas.clientWidth, h = canvas.clientHeight; if (!h) return; renderer.setSize(b, h, false); kamera.aspect = b / h; kamera.updateProjectionMatrix(); zeichne(); }).observe(canvas);
  new IntersectionObserver(([e]) => { sichtbar = e.isIntersecting; }).observe(canvas);
  shop(); waehle(23);
  renderer.setAnimationLoop(() => {
    if (!sichtbar || greift) return;
    schwung *= .94;
    if (!ruhig) dreh += schwung + (dreh < -.3 ? (-.3 - dreh) * .07 : Math.sin(performance.now() / 1800) * .002);
    else dreh += schwung;
    zeichne();
  });
}

const webgl = !!document.createElement("canvas").getContext("webgl2");
if (!webgl || ruhig) document.documentElement.classList.add("flach");
if (webgl) { if (!ruhig) gang(); vitrine(); }
else document.querySelector(".vitrine").hidden = true;
